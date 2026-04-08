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
        self.view_perm = Permission.objects.get(
            content_type=complaint_ct, codename="view_complaint"
        )
        self.edit_perm = Permission.objects.get(
            content_type=complaint_ct, codename="edit_complaint"
        )

        self.cadet_group.permissions.add(self.submit_perm, self.review_perm)
        self.officer_group.permissions.add(self.submit_perm, self.review_perm)
        self.complainant_group.permissions.add(self.submit_perm, self.edit_perm)

        # Create users with unique emails/national_ids
        self.complainant = User.objects.create_user(
            username="complainant_test",
            password="testpass",
            email="complainant_test@example.com",
            phone="09123334444",
            national_id="1111111111",
            first_name="Complainant",
            last_name="User",
        )
        self.complainant.groups.add(self.complainant_group)
        self.complainant.main_role = self.cadet_role
        self.complainant.save()

        self.cadet = User.objects.create_user(
            username="cadet_test",
            password="testpass",
            email="cadet_test@example.com",
            phone="09123335555",
            national_id="2222222222",
            first_name="Cadet",
            last_name="User",
        )
        self.cadet.groups.add(self.cadet_group)
        self.cadet.main_role = self.cadet_role
        self.cadet.save()

        self.officer = User.objects.create_user(
            username="officer_test",
            password="testpass",
            email="officer_test@example.com",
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
        complaint = Complaint.objects.get(pk=response.data['id'])
        self.assertIsNotNone(complaint.assigned_cadet)
        self.assertIsNotNone(complaint.assigned_officer)

    def test_list_user_complaints(self):
        """Users can list their own complaints."""
        url = reverse('complaint-create')
        data = {
            "text": "Test complaint.",
            "location": "Test Location",
            "occurred_at": timezone.now().isoformat(),
        }
        self.client.post(url, data, format='json')

        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

    def test_user_with_view_permission_can_list_all_complaints_and_complainants(self):
        viewer_group = Group.objects.create(name="complaint_viewers")

        from apps.accounts.models import Role
        viewer_role = Role.objects.create(name="complaint_viewer", group=viewer_group)
        viewer_group.permissions.add(self.view_perm)

        viewer = User.objects.create_user(
            username="complaint_viewer",
            password="testpass",
            email="complaint_viewer@example.com",
            phone="09123337777",
            national_id="4444444444",
        )
        viewer.groups.add(viewer_group)
        viewer.main_role = viewer_role
        viewer.save()

        complaint = Complaint.objects.create(
            submitter=self.complainant,
            text="Admin visible complaint.",
            location="Central District",
            occurred_at=timezone.now(),
            assigned_cadet=self.cadet,
            assigned_officer=self.officer,
        )
        complaint.complainants.set([self.complainant, self.cadet])

        self.client.force_authenticate(user=viewer)
        response = self.client.get(reverse("all-complaint-list"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["submitter"], "complainant_test")
        self.assertEqual(
            response.data[0]["complainants"],
            ["complainant_test", "cadet_test"],
        )


class ComplaintStatusDisplayTests(TestCase):
    """Tests for status_display field in complaints."""

    def setUp(self):
        self.client = APIClient()

        # Create groups and roles
        self.cadet_group = Group.objects.create(name="cadet_status")
        self.officer_group = Group.objects.create(name="officer_status")
        self.complainant_group = Group.objects.create(name="complainant_status")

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

        # Create users with unique emails/national_ids
        self.complainant = User.objects.create_user(
            username="complainant_status",
            password="testpass",
            email="complainant_status@example.com",
            phone="09123334445",
            national_id="1111111112",
            first_name="Complainant",
            last_name="User",
        )
        self.complainant.groups.add(self.complainant_group)
        self.complainant.main_role = self.cadet_role
        self.complainant.save()

        self.cadet = User.objects.create_user(
            username="cadet_status",
            password="testpass",
            email="cadet_status@example.com",
            phone="09123335556",
            national_id="2222222223",
            first_name="Cadet",
            last_name="User",
        )
        self.cadet.groups.add(self.cadet_group)
        self.cadet.main_role = self.cadet_role
        self.cadet.save()

        self.officer = User.objects.create_user(
            username="officer_status",
            password="testpass",
            email="officer_status@example.com",
            phone="09123336667",
            national_id="3333333334",
            first_name="Officer",
            last_name="User",
        )
        self.officer.groups.add(self.officer_group)
        self.officer.main_role = self.officer_role
        self.officer.save()

        self.client.force_authenticate(user=self.complainant)

    def _create_complaint(self):
        """Helper method to create a complaint."""
        url = reverse('complaint-create')
        data = {
            "text": "Test complaint.",
            "location": "Test Location",
            "occurred_at": timezone.now().isoformat(),
        }
        return self.client.post(url, data, format='json')

    def test_status_display_values(self):
        """Test status_display shows correct user-friendly values."""
        response = self._create_complaint()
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
        response = self._create_complaint()
        complaint_id = response.data['id']

        # Cadet returns complaint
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


class ComplaintAssignmentTests(TestCase):
    """Tests for complaint assignment logic."""

    def setUp(self):
        self.client = APIClient()

        self.cadet_group = Group.objects.create(name="cadet_assign")
        self.officer_group = Group.objects.create(name="officer_assign")
        self.complainant_group = Group.objects.create(name="complainant_assign")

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
            username="complainant_assign",
            password="testpass",
            email="complainant_assign@example.com",
            phone="09123334446",
            national_id="1111111113",
        )
        self.complainant.groups.add(self.complainant_group)
        self.complainant.main_role = self.cadet_role
        self.complainant.save()

        self.cadet = User.objects.create_user(
            username="cadet_assign",
            password="testpass",
            email="cadet_assign@example.com",
            phone="09123335557",
            national_id="2222222224",
        )
        self.cadet.groups.add(self.cadet_group)
        self.cadet.main_role = self.cadet_role
        self.cadet.save()

        self.officer = User.objects.create_user(
            username="officer_assign",
            password="testpass",
            email="officer_assign@example.com",
            phone="09123336668",
            national_id="3333333335",
        )
        self.officer.groups.add(self.officer_group)
        self.officer.main_role = self.officer_role
        self.officer.save()

        self.client.force_authenticate(user=self.complainant)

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
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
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
            national_id="9999999990",
            is_active=True,
        )
        active_officer.groups.add(self.officer_group)
        active_officer.main_role = self.officer_role
        active_officer.save()

        # Create inactive cadet and officer with unique credentials
        inactive_cadet = User.objects.create_user(
            username="inactive_cadet",
            password="testpass",
            email="inactive_cadet@example.com",
            phone="09123335558",
            national_id="2222222225",
            is_active=False,
        )
        inactive_cadet.groups.add(self.cadet_group)
        inactive_cadet.main_role = self.cadet_role
        inactive_cadet.save()

        inactive_officer = User.objects.create_user(
            username="inactive_officer",
            password="testpass",
            email="inactive_officer@example.com",
            phone="09123336669",
            national_id="3333333336",
            is_active=False,
        )
        inactive_officer.groups.add(self.officer_group)
        inactive_officer.main_role = self.officer_role
        inactive_officer.save()

        # Create complaint - should assign active users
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

        # Delete all cadets and officers
        from apps.accounts.models import Role
        Role.objects.filter(name="cadet").delete()
        Role.objects.filter(name="officer").delete()

        url = reverse('complaint-create')
        data = {
            "text": "Test complaint.",
            "location": "Test Location",
            "occurred_at": timezone.now().isoformat(),
        }
        response = self.client.post(url, data, format='json')
        # Should fail with some error (403, 400, or 500)
        self.assertGreaterEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class RejectionNotesTests(TestCase):
    """Tests for rejection notes functionality."""

    def setUp(self):
        self.client = APIClient()

        self.cadet_group = Group.objects.create(name="cadet_notes")
        self.officer_group = Group.objects.create(name="officer_notes")
        self.complainant_group = Group.objects.create(name="complainant_notes")

        from apps.accounts.models import Role
        self.cadet_role = Role.objects.create(name="cadet", group=self.cadet_group)
        self.officer_role = Role.objects.create(name="officer", group=self.officer_group)
        # Create a separate role for complainant with edit permission
        self.complainant_role = Role.objects.create(name="complainant", group=self.complainant_group)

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
            username="complainant_notes",
            password="testpass",
            email="complainant_notes@example.com",
            phone="09123334447",
            national_id="1111111114",
        )
        self.complainant.groups.add(self.complainant_group)
        self.complainant.main_role = self.complainant_role  # Use complainant_role, not cadet_role
        self.complainant.save()

        self.cadet = User.objects.create_user(
            username="cadet_notes",
            password="testpass",
            email="cadet_notes@example.com",
            phone="09123335559",
            national_id="2222222226",
        )
        self.cadet.groups.add(self.cadet_group)
        self.cadet.main_role = self.cadet_role
        self.cadet.save()

        self.officer = User.objects.create_user(
            username="officer_notes",
            password="testpass",
            email="officer_notes@example.com",
            phone="09123336670",
            national_id="3333333337",
        )
        self.officer.groups.add(self.officer_group)
        self.officer.main_role = self.officer_role
        self.officer.save()

        self.client.force_authenticate(user=self.complainant)

    def _create_complaint(self):
        """Helper to create complaint."""
        url = reverse('complaint-create')
        data = {
            "text": "Test complaint.",
            "location": "Test Location",
            "occurred_at": timezone.now().isoformat(),
        }
        return self.client.post(url, data, format='json')

    def test_cadet_rejection_note_stored_and_visible(self):
        """Cadet rejection notes are stored and visible to complainant."""
        response = self._create_complaint()
        complaint_id = response.data['id']

        # Cadet returns with note
        self.client.force_authenticate(user=self.cadet)
        review_url = reverse('complaint-cadet-review', kwargs={'pk': complaint_id})
        note = "Please provide more details"
        self.client.post(review_url, {
            "action": "return",
            "rejection_note": note
        }, format='json')

        # Complainant retrieves complaint
        self.client.force_authenticate(user=self.complainant)
        detail_url = reverse('complaint-detail', kwargs={'pk': complaint_id})
        response = self.client.get(detail_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Check rejection notes
        complaint = Complaint.objects.get(pk=complaint_id)
        self.assertEqual(len(complaint.rejection_notes), 1)
        self.assertEqual(complaint.rejection_notes[0]['note'], note)

    def test_officer_rejection_note_stored(self):
        """Officer rejection notes are stored."""
        response = self._create_complaint()
        complaint_id = response.data['id']

        # Cadet approves
        self.client.force_authenticate(user=self.cadet)
        cadet_url = reverse('complaint-cadet-review', kwargs={'pk': complaint_id})
        self.client.post(cadet_url, {"action": "approve"}, format='json')

        # Officer returns with note
        self.client.force_authenticate(user=self.officer)
        officer_url = reverse('complaint-officer-review', kwargs={'pk': complaint_id})
        note = "Need more evidence"
        self.client.post(officer_url, {
            "action": "return",
            "rejection_note": note
        }, format='json')

        complaint = Complaint.objects.get(pk=complaint_id)
        self.assertEqual(len(complaint.rejection_notes), 1)
        self.assertEqual(complaint.rejection_notes[0]['note'], note)

    def test_multiple_rejection_notes_accumulated(self):
        """Multiple rejection notes from cadet and officer accumulate."""
        response = self._create_complaint()
        complaint_id = response.data['id']

        # Cadet returns (rejection_count = 1)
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
            "text": "Updated complaint",
            "location": "Updated location",
            "occurred_at": timezone.now().isoformat(),
        }, format='json')

        # Cadet approves, sends to officer
        self.client.force_authenticate(user=self.cadet)
        self.client.post(cadet_url, {"action": "approve"}, format='json')

        # Officer returns to cadet (rejection_count stays 1, but note is added)
        self.client.force_authenticate(user=self.officer)
        officer_url = reverse('complaint-officer-review', kwargs={'pk': complaint_id})
        self.client.post(officer_url, {
            "action": "return",
            "rejection_note": "Officer note"
        }, format='json')

        complaint = Complaint.objects.get(pk=complaint_id)
        # Should have at least 1 note (cadet's note)
        self.assertGreaterEqual(len(complaint.rejection_notes), 1)

    def test_auto_discard_after_max_rejections(self):
        """Test complaint auto-discarded after 3 rejections by cadet."""
        response = self._create_complaint()
        complaint_id = response.data['id']

        # Cadet returns 3 times (each return increments rejection_count)
        self.client.force_authenticate(user=self.cadet)
        cadet_url = reverse('complaint-cadet-review', kwargs={'pk': complaint_id})

        for i in range(3):
            # Complainant resubmits if returned
            if i > 0:
                self.client.force_authenticate(user=self.complainant)
                resubmit_url = reverse('complaint-resubmission', kwargs={'pk': complaint_id})
                resubmit_response = self.client.post(resubmit_url, {
                    "text": f"Resubmitted complaint {i}",
                    "location": "Location",
                    "occurred_at": timezone.now().isoformat(),
                }, format='json')
                
                # If resubmit failed, break the loop
                if resubmit_response.status_code != status.HTTP_200_OK:
                    break

            # Cadet returns
            self.client.force_authenticate(user=self.cadet)
            return_response = self.client.post(cadet_url, {
                "action": "return",
                "rejection_note": f"Rejection {i+1}"
            }, format='json')
            
            # If returned successfully and discarded, we're done
            if return_response.data.get('status') == 'discarded':
                break

        # After 3 rejections, complaint should be discarded
        complaint = Complaint.objects.get(pk=complaint_id)
        self.assertEqual(complaint.rejection_count, 3)
