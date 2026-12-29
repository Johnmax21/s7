"""
s7app/views/tournament_match_views.py — Fixture creation and joining tournament matches.
"""
import random
import string

from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render

from ..models import GameRoom, Tournament, TournamentMatch, TournamentParticipant
from .room_views import _notify


def _generate_room_code():
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))


# ─── admin: create fixture ──────────────────────────────────────────────────

@staff_member_required
def create_fixture(request, tournament_id):
    tournament = get_object_or_404(Tournament, id=tournament_id)
    participants = TournamentParticipant.objects.filter(tournament=tournament).select_related('user')

    if request.method == 'POST':
        p1 = get_object_or_404(TournamentParticipant, id=request.POST.get('participant1'), tournament=tournament)
        p2 = get_object_or_404(TournamentParticipant, id=request.POST.get('participant2'), tournament=tournament)

        code = _generate_room_code()
        while TournamentMatch.objects.filter(room_code=code).exists():
            code = _generate_room_code()

        fixture = TournamentMatch(
            tournament=tournament,
            round_number=int(request.POST.get('round_number', 1)),
            order=int(request.POST.get('order', 0)),
            participant1=p1,
            participant2=p2,
            room_code=code,
        )
        try:
            fixture.full_clean()
            fixture.save()
            messages.success(request, f'Fixture created: {fixture} (code {fixture.room_code})')
        except ValidationError as e:
            messages.error(request, ' '.join(e.messages))
        return redirect('tournament_detail', tournament_id=tournament.id)

    return render(request, 'tournaments/create_fixture.html', {
        'tournament': tournament,
        'participants': participants,
    })


# ─── join a tournament match room ───────────────────────────────────────────

@login_required
def join_tournament_match(request, match_id):
    match = get_object_or_404(TournamentMatch, id=match_id)

    if match.tournament.status != 'ongoing':
        messages.error(request, "This match isn't live yet.")
        return redirect('tournament_detail', tournament_id=match.tournament_id)

    if request.user.id not in (match.participant1.user_id, match.participant2.user_id):
        messages.error(request, "You're not a participant in this match.")
        return redirect('tournament_detail', tournament_id=match.tournament_id)

    if match.status == 'completed':
        messages.error(request, "This match is already finished.")
        return redirect('tournament_detail', tournament_id=match.tournament_id)

    my_participant = (
        match.participant1 if request.user.id == match.participant1.user_id else match.participant2
    )

    # ── Room doesn't exist yet → I'm first in → I become player1 (= toss caller) ──
    if match.room is None:
        room = GameRoom.objects.create(
            code=match.room_code,
            player1=request.user,
            player1_deck=my_participant.deck,
            status='waiting',
            tournament=match.tournament,
            season=match.tournament.season,
        )
        match.room = room
        match.status = 'live'
        match.save(update_fields=['room', 'status'])
        return redirect('waiting_room', code=room.code)

    room = match.room

    # ── Already in this room (covers leave-and-rejoin) ──
    if request.user.id in (room.player1_id, room.player2_id):
        return redirect('waiting_room', code=room.code)

    # ── Second participant joining ──
    if room.player2_id is None:
        room.player2 = request.user
        room.player2_deck = my_participant.deck
        room.save(update_fields=['player2', 'player2_deck'])

        _notify(room.code, {
            "type":     "player_joined",
            "username": request.user.username,
            "action":   "redirect_toss",
        })
        return redirect('waiting_room', code=room.code)

    messages.error(request, "This room is already full.")
    return redirect('tournament_detail', tournament_id=match.tournament_id)