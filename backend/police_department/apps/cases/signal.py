# apps/cases/signal.py - Better version
from django.db.models.signals import post_save
from django.dispatch import receiver
from apps.complaints.models import Complaint
from django.db import transaction
from apps.cases.models import ComplaintCase, BaseCase, Suspect
from django.core.exceptions import ValidationError

# Better signal - Only on status change
@receiver(post_save, sender=Complaint)
def create_case_from_approved_complaint(sender, instance, created, **kwargs):
    if created:
        return

    if instance.status != Complaint.Status.CASE_CREATED:
        return

    # idempotent by design: create_from_complaint raises if already exists
    try:
        with transaction.atomic():
            ComplaintCase.create_from_complaint(instance)
    except ValidationError:
        return


@receiver(post_save, sender=Suspect)
def move_case_to_pretrial_when_all_suspects_arrested(sender, instance, **kwargs):
    """
    Move case to pre-trial preparation once all suspects of the case are arrested.

    This keeps the case workflow in sync with suspect-level progress.
    """
    if instance.status != Suspect.Status.ARRESTED:
        return

    suspects_qs = sender.objects.filter(case=instance.case)
    if not suspects_qs.exists():
        return

    all_arrested = not suspects_qs.exclude(status=Suspect.Status.ARRESTED).exists()
    if not all_arrested:
        return

    if instance.case.status == BaseCase.Status.PRE_TRIAL_PREPARATION:
        return

    BaseCase.objects.filter(pk=instance.case_id).update(status=BaseCase.Status.PRE_TRIAL_PREPARATION)
