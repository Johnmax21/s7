"""
s7app/views/mobile_decks.py: token-authenticated deck endpoints for the Unity app.
"""
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.authentication import TokenAuthentication
from rest_framework.decorators import (
    api_view, authentication_classes, permission_classes
)
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from django.db import transaction
from django.db.models import Q

from ..models import DeckCard, PlayerCard, Team, UserDeck, UserPrizeCard
MAX_WEIGHTAGE = 32


@api_view(['GET'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def mobile_decks(request):
    decks = (
        UserDeck.objects.filter(user=request.user)
        .select_related('team')
        .prefetch_related('deckcard_set__player_card')
    )
    prize_ids = set(
        UserPrizeCard.objects.filter(user=request.user)
        .values_list('player_card_id', flat=True)
    )

    out = []
    for deck in decks:
        cards = []
        total = 0
        for dc in deck.deckcard_set.all():
            c = dc.player_card
            total += c.weightage
            cards.append({
                'id': c.id,
                'name': c.name,
                'batting': c.batting,
                'bowling': c.bowling,
                'runs': c.runs,
                'ability': c.ability,
                'isSpinner': c.is_spinner,
                'weightage': c.weightage,
                'image': c.image.name.split('/')[-1] if c.image else '',
                'isPrize': c.id in prize_ids,
            })
        out.append({
            'id': deck.id,
            'name': deck.name,
            'teamName': deck.team.name,
            'isActive': deck.is_active,
            'totalWeightage': total,
            'maxWeightage': MAX_WEIGHTAGE,
            'cards': cards,
        })

    return Response({'success': True, 'decks': out})


@api_view(['POST'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def mobile_set_active_deck(request, deck_id):
    deck = get_object_or_404(UserDeck, id=deck_id, user=request.user)
    UserDeck.objects.filter(user=request.user).update(is_active=False)
    deck.is_active = True
    deck.save()
    return Response({'success': True})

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