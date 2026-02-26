import factory
from factory.django import DjangoModelFactory
from factory import SubFactory, PostGenerationMethodCall, Trait
from factory.fuzzy import FuzzyChoice, FuzzyDateTime, FuzzyText, FuzzyInteger
from django.utils import timezone
from django.contrib.auth import get_user_model

from .models import ComplaintCase, CrimeSceneCase, Suspect, ComplainantRequest, BaseCase


User = get_user_model()


class UserFactory(DjangoModelFactory):
    class Meta:
        model = User
        django_get_or_create = ('username',)

    username = factory.Sequence(lambda n: f'user_{n}')
    email = factory.LazyAttribute(lambda obj: f'{obj.username}@example.com')
    password = PostGenerationMethodCall('set_password', 'defaultpassword123')
    first_name = FuzzyText(length=10)
    last_name = FuzzyText(length=10)
    is_active = True
    is_staff = False
    is_superuser = False

    class Params:
        staff = Trait(
            is_staff=True,
        )
        superuser = Trait(
            is_staff=True,
            is_superuser=True,
        )
        inactive = Trait(
            is_active=False,
        )


class ComplaintCaseFactory(DjangoModelFactory):
    class Meta:
        model = ComplaintCase

    title = FuzzyText(length=50, prefix='Complaint Case: ')
    description = FuzzyText(length=200)
    location = FuzzyText(length=80, prefix='Location: ')
    occurred_at = FuzzyDateTime(timezone.now() - timezone.timedelta(days=365))
    case_type = BaseCase.CaseType.COMPLAINT
    status = FuzzyChoice(BaseCase.Status.choices, getter=lambda c: c[0])
    is_public = True
    
    detective = SubFactory(UserFactory)
    sergeant = SubFactory(UserFactory)
    captain = SubFactory(UserFactory)
    police_officer = SubFactory(UserFactory)
    patrol_officer = SubFactory(UserFactory)

    @factory.post_generation
    def complainants(self, create, extracted, **kwargs):
        if not create:
            return
        if extracted:
            for user in extracted:
                self.complainants.add(user)


class CrimeSceneCaseFactory(DjangoModelFactory):
    class Meta:
        model = CrimeSceneCase

    title = FuzzyText(length=50, prefix='Crime Scene Case: ')
    description = FuzzyText(length=200)
    location = FuzzyText(length=80, prefix='Location: ')
    occurred_at = FuzzyDateTime(timezone.now() - timezone.timedelta(days=365))
    case_type = BaseCase.CaseType.CRIME_SCENE
    status = FuzzyChoice(BaseCase.Status.choices, getter=lambda c: c[0])
    is_public = True

    detective = SubFactory(UserFactory)
    sergeant = SubFactory(UserFactory)
    captain = SubFactory(UserFactory)
    police_officer = SubFactory(UserFactory)
    patrol_officer = SubFactory(UserFactory)
    reporting_officer = SubFactory(UserFactory)

    witnesses = factory.LazyAttribute(lambda _: [])

    @factory.post_generation
    def complainants(self, create, extracted, **kwargs):
        if not create:
            return
        if extracted:
            for user in extracted:
                self.complainants.add(user)


class SuspectFactory(DjangoModelFactory):
    class Meta:
        model = Suspect

    case = SubFactory(ComplaintCaseFactory)
    user = SubFactory(UserFactory)
    status = FuzzyChoice(Suspect.Status.choices, getter=lambda c: c[0])
    crime_level = FuzzyInteger(1, 4)
    notes = FuzzyText(length=100, prefix='Notes: ')
    wanted_score = FuzzyInteger(0, 100)

    @factory.post_generation
    def arrest_date(self, create, extracted, **kwargs):
        if self.status == Suspect.Status.ARRESTED:
            self.arrest_date = timezone.now() - timezone.timedelta(days=5)
            self.save()


class ComplainantRequestFactory(DjangoModelFactory):
    class Meta:
        model = ComplainantRequest

    case = SubFactory(ComplaintCaseFactory)
    requester = SubFactory(UserFactory)
    reason = FuzzyText(length=150, prefix='Reason: ')
    status = FuzzyChoice(ComplainantRequest.Status.choices, getter=lambda c: c[0])
    assigned_cadet = None
    rejection_reason = ''

    @factory.post_generation
    def reviewed_at(self, create, extracted, **kwargs):
        if self.status in [ComplainantRequest.Status.APPROVED, ComplainantRequest.Status.REJECTED]:
            self.reviewed_at = timezone.now() - timezone.timedelta(days=1)
            self.save()
