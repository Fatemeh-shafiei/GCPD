from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.core.exceptions import ValidationError
from apps.complaints.models import Complaint
from apps.cases.models import BaseCase, ComplainantRequest, ComplaintCase, CrimeSceneCase, Suspect

User = get_user_model()

class BaseCaseTest(TestCase):
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@test.com',
            password='test123',
            phone='09111111111',
            national_id='1111111111'
        )
        return
    
    def test_cannot_create_basecase_directly(self):

        with self.assertRaises(ValidationError):
            BaseCase.objects.create(
                title="Test",
                location="Tehran",
                occurred_at=timezone.now()
            )


class ComplaintCaseTest(TestCase):
    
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
            text="Test complaint",
            location="Tehran",
            occurred_at=timezone.now(),
            status=Complaint.Status.CASE_CREATED
        )
    
    def test_create_complaint_case(self):
        case = ComplaintCase.objects.create(
            complaint=self.complaint,
            title="Test Case",
            description="Test Description",
            location="Tehran",
            occurred_at=timezone.now()
        )
        
        self.assertIsNotNone(case.id)
        self.assertEqual(case.complaint, self.complaint)
        self.assertEqual(case.title, "Test Case")
        self.assertEqual(case.case_type, ComplaintCase.CaseType.COMPLAINT)
    
    def test_create_from_complaint_method(self):
        case = ComplaintCase.create_from_complaint(self.complaint)
        
        self.assertIsNotNone(case.id)
        self.assertEqual(case.complaint, self.complaint)
        self.assertEqual(case.title, f"Case from Complaint #{self.complaint.id}")
        self.assertEqual(case.description, self.complaint.text)


class CrimeSceneCaseTest(TestCase):    
    def setUp(self):
        self.officer = User.objects.create_user(
            username='officer',
            email='officer@test.com',
            password='test123',
            phone='09222222222',
            national_id='2222222222'
        )
    
    def test_create_crime_scene_case(self):
        case = CrimeSceneCase.objects.create(
            reporting_officer=self.officer,
            title="Crime Scene",
            description="Test Description",
            location="Tehran",
            occurred_at=timezone.now()
        )
        
        self.assertIsNotNone(case.id)
        self.assertEqual(case.reporting_officer, self.officer)
        self.assertEqual(case.title, "Crime Scene")
        self.assertEqual(case.case_type, CrimeSceneCase.CaseType.CRIME_SCENE)
    
    def test_witnesses_field(self):
        witnesses = [
            {"name": "Witness 1", "phone": "09123456789"},
            {"name": "Witness 2", "phone": "09876543210"}
        ]
        
        case = CrimeSceneCase.objects.create(
            reporting_officer=self.officer,
            title="Crime Scene",
            description="Test",
            location="Tehran",
            occurred_at=timezone.now(),
            witnesses=witnesses
        )
        
        self.assertEqual(len(case.witnesses), 2)
        self.assertEqual(case.witnesses[0]["name"], "Witness 1")


class ComplainantsTest(TestCase):
    
    def setUp(self):
        self.user1 = User.objects.create_user(
            username='user1',
            email='user1@test.com',
            password='test123',
            phone='09111111111',
            national_id='1111111111'
        )
        
        self.user2 = User.objects.create_user(
            username='user2',
            email='user2@test.com',
            password='test123',
            phone='09222222222',
            national_id='2222222222'
        )
        
        self.user3 = User.objects.create_user(
            username='user3',
            email='user3@test.com',
            password='test123',
            phone='09333333333',
            national_id='3333333333'
        )
        
        self.complaint = Complaint.objects.create(
            submitter=self.user1,
            text="Test complaint",
            location="Tehran",
            occurred_at=timezone.now(),
            status=Complaint.Status.CASE_CREATED
        )
        
        self.case = ComplaintCase.objects.create(
            complaint=self.complaint,
            title="Test Case",
            description="Test Description",
            location="Tehran",
            occurred_at=timezone.now()
        )
    
    def test_add_complainant(self):
        self.case.complainants.add(self.user1)
        self.assertIn(self.user1, self.case.complainants.all())
        self.assertEqual(self.case.complainants.count(), 1)
    
    def test_add_multiple_complainants(self):
        self.case.complainants.add(self.user1, self.user2, self.user3)
        self.assertEqual(self.case.complainants.count(), 3)
        self.assertIn(self.user1, self.case.complainants.all())
        self.assertIn(self.user2, self.case.complainants.all())
        self.assertIn(self.user3, self.case.complainants.all())
    
    def test_remove_complainant(self):
        self.case.complainants.add(self.user1, self.user2)
        self.assertEqual(self.case.complainants.count(), 2)
        
        self.case.complainants.remove(self.user1)
        self.assertEqual(self.case.complainants.count(), 1)
        self.assertNotIn(self.user1, self.case.complainants.all())
        self.assertIn(self.user2, self.case.complainants.all())
    
    def test_clear_complainants(self):
        self.case.complainants.add(self.user1, self.user2, self.user3)
        self.assertEqual(self.case.complainants.count(), 3)
        
        self.case.complainants.clear()
        self.assertEqual(self.case.complainants.count(), 0)
    
    def test_complainants_relation_name(self):
        self.case.complainants.add(self.user1)
        
        related_qs = self.user1.basecase_as_complainant.all()
        self.assertEqual(related_qs.count(), 1)
        
        obj = related_qs.first()
        self.assertEqual(obj.id, self.case.id)
    
    def test_unique_complainants(self):
        self.case.complainants.add(self.user1)
        self.case.complainants.add(self.user1) 
        self.assertEqual(self.case.complainants.count(), 1)



