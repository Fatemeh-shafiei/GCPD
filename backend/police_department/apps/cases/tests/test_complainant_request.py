"""
Test Complainant Request

Tests for complainant request functionality including:
- Regular user can create request
- Random cadet assignment to request
- No cadet available → error
- Only assigned cadet can approve/reject
- Rejecting with reason
- Rejecting without reason → error
- Duplicate request → error
- Request for non-public case → error
"""

from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework import status
from django.core.management import call_command

from apps.complaints.models import Complaint
from apps.cases.models import ComplaintCase, ComplainantRequest
from apps.accounts.models import Role

User = get_user_model()


class CreateComplainantRequestTest(TestCase):
    """Test creating complainant requests"""
    
    def setUp(self):
        self.client = APIClient()
        call_command('bootstrap_roles')

        # Get roles
        citizen_role = Role.objects.get(name='Citizen')
        cadet_role = Role.objects.get(name='Cadet')

        # Regular user
        self.regular_user = User.objects.create_user(
            username='regular_user',
            email='regular@test.com',
            password='test123',
            phone='09111111111',
            national_id='1111111111',
            main_role=citizen_role
        )

        # Cadets
        self.cadet1 = User.objects.create_user(
            username='cadet1',
            email='cadet1@test.com',
            password='test123',
            phone='09222222222',
            national_id='2222222222',
            main_role=cadet_role
        )

        self.cadet2 = User.objects.create_user(
            username='cadet2',
            email='cadet2@test.com',
            password='test123',
            phone='09333333333',
            national_id='3333333333',
            main_role=cadet_role
        )

        # Existing complainant
        self.existing_complainant = User.objects.create_user(
            username='existing_complainant',
            email='existing@test.com',
            password='test123',
            phone='09444444444',
            national_id='4444444444',
            main_role=citizen_role
        )

        # Create submitter
        submitter = User.objects.create_user(
            username='submitter',
            email='submitter@test.com',
            password='test123',
            phone='09555555555',
            national_id='5555555555',
            main_role=citizen_role
        )

        # Create public case
        complaint = Complaint.objects.create(
            submitter=submitter,
            text='Test complaint',
            location='Tehran',
            occurred_at=timezone.now(),
            status=Complaint.Status.CASE_CREATED
        )

        self.public_case = ComplaintCase.create_from_complaint(complaint=complaint)
        self.public_case.is_public = True
        self.public_case.save()
        self.public_case.complainants.add(self.existing_complainant)

        # Create private case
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

    def test_regular_user_can_create_request(self):
        """Test regular user can create complainant request"""
        self.client.force_authenticate(user=self.regular_user)

        data = {'reason': 'I am a victim of this crime'}

        response = self.client.post(
            f'/api/cases/{self.public_case.id}/request-complainant/',
            data,
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        # Get request by case and requester since ID might not be in response
        request = ComplainantRequest.objects.get(
            case=self.public_case,
            requester=self.regular_user
        )
        self.assertEqual(request.status, ComplainantRequest.Status.PENDING)

    def test_random_cadet_assigned_to_request(self):
        """Test random cadet is assigned to request"""
        # Create a separate case for this test to avoid conflicts
        submitter = User.objects.create_user(
            username='submitter2',
            email='submitter2@test.com',
            password='test123',
            phone='09999999999',
            national_id='9999999999',
            main_role=Role.objects.get(name='Citizen')
        )
        
        complaint = Complaint.objects.create(
            submitter=submitter,
            text='Test complaint 2',
            location='Tehran',
            occurred_at=timezone.now(),
            status=Complaint.Status.CASE_CREATED
        )
        
        test_case = ComplaintCase.create_from_complaint(complaint=complaint)
        test_case.is_public = True
        test_case.save()
        
        # Create a dedicated cadet for this test to ensure availability
        cadet_role = Role.objects.get(name='Cadet')
        test_cadet = User.objects.create_user(
            username='test_cadet',
            email='test_cadet@test.com',
            password='test123',
            phone='09888888888',
            national_id='8888888888',
            main_role=cadet_role
        )
        
        self.client.force_authenticate(user=self.regular_user)

        data = {'reason': 'I witnessed the crime'}

        response = self.client.post(
            f'/api/cases/{test_case.id}/request-complainant/',
            data,
            format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        # Get request by case and requester
        request = ComplainantRequest.objects.get(
            case=test_case,
            requester=self.regular_user
        )
        self.assertIsNotNone(request.assigned_cadet)
        # Check that assigned cadet is one of the available cadets
        cadet_ids = [self.cadet1.id, self.cadet2.id, test_cadet.id]
        self.assertIn(request.assigned_cadet.id, cadet_ids)

    def test_cannot_request_private_case(self):
        """Test cannot request for non-public case"""
        self.client.force_authenticate(user=self.regular_user)
        
        data = {'reason': 'I want to be a complainant'}
        
        response = self.client.post(
            f'/api/cases/{self.private_case.id}/request-complainant/',
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_cannot_create_duplicate_request(self):
        """Test cannot create duplicate pending request"""
        # Create initial request
        ComplainantRequest.objects.create(
            case=self.public_case,
            requester=self.regular_user,
            reason='First request',
            status=ComplainantRequest.Status.PENDING,
            assigned_cadet=self.cadet1
        )
        
        self.client.force_authenticate(user=self.regular_user)
        
        data = {'reason': 'Second request'}
        
        response = self.client.post(
            f'/api/cases/{self.public_case.id}/request-complainant/',
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_cannot_request_if_already_complainant(self):
        """Test cannot request if already complainant"""
        self.client.force_authenticate(user=self.existing_complainant)
        
        data = {'reason': 'I want to be a complainant again'}
        
        response = self.client.post(
            f'/api/cases/{self.public_case.id}/request-complainant/',
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class NoCadetAvailableTest(TestCase):
    """Test error when no cadet available"""
    
    def setUp(self):
        self.client = APIClient()
        call_command('bootstrap_roles')
        
        citizen_role = Role.objects.get(name='Citizen')
        
        # Regular user
        self.regular_user = User.objects.create_user(
            username='regular_user',
            email='regular@test.com',
            password='test123',
            phone='09111111111',
            national_id='1111111111',
            main_role=citizen_role
        )
        
        # Create public case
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
        
        self.public_case = ComplaintCase.create_from_complaint(complaint=complaint)
        self.public_case.is_public = True
        self.public_case.save()

    def test_error_when_no_cadet_available(self):
        """Test error when no cadet exists"""
        self.client.force_authenticate(user=self.regular_user)
        
        data = {'reason': 'I want to be a complainant'}
        
        response = self.client.post(
            f'/api/cases/{self.public_case.id}/request-complainant/',
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class ReviewComplainantRequestTest(TestCase):
    """Test reviewing complainant requests"""

    def setUp(self):
        self.client = APIClient()
        call_command('bootstrap_roles')

        # Get roles
        citizen_role = Role.objects.get(name='Citizen')
        cadet_role = Role.objects.get(name='Cadet')

        # Requester
        self.requester = User.objects.create_user(
            username='requester',
            email='requester@test.com',
            password='test123',
            phone='09111111111',
            national_id='1111111111',
            main_role=citizen_role
        )

        # Cadet
        self.cadet = User.objects.create_user(
            username='cadet',
            email='cadet@test.com',
            password='test123',
            phone='09222222222',
            national_id='2222222222',
            main_role=cadet_role
        )

        # Other cadet
        self.other_cadet = User.objects.create_user(
            username='other_cadet',
            email='other@test.com',
            password='test123',
            phone='09333333333',
            national_id='3333333333',
            main_role=cadet_role
        )
        
        # Create case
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
        self.case.is_public = True
        self.case.save()
        
        # Create request
        self.request = ComplainantRequest.objects.create(
            case=self.case,
            requester=self.requester,
            reason='I am a victim',
            status=ComplainantRequest.Status.PENDING,
            assigned_cadet=self.cadet
        )

    def test_assigned_cadet_can_approve(self):
        """Test assigned cadet can approve request"""
        self.client.force_authenticate(user=self.cadet)

        data = {'status': ComplainantRequest.Status.APPROVED}

        response = self.client.patch(
            f'/api/cases/complainant-requests/{self.request.id}/review/',
            data,
            format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.request.refresh_from_db()
        self.assertEqual(self.request.status, ComplainantRequest.Status.APPROVED)
        self.assertIn(self.requester, self.case.complainants.all())

    def test_assigned_cadet_can_reject_with_reason(self):
        """Test assigned cadet can reject request with reason"""
        self.client.force_authenticate(user=self.cadet)

        data = {
            'status': ComplainantRequest.Status.REJECTED,
            'rejection_reason': 'Insufficient evidence'
        }

        response = self.client.patch(
            f'/api/cases/complainant-requests/{self.request.id}/review/',
            data,
            format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.request.refresh_from_db()
        self.assertEqual(self.request.status, ComplainantRequest.Status.REJECTED)
        self.assertEqual(self.request.rejection_reason, 'Insufficient evidence')

    def test_cannot_reject_without_reason(self):
        """Test cannot reject without reason"""
        self.client.force_authenticate(user=self.cadet)

        data = {'status': ComplainantRequest.Status.REJECTED}

        response = self.client.patch(
            f'/api/cases/complainant-requests/{self.request.id}/review/',
            data,
            format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_other_cadet_cannot_review(self):
        """Test other cadet cannot review request"""
        self.client.force_authenticate(user=self.other_cadet)

        data = {'status': ComplainantRequest.Status.APPROVED}

        response = self.client.patch(
            f'/api/cases/complainant-requests/{self.request.id}/review/',
            data,
            format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_non_cadet_cannot_review(self):
        """Test non-cadet cannot review request"""
        self.client.force_authenticate(user=self.requester)

        data = {'status': ComplainantRequest.Status.APPROVED}

        response = self.client.patch(
            f'/api/cases/complainant-requests/{self.request.id}/review/',
            data,
            format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class ComplainantRequestListViewTest(TestCase):
    """Test complainant request list views"""

    def setUp(self):
        self.client = APIClient()
        call_command('bootstrap_roles')

        # Get roles
        citizen_role = Role.objects.get(name='Citizen')
        cadet_role = Role.objects.get(name='Cadet')

        # Cadet
        self.cadet = User.objects.create_user(
            username='cadet',
            email='cadet@test.com',
            password='test123',
            phone='09111111111',
            national_id='1111111111',
            main_role=cadet_role
        )

        # Requesters
        self.requester1 = User.objects.create_user(
            username='requester1',
            email='requester1@test.com',
            password='test123',
            phone='09222222222',
            national_id='2222222222',
            main_role=citizen_role
        )

        self.requester2 = User.objects.create_user(
            username='requester2',
            email='requester2@test.com',
            password='test123',
            phone='09333333333',
            national_id='3333333333',
            main_role=citizen_role
        )
        
        # Create case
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
        self.case.is_public = True
        self.case.save()
        
        # Create requests
        ComplainantRequest.objects.create(
            case=self.case,
            requester=self.requester1,
            reason='Reason 1',
            status=ComplainantRequest.Status.PENDING,
            assigned_cadet=self.cadet
        )
        
        ComplainantRequest.objects.create(
            case=self.case,
            requester=self.requester2,
            reason='Reason 2',
            status=ComplainantRequest.Status.PENDING,
            assigned_cadet=self.cadet
        )

    def test_cadet_can_view_pending_requests(self):
        """Test cadet can view pending requests"""
        self.client.force_authenticate(user=self.cadet)

        response = self.client.get('/api/cases/complainant-requests/pending/')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(response.data), 2)

    def test_user_can_view_own_requests(self):
        """Test user can view their own requests"""
        self.client.force_authenticate(user=self.requester1)

        response = self.client.get('/api/cases/complainant-requests/my/')

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        for request in response.data:
            self.assertEqual(request['requester']['id'], self.requester1.id)