from datetime import timezone
from celery import shared_task
from .models import Suspect

@shared_task
def update_wanted_status_and_score():
    suspects = Suspect.objects.filter(
        status__in=[Suspect.Status.WANTED, Suspect.Status.INTENSE_WANTED]
    )
    updated_count = 0
    for suspect in suspects:
        days_wanted = (timezone.now() - suspect.created_at).days
        suspect.wanted_score = days_wanted * suspect.crime_level

        if suspect.status == Suspect.Status.WANTED and days_wanted >= 30:
            suspect.transition_to(Suspect.Status.INTENSE_WANTED)
        else:
            suspect.save(update_fields=['wanted_score', 'updated_at'])

        updated_count += 1

    return f"{updated_count} wanted suspects updated successfully."