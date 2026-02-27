from django.utils import timezone
from django.db.models.signals import pre_save, post_save
from django.dispatch import receiver
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.contrib.auth import get_user_model

from .models import Interrogation
from apps.cases.models import BaseCase, Suspect
from apps.trials.models import Trial


def _pick_random_judge():
    """
    Pick a random active user who is a Judge by main role or group membership.
    Returns None if no judge is available.
    """
    User = get_user_model()
    return (
        User.objects.filter(is_active=True)
        .filter(Q(main_role__name__iexact="Judge") | Q(groups__name__iexact="Judge"))
        .distinct()
        .order_by("?")
        .first()
    )


def _get_case_suspect_record(interrogation: Interrogation):
    """Return Suspect(case,user) row tied to the interrogation's suspect user."""
    if not interrogation.case_id or not interrogation.suspect_id:
        return None
    return Suspect.objects.filter(case_id=interrogation.case_id, user_id=interrogation.suspect_id).first()


def _transition_suspect_if_needed(suspect_obj: Suspect, new_status: str):
    """Safely transition suspect state when transition is allowed."""
    if not suspect_obj or suspect_obj.status == new_status:
        return
    try:
        suspect_obj.transition_to(new_status)
    except ValidationError:
        # Keep interrogation workflow resilient if suspect transition is not currently valid.
        return


@receiver(post_save, sender=Interrogation)
def move_to_captain_review_when_both_scores_exist(sender, instance, **kwargs):
    """
    Promote interrogation to captain review once both detective and sergeant
    scores have been submitted.
    """
    if (
        instance.status == Interrogation.Status.PENDING
        and
        instance.detective_score is not None
        and instance.sergeant_score is not None
    ):
        sender.objects.filter(pk=instance.pk).update(status=Interrogation.Status.CAPTAIN_REVIEW)


@receiver(post_save, sender=Interrogation)
def move_to_chief_review_after_captain_approval(sender, instance, **kwargs):
    """
    Promote interrogation to chief review when captain approval is submitted.
    The view marks the save with a transient flag so status transitions stay
    centralized in signals.
    """
    if (
        getattr(instance, "_captain_approval_submitted", False)
        and instance.status == Interrogation.Status.CAPTAIN_REVIEW
    ):
        sender.objects.filter(pk=instance.pk).update(status=Interrogation.Status.CHIEF_REVIEW)


@receiver(post_save, sender=Interrogation)
def move_to_approved_after_chief_approval(sender, instance, **kwargs):
    """
    Finalize interrogation after chief approval.
    """
    if (
        getattr(instance, "_chief_approval_submitted", False)
        and instance.status == Interrogation.Status.CHIEF_REVIEW
    ):
        sender.objects.filter(pk=instance.pk).update(status=Interrogation.Status.APPROVED)
        judge = _pick_random_judge()
        trial, created = Trial.objects.get_or_create(
            case_id=instance.case_id,
            defaults={"judge": judge},
        )
        # If trial exists without judge, assign one when available.
        if not created and trial.judge_id is None and judge:
            trial.judge = judge
            trial.save(update_fields=["judge", "updated_at"])
        suspect_obj = _get_case_suspect_record(instance)
        _transition_suspect_if_needed(suspect_obj, Suspect.Status.PRE_TRIAL)


@receiver(post_save, sender=Interrogation)
def finalize_as_acquitted_on_captain_or_chief_rejection(sender, instance, **kwargs):
    """
    If captain/chief rejects interrogation, finish interrogation and acquit suspect.
    """
    captain_reject = (
        getattr(instance, "_captain_rejection_submitted", False)
        and instance.status == Interrogation.Status.CAPTAIN_REVIEW
    )
    chief_reject = (
        getattr(instance, "_chief_rejection_submitted", False)
        and instance.status == Interrogation.Status.CHIEF_REVIEW
    )
    if not (captain_reject or chief_reject):
        return

    sender.objects.filter(pk=instance.pk).update(status=Interrogation.Status.COMPLETED)
    suspect_obj = _get_case_suspect_record(instance)
    _transition_suspect_if_needed(suspect_obj, Suspect.Status.INTERROGATION_ACQUITTED)


@receiver(post_save, sender=Interrogation)
def move_case_to_pretrial_when_all_suspects_interrogated(sender, instance, created, **kwargs):
    """
    Move case to pre-trial preparation once every suspect in the case has a final
    approved interrogation.
    """
    if instance.status != Interrogation.Status.APPROVED:
        return

    suspects_qs = Suspect.objects.filter(case=instance.case)
    if not suspects_qs.exists():
        return

    approved_suspect_ids = sender.objects.filter(
        case=instance.case,
        status=Interrogation.Status.APPROVED,
        suspect_id__isnull=False,
    ).values_list("suspect_id", flat=True).distinct()

    all_suspects_interrogated = not suspects_qs.exclude(user_id__in=approved_suspect_ids).exists()
    if not all_suspects_interrogated:
        return

    if instance.case.status == BaseCase.Status.PRE_TRIAL_PREPARATION:
        return

    BaseCase.objects.filter(pk=instance.case_id).update(status=BaseCase.Status.PRE_TRIAL_PREPARATION)


@receiver(pre_save, sender=Suspect)
def capture_old_suspect_status(sender, instance, **kwargs):
    """Store old suspect status so post-save can detect ARRESTED transitions."""
    if not instance.pk:
        instance._old_status = None
        return
    try:
        instance._old_status = sender.objects.only("status").get(pk=instance.pk).status
    except sender.DoesNotExist:
        instance._old_status = None


@receiver(post_save, sender=Suspect)
def create_interrogation_when_suspect_arrested(sender, instance, **kwargs):
    """
    Automatically create an interrogation when a suspect reaches ARRESTED.

    Idempotent behavior:
    - runs only on transition into ARRESTED (or create with ARRESTED)
    - skips creation if an interrogation for the same case/suspect already exists
    """
    old_status = getattr(instance, "_old_status", None)
    became_arrested = instance.status == Suspect.Status.ARRESTED and old_status != Suspect.Status.ARRESTED
    if not became_arrested:
        return

    if Interrogation.objects.filter(case=instance.case, suspect=instance.user).exists():
        return

    Interrogation.objects.create(
        case=instance.case,
        suspect=instance.user,
        date_time=timezone.now(),
        location=instance.case.location or "Police Department",
        notes=f"Auto-created after suspect arrest for case #{instance.case_id}.",
        status=Interrogation.Status.PENDING,
    )


@receiver(post_save, sender=Interrogation)
def move_suspect_to_pending_when_interrogation_begins(sender, instance, created, **kwargs):
    """
    When interrogation starts (record created), move suspect to pending_interrogation
    and move case to INTERROGATION_STARTED.
    """
    if not created:
        return

    if instance.case_id:
        BaseCase.objects.filter(pk=instance.case_id).exclude(
            status__in=[
                BaseCase.Status.INTERROGATION_STARTED,
                BaseCase.Status.PRE_TRIAL_PREPARATION,
                BaseCase.Status.TRIAL_HELD,
                BaseCase.Status.CLOSED,
            ]
        ).update(status=BaseCase.Status.INTERROGATION_STARTED)

    suspect_obj = _get_case_suspect_record(instance)
    _transition_suspect_if_needed(suspect_obj, Suspect.Status.PENDING_INTERROGATION)
