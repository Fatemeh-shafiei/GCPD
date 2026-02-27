from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework import status
from django.core.management import call_command

from apps.complaints.models import Complaint
from apps.cases.models import ComplaintCase, Suspect
from apps.accounts.models import Role

User = get_user_model()


class DetectiveStatusUpdateTest(TestCase):
    """Test status updates performed by detective"""
    
    def setUp(self):
        self.client = APIClient()
        call_command('bootstrap_roles')
        
        # Get roles
        detective_role = Role.objects.get(name='Detective')
        sergeant_role = Role.objects.get(name='Sergeant')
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
        
        # Other detective (unrelated)
        self.other_detective = User.objects.create_user(
            username='other_detective',
            email='other@test.com',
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
        
        # Create submitter
        submitter = User.objects.create_user(
            username='submitter_status',
            email='submitter@test.com',
            password='test123',
            phone='09444444444',
            national_id='4444444444',
            main_role=citizen_role
        )

        # Create complaint with UNDER_OFFICER_REVIEW status (not CASE_CREATED to avoid signal)
        complaint = Complaint.objects.create(
            submitter=submitter,
            text='Test complaint',
            location='Tehran',
            occurred_at=timezone.now(),
            status=Complaint.Status.UNDER_OFFICER_REVIEW
        )

        # Transition to CASE_CREATED to trigger case creation
        complaint.transition_to(Complaint.Status.CASE_CREATED)
        
        # Get the case created by signal
        self.case = ComplaintCase.objects.get(complaint=complaint)
        self.case.detective = self.detective
        self.case.sergeant = self.sergeant
        self.case.status = ComplaintCase.Status.INVESTIGATION_BY_DETECTIVE
        self.case.save()
        
        # Create suspect
        self.suspect_user = User.objects.create_user(
            username='suspect_user',
            email='suspect@test.com',
            password='test123',
            phone='09555555555',
            national_id='5555555555',
            main_role=citizen_role
        )
        
        self.suspect = Suspect.objects.create(
            case=self.case,
            user=self.suspect_user,
            crime_level=2,
            status=Suspect.Status.UNDER_DETECTIVE_INVESTIGATION
        )

    def test_detective_can_submit_suspects_to_sergeant(self):
        """Test detective can submit suspects to sergeant"""
        self.client.force_authenticate(user=self.detective)
        
        data = {
            'status': ComplaintCase.Status.SUSPECT_ASSIGNED
        }
        
        response = self.client.patch(
            f'/api/cases/{self.case.id}/update/',
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        self.case.refresh_from_db()
        self.assertEqual(self.case.status, ComplaintCase.Status.SUSPECT_ASSIGNED)

    def test_other_detective_cannot_submit_suspects(self):
        """Test other detective cannot submit suspects"""
        self.client.force_authenticate(user=self.other_detective)
        
        data = {
            'status': ComplaintCase.Status.SUSPECT_ASSIGNED
        }
        
        response = self.client.patch(
            f'/api/cases/{self.case.id}/update/',
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_sergeant_cannot_submit_suspects(self):
        """Test sergeant cannot submit suspects (detective's job)"""
        self.client.force_authenticate(user=self.sergeant)
        
        data = {
            'status': ComplaintCase.Status.SUSPECT_ASSIGNED
        }
        
        response = self.client.patch(
            f'/api/cases/{self.case.id}/update/',
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class SergeantStatusUpdateTest(TestCase):
    """Test status updates performed by sergeant"""

    def setUp(self):
        self.client = APIClient()
        call_command('bootstrap_roles')

        # Get roles
        detective_role = Role.objects.get(name='Detective')
        sergeant_role = Role.objects.get(name='Sergeant')
        citizen_role = Role.objects.get(name='Citizen')

        # Detective
        self.detective = User.objects.create_user(
            username='detective_sergeant_test',
            email='detective@test.com',
            password='test123',
            phone='09111111111',
            national_id='1111111111',
            main_role=detective_role
        )

        # Sergeant
        self.sergeant = User.objects.create_user(
            username='sergeant_test',
            email='sergeant@test.com',
            password='test123',
            phone='09222222222',
            national_id='2222222222',
            main_role=sergeant_role
        )

        # Other sergeant (unrelated)
        self.other_sergeant = User.objects.create_user(
            username='other_sergeant_test',
            email='other@test.com',
            password='test123',
            phone='09333333333',
            national_id='3333333333',
            main_role=sergeant_role
        )

        # Create submitter
        submitter = User.objects.create_user(
            username='submitter_sergeant_test',
            email='submitter_sergeant@test.com',
            password='test123',
            phone='09444444445',
            national_id='4444444445',
            main_role=citizen_role
        )

        # Create complaint with UNDER_OFFICER_REVIEW status (not CASE_CREATED to avoid signal)
        complaint = Complaint.objects.create(
            submitter=submitter,
            text='Test complaint for sergeant',
            location='Tehran',
            occurred_at=timezone.now(),
            status=Complaint.Status.UNDER_OFFICER_REVIEW
        )

        # Transition to CASE_CREATED to trigger case creation
        complaint.transition_to(Complaint.Status.CASE_CREATED)
        
        # Get the case created by signal
        self.case = ComplaintCase.objects.get(complaint=complaint)
        self.case.detective = self.detective
        self.case.sergeant = self.sergeant
        self.case.status = ComplaintCase.Status.SUSPECT_ASSIGNED
        self.case.save()
        
        # Create suspect
        self.suspect_user = User.objects.create_user(
            username='suspect_user',
            email='suspect@test.com',
            password='test123',
            phone='09555555555',
            national_id='5555555555',
            main_role=citizen_role
        )
        
        self.suspect = Suspect.objects.create(
            case=self.case,
            user=self.suspect_user,
            crime_level=2,
            status=Suspect.Status.UNDER_SERGEANT_REVIEW
        )

    def test_sergeant_can_approve_for_review(self):
        """Test sergeant can approve suspects for review"""
        self.client.force_authenticate(user=self.sergeant)

        data = {
            'status': ComplaintCase.Status.REVIEW
        }

        response = self.client.patch(
            f'/api/cases/{self.case.id}/update/',
            data,
            format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.case.refresh_from_db()
        self.assertEqual(self.case.status, ComplaintCase.Status.REVIEW)

    def test_sergeant_can_approve_for_arrest_and_interrogation(self):
        """Test sergeant can approve for arrest and interrogation"""
        # First move to REVIEW status
        self.case.status = ComplaintCase.Status.REVIEW
        self.case.save()

        self.client.force_authenticate(user=self.sergeant)

        data = {
            'status': ComplaintCase.Status.ARREST_AND_INTERROGATION
        }

        response = self.client.patch(
            f'/api/cases/{self.case.id}/update/',
            data,
            format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.case.refresh_from_db()
        self.assertEqual(self.case.status, ComplaintCase.Status.ARREST_AND_INTERROGATION)

    def test_sergeant_can_reject_case_back_to_detective(self):
        """Test sergeant can reject case back to detective"""
        self.client.force_authenticate(user=self.sergeant)

        data = {
            'status': ComplaintCase.Status.INVESTIGATION_BY_DETECTIVE,
            'rejection_reason': 'Insufficient evidence to proceed'
        }

        response = self.client.patch(
            f'/api/cases/{self.case.id}/update/',
            data,
            format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.case.refresh_from_db()
        self.assertEqual(self.case.status, ComplaintCase.Status.INVESTIGATION_BY_DETECTIVE)

    def test_other_sergeant_cannot_approve_for_review(self):
        """Test other sergeant cannot approve for review"""
        self.client.force_authenticate(user=self.other_sergeant)

        data = {
            'status': ComplaintCase.Status.REVIEW
        }

        response = self.client.patch(
            f'/api/cases/{self.case.id}/update/',
            data,
            format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_detective_cannot_approve_for_review(self):
        """Test detective cannot approve for review (sergeant's job)"""
        self.client.force_authenticate(user=self.detective)

        data = {
            'status': ComplaintCase.Status.REVIEW
        }

        response = self.client.patch(
            f'/api/cases/{self.case.id}/update/',
            data,
            format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class UnauthorizedStatusUpdateTest(TestCase):
    """Test unauthorized status update attempts"""

    def setUp(self):
        self.client = APIClient()
        call_command('bootstrap_roles')

        # Get roles
        detective_role = Role.objects.get(name='Detective')
        sergeant_role = Role.objects.get(name='Sergeant')
        citizen_role = Role.objects.get(name='Citizen')

        # Regular user
        self.regular_user = User.objects.create_user(
            username='regular_user_unauth',
            email='regular@test.com',
            password='test123',
            phone='09111111111',
            national_id='1111111111',
            main_role=citizen_role
        )

        # Detective
        self.detective = User.objects.create_user(
            username='detective_unauth',
            email='detective@test.com',
            password='test123',
            phone='09222222222',
            national_id='2222222222',
            main_role=detective_role
        )

        # Sergeant
        self.sergeant = User.objects.create_user(
            username='sergeant_unauth',
            email='sergeant@test.com',
            password='test123',
            phone='09333333333',
            national_id='3333333333',
            main_role=sergeant_role
        )

        # Create submitter
        submitter = User.objects.create_user(
            username='submitter_unauth',
            email='submitter_unauth@test.com',
            password='test123',
            phone='09444444446',
            national_id='4444444446',
            main_role=citizen_role
        )

        # Create complaint with UNDER_OFFICER_REVIEW status
        complaint = Complaint.objects.create(
            submitter=submitter,
            text='Test complaint unauth',
            location='Tehran',
            occurred_at=timezone.now(),
            status=Complaint.Status.UNDER_OFFICER_REVIEW
        )

        complaint.transition_to(Complaint.Status.CASE_CREATED)
        self.case = ComplaintCase.objects.get(complaint=complaint)
        self.case.detective = self.detective
        self.case.sergeant = self.sergeant
        self.case.status = ComplaintCase.Status.INVESTIGATION_BY_DETECTIVE
        self.case.save()

    def test_regular_user_cannot_change_status(self):
        """Test regular user cannot change case status"""
        self.client.force_authenticate(user=self.regular_user)
        
        data = {
            'status': ComplaintCase.Status.SUSPECT_ASSIGNED
        }
        
        response = self.client.patch(
            f'/api/cases/{self.case.id}/update/',
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_invalid_status_transition(self):
        """Test invalid status transition returns error"""
        self.client.force_authenticate(user=self.detective)
        
        # Try invalid transition
        data = {
            'status': ComplaintCase.Status.CLOSED
        }
        
        response = self.client.patch(
            f'/api/cases/{self.case.id}/update/',
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class SuspectStatusUpdateTest(TestCase):
    """Test suspect status updates along with case status"""

    def setUp(self):
        self.client = APIClient()
        call_command('bootstrap_roles')

        # Get roles
        detective_role = Role.objects.get(name='Detective')
        sergeant_role = Role.objects.get(name='Sergeant')
        citizen_role = Role.objects.get(name='Citizen')

        # Detective
        self.detective = User.objects.create_user(
            username='detective_suspect',
            email='detective@test.com',
            password='test123',
            phone='09111111111',
            national_id='1111111111',
            main_role=detective_role
        )

        # Sergeant
        self.sergeant = User.objects.create_user(
            username='sergeant_suspect',
            email='sergeant@test.com',
            password='test123',
            phone='09222222222',
            national_id='2222222222',
            main_role=sergeant_role
        )

        # Create submitter
        submitter = User.objects.create_user(
            username='submitter_suspect',
            email='submitter_suspect@test.com',
            password='test123',
            phone='09333333334',
            national_id='3333333334',
            main_role=citizen_role
        )

        # Create complaint with UNDER_OFFICER_REVIEW status
        complaint = Complaint.objects.create(
            submitter=submitter,
            text='Test complaint suspect',
            location='Tehran',
            occurred_at=timezone.now(),
            status=Complaint.Status.UNDER_OFFICER_REVIEW
        )

        complaint.transition_to(Complaint.Status.CASE_CREATED)
        self.case = ComplaintCase.objects.get(complaint=complaint)
        self.case.detective = self.detective
        self.case.sergeant = self.sergeant
        self.case.status = ComplaintCase.Status.INVESTIGATION_BY_DETECTIVE
        self.case.save()
        
        # Create suspects
        self.suspect_user1 = User.objects.create_user(
            username='suspect_user1',
            email='suspect1@test.com',
            password='test123',
            phone='09444444444',
            national_id='4444444444',
            main_role=citizen_role
        )
        
        self.suspect_user2 = User.objects.create_user(
            username='suspect_user2',
            email='suspect2@test.com',
            password='test123',
            phone='09555555555',
            national_id='5555555555',
            main_role=citizen_role
        )
        
        self.suspect1 = Suspect.objects.create(
            case=self.case,
            user=self.suspect_user1,
            crime_level=2,
            status=Suspect.Status.UNDER_DETECTIVE_INVESTIGATION
        )
        
        self.suspect2 = Suspect.objects.create(
            case=self.case,
            user=self.suspect_user2,
            crime_level=3,
            status=Suspect.Status.UNDER_DETECTIVE_INVESTIGATION
        )

    def test_suspect_status_updates_with_case_status(self):
        """Test suspect status updates when case status changes"""
        self.client.force_authenticate(user=self.detective)
        
        data = {
            'status': ComplaintCase.Status.SUSPECT_ASSIGNED
        }
        
        response = self.client.patch(
            f'/api/cases/{self.case.id}/update/',
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        self.suspect1.refresh_from_db()
        self.suspect2.refresh_from_db()
        
        self.assertEqual(self.suspect1.status, Suspect.Status.UNDER_SERGEANT_REVIEW)
        self.assertEqual(self.suspect2.status, Suspect.Status.UNDER_SERGEANT_REVIEW)

    def test_suspect_status_not_updated_on_failed_transition(self):
        """Test suspect status does not change on failed case transition"""
        initial_status_1 = self.suspect1.status
        initial_status_2 = self.suspect2.status
        
        self.client.force_authenticate(user=self.detective)
        
        # Try invalid transition
        data = {
            'status': ComplaintCase.Status.CLOSED
        }
        
        response = self.client.patch(
            f'/api/cases/{self.case.id}/update/',
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        
        self.suspect1.refresh_from_db()
        self.suspect2.refresh_from_db()
        
        self.assertEqual(self.suspect1.status, initial_status_1)
        self.assertEqual(self.suspect2.status, initial_status_2)