class SuspectModelTest(TestCase):
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='suspect_user',
            email='suspect@test.com',
            password='test123',
            phone='09111111111',
            national_id='1111111111'
        )
        
        self.complaint = Complaint.objects.create(
            submitter=self.user,
            text="Test complaint",
            location="Tehran",
            occurred_at=timezone.now(),
            status=Complaint.Status.CASE_CREATED
        )
        
        self.case = ComplaintCase.objects.create(
            complaint=self.complaint,
            title="Test Case",
            description="Test Description",
            location="Tehran",
            occurred_at=timezone.now()
        )
    
    def test_create_suspect(self):
        suspect = Suspect.objects.create(
            case=self.case,
            user=self.user,
            crime_level=2,
            status=Suspect.Status.UNDER_DETECTIVE_INVESTIGATION
        )
        
        self.assertIsNotNone(suspect.id)
        self.assertEqual(suspect.case, self.case)
        self.assertEqual(suspect.user, self.user)
        self.assertEqual(suspect.crime_level, 2)
        self.assertEqual(suspect.status, Suspect.Status.UNDER_DETECTIVE_INVESTIGATION)
        self.assertEqual(suspect.wanted_score, 0)  
        self.assertIsNone(suspect.arrest_date)
    
    def test_suspect_str(self):
        suspect = Suspect.objects.create(
            case=self.case,
            user=self.user,
            crime_level=2
        )
        
        expected = f"Suspect {self.user.username} in Case {self.case.id} ({suspect.status})"
        self.assertEqual(str(suspect), expected)
    
    def test_unique_together_constraint(self):
        Suspect.objects.create(
            case=self.case,
            user=self.user,
            crime_level=2
        )
        
        with self.assertRaises(Exception):  # IntegrityError
            Suspect.objects.create(
                case=self.case,
                user=self.user,
                crime_level=3
            )
    
    def test_crime_level_validation(self):
        suspect = Suspect(
            case=self.case,
            user=self.user,
            crime_level=3
        )
        suspect.full_clean() 
        
        with self.assertRaises(ValidationError):
            suspect = Suspect(
                case=self.case,
                user=self.user,
                crime_level=5
            )
            suspect.full_clean()
    
    def test_arrest_date_validation(self):

        suspect = Suspect(
            case=self.case,
            user=self.user,
            crime_level=2,
            arrest_date=timezone.now() - timezone.timedelta(days=1)
        )
        suspect.full_clean() 

        with self.assertRaises(ValidationError):
            suspect = Suspect(
                case=self.case,
                user=self.user,
                crime_level=2,
                arrest_date=timezone.now() + timezone.timedelta(days=1)
            )
            suspect.full_clean()
    
    def test_wanted_score_property(self):
        suspect = Suspect.objects.create(
            case=self.case,
            user=self.user,
            crime_level=3,
            status=Suspect.Status.WANTED
        )
        
        days_wanted = (timezone.now() - suspect.created_at).days
        expected_score = days_wanted * 3
        self.assertEqual(suspect.wanted_score, expected_score)
    
    def test_reward_amount_property(self):
        suspect = Suspect.objects.create(
            case=self.case,
            user=self.user,
            crime_level=3
        )
        
        suspect.wanted_score = 120
        expected_reward = 120 * 20_000_000
        self.assertEqual(suspect.reward_amount, expected_reward)
    
    def test_status_history(self):
        suspect = Suspect.objects.create(
            case=self.case,
            user=self.user,
            crime_level=2
        )
        
        self.assertEqual(suspect.status_history, [])
        
        suspect.transition_to(Suspect.Status.INVESTIGATION_ACQUITTED)
        
        self.assertEqual(len(suspect.status_history), 1)
        self.assertEqual(suspect.status_history[0]['old_status'], Suspect.Status.UNDER_DETECTIVE_INVESTIGATION)
        self.assertEqual(suspect.status_history[0]['new_status'], Suspect.Status.INVESTIGATION_ACQUITTED)
        self.assertIn('changed_at', suspect.status_history[0])
    
    def test_transition_to_arrested(self):
        suspect = Suspect.objects.create(
            case=self.case,
            user=self.user,
            crime_level=2,
            status=Suspect.Status.WANTED
        )
        
        self.assertIsNone(suspect.arrest_date)
        
        suspect.transition_to(Suspect.Status.ARRESTED)
        
        self.assertEqual(suspect.status, Suspect.Status.ARRESTED)
        self.assertIsNotNone(suspect.arrest_date)
    
    def test_invalid_transition(self):
        suspect = Suspect.objects.create(
            case=self.case,
            user=self.user,
            crime_level=2,
            status=Suspect.Status.ARRESTED
        )
        
        with self.assertRaises(ValidationError):
            suspect.transition_to(Suspect.Status.WANTED)
    
    def test_update_wanted_status(self):
        suspect = Suspect.objects.create(
            case=self.case,
            user=self.user,
            crime_level=2,
            status=Suspect.Status.WANTED
        )
        
        suspect.created_at = timezone.now() - timezone.timedelta(days=31)
        suspect.save()
        
        suspect.update_wanted_status()
        
        self.assertEqual(suspect.status, Suspect.Status.INTENSE_WANTED)
    
    def test_permissions_exist(self):
        permissions = Suspect._meta.permissions
        perm_names = [p[0] for p in permissions]
        
        expected_perms = [
            "view_suspects",
            "view_suspect_details",
            "view_suspect_history",
            "add_suspect_to_case",
            "edit_suspect_info",
            "decide_investigation",
            "mark_suspect_wanted",
            "mark_suspect_arrested",
        ]
        
        for perm in expected_perms:
            self.assertIn(perm, perm_names)


