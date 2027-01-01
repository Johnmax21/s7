"""
s7app/views/mobile_game.py: token-authenticated online match API for the Unity app.
Reuses game_engine and the same state keys as room_views / toss_views / game_views.
"""
import random
import time as _time
from django.db import transaction
from django.db.models import Q
from ..models import DeckCard, PlayerCard, Team, UserDeck, UserPrizeCard,GameRoom


from django.core.cache import cache as django_cache
from django.shortcuts import get_object_or_404
from rest_framework.authentication import TokenAuthentication
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .. import game_engine
from ..game_cache import delete_game_state, get_game_state, save_game_state
from .room_views import _get_player, _make_code, _my_role, _notify, _opponent_role

POST_BOOST_GRACE = 1.5   # seconds of network tolerance for the post-round boost


# ─── helpers ────────────────────────────────────────────────────────────────

def _api(*methods):
    def deco(fn):
        fn = permission_classes([IsAuthenticated])(fn)
        fn = authentication_classes([TokenAuthentication])(fn)
        return api_view(list(methods))(fn)
    return deco


def _err(error, message, http=400):
    return Response({'success': False, 'error': error, 'message': message}, status=http)


def _image_name(path):
    return path.split('?')[0].split('/')[-1] if path else ''


def _card_json(c):
    return {
        'id': c.id, 'name': c.name, 'team': c.team.name if c.team else '',
        'batting': c.batting, 'bowling': c.bowling, 'runs': c.runs,
        'ability': c.ability, 'isSpinner': c.is_spinner, 'weightage': c.weightage,
        'image': _image_name(c.image.name) if c.image else '',
    }


def _deck_for(room, role):
    deck = room.player1_deck if role == 'player1' else room.player2_deck
    if deck is None:
        user = _get_player(room, role)
        if user is not None:
            deck = UserDeck.objects.filter(user=user, is_active=True).first()
    return deck


def _hand(room, role, state):
    deck = _deck_for(room, role)
    if deck is None:
        return []
    used = state.get(f'used_by_{role}', [])
    ids = list(DeckCard.objects.filter(deck=deck).values_list('player_card_id', flat=True))
    cards = (PlayerCard.objects.filter(id__in=ids).exclude(id__in=used)
             .select_related('team').order_by('id'))
    return [_card_json(c) for c in cards]


def _load_state(room):
    state = get_game_state(room.code)
    if state:
        return state, False
    if room.status == 'completed':
        return (room.state or {}), True
    return {}, False


def _who(value, my_role):
    if value == 'Tie':
        return 'tie'
    if value == my_role:
        return 'me'
    if value in ('player1', 'player2'):
        return 'opp'
    return ''


def _display(d, stat_key, eff_key):
    if not d:
        return {}
    return {
        'name': d.get('name', ''), 'image': _image_name(d.get('image')),
        'ability': d.get('ability', 'none'), 'stat': d.get(stat_key, 0),
        'runs': d.get('runs', 0), 'abilityBonus': d.get('ability_bonus', 0),
        'boostBonus': d.get('boost_bonus', 0), 'supportBonus': d.get('support_bonus', 0),
        'supportType': d.get('support_type') or '', 'effective': d.get(eff_key, 0),
        'runsCut': d.get('runs_cut', 0),
    }


def _boost_info(state, my_role):
    innings = state.get('innings', 1)
    boost_round = state.get('round_number', 1) - 1
    opp = _opponent_role(my_role)
    window = game_engine.BOOST_WINDOW_SECONDS
    started = state.get(f'boost_window_started_{innings}_{boost_round}', 0)
    elapsed = (_time.time() - started) if started else 999
    active = bool(state.get(f'boost_window_open_{innings}_{boost_round}', False)) and elapsed <= window
    clicks = state.get(f'round_boost_clicks_{innings}_{boost_round}', []) or []
    snap = state.get(f'round_snapshot_{innings}_{boost_round}') or {}

    def triggered(role):
        return bool(
            (snap.get('batter_ability_triggered') and snap.get('batter_role') == role)
            or (snap.get('bowler_ability_triggered') and snap.get('bowler_role') == role)
        )

    def can(role):
        return (active and not state.get(f'{role}_post_boost_used', False)
                and role not in clicks and not triggered(role))

    my_can, opp_can = can(my_role), can(opp)
    ending = bool(state.get('innings_transition') or state.get('game_over_pending')
                  or state.get('game_over')) and not state.get('exit_by')
    return {
        'active': active,
        'left': max(0.0, window - elapsed) if active else 0.0,
        'my_can': my_can, 'opp_can': opp_can,
        'must_wait': ending and active and (my_can or opp_can),
        'next_bonus': 10 if len(clicks) == 0 else 5,
    }


