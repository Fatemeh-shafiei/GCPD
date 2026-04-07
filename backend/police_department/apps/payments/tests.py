from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient
from django.contrib.auth import get_user_model
from apps.accounts.models import Role
from apps.cases.models import BaseCase, CrimeSceneCase, Suspect
from .models import Payment, PaymentType, PaymentStatus
from rest_framework.test import APIClient
from django.core.management import call_command


User = get_user_model()


# class PaymentModelTests(TestCase):
#     """Test Payment model functionality."""
    
#     def setUp(self):
#         self.client = APIClient()
#         call_command('bootstrap_roles')
#         citizen_role = Role.objects.get(name='Citizen')
#         officer_role = Role.objects.get(name='Police Officer')
#         self.user = User.objects.create_user(
#             username='testuser',
#             email='test@example.com',
#             password='testpass123',
#             national_id='1234567890',
#             phone='09123456789',
#             main_role=citizen_role,
#         )

#         self.officer = User.objects.create_user(
#             username='testofficer',
#             email='testofficer@example.com',
#             password='testpass123',
#             national_id='1234577890',
#             phone='09223456789',
#             main_role=officer_role,
#         )
        
#         # Create a test case
#         self.case = CrimeSceneCase.objects.create(
#             title='Test Case',
#             description='Test Description',
#             location='Tehran',
#             occurred_at='2025-01-01T10:00:00Z',
#             reporting_officer_id=self.officer.id,
#         )
        
#         # Create a suspect
#         self.suspect = Suspect.objects.create(
#             case=self.case,
#             user=self.user,
#             crime_level=2,
#             status=Suspect.Status.WANTED
#         )
    
#     def test_payment_creation(self):
#         """Test creating a bail payment."""
#         payment = Payment.objects.create(
#             user=self.user,
#             suspect=self.suspect,
#             payment_type=PaymentType.BAIL,
#             amount=50000000,
#         )
        
#         self.assertEqual(payment.status, PaymentStatus.PENDING)
#         self.assertIsNotNone(payment.payment_id)
#         self.assertIsNone(payment.paid_at)
    
#     def test_payment_mark_as_paid(self):
#         """Test marking payment as paid."""
#         payment = Payment.objects.create(
#             user=self.user,
#             suspect=self.suspect,
#             payment_type=PaymentType.BAIL,
#             amount=50000000
#         )
        
#         payment.mark_as_paid('REF123456')
        
#         self.assertEqual(payment.status, PaymentStatus.PAID)
#         self.assertIsNotNone(payment.paid_at)
#         self.assertEqual(payment.ref_id, 'REF123456')
    
#     def test_payment_mark_as_failed(self):
#         """Test marking payment as failed."""
#         payment = Payment.objects.create(
#             user=self.user,
#             suspect=self.suspect,
#             payment_type=PaymentType.BAIL,
#             amount=50000000
#         )
        
#         payment.mark_as_failed()
        
#         self.assertEqual(payment.status, PaymentStatus.FAILED)
#         self.assertIsNone(payment.paid_at)
    
#     def test_payment_clean_invalid_amount(self):
#         """Test payment validation with invalid amount."""
#         payment = Payment(
#             user=self.user,
#             suspect=self.suspect,
#             payment_type=PaymentType.BAIL,
#             amount=-100
#         )

#         with self.assertRaises(Exception):
#             payment.full_clean()


# class PaymentAPITests(TestCase):
#     """Test Payment API endpoints."""
    
#     def setUp(self):
#         self.client = APIClient()
#         call_command('bootstrap_roles')
#         citizen_role = Role.objects.get(name='Citizen')
#         chief_role = Role.objects.get(name='Chief')
#         self.chief = User.objects.create_superuser(
#             username='admin',
#             email='admin@example.com',
#             password='adminpass123',
#             national_id='0123456789',
#             phone='09123456780',
#             main_role=chief_role,
#         )
        
#         # Create regular user
#         self.user = User.objects.create_user(
#             username='regularuser',
#             email='user@example.com',
#             password='userpass123',
#             national_id='1234567890',
#             phone='09123456789',
#             main_role=citizen_role,
#         )
        
