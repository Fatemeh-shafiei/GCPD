from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from apps.complaints.models import Complaint
from apps.accounts.models import Role
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType

User = get_user_model()


class ComplaintTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        # Create a group and role for the submit_complaint permission
        self.group = Group.objects.create(name="test_group2")
        self.role = Role.objects.create(name="test_role2", group=self.group)
        
        # Get the submit_complaint permission and add it to the group FIRST
        complaint_ct = ContentType.objects.get_for_model(Complaint)
        submit_perm = Permission.objects.get(
            content_type=complaint_ct,
            codename="submit_complaint"
        )
        self.group.permissions.add(submit_perm)
        
        # Create user AFTER group has permission
        self.user = User.objects.create_user(
            username="testuser2",
            password="testpass",
            email="test2@example.com",
            phone="09123356789",
            national_id="1234167890",
            first_name="Test",
            last_name="User",
        )
        self.user.groups.add(self.group)
        self.user.main_role = self.role
        self.user.save()
        
        self.client.force_authenticate(user=self.user)

    def test_submit_complaint_success(self):
        """Test successful complaint submission with required fields."""
        url = reverse('complaint-create')
        data = {
            "text": "This is a test complaint.",
            "location": "Test Location",
            "occurred_at": timezone.now().isoformat(),
        }
        response = self.client.post(url, data, format='json')
        print(f"Response status: {response.status_code}")
        print(f"Response data: {response.data}")
        print(f"User has perm: {self.user.has_perm('complaints.submit_complaint')}")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['text'], data['text'])
        self.assertEqual(response.data['location'], data['location'])
        self.assertEqual(response.data['status'], 'pending')
        
        # Verify complaint exists in database
        complaint = Complaint.objects.get(pk=response.data['id'])
        self.assertEqual(complaint.submitter, self.user)
        self.assertEqual(complaint.text, data['text'])

    def test_submit_complaint_with_complainants(self):
        """Test complaint submission with complainant national IDs."""
        # Create additional users to be complainants
        complainant1 = User.objects.create_user(
            username="complainant1",
            password="pass1",
            email="comp1@example.com",
            phone="09123456781",
            national_id="1111111111",
        )
        complainant2 = User.objects.create_user(
            username="complainant2",
            password="pass2",
            email="comp2@example.com",
            phone="09123456782",
            national_id="2222222222",
        )
        
        url = reverse('complaint-create')
        data = {
            "text": "Complaint with multiple complainants.",
            "location": "Test Location",
            "occurred_at": timezone.now().isoformat(),
            "complainant_national_ids": ["1111111111", "2222222222"],
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        
        complaint = Complaint.objects.get(pk=response.data['id'])
        self.assertEqual(complaint.complainants.count(), 2)
        self.assertIn(complainant1, complaint.complainants.all())
        self.assertIn(complainant2, complaint.complainants.all())

    def test_submit_complaint_without_login(self):
        """Test that unauthenticated users cannot submit complaints."""
        self.client.force_authenticate(user=None)
        url = reverse('complaint-create')
        data = {
            "text": "Test complaint.",
            "location": "Test Location",
            "occurred_at": timezone.now().isoformat(),
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_submit_complaint_without_permission(self):
        """Test that users without submit_complaint permission cannot submit."""
        # Create user without the required group/permission
        user_no_perm = User.objects.create_user(
            username="nopermuser",
            password="testpass",
            email="noperm@example.com",
            phone="09123456783",
            national_id="3333333333",
        )
        self.client.force_authenticate(user=user_no_perm)
        
        url = reverse('complaint-create')
        data = {
            "text": "Test complaint.",
            "location": "Test Location",
            "occurred_at": timezone.now().isoformat(),
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_submit_complaint_invalid_national_ids(self):
        """Test complaint with non-existent national IDs."""
        url = reverse('complaint-create')
        data = {
            "text": "Test complaint.",
            "location": "Test Location",
            "occurred_at": timezone.now().isoformat(),
            "complainant_national_ids": ["9999999999"],  # Doesn't exist
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("Unknown national IDs", str(response.data))

    def test_submit_complaint_future_date(self):
        """Test that occurred_at cannot be in the future."""
        url = reverse('complaint-create')
        future_date = (timezone.now() + timezone.timedelta(days=1)).isoformat()
        data = {
            "text": "Test complaint.",
            "location": "Test Location",
            "occurred_at": future_date,
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("occurred_at cannot be in the future", str(response.data))

    def test_submit_complaint_empty_text(self):
        """Test that empty text is rejected."""
        url = reverse('complaint-create')
        data = {
            "text": "   ",
            "location": "Test Location",
            "occurred_at": timezone.now().isoformat(),
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("text", response.data)

    def test_submit_complaint_missing_required_fields(self):
        """Test that missing required fields are rejected."""
        url = reverse('complaint-create')
        data = {
            "text": "Test complaint.",
            # Missing location and occurred_at
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("location", response.data)
        self.assertIn("occurred_at", response.data)

    def test_submit_complaint_duplicate_national_ids(self):
        """Test that duplicate national IDs are rejected."""
        url = reverse('complaint-create')
        data = {
            "text": "Test complaint.",
            "location": "Test Location",
            "occurred_at": timezone.now().isoformat(),
            "complainant_national_ids": ["1234567890", "1234567890"],
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("Duplicate national IDs", str(response.data))

    def test_submit_complaint_invalid_national_id_format(self):
        """Test that invalid national ID format is rejected."""
        url = reverse('complaint-create')
        data = {
            "text": "Test complaint.",
            "location": "Test Location",
            "occurred_at": timezone.now().isoformat(),
            "complainant_national_ids": ["123456789"],  # Only 9 digits
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("Each national ID must be exactly 10 digits", str(response.data))
    
    