def _finalize_room(room, state):
    """Mark the room completed and record the tournament result once."""
    if room.status == 'completed':
        return
    room.state = state
    room.status = 'completed'
    room.save()
    if hasattr(room, 'tournament_match'):
        tm = room.tournament_match
        tm.status = 'completed'
        if state.get('winner') == 'player1':
            tm.winner = tm.participant1
        elif state.get('winner') == 'player2':
            tm.winner = tm.participant2
        tm.save(update_fields=['status', 'winner'])


# ─── state payload ──────────────────────────────────────────────────────────

def _payload(room, my_role):
    opp_role = _opponent_role(my_role)
    state, from_db = _load_state(room)

    innings = state.get('innings', 1)
    round_number = state.get('round_number', 1)
    batting_first = state.get('batting_first', 'player1')
    batting_team = batting_first if innings == 1 else _opponent_role(batting_first)
    scores = state.get('scores') or {'player1': 0, 'player2': 0}
    wickets = state.get('wickets') or {'player1': 0, 'player2': 0}
    target = state.get('target') or 0

    game_over = bool(state.get('game_over'))
    pending = bool(state.get('game_over_pending'))
    transition = state.get('innings_transition')
    viewed_break = state.get(f'{my_role}_viewing_innings2', False)
    viewed_result = state.get(f'{my_role}_viewing_result', False)

    if from_db or (game_over and viewed_result):
        stage = 'result'
    elif room.player2_id is None:
        stage = 'waiting'
    elif game_over and not state.get('innings_chosen'):
        stage = 'result'
    elif not state.get('toss_done'):
        stage = 'toss'
    elif not state.get('innings_chosen'):
        stage = 'choose_innings'
    else:
        stage = 'play'

    needs_break = bool(transition) or (innings == 2 and not viewed_break)
    needs_result = (game_over or pending) and not viewed_result
    played_key = f'{my_role}_played_round_{innings}_{round_number}'
    opp_key = f'{opp_role}_played_round_{innings}_{round_number}'
    i_played = round_number <= 7 and state.get(played_key) is not None
    opp_played = round_number <= 7 and state.get(opp_key) is not None
    can_play = (stage == 'play' and not i_played and not game_over and not pending
                and not transition and round_number <= 7 and not needs_break)

    boost = _boost_info(state, my_role)
    boost_round = round_number - 1
    snap = state.get(f'round_snapshot_{innings}_{boost_round}') or {}
    has_last_round = bool(snap) and boost_round >= 1
    wicket = bool(state.get(f'wicket_in_round_{innings}_{boost_round}', False)) if has_last_round else False
    last_round = {
        'innings': innings, 'round': boost_round,
        'runs': state.get(f'runs_in_round_{innings}_{boost_round}', 0) if has_last_round else 0,
        'wicket': wicket,
        'tie': has_last_round and not wicket and snap.get('eff_batting') == snap.get('eff_bowling'),
    }

    sup = state.get(f'{my_role}_support') or {}
    support_type = sup.get('type', '') if sup and round_number <= sup.get('until_round', 0) else ''

    my_deck, opp_deck = _deck_for(room, my_role), _deck_for(room, opp_role)
    opp_user = _get_player(room, opp_role)

    return {
        'success': True,
        'code': room.code, 'roomStatus': room.status, 'stage': stage, 'myRole': my_role,
        'myName': request_name(room, my_role),
        'opponentName': opp_user.username if opp_user else '',
        'myTeam': my_deck.team.name if my_deck else '',
        'oppTeam': opp_deck.team.name if opp_deck else '',
        'iCallToss': my_role == 'player1',
        'tossDone': bool(state.get('toss_done')),
        'tossResult': state.get('toss_result', ''),
        'tossWinnerIsMe': state.get('toss_winner') == my_role,
        'inningsChosen': bool(state.get('innings_chosen')),
        'innings': innings, 'roundNumber': round_number,
        'iAmBatting': batting_team == my_role,
        'hasTarget': innings == 2 and bool(target), 'target': target,
        'runsNeeded': max(0, target - scores.get(batting_team, 0)) if innings == 2 and target else 0,
        'myScore': scores.get(my_role, 0), 'oppScore': scores.get(opp_role, 0),
        'myWickets': wickets.get(my_role, 0), 'oppWickets': wickets.get(opp_role, 0),
        'roundMessage': state.get('message', ''),
        'canPlay': can_play, 'iPlayed': i_played, 'oppPlayed': opp_played,
        'preBoostUsed': bool(state.get(f'{my_role}_boost_used')),
        'preBoostActive': bool(state.get(f'{my_role}_boost_active')),
        'supportUsed': bool(state.get(f'{my_role}_support_used')),
        'activeSupportType': support_type,
        'hand': _hand(room, my_role, state),
        'hasLast': bool(state.get('last_batter') and state.get('last_bowler')),
        'lastBatter': _display(state.get('last_batter'), 'batting', 'effective_batting'),
        'lastBowler': _display(state.get('last_bowler'), 'bowling', 'effective_bowling'),
        'hasLastRound': has_last_round, 'lastRound': last_round,
        'boostWindowActive': boost['active'], 'boostSecondsLeft': boost['left'],
        'canPostBoost': boost['my_can'], 'oppCanPostBoost': boost['opp_can'],
        'nextBoostBonus': boost['next_bonus'], 'mustWaitForBoost': boost['must_wait'],
        'needsInningsBreak': needs_break,
        'breakTarget': (transition or {}).get('target', target) if transition else target,
        'needsResult': needs_result, 'gameOver': game_over, 'gameOverPending': pending,
        'winner': _who(state.get('winner'), my_role),
        'exitBy': _who(state.get('exit_by'), my_role),
    }


