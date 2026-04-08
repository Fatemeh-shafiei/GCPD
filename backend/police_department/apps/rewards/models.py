import secrets
import string

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from apps.cases.models import Suspect


class Report(models.Model):
    class Status(models.TextChoices):
        PENDING_OFFICER_REVIEW = "pending_officer_review", "Pending Officer Review"
        PENDING_INVESTIGATOR_REVIEW = "pending_investigator_review", "Pending Investigator Review"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    informant = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="reward_reports_as_informant",
    )
    suspect = models.ForeignKey(
        "cases.Suspect",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reward_reports",
    )
    case = models.ForeignKey(
        "cases.BaseCase",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reward_reports",
    )
    status = models.CharField(
        max_length=32,
        choices=Status.choices,
        default=Status.PENDING_OFFICER_REVIEW,
        db_index=True,
    )
    description = models.TextField(blank=True, default="")
    officer_review_note = models.TextField(blank=True, default="")
    investigator_review_note = models.TextField(blank=True, default="")
    info = models.JSONField(
        default=dict,
        blank=True,
        help_text="Additional report data (details, evidence refs, comments, etc.).",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "created_at"]),
            models.Index(fields=["informant", "status"]),
            models.Index(fields=["case", "status"]),
            models.Index(fields=["suspect", "status"]),
        ]
        permissions = [
            ("submit_reward_report", "Can submit reward report"),
            ("view_own_reward_report", "Can view own reward reports"),
            ("edit_own_reward_report", "Can edit own reward reports before review"),
            ("view_reward_report_queue", "Can view reward report review queue"),
            ("review_reward_report", "Can review reward reports (generic)"),
            ("review_reward_report_officer", "Can review reward report as officer"),
            ("review_reward_report_investigator", "Can review reward report as investigator"),
            ("convert_reward_report_to_evidence", "Can convert approved reward report into evidence"),
        ]

    def __str__(self):
        return f"Report #{self.pk} ({self.status})"

    def clean(self):
        super().clean()

        if not self.suspect_id and not self.case_id:
            raise ValidationError("At least one of suspect or case must be set.")

        suspect = None
        if self.suspect_id:
            suspect = Suspect.objects.select_related("case").filter(
                pk=self.suspect_id
            ).first()
            if not suspect:
                raise ValidationError(
                    {"suspect": "No suspect found for the provided suspect ID."}
                )

        if suspect and self.case_id and suspect.case_id != self.case_id:
            raise ValidationError({"case": "Case must match the selected suspect's case."})

        if suspect and not self.case_id:
            self.case = suspect.case

        if not self.description.strip() and not self.info:
            raise ValidationError("Provide at least one of description or info.")


    def transition_to(self, new_status):
        new_status = self.Status(new_status)
        valid = {
            self.Status.PENDING_OFFICER_REVIEW: {self.Status.PENDING_INVESTIGATOR_REVIEW},
            self.Status.PENDING_INVESTIGATOR_REVIEW: {self.Status.APPROVED, self.Status.REJECTED},
            self.Status.APPROVED: set(),
            self.Status.REJECTED: set(),
        }
        if new_status not in valid.get(self.status, set()):
            raise ValidationError(f"Invalid status transition: {self.status} -> {new_status}")
        self.status = new_status
        self.save(update_fields=["status", "updated_at"])


class Reward(models.Model):
    report = models.OneToOneField(
        Report,
        on_delete=models.PROTECT,
        related_name="reward",
    )
    amount = models.BigIntegerField()
    reward_code = models.CharField(max_length=32, unique=True, db_index=True)
    informant_national_id_snapshot = models.CharField(max_length=10, blank=True, default="")
    informant_name_snapshot = models.CharField(max_length=200, blank=True, default="")
    is_active = models.BooleanField(default=True, db_index=True)
    last_validated_at = models.DateTimeField(null=True, blank=True)
    validation_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["is_active", "created_at"]),
            models.Index(fields=["reward_code"]),
        ]
        permissions = [
            ("view_own_reward", "Can view own rewards"),
            ("lookup_reward_by_code", "Can lookup reward by national id and reward code"),
            ("deactivate_reward_code", "Can deactivate reward codes"),
        ]

    def __str__(self):
        return f"Reward #{self.pk} for Report #{self.report_id}"

    def clean(self):
        super().clean()

        if self.amount is not None and self.amount < 0:
            raise ValidationError({"amount": "Reward amount cannot be negative."})

        if self.report_id and self.report.status != Report.Status.APPROVED:
            raise ValidationError({"report": "Reward can only be created for approved reports."})

    def save(self, *args, **kwargs):
        if not self.reward_code:
            self.reward_code = self.generate_reward_code()
        if self.report_id:
            if not self.informant_national_id_snapshot:
                self.informant_national_id_snapshot = self.report.informant.national_id
            if not self.informant_name_snapshot:
                self.informant_name_snapshot = self.report.informant.full_name or self.report.informant.username
        super().save(*args, **kwargs)

    @classmethod
    def generate_reward_code(cls, length=12):
        alphabet = string.ascii_uppercase + string.digits
        for _ in range(20):
            code = "".join(secrets.choice(alphabet) for _ in range(length))
            if not cls.objects.filter(reward_code=code).exists():
                return code
        raise ValidationError("Unable to generate a unique reward code.")

    def register_validation(self):
        self.last_validated_at = timezone.now()
        self.validation_count += 1
        self.save(update_fields=["last_validated_at", "validation_count", "updated_at"])
