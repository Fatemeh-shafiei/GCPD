"""
Test Public/Private Case Toggle

Tests for toggling case public/private status including:
- Only police chief can change is_public
- Other users cannot change public status
"""

from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework import status
from django.core.management import call_command

from apps.complaints.models import Complaint
from apps.cases.models import ComplaintCase
from apps.accounts.models import Role

User = get_user_model()


class PublicTogglePermissionTest(TestCase):
    """Test permissions for toggling case public/private status"""
    
    def setUp(self):
        self.client = APIClient()
        call_command('bootstrap_roles')
        
        # Get roles
        citizen_role = Role.objects.get(name='Citizen')
        detective_role = Role.objects.get(name='Detective')
        sergeant_role = Role.objects.get(name='Sergeant')
        captain_role = Role.objects.get(name='Captain')
        chief_role = Role.objects.get(name='Chief')
        police_officer_role = Role.objects.get(name='Police Officer')
        
        # Regular user
        self.regular_user = User.objects.create_user(
            username='regular_user',
            email='regular@test.com',
            password='test123',
            phone='09111111111',
            national_id='1111111111',
            main_role=citizen_role
        )
        
        # Detective
        self.detective = User.objects.create_user(
            username='detective',
            email='detective@test.com',
            password='test123',
            phone='09222222222',
            national_id='2222222222',
            main_role=detective_role
        )
        
        # Sergeant
        self.sergeant = User.objects.create_user(
            username='sergeant',
            email='sergeant@test.com',
            password='test123',
            phone='09333333333',
            national_id='3333333333',
            main_role=sergeant_role
        )
        
        # Captain
        self.captain = User.objects.create_user(
            username='captain',
            email='captain@test.com',
            password='test123',
            phone='09444444444',
            national_id='4444444444',
            main_role=captain_role
        )
        
        # Police chief
        self.police_chief = User.objects.create_user(
            username='police_chief',
            email='chief@test.com',
            password='test123',
            phone='09555555555',
            national_id='5555555555',
            main_role=chief_role
        )
        
        # Police officer
        self.police_officer = User.objects.create_user(
            username='police_officer',
            email='officer@test.com',
            password='test123',
            phone='09666666666',
            national_id='6666666666',
            main_role=police_officer_role
        )
        
        # Create submitter
        submitter = User.objects.create_user(
            username='submitter',
            email='submitter@test.com',
            password='test123',
            phone='09777777777',
            national_id='7777777777',
            main_role=citizen_role
        )
        
        # Create complaint
        complaint = Complaint.objects.create(
            submitter=submitter,
            text='Test complaint',
            location='Tehran',
            occurred_at=timezone.now(),
            status=Complaint.Status.CASE_CREATED
        )
        
        # Public case
        self.public_case = ComplaintCase.create_from_complaint(complaint=complaint)
        self.public_case.is_public = True
        self.public_case.save()
        
        # Private case
        complaint2 = Complaint.objects.create(
            submitter=submitter,
            text='Private complaint',
            location='Tehran',
            occurred_at=timezone.now(),
            status=Complaint.Status.CASE_CREATED
        )
        
        self.private_case = ComplaintCase.create_from_complaint(complaint=complaint2)
        self.private_case.is_public = False
        self.private_case.save()

    def test_police_chief_can_toggle_public_status(self):
        """Test only police chief can toggle case public/private status"""
        self.client.force_authenticate(user=self.police_chief)
        
        # Change public to private
        data = {'is_public': False}
        response = self.client.patch(
            f'/api/cases/{self.public_case.id}/update/',
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        self.public_case.refresh_from_db()
        self.assertFalse(self.public_case.is_public)
        
        # Change private to public
        data = {'is_public': True}
        response = self.client.patch(
            f'/api/cases/{self.private_case.id}/update/',
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        self.private_case.refresh_from_db()
        self.assertTrue(self.private_case.is_public)

    def test_captain_cannot_toggle_public_status(self):
        """Test captain cannot toggle case public/private status"""
        self.client.force_authenticate(user=self.captain)
        
        data = {'is_public': False}
        response = self.client.patch(
            f'/api/cases/{self.public_case.id}/update/',
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_detective_cannot_toggle_public_status(self):
        """Test detective cannot toggle case public/private status"""
        self.client.force_authenticate(user=self.detective)
        
        data = {'is_public': False}
        response = self.client.patch(
            f'/api/cases/{self.public_case.id}/update/',
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_sergeant_cannot_toggle_public_status(self):
        """Test sergeant cannot toggle case public/private status"""
        self.client.force_authenticate(user=self.sergeant)
        
        data = {'is_public': False}
        response = self.client.patch(
            f'/api/cases/{self.public_case.id}/update/',
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_police_officer_cannot_toggle_public_status(self):
        """Test police officer cannot toggle case public/private status"""
        self.client.force_authenticate(user=self.police_officer)
        
        data = {'is_public': False}
        response = self.client.patch(
            f'/api/cases/{self.public_case.id}/update/',
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_regular_user_cannot_toggle_public_status(self):
        """Test regular user cannot toggle case public/private status"""
        self.client.force_authenticate(user=self.regular_user)
        
        data = {'is_public': False}
        response = self.client.patch(
            f'/api/cases/{self.public_case.id}/update/',
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class PublicToggleBehaviorTest(TestCase):
    """Test behavior of public/private toggle"""
    
    def setUp(self):
        self.client = APIClient()
        call_command('bootstrap_roles')
        
        chief_role = Role.objects.get(name='Chief')
        citizen_role = Role.objects.get(name='Citizen')
        
        # Police chief
        self.police_chief = User.objects.create_user(
            username='police_chief',
            email='chief@test.com',
            password='test123',
            phone='09111111111',
            national_id='1111111111',
            main_role=chief_role
        )
        
        # Create submitter
        submitter = User.objects.create_user(
            username='submitter',
            email='submitter@test.com',
            password='test123',
            phone='09222222222',
            national_id='2222222222',
            main_role=citizen_role
        )
        
        # Create complaint
        complaint = Complaint.objects.create(
            submitter=submitter,
            text='Test complaint',
            location='Tehran',
            occurred_at=timezone.now(),
            status=Complaint.Status.CASE_CREATED
        )
        
        # Create case
        self.case = ComplaintCase.create_from_complaint(complaint=complaint)
        self.case.is_public = True
        self.case.save()

    def test_public_toggle_updates_database(self):
        """Test public/private toggle updates database"""
        self.client.force_authenticate(user=self.police_chief)
        
        data = {'is_public': False}
        response = self.client.patch(
            f'/api/cases/{self.case.id}/update/',
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        self.case.refresh_from_db()
        self.assertFalse(self.case.is_public)

    def test_public_toggle_response(self):
        """Test public/private toggle response contains updated status"""
        self.client.force_authenticate(user=self.police_chief)
        
        data = {'is_public': False}
        response = self.client.patch(
            f'/api/cases/{self.case.id}/update/',
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        self.assertIn('is_public', response.data)
        self.assertFalse(response.data['is_public'])