#         # Create test case and suspect
#         self.case = CrimeSceneCase.objects.create(
#             title='Test Case',
#             description='Test Description',
#             location='Tehran',
#             occurred_at='2025-01-01T10:00:00Z',
#             reporting_officer_id=self.chief.id,
#         )
        
#         self.suspect = Suspect.objects.create(
#             case=self.case,
#             user=self.user,
#             crime_level=2,
#             status=Suspect.Status.WANTED
#         )
    
#     def test_create_payment_authenticated(self):
#         """Test creating payment with authentication."""
#         self.client.force_authenticate(user=self.chief)
        
#         data = {
#             'user': self.user.id,
#             'suspect': self.suspect.id,
#             'payment_type': 'bail',
#             'amount': 50000000,
#         }
        
#         response = self.client.post(reverse('payments:payment-create'), data)
#         self.assertEqual(response.status_code, status.HTTP_201_CREATED)
#         self.assertEqual(response.data['amount'], 50000000)
#         self.assertEqual(response.data['status'], 'pending')
#         self.assertIsNotNone(response.data['authority'])
    
#     def test_create_payment_unauthenticated(self):
#         """Test creating payment without authentication."""
#         data = {
#             'user': self.user.id,
#             'suspect': self.suspect.id,
#             'payment_type': 'bail',
#             'amount': 50000000,
#         }
        
#         response = self.client.post(reverse('payments:payment-create'), data)
        
#         self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
    
#     def test_list_payments_chief(self):
#         """Test admin can list all payments."""
#         self.client.force_authenticate(user=self.chief)

#         # Create some payments
#         Payment.objects.create(
#             user=self.user,
#             suspect=self.suspect,
#             payment_type=PaymentType.BAIL,
#             amount=50000000
#         )
#         Payment.objects.create(
#             user=self.user,
#             suspect=self.suspect,
#             payment_type=PaymentType.FINE,
#             amount=10000000
#         )

#         response = self.client.get(reverse('payments:payment-list'))

#         self.assertEqual(response.status_code, status.HTTP_200_OK)
#         self.assertEqual(len(response.data), 2)
    
#     def test_list_payments_regular_user(self):
#         """Test regular user sees only own payments."""
#         self.client.force_authenticate(user=self.user)
        
#         # Create payment for this user
#         Payment.objects.create(
#             user=self.user,
#             suspect=self.suspect,
#             payment_type=PaymentType.BAIL,
#             amount=10000000
#         )
        
#         # Create payment for another user
#         other_user = User.objects.create_user(
#             username='otheruser',
#             email='other@example.com',
#             password='pass123',
#             national_id='1111111111',
#             phone='09111111111'
#         )

#         other_suspect = Suspect.objects.create(
#             case=self.case,
#             user=other_user,
#             crime_level=2,
#             status=Suspect.Status.WANTED
#         )

#         Payment.objects.create(
#             user=other_user,
#             suspect=other_suspect,
#             payment_type=PaymentType.FINE,
#             amount=20000000
#         )
        
#         response = self.client.get(reverse('payments:payment-list'))
        
#         self.assertEqual(response.status_code, status.HTTP_200_OK)
#         self.assertEqual(len(response.data), 1)
#         self.assertEqual(response.data[0]['user'], self.user.id)
    
#     def test_payment_callback_success(self):
#         """Test successful payment callback."""
#         self.client.force_authenticate(user=self.chief)
        
#         # Create a pending payment
#         payment = Payment.objects.create(
#             user=self.user,
#             suspect=self.suspect,
#             payment_type=PaymentType.BAIL,
#             amount=50000000,
#             authority='Z123456789'
#         )
        
#         # Simulate callback from gateway
#         callback_data = {
#             'authority': 'Z123456789',
#             'ref_id': 'REF123456789',
#             'status': 'OK'
#         }
        
#         response = self.client.post(
#             reverse('payments:payment-callback'),
#             callback_data,
#             format='json'
#         )
        
