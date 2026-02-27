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
