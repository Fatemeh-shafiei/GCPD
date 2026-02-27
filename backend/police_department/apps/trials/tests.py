from django.test import TestCase
from django.utils import timezone
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.cases.models import CrimeSceneCase, Suspect
from apps.evidence.models import OtherEvidence
from apps.interrogations.models import Interrogation
from apps.trials.models import Trial, TrialDecision


class TrialStateTransitionTests(TestCase):
    def setUp(self):
        self.reporting_officer = self._create_user("trial_reporter", 81)
        self.detective = self._create_user("trial_detective", 82)
        self.sergeant = self._create_user("trial_sergeant", 83)
        self.captain = self._create_user("trial_captain", 84)
        self.judge = self._create_user("trial_judge", 85)
        self.suspect_user_1 = self._create_user("trial_suspect_1", 86)
        self.suspect_user_2 = self._create_user("trial_suspect_2", 87)

        self.case = CrimeSceneCase.objects.create(
            title="Trial Transition Case",
            description="Trial transition checks",
            location="District 11",
            occurred_at=timezone.now(),
            reporting_officer=self.reporting_officer,
            detective=self.detective,
            sergeant=self.sergeant,
            captain=self.captain,
            status=CrimeSceneCase.Status.PRE_TRIAL_PREPARATION,
        )

        self.suspect_1 = Suspect.objects.create(
            case=self.case,
            user=self.suspect_user_1,
            status=Suspect.Status.PRE_TRIAL,
            crime_level=2,
            notes="trial transition suspect 1",
        )
        self.suspect_2 = Suspect.objects.create(
            case=self.case,
            user=self.suspect_user_2,
            status=Suspect.Status.PRE_TRIAL,
            crime_level=3,
            notes="trial transition suspect 2",
        )

    def _create_user(self, username, seed):
        return User.objects.create_user(
            username=username,
            email=f"{username}@example.com",
            password="password123",
            phone=f"093300000{seed:02d}",
            national_id=f"{seed:010d}",
        )

    def test_trial_in_progress_moves_case_to_trial_held(self):
        trial = Trial.objects.create(
            case=self.case,
            judge=self.judge,
            scheduled_at=timezone.now(),
            status=Trial.Status.SCHEDULED,
        )
        trial.status = Trial.Status.IN_PROGRESS
        trial.save(update_fields=["status", "updated_at"])

        self.case.refresh_from_db()
        self.assertEqual(self.case.status, self.case.Status.TRIAL_HELD)
        trial.refresh_from_db()
        self.assertIsNotNone(trial.started_at)

    def test_trial_decision_updates_suspect_status(self):
        trial = Trial.objects.create(case=self.case, judge=self.judge, status=Trial.Status.IN_PROGRESS)

        TrialDecision.objects.create(
            trial=trial,
            suspect=self.suspect_1,
            verdict=TrialDecision.Verdict.CONVICTED,
            decided_by=self.judge,
            sentence_months=24,
            notes="Convicted after trial.",
        )

        self.suspect_1.refresh_from_db()
        self.assertEqual(self.suspect_1.status, Suspect.Status.CONVICTED)

    def test_trial_auto_completes_and_case_closes_when_all_suspects_decided(self):
        trial = Trial.objects.create(case=self.case, judge=self.judge, status=Trial.Status.IN_PROGRESS)

        TrialDecision.objects.create(
            trial=trial,
            suspect=self.suspect_1,
            verdict=TrialDecision.Verdict.CONVICTED,
            decided_by=self.judge,
            sentence_months=36,
        )
        trial.refresh_from_db()
        self.assertNotEqual(trial.status, Trial.Status.COMPLETED)

        TrialDecision.objects.create(
            trial=trial,
            suspect=self.suspect_2,
            verdict=TrialDecision.Verdict.ACQUITTED,
            decided_by=self.judge,
        )

        trial.refresh_from_db()
        self.case.refresh_from_db()
        self.suspect_2.refresh_from_db()

        self.assertEqual(self.suspect_2.status, Suspect.Status.TRIAL_ACQUITTED)
        self.assertEqual(trial.status, Trial.Status.COMPLETED)
        self.assertIsNotNone(trial.ended_at)
        self.assertEqual(self.case.status, self.case.Status.CLOSED)


class TrialCaseDossierAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()

        self.reporting_officer = self._create_user("judge_case_reporter", 91)
        self.detective = self._create_user("judge_case_detective", 92)
        self.sergeant = self._create_user("judge_case_sergeant", 93)
        self.captain = self._create_user("judge_case_captain", 94)
        self.suspect_user = self._create_user("judge_case_suspect", 95)
        self.judge = self._create_user("judge_case_judge", 96)
        self.other_judge = self._create_user("judge_case_other_judge", 97)
        self.no_perm_judge = self._create_user("judge_case_no_perm_judge", 98)

        self._assign_trial_dossier_permission(self.judge, role_name="Judge")
        self._assign_trial_dossier_permission(self.other_judge, role_name="Judge")
        self._assign_judge_role_without_trial_perm(self.no_perm_judge, role_name="Judge No Perm")

        self.case = CrimeSceneCase.objects.create(
            title="Judge Dossier Case",
            description="Full dossier access test",
            location="District 15",
            occurred_at=timezone.now(),
            reporting_officer=self.reporting_officer,
            detective=self.detective,
            sergeant=self.sergeant,
            captain=self.captain,
            status=CrimeSceneCase.Status.PRE_TRIAL_PREPARATION,
        )
        self.suspect = Suspect.objects.create(
            case=self.case,
            user=self.suspect_user,
            status=Suspect.Status.PRE_TRIAL,
            crime_level=3,
            notes="suspect for dossier endpoint test",
        )

        self.interrogation = Interrogation.objects.create(
            case=self.case,
            suspect=self.suspect_user,
            date_time=timezone.now(),
            location="Room 2",
            notes="Detailed interrogation note",
            status=Interrogation.Status.COMPLETED,
            detective_score=7,
            sergeant_score=8,
            captain_note="Captain rejected on inconsistency.",
        )

        self.evidence = OtherEvidence.objects.create(
            case=self.case,
            title="Recovered object",
            description="Found near suspect",
            recorded_by=self.detective,
        )

        self.trial = Trial.objects.create(
            case=self.case,
            judge=self.judge,
            status=Trial.Status.SCHEDULED,
            scheduled_at=timezone.now(),
        )
        self.decision = TrialDecision.objects.create(
            trial=self.trial,
            suspect=self.suspect,
            verdict=TrialDecision.Verdict.ACQUITTED,
            decided_by=self.judge,
            notes="Insufficient proof beyond doubt.",
        )

        self.url = f"/api/trials/cases/{self.case.id}/dossier/"
        self.list_url = "/api/trials/my/"

    def _create_user(self, username, seed):
        return User.objects.create_user(
            username=username,
            email=f"{username}@example.com",
            password="password123",
            phone=f"094400000{seed:02d}",
            national_id=f"{seed:010d}",
        )

    def _assign_trial_dossier_permission(self, user, role_name="Judge"):
        group, _ = Group.objects.get_or_create(name=role_name)
        role, _ = Role.objects.get_or_create(name=role_name, defaults={"group": group})
        if role.group_id != group.id:
            role.group = group
            role.save(update_fields=["group"])

        ct = ContentType.objects.get_for_model(Trial)
        perm, _ = Permission.objects.get_or_create(
            content_type=ct,
            codename="view_trial_dossier",
            defaults={"name": "Can view full trial case dossier"},
        )
        group.permissions.add(perm)

        user.main_role = role
        user.save(update_fields=["main_role", "updated_at"])
        user.groups.add(group)

    def _assign_judge_role_without_trial_perm(self, user, role_name="Judge No Perm"):
        group, _ = Group.objects.get_or_create(name=role_name)
        role, _ = Role.objects.get_or_create(name=role_name, defaults={"group": group})
        if role.group_id != group.id:
            role.group = group
            role.save(update_fields=["group"])

        user.main_role = role
        user.save(update_fields=["main_role", "updated_at"])
        user.groups.add(group)

    def test_assigned_judge_can_get_full_dossier(self):
        self.client.force_authenticate(self.judge)
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsInstance(response.data, dict)
        self.assertIsInstance(response.data["case"], dict)
        self.assertIsInstance(response.data["suspects"], list)
        self.assertIsInstance(response.data["evidence"], list)
        self.assertIsInstance(response.data["interrogations"], list)
        self.assertEqual(response.data["trial"]["id"], self.trial.id)
        self.assertEqual(response.data["case"]["id"], self.case.id)
        self.assertEqual(len(response.data["suspects"]), 1)
        self.assertEqual(len(response.data["evidence"]), 1)
        self.assertEqual(len(response.data["interrogations"]), 1)
        self.assertIn("flows", response.data)
        self.assertIn("case_status_history", response.data["flows"])
        self.assertIn("interrogation_reviews", response.data["flows"])
        self.assertEqual(response.data["flows"]["interrogation_reviews"][0]["review_outcome"], "rejected")

    def test_other_judge_cannot_get_case_dossier(self):
        self.client.force_authenticate(self.other_judge)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_judge_without_permission_cannot_get_case_dossier(self):
        self.client.force_authenticate(self.no_perm_judge)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_assigned_judge_can_list_only_own_trials(self):
        other_case_for_other_judge = CrimeSceneCase.objects.create(
            title="Other Judge Trial Case",
            description="Belongs to another judge",
            location="District 16",
            occurred_at=timezone.now(),
            reporting_officer=self.reporting_officer,
            detective=self.detective,
            sergeant=self.sergeant,
            captain=self.captain,
            status=CrimeSceneCase.Status.PRE_TRIAL_PREPARATION,
        )
        other_judge_trial = Trial.objects.create(
            case=other_case_for_other_judge,
            judge=self.other_judge,
            status=Trial.Status.SCHEDULED,
            scheduled_at=timezone.now(),
        )

        own_second_case = CrimeSceneCase.objects.create(
            title="Judge Own Trial Case 2",
            description="Second own trial",
            location="District 17",
            occurred_at=timezone.now(),
            reporting_officer=self.reporting_officer,
            detective=self.detective,
            sergeant=self.sergeant,
            captain=self.captain,
            status=CrimeSceneCase.Status.PRE_TRIAL_PREPARATION,
        )
        own_second_trial = Trial.objects.create(
            case=own_second_case,
            judge=self.judge,
            status=Trial.Status.SCHEDULED,
            scheduled_at=timezone.now(),
        )

        self.client.force_authenticate(self.judge)
        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        returned_ids = {item["id"] for item in response.data}
        self.assertIn(self.trial.id, returned_ids)
        self.assertIn(own_second_trial.id, returned_ids)
        self.assertNotIn(other_judge_trial.id, returned_ids)

    def test_judge_without_permission_cannot_list_trials(self):
        self.client.force_authenticate(self.no_perm_judge)
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class TrialResultDecisionAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.reporting_officer = self._create_user("result_reporter", 111)
        self.detective = self._create_user("result_detective", 112)
        self.sergeant = self._create_user("result_sergeant", 113)
        self.captain = self._create_user("result_captain", 114)
        self.judge = self._create_user("result_judge", 115)
        self.other_judge = self._create_user("result_other_judge", 116)
        self.no_perm_judge = self._create_user("result_no_perm_judge", 117)

        self._assign_trial_decide_permission(self.judge, role_name="Judge")
        self._assign_trial_decide_permission(self.other_judge, role_name="Judge")
        self._assign_judge_role_without_decide_perm(self.no_perm_judge, role_name="Judge No Decide")

        self.suspect_user_1 = self._create_user("result_suspect_1", 118)
        self.suspect_user_2 = self._create_user("result_suspect_2", 119)

        self.case = CrimeSceneCase.objects.create(
            title="Trial Result Case",
            description="Judge decision endpoint test",
            location="District 20",
            occurred_at=timezone.now(),
            reporting_officer=self.reporting_officer,
            detective=self.detective,
            sergeant=self.sergeant,
            captain=self.captain,
            status=CrimeSceneCase.Status.PRE_TRIAL_PREPARATION,
        )
        self.suspect_1 = Suspect.objects.create(
            case=self.case,
            user=self.suspect_user_1,
            status=Suspect.Status.PRE_TRIAL,
            crime_level=2,
        )
        self.suspect_2 = Suspect.objects.create(
            case=self.case,
            user=self.suspect_user_2,
            status=Suspect.Status.PRE_TRIAL,
            crime_level=3,
        )
        self.trial = Trial.objects.create(
            case=self.case,
            judge=self.judge,
            status=Trial.Status.SCHEDULED,
            scheduled_at=timezone.now(),
        )
        self.url = f"/api/trials/{self.trial.id}/result/"

    def _create_user(self, username, seed):
        return User.objects.create_user(
            username=username,
            email=f"{username}@example.com",
            password="password123",
            phone=f"095500000{seed:02d}",
            national_id=f"{seed:010d}",
        )

    def _assign_trial_decide_permission(self, user, role_name="Judge"):
        group, _ = Group.objects.get_or_create(name=role_name)
        role, _ = Role.objects.get_or_create(name=role_name, defaults={"group": group})
        if role.group_id != group.id:
            role.group = group
            role.save(update_fields=["group"])

        ct = ContentType.objects.get_for_model(Trial)
        decide_perm, _ = Permission.objects.get_or_create(
            content_type=ct,
            codename="decide_trial",
            defaults={"name": "Can decide trial verdicts"},
        )
        group.permissions.add(decide_perm)

        user.main_role = role
        user.save(update_fields=["main_role", "updated_at"])
        user.groups.add(group)

    def _assign_judge_role_without_decide_perm(self, user, role_name="Judge No Decide"):
        group, _ = Group.objects.get_or_create(name=role_name)
        role, _ = Role.objects.get_or_create(name=role_name, defaults={"group": group})
        if role.group_id != group.id:
            role.group = group
            role.save(update_fields=["group"])

        user.main_role = role
        user.save(update_fields=["main_role", "updated_at"])
        user.groups.add(group)

    def test_judge_can_submit_trial_result_and_start_trial_flow(self):
        self.client.force_authenticate(self.judge)

        response = self.client.post(
            self.url,
            {
                "suspect_id": self.suspect_1.id,
                "verdict": TrialDecision.Verdict.CONVICTED,
                "title": "Conviction for suspect 1",
                "description": "Convicted after trial hearing.",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        self.trial.refresh_from_db()
        self.case.refresh_from_db()
        self.suspect_1.refresh_from_db()
        self.assertEqual(self.trial.status, Trial.Status.IN_PROGRESS)
        self.assertEqual(self.case.status, CrimeSceneCase.Status.TRIAL_HELD)
        self.assertEqual(self.suspect_1.status, Suspect.Status.CONVICTED)
        self.assertEqual(response.data["title"], "Conviction for suspect 1")
        self.assertEqual(response.data["description"], "Convicted after trial hearing.")

    def test_trial_auto_completes_and_case_closes_after_all_results(self):
        self.client.force_authenticate(self.judge)
        self.client.post(
            self.url,
            {
                "suspect_id": self.suspect_1.id,
                "verdict": TrialDecision.Verdict.CONVICTED,
                "title": "Conviction for suspect 1",
                "description": "Suspect 1 convicted.",
            },
            format="json",
        )

        response = self.client.post(
            self.url,
            {
                "suspect_id": self.suspect_2.id,
                "verdict": TrialDecision.Verdict.ACQUITTED,
                "title": "Acquittal for suspect 2",
                "description": "Acquitted due to insufficient evidence.",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.trial.refresh_from_db()
        self.case.refresh_from_db()
        self.suspect_2.refresh_from_db()
        self.assertEqual(self.suspect_2.status, Suspect.Status.TRIAL_ACQUITTED)
        self.assertEqual(self.trial.status, Trial.Status.COMPLETED)
        self.assertEqual(self.case.status, CrimeSceneCase.Status.CLOSED)

    def test_non_assigned_judge_cannot_submit_trial_result(self):
        self.client.force_authenticate(self.other_judge)
        response = self.client.post(
            self.url,
            {
                "suspect_id": self.suspect_1.id,
                "verdict": TrialDecision.Verdict.CONVICTED,
                "title": "Unauthorized decision",
                "description": "Should be rejected for non-assigned judge.",
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_judge_without_decide_permission_cannot_submit_trial_result(self):
        self.client.force_authenticate(self.no_perm_judge)
        response = self.client.post(
            self.url,
            {
                "suspect_id": self.suspect_1.id,
                "verdict": TrialDecision.Verdict.CONVICTED,
                "title": "No permission decision",
                "description": "Should be rejected without decide permission.",
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_title_and_description_are_required_for_trial_result(self):
        self.client.force_authenticate(self.judge)
        response = self.client.post(
            self.url,
            {
                "suspect_id": self.suspect_1.id,
                "verdict": TrialDecision.Verdict.CONVICTED,
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("title", response.data)
        self.assertIn("description", response.data)
