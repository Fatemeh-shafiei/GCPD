from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient
from django.contrib.auth import get_user_model
from apps.accounts.models import Role
from apps.cases.models import BaseCase, Suspect
from apps.rewards.models import Report, Reward
from .models import Payment, PaymentType, PaymentGateway, PaymentStatus

User = get_user_model()


class PaymentModelTests(TestCase):
    """Test Payment model functionality."""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123',
            national_id='1234567890',
            phone='09123456789'
        )
        
        self.role = Role.objects.create(name='Test Role')
        self.user.main_role = self.user.main_role = self.role
        self.user.save()
        
        # Create a test case
        self.case = BaseCase.objects.create(
            title='Test Case',
            description='Test Description',
            location='Tehran',
            occurred_at='2025-01-01T10:00:00Z',
            case_type=BaseCase.CaseType.CRIME_SCENE,
        )
        
        # Create a suspect
        self.suspect = Suspect.objects.create(
            case=self.case,
            user=self.user,
            crime_level=2,
            status=Suspect.Status.WANTED
        )
    
    def test_payment_creation(self):
        """Test creating a bail payment."""
        payment = Payment.objects.create(
            suspect=self.suspect,
            payment_type=PaymentType.BAIL,
            amount=50000000,
            gateway=PaymentGateway.ZARINPAL
        )
        
        self.assertEqual(payment.status, PaymentStatus.PENDING)
        self.assertIsNotNone(payment.payment_id)
        self.assertIsNone(payment.paid_at)
    
    def test_payment_mark_as_paid(self):
        """Test marking payment as paid."""
        payment = Payment.objects.create(
            suspect=self.suspect,
            payment_type=PaymentType.BAIL,
            amount=50000000
        )
        
        payment.mark_as_paid('REF123456')
        
        self.assertEqual(payment.status, PaymentStatus.PAID)
        self.assertIsNotNone(payment.paid_at)
        self.assertEqual(payment.ref_id, 'REF123456')
    
    def test_payment_mark_as_failed(self):
        """Test marking payment as failed."""
        payment = Payment.objects.create(
            suspect=self.suspect,
            payment_type=PaymentType.BAIL,
            amount=50000000
        )
        
        payment.mark_as_failed()
        
        self.assertEqual(payment.status, PaymentStatus.FAILED)
        self.assertIsNone(payment.paid_at)
    
    def test_payment_clean_invalid_amount(self):
        """Test payment validation with invalid amount."""
        payment = Payment(
            suspect=self.suspect,
            payment_type=PaymentType.BAIL,
            amount=-100
        )
        
        with self.assertRaises(Exception):
            payment.full_clean()
    
    def test_reward_payment_requires_user(self):
        """Test reward payment must be linked to user."""
        payment = Payment(
            user=self.user,
            payment_type=PaymentType.REWARD,
            amount=10000000
        )
        payment.save()
        
        self.assertEqual(payment.payment_type, PaymentType.REWARD)
        self.assertEqual(payment.user, self.user)
        self.assertIsNone(payment.suspect)


