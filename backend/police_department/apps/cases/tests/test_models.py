import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone
from datetime import timedelta

from ..models import BaseCase, ComplaintCase, CrimeSceneCase, Suspect, ComplainantRequest
from ..factories import (
    UserFactory,
    ComplaintCaseFactory,
    CrimeSceneCaseFactory,
    SuspectFactory,
    ComplainantRequestFactory,
)


@pytest.mark.django_db
class TestSuspectTransitions:
    """Test Suspect.status transitions and validation"""

    def test_valid_transition_under_detective_to_acquitted(self):
        suspect = SuspectFactory.create(status=Suspect.Status.UNDER_DETECTIVE_INVESTIGATION)
        suspect.transition_to(Suspect.Status.INVESTIGATION_ACQUITTED)
        assert suspect.status == Suspect.Status.INVESTIGATION_ACQUITTED

    def test_valid_transition_under_detective_to_sergeant_review(self):
        suspect = SuspectFactory.create(status=Suspect.Status.UNDER_DETECTIVE_INVESTIGATION)
        suspect.transition_to(Suspect.Status.UNDER_SERGEANT_REVIEW)
        assert suspect.status == Suspect.Status.UNDER_SERGEANT_REVIEW

    def test_valid_transition_wanted_to_arrested(self):
        suspect = SuspectFactory.create(status=Suspect.Status.WANTED)
        suspect.transition_to(Suspect.Status.ARRESTED)
        assert suspect.status == Suspect.Status.ARRESTED
        assert suspect.arrest_date is not None

    def test_valid_transition_arrested_to_pending_interrogation(self):
        suspect = SuspectFactory.create(status=Suspect.Status.ARRESTED)
        suspect.transition_to(Suspect.Status.PENDING_INTERROGATION)
        assert suspect.status == Suspect.Status.PENDING_INTERROGATION

    def test_invalid_transition_under_detective_to_wanted(self):
        suspect = SuspectFactory.create(status=Suspect.Status.UNDER_DETECTIVE_INVESTIGATION)
        with pytest.raises(ValidationError) as exc_info:
            suspect.transition_to(Suspect.Status.WANTED)
        assert "Cannot transition" in str(exc_info.value)

    def test_invalid_transition_to_final_state(self):
        suspect = SuspectFactory.create(status=Suspect.Status.INTERROGATION_ACQUITTED)
        with pytest.raises(ValidationError) as exc_info:
            suspect.transition_to(Suspect.Status.PRE_TRIAL)
        assert "Cannot transition" in str(exc_info.value)

    def test_transition_updates_status_history(self):
        suspect = SuspectFactory.create(status=Suspect.Status.UNDER_DETECTIVE_INVESTIGATION)
        old_status = suspect.status
        suspect.transition_to(Suspect.Status.UNDER_SERGEANT_REVIEW)
        
        history = suspect.get_status_history()
        assert len(history) == 1
        assert history[0]['from'] == old_status
        assert history[0]['to'] == Suspect.Status.UNDER_SERGEANT_REVIEW

    def test_arrest_date_set_on_arrested_status(self):
        suspect = SuspectFactory.create(status=Suspect.Status.WANTED, arrest_date=None)
        suspect.transition_to(Suspect.Status.ARRESTED)
        assert suspect.arrest_date is not None
        assert suspect.arrest_date <= timezone.now()


@pytest.mark.django_db
class TestBaseCaseAssignCaptain:
    """Test BaseCase.assign_captain() permissions and validation"""

    def test_assign_captain_by_chief(self):
        chief = UserFactory.create()
        captain = UserFactory.create()
        case = ComplaintCaseFactory.create(captain=None, status=BaseCase.Status.CREATED)
        
        chief.user_permissions.add(
            type(case).objects.model._meta.get_field('case_type').model
            ._meta.app_label + '.assign_captain'
        )
        captain.user_permissions.add(
            type(case).objects.model._meta.get_field('case_type').model
            ._meta.app_label + '.can_be_captain'
        )
        
        case.assign_captain(captain, chief)
        assert case.captain == captain
        assert case.status == BaseCase.Status.UNDER_CAPTAIN_REVIEW

    def test_assign_captain_without_permission_fails(self):
        user = UserFactory.create()
        captain = UserFactory.create()
        case = ComplaintCaseFactory.create(captain=None, status=BaseCase.Status.CREATED)
        
        with pytest.raises(ValidationError) as exc_info:
            case.assign_captain(captain, user)
        assert "permission" in str(exc_info.value).lower()

    def test_assign_captain_unqualified_user_fails(self):
        chief = UserFactory.create()
        user = UserFactory.create()
        case = ComplaintCaseFactory.create(captain=None, status=BaseCase.Status.CREATED)
        
        with pytest.raises(ValidationError) as exc_info:
            case.assign_captain(user, chief)
        assert "qualified" in str(exc_info.value).lower()

    def test_assign_captain_wrong_status_fails(self):
        chief = UserFactory.create()
        captain = UserFactory.create()
        case = ComplaintCaseFactory.create(
            captain=None, 
            status=BaseCase.Status.INVESTIGATION_BY_DETECTIVE
        )
        
        with pytest.raises(ValidationError) as exc_info:
            case.assign_captain(captain, chief)
        assert "Cannot assign captain" in str(exc_info.value)


