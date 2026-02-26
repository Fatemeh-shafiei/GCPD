"""
Test Case Assignments

Tests for role assignment functionality including:
- captain_id: only police chief
- detective_id: case captain
- sergeant_id: case captain
- police_officer_id: case detective
- patrol_officer_id: case detective
- Multiple role assignments at once
- Invalid user_id → 404
- Police chief can also assign detective and sergeant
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


class CaptainAssignmentTest(TestCase):
    """Test captain assignment - only police chief"""
    
    def setUp(self):
        self.client = APIClient()
        call_command('bootstrap_roles')
        
        # Get roles
        chief_role = Role.objects.get(name='Chief')
        captain_role = Role.objects.get(name='Captain')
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
        
        # Captain
        self.captain = User.objects.create_user(
            username='captain',
            email='captain@test.com',
            password='test123',
            phone='09222222222',
            national_id='2222222222',
            main_role=captain_role
        )
        
        # Regular user (cannot be captain)
        self.regular_user = User.objects.create_user(
            username='regular_user',
            email='regular@test.com',
            password='test123',
            phone='09333333333',
            national_id='3333333333',
            main_role=citizen_role
        )
        
        # Create case without captain
        submitter = User.objects.create_user(
            username='submitter',
            email='submitter@test.com',
            password='test123',
            phone='09444444444',
            national_id='4444444444',
            main_role=citizen_role
        )
        
        complaint = Complaint.objects.create(
            submitter=submitter,
            text='Test complaint',
            location='Tehran',
            occurred_at=timezone.now(),
            status=Complaint.Status.CASE_CREATED
        )
        
        self.case = ComplaintCase.create_from_complaint(complaint=complaint)

    def test_police_chief_can_assign_captain(self):
        """Test police chief can assign captain"""
        self.client.force_authenticate(user=self.police_chief)
        
        data = {'captain_id': self.captain.id}
        
        response = self.client.patch(
            f'/api/cases/{self.case.id}/update/',
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        self.case.refresh_from_db()
        self.assertEqual(self.case.captain, self.captain)
        self.assertEqual(self.case.status, ComplaintCase.Status.UNDER_CAPTAIN_REVIEW)

    def test_non_chief_cannot_assign_captain(self):
        """Test non-chief cannot assign captain"""
        self.client.force_authenticate(user=self.captain)
        
        data = {'captain_id': self.captain.id}
        
        response = self.client.patch(
            f'/api/cases/{self.case.id}/update/',
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_assign_invalid_user_as_captain(self):
        """Test assigning invalid user as captain returns error"""
        self.client.force_authenticate(user=self.police_chief)
        
        data = {'captain_id': 99999}
        
        response = self.client.patch(
            f'/api/cases/{self.case.id}/update/',
            data,
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class DetectiveAssignmentTest(TestCase):
    """Test detective assignment - case captain or police chief"""
    
    def setUp(self):
        self.client = APIClient()
        call_command('bootstrap_roles')
        
        # Get roles
        chief_role = Role.objects.get(name='Chief')
        captain_role = Role.objects.get(name='Captain')
        detective_role = Role.objects.get(name='Detective')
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
        
        # Captain
        self.captain = User.objects.create_user(
            username='captain',
            email='captain@test.com',
            password='test123',
            phone='09222222222',
            national_id='2222222222',
            main_role=captain_role
        )
        
        # Detective
        self.detective = User.objects.create_user(
            username='detective',
            email='detective@test.com',
            password='test123',
            phone='09333333333',
            national_id='3333333333',
            main_role=detective_role
        )
        
        # Create case with captain
        submitter = User.objects.create_user(
            username='submitter',
            email='submitter@test.com',
            password='test123',
            phone='09444444444',
            national_id='4444444444',
            main_role=citizen_role
        )
        
        complaint = Complaint.objects.create(
            submitter=submitter,
            text='Test complaint',
            location='Tehran',
            occurred_at=timezone.now(),
            status=Complaint.Status.CASE_CREATED
        )
        
        self.case = ComplaintCase.create_from_complaint(complaint=complaint)
        self.case.captain = self.captain
        self.case.status = ComplaintCase.Status.UNDER_CAPTAIN_REVIEW
        self.case.save()

    def test_captain_can_assign_detective(self):
        """Test captain can assign detective"""
        self.client.force_authenticate(user=self.captain)
        
        data = {'detective_id': self.detective.id}
        
        response = self.client.patch(
            f'/api/cases/{self.case.id}/update/',
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        self.case.refresh_from_db()
        self.assertEqual(self.case.detective, self.detective)

    def test_police_chief_can_assign_detective(self):
        """Test police chief can assign detective (hard assign)"""
        self.client.force_authenticate(user=self.police_chief)
        
        data = {'detective_id': self.detective.id}
        
        response = self.client.patch(
            f'/api/cases/{self.case.id}/update/',
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        self.case.refresh_from_db()
        self.assertEqual(self.case.detective, self.detective)


class SergeantAssignmentTest(TestCase):
    """Test sergeant assignment - case captain or police chief"""
    
    def setUp(self):
        self.client = APIClient()
        call_command('bootstrap_roles')
        
        # Get roles
        chief_role = Role.objects.get(name='Chief')
        captain_role = Role.objects.get(name='Captain')
        sergeant_role = Role.objects.get(name='Sergeant')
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
        
        # Captain
        self.captain = User.objects.create_user(
            username='captain',
            email='captain@test.com',
            password='test123',
            phone='09222222222',
            national_id='2222222222',
            main_role=captain_role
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
        
        # Create case with captain
        submitter = User.objects.create_user(
            username='submitter',
            email='submitter@test.com',
            password='test123',
            phone='09444444444',
            national_id='4444444444',
            main_role=citizen_role
        )
        
        complaint = Complaint.objects.create(
            submitter=submitter,
            text='Test complaint',
            location='Tehran',
            occurred_at=timezone.now(),
            status=Complaint.Status.CASE_CREATED
        )
        
        self.case = ComplaintCase.create_from_complaint(complaint=complaint)
        self.case.captain = self.captain
        self.case.status = ComplaintCase.Status.UNDER_CAPTAIN_REVIEW
        self.case.save()

    def test_captain_can_assign_sergeant(self):
        """Test captain can assign sergeant"""
        self.client.force_authenticate(user=self.captain)
        
        data = {'sergeant_id': self.sergeant.id}
        
        response = self.client.patch(
            f'/api/cases/{self.case.id}/update/',
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        self.case.refresh_from_db()
        self.assertEqual(self.case.sergeant, self.sergeant)

    def test_police_chief_can_assign_sergeant(self):
        """Test police chief can assign sergeant (hard assign)"""
        self.client.force_authenticate(user=self.police_chief)
        
        data = {'sergeant_id': self.sergeant.id}
        
        response = self.client.patch(
            f'/api/cases/{self.case.id}/update/',
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        self.case.refresh_from_db()
        self.assertEqual(self.case.sergeant, self.sergeant)


class PoliceOfficerAssignmentTest(TestCase):
    """Test police officer assignment - case detective"""
    
    def setUp(self):
        self.client = APIClient()
        call_command('bootstrap_roles')
        
        # Get roles
        detective_role = Role.objects.get(name='Detective')
        police_officer_role = Role.objects.get(name='Police Officer')
        citizen_role = Role.objects.get(name='Citizen')
        
        # Detective
        self.detective = User.objects.create_user(
            username='detective',
            email='detective@test.com',
            password='test123',
            phone='09111111111',
            national_id='1111111111',
            main_role=detective_role
        )
        
        # Police officer
        self.police_officer = User.objects.create_user(
            username='police_officer',
            email='officer@test.com',
            password='test123',
            phone='09222222222',
            national_id='2222222222',
            main_role=police_officer_role
        )
        
        # Create case with detective
        submitter = User.objects.create_user(
            username='submitter',
            email='submitter@test.com',
            password='test123',
            phone='09333333333',
            national_id='3333333333',
            main_role=citizen_role
        )
        
        complaint = Complaint.objects.create(
            submitter=submitter,
            text='Test complaint',
            location='Tehran',
            occurred_at=timezone.now(),
            status=Complaint.Status.CASE_CREATED
        )
        
        self.case = ComplaintCase.create_from_complaint(complaint=complaint)
        self.case.detective = self.detective
        self.case.status = ComplaintCase.Status.INVESTIGATION_BY_DETECTIVE
        self.case.save()

    def test_detective_can_assign_police_officer(self):
        """Test detective can assign police officer"""
        self.client.force_authenticate(user=self.detective)
        
        data = {'police_officer_id': self.police_officer.id}
        
        response = self.client.patch(
            f'/api/cases/{self.case.id}/update/',
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        self.case.refresh_from_db()
        self.assertEqual(self.case.police_officer, self.police_officer)


class PatrolOfficerAssignmentTest(TestCase):
    """Test patrol officer assignment - case detective"""
    
    def setUp(self):
        self.client = APIClient()
        call_command('bootstrap_roles')
        
        # Get roles
        detective_role = Role.objects.get(name='Detective')
        patrol_officer_role = Role.objects.get(name='Patrol Officer')
        citizen_role = Role.objects.get(name='Citizen')
        
        # Detective
        self.detective = User.objects.create_user(
            username='detective',
            email='detective@test.com',
            password='test123',
            phone='09111111111',
            national_id='1111111111',
            main_role=detective_role
        )
        
        # Patrol officer
        self.patrol_officer = User.objects.create_user(
            username='patrol_officer',
            email='patrol@test.com',
            password='test123',
            phone='09222222222',
            national_id='2222222222',
            main_role=patrol_officer_role
        )
        
        # Create case with detective
        submitter = User.objects.create_user(
            username='submitter',
            email='submitter@test.com',
            password='test123',
            phone='09333333333',
            national_id='3333333333',
            main_role=citizen_role
        )
        
        complaint = Complaint.objects.create(
            submitter=submitter,
            text='Test complaint',
            location='Tehran',
            occurred_at=timezone.now(),
            status=Complaint.Status.CASE_CREATED
        )
        
        self.case = ComplaintCase.create_from_complaint(complaint=complaint)
        self.case.detective = self.detective
        self.case.status = ComplaintCase.Status.INVESTIGATION_BY_DETECTIVE
        self.case.save()

    def test_detective_can_assign_patrol_officer(self):
        """Test detective can assign patrol officer"""
        self.client.force_authenticate(user=self.detective)
        
        data = {'patrol_officer_id': self.patrol_officer.id}
        
        response = self.client.patch(
            f'/api/cases/{self.case.id}/update/',
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        self.case.refresh_from_db()
        self.assertEqual(self.case.patrol_officer, self.patrol_officer)


class MultipleAssignmentTest(TestCase):
    """Test assigning multiple roles at once"""
    
    def setUp(self):
        self.client = APIClient()
        call_command('bootstrap_roles')
        
        # Get roles
        captain_role = Role.objects.get(name='Captain')
        detective_role = Role.objects.get(name='Detective')
        sergeant_role = Role.objects.get(name='Sergeant')
        citizen_role = Role.objects.get(name='Citizen')
        
        # Captain
        self.captain = User.objects.create_user(
            username='captain',
            email='captain@test.com',
            password='test123',
            phone='09111111111',
            national_id='1111111111',
            main_role=captain_role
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
        
        # Create case with captain
        submitter = User.objects.create_user(
            username='submitter',
            email='submitter@test.com',
            password='test123',
            phone='09444444444',
            national_id='4444444444',
            main_role=citizen_role
        )
        
        complaint = Complaint.objects.create(
            submitter=submitter,
            text='Test complaint',
            location='Tehran',
            occurred_at=timezone.now(),
            status=Complaint.Status.CASE_CREATED
        )
        
        self.case = ComplaintCase.create_from_complaint(complaint=complaint)
        self.case.captain = self.captain
        self.case.status = ComplaintCase.Status.UNDER_CAPTAIN_REVIEW
        self.case.save()

    def test_assign_multiple_roles_at_once(self):
        """Test assigning multiple roles in one request"""
        self.client.force_authenticate(user=self.captain)
        
        data = {
            'detective_id': self.detective.id,
            'sergeant_id': self.sergeant.id
        }
        
        response = self.client.patch(
            f'/api/cases/{self.case.id}/update/',
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        self.case.refresh_from_db()
        self.assertEqual(self.case.detective, self.detective)
        self.assertEqual(self.case.sergeant, self.sergeant)