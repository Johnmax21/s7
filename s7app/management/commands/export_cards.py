import json
from django.core.management.base import BaseCommand
from s7app.models import PlayerCard, UserPrizeCard


class Command(BaseCommand):
    help = "Export all player cards to cards.json for the Unity app"

    def handle(self, *args, **opts):
        prize_ids = set(UserPrizeCard.objects.values_list('player_card_id', flat=True))
        cards = [{
            "id": c.id,
            "name": c.name,
            "team": c.team.name if c.team else "",
            "batting": c.batting,
            "bowling": c.bowling,
            "runs": c.runs,
            "ability": c.ability,
            "isSpinner": c.is_spinner,
            "weightage": c.weightage,
            "image": c.image.name.split('/')[-1] if c.image else "",
            "isPrize": c.id in prize_ids,
        } for c in PlayerCard.objects.select_related('team').all()]
        with open('cards.json', 'w') as f:
            json.dump({"cards": cards}, f, indent=2)
        self.stdout.write(f"Exported {len(cards)} cards")