#         self.assertEqual(response.status_code, status.HTTP_200_OK)
#         payment.refresh_from_db()
#         self.assertEqual(payment.status, PaymentStatus.PAID)
#         self.assertEqual(payment.ref_id, 'REF123456789')
    
#     def test_payment_callback_failure(self):
#         """Test failed payment callback."""
#         self.client.force_authenticate(user=self.chief)
        
#         payment = Payment.objects.create(
#             user=self.user,
#             suspect=self.suspect,
#             payment_type=PaymentType.BAIL,
#             amount=50000000,
#             authority='Z987654321'
#         )
        
#         callback_data = {
#             'authority': 'Z987654321',
#             'status': 'NOK'
#         }
        
#         response = self.client.post(
#             reverse('payments:payment-callback'),
#             callback_data,
#             format='json'
#         )
        
#         self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
#         payment.refresh_from_db()
#         self.assertEqual(payment.status, PaymentStatus.FAILED)
    
#     def test_payment_statistics(self):
#         """Test payment statistics endpoint."""
#         self.client.force_authenticate(user=self.chief)
        
#         # Create payments of different types
#         Payment.objects.create(
#             user=self.user,
#             suspect=self.suspect,
#             payment_type=PaymentType.BAIL,
#             amount=50000000,
#             status=PaymentStatus.PAID
#         )
#         Payment.objects.create(
#             user=self.user,
#             suspect=self.suspect,
#             payment_type=PaymentType.BAIL,
#             amount=10000000,
#             status=PaymentStatus.PENDING
#         )
        
#         response = self.client.get(reverse('payments:payment-stats'))
        
#         self.assertEqual(response.status_code, status.HTTP_200_OK)
#         self.assertEqual(response.data['total_payments'], 2)
#         self.assertEqual(response.data['total_amount'], 60000000)
#         self.assertIn('bail', response.data['by_type'])
#         self.assertIn('pending', response.data['by_status'])
#         self.assertIn('paid', response.data['by_status'])


class PaymentGatewayIntegrationTests(TestCase):
    """Test payment gateway integration (mocked)."""
    
    def setUp(self):
        self.client = APIClient()
        call_command('bootstrap_roles')
        citizen_role = Role.objects.get(name='Citizen')
        chief_role = Role.objects.get(name='Chief')
        
        self.chief = User.objects.create_superuser(
            username='chief',
            email='chief@example.com',
            password='chiefpass123',
            national_id='0123456789',
            phone='09123456780',
            main_role=chief_role,
        )
        
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123',
            national_id='1234567890',
            phone='09123456789',
            main_role=citizen_role,
        )
        
        self.case = CrimeSceneCase.objects.create(
            title='Test Case',
            description='Test Description',
            location='Tehran',
            occurred_at='2025-01-01T10:00:00Z',
            reporting_officer_id=self.chief.id,
        )
        
        self.suspect = Suspect.objects.create(
            case=self.case,
            user=self.user,
            crime_level=2,
            status=Suspect.Status.WANTED
        )
    
    def test_zarinpal_payment_flow(self):
        """Test complete Zarinpal payment flow."""
        self.client.force_authenticate(user=self.chief)
        
        # Step 1: Create payment
        create_data = {
            'user': self.user.id,
            'suspect': self.suspect.id,
            'payment_type': 'bail',
            'amount': 50000000,
        }
        
        create_response = self.client.post(
            reverse('payments:payment-create'),
            create_data
        )
        
        self.assertEqual(create_response.status_code, status.HTTP_201_CREATED)
        authority = create_response.data['authority']
        
        # Step 2: Verify authority code format
        self.assertTrue(authority.startswith('Zar'))
        
        # Step 3: Simulate callback
        callback_data = {
            'authority': authority,
            'ref_id': 'REF' + authority[3:],
            'status': 'OK'
        }
        
        callback_response = self.client.post(
            reverse('payments:payment-callback'),
            callback_data,
            format='json'
        )
        
        self.assertEqual(callback_response.status_code, status.HTTP_200_OK)
        self.assertEqual(callback_response.data['status'], 'paid')