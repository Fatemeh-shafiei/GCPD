# complaints/models.py
from django.conf import settings
from django.db import models, transaction
from django.core.exceptions import ValidationError


class Complaint(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "pending"
        UNDER_CADET_REVIEW = "under_cadet_review", "under_cadet_review"
        RETURNED_TO_COMPLAINANT = "returned_to_complainant", "returned_to_complainant"
        UNDER_OFFICER_REVIEW = "under_officer_review", "under_officer_review"
        CASE_CREATED = "case_created", "case_created"
        CLOSED = "closed", "closed"
        DISCARDED = "discarded", "discarded"

    # Maximum number of times a complaint can be returned before being discarded
    MAX_REJECTION_COUNT = 3

    # allowed transitions (state machine)
    ALLOWED_TRANSITIONS = {
        Status.PENDING: {
            Status.UNDER_CADET_REVIEW,
        },
        Status.UNDER_CADET_REVIEW: {
            Status.RETURNED_TO_COMPLAINANT,
            Status.UNDER_OFFICER_REVIEW,
        },
        Status.RETURNED_TO_COMPLAINANT: {
            Status.UNDER_CADET_REVIEW,
            Status.DISCARDED,
        },
        Status.UNDER_OFFICER_REVIEW: {
            Status.UNDER_CADET_REVIEW,
            Status.CASE_CREATED,
        },
        Status.CASE_CREATED: {
            Status.CLOSED,
        },
        Status.CLOSED: set(),
        Status.DISCARDED: set(),
    }

    class Meta:
        permissions = [
            ("review_complaint", "Can review complaints"),
            ("edit_complaint", "Can edit complaints"),
            ("submit_complaint", "Can submit complaints"),
        ]

    submitter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="complaints_submitted",
    )

    complainants = models.ManyToManyField(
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

    # Track how many times the complaint has been returned
    rejection_count = models.PositiveIntegerField(default=0)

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

    # Store rejection notes/feedback from cadet/officer
    rejection_notes = models.JSONField(default=list, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def increment_rejection_count(self):
        """Increment rejection count and return True if max reached."""
        self.rejection_count += 1
        return self.rejection_count >= self.MAX_REJECTION_COUNT

    @transaction.atomic
    def transition_to(self, new_status: str, rejection_note: str = None):
        """
        Transition to a new status with optional rejection note.
        If transitioning to RETURNED_TO_COMPLAINANT, increments rejection_count.
        If rejection_count reaches MAX_REJECTION_COUNT, transitions to DISCARDED.
        Stores rejection notes for both cadet and officer rejections.
        """
        new_status = self.Status(new_status)

        # Check if complaint is already discarded
        if self.status == self.Status.DISCARDED:
            raise ValidationError("Cannot transition a discarded complaint.")

        # Store rejection note if provided (for both cadet and officer rejections)
        if rejection_note:
            self.rejection_notes.append({
                "note": rejection_note,
                "status": self.status,  # Store the status BEFORE transition
                "timestamp": self.updated_at.isoformat(),
            })

        # Handle rejection count for returned complaints
        if new_status == self.Status.RETURNED_TO_COMPLAINANT:
            is_max_reached = self.increment_rejection_count()
            if is_max_reached:
                # Auto-discard if max rejections reached
                new_status = self.Status.DISCARDED
                self.status = new_status  # Update in-memory status
                self.save(update_fields=["rejection_count", "rejection_notes", "status", "updated_at"])
                return  # Exit early, no further transition needed
            else:
                self.save(update_fields=["rejection_count", "rejection_notes", "updated_at"])
        elif rejection_note:
            # For officer returns (to under_cadet_review), just save the note
            self.save(update_fields=["rejection_notes", "updated_at"])

        # Validate transition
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

    def is_discarded(self) -> bool:
        """Check if complaint has been discarded due to max rejections."""
        return self.status == self.Status.DISCARDED or self.rejection_count >= self.MAX_REJECTION_COUNT

    def clean(self):
        """Ensure assigned cadet and officer are never the submitter or a complainant."""
        super().clean()
        complainant_ids = set(self.complainants.values_list("id", flat=True))
        forbidden = complainant_ids | {self.submitter_id} if self.submitter_id else complainant_ids
        if self.assigned_cadet_id and self.assigned_cadet_id in forbidden:
            raise ValidationError(
                {"assigned_cadet": "Assigned cadet cannot be the submitter or a complainant."}
            )
        if self.assigned_officer_id and self.assigned_officer_id in forbidden:
            raise ValidationError(
                {"assigned_officer": "Assigned officer cannot be the submitter or a complainant."}
            )

    def __str__(self):
        return f"Complaint #{self.pk} [{self.status}] (rejections: {self.rejection_count})"