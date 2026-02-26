from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework import status
from django.core.management import call_command

from apps.accounts.models import Role
from apps.cases.models import CrimeSceneCase

User = get_user_model()


class CreateCrimeSceneCaseTest(TestCase):
    """
    Tests for crime scene case creation
    
    Test cases:
    - Only police ranks (except cadet) can create crime scene cases
    - Regular users cannot create cases
    - reporting_officer is automatically set to the current user
    """

    def setUp(self):
        """Initial setup for each test - create users with different roles"""
        self.client = APIClient()
        
        # Bootstrap roles
        call_command('bootstrap_roles')

        # Get role instances
        self.detective_role = Role.objects.get(name='Detective')
        self.sergeant_role = Role.objects.get(name='Sergeant')
        self.captain_role = Role.objects.get(name='Captain')
        self.chief_role = Role.objects.get(name='Chief')
        self.cadet_role = Role.objects.get(name='Cadet')
        self.police_officer_role = Role.objects.get(name='Police Officer')
        self.patrol_officer_role = Role.objects.get(name='Patrol Officer')
        self.citizen_role = Role.objects.get(name='Citizen')

        # Regular user (citizen)
        self.regular_user = User.objects.create_user(
            username='regular_user',
            email='regular@test.com',
            password='test123',
            phone='09111111111',
            national_id='1111111111',
            main_role=self.citizen_role
        )

        # Police officer
        self.police_officer = User.objects.create_user(
            username='police_officer',
            email='officer@test.com',
            password='test123',
            phone='09222222222',
            national_id='2222222222',
            main_role=self.police_officer_role
        )

        # Patrol officer
        self.patrol_officer = User.objects.create_user(
            username='patrol_officer',
            email='patrol@test.com',
            password='test123',
            phone='09333333333',
            national_id='3333333333',
            main_role=self.patrol_officer_role
        )

        # Sergeant
        self.sergeant = User.objects.create_user(
            username='sergeant',
            email='sergeant@test.com',
            password='test123',
            phone='09444444444',
            national_id='4444444444',
            main_role=self.sergeant_role
        )

        # Detective
        self.detective = User.objects.create_user(
            username='detective',
            email='detective@test.com',
            password='test123',
            phone='09555555555',
            national_id='5555555555',
            main_role=self.detective_role
        )

        # Captain
        self.captain = User.objects.create_user(
            username='captain',
            email='captain@test.com',
            password='test123',
            phone='09666666666',
            national_id='6666666666',
            main_role=self.captain_role
        )

        # Police chief
        self.police_chief = User.objects.create_user(
            username='police_chief',
            email='chief@test.com',
            password='test123',
            phone='09777777777',
            national_id='7777777777',
            main_role=self.chief_role
        )

        # Cadet
        self.cadet = User.objects.create_user(
            username='cadet',
            email='cadet@test.com',
            password='test123',
            phone='09888888888',
            national_id='8888888888',
            main_role=self.cadet_role
        )

        # Case data for testing
        self.case_data = {
            'title': 'Test Crime Scene',
            'description': 'Test description of the crime',
            'location': 'Tehran, Iran',
            'occurred_at': timezone.now().isoformat(),
            'witnesses': ''
        }

    def test_police_officer_can_create_case(self):
        self.client.force_authenticate(user=self.police_officer)
        
        response = self.client.post(
            '/api/cases/crime-scene/',
            self.case_data,
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        case = CrimeSceneCase.objects.get(id=response.data['id'])
        self.assertEqual(case.reporting_officer, self.police_officer)

    def test_patrol_officer_can_create_case(self):
        self.client.force_authenticate(user=self.patrol_officer)
        
        response = self.client.post(
            '/api/cases/crime-scene/',
            self.case_data,
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        case = CrimeSceneCase.objects.get(id=response.data['id'])
        self.assertEqual(case.reporting_officer, self.patrol_officer)

    def test_sergeant_can_create_case(self):
        self.client.force_authenticate(user=self.sergeant)
        
        response = self.client.post(
            '/api/cases/crime-scene/',
            self.case_data,
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        case = CrimeSceneCase.objects.get(id=response.data['id'])
        self.assertEqual(case.reporting_officer, self.sergeant)

    def test_detective_can_create_case(self):
        self.client.force_authenticate(user=self.detective)
        
        response = self.client.post(
            '/api/cases/crime-scene/',
            self.case_data,
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        case = CrimeSceneCase.objects.get(id=response.data['id'])
        self.assertEqual(case.reporting_officer, self.detective)

    def test_captain_can_create_case(self):
        self.client.force_authenticate(user=self.captain)
        
        response = self.client.post(
            '/api/cases/crime-scene/',
            self.case_data,
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        case = CrimeSceneCase.objects.get(id=response.data['id'])
        self.assertEqual(case.reporting_officer, self.captain)

    def test_police_chief_can_create_case(self):
        self.client.force_authenticate(user=self.police_chief)
        
        response = self.client.post(
            '/api/cases/crime-scene/',
            self.case_data,
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        case = CrimeSceneCase.objects.get(id=response.data['id'])
        self.assertEqual(case.reporting_officer, self.police_chief)


    def test_regular_user_cannot_create_case(self):
        self.client.force_authenticate(user=self.regular_user)
        
        response = self.client.post(
            '/api/cases/crime-scene/',
            self.case_data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_cadet_cannot_create_case(self):
        self.client.force_authenticate(user=self.cadet)
        
        response = self.client.post(
            '/api/cases/crime-scene/',
            self.case_data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_unauthenticated_user_cannot_create_case(self):
        response = self.client.post(
            '/api/cases/crime-scene/',
            self.case_data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
