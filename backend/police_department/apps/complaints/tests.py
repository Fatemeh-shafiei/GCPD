# complaints/tests.py
"""Tests for the complaints app."""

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


class ComplaintCreationTests(TestCase):
    """Tests for complaint creation and listing."""

    def setUp(self):
        self.client = APIClient()
        
        # Create groups and roles
        self.cadet_group = Group.objects.create(name="cadet")
        self.officer_group = Group.objects.create(name="officer")
        self.complainant_group = Group.objects.create(name="complainant")
        
        from apps.accounts.models import Role
        self.cadet_role = Role.objects.create(name="cadet", group=self.cadet_group)
        self.officer_role = Role.objects.create(name="officer", group=self.officer_group)
        
        # Get permissions
        complaint_ct = ContentType.objects.get_for_model(Complaint)
        self.submit_perm = Permission.objects.get(
            content_type=complaint_ct, codename="submit_complaint"
        )
        self.review_perm = Permission.objects.get(
            content_type=complaint_ct, codename="review_complaint"
        )
        self.edit_perm = Permission.objects.get(
            content_type=complaint_ct, codename="edit_complaint"
        )
        
        self.cadet_group.permissions.add(self.submit_perm, self.review_perm)
        self.officer_group.permissions.add(self.submit_perm, self.review_perm)
        self.complainant_group.permissions.add(self.submit_perm, self.edit_perm)
        
        # Create users
        self.complainant = User.objects.create_user(
            username="complainant",
            password="testpass",
            email="complainant@example.com",
            phone="09123334444",
            national_id="1111111111",
            first_name="Complainant",
            last_name="User",
        )
        self.complainant.groups.add(self.complainant_group)
        self.complainant.main_role = self.cadet_role
        self.complainant.save()
        
        self.cadet = User.objects.create_user(
            username="cadet",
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
        
        self.officer = User.objects.create_user(
            username="officer",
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
        
        self.client.force_authenticate(user=self.complainant)

    def test_create_complaint_auto_assigns_cadet_and_officer(self):
        """Creating a complaint auto-assigns a cadet and officer."""
        url = reverse('complaint-create')
        data = {
            "text": "Test complaint.",
            "location": "Test Location",
            "occurred_at": timezone.now().isoformat(),
        }
        response = self.client.post(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['status'], 'pending')
        self.assertIn('status_display', response.data)
        self.assertEqual(response.data['status_display'], 'pending_review')
        
        # Verify assignments exist in database (not exposed to user)
        complaint = Complaint.objects.get(pk=response.data['id'])
        self.assertIsNotNone(complaint.assigned_cadet)
        self.assertIsNotNone(complaint.assigned_officer)

    def test_list_user_complaints(self):
        """Users can list only their own complaints."""
        url = reverse('complaint-create')
        data = {
            "text": "Test complaint.",
            "location": "Test Location",
            "occurred_at": timezone.now().isoformat(),
        }
        self.client.post(url, data, format='json')
        self.client.post(url, data, format='json')
        
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)
        self.assertIn('status_display', response.data[0])


class ComplaintStatusDisplayTests(TestCase):
    """Tests for status_display field."""

    def setUp(self):
        self.client = APIClient()
        
        self.cadet_group = Group.objects.create(name="cadet")
        self.officer_group = Group.objects.create(name="officer")
        self.complainant_group = Group.objects.create(name="complainant")
        
        from apps.accounts.models import Role
        self.cadet_role = Role.objects.create(name="cadet", group=self.cadet_group)
        self.officer_role = Role.objects.create(name="officer", group=self.officer_group)
        
        complaint_ct = ContentType.objects.get_for_model(Complaint)
        self.submit_perm = Permission.objects.get(
            content_type=complaint_ct, codename="submit_complaint"
        )
        self.review_perm = Permission.objects.get(
            content_type=complaint_ct, codename="review_complaint"
        )
        self.edit_perm = Permission.objects.get(
            content_type=complaint_ct, codename="edit_complaint"
        )
        
        self.cadet_group.permissions.add(self.submit_perm, self.review_perm)
        self.officer_group.permissions.add(self.submit_perm, self.review_perm)
        self.complainant_group.permissions.add(self.submit_perm, self.edit_perm)
        
        self.complainant = User.objects.create_user(
            username="complainant",
            password="testpass",
            email="complainant@example.com",
            phone="09123334444",
            national_id="1111111111",
        )
        self.complainant.groups.add(self.complainant_group)
        self.complainant.main_role = self.cadet_role
        self.complainant.save()
        
        self.cadet = User.objects.create_user(
            username="cadet",
            password="testpass",
            email="cadet@example.com",
            phone="09123335555",
            national_id="2222222222",
        )
        self.cadet.groups.add(self.cadet_group)
        self.cadet.main_role = self.cadet_role
        self.cadet.save()
        
        self.officer = User.objects.create_user(
            username="officer",
            password="testpass",
            email="officer@example.com",
            phone="09123336666",
            national_id="3333333333",
        )
        self.officer.groups.add(self.officer_group)
        self.officer.main_role = self.officer_role
        self.officer.save()
        
        self.client.force_authenticate(user=self.complainant)

    def test_status_display_values(self):
        """Test status_display shows correct user-friendly values."""
        url = reverse('complaint-create')
        data = {
            "text": "Test complaint.",
            "location": "Test Location",
            "occurred_at": timezone.now().isoformat(),
        }
        response = self.client.post(url, data, format='json')
        complaint_id = response.data['id']
        
        # Pending -> pending_review
        self.assertEqual(response.data['status_display'], 'pending_review')
        
        # Cadet approves -> under_review
        self.client.force_authenticate(user=self.cadet)
        review_url = reverse('complaint-cadet-review', kwargs={'pk': complaint_id})
        self.client.post(review_url, {"action": "approve"}, format='json')
        
        self.client.force_authenticate(user=self.complainant)
        detail_url = reverse('complaint-detail', kwargs={'pk': complaint_id})
        response = self.client.get(detail_url)
        self.assertEqual(response.data['status_display'], 'under_review')
        
        # Officer approves -> approved
        self.client.force_authenticate(user=self.officer)
        officer_url = reverse('complaint-officer-review', kwargs={'pk': complaint_id})
        self.client.post(officer_url, {"action": "approve"}, format='json')
        
        self.client.force_authenticate(user=self.complainant)
        response = self.client.get(detail_url)
        self.assertEqual(response.data['status_display'], 'approved')

    def test_status_display_returned(self):
        """Test status_display shows 'returned' when complaint is returned."""
        url = reverse('complaint-create')
        data = {
            "text": "Test complaint.",
            "location": "Test Location",
            "occurred_at": timezone.now().isoformat(),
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
        review_url = reverse('complaint-cadet-review', kwargs={'pk': complaint_id})
        self.client.post(review_url, {
            "action": "return",
            "rejection_note": "Needs more info"
        }, format='json')
        
        self.client.force_authenticate(user=self.complainant)
        detail_url = reverse('complaint-detail', kwargs={'pk': complaint_id})
        response = self.client.get(detail_url)
        self.assertEqual(response.data['status_display'], 'returned')


class AssignedComplaintTests(TestCase):
    """Tests for assigned complaint endpoints (cadet/officer)."""

    def setUp(self):
        self.client = APIClient()
        
        self.cadet_group = Group.objects.create(name="cadet")
        self.officer_group = Group.objects.create(name="officer")
        self.complainant_group = Group.objects.create(name="complainant")
        
        from apps.accounts.models import Role
        self.cadet_role = Role.objects.create(name="cadet", group=self.cadet_group)
        self.officer_role = Role.objects.create(name="officer", group=self.officer_group)
        
        complaint_ct = ContentType.objects.get_for_model(Complaint)
        self.submit_perm = Permission.objects.get(
            content_type=complaint_ct, codename="submit_complaint"
        )
        self.review_perm = Permission.objects.get(
            content_type=complaint_ct, codename="review_complaint"
        )
        self.edit_perm = Permission.objects.get(
            content_type=complaint_ct, codename="edit_complaint"
        )
        
        self.cadet_group.permissions.add(self.submit_perm, self.review_perm)
        self.officer_group.permissions.add(self.submit_perm, self.review_perm)
        self.complainant_group.permissions.add(self.submit_perm, self.edit_perm)
        
        self.complainant = User.objects.create_user(
            username="complainant",
            password="testpass",
            email="complainant@example.com",
            phone="09123334444",
            national_id="1111111111",
        )
        self.complainant.groups.add(self.complainant_group)
        self.complainant.main_role = self.cadet_role
        self.complainant.save()
        
        self.cadet = User.objects.create_user(
            username="cadet",
            password="testpass",
            email="cadet@example.com",
            phone="09123335555",
            national_id="2222222222",
        )
        self.cadet.groups.add(self.cadet_group)
        self.cadet.main_role = self.cadet_role
        self.cadet.save()
        
        self.officer = User.objects.create_user(
            username="officer",
            password="testpass",
            email="officer@example.com",
            phone="09123336666",
            national_id="3333333333",
        )
        self.officer.groups.add(self.officer_group)
        self.officer.main_role = self.officer_role
        self.officer.save()

    def test_cadet_can_view_assigned_complaints(self):
        """Cadet can view complaints assigned to them."""
        # Create complaint (cadet auto-assigned)
        self.client.force_authenticate(user=self.complainant)
        url = reverse('complaint-create')
        data = {
            "text": "Test complaint.",
            "location": "Test Location",
            "occurred_at": timezone.now().isoformat(),
        }
        response = self.client.post(url, data, format='json')
        complaint_id = response.data['id']
        
        # Cadet views assigned complaints
        self.client.force_authenticate(user=self.cadet)
        list_url = reverse('assigned-complaint-list')
        response = self.client.get(list_url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['id'], complaint_id)
        
        # Cadet views specific complaint
        detail_url = reverse('assigned-complaint-detail', kwargs={'pk': complaint_id})
        response = self.client.get(detail_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('rejection_notes', response.data)

    def test_officer_can_view_assigned_complaints(self):
        """Officer can view complaints assigned to them."""
        # Create and approve complaint (officer auto-assigned)
        self.client.force_authenticate(user=self.complainant)
        url = reverse('complaint-create')
        data = {
            "text": "Test complaint.",
            "location": "Test Location",
            "occurred_at": timezone.now().isoformat(),
        }
        response = self.client.post(url, data, format='json')
        complaint_id = response.data['id']
        
        # Cadet approves
        self.client.force_authenticate(user=self.cadet)
        cadet_url = reverse('complaint-cadet-review', kwargs={'pk': complaint_id})
        self.client.post(cadet_url, {"action": "approve"}, format='json')
        
        # Officer views assigned complaints
        self.client.force_authenticate(user=self.officer)
        list_url = reverse('assigned-complaint-list')
        response = self.client.get(list_url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        
        # Officer views specific complaint
        detail_url = reverse('assigned-complaint-detail', kwargs={'pk': complaint_id})
        response = self.client.get(detail_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_user_cannot_view_unassigned_complaints(self):
        """Users cannot view complaints not assigned to them."""
        # Create complaint
        self.client.force_authenticate(user=self.complainant)
        url = reverse('complaint-create')
        data = {
            "text": "Test complaint.",
            "location": "Test Location",
            "occurred_at": timezone.now().isoformat(),
        }
        response = self.client.post(url, data, format='json')
        complaint_id = response.data['id']
        
        # Other cadet (not assigned) tries to view
        other_cadet = User.objects.create_user(
            username="other_cadet",
            password="testpass",
            email="other@example.com",
            phone="09129998888",
            national_id="9999999999",
        )
        other_cadet.groups.add(self.cadet_group)
        other_cadet.main_role = self.cadet_role
        other_cadet.save()
        
        self.client.force_authenticate(user=other_cadet)
        detail_url = reverse('assigned-complaint-detail', kwargs={'pk': complaint_id})
        response = self.client.get(detail_url)
        
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class RejectionNotesTests(TestCase):
    """Tests for rejection notes functionality."""

    def setUp(self):
        self.client = APIClient()
        
        self.cadet_group = Group.objects.create(name="cadet")
        self.officer_group = Group.objects.create(name="officer")
        self.complainant_group = Group.objects.create(name="complainant")
        
        from apps.accounts.models import Role
        self.cadet_role = Role.objects.create(name="cadet", group=self.cadet_group)
        self.officer_role = Role.objects.create(name="officer", group=self.officer_group)
        
        complaint_ct = ContentType.objects.get_for_model(Complaint)
        self.submit_perm = Permission.objects.get(
            content_type=complaint_ct, codename="submit_complaint"
        )
        self.review_perm = Permission.objects.get(
            content_type=complaint_ct, codename="review_complaint"
        )
        self.edit_perm = Permission.objects.get(
            content_type=complaint_ct, codename="edit_complaint"
        )
        
        self.cadet_group.permissions.add(self.submit_perm, self.review_perm)
        self.officer_group.permissions.add(self.submit_perm, self.review_perm)
        self.complainant_group.permissions.add(self.submit_perm, self.edit_perm)
        
        self.complainant = User.objects.create_user(
            username="complainant",
            password="testpass",
            email="complainant@example.com",
            phone="09123334444",
            national_id="1111111111",
        )
        self.complainant.groups.add(self.complainant_group)
        self.complainant.user_permissions.add(self.edit_perm)
        self.complainant.main_role = self.cadet_role
        self.complainant.save()
        
        self.cadet = User.objects.create_user(
            username="cadet",
            password="testpass",
            email="cadet@example.com",
            phone="09123335555",
            national_id="2222222222",
        )
        self.cadet.groups.add(self.cadet_group)
        self.cadet.main_role = self.cadet_role
        self.cadet.save()
        
        self.officer = User.objects.create_user(
            username="officer",
            password="testpass",
            email="officer@example.com",
            phone="09123336666",
            national_id="3333333333",
        )
        self.officer.groups.add(self.officer_group)
        self.officer.main_role = self.officer_role
        self.officer.save()
        
        self.client.force_authenticate(user=self.complainant)

    def test_cadet_rejection_note_stored_and_visible(self):
        """Cadet rejection notes are stored and visible to complainant."""
        url = reverse('complaint-create')
        data = {
            "text": "Test complaint.",
            "location": "Test Location",
            "occurred_at": timezone.now().isoformat(),
        }
        response = self.client.post(url, data, format='json')
        complaint_id = response.data['id']
        
        # Cadet returns with note
        self.client.force_authenticate(user=self.cadet)
        review_url = reverse('complaint-cadet-review', kwargs={'pk': complaint_id})
        rejection_note = "Please provide more details."
        self.client.post(review_url, {
            "action": "return",
            "rejection_note": rejection_note
        }, format='json')
        
        # Complainant fetches complaint with rejection notes
        self.client.force_authenticate(user=self.complainant)
        resubmit_url = reverse('complaint-resubmission', kwargs={'pk': complaint_id})
        response = self.client.get(resubmit_url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['rejection_notes']), 1)
        self.assertEqual(response.data['rejection_notes'][0]['note'], rejection_note)
        self.assertIn('timestamp', response.data['rejection_notes'][0])

    def test_officer_rejection_note_stored(self):
        """Officer rejection notes are stored."""
        url = reverse('complaint-create')
        data = {
            "text": "Test complaint.",
            "location": "Test Location",
            "occurred_at": timezone.now().isoformat(),
        }
        response = self.client.post(url, data, format='json')
        complaint_id = response.data['id']
        
        # Cadet approves
        self.client.force_authenticate(user=self.cadet)
        cadet_url = reverse('complaint-cadet-review', kwargs={'pk': complaint_id})
        self.client.post(cadet_url, {"action": "approve"}, format='json')
        
        # Officer returns with note
        self.client.force_authenticate(user=self.officer)
        officer_url = reverse('complaint-officer-review', kwargs={'pk': complaint_id})
        rejection_note = "Needs more evidence."
        self.client.post(officer_url, {
            "action": "return",
            "rejection_note": rejection_note
        }, format='json')
        
        # Verify note stored in complaint
        complaint = Complaint.objects.get(pk=complaint_id)
        self.assertEqual(len(complaint.rejection_notes), 1)
        self.assertEqual(complaint.rejection_notes[0]['note'], rejection_note)

    def test_multiple_rejection_notes_accumulated(self):
        """Multiple rejection notes from cadet and officer accumulate."""
        url = reverse('complaint-create')
        data = {
            "text": "Test complaint.",
            "location": "Test Location",
            "occurred_at": timezone.now().isoformat(),
        }
        response = self.client.post(url, data, format='json')
        complaint_id = response.data['id']
        
        # Cadet returns
        self.client.force_authenticate(user=self.cadet)
        cadet_url = reverse('complaint-cadet-review', kwargs={'pk': complaint_id})
        self.client.post(cadet_url, {
            "action": "return",
            "rejection_note": "Cadet note 1"
        }, format='json')
        
        # Complainant resubmits
        self.client.force_authenticate(user=self.complainant)
        resubmit_url = reverse('complaint-resubmission', kwargs={'pk': complaint_id})
        self.client.post(resubmit_url, {
            "text": "Updated complaint.",
            "location": "Test Location",
            "occurred_at": timezone.now().isoformat(),
        }, format='json')
        
        # Cadet approves to officer
        self.client.force_authenticate(user=self.cadet)
        self.client.post(cadet_url, {"action": "approve"}, format='json')
        
        # Officer returns
        self.client.force_authenticate(user=self.officer)
        officer_url = reverse('complaint-officer-review', kwargs={'pk': complaint_id})
        self.client.post(officer_url, {
            "action": "return",
            "rejection_note": "Officer note"
        }, format='json')
        
        # Complainant resubmits
        self.client.force_authenticate(user=self.complainant)
        self.client.post(resubmit_url, {
            "text": "Updated again.",
            "location": "Test Location",
            "occurred_at": timezone.now().isoformat(),
        }, format='json')
        
        # Cadet returns again
        self.client.force_authenticate(user=self.cadet)
        self.client.post(cadet_url, {
            "action": "return",
            "rejection_note": "Cadet note 2"
        }, format='json')
        
        # Verify all notes accumulated
        complaint = Complaint.objects.get(pk=complaint_id)
        self.assertEqual(len(complaint.rejection_notes), 3)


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
        
        self.cadet_group = Group.objects.create(name="cadet")
        self.officer_group = Group.objects.create(name="officer")
        self.complainant_group = Group.objects.create(name="complainant")
        
        from apps.accounts.models import Role
        self.cadet_role = Role.objects.create(name="cadet", group=self.cadet_group)
        self.officer_role = Role.objects.create(name="officer", group=self.officer_group)
        
        complaint_ct = ContentType.objects.get_for_model(Complaint)
        self.submit_perm = Permission.objects.get(
            content_type=complaint_ct, codename="submit_complaint"
        )
        self.review_perm = Permission.objects.get(
            content_type=complaint_ct, codename="review_complaint"
        )
        self.edit_perm = Permission.objects.get(
            content_type=complaint_ct, codename="edit_complaint"
        )
        
        self.cadet_group.permissions.add(self.submit_perm, self.review_perm)
        self.officer_group.permissions.add(self.submit_perm, self.review_perm)
        self.complainant_group.permissions.add(self.submit_perm, self.edit_perm)
        
        self.complainant = User.objects.create_user(
            username="complainant",
            password="testpass",
            email="complainant@example.com",
            phone="09123334444",
            national_id="1111111111",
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
            email="cadet@example.com",
            phone="09123335555",
            national_id="2222222222",
        )
        inactive_cadet.groups.add(self.cadet_group)
        inactive_cadet.main_role = self.cadet_role
        inactive_cadet.save()

        inactive_officer = User.objects.create_user(
            username="inactive_officer",
            password="testpass",
            email="officer@example.com",
            phone="09123336666",
            national_id="3333333333",
        )
        inactive_officer.groups.add(self.officer_group)
        inactive_officer.main_role = self.officer_role
        inactive_officer.save()

    def test_successful_workflow_to_approval(self):
        """Test complete workflow from creation to approval."""
        # Create complaint
        url = reverse('complaint-create')
        data = {
            "text": "Test complaint.",
            "location": "Test Location",
            "occurred_at": timezone.now().isoformat(),
        }
        response = self.client.post(url, data, format='json')
        complaint_id = response.data['id']
        
        # Cadet approves
        self.client.force_authenticate(user=self.cadet)
        cadet_url = reverse('complaint-cadet-review', kwargs={'pk': complaint_id})
        response = self.client.post(cadet_url, {"action": "approve"}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Officer approves
        self.client.force_authenticate(user=self.officer)
        officer_url = reverse('complaint-officer-review', kwargs={'pk': complaint_id})
        response = self.client.post(officer_url, {"action": "approve"}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Verify final status
        complaint = Complaint.objects.get(pk=complaint_id)
        self.assertEqual(complaint.status, Complaint.Status.CASE_CREATED)

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        complaint = Complaint.objects.get(pk=response.data['id'])

        # Should be assigned active users
        self.assertTrue(complaint.assigned_cadet.is_active)
        self.assertTrue(complaint.assigned_officer.is_active)
        self.assertNotEqual(complaint.assigned_cadet.username, "inactive_cadet")
        self.assertNotEqual(complaint.assigned_officer.username, "inactive_officer")

    def test_assignment_handles_no_available_users(self):
        """Test complaint creation fails with proper error when no cadets/officers are available."""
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

        # Complaint creation should fail with proper error when no cadets/officers exist
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("assigned_cadet", response.data)
        self.assertIn("assigned_officer", response.data)
        self.assertIn("No available cadets found", response.data["assigned_cadet"])
        self.assertIn("No available officers found", response.data["assigned_officer"])




    def test_auto_discard_after_max_rejections(self):
        """Test complaint auto-discarded after 3 rejections."""
        url = reverse('complaint-create')
        data = {
            "text": "Test complaint.",
            "location": "Test Location",
            "occurred_at": timezone.now().isoformat(),
        }
        response = self.client.post(url, data, format='json')
        complaint_id = response.data['id']
        
        # 3 cycles of return and resubmit
        for i in range(3):
            self.client.force_authenticate(user=self.cadet)
            cadet_url = reverse('complaint-cadet-review', kwargs={'pk': complaint_id})
            self.client.post(cadet_url, {
                "action": "return",
                "rejection_note": f"Rejection {i+1}"
            }, format='json')
            
            if i < 2:
                self.client.force_authenticate(user=self.complainant)
                resubmit_url = reverse('complaint-resubmission', kwargs={'pk': complaint_id})
                self.client.post(resubmit_url, {
                    "text": f"Updated {i+1}",
                    "location": "Test Location",
                    "occurred_at": timezone.now().isoformat(),
                }, format='json')
        
        # Verify discarded
        complaint = Complaint.objects.get(pk=complaint_id)
        self.assertEqual(complaint.status, Complaint.Status.DISCARDED)
        self.assertEqual(complaint.rejection_count, 3)
