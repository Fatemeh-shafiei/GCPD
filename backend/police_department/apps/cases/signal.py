# apps/cases/signal.py - Better version
from django.db.models.signals import post_save
from django.dispatch import receiver
from apps.complaints.models import Complaint
from django.db import transaction
from apps.cases.models import ComplaintCase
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