@pytest.mark.django_db
class TestBaseCaseAssignDetective:
    """Test BaseCase.assign_detective() - only captain or chief as hard assign"""

    def test_assign_detective_by_captain(self):
        detective = UserFactory.create()
        case = ComplaintCaseFactory.create(
            detective=None,
            status=BaseCase.Status.UNDER_CAPTAIN_REVIEW
        )
        
        case.assign_detective(detective, case.captain)
        assert case.detective == detective

    def test_assign_detective_without_captain_fails(self):
        detective = UserFactory.create()
        case = ComplaintCaseFactory.create(
            detective=None,
            sergeant=None,
            status=BaseCase.Status.UNDER_CAPTAIN_REVIEW
        )
        
        other_user = UserFactory.create()
        with pytest.raises(ValidationError) as exc_info:
            case.assign_detective(detective, other_user)
        assert "Only the case captain" in str(exc_info.value)

    def test_assign_detective_wrong_status_fails(self):
        detective = UserFactory.create()
        case = ComplaintCaseFactory.create(
            detective=None,
            status=BaseCase.Status.CREATED
        )
        
        with pytest.raises(ValidationError) as exc_info:
            case.assign_detective(detective, case.captain)
        assert "Cannot assign detective" in str(exc_info.value)

    def test_assign_detective_updates_status_if_sergeant_exists(self):
        detective = UserFactory.create()
        case = ComplaintCaseFactory.create(
            detective=None,
            sergeant=UserFactory.create(),
            status=BaseCase.Status.UNDER_CAPTAIN_REVIEW
        )
        
        case.assign_detective(detective, case.captain)
        assert case.status == BaseCase.Status.INVESTIGATION_BY_DETECTIVE


@pytest.mark.django_db
class TestBaseCaseAssignSergeant:
    """Test BaseCase.assign_sergeant() - only captain or chief as hard assign"""

    def test_assign_sergeant_by_captain(self):
        sergeant = UserFactory.create()
        case = ComplaintCaseFactory.create(
            sergeant=None,
            status=BaseCase.Status.UNDER_CAPTAIN_REVIEW
        )
        
        case.assign_sergeant(sergeant, case.captain)
        assert case.sergeant == sergeant

    def test_assign_sergeant_without_captain_fails(self):
        sergeant = UserFactory.create()
        case = ComplaintCaseFactory.create(
            sergeant=None,
            status=BaseCase.Status.UNDER_CAPTAIN_REVIEW
        )
        
        other_user = UserFactory.create()
        with pytest.raises(ValidationError) as exc_info:
            case.assign_sergeant(sergeant, other_user)
        assert "Only the case captain" in str(exc_info.value)

    def test_assign_sergeant_wrong_status_fails(self):
        sergeant = UserFactory.create()
        case = ComplaintCaseFactory.create(
            sergeant=None,
            status=BaseCase.Status.CREATED
        )
        
        with pytest.raises(ValidationError) as exc_info:
            case.assign_sergeant(sergeant, case.captain)
        assert "Cannot assign sergeant" in str(exc_info.value)

    def test_assign_sergeant_updates_status_if_detective_exists(self):
        sergeant = UserFactory.create()
        case = ComplaintCaseFactory.create(
            sergeant=None,
            detective=UserFactory.create(),
            status=BaseCase.Status.UNDER_CAPTAIN_REVIEW
        )
        
        case.assign_sergeant(sergeant, case.captain)
        assert case.status == BaseCase.Status.INVESTIGATION_BY_DETECTIVE


@pytest.mark.django_db
class TestComplainantRequestApprove:
    """Test ComplainantRequest.approve() functionality"""

    def test_approve_adds_to_complainants(self):
        request = ComplainantRequestFactory.create(status=ComplainantRequest.Status.PENDING)
        case = request.case
        requester = request.requester
        
        assert requester not in case.complainants.all()
        
        request.approve()
        
        assert requester in case.complainants.all()
        assert request.status == ComplainantRequest.Status.APPROVED
        assert request.reviewed_at is not None

    def test_approve_non_pending_fails(self):
        request = ComplainantRequestFactory.create(status=ComplainantRequest.Status.APPROVED)
        
        with pytest.raises(ValidationError) as exc_info:
            request.approve()
        assert "pending" in str(exc_info.value).lower()

    def test_approve_sets_reviewed_at(self):
        request = ComplainantRequestFactory.create(status=ComplainantRequest.Status.PENDING)
        
        request.approve()
        
        assert request.reviewed_at is not None
        assert request.reviewed_at <= timezone.now()


