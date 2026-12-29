import json
from django.core.management.base import BaseCommand
from s7app.models import PlayerCard


class Command(BaseCommand):
    help = "Export all player cards to cards.json for the Unity app"

    def handle(self, *args, **opts):
        cards = [{
            "id": c.id,
            "name": c.name,
            "batting": c.batting,
            "bowling": c.bowling,
            "runs": c.runs,
            "ability": c.ability,
            "isSpinner": c.is_spinner,
            "weightage": c.weightage,
            "image": c.image.name.split('/')[-1] if c.image else "",
        } for c in PlayerCard.objects.all()]
        with open('cards.json', 'w') as f:
            json.dump({"cards": cards}, f, indent=2)
        self.stdout.write(f"Exported {len(cards)} cards")