class PaymentAPITests(TestCase):
    """Test Payment API endpoints."""
    
    def setUp(self):
        self.client = APIClient()
        
        # Create admin user with permissions
        self.admin_role = Role.objects.create(name='Admin')
        self.admin = User.objects.create_superuser(
            username='admin',
            email='admin@example.com',
            password='adminpass123',
            national_id='0123456789',
            phone='09123456780'
        )
        self.admin.main_role = self.admin_role
        self.admin.save()
        
        # Create regular user
        self.user = User.objects.create_user(
            username='regularuser',
            email='user@example.com',
            password='userpass123',
            national_id='1234567890',
            phone='09123456789'
        )
        self.user_role = Role.objects.create(name='Citizen')
        self.user.main_role = self.user_role
        self.user.save()
        
        # Create test case and suspect
        self.case = BaseCase.objects.create(
            title='Test Case',
            description='Test Description',
            location='Tehran',
            occurred_at='2025-01-01T10:00:00Z',
            case_type=BaseCase.CaseType.CRIME_SCENE,
        )
        
        self.suspect = Suspect.objects.create(
            case=self.case,
            user=self.user,
            crime_level=2,
            status=Suspect.Status.WANTED
        )
    
    def test_create_payment_authenticated(self):
        """Test creating payment with authentication."""
        self.client.force_authenticate(user=self.admin)
        
        data = {
            'suspect': self.suspect.id,
            'payment_type': 'bail',
            'amount': 50000000,
            'gateway': 'zarinpal'
        }
        
        response = self.client.post(reverse('payments:payment-create'), data)
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['amount'], 50000000)
        self.assertEqual(response.data['status'], 'pending')
        self.assertIsNotNone(response.data['authority'])
    
    def test_create_payment_unauthenticated(self):
        """Test creating payment without authentication."""
        data = {
            'suspect': self.suspect.id,
            'payment_type': 'bail',
            'amount': 50000000,
        }
        
        response = self.client.post(reverse('payments:payment-create'), data)
        
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
    
    def test_list_payments_admin(self):
        """Test admin can list all payments."""
        self.client.force_authenticate(user=self.admin)
        
        # Create some payments
        Payment.objects.create(
            suspect=self.suspect,
            payment_type=PaymentType.BAIL,
            amount=50000000
        )
        Payment.objects.create(
            user=self.user,
            payment_type=PaymentType.REWARD,
            amount=10000000
        )
        
        response = self.client.get(reverse('payments:payment-list'))
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)
    
    def test_list_payments_regular_user(self):
        """Test regular user sees only own payments."""
        self.client.force_authenticate(user=self.user)
        
        # Create payment for this user
        Payment.objects.create(
            user=self.user,
            payment_type=PaymentType.REWARD,
            amount=10000000
        )
        
        # Create payment for another user
        other_user = User.objects.create_user(
            username='otheruser',
            email='other@example.com',
            password='pass123',
            national_id='1111111111',
            phone='09111111111'
        )
        Payment.objects.create(
            user=other_user,
            payment_type=PaymentType.REWARD,
            amount=20000000
        )
        
        response = self.client.get(reverse('payments:payment-list'))
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['user'], self.user.id)
    
    def test_payment_callback_success(self):
        """Test successful payment callback."""
        self.client.force_authenticate(user=self.admin)
        
        # Create a pending payment
        payment = Payment.objects.create(
            suspect=self.suspect,
            payment_type=PaymentType.BAIL,
            amount=50000000,
            gateway=PaymentGateway.ZARINPAL,
            authority='Z123456789'
        )
        
        # Simulate callback from gateway
        callback_data = {
            'authority': 'Z123456789',
            'ref_id': 'REF123456789',
            'status': 'OK'
        }
        
        response = self.client.post(
            reverse('payments:payment-callback'),
            callback_data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        payment.refresh_from_db()
        self.assertEqual(payment.status, PaymentStatus.PAID)
        self.assertEqual(payment.ref_id, 'REF123456789')
    
    def test_payment_callback_failure(self):
        """Test failed payment callback."""
        self.client.force_authenticate(user=self.admin)
        
        payment = Payment.objects.create(
            suspect=self.suspect,
            payment_type=PaymentType.BAIL,
            amount=50000000,
            gateway=PaymentGateway.ZARINPAL,
            authority='Z987654321'
        )
        
        callback_data = {
            'authority': 'Z987654321',
            'status': 'NOK'
        }
        
        response = self.client.post(
            reverse('payments:payment-callback'),
            callback_data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        payment.refresh_from_db()
        self.assertEqual(payment.status, PaymentStatus.FAILED)
    
    def test_payment_statistics(self):
        """Test payment statistics endpoint."""
        self.client.force_authenticate(user=self.admin)
        
        # Create payments of different types
        Payment.objects.create(
            suspect=self.suspect,
            payment_type=PaymentType.BAIL,
            amount=50000000,
            status=PaymentStatus.PAID
        )
        Payment.objects.create(
            user=self.user,
            payment_type=PaymentType.REWARD,
            amount=10000000,
            status=PaymentStatus.PENDING
        )
        
        response = self.client.get(reverse('payments:payment-stats'))
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['total_payments'], 2)
        self.assertEqual(response.data['total_amount'], 60000000)
        self.assertIn('bail', response.data['by_type'])
        self.assertIn('reward', response.data['by_type'])
        self.assertIn('pending', response.data['by_status'])
        self.assertIn('paid', response.data['by_status'])


class PaymentGatewayIntegrationTests(TestCase):
    """Test payment gateway integration (mocked)."""
    
    def setUp(self):
        self.client = APIClient()
        
        self.admin_role = Role.objects.create(name='Admin')
        self.admin = User.objects.create_superuser(
            username='admin',
            email='admin@example.com',
            password='adminpass123',
            national_id='0123456789',
            phone='09123456780'
        )
        self.admin.main_role = self.admin_role
        self.admin.save()
        
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123',
            national_id='1234567890',
            phone='09123456789'
        )
        self.user_role = Role.objects.create(name='Citizen')
        self.user.main_role = self.user_role
        self.user.save()
        
        self.case = BaseCase.objects.create(
            title='Test Case',
            description='Test Description',
            location='Tehran',
            occurred_at='2025-01-01T10:00:00Z',
            case_type=BaseCase.CaseType.CRIME_SCENE,
        )
        
        self.suspect = Suspect.objects.create(
            case=self.case,
            user=self.user,
            crime_level=2,
            status=Suspect.Status.WANTED
        )
    
    def test_zarinpal_payment_flow(self):
        """Test complete Zarinpal payment flow."""
        self.client.force_authenticate(user=self.admin)
        
        # Step 1: Create payment
        create_data = {
            'suspect': self.suspect.id,
            'payment_type': 'bail',
            'amount': 50000000,
            'gateway': 'zarinpal'
        }
        
        create_response = self.client.post(
            reverse('payments:payment-create'),
            create_data
        )
        
        self.assertEqual(create_response.status_code, status.HTTP_201_CREATED)
        payment_id = create_response.data['id']
        authority = create_response.data['authority']
        
        # Step 2: Verify authority code format
        self.assertTrue(authority.startswith('ZAR'))
        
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
    
    def test_idpay_payment_flow(self):
        """Test complete IDPay payment flow."""
        self.client.force_authenticate(user=self.admin)
        
        create_data = {
            'suspect': self.suspect.id,
            'payment_type': 'fine',
            'amount': 10000000,
            'gateway': 'idpay'
        }
        
        create_response = self.client.post(
            reverse('payments:payment-create'),
            create_data
        )
        
        self.assertEqual(create_response.status_code, status.HTTP_201_CREATED)
        authority = create_response.data['authority']
        
        self.assertTrue(authority.startswith('IDP'))