def request_name(room, role):
    user = _get_player(room, role)
    return user.username if user else ''


# ─── lobby endpoints ────────────────────────────────────────────────────────

def _check_deck(user):
    deck = UserDeck.objects.filter(user=user, is_active=True).first()
    if not deck:
        return None, _err('no_active_deck', 'Set an active deck in the DECKS tab first.')
    if DeckCard.objects.filter(deck=deck).count() < 7:
        return None, _err('deck_too_small', 'Your active deck needs at least 7 cards.')
    return deck, None


@_api('POST')
def mobile_create_room(request):
    deck, error = _check_deck(request.user)
    if error:
        return error
    # clean up this user's abandoned, empty waiting rooms
    GameRoom.objects.filter(player1=request.user, player2__isnull=True,
                            status='waiting', tournament__isnull=True).delete()
    code = _make_code()
    while GameRoom.objects.filter(code=code).exists():
        code = _make_code()
    room = GameRoom.objects.create(code=code, player1=request.user, player1_deck=deck, state={})
    return Response({'success': True, 'code': room.code})


@_api('POST')
def mobile_join_room(request):
    deck, error = _check_deck(request.user)
    if error:
        return error
    code = (request.data.get('code') or '').strip().upper()
    room = GameRoom.objects.filter(code=code).first()
    if room is None:
        return _err('room_not_found', f'Room "{code}" not found.', 404)
    if room.status == 'completed':
        return _err('room_closed', 'That match is already finished.')
    if request.user == room.player1:
        return Response({'success': True, 'code': room.code})
    if room.player2 and room.player2 != request.user:
        return _err('room_full', 'Room is already full.')
    if not room.player2:
        room.player2 = request.user
        room.player2_deck = deck
        room.save()
        _notify(code, {"type": "player_joined", "username": request.user.username,
                       "action": "redirect_toss"})
    return Response({'success': True, 'code': room.code})


@_api('GET')
def mobile_room_state(request, code):
    room = get_object_or_404(GameRoom, code=code.upper())
    role = _my_role(request, room)
    if role is None:
        return _err('not_in_room', 'You are not in this room.', 403)
    return Response(_payload(room, role))


# ─── actions ────────────────────────────────────────────────────────────────

