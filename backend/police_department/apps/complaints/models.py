# complaints/models.py
from django.conf import settings
from django.db import models
from django.core.exceptions import ValidationError


class Complaint(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "pending"
        UNDER_CADET_REVIEW = "under_cadet_review", "under_cadet_review"
        RETURNED_TO_COMPLAINANT = "returned_to_complainant", "returned_to_complainant"
        UNDER_OFFICER_REVIEW = "under_officer_review", "under_officer_review"
        CASE_CREATED = "case_created", "case_created"
        CLOSED = "closed", "closed"

    # allowed transitions (state machine)
    ALLOWED_TRANSITIONS = {
        Status.PENDING: {
            Status.UNDER_CADET_REVIEW,
        },
        Status.UNDER_CADET_REVIEW: {
            Status.RETURNED_TO_COMPLAINANT,
            Status.CLOSED,
            Status.UNDER_OFFICER_REVIEW,
        },
        Status.RETURNED_TO_COMPLAINANT: {
            Status.UNDER_CADET_REVIEW,
        },
        Status.UNDER_OFFICER_REVIEW: {
            Status.UNDER_CADET_REVIEW,
            Status.CASE_CREATED,
        },
        Status.CASE_CREATED: {
            Status.CLOSED,
        },
        Status.CLOSED: set(),
    }

    class Meta: 
        permissions = [
            ("complaints.review_complaint", "Can review complaints"),
            ("complaints.edit_complaint", "Can edit complaints"),
            ("complaints.submit_complaint", "Can submit complaints"),

        ]
    
    submitter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="complaints_submitted",
    )
    
    complainants_nationalids = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name="complaints_as_complainant",
        blank=True,
    )

    text = models.TextField()
    location = models.CharField(max_length=255)
    occurred_at = models.DateTimeField()

    status = models.CharField(
        max_length=32,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )

    review_count = models.PositiveIntegerField(default=0)

    assigned_cadet = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="complaints_assigned_as_cadet",
    )

    assigned_officer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="complaints_assigned_as_officer",
    )

    rejection_reasons = models.JSONField(default=list, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # SAFE status transition method
    def transition_to(self, new_status: str):
        new_status = self.Status(new_status)

        allowed = self.ALLOWED_TRANSITIONS.get(self.status, set())
        if new_status not in allowed:
            raise ValidationError(
                f"Invalid status transition: {self.status} → {new_status}"
            )

        self.status = new_status
        self.save(update_fields=["status", "updated_at"])

    # optional helper
    def can_transition_to(self, new_status: str) -> bool:
        try:
            new_status = self.Status(new_status)
        except ValueError:
            return False
        return new_status in self.ALLOWED_TRANSITIONS.get(self.status, set())

    def __str__(self):
        return f"Complaint #{self.pk} [{self.status}]"