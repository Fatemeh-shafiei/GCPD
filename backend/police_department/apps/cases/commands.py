# cases/management/commands/update_wanted_status.py
from django.core.management.base import BaseCommand
from django.utils import timezone
from cases.models import Suspect


class Command(BaseCommand):
    help = 'Update wanted status and scores for suspects (run daily)'

    def handle(self, *args, **kwargs):
        suspects = Suspect.objects.filter(status__in=[
            Suspect.Status.WANTED, 
            Suspect.Status.INTENSE_WANTED
        ])
        updated = 0
        
        for suspect in suspects:
            days_wanted = (timezone.now() - suspect.created_at).days
            suspect.wanted_score = days_wanted * suspect.crime_level
            
            if (suspect.status == Suspect.Status.WANTED and days_wanted >= 30):
                suspect.transition_to(Suspect.Status.INTENSE_WANTED)
            else:
                suspect.save(update_fields=['wanted_score', 'updated_at'])
            
            updated += 1
            self.stdout.write(f"Updated suspect {suspect.id}")
        
        self.stdout.write(self.style.SUCCESS(f"Updated {updated} suspects"))