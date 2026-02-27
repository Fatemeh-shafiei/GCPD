from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class Trial(models.Model):
    class Status(models.TextChoices):
        SCHEDULED = "scheduled", "Scheduled"
        IN_PROGRESS = "in_progress", "In Progress"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    case = models.OneToOneField(
        "cases.BaseCase",
        on_delete=models.PROTECT,
        related_name="trial",
    )
    judge = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="trials_as_judge",
    )

    courtroom = models.CharField(max_length=128, blank=True, default="")
    scheduled_at = models.DateTimeField(null=True, blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    summary = models.TextField(blank=True, default="")

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.SCHEDULED,
        db_index=True,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "scheduled_at"]),
            models.Index(fields=["judge", "status"]),
        ]
        permissions = [
            ("schedule_trial", "Can schedule trial"),
            ("manage_trial", "Can manage trial lifecycle"),
            ("decide_trial", "Can decide trial verdicts"),
            ("view_trial_dossier", "Can view full trial case dossier"),
        ]

    def __str__(self):
        return f"Trial #{self.pk} for Case #{self.case_id} ({self.status})"

    def clean(self):
        super().clean()
        if self.started_at and self.scheduled_at and self.started_at < self.scheduled_at:
            raise ValidationError({"started_at": "started_at cannot be before scheduled_at."})
        if self.ended_at and self.started_at and self.ended_at < self.started_at:
            raise ValidationError({"ended_at": "ended_at cannot be before started_at."})

    def _all_case_suspects_finalized(self):
        suspects_qs = self.case.suspects.all()
        if not suspects_qs.exists():
            return False
        return not suspects_qs.exclude(
            status__in=[
                suspects_qs.model.Status.TRIAL_ACQUITTED,
                suspects_qs.model.Status.CONVICTED,
            ]
        ).exists()

    def _sync_case_state_on_status_change(self):
        case_model = self.case.__class__

        if self.status == self.Status.IN_PROGRESS:
            if self.case.status not in [self.case.Status.TRIAL_HELD, self.case.Status.CLOSED]:
                new_status = self.case.Status.TRIAL_HELD
                case_model.objects.filter(pk=self.case_id).update(
                    status=new_status,
                    updated_at=timezone.now(),
                )
                self.case.status = new_status
            return

        if self.status == self.Status.COMPLETED and self._all_case_suspects_finalized():
            if self.case.status != self.case.Status.CLOSED:
                new_status = self.case.Status.CLOSED
                case_model.objects.filter(pk=self.case_id).update(
                    status=new_status,
                    updated_at=timezone.now(),
                )
                self.case.status = new_status

    def save(self, *args, **kwargs):
        old_status = None
        if self.pk:
            try:
                old_status = Trial.objects.only("status").get(pk=self.pk).status
            except Trial.DoesNotExist:
                old_status = None

        update_fields = kwargs.get("update_fields")
        if update_fields is not None:
            update_fields = set(update_fields)

        if self.status == self.Status.IN_PROGRESS and not self.started_at:
            self.started_at = timezone.now()
            if update_fields is not None:
                update_fields.add("started_at")
        if self.status == self.Status.COMPLETED and not self.ended_at:
            self.ended_at = timezone.now()
            if update_fields is not None:
                update_fields.add("ended_at")

        if update_fields is not None:
            kwargs["update_fields"] = list(update_fields)

        super().save(*args, **kwargs)

        if old_status != self.status:
            self._sync_case_state_on_status_change()

    def mark_in_progress(self):
        self.status = self.Status.IN_PROGRESS
        self.save(update_fields=["status", "started_at", "updated_at"])

    def mark_completed(self):
        self.status = self.Status.COMPLETED
        self.save(update_fields=["status", "ended_at", "updated_at"])


class TrialDecision(models.Model):
    class Verdict(models.TextChoices):
        ACQUITTED = "acquitted", "Acquitted"
        CONVICTED = "convicted", "Convicted"

    trial = models.ForeignKey(
        Trial,
        on_delete=models.CASCADE,
        related_name="decisions",
    )
    suspect = models.ForeignKey(
        "cases.Suspect",
        on_delete=models.PROTECT,
        related_name="trial_decisions",
    )
    verdict = models.CharField(max_length=16, choices=Verdict.choices, db_index=True)

    title = models.CharField(max_length=200, blank=True, default="")
    description = models.TextField(blank=True, default="")
    sentence_months = models.PositiveIntegerField(null=True, blank=True)
    notes = models.TextField(blank=True, default="")

    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="trial_decisions_made",
    )
    decided_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        unique_together = [("trial", "suspect")]
        indexes = [
            models.Index(fields=["verdict", "decided_at"]),
            models.Index(fields=["suspect", "verdict"]),
        ]

    def __str__(self):
        return f"Decision #{self.pk} ({self.verdict}) for Suspect #{self.suspect_id}"

    def clean(self):
        super().clean()
        if self.trial_id and self.suspect_id and self.trial.case_id != self.suspect.case_id:
            raise ValidationError({"suspect": "Suspect must belong to the same case as the trial."})

        if self.verdict == self.Verdict.ACQUITTED and self.sentence_months:
            raise ValidationError("Acquitted verdict cannot include sentence.")

    def save(self, *args, **kwargs):
        if not self.decided_at:
            self.decided_at = timezone.now()
        super().save(*args, **kwargs)

        # Sync suspect status to final trial outcome.
        if self.verdict == self.Verdict.CONVICTED:
            new_status = self.suspect.Status.CONVICTED
        else:
            new_status = self.suspect.Status.TRIAL_ACQUITTED
        if self.suspect.status != new_status:
            self.suspect.status = new_status
            self.suspect.save(update_fields=["status", "updated_at"])

        # Auto-complete trial when all case suspects reach final trial outcomes.
        trial = self.trial
        if trial.status != trial.Status.COMPLETED and trial._all_case_suspects_finalized():
            trial.status = trial.Status.COMPLETED
            trial.save(update_fields=["status", "ended_at", "updated_at"])
