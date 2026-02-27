from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework import status
from apps.complaints.models import Complaint
from apps.cases.models import ComplaintCase, CrimeSceneCase
from apps.accounts.models import Role
from django.core.management import call_command


User = get_user_model()


class PublicCaseListViewTest(TestCase):
    """Test public case listing functionality"""
    
    def setUp(self):
        self.client = APIClient()
        call_command('bootstrap_roles')
        
        self.submitter = User.objects.create_user(
            username='submitter',
            email='submitter@test.com',
            password='test123',
            phone='09222222222',
            national_id='2222222222'
        )
        
        complaint = Complaint.objects.create(
            submitter=self.submitter,
            text='Test complaint',
            location='Tehran',
            occurred_at=timezone.now(),
            status=Complaint.Status.CASE_CREATED
        )
        
        self.public_case = ComplaintCase.create_from_complaint(complaint=complaint)
        self.public_case.is_public = True
        self.public_case.save()
        
        complaint2 = Complaint.objects.create(
            submitter=self.submitter,
            text='Private complaint',
            location='Tehran',
            occurred_at=timezone.now(),
            status=Complaint.Status.CASE_CREATED
        )
        
        self.private_case = ComplaintCase.create_from_complaint(complaint=complaint2)
        self.private_case.is_public = False
        self.private_case.save()

    def test_authenticated_user_can_see_public_cases(self):
        """Test that authenticated users can see public cases"""
        self.client.force_authenticate(user=self.submitter)
        
        response = self.client.get('/api/cases/public/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        case_ids = [case['id'] for case in response.data]
        
        self.assertIn(self.public_case.id, case_ids)
        self.assertNotIn(self.private_case.id, case_ids)

    def test_unauthenticated_user_cannot_see_public_cases(self):
        """Test that unauthenticated users cannot see public cases"""
        self.client.logout()
        
        response = self.client.get('/api/cases/public/')
        
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_public_cases_show_limited_info(self):
        self.client.force_authenticate(user=self.submitter)
        response = self.client.get('/api/cases/public/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        if response.data:
            case_data = response.data[0]
            # Basic fields should be present
            self.assertIn('id', case_data)
            self.assertIn('title', case_data)
            # Sensitive fields should not be present
            self.assertNotIn('detective', case_data)
            self.assertNotIn('sergeant', case_data)


class MyCaseListViewTest(TestCase):
    """Test police personnel case listing"""
    
    def setUp(self):
        self.client = APIClient()
        call_command('bootstrap_roles')

        # Get or create roles
        detective_role, _ = Role.objects.get_or_create(name='Detective')
        sergeant_role, _ = Role.objects.get_or_create(name='Sergeant')
        citizen_role, _ = Role.objects.get_or_create(name='Citizen')
        
        # Create police users with proper roles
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
        
        self.other_detective = User.objects.create_user(
            username='other_detective',
            email='other@test.com',
            password='test123',
            phone='09333333333',
            national_id='3333333333',
            main_role=detective_role
        )
        
        # Create submitter with citizen role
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
        self.case.detective = self.detective
        self.case.save()

    def test_detective_sees_own_cases(self):
        """Test detective can see cases assigned to them"""
        self.client.force_authenticate(user=self.detective)
        response = self.client.get('/api/cases/my/')        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        case_ids = [case['id'] for case in response.data]
        self.assertIn(self.case.id, case_ids)

    def test_detective_does_not_see_others_cases(self):
        """Test detective cannot see cases assigned to others"""
        self.client.force_authenticate(user=self.other_detective)
        response = self.client.get('/api/cases/my/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        case_ids = [case['id'] for case in response.data]
        self.assertNotIn(self.case.id, case_ids)


class MyCaseListChiefViewTest(TestCase):
    """Test command-level chief access in my cases list."""

    def setUp(self):
        self.client = APIClient()
        call_command('bootstrap_roles')

        chief_role = Role.objects.get(name='Chief')
        citizen_role = Role.objects.get(name='Citizen')

        self.chief = User.objects.create_user(
            username='chief_user',
            email='chief@test.com',
            password='test123',
            phone='09155555555',
            national_id='5555555555',
            main_role=chief_role,
        )

        submitter = User.objects.create_user(
            username='submitter_chief_scope',
            email='submitter_chief_scope@test.com',
            password='test123',
            phone='09166666666',
            national_id='6666666666',
            main_role=citizen_role,
        )

        complaint_1 = Complaint.objects.create(
            submitter=submitter,
            text='Chief scope complaint 1',
            location='Tehran',
            occurred_at=timezone.now(),
            status=Complaint.Status.CASE_CREATED,
        )
        complaint_2 = Complaint.objects.create(
            submitter=submitter,
            text='Chief scope complaint 2',
            location='Karaj',
            occurred_at=timezone.now(),
            status=Complaint.Status.CASE_CREATED,
        )

        self.case_1 = ComplaintCase.create_from_complaint(complaint=complaint_1)
        self.case_2 = ComplaintCase.create_from_complaint(complaint=complaint_2)

    def test_chief_can_see_all_cases_in_my_endpoint(self):
        self.client.force_authenticate(user=self.chief)
        response = self.client.get('/api/cases/my/')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        case_ids = [case['id'] for case in response.data]
        self.assertIn(self.case_1.id, case_ids)
        self.assertIn(self.case_2.id, case_ids)


class MyComplainantCaseListViewTest(TestCase):
    """Test complainant case listing"""
    
    def setUp(self):
        self.client = APIClient()
        
        self.complainant = User.objects.create_user(
            username='complainant',
            email='complainant@test.com',
            password='test123',
            phone='09111111111',
            national_id='1111111111'
        )
        
        # Create case with complainant
        complaint = Complaint.objects.create(
            submitter=self.complainant,
            text='Test complaint',
            location='Tehran',
            occurred_at=timezone.now(),
            status=Complaint.Status.CASE_CREATED
        )
        
        self.case = ComplaintCase.create_from_complaint(complaint=complaint)

    def test_complainant_sees_own_cases(self):
        """Test complainant can see cases they are involved in"""
        self.client.force_authenticate(user=self.complainant)
        response = self.client.get('/api/cases/my-as-complainant/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        case_ids = [case['id'] for case in response.data]
        self.assertIn(self.case.id, case_ids)


class UnauthorizedCaseAccessTest(TestCase):
    """Test unauthorized access to cases"""
    
    def setUp(self):
        self.client = APIClient()
        call_command('bootstrap_roles')
        
        # Get roles
        citizen_role = Role.objects.get(name='Citizen')
        detective_role = Role.objects.get(name='Detective')
        
        # Regular user with citizen role
        self.regular_user = User.objects.create_user(
            username='regular_user',
            email='regular@test.com',
            password='test123',
            phone='09111111111',
            national_id='1111111111',
            main_role=citizen_role
        )
        
        # Detective user (for cases where we need a detective)
        self.detective = User.objects.create_user(
            username='detective',
            email='detective@test.com',
            password='test123',
            phone='09333333333',
            national_id='3333333333',
            main_role=detective_role
        )
        
        # Create private case
        submitter = User.objects.create_user(
            username='submitter',
            email='submitter@test.com',
            password='test123',
            phone='09222222222',
            national_id='2222222222',
            main_role=citizen_role
        )
        
        complaint = Complaint.objects.create(
            submitter=submitter,
            text='Test complaint',
            location='Tehran',
            occurred_at=timezone.now(),
            status=Complaint.Status.CASE_CREATED
        )
        
        self.private_case = ComplaintCase.create_from_complaint(complaint=complaint)
        self.private_case.is_public = False
        self.private_case.detective = self.detective
        self.private_case.save()
        
        # Create public case
        complaint2 = Complaint.objects.create(
            submitter=submitter,
            text='Test complaint 2',
            location='Tehran',
            occurred_at=timezone.now(),
            status=Complaint.Status.CASE_CREATED
        )
        
        self.public_case = ComplaintCase.create_from_complaint(complaint=complaint2)
        self.public_case.is_public = True
        self.public_case.save()

    def test_regular_user_cannot_access_private_case(self):
        """Test regular user cannot access private case details"""
        self.client.force_authenticate(user=self.regular_user)
        response = self.client.get(f'/api/cases/{self.private_case.id}/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_regular_user_can_access_public_case(self):
        """Test regular user can access public case details"""
        self.client.force_authenticate(user=self.regular_user)
        response = self.client.get(f'/api/cases/{self.public_case.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Verify that sensitive police info is not exposed
        self.assertNotIn('detective', response.data)
        self.assertNotIn('sergeant', response.data)
        self.assertNotIn('police_officer', response.data)

    def test_detective_can_access_private_case(self):
        """Test detective can access private case they are assigned to"""
        self.client.force_authenticate(user=self.detective)
        response = self.client.get(f'/api/cases/{self.private_case.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Verify that detective sees full details
        self.assertIn('detective', response.data)
