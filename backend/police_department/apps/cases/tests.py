from django.test import TestCase
from django.utils import timezone
from django.contrib.auth import get_user_model
from django.db import IntegrityError
from django.core.exceptions import ValidationError

from apps.cases.models import ComplaintCase, CrimeSceneCase
from apps.complaints.models import Complaint

User = get_user_model()

# TODO: Permission tests will be added later after roles are configured

class ComplaintCaseModelTest(TestCase):
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@test.com',
            password='test123',
            phone='09111111111',
            national_id='1111111111'
        )
        
        self.complaint = Complaint.objects.create(
            submitter=self.user,
            text="Test complaint text",
            location="Tehran",
            occurred_at=timezone.now(),
            status=Complaint.Status.CASE_CREATED
        )

    
    def test_complaintcase_creation(self):
        case = ComplaintCase.create_from_complaint(self.complaint)
        
        self.assertIsNotNone(case.id)
        self.assertEqual(case.complaint, self.complaint)
        self.assertEqual(case.title, f"Case from Complaint #{self.complaint.id}")
        self.assertEqual(case.description, self.complaint.text)
        self.assertEqual(case.location, self.complaint.location)
        self.assertEqual(case.occurred_at, self.complaint.occurred_at)
        self.assertEqual(case.case_type, ComplaintCase.CaseType.COMPLAINT)
        self.assertEqual(case.status, ComplaintCase.Status.CREATED)

    
    def test_complaintcase_fields_default_null(self):
        case = ComplaintCase.create_from_complaint(self.complaint)
        
        self.assertIsNone(case.detective)
        self.assertIsNone(case.sergeant)
        self.assertIsNone(case.captain)

    
    def test_complaintcase_str_method(self):
        """Test string representation"""
        case = ComplaintCase.create_from_complaint(self.complaint)
        expected = f"Complaint Case #{case.id}: {case.title}"
        self.assertEqual(str(case), expected)

    
    def test_create_from_complaint_invalid_status(self):
        complaint2 = Complaint.objects.create(
            submitter=self.user,
            text="Another complaint",
            location="Tehran",
            occurred_at=timezone.now(),
            status=Complaint.Status.PENDING
        )
        
        with self.assertRaises(ValidationError):
            ComplaintCase.create_from_complaint(complaint2)

    
    def test_cannot_create_duplicate_case(self):
        ComplaintCase.create_from_complaint(self.complaint)
        
        with self.assertRaises(ValidationError):
            ComplaintCase.create_from_complaint(self.complaint)

    
    def test_one_to_one_constraint(self):
        ComplaintCase.create_from_complaint(self.complaint)
        
        with self.assertRaises(IntegrityError):
            ComplaintCase.objects.create(
                complaint=self.complaint,
                title="Duplicate",
                description="Should fail",
                location="Tehran",
                occurred_at=timezone.now(),
                case_type=ComplaintCase.CaseType.COMPLAINT
            )


class CrimeSceneCaseModelTest(TestCase):
    
    def setUp(self):
        self.officer = User.objects.create_user(
            username='officer',
            email='officer@test.com',
            password='test123',
            phone='09222222222',
            national_id='2222222222'
        )
    
    def test_crime_scene_case_creation_without_witnesses(self):
        case = CrimeSceneCase.objects.create(
            reporting_officer=self.officer,
            title="Bank Robbery",
            description="Three masked men robbed the bank",
            location="Tehran, Valiasr St",
            occurred_at=timezone.now(),
            case_type=CrimeSceneCase.CaseType.CRIME_SCENE
        )
        
        self.assertIsNotNone(case.id)
        self.assertEqual(case.reporting_officer, self.officer)
        self.assertEqual(case.title, "Bank Robbery")
        self.assertEqual(case.description, "Three masked men robbed the bank")
        self.assertEqual(case.location, "Tehran, Valiasr St")
        self.assertEqual(case.case_type, CrimeSceneCase.CaseType.CRIME_SCENE)
        self.assertEqual(case.status, CrimeSceneCase.Status.CREATED)
        self.assertEqual(case.witnesses, [])
    
    def test_crime_scene_case_creation_with_witnesses(self):
        witnesses = [
            {
                "name": "Ali Ahmadi",
                "phone": "09123456789",
                "national_id": "1234567890"
            },
            {
                "name": "Maryam Mohammadi",
                "phone": "09876543210"
            }
        ]
        
        case = CrimeSceneCase.objects.create(
            reporting_officer=self.officer,
            title="Bank Robbery",
            description="Three masked men robbed the bank",
            location="Tehran, Valiasr St",
            occurred_at=timezone.now(),
            case_type=CrimeSceneCase.CaseType.CRIME_SCENE,
            witnesses=witnesses
        )

        self.assertEqual(len(case.witnesses), 2)
        self.assertEqual(case.witnesses[0]['name'], "Ali Ahmadi")
        self.assertEqual(case.witnesses[0]['phone'], "09123456789")
        self.assertEqual(case.witnesses[0]['national_id'], "1234567890")
        self.assertEqual(case.witnesses[1]['name'], "Maryam Mohammadi")
        self.assertEqual(case.witnesses[1]['phone'], "09876543210")
    
    def test_crime_scene_case_default_witnesses(self):
        case = CrimeSceneCase.objects.create(
            reporting_officer=self.officer,
            title="Test Case",
            description="Test",
            location="Tehran",
            occurred_at=timezone.now(),
        )
        self.assertEqual(case.witnesses, [])
    
    def test_crime_scene_case_str_method(self):
        case = CrimeSceneCase.objects.create(
            reporting_officer=self.officer,
            title="Test Case",
            description="Test",
            location="Tehran",
            occurred_at=timezone.now(),
        )
        expected = f"Crime Scene Case #{case.id}: {case.title}"
        self.assertEqual(str(case), expected)


class ComplainantCopyTest(TestCase):
    
    def setUp(self):
        self.submitter = User.objects.create_user(
            username='submitter',
            email='submitter@test.com',
            password='test123',
            phone='09333333333',
            national_id='3333333333'
        )
        
        self.complainant1 = User.objects.create_user(
            username='comp1',
            email='comp1@test.com',
            password='test123',
            phone='09444444444',
            national_id='4444444444'
        )
        
        self.complainant2 = User.objects.create_user(
            username='comp2',
            email='comp2@test.com',
            password='test123',
            phone='09555555555',
            national_id='5555555555'
        )
        
        self.complaint = Complaint.objects.create(
            submitter=self.submitter,
            text="Test complaint",
            location="Tehran",
            occurred_at=timezone.now(),
            status=Complaint.Status.CASE_CREATED
        )
        
        self.complaint.complainants.add(self.complainant1, self.complainant2)
    
    def test_complainants_copied_to_case(self):
        case = ComplaintCase.create_from_complaint(self.complaint)
        
        self.assertEqual(case.complainants.count(), 3)
        
        self.assertTrue(case.complainants.filter(id=self.submitter.id).exists())
        self.assertTrue(case.complainants.filter(id=self.complainant1.id).exists())
        self.assertTrue(case.complainants.filter(id=self.complainant2.id).exists())
    
    def test_complainants_without_extra(self):
        complaint2 = Complaint.objects.create(
            submitter=self.submitter,
            text="Another complaint",
            location="Tehran",
            occurred_at=timezone.now(),
            status=Complaint.Status.CASE_CREATED
        )
        
        case = ComplaintCase.create_from_complaint(complaint2)
        self.assertEqual(case.complainants.count(), 1)
        self.assertTrue(case.complainants.filter(id=self.submitter.id).exists())