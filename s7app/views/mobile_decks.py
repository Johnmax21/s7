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

from ..models import UserDeck, UserPrizeCard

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