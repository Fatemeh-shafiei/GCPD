from django.test import TestCase
from django.utils import timezone
from django.contrib.auth import get_user_model
from apps.complaints.models import Complaint
from apps.cases.models import ComplaintCase, BaseCase

User = get_user_model()

# TODO: set permission then give users role 

class ComplaintCaseTest(TestCase):

    def setUp(self):
        self.cadet = User.objects.create_user(
            username='cadet',
            email='cadet@test.com',
            password='test123',
            phone='09111111111',
            national_id='1111111111',
            first_name='Ali',
            last_name='Ahmadi'
        )
        
        self.officer = User.objects.create_user(
            username='officer',
            email='officer@test.com',
            password='test123',
            phone='09222222222',
            national_id='2222222222',
            first_name='Reza',
            last_name='Karimi'
        )
        
        self.detective = User.objects.create_user(
            username='detective',
            email='detective@test.com',
            password='test123',
            phone='09333333333',
            national_id='3333333333',
            first_name='Maryam',
            last_name='Mohammadi'
        )
        
        self.sergeant = User.objects.create_user(
            username='sergeant',
            email='sergeant@test.com',
            password='test123',
            phone='09444444444',
            national_id='4444444444',
            first_name='Hasan',
            last_name='Hasani'
        )
        
        self.captain = User.objects.create_user(
            username='captain',
            email='captain@test.com',
            password='test123',
            phone='09555555555',
            national_id='5555555555',
            first_name='Noora',
            last_name='Noori'
        )
    
    def test_create_complaint_case(self):

        complaint = Complaint.objects.create(
            submitter=self.cadet,
            text="Test complaint text",
            location="Tehran, Iran",
            occurred_at=timezone.now(),
            status=Complaint.Status.CASE_CREATED
        )
        
        case = ComplaintCase.create_from_complaint(complaint=complaint)
        
        self.assertIn(complaint.submitter, case.complainants.all())
        self.assertEqual(case.title, f"Case from Complaint #{complaint.id}")
        self.assertEqual(case.description, complaint.text)
        self.assertEqual(case.location, complaint.location)
        self.assertEqual(case.occurred_at, complaint.occurred_at)
        
        self.assertEqual(case.complainants.count(), 1)
        
        self.assertIsNone(case.detective)
        self.assertIsNone(case.sergeant)
        self.assertIsNone(case.captain)
        
        self.assertEqual(case.status, BaseCase.Status.CREATED)