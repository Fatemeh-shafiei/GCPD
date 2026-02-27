"""
Test Suspects Operations

Tests for suspect operations including:
- Adding suspect only by case detective (in correct status)
- Acquitting suspect only by case detective (with reason, in correct status)
- Acquitting without reason → error
- List of suspects under intense wanted
- Sorting suspects by wanted_score
"""

from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework import status
from django.core.management import call_command

from apps.complaints.models import Complaint
from apps.cases.models import ComplaintCase, CrimeSceneCase, Suspect, BaseCase
from apps.accounts.models import Role

User = get_user_model()


class AddSuspectTest(TestCase):
    """Test adding suspects to cases"""

    def setUp(self):
        self.client = APIClient()
        call_command('bootstrap_roles')

        # Get roles
        detective_role = Role.objects.get(name='Detective')
        sergeant_role = Role.objects.get(name='Sergeant')
        citizen_role = Role.objects.get(name='Citizen')

        # Detective
        self.detective = User.objects.create_user(
            username='detective_add',
            email='detective@test.com',
            password='test123',
            phone='09111111111',
            national_id='1111111111',
            main_role=detective_role
        )

        # Other detective (unrelated)
        self.other_detective = User.objects.create_user(
            username='other_detective_add',
            email='other@test.com',
            password='test123',
            phone='09222222222',
            national_id='2222222222',
            main_role=detective_role
        )

        # Sergeant
        self.sergeant = User.objects.create_user(
            username='sergeant_add',
            email='sergeant@test.com',
            password='test123',
            phone='09333333333',
            national_id='3333333333',
            main_role=sergeant_role
        )

        # Suspect user
        self.suspect_user = User.objects.create_user(
            username='suspect_user_add',
            email='suspect@test.com',
            password='test123',
            phone='09444444444',
            national_id='4444444444',
            main_role=citizen_role
        )

        # Create submitter
        submitter = User.objects.create_user(
            username='submitter_add',
            email='submitter@test.com',
            password='test123',
            phone='09555555555',
            national_id='5555555555',
            main_role=citizen_role
        )

        # Create complaint with UNDER_OFFICER_REVIEW status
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
        self.case.status = ComplaintCase.Status.INVESTIGATION_BY_DETECTIVE
        self.case.save()

        # Create case in wrong status
        submitter2 = User.objects.create_user(
            username='submitter_add2',
            email='submitter2@test.com',
            password='test123',
            phone='09666666666',
            national_id='6666666666',
            main_role=citizen_role
        )

        complaint2 = Complaint.objects.create(
            submitter=submitter2,
            text='Test complaint 2',
            location='Tehran',
            occurred_at=timezone.now(),
            status=Complaint.Status.UNDER_OFFICER_REVIEW
        )

        complaint2.transition_to(Complaint.Status.CASE_CREATED)
        self.case_wrong_status = ComplaintCase.objects.get(complaint=complaint2)
        self.case_wrong_status.detective = self.detective
        self.case_wrong_status.status = ComplaintCase.Status.ARREST_AND_INTERROGATION
        self.case_wrong_status.save()

    def test_detective_can_add_suspect_in_correct_status(self):
        """Test detective can add suspect in correct case status"""
        self.client.force_authenticate(user=self.detective)
        
        data = {
            'user_id': self.suspect_user.id,
            'crime_level': 2,
            'notes': 'Test suspect notes'
        }
        
        response = self.client.post(
            f'/api/cases/{self.case.id}/suspects/create/',
            data,
            format='json'
        )
     
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        
        suspect = Suspect.objects.get(case=self.case, user=self.suspect_user)
        self.assertEqual(suspect.status, Suspect.Status.UNDER_DETECTIVE_INVESTIGATION)

    def test_other_detective_cannot_add_suspect(self):
        """Test other detective cannot add suspect"""
        self.client.force_authenticate(user=self.other_detective)
        
        data = {
            'user_id': self.suspect_user.id,
            'crime_level': 2
        }
        
        response = self.client.post(
            f'/api/cases/{self.case.id}/suspects/create/',
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_sergeant_cannot_add_suspect(self):
        """Test sergeant cannot add suspect"""
        self.client.force_authenticate(user=self.sergeant)
        
        data = {
            'user_id': self.suspect_user.id,
            'crime_level': 2
        }
        
        response = self.client.post(
            f'/api/cases/{self.case.id}/suspects/create/',
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_cannot_add_suspect_in_wrong_status(self):
        """Test cannot add suspect in wrong case status"""
        self.client.force_authenticate(user=self.detective)
        
        data = {
            'user_id': self.suspect_user.id,
            'crime_level': 2
        }
        
        response = self.client.post(
            f'/api/cases/{self.case_wrong_status.id}/suspects/create/',
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class AcquitSuspectTest(TestCase):
    """Test acquitting suspects"""

    def setUp(self):
        self.client = APIClient()
        call_command('bootstrap_roles')

        # Get roles
        detective_role = Role.objects.get(name='Detective')
        citizen_role = Role.objects.get(name='Citizen')

        # Detective
        self.detective = User.objects.create_user(
            username='detective_acquit',
            email='detective_acquit@test.com',
            password='test123',
            phone='09111111111',
            national_id='1111111111',
            main_role=detective_role
        )

        # Other detective
        self.other_detective = User.objects.create_user(
            username='other_detective_acquit',
            email='other_acquit@test.com',
            password='test123',
            phone='09222222222',
            national_id='2222222222',
            main_role=detective_role
        )

        # Suspect user
        self.suspect_user = User.objects.create_user(
            username='suspect_user_acquit',
            email='suspect_acquit@test.com',
            password='test123',
            phone='09333333333',
            national_id='3333333333',
            main_role=citizen_role
        )

        # Create submitter
        submitter = User.objects.create_user(
            username='submitter_acquit',
            email='submitter_acquit@test.com',
            password='test123',
            phone='09444444444',
            national_id='4444444444',
            main_role=citizen_role
        )

        # Create complaint with UNDER_OFFICER_REVIEW status
        complaint = Complaint.objects.create(
            submitter=submitter,
            text='Test complaint',
            location='Tehran',
            occurred_at=timezone.now(),
            status=Complaint.Status.UNDER_OFFICER_REVIEW
        )

        # Transition to CASE_CREATED to trigger signal
        complaint.transition_to(Complaint.Status.CASE_CREATED)
        self.case = ComplaintCase.objects.get(complaint=complaint)
        self.case.detective = self.detective
        self.case.status = ComplaintCase.Status.INVESTIGATION_BY_DETECTIVE
        self.case.save()

        # Create suspect
        self.suspect = Suspect.objects.create(
            case=self.case,
            user=self.suspect_user,
            crime_level=2,
            status=Suspect.Status.UNDER_DETECTIVE_INVESTIGATION
        )

    def test_detective_can_acquit_suspect_with_reason(self):
        """Test detective can acquit suspect with reason"""
        self.client.force_authenticate(user=self.detective)
        
        data = {
            'status': Suspect.Status.INVESTIGATION_ACQUITTED,
            'reason': 'Insufficient evidence to continue investigation'
        }
        
        response = self.client.patch(
            f'/api/cases/suspects/{self.suspect.id}/update/',
            data,
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        self.suspect.refresh_from_db()
        self.assertEqual(self.suspect.status, Suspect.Status.INVESTIGATION_ACQUITTED)

    def test_cannot_acquit_without_reason(self):
        """Test cannot acquit without reason"""
        self.client.force_authenticate(user=self.detective)
        
        data = {
            'status': Suspect.Status.INVESTIGATION_ACQUITTED
        }
        
        response = self.client.patch(
            f'/api/cases/suspects/{self.suspect.id}/update/',
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_other_detective_cannot_acquit(self):
        """Test other detective cannot acquit suspect"""
        self.client.force_authenticate(user=self.other_detective)
        
        data = {
            'status': Suspect.Status.INVESTIGATION_ACQUITTED,
            'reason': 'Not involved'
        }
        
        response = self.client.patch(
            f'/api/cases/suspects/{self.suspect.id}/update/',
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class IntenseWantedSuspectListViewTest(TestCase):
    """Test intense wanted suspects list view"""

    def setUp(self):
        self.client = APIClient()
        call_command('bootstrap_roles')

        citizen_role = Role.objects.get(name='Citizen')

        # Create suspect users
        self.suspect_user1 = User.objects.create_user(
            username='suspect_user1_wanted',
            email='suspect1_wanted@test.com',
            password='test123',
            phone='09111111111',
            national_id='1111111111',
            main_role=citizen_role
        )

        self.suspect_user2 = User.objects.create_user(
            username='suspect_user2_wanted',
            email='suspect2_wanted@test.com',
            password='test123',
            phone='09222222222',
            national_id='2222222222',
            main_role=citizen_role
        )

        self.suspect_user3 = User.objects.create_user(
            username='suspect_user3_wanted',
            email='suspect3_wanted@test.com',
            password='test123',
            phone='09333333333',
            national_id='3333333333',
            main_role=citizen_role
        )

        # Create submitter
        submitter = User.objects.create_user(
            username='submitter_wanted',
            email='submitter_wanted@test.com',
            password='test123',
            phone='09444444444',
            national_id='4444444444',
            main_role=citizen_role
        )

        # Create complaint with UNDER_OFFICER_REVIEW status
        complaint = Complaint.objects.create(
            submitter=submitter,
            text='Test complaint',
            location='Tehran',
            occurred_at=timezone.now() - timezone.timedelta(days=60),
            status=Complaint.Status.UNDER_OFFICER_REVIEW
        )

        # Transition to CASE_CREATED to trigger signal
        complaint.transition_to(Complaint.Status.CASE_CREATED)
        self.case = ComplaintCase.objects.get(complaint=complaint)

        # Create suspects with different wanted scores
        self.suspect_high = Suspect.objects.create(
            case=self.case,
            user=self.suspect_user1,
            crime_level=4,
            status=Suspect.Status.INTENSE_WANTED,
            wanted_score=480
        )

        self.suspect_medium = Suspect.objects.create(
            case=self.case,
            user=self.suspect_user2,
            crime_level=2,
            status=Suspect.Status.INTENSE_WANTED,
            wanted_score=120
        )

        self.suspect_low = Suspect.objects.create(
            case=self.case,
            user=self.suspect_user3,
            crime_level=1,
            status=Suspect.Status.INTENSE_WANTED,
            wanted_score=60
        )

        # Create suspect that is not intense wanted
        self.suspect_not_wanted = Suspect.objects.create(
            case=self.case,
            user=User.objects.create_user(
                username='suspect_user4_wanted',
                email='suspect4_wanted@test.com',
                password='test123',
                phone='09555555555',
                national_id='5555555555',
                main_role=citizen_role
            ),
            crime_level=3,
            status=Suspect.Status.WANTED,
            wanted_score=180
        )

    def test_public_can_view_intense_wanted_suspects(self):
        """Test public can view intense wanted suspects"""
        self.client.logout()
        
        response = self.client.get('/api/cases/suspects/intense-wanted/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_intense_wanted_list_only_shows_intense_wanted(self):
        """Test list only shows suspects with INTENSE_WANTED status"""
        response = self.client.get('/api/cases/suspects/intense-wanted/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 3)
        
        suspect_ids = [s['id'] for s in response.data]
        self.assertIn(self.suspect_high.id, suspect_ids)
        self.assertIn(self.suspect_medium.id, suspect_ids)
        self.assertIn(self.suspect_low.id, suspect_ids)
        self.assertNotIn(self.suspect_not_wanted.id, suspect_ids)

    def test_intense_wanted_sorted_by_wanted_score(self):
        """Test suspects are sorted by wanted_score descending"""
        response = self.client.get('/api/cases/suspects/intense-wanted/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        self.assertEqual(response.data[0]['id'], self.suspect_high.id)
        self.assertEqual(response.data[1]['id'], self.suspect_medium.id)
        self.assertEqual(response.data[2]['id'], self.suspect_low.id)
        
        self.assertEqual(response.data[0]['wanted_score'], 480)
        self.assertEqual(response.data[1]['wanted_score'], 120)
        self.assertEqual(response.data[2]['wanted_score'], 60)

    def test_reward_amount_calculation(self):
        """Test reward amount is calculated correctly"""
        response = self.client.get('/api/cases/suspects/intense-wanted/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        self.assertEqual(response.data[0]['reward_amount'], 480 * 20_000_000)
        self.assertEqual(response.data[1]['reward_amount'], 120 * 20_000_000)
        self.assertEqual(response.data[2]['reward_amount'], 60 * 20_000_000)


class SuspectListViewTest(TestCase):
    """Test suspect list view with filters"""

    def setUp(self):
        self.client = APIClient()
        call_command('bootstrap_roles')

        # Get roles
        police_role = Role.objects.get(name='Police Officer')
        citizen_role = Role.objects.get(name='Citizen')

        # Police user
        self.police = User.objects.create_user(
            username='police_list',
            email='police_list@test.com',
            password='test123',
            phone='09111111111',
            national_id='1111111111',
            main_role=police_role
        )

        # Create submitter
        submitter = User.objects.create_user(
            username='submitter_list',
            email='submitter_list@test.com',
            password='test123',
            phone='09222222222',
            national_id='2222222222',
            main_role=citizen_role
        )

        # Create complaint with UNDER_OFFICER_REVIEW status
        complaint = Complaint.objects.create(
            submitter=submitter,
            text='Test complaint',
            location='Tehran',
            occurred_at=timezone.now(),
            status=Complaint.Status.UNDER_OFFICER_REVIEW
        )

        # Transition to CASE_CREATED to trigger signal
        complaint.transition_to(Complaint.Status.CASE_CREATED)
        self.case = ComplaintCase.objects.get(complaint=complaint)

        # Create suspects
        for i in range(5):
            user = User.objects.create_user(
                username=f'suspect_user{i}_list',
                email=f'suspect{i}_list@test.com',
                password='test123',
                phone=f'0933333333{i}',
                national_id=f'333333333{i}',
                main_role=citizen_role
            )

            Suspect.objects.create(
                case=self.case,
                user=user,
                crime_level=1,
                status=Suspect.Status.UNDER_DETECTIVE_INVESTIGATION,
                wanted_score=20*i
            )

    def test_police_can_view_suspects(self):
        """Test police can view suspects list"""
        self.client.force_authenticate(user=self.police)
        response = self.client.get('/api/cases/suspects/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_filter_suspects_by_case_id(self):
        """Test filter suspects by case_id"""
        self.client.force_authenticate(user=self.police)
        
        response = self.client.get(f'/api/cases/suspects/?case_id={self.case.id}')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 5)

    def test_filter_suspects_by_status(self):
        """Test filter suspects by status"""
        self.client.force_authenticate(user=self.police)
        
        response = self.client.get(
            '/api/cases/suspects/?status=under_detective_investigation'
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 5)

    def test_filter_suspects_by_min_score(self):
        """Test filter suspects by minimum wanted_score"""
        self.client.force_authenticate(user=self.police)
        
        response = self.client.get('/api/cases/suspects/?min_score=30')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        for suspect in response.data:
            self.assertGreaterEqual(suspect['wanted_score'], 30)

    def test_suspects_sorted_by_wanted_score(self):
        """Test suspects are sorted by wanted_score descending"""
        self.client.force_authenticate(user=self.police)

        response = self.client.get('/api/cases/suspects/')

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        scores = [s['wanted_score'] for s in response.data]
        self.assertEqual(scores, sorted(scores, reverse=True))


class SuspectArrestTest(TestCase):
    """Test arresting suspects by police/patrol officers"""

    def setUp(self):
        self.client = APIClient()
        call_command('bootstrap_roles')

        # Get roles
        police_officer_role = Role.objects.get(name='Police Officer')
        patrol_officer_role = Role.objects.get(name='Patrol Officer')
        detective_role = Role.objects.get(name='Detective')
        citizen_role = Role.objects.get(name='Citizen')

        # Police officer
        self.police_officer = User.objects.create_user(
            username='police_officer_arrest',
            email='police_arrest@test.com',
            password='test123',
            phone='09111111111',
            national_id='1111111111',
            main_role=police_officer_role
        )

        # Patrol officer
        self.patrol_officer = User.objects.create_user(
            username='patrol_officer_arrest',
            email='patrol_arrest@test.com',
            password='test123',
            phone='09222222222',
            national_id='2222222222',
            main_role=patrol_officer_role
        )

        # Another police officer (not assigned to case)
        self.other_police = User.objects.create_user(
            username='other_police_arrest',
            email='other_arrest@test.com',
            password='test123',
            phone='09333333333',
            national_id='3333333333',
            main_role=police_officer_role
        )

        # Detective
        self.detective = User.objects.create_user(
            username='detective_arrest',
            email='detective_arrest@test.com',
            password='test123',
            phone='09444444444',
            national_id='4444444444',
            main_role=detective_role
        )

        # Suspect user
        self.suspect_user = User.objects.create_user(
            username='suspect_user_arrest',
            email='suspect_arrest@test.com',
            password='test123',
            phone='09555555555',
            national_id='5555555555',
            main_role=citizen_role
        )

        # Create crime scene case
        self.case = CrimeSceneCase.objects.create(
            title='Test Crime Scene Case',
            description='Test case for arrest',
            location='Tehran',
            occurred_at=timezone.now(),
            reporting_officer=self.police_officer,
            detective=self.detective,
            police_officer=self.police_officer,
            patrol_officer=self.patrol_officer,
            status=CrimeSceneCase.Status.INVESTIGATION_BY_DETECTIVE
        )

        # Create suspect in WANTED status
        self.suspect_wanted = Suspect.objects.create(
            case=self.case,
            user=self.suspect_user,
            crime_level=2,
            status=Suspect.Status.WANTED
        )

        # Create suspect in INTENSE_WANTED status
        self.suspect_intense = Suspect.objects.create(
            case=self.case,
            user=User.objects.create_user(
                username='suspect_intense_arrest',
                email='intense_arrest@test.com',
                password='test123',
                phone='09777777777',
                national_id='7777777777',
                main_role=citizen_role
            ),
            crime_level=3,
            status=Suspect.Status.INTENSE_WANTED
        )

        # Create suspect in wrong status (UNDER_DETECTIVE_INVESTIGATION)
        self.suspect_wrong_status = Suspect.objects.create(
            case=self.case,
            user=User.objects.create_user(
                username='suspect_wrong_arrest',
                email='wrong_arrest@test.com',
                password='test123',
                phone='09888888888',
                national_id='8888888888',
                main_role=citizen_role
            ),
            crime_level=1,
            status=Suspect.Status.UNDER_DETECTIVE_INVESTIGATION
        )

    def test_police_officer_can_arrest_wanted_suspect(self):
        """Test police officer can arrest suspect in WANTED status"""
        self.client.force_authenticate(user=self.police_officer)

        data = {
            'notes': 'Suspect arrested at downtown location'
        }

        response = self.client.patch(
            f'/api/cases/suspects/{self.suspect_wanted.id}/arrest/',
            data,
            format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.suspect_wanted.refresh_from_db()
        # After arrest, suspect moves to PENDING_INTERROGATION via signal
        self.assertEqual(self.suspect_wanted.status, Suspect.Status.PENDING_INTERROGATION)
        self.assertIsNotNone(self.suspect_wanted.arrest_date)

    def test_patrol_officer_can_arrest_intense_wanted_suspect(self):
        """Test patrol officer can arrest suspect in INTENSE_WANTED status"""
        self.client.force_authenticate(user=self.patrol_officer)

        data = {
            'notes': 'Arrested after pursuit'
        }

        response = self.client.patch(
            f'/api/cases/suspects/{self.suspect_intense.id}/arrest/',
            data,
            format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.suspect_intense.refresh_from_db()
        # After arrest, suspect moves to PENDING_INTERROGATION via signal
        self.assertEqual(self.suspect_intense.status, Suspect.Status.PENDING_INTERROGATION)

    def test_police_officer_can_arrest_without_notes(self):
        """Test police officer can arrest without providing notes"""
        self.client.force_authenticate(user=self.police_officer)

        data = {}

        response = self.client.patch(
            f'/api/cases/suspects/{self.suspect_wanted.id}/arrest/',
            data,
            format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.suspect_wanted.refresh_from_db()
        # After arrest, suspect moves to PENDING_INTERROGATION via signal
        self.assertEqual(self.suspect_wanted.status, Suspect.Status.PENDING_INTERROGATION)

    def test_cannot_arrest_suspect_in_wrong_status(self):
        """Test cannot arrest suspect not in WANTED or INTENSE_WANTED status"""
        self.client.force_authenticate(user=self.police_officer)

        data = {
            'notes': 'Trying to arrest'
        }

        response = self.client.patch(
            f'/api/cases/suspects/{self.suspect_wrong_status.id}/arrest/',
            data,
            format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.suspect_wrong_status.refresh_from_db()
        self.assertNotEqual(self.suspect_wrong_status.status, Suspect.Status.ARRESTED)

    def test_other_police_officer_cannot_arrest(self):
        """Test police officer not assigned to case cannot arrest"""
        self.client.force_authenticate(user=self.other_police)

        data = {
            'notes': 'Unauthorized arrest attempt'
        }

        response = self.client.patch(
            f'/api/cases/suspects/{self.suspect_wanted.id}/arrest/',
            data,
            format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_detective_cannot_arrest_suspect(self):
        """Test detective cannot use arrest endpoint (only police/patrol officers)"""
        self.client.force_authenticate(user=self.detective)

        data = {
            'notes': 'Detective arrest attempt'
        }

        response = self.client.patch(
            f'/api/cases/suspects/{self.suspect_wanted.id}/arrest/',
            data,
            format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    # Note: Case status is no longer automatically updated when suspect is arrested.
    # Case status is updated via the CaseStatusUpdateSerializer when sergeant approves
    # for arrest_and_interrogation, which transitions suspects to WANTED status.
    # Individual suspect arrests are done by police/patrol officers via the arrest endpoint.