class ComplainantRequestModelTest(TestCase):
    
    def setUp(self):
        self.requester = User.objects.create_user(
            username='requester',
            email='requester@test.com',
            password='test123',
            phone='09111111111',
            national_id='1111111111'
        )
        
        self.cadet = User.objects.create_user(
            username='cadet',
            email='cadet@test.com',
            password='test123',
            phone='09222222222',
            national_id='2222222222'
        )
        
        self.other_user = User.objects.create_user(
            username='other',
            email='other@test.com',
            password='test123',
            phone='09333333333',
            national_id='3333333333'
        )
        
        self.submitter = User.objects.create_user(
            username='submitter',
            email='submitter@test.com',
            password='test123',
            phone='09444444444',
            national_id='4444444444'
        )
        
        self.complaint1 = Complaint.objects.create(
            submitter=self.submitter,
            text="Test complaint 1",
            location="Tehran",
            occurred_at=timezone.now(),
            status=Complaint.Status.CASE_CREATED
        )
        
        self.complaint2 = Complaint.objects.create(
            submitter=self.submitter,
            text="Test complaint 2",
            location="Tehran",
            occurred_at=timezone.now(),
            status=Complaint.Status.CASE_CREATED
        )
        
        self.public_case = ComplaintCase.create_from_complaint(
            complaint=self.complaint1,
        )
        
        self.private_case = ComplaintCase.create_from_complaint(
            complaint=self.complaint2,
        )
        self.private_case.is_public = False
    
    def test_create_request_success(self):
        request = ComplainantRequest.create_request(
            case=self.public_case,
            requester=self.requester,
            reason="I am the victim"
        )
        
        self.assertIsNotNone(request.id)
        self.assertEqual(request.case, self.public_case)
        self.assertEqual(request.requester, self.requester)
        self.assertEqual(request.reason, "I am the victim")
        self.assertEqual(request.status, ComplainantRequest.Status.PENDING)
        self.assertIsNone(request.assigned_cadet)
        self.assertIsNone(request.reviewed_at)
        self.assertEqual(request.rejection_reason, "")
    
    def test_cannot_request_private_case(self):
        with self.assertRaises(ValidationError) as context:
            ComplainantRequest.create_request(
                case=self.private_case,
                requester=self.requester,
                reason="I am the victim"
            )
        self.assertIn("Cannot request to non-public case", str(context.exception))
    
    def test_cannot_request_if_already_complainant(self):
        print(self.public_case.complainants)
        with self.assertRaises(ValidationError) as context:
            ComplainantRequest.create_request(
                case=self.public_case,
                requester=self.submitter,
                reason="I am the victim"
            )
        self.assertIn("You are already a complainant in this case", str(context.exception))
    
    def test_cannot_request_if_pending_exists(self):
        ComplainantRequest.create_request(
            case=self.public_case,
            requester=self.requester,
            reason="First request"
        )
        
        with self.assertRaises(ValidationError) as context:
            ComplainantRequest.create_request(
                case=self.public_case,
                requester=self.requester,
                reason="Second request"
            )
        self.assertIn("You already have a pending request for this case", str(context.exception))

    
    def test_approve_request(self):
        request = ComplainantRequest.create_request(
            case=self.public_case,
            requester=self.requester,
            reason="Test reason"
        )
        
        self.assertNotIn(self.requester, self.public_case.complainants.all())
        request.approve()
        self.assertEqual(request.status, ComplainantRequest.Status.APPROVED)
        self.assertIsNotNone(request.reviewed_at)
        self.assertIn(self.requester, self.public_case.complainants.all())
    
    def test_reject_request(self):
        request = ComplainantRequest.create_request(
            case=self.public_case,
            requester=self.requester,
            reason="Test reason"
        )
        
        reject_reason = "Not enough evidence"
        request.reject(reject_reason)
        
        self.assertEqual(request.status, ComplainantRequest.Status.REJECTED)
        self.assertIsNotNone(request.reviewed_at)
        self.assertEqual(request.rejection_reason, reject_reason)
        self.assertNotIn(self.requester, self.public_case.complainants.all())
    
    def test_cannot_approve_non_pending(self):
        request = ComplainantRequest.create_request(
            case=self.public_case,
            requester=self.requester,
            reason="Test reason"
        )
        
        request.reject("No reason")
        
        with self.assertRaises(ValidationError) as context:
            request.approve()
        self.assertIn("Only pending requests", str(context.exception))
    
    def test_cannot_reject_non_pending(self):
        request = ComplainantRequest.create_request(
            case=self.public_case,
            requester=self.requester,
            reason="Test reason"
        )
        
        request.approve()

        with self.assertRaises(ValidationError) as context:
            request.reject("No reason")
        self.assertIn("Only pending requests", str(context.exception))


