from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.cases.models import CrimeSceneCase, Suspect
from apps.rewards.models import Report, Reward


class RewardsApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.now = timezone.now()

        self.rewards_ct = ContentType.objects.get_for_model(Report)
        self.reward_ct = ContentType.objects.get_for_model(Reward)

        self.citizen_role = self._create_role(
            "Citizen",
            [
                "submit_reward_report",
                "view_own_reward_report",
                "edit_own_reward_report",
            ],
            content_type=self.rewards_ct,
            extra_perms=[("rewards", "view_own_reward", self.reward_ct)],
        )
        self.officer_role = self._create_role(
            "Police Officer",
            [
                "view_reward_report_queue",
                "review_reward_report",
                "review_reward_report_officer",
            ],
            content_type=self.rewards_ct,
            extra_perms=[("rewards", "lookup_reward_by_code", self.reward_ct)],
        )
        self.detective_role = self._create_role(
            "Detective",
            [
                "view_reward_report_queue",
                "review_reward_report",
                "review_reward_report_investigator",
            ],
            content_type=self.rewards_ct,
        )
        self.other_citizen_role = self.citizen_role
        self.reward_report_only_role = self._create_role(
            "Reward Report Only",
            [
                "submit_reward_report",
                "view_own_reward_report",
                "edit_own_reward_report",
            ],
            content_type=self.rewards_ct,
        )

        self.informant = self._create_user(
            username="informant",
            email="informant@test.com",
            phone="09120000001",
            national_id="1234567890",
            role=self.citizen_role,
        )
        self.other_informant = self._create_user(
            username="other_informant",
            email="other_informant@test.com",
            phone="09120000002",
            national_id="2234567890",
            role=self.other_citizen_role,
        )
        self.report_only_informant = self._create_user(
            username="report_only_informant",
            email="report_only_informant@test.com",
            phone="09120000012",
            national_id="9234507890",
            role=self.reward_report_only_role,
        )
        self.police_officer = self._create_user(
            username="police_officer",
            email="officer@test.com",
            phone="09120000003",
            national_id="3234567890",
            role=self.officer_role,
        )
        self.detective = self._create_user(
            username="detective",
            email="detective@test.com",
            phone="09120000004",
            national_id="4234567890",
            role=self.detective_role,
        )
        self.other_officer = self._create_user(
            username="other_officer",
            email="other_officer@test.com",
            phone="09120000005",
            national_id="5234567890",
            role=self.officer_role,
        )
        self.officer_submitter_role = self._create_role(
            "Officer Submitter",
            [
                "submit_reward_report",
                "view_reward_report_queue",
                "review_reward_report",
                "review_reward_report_officer",
            ],
            content_type=self.rewards_ct,
        )
        self.detective_submitter_role = self._create_role(
            "Detective Submitter",
            [
                "submit_reward_report",
                "view_reward_report_queue",
                "review_reward_report",
                "review_reward_report_investigator",
            ],
            content_type=self.rewards_ct,
        )
        self.officer_submitter = self._create_user(
            username="officer_submitter",
            email="officer_submitter@test.com",
            phone="09120000007",
            national_id="7234567890",
            role=self.officer_submitter_role,
        )
        self.detective_submitter = self._create_user(
            username="detective_submitter",
            email="detective_submitter@test.com",
            phone="09120000008",
            national_id="8234567890",
            role=self.detective_submitter_role,
        )

        self.case = CrimeSceneCase.objects.create(
            title="Case A",
            description="Crime scene test",
            location="Tehran",
            occurred_at=self.now,
            reporting_officer=self.police_officer,
            police_officer=self.police_officer,
            detective=self.detective,
        )
        self.suspect_user = self._create_user(
            username="suspect_user",
            email="suspect@test.com",
            phone="09120000006",
            national_id="6234567890",
            role=self.citizen_role,
        )
        self.suspect = Suspect.objects.create(
            case=self.case,
            user=self.suspect_user,
            crime_level=2,
            notes="test",
        )

    def _create_role(self, name, reward_report_perm_codenames, content_type, extra_perms=None):
        group = Group.objects.create(name=name)
        role = Role.objects.create(name=name, group=group)

        perms = list(
            Permission.objects.filter(
                content_type=content_type,
                codename__in=reward_report_perm_codenames,
            )
        )
        if extra_perms:
            for app_label, codename, ct in extra_perms:
                perm = Permission.objects.filter(
                    content_type=ct,
                    codename=codename,
                    content_type__app_label=app_label,
                ).first()
                if perm:
                    perms.append(perm)
        group.permissions.set(perms)
        return role

    def _create_user(self, username, email, phone, national_id, role):
        user = User.objects.create_user(
            username=username,
            email=email,
            password="testpass123",
            phone=phone,
            national_id=national_id,
        )
        user.main_role = role
        user.save(update_fields=["main_role"])
        return user

    def test_create_report_success(self):
        self.client.force_authenticate(user=self.informant)
        url = reverse("reward-report-create")
        payload = {
            "suspect_id": self.suspect.id,
            "description": "I have information.",
            "info": {"source": "anonymous"},
        }

        response = self.client.post(url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        report = Report.objects.get(pk=response.data["id"])
        self.assertEqual(report.informant_id, self.informant.id)
        self.assertEqual(report.status, Report.Status.PENDING_OFFICER_REVIEW)

    def test_create_report_with_unknown_suspect_returns_validation_error(self):
        self.client.force_authenticate(user=self.informant)

        response = self.client.post(
            reverse("reward-report-create"),
            {
                "suspect_id": 999999,
                "description": "I have information.",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(
            response.data["suspect_id"][0],
            "No suspect found for the provided suspect ID.",
        )

    def test_list_reports_applies_role_based_visibility(self):
        own_report = Report.objects.create(
            informant=self.informant,
            case=self.case,
            suspect=self.suspect,
            description="mine",
            status=Report.Status.PENDING_OFFICER_REVIEW,
        )
        officer_visible = Report.objects.create(
            informant=self.other_informant,
            case=self.case,
            suspect=self.suspect,
            description="for officer",
            status=Report.Status.PENDING_OFFICER_REVIEW,
        )
        detective_visible = Report.objects.create(
            informant=self.other_informant,
            case=self.case,
            suspect=self.suspect,
            description="for detective",
            status=Report.Status.PENDING_INVESTIGATOR_REVIEW,
        )

        self.client.force_authenticate(user=self.informant)
        response = self.client.get(reverse("reward-report-create"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        returned_ids = {item["id"] for item in response.data}
        self.assertIn(own_report.id, returned_ids)
        self.assertNotIn(officer_visible.id, returned_ids)
        self.assertNotIn(detective_visible.id, returned_ids)

        self.client.force_authenticate(user=self.police_officer)
        response = self.client.get(reverse("reward-report-create"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        returned_ids = {item["id"] for item in response.data}
        self.assertIn(officer_visible.id, returned_ids)
        self.assertNotIn(detective_visible.id, returned_ids)

        self.client.force_authenticate(user=self.detective)
        response = self.client.get(reverse("reward-report-create"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        returned_ids = {item["id"] for item in response.data}
        self.assertIn(detective_visible.id, returned_ids)
        self.assertNotIn(officer_visible.id, returned_ids)

    def test_report_detail_enforces_object_access(self):
        report = Report.objects.create(
            informant=self.informant,
            case=self.case,
            suspect=self.suspect,
            description="detail test",
            status=Report.Status.PENDING_OFFICER_REVIEW,
        )

        self.client.force_authenticate(user=self.other_informant)
        response = self.client.get(reverse("reward-report-detail", kwargs={"pk": report.id}))
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(user=self.police_officer)
        response = self.client.get(reverse("reward-report-detail", kwargs={"pk": report.id}))
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_self_submitted_report_is_hidden_from_officer_review_queue(self):
        officer_case = CrimeSceneCase.objects.create(
            title="Officer Self Review Case",
            description="Self review case",
            location="Tehran",
            occurred_at=self.now,
            reporting_officer=self.officer_submitter,
            police_officer=self.officer_submitter,
            detective=self.detective,
        )
        officer_suspect_user = self._create_user(
            username="officer_case_suspect",
            email="officer_case_suspect@test.com",
            phone="09120000009",
            national_id="9234567890",
            role=self.citizen_role,
        )
        officer_suspect = Suspect.objects.create(
            case=officer_case,
            user=officer_suspect_user,
            crime_level=2,
            notes="officer queue test",
        )
        own_report = Report.objects.create(
            informant=self.officer_submitter,
            case=officer_case,
            suspect=officer_suspect,
            description="self submitted by officer",
            status=Report.Status.PENDING_OFFICER_REVIEW,
        )
        other_report = Report.objects.create(
            informant=self.other_informant,
            case=officer_case,
            suspect=officer_suspect,
            description="reviewable by officer",
            status=Report.Status.PENDING_OFFICER_REVIEW,
        )

        self.client.force_authenticate(user=self.officer_submitter)
        response = self.client.get(reverse("reward-report-create"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        returned_ids = {item["id"] for item in response.data}
        self.assertNotIn(own_report.id, returned_ids)
        self.assertIn(other_report.id, returned_ids)

    def test_officer_cannot_review_own_report(self):
        officer_case = CrimeSceneCase.objects.create(
            title="Officer Own Report",
            description="Officer own report case",
            location="Tehran",
            occurred_at=self.now,
            reporting_officer=self.officer_submitter,
            police_officer=self.officer_submitter,
            detective=self.detective,
        )
        officer_suspect_user = self._create_user(
            username="officer_review_suspect",
            email="officer_review_suspect@test.com",
            phone="09120000011",
            national_id="1334567890",
            role=self.citizen_role,
        )
        officer_suspect = Suspect.objects.create(
            case=officer_case,
            user=officer_suspect_user,
            crime_level=2,
            notes="officer self review",
        )
        report = Report.objects.create(
            informant=self.officer_submitter,
            case=officer_case,
            suspect=officer_suspect,
            description="officer self review attempt",
            status=Report.Status.PENDING_OFFICER_REVIEW,
        )

        self.client.force_authenticate(user=self.officer_submitter)
        response = self.client.post(
            reverse("reward-report-reviews", kwargs={"pk": report.id}),
            {"action": "approve", "note": "self approve"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(response.data["detail"], "You cannot review your own reward report.")

    def test_detective_cannot_review_own_report(self):
        detective_case = CrimeSceneCase.objects.create(
            title="Detective Own Report",
            description="Detective own report case",
            location="Tehran",
            occurred_at=self.now,
            reporting_officer=self.police_officer,
            police_officer=self.police_officer,
            detective=self.detective_submitter,
        )
        detective_suspect_user = self._create_user(
            username="detective_case_suspect",
            email="detective_case_suspect@test.com",
            phone="09120000010",
            national_id="0334567890",
            role=self.citizen_role,
        )
        detective_suspect = Suspect.objects.create(
            case=detective_case,
            user=detective_suspect_user,
            crime_level=2,
            notes="detective review test",
        )
        report = Report.objects.create(
            informant=self.detective_submitter,
            case=detective_case,
            suspect=detective_suspect,
            description="detective self review attempt",
            status=Report.Status.PENDING_INVESTIGATOR_REVIEW,
        )

        self.client.force_authenticate(user=self.detective_submitter)
        response = self.client.post(
            reverse("reward-report-reviews", kwargs={"pk": report.id}),
            {"action": "approve", "note": "self approve"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(response.data["detail"], "You cannot review your own reward report.")

    def test_review_flow_officer_then_detective_creates_reward(self):
        report = Report.objects.create(
            informant=self.informant,
            case=self.case,
            suspect=self.suspect,
            description="review flow",
            status=Report.Status.PENDING_OFFICER_REVIEW,
        )
        review_url = reverse("reward-report-reviews", kwargs={"pk": report.id})

        self.client.force_authenticate(user=self.other_officer)
        forbidden = self.client.post(review_url, {"action": "approve", "note": "ok"}, format="json")
        self.assertEqual(forbidden.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(user=self.police_officer)
        response = self.client.post(review_url, {"action": "approve", "note": "forward"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        report.refresh_from_db()
        self.assertEqual(report.status, Report.Status.PENDING_INVESTIGATOR_REVIEW)

        self.client.force_authenticate(user=self.detective)
        response = self.client.post(review_url, {"action": "approve", "note": "approved"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        report.refresh_from_db()
        self.assertEqual(report.status, Report.Status.APPROVED)
        reward = Reward.objects.get(report=report)
        self.assertEqual(reward.amount, self.suspect.reward_amount)

    def test_detective_must_set_reward_amount_for_case_only_report(self):
        report = Report.objects.create(
            informant=self.informant,
            case=self.case,
            description="case only review flow",
            status=Report.Status.PENDING_INVESTIGATOR_REVIEW,
        )

        self.client.force_authenticate(user=self.detective)
        response = self.client.post(
            reverse("reward-report-reviews", kwargs={"pk": report.id}),
            {"action": "approve", "note": "needs manual amount"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(
            response.data["detail"],
            "Detective must provide reward_amount when approving a case-only reward report.",
        )

    def test_detective_can_set_manual_reward_amount_for_case_only_report(self):
        report = Report.objects.create(
            informant=self.informant,
            case=self.case,
            description="case only review flow",
            status=Report.Status.PENDING_INVESTIGATOR_REVIEW,
        )

        self.client.force_authenticate(user=self.detective)
        response = self.client.post(
            reverse("reward-report-reviews", kwargs={"pk": report.id}),
            {
                "action": "approve",
                "note": "manual amount approved",
                "reward_amount": 7500000,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        report.refresh_from_db()
        self.assertEqual(report.status, Report.Status.APPROVED)
        reward = Reward.objects.get(report=report)
        self.assertEqual(reward.amount, 7500000)

    def test_reward_validation_returns_submitter_and_amount(self):
        report = Report.objects.create(
            informant=self.informant,
            case=self.case,
            suspect=self.suspect,
            description="validate flow",
            status=Report.Status.APPROVED,
        )
        reward = Reward.objects.create(report=report, amount=2500000)

        self.client.force_authenticate(user=self.police_officer)
        response = self.client.post(
            reverse("reward-validation-create"),
            {"national_id": self.informant.national_id, "reward_code": reward.reward_code},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data["valid"])
        self.assertEqual(response.data["amount"], reward.amount)
        self.assertEqual(response.data["informant"]["national_id"], self.informant.national_id)
        reward.refresh_from_db()
        self.assertEqual(reward.validation_count, 1)

    def test_informant_list_includes_issued_reward_for_approved_report(self):
        report = Report.objects.create(
            informant=self.informant,
            case=self.case,
            suspect=self.suspect,
            description="approved reward visible to owner",
            status=Report.Status.APPROVED,
        )
        reward = Reward.objects.create(report=report, amount=2500000)

        self.client.force_authenticate(user=self.informant)
        response = self.client.get(reverse("reward-report-create"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        returned = next(item for item in response.data if item["id"] == report.id)
        self.assertEqual(returned["issued_reward"]["id"], reward.id)
        self.assertEqual(returned["issued_reward"]["reward_code"], reward.reward_code)
        self.assertEqual(returned["issued_reward"]["amount"], reward.amount)

    def test_reviewer_list_hides_issued_reward_code(self):
        report = Report.objects.create(
            informant=self.informant,
            case=self.case,
            suspect=self.suspect,
            description="approved reward hidden from reviewer",
            status=Report.Status.APPROVED,
        )
        Reward.objects.create(report=report, amount=2500000)

        self.client.force_authenticate(user=self.police_officer)
        response = self.client.get(reverse("reward-report-detail", kwargs={"pk": report.id}))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsNone(response.data["issued_reward"])

    def test_informant_can_list_own_issued_rewards(self):
        own_report = Report.objects.create(
            informant=self.informant,
            case=self.case,
            suspect=self.suspect,
            description="own issued reward",
            status=Report.Status.APPROVED,
        )
        own_reward = Reward.objects.create(report=own_report, amount=2500000)
        other_report = Report.objects.create(
            informant=self.other_informant,
            case=self.case,
            suspect=self.suspect,
            description="other issued reward",
            status=Report.Status.APPROVED,
        )
        Reward.objects.create(report=other_report, amount=3500000)

        self.client.force_authenticate(user=self.informant)
        response = self.client.get(reverse("reward-my-list"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["id"], own_reward.id)
        self.assertEqual(response.data[0]["report_id"], own_report.id)
        self.assertEqual(response.data[0]["reward_code"], own_reward.reward_code)
        self.assertEqual(response.data[0]["amount"], own_reward.amount)

    def test_informant_detail_includes_issued_reward_without_separate_reward_permission(self):
        report = Report.objects.create(
            informant=self.report_only_informant,
            case=self.case,
            suspect=self.suspect,
            description="owner should still see reward code",
            status=Report.Status.APPROVED,
        )
        reward = Reward.objects.create(report=report, amount=3500000)

        self.client.force_authenticate(user=self.report_only_informant)
        response = self.client.get(reverse("reward-report-detail", kwargs={"pk": report.id}))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["issued_reward"]["reward_code"], reward.reward_code)
        self.assertEqual(response.data["issued_reward"]["amount"], reward.amount)
