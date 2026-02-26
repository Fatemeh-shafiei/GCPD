from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils import timezone

from apps.complaints.models import Complaint
from apps.cases.models import ComplaintCase  # adjust if your model name differs


User = get_user_model()


class CaseCreationFromComplaintSignalTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="submitter",
            email="submitter@test.com",
            password="testpass123",
        )

    def _make_complaint(self, status=Complaint.Status.UNDER_OFFICER_REVIEW):
        return Complaint.objects.create(
            submitter=self.user,
            text="Test complaint",
            location="Test location",
            occurred_at=timezone.now(),
            status=status,
        )

    def test_case_created_when_complaint_becomes_case_created(self):
        complaint = self._make_complaint(status=Complaint.Status.UNDER_OFFICER_REVIEW)

        # Move complaint to CASE_CREATED (this should trigger the post_save signal)
        complaint.transition_to(Complaint.Status.CASE_CREATED)

        self.assertTrue(
            ComplaintCase.objects.filter(complaint=complaint).exists(),
            "Expected a ComplaintCase to be created when complaint reaches CASE_CREATED",
        )
        print("ComplaintCase count after CASE_CREATED save:", ComplaintCase.objects.filter(complaint=complaint).count())


    def test_case_not_created_for_other_statuses(self):
        complaint = self._make_complaint(status=Complaint.Status.UNDER_OFFICER_REVIEW)

        # Saving without reaching CASE_CREATED should not create a case
        complaint.text = "Updated"
        complaint.save()

        self.assertFalse(
            ComplaintCase.objects.filter(complaint=complaint).exists(),
            "Did not expect a case unless complaint status is CASE_CREATED",
        )

    def test_signal_is_idempotent_case_created_only_once(self):
        complaint = self._make_complaint(status=Complaint.Status.UNDER_OFFICER_REVIEW)

        complaint.transition_to(Complaint.Status.CASE_CREATED)
        self.assertEqual(
            ComplaintCase.objects.filter(complaint=complaint).count(),
            1,
            "Expected exactly one case after first transition",
        )

        # Save again (signal will run, but must not create a second case)
        complaint.location = "Another location"
        complaint.save()

        self.assertEqual(
            ComplaintCase.objects.filter(complaint=complaint).count(),
            1,
            "Expected still exactly one case after subsequent saves",
        )