# apps/board/signals.py - Fixed version
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.db import transaction
from django.core.exceptions import ValidationError
from apps.cases.models import ComplaintCase, CrimeSceneCase  # ✅ Import child models
from django.db.models.signals import pre_save, post_save
from .models import Board


# Store old detective value before save
@receiver(pre_save, sender=ComplaintCase)
@receiver(pre_save, sender=CrimeSceneCase)
def capture_old_detective(sender, instance, **kwargs):
    if instance.pk:
        try:
            instance._old_detective = sender.objects.get(pk=instance.pk).detective
        except sender.DoesNotExist:
            instance._old_detective = None
    else:
        instance._old_detective = None


@receiver(post_save, sender=ComplaintCase)
@receiver(post_save, sender=CrimeSceneCase)
def create_board_for_case(sender, instance, created, **kwargs):
    if created:
        return

    old_detective = getattr(instance, '_old_detective', None)
    new_detective = instance.detective

    # Only fire when detective transitions from None → assigned
    if old_detective is None and new_detective is not None:
        if not Board.objects.filter(case=instance).exists():
            try:
                with transaction.atomic():
                    Board.create_for_case(instance)
            except Exception as e:
                print(f"Error creating board: {e}")