from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from apps.complaints.models import Complaint

User = get_user_model()


class ComplaintFlowTests(TestCase):
    """Tests for the complete complaint review flow."""

    def setUp(self):
        self.client = APIClient()

        # Create groups
        self.cadet_group = Group.objects.create(name="cadet")
        self.officer_group = Group.objects.create(name="officer")
        self.complainant_group = Group.objects.create(name="complainant")

        # Create roles
        from apps.accounts.models import Role
        self.cadet_role = Role.objects.create(name="cadet", group=self.cadet_group)
        self.officer_role = Role.objects.create(name="officer", group=self.officer_group)

        # Get permissions
        complaint_ct = ContentType.objects.get_for_model(Complaint)
        self.submit_perm = Permission.objects.get(
            content_type=complaint_ct,
            codename="submit_complaint"
        )
        self.review_perm = Permission.objects.get(
            content_type=complaint_ct,
            codename="review_complaint"
        )
        self.edit_perm = Permission.objects.get(
            content_type=complaint_ct,
            codename="edit_complaint"
        )

        # Add permissions to groups
        self.cadet_group.permissions.add(self.submit_perm, self.review_perm)
        self.officer_group.permissions.add(self.submit_perm, self.review_perm)
        self.complainant_group.permissions.add(self.submit_perm, self.edit_perm)

        # Create complainant user
        self.complainant = User.objects.create_user(
            username="complainant_user",
            password="testpass",
            email="complainant@example.com",
            phone="09123334444",
            national_id="1111111111",
            first_name="Complainant",
            last_name="User",
        )
        self.complainant.groups.add(self.complainant_group)
        self.complainant.user_permissions.add(self.edit_perm)  # resubmit requires edit_complaint
        self.complainant.main_role = self.cadet_role
        self.complainant.save()

        # Create cadet user
        self.cadet = User.objects.create_user(
            username="cadet_user",
            password="testpass",
            email="cadet@example.com",
            phone="09123335555",
            national_id="2222222222",
            first_name="Cadet",
            last_name="User",
        )
        self.cadet.groups.add(self.cadet_group)
        self.cadet.main_role = self.cadet_role
        self.cadet.save()

        # Create officer user
        self.officer = User.objects.create_user(
            username="officer_user",
            password="testpass",
            email="officer@example.com",
            phone="09123336666",
            national_id="3333333333",
            first_name="Officer",
            last_name="User",
        )
        self.officer.groups.add(self.officer_group)
        self.officer.main_role = self.officer_role
        self.officer.save()

        # Authenticate as complainant
        self.client.force_authenticate(user=self.complainant)

    def _create_complaint(self):
        """Helper to create a complaint."""
        url = reverse('complaint-create')
        data = {
            "text": "Test complaint description.",
            "location": "Test Location",
            "occurred_at": timezone.now().isoformat(),
        }
        response = self.client.post(url, data, format='json')
        return response

    def test_complaint_creation_auto_assigns_cadet_and_officer(self):
        """Test that creating a complaint auto-assigns a cadet and officer."""
        response = self._create_complaint()

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIsNotNone(response.data['assigned_cadet'])
        self.assertIsNotNone(response.data['assigned_officer'])

        # Verify assigned users are from correct groups
        complaint = Complaint.objects.get(pk=response.data['id'])
        self.assertIn(self.cadet_group, complaint.assigned_cadet.groups.all())
        self.assertIn(self.officer_group, complaint.assigned_officer.groups.all())

    def test_submitter_and_complainants_never_assigned_as_cadet_or_officer(self):
        """Assigned cadet and officer must never be the submitter or a complainant."""
        # Submitter (self.complainant) has cadet role in setup; must not be assigned
        response = self._create_complaint()
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        complaint = Complaint.objects.get(pk=response.data['id'])
        self.assertNotEqual(
            complaint.assigned_cadet_id,
            complaint.submitter_id,
            "Assigned cadet must not be the submitter.",
        )
        self.assertNotEqual(
            complaint.assigned_officer_id,
            complaint.submitter_id,
            "Assigned officer must not be the submitter.",
        )
        for comp in complaint.complainants.all():
            self.assertNotEqual(
                complaint.assigned_cadet_id,
                comp.id,
                "Assigned cadet must not be a complainant.",
            )
            self.assertNotEqual(
                complaint.assigned_officer_id,
                comp.id,
                "Assigned officer must not be a complainant.",
            )

    def test_complaint_creation_starts_in_pending_status(self):
        """Test that new complaints start in pending status."""
        response = self._create_complaint()

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['status'], 'pending')

    def test_list_user_complaints(self):
        """Test users can list only their own complaints."""
        # Create multiple complaints
        self._create_complaint()
        self._create_complaint()

        url = reverse('complaint-create')
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)
        # All complaints should belong to the user
        for complaint in response.data:
            self.assertEqual(complaint['submitter'], self.complainant.username)

    def test_list_complaints_ordered_by_newest(self):
        """Test complaints are ordered by created_at descending."""
        self._create_complaint()
        import time
        time.sleep(0.1)  # Small delay to ensure different timestamps
        self._create_complaint()

        url = reverse('complaint-create')
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)
        # First should be newer than second
        self.assertGreater(
            response.data[0]['created_at'],
            response.data[1]['created_at']
        )

    def test_user_cannot_see_others_complaints(self):
        """Test users cannot see other users' complaints."""
        # Create another user
        other_user = User.objects.create_user(
            username="other_user",
            password="testpass",
            email="other@example.com",
            phone="09123330000",
            national_id="0000000001",
        )
        other_user.groups.add(self.complainant_group)
        other_user.save()

        # Create complaint as other user
        self.client.force_authenticate(user=other_user)
        url = reverse('complaint-create')
        self.client.post(url, {
            "text": "Other user's complaint.",
            "location": "Test Location",
            "occurred_at": timezone.now().isoformat(),
        }, format='json')

        # Switch back to original user and list
        self.client.force_authenticate(user=self.complainant)
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 0)  # Should not see other user's complaint

    def test_cadet_review_approve_success(self):
        """Test cadet can approve a complaint."""
        # Create complaint
        create_response = self._create_complaint()
        complaint_id = create_response.data['id']

        # Authenticate as cadet
        self.client.force_authenticate(user=self.cadet)

        # Approve complaint
        url = reverse('complaint-cadet-review', kwargs={'pk': complaint_id})
        data = {"action": "approve"}
        response = self.client.post(url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        complaint = Complaint.objects.get(pk=complaint_id)
        self.assertEqual(complaint.status, Complaint.Status.UNDER_OFFICER_REVIEW)

    def test_cadet_review_return_success(self):
        """Test cadet can return a complaint with note."""
        create_response = self._create_complaint()
        complaint_id = create_response.data['id']

        self.client.force_authenticate(user=self.cadet)

        url = reverse('complaint-cadet-review', kwargs={'pk': complaint_id})
        data = {
            "action": "return",
            "rejection_note": "Please provide more details."
        }
        response = self.client.post(url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        complaint = Complaint.objects.get(pk=complaint_id)
        self.assertEqual(complaint.status, Complaint.Status.RETURNED_TO_COMPLAINANT)
#         self.assertEqual(complaint.rejection_count, 1)

    def test_cadet_review_return_requires_note(self):
        """Test that returning a complaint requires a rejection note."""
        create_response = self._create_complaint()
        complaint_id = create_response.data['id']

        self.client.force_authenticate(user=self.cadet)

        url = reverse('complaint-cadet-review', kwargs={'pk': complaint_id})
        data = {"action": "return"}  # No rejection note
        response = self.client.post(url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("rejection_note", response.data)

    def test_cadet_review_approve_requires_officer(self):
        """Test that approving requires an officer to be assigned."""
        create_response = self._create_complaint()
        complaint_id = create_response.data['id']

        # Remove assigned officer
        complaint = Complaint.objects.get(pk=complaint_id)
        complaint.assigned_officer = None
        complaint.save()

        self.client.force_authenticate(user=self.cadet)

        url = reverse('complaint-cadet-review', kwargs={'pk': complaint_id})
        data = {"action": "approve"}
        response = self.client.post(url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("No officer assigned", response.data.get('error', ''))

    def test_officer_review_approve_success(self):
        """Test officer can approve a complaint (converts to case)."""
        create_response = self._create_complaint()
        complaint_id = create_response.data['id']

        # First, cadet approves
        self.client.force_authenticate(user=self.cadet)
        cadet_url = reverse('complaint-cadet-review', kwargs={'pk': complaint_id})
        self.client.post(cadet_url, {"action": "approve"}, format='json')

        # Then officer approves
        self.client.force_authenticate(user=self.officer)
        officer_url = reverse('complaint-officer-review', kwargs={'pk': complaint_id})
        data = {"action": "approve"}
        response = self.client.post(officer_url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        complaint = Complaint.objects.get(pk=complaint_id)
        self.assertEqual(complaint.status, Complaint.Status.CASE_CREATED)

    def test_officer_review_return_success(self):
        """Test officer can return a complaint to cadet."""
        create_response = self._create_complaint()
        complaint_id = create_response.data['id']

        # First, cadet approves
        self.client.force_authenticate(user=self.cadet)
        cadet_url = reverse('complaint-cadet-review', kwargs={'pk': complaint_id})
        self.client.post(cadet_url, {"action": "approve"}, format='json')

        # Then officer returns
        self.client.force_authenticate(user=self.officer)
        officer_url = reverse('complaint-officer-review', kwargs={'pk': complaint_id})
        data = {
            "action": "return",
            "rejection_note": "Needs more investigation."
        }
        response = self.client.post(officer_url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        complaint = Complaint.objects.get(pk=complaint_id)
        self.assertEqual(complaint.status, Complaint.Status.UNDER_CADET_REVIEW)

    def test_officer_review_return_requires_note(self):
        """Test that officer returning requires a rejection note."""
        create_response = self._create_complaint()
        complaint_id = create_response.data['id']

        # First, cadet approves
        self.client.force_authenticate(user=self.cadet)
        cadet_url = reverse('complaint-cadet-review', kwargs={'pk': complaint_id})
        self.client.post(cadet_url, {"action": "approve"}, format='json')

        # Then officer returns without note
        self.client.force_authenticate(user=self.officer)
        officer_url = reverse('complaint-officer-review', kwargs={'pk': complaint_id})
        data = {"action": "return"}
        response = self.client.post(officer_url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("rejection_note", response.data)

    def test_complainant_resubmit_success(self):
        """Test complainant can resubmit a returned complaint."""
        create_response = self._create_complaint()
        complaint_id = create_response.data['id']

        # Cadet returns
        self.client.force_authenticate(user=self.cadet)
        cadet_url = reverse('complaint-cadet-review', kwargs={'pk': complaint_id})
        self.client.post(cadet_url, {
            "action": "return",
            "rejection_note": "Needs more info"
        }, format='json')

        # Complainant resubmits
        self.client.force_authenticate(user=self.complainant)
        resubmit_url = reverse('complaint-resubmission', kwargs={'pk': complaint_id})
        data = {
            "text": "Updated complaint with more details.",
            "location": "Test Location",
            "occurred_at": timezone.now().isoformat(),
        }
        response = self.client.post(resubmit_url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        complaint = Complaint.objects.get(pk=complaint_id)
        self.assertEqual(complaint.status, Complaint.Status.UNDER_CADET_REVIEW)
        self.assertEqual(complaint.text, "Updated complaint with more details.")

    def test_complainant_resubmit_only_when_returned(self):
        """Test complainant can only resubmit when status is returned_to_complainant."""
        create_response = self._create_complaint()
        complaint_id = create_response.data['id']

        # Try to resubmit while still pending
        resubmit_url = reverse('complaint-resubmission', kwargs={'pk': complaint_id})
        data = {
            "text": "Updated text.",
            "location": "Test Location",
            "occurred_at": timezone.now().isoformat(),
        }
        response = self.client.post(resubmit_url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("not in a state for resubmission", response.data.get('error', ''))

    def test_complainant_resubmit_only_submitter_or_complainant(self):
        """Test only submitter or complainants can resubmit."""
        create_response = self._create_complaint()
        complaint_id = create_response.data['id']

        # Cadet returns
        self.client.force_authenticate(user=self.cadet)
        cadet_url = reverse('complaint-cadet-review', kwargs={'pk': complaint_id})
        self.client.post(cadet_url, {
            "action": "return",
            "rejection_note": "Needs more info"
        }, format='json')

        # Random user (has edit_perm so permission passes, but is not submitter/complainant)
        random_user = User.objects.create_user(
            username="random_user",
            password="testpass",
            email="random@example.com",
            phone="09123337777",
            national_id="4444444444",
        )
        random_user.groups.add(self.complainant_group)  # has edit_perm
        random_user.save()
        self.client.force_authenticate(user=random_user)

        resubmit_url = reverse('complaint-resubmission', kwargs={'pk': complaint_id})
        data = {
            "text": "Updated text.",
            "location": "Test Location",
            "occurred_at": timezone.now().isoformat(),
        }
        response = self.client.post(resubmit_url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertIn("Only the submitter or complainants", response.data.get('error', ''))

    def test_auto_discard_after_max_rejections(self):
        """Test complaint is auto-discarded after 3 rejections."""
        create_response = self._create_complaint()
        complaint_id = create_response.data['id']

        # Cycle 1: Cadet returns
        self.client.force_authenticate(user=self.cadet)
        cadet_url = reverse('complaint-cadet-review', kwargs={'pk': complaint_id})
        self.client.post(cadet_url, {
            "action": "return",
            "rejection_note": "Rejection 1"
        }, format='json')

        # Complainant resubmits
        self.client.force_authenticate(user=self.complainant)
        resubmit_url = reverse('complaint-resubmission', kwargs={'pk': complaint_id})
        self.client.post(resubmit_url, {
            "text": "Updated 1",
            "location": "Test Location",
            "occurred_at": timezone.now().isoformat(),
        }, format='json')

        # Cycle 2: Cadet returns
        self.client.force_authenticate(user=self.cadet)
        self.client.post(cadet_url, {
            "action": "return",
            "rejection_note": "Rejection 2"
        }, format='json')

        # Complainant resubmits
        self.client.force_authenticate(user=self.complainant)
        self.client.post(resubmit_url, {
            "text": "Updated 2",
            "location": "Test Location",
            "occurred_at": timezone.now().isoformat(),
        }, format='json')

        # Cycle 3: Cadet returns - should auto-discard
        self.client.force_authenticate(user=self.cadet)
        response = self.client.post(cadet_url, {
            "action": "return",
            "rejection_note": "Rejection 3"
        }, format='json')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        complaint = Complaint.objects.get(pk=complaint_id)
        self.assertEqual(complaint.status, Complaint.Status.DISCARDED)
        self.assertEqual(complaint.rejection_count, 3)

    def test_cannot_review_discarded_complaint(self):
        """Test discarded complaints cannot be reviewed."""
        create_response = self._create_complaint()
        complaint_id = create_response.data['id']

        # Discard the complaint
        complaint = Complaint.objects.get(pk=complaint_id)
        complaint.status = Complaint.Status.DISCARDED
        complaint.rejection_count = 3
        complaint.save()

        self.client.force_authenticate(user=self.cadet)
        url = reverse('complaint-cadet-review', kwargs={'pk': complaint_id})
        data = {"action": "approve"}
        response = self.client.post(url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("discarded", response.data.get('error', ''))

    def test_cannot_resubmit_discarded_complaint(self):
        """Test discarded complaints cannot be resubmitted."""
        create_response = self._create_complaint()
        complaint_id = create_response.data['id']

        # Discard the complaint
        complaint = Complaint.objects.get(pk=complaint_id)
        complaint.status = Complaint.Status.DISCARDED
        complaint.rejection_count = 3
        complaint.save()

        resubmit_url = reverse('complaint-resubmission', kwargs={'pk': complaint_id})
        data = {
            "text": "Updated text.",
            "location": "Test Location",
            "occurred_at": timezone.now().isoformat(),
        }
        response = self.client.post(resubmit_url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("discarded", response.data.get('error', ''))

    def test_only_cadet_group_can_review(self):
        """Test only users in cadet group can review the complaint."""
        create_response = self._create_complaint()
        complaint_id = create_response.data['id']

        # Create a user with review permission but NOT in cadet group
        non_cadet = User.objects.create_user(
            username="non_cadet",
            password="testpass",
            email="non_cadet@example.com",
            phone="09123338888",
            national_id="5555555555",
        )
        # Add review permission but not to cadet group
        non_cadet.user_permissions.add(self.review_perm)

        self.client.force_authenticate(user=non_cadet)
        url = reverse('complaint-cadet-review', kwargs={'pk': complaint_id})
        data = {"action": "approve"}
        response = self.client.post(url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertIn("Only assigned cadet", response.data.get('error', ''))

    def test_only_officer_group_can_review(self):
        """Test only users in officer group can review the complaint."""
        create_response = self._create_complaint()
        complaint_id = create_response.data['id']

        # First approve with cadet
        self.client.force_authenticate(user=self.cadet)
        cadet_url = reverse('complaint-cadet-review', kwargs={'pk': complaint_id})
        self.client.post(cadet_url, {"action": "approve"}, format='json')

        # Create a user with review permission but NOT in officer group
        non_officer = User.objects.create_user(
            username="non_officer",
            password="testpass",
            email="non_officer@example.com",
            phone="09123339999",
            national_id="6666666666",
        )
        # Add review permission but not to officer group
        non_officer.user_permissions.add(self.review_perm)

        self.client.force_authenticate(user=non_officer)
        officer_url = reverse('complaint-officer-review', kwargs={'pk': complaint_id})
        data = {"action": "approve"}
        response = self.client.post(officer_url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertIn("Only assigned officer", response.data.get('error', ''))

    def test_complaint_detail_returns_assigned_users(self):
        """Test complaint detail includes assigned cadet and officer."""
        create_response = self._create_complaint()
        complaint_id = create_response.data['id']

        url = reverse('complaint-detail', kwargs={'pk': complaint_id})
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsNotNone(response.data['assigned_cadet'])
        self.assertIsNotNone(response.data['assigned_officer'])
        self.assertEqual(response.data['id'], complaint_id)

    def test_invalid_status_transition_cadet_review(self):
        """Test cadet review fails when complaint is not in valid state."""
        create_response = self._create_complaint()
        complaint_id = create_response.data['id']

        # Manually set to invalid state
        complaint = Complaint.objects.get(pk=complaint_id)
        complaint.status = Complaint.Status.CASE_CREATED
        complaint.save()

        self.client.force_authenticate(user=self.cadet)
        url = reverse('complaint-cadet-review', kwargs={'pk': complaint_id})
        data = {"action": "approve"}
        response = self.client.post(url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("not in a state for cadet review", response.data.get('error', ''))

    def test_invalid_status_transition_officer_review(self):
        """Test officer review fails when complaint is not in valid state."""
        create_response = self._create_complaint()
        complaint_id = create_response.data['id']

        # Complaint is still pending, not under_officer_review
        self.client.force_authenticate(user=self.officer)
        url = reverse('complaint-officer-review', kwargs={'pk': complaint_id})
        data = {"action": "approve"}
        response = self.client.post(url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("not in a state for officer review", response.data.get('error', ''))
    def test_no_other_complainants(self):
        url = reverse('complaint-create')
        data = {
            "text": "Test complaint with no other complainants.",
            "location": "Test Location",
            "occurred_at": timezone.now().isoformat(),
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        complaint = Complaint.objects.get(pk=response.data['id'])


class ComplaintAssignmentTests(TestCase):
    """Tests for random assignment logic."""

    def setUp(self):
        self.client = APIClient()

        # Create groups - use same names as in views.py for matching
        self.cadet_group = Group.objects.create(name="cadet")
        self.officer_group = Group.objects.create(name="officer")
        self.complainant_group = Group.objects.create(name="complainant")

        # Create roles
        from apps.accounts.models import Role
        self.cadet_role = Role.objects.create(name="cadet", group=self.cadet_group)
        self.officer_role = Role.objects.create(name="officer", group=self.officer_group)

        # Get permissions
        complaint_ct = ContentType.objects.get_for_model(Complaint)
        self.submit_perm = Permission.objects.get(
            content_type=complaint_ct,
            codename="submit_complaint"
        )
        self.review_perm = Permission.objects.get(
            content_type=complaint_ct,
            codename="review_complaint"
        )
        self.complainant_group.permissions.add(self.submit_perm)
        self.cadet_group.permissions.add(self.submit_perm, self.review_perm)
        self.officer_group.permissions.add(self.submit_perm, self.review_perm)

        # Create complainant
        self.complainant = User.objects.create_user(
            username="complainant2",
            password="testpass",
            email="complainant2@example.com",
            phone="09124445555",
            national_id="7777777777",
        )
        self.complainant.groups.add(self.complainant_group)
        self.complainant.save()

        self.cadet = User.objects.create_user(
            username="cadet_user",
            password="testpass",
            email="cadet@example.com",
            phone="09123335555",
            national_id="2222222222",
            first_name="Cadet",
            last_name="User",
        )
        self.cadet.groups.add(self.cadet_group)
        self.cadet.save()

        self.officer = User.objects.create_user(
            username="officer_user",
            password="testpass",
            email="officer@example.com",
            phone="09125447777",
            national_id="3332333333",
            first_name="Officer",
            last_name="User",
        )
        self.officer.groups.add(self.officer_group)
        self.officer.save()

        self.client.force_authenticate(user=self.complainant)


    def test_assignment_uses_active_users_only(self):
        """Test that only active users are assigned."""
        # Create active cadet and officer
        active_cadet = User.objects.create_user(
            username="active_cadet",
            password="testpass",
            email="active_cadet@example.com",
            phone="09124446666",
            national_id="8888888878",
            is_active=True,
        )
        active_cadet.groups.add(self.cadet_group)
        active_cadet.main_role = self.cadet_role
        active_cadet.save()

        active_officer = User.objects.create_user(
            username="active_officer",
            password="testpass",
            email="active_officer@example.com",
            phone="09124447777",
            national_id="9999999999",
            is_active=True,
        )
        active_officer.groups.add(self.officer_group)
        active_officer.main_role = self.officer_role
        active_officer.save()

        # Create inactive cadet and officer
        inactive_cadet = User.objects.create_user(
            username="inactive_cadet",
            password="testpass",
            email="inactive_cadet@example.com",
            phone="09124448888",
            national_id="1010101010",
            is_active=False,
        )
        inactive_cadet.groups.add(self.cadet_group)
        inactive_cadet.main_role = self.cadet_role
        inactive_cadet.save()

        inactive_officer = User.objects.create_user(
            username="inactive_officer",
            password="testpass",
            email="inactive_officer@example.com",
            phone="09124449999",
            national_id="1111111112",
            is_active=False,
        )
        inactive_officer.groups.add(self.officer_group)
        inactive_officer.main_role = self.officer_role
        inactive_officer.save()

        url = reverse('complaint-create')
        data = {
            "text": "Test complaint.",
            "location": "Test Location",
            "occurred_at": timezone.now().isoformat(),
        }
        response = self.client.post(url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        complaint = Complaint.objects.get(pk=response.data['id'])

        # Should be assigned active users
        self.assertTrue(complaint.assigned_cadet.is_active)
        self.assertTrue(complaint.assigned_officer.is_active)
        self.assertNotEqual(complaint.assigned_cadet.username, "inactive_cadet")
        self.assertNotEqual(complaint.assigned_officer.username, "inactive_officer")

    def test_assignment_handles_no_available_users(self):
        """Test complaint creation works even when no specific cadets/officers are required."""
        # Create a fresh complainant
        solo_complainant = User.objects.create_user(
            username="solo_complainant",
            password="testpass",
            email="solo@example.com",
            phone="09124440000",
            national_id="0000000000",
        )
        solo_complainant.groups.add(self.complainant_group)
        solo_complainant.save()

        self.client.force_authenticate(user=solo_complainant)

        url = reverse('complaint-create')
        data = {
            "text": "Test complaint.",
            "location": "Test Location",
            "occurred_at": timezone.now().isoformat(),
        }
        response = self.client.post(url, data, format='json')

        # Complaint creation should succeed regardless of cadet/officer availability
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        complaint = Complaint.objects.get(pk=response.data['id'])
        
        # If cadets/officers exist, they should be assigned; otherwise None
        # The key is that creation doesn't fail
        self.assertIsNotNone(complaint)
        self.assertEqual(complaint.submitter, solo_complainant)