def _do_toss(request, room, role):
    if role != 'player1':
        return _err('not_toss_caller', 'Only the room creator calls the toss.')
    if not room.player2_id:
        return _err('no_opponent', 'Waiting for an opponent.')
    state = get_game_state(room.code) or {}
    if state.get('toss_done'):
        return None
    choice = 'tails' if request.data.get('choice') == 'tails' else 'heads'
    result = random.choice(['heads', 'tails'])
    state['toss_result'] = result
    state['toss_winner'] = 'player1' if choice == result else 'player2'
    state['toss_done'] = True
    save_game_state(room.code, state, save_to_db=False)
    _notify(room.code, {"type": "toss_result", "action": "reload"})
    return None


def _do_choose_innings(request, room, role):
    state = get_game_state(room.code) or {}
    if not state.get('toss_done') or state.get('toss_winner') != role:
        return _err('not_toss_winner', 'Only the toss winner chooses.')
    if state.get('innings_chosen'):
        return None
    batting_first = role if request.data.get('battingFirst') else _opponent_role(role)
    state.update({
        'batting_first': batting_first, 'innings': 1, 'round_number': 1,
        'scores': {'player1': 0, 'player2': 0}, 'wickets': {'player1': 0, 'player2': 0},
        'used_by_player1': [], 'used_by_player2': [], 'message': '', 'innings_chosen': True,
    })
    save_game_state(room.code, state, save_to_db=False)
    if room.status != 'live':
        room.status = 'live'
        room.save(update_fields=['status'])
    _notify(room.code, {"type": "innings_chosen", "action": "redirect_game"})
    return None


def _do_play_card(request, room, role):
    code = room.code
    opp = _opponent_role(role)

    try:
        card_id = int(request.data.get('cardId'))
    except (TypeError, ValueError):
        return _err('bad_card', 'Pick a card first.')

    # Read boost and support choices from Unity request
    use_boost = request.data.get('useBoost', False)
    support_type = request.data.get('supportType') or ''

    if support_type not in (
        '',
        'batting_support',
        'pace_support',
        'spin_support'
    ):
        return _err('bad_support', 'Unknown support card.')

    lock_key = f'lock:{code}:play_round'

    if not django_cache.add(lock_key, 1, timeout=3):
        return _err('busy', 'Server busy, try again.', 409)

    try:
        state = get_game_state(code) or {}

        if (
            not state.get('innings_chosen')
            or state.get('game_over')
            or state.get('game_over_pending')
            or state.get('innings_transition')
        ):
            return _err(
                'round_closed',
                'This round is not open for play.'
            )

        innings = state.get('innings', 1)
        rnd = state.get('round_number', 1)

        if rnd > 7:
            return _err(
                'round_closed',
                'This round is not open for play.'
            )

        key = f'{role}_played_round_{innings}_{rnd}'

        if state.get(key) is not None:
            return _err(
                'already_played',
                'You have already played this round.'
            )

        used = state.get(f'used_by_{role}', [])

        if card_id in used:
            return _err(
                'card_used',
                'You already used that card this innings.'
            )

        deck = _deck_for(room, role)

        if deck is None or not DeckCard.objects.filter(
            deck=deck,
            player_card_id=card_id
        ).exists():
            return _err(
                'not_your_card',
                'That card is not in your deck.'
            )

        # BOOST: once per match
        if use_boost and state.get(f'{role}_boost_used'):
            return _err(
                'boost_used',
                'You have already used your boost.'
            )

        if use_boost:
            state[f'{role}_boost_used'] = True
            state[f'{role}_boost_active'] = True

        # SUPPORT: once per match, active for 3 rounds
        if support_type and not state.get(f'{role}_support_used'):
            state[f'{role}_support'] = {
                'type': support_type,
                'from_round': rnd,
                'until_round': rnd + 3
            }
            state[f'{role}_support_used'] = True

        # Save selected card
        state[key] = card_id
        used.append(card_id)
        state[f'used_by_{role}'] = used

        save_game_state(code, state, save_to_db=False)

        _notify(code, {
            "type": "card_played",
            "by_role": role,
            "action": "reload_if_waiting"
        })

        # Check whether opponent has also played
        after = get_game_state(code) or {}

        if after.get(f'{opp}_played_round_{innings}_{rnd}') is not None:

            batting_first = after.get('batting_first', 'player1')

            batting_team = (
                batting_first
                if innings == 1
                else _opponent_role(batting_first)
            )

            bowling_team = _opponent_role(batting_team)

            batter_card = PlayerCard.objects.get(
                id=after[
                    f'{batting_team}_played_round_{innings}_{rnd}'
                ]
            )

            bowler_card = PlayerCard.objects.get(
                id=after[
                    f'{bowling_team}_played_round_{innings}_{rnd}'
                ]
            )

            updated = game_engine.resolve_round(
                after,
                innings,
                rnd,
                batting_team,
                batting_first,
                batter_card,
                bowler_card
            )

            over = updated.get('game_over', False)
            pend = updated.get('game_over_pending', False)
            trans = bool(updated.get('innings_transition'))

            save_game_state(
                code,
                updated,
                save_to_db=over or pend or trans
            )

            if over:
                _notify(code, {
                    "type": "game_over",
                    "action": "redirect_result"
                })

            elif trans or pend:
                _notify(code, {
                    "type": "innings_over",
                    "action": "reload"
                })

            else:
                _notify(code, {
                    "type": "round_result",
                    "round": rnd,
                    "message": updated.get('message', ''),
                    "action": "reload"
                })

    finally:
        django_cache.delete(lock_key)

    return None