class CaseStatusSignalTests(TestCase):
    def setUp(self):
        self.reporting_officer = User.objects.create_user(
            username='signal_officer',
            email='signal_officer@test.com',
            password='test123',
            phone='09444444444',
            national_id='4444444444'
        )
        self.suspect_user_1 = User.objects.create_user(
            username='signal_suspect_1',
            email='signal_suspect_1@test.com',
            password='test123',
            phone='09555555555',
            national_id='5555555555'
        )
        self.suspect_user_2 = User.objects.create_user(
            username='signal_suspect_2',
            email='signal_suspect_2@test.com',
            password='test123',
            phone='09666666666',
            national_id='6666666666'
        )
        self.case = CrimeSceneCase.objects.create(
            reporting_officer=self.reporting_officer,
            title="Signal Workflow Case",
            description="Case for signal workflow test",
            location="Tehran",
            occurred_at=timezone.now(),
            status=CrimeSceneCase.Status.INVESTIGATION_BY_DETECTIVE,
        )

    def test_case_moves_to_pretrial_when_all_suspects_arrested(self):
        suspect1 = Suspect.objects.create(
            case=self.case,
            user=self.suspect_user_1,
            crime_level=2,
            status=Suspect.Status.WANTED,
        )
        suspect2 = Suspect.objects.create(
            case=self.case,
            user=self.suspect_user_2,
            crime_level=3,
            status=Suspect.Status.WANTED,
        )

        suspect1.transition_to(Suspect.Status.ARRESTED)
        self.case.refresh_from_db()
        self.assertEqual(self.case.status, CrimeSceneCase.Status.INVESTIGATION_BY_DETECTIVE)

        suspect2.transition_to(Suspect.Status.ARRESTED)
        self.case.refresh_from_db()
        self.assertEqual(self.case.status, CrimeSceneCase.Status.PRE_TRIAL_PREPARATION)

    def test_case_does_not_move_to_pretrial_if_any_suspect_not_arrested(self):
        suspect1 = Suspect.objects.create(
            case=self.case,
            user=self.suspect_user_1,
            crime_level=2,
            status=Suspect.Status.ARRESTED,
        )
        suspect2 = Suspect.objects.create(
            case=self.case,
            user=self.suspect_user_2,
            crime_level=3,
            status=Suspect.Status.UNDER_DETECTIVE_INVESTIGATION,
        )

        suspect1.notes = "already arrested"
        suspect1.save()

        self.case.refresh_from_db()
        self.assertEqual(self.case.status, CrimeSceneCase.Status.INVESTIGATION_BY_DETECTIVE)
        self.assertNotEqual(suspect2.status, Suspect.Status.ARRESTED)
    
