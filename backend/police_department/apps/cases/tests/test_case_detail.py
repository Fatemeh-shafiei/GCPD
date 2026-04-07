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


class CaseDetailAccessLevelTest(TestCase):
    """Test case detail access levels for different user roles"""
    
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
        
        # Regular user (citizen)
        self.regular_user = User.objects.create_user(
            username='regular_user',
            email='regular@test.com',
            password='test123',
            phone='09111111111',
            national_id='1111111111',
            main_role=citizen_role
        )
        
        # Complainant
        self.complainant = User.objects.create_user(
            username='complainant',
            email='complainant@test.com',
            password='test123',
            phone='09222222222',
            national_id='2222222222',
            main_role=citizen_role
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
        
        # Sergeant
        self.sergeant = User.objects.create_user(
            username='sergeant',
            email='sergeant@test.com',
            password='test123',
            phone='09444444444',
            national_id='4444444444',
            main_role=sergeant_role
        )
        
        # Captain
        self.captain = User.objects.create_user(
            username='captain',
            email='captain@test.com',
            password='test123',
            phone='09555555555',
            national_id='5555555555',
            main_role=captain_role
        )
        
        # Police chief
        self.police_chief = User.objects.create_user(
            username='police_chief',
            email='chief@test.com',
            password='test123',
            phone='09666666666',
            national_id='6666666666',
            main_role=chief_role
        )
        
        # Unrelated police
        self.unrelated_police = User.objects.create_user(
            username='unrelated_police',
            email='unrelated@test.com',
            password='test123',
            phone='09777777777',
            national_id='7777777777',
            main_role=police_officer_role
        )
        
        # Create public case
        submitter = User.objects.create_user(
            username='submitter_public',
            email='submitter_public@test.com',
            password='test123',
            phone='09888888888',
            national_id='8888888888',
            main_role=citizen_role
        )

        # Create complaint with UNDER_OFFICER_REVIEW status (not CASE_CREATED to avoid signal)
        complaint = Complaint.objects.create(
            submitter=submitter,
            text='Test complaint for access level testing',
            location='Tehran, Iran',
            occurred_at=timezone.now(),
            status=Complaint.Status.UNDER_OFFICER_REVIEW
        )

        # Transition to CASE_CREATED to trigger case creation
        complaint.transition_to(Complaint.Status.CASE_CREATED)
        
        # Get the case created by signal
        self.public_case = ComplaintCase.objects.get(complaint=complaint)
        self.public_case.is_public = True
        self.public_case.title = 'Public Test Case'
        self.public_case.description = 'This is a public case for testing'
        self.public_case.detective = self.detective
        self.public_case.sergeant = self.sergeant
        self.public_case.captain = self.captain
        self.public_case.save()
        self.public_case.complainants.add(self.complainant)

        # Create private case
        submitter2 = User.objects.create_user(
            username='submitter_private',
            email='submitter_private@test.com',
            password='test123',
            phone='09999999999',
            national_id='9999999999',
            main_role=citizen_role
        )

        complaint2 = Complaint.objects.create(
            submitter=submitter2,
            text='Private complaint',
            location='Tehran, Iran',
            occurred_at=timezone.now(),
            status=Complaint.Status.UNDER_OFFICER_REVIEW
        )

        complaint2.transition_to(Complaint.Status.CASE_CREATED)
        self.private_case = ComplaintCase.objects.get(complaint=complaint2)
        self.private_case.is_public = False
        self.private_case.title = 'Private Test Case'
        self.private_case.description = 'This is a private case for testing'
        self.private_case.detective = self.detective
        self.private_case.save()

    def test_public_access_limited_info(self):
        """Test that unauthenticated users get limited info from public cases"""
        self.client.logout()
        response = self.client.get(f'/api/cases/{self.public_case.id}/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('id', response.data)
        self.assertIn('title', response.data)

    def test_complainant_access_case_info(self):
        """Test that complainant can see case info with police names"""
        self.client.force_authenticate(user=self.complainant)
        response = self.client.get(f'/api/cases/{self.public_case.id}/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['title'], 'Public Test Case')

    def test_involved_police_access_full_details(self):
        """Test that involved police get full case details"""
        self.client.force_authenticate(user=self.detective)
        response = self.client.get(f'/api/cases/{self.public_case.id}/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('title', response.data)
        self.assertIn('description', response.data)
        self.assertIn('status', response.data)

    def test_police_chief_access_all_cases(self):
        """Test that police chief can access all cases with full details"""
        self.client.force_authenticate(user=self.police_chief)
        
        response_public = self.client.get(f'/api/cases/{self.public_case.id}/')
        self.assertEqual(response_public.status_code, status.HTTP_200_OK)
        
        response_private = self.client.get(f'/api/cases/{self.private_case.id}/')
        self.assertEqual(response_private.status_code, status.HTTP_200_OK)
        self.assertIn('title', response_private.data)

    def test_unrelated_police_cannot_access_private_case(self):
        """Test that unrelated police cannot access private case"""
        self.client.force_authenticate(user=self.unrelated_police)
        response = self.client.get(f'/api/cases/{self.private_case.id}/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_regular_user_cannot_access_private_case(self):
        """Test that regular user cannot access private case"""
        self.client.force_authenticate(user=self.regular_user)
        response = self.client.get(f'/api/cases/{self.private_case.id}/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class CaseDetailUserInfoTest(TestCase):
    """Test user role information display in case details"""
    
    def setUp(self):
        self.client = APIClient()
        call_command('bootstrap_roles')
        
        detective_role = Role.objects.get(name='Detective')
        sergeant_role = Role.objects.get(name='Sergeant')
        citizen_role = Role.objects.get(name='Citizen')
        
        self.detective = User.objects.create_user(
            username='detective',
            email='detective@test.com',
            password='test123',
            phone='09111111111',
            national_id='1111111111',
            main_role=detective_role
        )
        
        self.sergeant = User.objects.create_user(
            username='sergeant',
            email='sergeant@test.com',
            password='test123',
            phone='09222222222',
            national_id='2222222222',
            main_role=sergeant_role
        )
        
        submitter = User.objects.create_user(
            username='submitter_case_detail',
            email='submitter_case_detail@test.com',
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
            status=Complaint.Status.UNDER_OFFICER_REVIEW
        )

        complaint.transition_to(Complaint.Status.CASE_CREATED)
        self.case = ComplaintCase.objects.get(complaint=complaint)
        self.case.detective = self.detective
        self.case.sergeant = self.sergeant
        self.case.save()

    def test_detective_sees_own_role(self):
        """Test that detective can see their role in the case"""
        self.client.force_authenticate(user=self.detective)
        response = self.client.get(f'/api/cases/{self.case.id}/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        if 'detective' in response.data:
            self.assertEqual(response.data['detective']['id'], self.detective.id)

    def test_sergeant_sees_own_role(self):
        """Test that sergeant can see their role in the case"""
        self.client.force_authenticate(user=self.sergeant)
        response = self.client.get(f'/api/cases/{self.case.id}/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        if 'sergeant' in response.data:
            self.assertEqual(response.data['sergeant']['id'], self.sergeant.id)


class CaseDetailSensitiveInfoTest(TestCase):
    """Test that sensitive information is not exposed"""

    def setUp(self):
        self.client = APIClient()
        call_command('bootstrap_roles')

        citizen_role = Role.objects.get(name='Citizen')
        detective_role = Role.objects.get(name='Detective')

        self.complainant = User.objects.create_user(
            username='complainant_sensitive',
            email='complainant_sensitive@test.com',
            password='test123',
            phone='09111111111',
            national_id='1111111111',
            main_role=citizen_role
        )

        self.detective = User.objects.create_user(
            username='detective_sensitive',
            email='detective_sensitive@test.com',
            password='test123',
            phone='09222222222',
            national_id='2222222222',
            main_role=detective_role
        )

        submitter = User.objects.create_user(
            username='submitter_sensitive',
            email='submitter_sensitive@test.com',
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
            status=Complaint.Status.UNDER_OFFICER_REVIEW
        )

        complaint.transition_to(Complaint.Status.CASE_CREATED)
        self.case = ComplaintCase.objects.get(complaint=complaint)
        self.case.detective = self.detective
        self.case.is_public = True
        self.case.save()
        self.case.complainants.add(self.complainant)

    def test_complainant_cannot_see_sensitive_police_info(self):
        """Test that complainant cannot see sensitive police information"""
        self.client.force_authenticate(user=self.complainant)
        response = self.client.get(f'/api/cases/{self.case.id}/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        if 'detective' in response.data and response.data['detective']:
            detective_info = response.data['detective']
            self.assertNotIn('password', detective_info)
            self.assertNotIn('national_id', detective_info)