def _do_post_boost(request, room, role):
    code = room.code
    probe = get_game_state(code) or {}
    innings = probe.get('innings', 1)
    rnd = probe.get('round_number', 1) - 1
    if rnd < 1:
        return _err('window_closed', 'No round to boost.')
    lock_key = f'lock:{code}:boost_{innings}_{rnd}'
    if not django_cache.add(lock_key, 1, timeout=3):
        return _err('busy', 'Server busy, try again.', 409)
    try:
        state = get_game_state(code) or {}
        if state.get('innings', 1) != innings or state.get('round_number', 1) - 1 != rnd:
            return _err('window_closed', 'The boost window has closed.')
        started = state.get(f'boost_window_started_{innings}_{rnd}', 0)
        elapsed = (_time.time() - started) if started else 999
        snap = state.get(f'round_snapshot_{innings}_{rnd}') or {}
        own_triggered = bool(
            (snap.get('batter_ability_triggered') and snap.get('batter_role') == role)
            or (snap.get('bowler_ability_triggered') and snap.get('bowler_role') == role)
        )
        clicks = state.get(f'round_boost_clicks_{innings}_{rnd}', []) or []
        can_use = (state.get(f'boost_window_open_{innings}_{rnd}', False)
                   and elapsed <= game_engine.BOOST_WINDOW_SECONDS + POST_BOOST_GRACE
                   and not state.get(f'{role}_post_boost_used', False)
                   and role not in clicks and not own_triggered)
        if not can_use:
            return _err('cannot_boost', 'Boost is not available.')
        bonus = 10 if len(clicks) == 0 else 5
        clicks.append(role)
        state[f'round_boost_clicks_{innings}_{rnd}'] = clicks
        state[f'{role}_post_boost_used'] = True
        save_game_state(code, state, save_to_db=False)
        state = game_engine.recalculate_round_with_boost(state, innings, rnd, role, bonus)
        save_game_state(code, state, save_to_db=bool(
            state.get('game_over') or state.get('game_over_pending') or state.get('innings_transition')))
        _notify(code, {"type": "boost_applied", "round": rnd,
                       "message": state.get('message', ''), "action": "reload"})
    finally:
        django_cache.delete(lock_key)
    return None


def _do_continue_innings(request, room, role):
    code = room.code
    lock_key = f'lock:{code}:transition'
    if not django_cache.add(lock_key, 1, timeout=3):
        return _err('busy', 'Server busy, try again.', 409)
    try:
        state = get_game_state(code) or {}
        if _boost_info(state, role)['must_wait']:
            return _err('wait_for_boost', 'The boost window is still open.', 409)
        transition = state.get('innings_transition')
        if not transition and state.get('innings', 1) != 2:
            return _err('no_break', 'There is no innings break.')
        state[f'{role}_viewing_innings2'] = True
        if state.get('innings', 1) == 1 and transition:
            state.update({
                'target': transition['target'], 'innings': 2, 'round_number': 1,
                'used_by_player1': [], 'used_by_player2': [],
                'player1_support': None, 'player2_support': None,
                'last_batter': None, 'last_bowler': None, 'message': '',
            })
            state.pop('innings_transition', None)
        save_game_state(code, state, save_to_db=True)
    finally:
        django_cache.delete(lock_key)
    return None