class RewardPaymentVerificationTests(TestCase):
    """Test reward payment verification by national ID and code."""
    
    def setUp(self):
        self.client = APIClient()
        
        self.admin_role = Role.objects.create(name='Police Chief')
        self.admin = User.objects.create_superuser(
            username='chief',
            email='chief@example.com',
            password='chiefpass123',
            national_id='0123456789',
            phone='09123456780'
        )
        self.admin.main_role = self.admin_role
        self.admin.save()
        
        self.informant = User.objects.create_user(
            username='informant',
            email='informant@example.com',
            password='infopass123',
            national_id='1234567890',
            phone='09123456789'
        )
        self.informant_role = Role.objects.create(name='Citizen')
        self.informant.main_role = self.informant_role
        self.informant.save()
        
        # Create reward and payment
        self.report = Report.objects.create(
            informant=self.informant,
            status=Report.Status.APPROVED,
            description='Test report'
        )
        
        self.reward = Reward.objects.create(
            report=self.report,
            amount=20000000,
            reward_code='REWARD123456'
        )
        
        self.payment = Payment.objects.create(
            user=self.informant,
            payment_type=PaymentType.REWARD,
            amount=20000000,
            status=PaymentStatus.PAID
        )
    
    def test_verify_reward_payment_success(self):
        """Test successful reward verification."""
        self.client.force_authenticate(user=self.admin)
        
        response = self.client.get(
            reverse('payments:payment-verify'),
            {
                'national_id': '1234567890',
                'reward_code': 'REWARD123456'
            }
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['payment_type'], 'reward')
        self.assertEqual(response.data['amount'], 20000000)
        self.assertEqual(response.data['status'], 'paid')
    
    def test_verify_reward_payment_invalid_code(self):
        """Test reward verification with invalid code."""
        self.client.force_authenticate(user=self.admin)
        
        response = self.client.get(
            reverse('payments:payment-verify'),
            {
                'national_id': '1234567890',
                'reward_code': 'INVALIDCODE'
            }
        )
        
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
    
    def test_verify_reward_payment_invalid_national_id(self):
        """Test reward verification with invalid national ID."""
        self.client.force_authenticate(user=self.admin)
        
        response = self.client.get(
            reverse('payments:payment-verify'),
            {
                'national_id': '9999999999',
                'reward_code': 'REWARD123456'
            }
        )
        
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
