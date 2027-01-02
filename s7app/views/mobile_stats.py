"""
s7app/views/mobile_stats.py: profile and leaderboard for the Unity app (token auth).
"""
from django.contrib.auth.models import User
from django.db.models import Count, Q
from rest_framework.authentication import TokenAuthentication
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from ..models import GameRoom

LEADERBOARD_LIMIT = 50


@api_view(['GET'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def mobile_profile(request):
    user = request.user
    matches = list(
        GameRoom.objects.filter(status='completed')
        .filter(Q(player1=user) | Q(player2=user))
        .select_related('player1', 'player2', 'player1_deck__team', 'player2_deck__team')
        .order_by('-created_at')
    )

    total = len(matches)
    wins = losses = draws = 0
    deck_usage = {}
    recent = []

    for i, match in enumerate(matches):
        state = match.state or {}
        winner = state.get('winner')
        exit_by = state.get('exit_by')
        my_role = 'player1' if match.player1 == user else 'player2'
        opp_role = 'player2' if my_role == 'player1' else 'player1'
        opponent = match.player2 if my_role == 'player1' else match.player1
        my_deck = match.player1_deck if my_role == 'player1' else match.player2_deck

        if winner == 'Tie':
            draws += 1
        elif winner == my_role:
            wins += 1
        elif winner:
            losses += 1

        if my_deck and my_deck.team:
            deck_usage[my_deck.team.name] = deck_usage.get(my_deck.team.name, 0) + 1

        if i < 5:
            if winner == 'Tie':
                result, cls = 'Draw', 'draw'
            elif winner == my_role:
                result, cls = 'Win', 'win'
            else:
                result, cls = 'Loss', 'loss'
            scores = state.get('scores', {})
            recent.append({
                'code': match.code,
                'opponent': opponent.username if opponent else 'Unknown',
                'result': result, 'resultClass': cls,
                'myScore': scores.get(my_role, 0), 'oppScore': scores.get(opp_role, 0),
                'deckTeam': my_deck.team.name if my_deck and my_deck.team else 'Unknown',
                'date': match.created_at.strftime('%b %d, %Y').upper(),
                'exited': exit_by == my_role,
            })

    deck_stats = [
        {'team': name, 'count': count,
         'percentage': round(count / total * 100, 1) if total else 0}
        for name, count in sorted(deck_usage.items(), key=lambda x: x[1], reverse=True)
    ]

    return Response({
        'success': True,
        'username': user.username,
        'memberSince': user.date_joined.strftime('%b %Y').upper(),
        'totalMatches': total, 'wins': wins, 'losses': losses, 'draws': draws,
        'winPercentage': round(wins / total * 100, 1) if total else 0,
        'deckStats': deck_stats,
        'recentMatches': recent,
    })


@api_view(['GET'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def mobile_leaderboard(request):
    wins = {}
    for role in ('player1', 'player2'):
        rows = (GameRoom.objects.filter(status='completed', state__winner=role)
                .values(role).annotate(n=Count('id')))
        for r in rows:
            uid = r[role]
            if uid is not None:
                wins[uid] = wins.get(uid, 0) + r['n']

    users = list(User.objects.values('id', 'username'))
    board = sorted(users, key=lambda u: (-wins.get(u['id'], 0), u['username'].lower()))

    out, my_pos, my_wins = [], 0, 0
    for pos, u in enumerate(board, start=1):
        w = wins.get(u['id'], 0)
        is_me = u['id'] == request.user.id
        if is_me:
            my_pos, my_wins = pos, w
        if pos <= LEADERBOARD_LIMIT:
            out.append({'position': pos, 'username': u['username'], 'wins': w, 'isMe': is_me})

    return Response({'success': True, 'rows': out, 'myPosition': my_pos,
                     'myWins': my_wins, 'totalPlayers': len(board)})