def _do_continue_result(request, room, role):
    code = room.code
    lock_key = f'lock:{code}:transition'
    if not django_cache.add(lock_key, 1, timeout=3):
        return _err('busy', 'Server busy, try again.', 409)
    try:
        state = get_game_state(code) or {}
        if not (state.get('game_over') or state.get('game_over_pending')):
            return _err('not_over', 'The match is not over yet.')
        if _boost_info(state, role)['must_wait']:
            return _err('wait_for_boost', 'The boost window is still open.', 409)
        state[f'{role}_viewing_result'] = True
        if state.get('game_over_pending'):
            state['game_over'] = True
            state.pop('game_over_pending', None)
        save_game_state(code, state, save_to_db=True)
        _finalize_room(room, state)
        if state.get('player1_viewing_result') and state.get('player2_viewing_result'):
            delete_game_state(code)
    finally:
        django_cache.delete(lock_key)
    return None


def _leave(room, role):
    code = room.code
    if not room.player2_id:
        if role == 'player1' and room.tournament_id is None:
            room.delete()
        return Response({'success': True, 'left': True})
    state = get_game_state(code) or {}
    if not state.get('game_over'):
        state['game_over'] = True
        state['winner'] = _opponent_role(role)
        state['exit_by'] = role
        state[f'{role}_viewing_result'] = True
        save_game_state(code, state, save_to_db=True)
        _finalize_room(room, state)
        _notify(code, {"type": "player_exit", "exited_by": role,
                       "winner": _opponent_role(role), "game_over": True})
    else:
        state[f'{role}_viewing_result'] = True
        save_game_state(code, state, save_to_db=True)
        if state.get('player1_viewing_result') and state.get('player2_viewing_result'):
            delete_game_state(code)
    return Response({'success': True, 'left': True})


_ACTIONS = {
    'toss': _do_toss,
    'choose_innings': _do_choose_innings,
    'play_card': _do_play_card,
    'post_boost': _do_post_boost,
    'continue_innings': _do_continue_innings,
    'continue_result': _do_continue_result,
}


@_api('POST')
def mobile_room_action(request, code):
    room = get_object_or_404(GameRoom, code=code.upper())
    role = _my_role(request, room)
    if role is None:
        return _err('not_in_room', 'You are not in this room.', 403)
    action = request.data.get('action')
    if action == 'leave':
        return _leave(room, role)
    handler = _ACTIONS.get(action)
    if handler is None:
        return _err('bad_action', 'Unknown action.')
    error = handler(request, room, role)
    if error is not None:
        return error
    room.refresh_from_db()
    return Response(_payload(room, role))


MAX_MAIN = 9


def _deck_err(error, message, http=400):
    return Response({'success': False, 'error': error, 'message': message}, status=http)


def _card(c, prize_ids):
    return {
        'id': c.id, 'name': c.name, 'team': c.team.name if c.team else '',
        'batting': c.batting, 'bowling': c.bowling, 'runs': c.runs,
        'ability': c.ability, 'isSpinner': c.is_spinner, 'weightage': c.weightage,
        'image': c.image.name.split('/')[-1] if c.image else '',
        'isPrize': c.id in prize_ids,
    }


def _editor_payload(user, deck):
    prize_ids = set(UserPrizeCard.objects.filter(user=user).values_list('player_card_id', flat=True))
    assigned_prize_ids = set(UserPrizeCard.objects.values_list('player_card_id', flat=True))

    current = [dc.player_card for dc in
               DeckCard.objects.filter(deck=deck).select_related('player_card__team').order_by('player_card_id')]
    current_ids = {c.id for c in current}

    available_main = (PlayerCard.objects.filter(team=deck.team)
                      .exclude(id__in=current_ids).exclude(id__in=assigned_prize_ids)
                      .select_related('team').order_by('id'))
    prize_rows = (UserPrizeCard.objects.filter(user=user)
                  .filter(Q(deck=None) | Q(deck=deck))
                  .exclude(player_card_id__in=current_ids)
                  .select_related('player_card__team'))

    return {
        'success': True,
        'deck': {
            'id': deck.id, 'name': deck.name, 'teamName': deck.team.name,
            'isActive': deck.is_active,
            'totalWeightage': sum(c.weightage for c in current),
            'maxWeightage': MAX_WEIGHTAGE,
        },
        'mainCount': sum(1 for c in current if c.id not in prize_ids),
        'maxMain': MAX_MAIN,
        'current': [_card(c, prize_ids) for c in current],
        'availableMain': [_card(c, prize_ids) for c in available_main],
        'availablePrize': [_card(r.player_card, prize_ids) for r in prize_rows],
    }


