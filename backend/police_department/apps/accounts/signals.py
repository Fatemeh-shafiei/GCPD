# apps/accounts/signals.py
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from .models import User


@receiver(pre_save, sender=User)
def sync_user_group_on_role_change(sender, instance, **kwargs):
    """When main_role changes, update the user's group membership."""
    if not instance.pk:
        return  # new user, handled in serializer

    try:
        old = User.objects.get(pk=instance.pk)
    except User.DoesNotExist:
        return

    if old.main_role_id != instance.main_role_id:
        # defer the group update to post_save so instance.pk is guaranteed saved
        instance._role_changed = True


@receiver(post_save, sender=User)
def apply_group_on_role_change(sender, instance, **kwargs):
    if not getattr(instance, "_role_changed", False):
        return
    instance._role_changed = False

    if instance.main_role and instance.main_role.group:
        instance.groups.set([instance.main_role.group])
    else:
        instance.groups.clear()