@pytest.mark.django_db
class TestComplainantRequestReject:
    """Test ComplainantRequest.reject() functionality"""

    def test_reject_sets_status_and_reason(self):
        request = ComplainantRequestFactory.create(status=ComplainantRequest.Status.PENDING)
        reason = "Does not meet criteria"
        
        request.reject(reason)
        
        assert request.status == ComplainantRequest.Status.REJECTED
        assert request.rejection_reason == reason
        assert request.reviewed_at is not None

    def test_reject_non_pending_fails(self):
        request = ComplainantRequestFactory.create(status=ComplainantRequest.Status.REJECTED)
        
        with pytest.raises(ValidationError) as exc_info:
            request.reject("Another reason")
        assert "pending" in str(exc_info.value).lower()

    def test_reject_sets_reviewed_at(self):
        request = ComplainantRequestFactory.create(status=ComplainantRequest.Status.PENDING)
        
        request.reject("Test reason")
        
        assert request.reviewed_at is not None
        assert request.reviewed_at <= timezone.now()


@pytest.mark.django_db
class TestCrimeSceneCase:
    """Test CrimeSceneCase specific functionality"""

    def test_crime_scene_case_type_auto_set(self):
        case = CrimeSceneCaseFactory.create()
        assert case.case_type == BaseCase.CaseType.CRIME_SCENE

    def test_crime_scene_has_reporting_officer(self):
        reporting_officer = UserFactory.create()
        case = CrimeSceneCaseFactory.create(reporting_officer=reporting_officer)
        assert case.reporting_officer == reporting_officer

    def test_crime_scene_witnesses_default_empty(self):
        case = CrimeSceneCaseFactory.create()
        assert case.witnesses == []


@pytest.mark.django_db
class TestComplainantRequestValidation:
    """Test ComplainantRequest validation rules"""

    def test_cannot_request_non_public_case(self):
        case = ComplaintCaseFactory.create(is_public=False)
        requester = UserFactory.create()
        
        with pytest.raises(ValidationError) as exc_info:
            ComplainantRequest.create_request(case, requester, "Test reason")
        assert "non-public" in str(exc_info.value)

    def test_cannot_request_if_already_complainant(self):
        case = ComplaintCaseFactory.create()
        requester = UserFactory.create()
        case.complainants.add(requester)
        
        with pytest.raises(ValidationError) as exc_info:
            ComplainantRequest.create_request(case, requester, "Test reason")
        assert "already" in str(exc_info.value).lower()

    def test_cannot_duplicate_pending_request(self):
        case = ComplaintCaseFactory.create()
        requester = UserFactory.create()
        ComplainantRequestFactory.create(
            case=case,
            requester=requester,
            status=ComplainantRequest.Status.PENDING
        )
        
        with pytest.raises(ValidationError) as exc_info:
            ComplainantRequest.create_request(case, requester, "Another reason")
        assert "pending" in str(exc_info.value).lower()


@pytest.mark.django_db
class TestSuspectValidation:
    """Test Suspect validation rules"""

    def test_crime_level_must_be_1_to_4(self):
        suspect = SuspectFactory.build(crime_level=5)
        with pytest.raises(ValidationError) as exc_info:
            suspect.full_clean()
        assert "crime_level" in str(exc_info.value)

    def test_wanted_score_cannot_be_negative(self):
        suspect = SuspectFactory.build(wanted_score=-1)
        with pytest.raises(ValidationError) as exc_info:
            suspect.full_clean()
        assert "wanted_score" in str(exc_info.value)

    def test_arrest_date_cannot_be_future(self):
        suspect = SuspectFactory.build(
            status=Suspect.Status.ARRESTED,
            arrest_date=timezone.now() + timedelta(days=5)
        )
        with pytest.raises(ValidationError) as exc_info:
            suspect.full_clean()
        assert "arrest_date" in str(exc_info.value)

    def test_reward_amount_calculation(self):
        suspect = SuspectFactory.create(wanted_score=5)
        assert suspect.reward_amount == 5 * 20_000_000


@pytest.mark.django_db
class TestBaseCasePolymorphic:
    """Test BaseCase cannot be created directly"""

    def test_cannot_create_basecase_directly(self):
        with pytest.raises(ValidationError) as exc_info:
            BaseCase.objects.create(
                title="Test",
                location="Test",
                occurred_at=timezone.now(),
                case_type=BaseCase.CaseType.COMPLAINT
            )
        assert "BaseCase" in str(exc_info.value)