@api_view(['GET'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def mobile_deck_detail(request, deck_id):
    deck = get_object_or_404(UserDeck, id=deck_id, user=request.user)
    return Response(_editor_payload(request.user, deck))


@api_view(['POST'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def mobile_deck_edit(request, deck_id):
    deck = get_object_or_404(UserDeck, id=deck_id, user=request.user)
    action = request.data.get('action')
    try:
        card = PlayerCard.objects.get(id=int(request.data.get('cardId')))
    except (TypeError, ValueError, PlayerCard.DoesNotExist):
        return _deck_err('bad_card', 'Card not found.')

    prize_ids = set(UserPrizeCard.objects.filter(user=request.user).values_list('player_card_id', flat=True))
    assigned_prize_ids = set(UserPrizeCard.objects.values_list('player_card_id', flat=True))
    is_prize = card.id in prize_ids

    current = list(DeckCard.objects.filter(deck=deck).select_related('player_card'))
    current_ids = {dc.player_card_id for dc in current}
    total = sum(dc.player_card.weightage for dc in current)
    main_count = sum(1 for dc in current if dc.player_card_id not in prize_ids)

    if action == 'add':
        if card.id in current_ids:
            return _deck_err('already_in_deck', 'Card already in deck!')
        if is_prize:
            upc = UserPrizeCard.objects.filter(user=request.user, player_card=card).first()
            if upc.deck_id not in (None, deck.id):
                return _deck_err('prize_in_use', f'{card.name} is already used in your other deck.')
        else:
            if card.team_id != deck.team_id or card.id in assigned_prize_ids:
                return _deck_err('not_available', f'{card.name} is not available for this deck.')
            if main_count >= MAX_MAIN:
                return _deck_err('max_main', 'Max 9 main cards allowed!')
        if total + card.weightage > MAX_WEIGHTAGE:
            return _deck_err('too_heavy', f'Adding {card.name} exceeds weightage limit of 32!')
        DeckCard.objects.get_or_create(deck=deck, player_card=card)
        if is_prize:
            UserPrizeCard.objects.filter(user=request.user, player_card=card).update(deck=deck)

    elif action == 'remove':
        DeckCard.objects.filter(deck=deck, player_card=card).delete()
        if is_prize:
            UserPrizeCard.objects.filter(user=request.user, player_card=card).update(deck=None)
    else:
        return _deck_err('bad_action', 'Unknown action.')

    return Response(_editor_payload(request.user, deck))


@api_view(['GET'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def mobile_teams(request):
    taken = UserDeck.objects.filter(user=request.user).values_list('team_id', flat=True)
    teams = Team.objects.exclude(id__in=list(taken)).order_by('name')
    return Response({'success': True, 'teams': [{'id': t.id, 'name': t.name} for t in teams]})


@api_view(['POST'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def mobile_create_deck(request):
    if UserDeck.objects.filter(user=request.user).count() >= 2:
        return _deck_err('max_decks', 'You can only have 2 decks.')
    try:
        team = Team.objects.get(id=int(request.data.get('teamId')))
    except (TypeError, ValueError, Team.DoesNotExist):
        return _deck_err('bad_team', 'Team not found.')
    if UserDeck.objects.filter(user=request.user, team=team).exists():
        return _deck_err('team_taken', f'You already have a deck for {team.name}.')

    with transaction.atomic():
        deck = UserDeck.objects.create(user=request.user, team=team, name=f"{team.name} Deck")
        DeckCard.objects.bulk_create([
            DeckCard(deck=deck, player_card=p) for p in PlayerCard.objects.filter(team=team)
        ])
        if not UserDeck.objects.filter(user=request.user, is_active=True).exists():
            deck.is_active = True          # first deck becomes active automatically
            deck.save()
    return Response({'success': True, 'deckId': deck.id}, status=status.HTTP_201_CREATED)