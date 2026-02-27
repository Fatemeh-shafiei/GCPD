from django.test import TestCase
from django.utils import timezone
from django.contrib.auth.models import Group
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.cases.models import CrimeSceneCase, Suspect, BaseCase
from apps.interrogations.models import Interrogation
from apps.trials.models import Trial


class InterrogationScoreAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()

        self.reporting_officer = self._create_user("reporter", 1)
        self.detective = self._create_user("detective1", 2)
        self.sergeant = self._create_user("sergeant1", 3)
        self.suspect = self._create_user("suspect1", 4)
        self.other_user = self._create_user("other1", 5)
        self.captain = self._create_user("captain1", 6)
        self.chief = self._create_user("chief1", 7)
        self.judge = self._create_user("judge1", 8)

        self.detective_group, _ = Group.objects.get_or_create(name="Detective")
        self.sergeant_group, _ = Group.objects.get_or_create(name="Sergeant")
        self.captain_group, _ = Group.objects.get_or_create(name="Captain")
        self.chief_group, _ = Group.objects.get_or_create(name="Chief")
        self.judge_group, _ = Group.objects.get_or_create(name="Judge")
        self.detective.groups.add(self.detective_group)
        self.sergeant.groups.add(self.sergeant_group)
        self.captain.groups.add(self.captain_group)
        self.chief.groups.add(self.chief_group)
        self.judge.groups.add(self.judge_group)

        self.case = CrimeSceneCase.objects.create(
            title="Robbery Case",
            description="Test case",
            location="District 7",
            occurred_at=timezone.now(),
            reporting_officer=self.reporting_officer,
            detective=self.detective,
            sergeant=self.sergeant,
            captain=self.captain,
        )
        self.suspect_record = Suspect.objects.create(
            case=self.case,
            user=self.suspect,
            status=Suspect.Status.PENDING_INTERROGATION,
            crime_level=2,
            notes="Interrogation started",
        )

        self.interrogation = Interrogation.objects.create(
            suspect=self.suspect,
            case=self.case,
            date_time=timezone.now(),
            location="Room A",
            notes="Initial session",
        )

        self.url = f"/api/interrogations/{self.interrogation.pk}/score/"
        self.approve_url = self.detail_url = f"/api/interrogations/{self.interrogation.pk}/"
        self.list_url = "/api/interrogations/"
        self.score_url = self.url

    def _create_user(self, username, seed):
        return User.objects.create_user(
            username=username,
            email=f"{username}@example.com",
            password="password123",
            phone=f"091200000{seed:02d}",
            national_id=f"{seed:010d}",
        )

    def test_detective_can_submit_detective_score(self):
        self.client.force_authenticate(user=self.detective)

        response = self.client.post(self.url, {"score": 8}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.interrogation.refresh_from_db()
        self.assertEqual(self.interrogation.detective_score, 8)
        self.assertIsNone(self.interrogation.sergeant_score)

    def test_sergeant_can_submit_sergeant_score(self):
        self.client.force_authenticate(user=self.sergeant)

        response = self.client.post(self.url, {"score": 9}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.interrogation.refresh_from_db()
        self.assertEqual(self.interrogation.sergeant_score, 9)
        self.assertIsNone(self.interrogation.detective_score)

    def test_invalid_score_payload_field_is_rejected(self):
        self.client.force_authenticate(user=self.sergeant)

        response = self.client.post(self.url, {"sergeant_score": 7}, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("score", response.data)
        self.interrogation.refresh_from_db()
        self.assertIsNone(self.interrogation.sergeant_score)

    def test_unrelated_user_cannot_score_interrogation(self):
        self.client.force_authenticate(user=self.other_user)

        response = self.client.post(self.url, {"score": 6}, format="json")

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_score_payload_requires_score_field(self):
        self.client.force_authenticate(user=self.detective)

        response = self.client.post(self.url, {}, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("score", response.data)

    def test_assigned_detective_can_list_and_retrieve_interrogation(self):
        self.client.force_authenticate(user=self.detective)

        list_response = self.client.get(self.list_url)
        detail_response = self.client.get(self.detail_url)

        self.assertEqual(list_response.status_code, status.HTTP_200_OK)
        self.assertEqual(detail_response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_response.data), 1)
        self.assertEqual(detail_response.data["id"], self.interrogation.id)
        self.assertEqual(detail_response.data["suspect"], self.suspect.id)
        self.assertEqual(detail_response.data["case"], self.case.id)
        self.assertEqual(detail_response.data["status"], Interrogation.Status.PENDING)

    def test_unrelated_user_cannot_list_or_retrieve_interrogation(self):
        self.client.force_authenticate(user=self.other_user)

        list_response = self.client.get(self.list_url)
        detail_response = self.client.get(self.detail_url)

        self.assertEqual(list_response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_response.data), 0)
        self.assertEqual(detail_response.status_code, status.HTTP_404_NOT_FOUND)

    def test_captain_cannot_see_interrogation_before_both_scores(self):
        self.client.force_authenticate(user=self.captain)

        list_response = self.client.get(self.list_url)
        detail_response = self.client.get(self.detail_url)

        self.assertEqual(list_response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_response.data), 0)
        self.assertEqual(detail_response.status_code, status.HTTP_404_NOT_FOUND)

    def test_captain_can_see_interrogation_after_both_scores_and_status_transition(self):
        self.client.force_authenticate(user=self.detective)
        self.client.post(self.url, {"score": 8}, format="json")
        self.client.force_authenticate(user=self.sergeant)
        self.client.post(self.url, {"score": 9}, format="json")

        self.interrogation.refresh_from_db()
        self.assertEqual(self.interrogation.status, Interrogation.Status.CAPTAIN_REVIEW)

        self.client.force_authenticate(user=self.captain)
        list_response = self.client.get(self.list_url)
        detail_response = self.client.get(self.detail_url)

        self.assertEqual(list_response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_response.data), 1)
        self.assertEqual(list_response.data[0]["status"], Interrogation.Status.CAPTAIN_REVIEW)
        self.assertEqual(detail_response.status_code, status.HTTP_200_OK)
        self.assertEqual(detail_response.data["detective_score"], 8)
        self.assertEqual(detail_response.data["sergeant_score"], 9)

    def test_captain_can_approve_interrogation_with_optional_note(self):
        self.client.force_authenticate(user=self.detective)
        self.client.post(self.url, {"score": 8}, format="json")
        self.client.force_authenticate(user=self.sergeant)
        self.client.post(self.url, {"score": 9}, format="json")

        self.client.force_authenticate(user=self.captain)
        response = self.client.patch(self.approve_url, {"approve": True, "note": "Reviewed and approved for next step."}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.interrogation.refresh_from_db()
        self.assertEqual(self.interrogation.status, Interrogation.Status.CHIEF_REVIEW)
        self.assertEqual(self.interrogation.captain_note, "Reviewed and approved for next step.")
        self.assertEqual(response.data["status"], Interrogation.Status.CHIEF_REVIEW)
        self.assertEqual(response.data["captain_note"], "Reviewed and approved for next step.")

    def test_captain_cannot_approve_before_captain_review_status(self):
        self.client.force_authenticate(user=self.captain)
        response = self.client.patch(self.approve_url, {"approve": True, "note": "Too early"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.interrogation.refresh_from_db()
        self.assertEqual(self.interrogation.status, Interrogation.Status.PENDING)

    def test_captain_can_still_list_and_retrieve_after_approval(self):
        self.client.force_authenticate(user=self.detective)
        self.client.post(self.url, {"score": 8}, format="json")
        self.client.force_authenticate(user=self.sergeant)
        self.client.post(self.url, {"score": 9}, format="json")
        self.client.force_authenticate(user=self.captain)
        self.client.patch(self.approve_url, {"approve": True, "note": "Approved"}, format="json")

        list_response = self.client.get(self.list_url)
        detail_response = self.client.get(self.detail_url)

        self.assertEqual(list_response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_response.data), 1)
        self.assertEqual(list_response.data[0]["status"], Interrogation.Status.CHIEF_REVIEW)
        self.assertEqual(detail_response.status_code, status.HTTP_200_OK)
        self.assertEqual(detail_response.data["captain_note"], "Approved")

    def test_chief_cannot_see_interrogation_before_captain_phase_is_over(self):
        self.client.force_authenticate(user=self.chief)
        list_response = self.client.get(self.list_url)
        detail_response = self.client.get(self.detail_url)

        self.assertEqual(list_response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_response.data), 0)
        self.assertEqual(detail_response.status_code, status.HTTP_404_NOT_FOUND)

    def test_chief_can_see_interrogation_after_captain_approval_moves_to_chief_review(self):
        self.client.force_authenticate(user=self.detective)
        self.client.post(self.url, {"score": 8}, format="json")
        self.client.force_authenticate(user=self.sergeant)
        self.client.post(self.url, {"score": 9}, format="json")
        self.client.force_authenticate(user=self.captain)
        self.client.patch(self.approve_url, {"approve": True, "note": "Send to chief"}, format="json")

        self.interrogation.refresh_from_db()
        self.assertEqual(self.interrogation.status, Interrogation.Status.CHIEF_REVIEW)

        self.client.force_authenticate(user=self.chief)
        list_response = self.client.get(self.list_url)
        detail_response = self.client.get(self.detail_url)

        self.assertEqual(list_response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_response.data), 1)
        self.assertEqual(list_response.data[0]["status"], Interrogation.Status.CHIEF_REVIEW)
        self.assertEqual(detail_response.status_code, status.HTTP_200_OK)
        self.assertEqual(detail_response.data["captain_note"], "Send to chief")

    def test_chief_can_approve_on_same_patch_endpoint_in_chief_review(self):
        self.client.force_authenticate(user=self.detective)
        self.client.post(self.url, {"score": 8}, format="json")
        self.client.force_authenticate(user=self.sergeant)
        self.client.post(self.url, {"score": 9}, format="json")
        self.client.force_authenticate(user=self.captain)
        self.client.patch(self.approve_url, {"approve": True, "note": "Captain approved"}, format="json")

        self.client.force_authenticate(user=self.chief)
        response = self.client.patch(self.approve_url, {"approve": True, "note": "Chief approved"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.interrogation.refresh_from_db()
        self.suspect_record.refresh_from_db()
        trial = Trial.objects.get(case=self.case)
        self.assertEqual(self.interrogation.status, Interrogation.Status.APPROVED)
        self.assertEqual(self.interrogation.chief_note, "Chief approved")
        self.assertEqual(self.suspect_record.status, Suspect.Status.PRE_TRIAL)
        self.assertEqual(trial.judge_id, self.judge.id)
        self.assertEqual(response.data["status"], Interrogation.Status.APPROVED)
        self.assertEqual(response.data["chief_note"], "Chief approved")

    def test_captain_cannot_change_other_interrogation_fields_on_patch(self):
        self.client.force_authenticate(user=self.detective)
        self.client.post(self.url, {"score": 8}, format="json")
        self.client.force_authenticate(user=self.sergeant)
        self.client.post(self.url, {"score": 9}, format="json")

        original_location = self.interrogation.location
        self.client.force_authenticate(user=self.captain)
        response = self.client.patch(
            self.approve_url,
            {"approve": True, "location": "Changed Room", "note": "Approve"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("invalid_fields", response.data)
        self.assertIn("location", response.data["invalid_fields"])
        self.interrogation.refresh_from_db()
        self.assertEqual(self.interrogation.location, original_location)
        self.assertEqual(self.interrogation.status, Interrogation.Status.CAPTAIN_REVIEW)

    def test_captain_can_reject_and_suspect_becomes_interrogation_acquitted(self):
        self.client.force_authenticate(user=self.detective)
        self.client.post(self.url, {"score": 8}, format="json")
        self.client.force_authenticate(user=self.sergeant)
        self.client.post(self.url, {"score": 9}, format="json")

        self.client.force_authenticate(user=self.captain)
        response = self.client.patch(
            self.approve_url,
            {"approve": False, "note": "Not enough consistency in interrogation."},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.interrogation.refresh_from_db()
        self.suspect_record.refresh_from_db()
        self.assertEqual(self.interrogation.status, Interrogation.Status.COMPLETED)
        self.assertEqual(self.interrogation.captain_note, "Not enough consistency in interrogation.")
        self.assertEqual(self.suspect_record.status, Suspect.Status.INTERROGATION_ACQUITTED)

    def test_chief_can_reject_and_suspect_becomes_interrogation_acquitted(self):
        self.client.force_authenticate(user=self.detective)
        self.client.post(self.url, {"score": 8}, format="json")
        self.client.force_authenticate(user=self.sergeant)
        self.client.post(self.url, {"score": 9}, format="json")
        self.client.force_authenticate(user=self.captain)
        self.client.patch(self.approve_url, {"approve": True, "note": "Send to chief"}, format="json")

        self.client.force_authenticate(user=self.chief)
        response = self.client.patch(
            self.approve_url,
            {"approve": False, "note": "Chief rejected after final review."},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.interrogation.refresh_from_db()
        self.suspect_record.refresh_from_db()
        self.assertEqual(self.interrogation.status, Interrogation.Status.COMPLETED)
        self.assertEqual(self.interrogation.chief_note, "Chief rejected after final review.")
        self.assertEqual(self.suspect_record.status, Suspect.Status.INTERROGATION_ACQUITTED)

    def test_auto_created_interrogation_moves_suspect_to_pending_interrogation(self):
        auto_suspect_user = self._create_user("auto_suspect", 21)
        suspect_obj = Suspect.objects.create(
            case=self.case,
            user=auto_suspect_user,
            status=Suspect.Status.UNDER_DETECTIVE_INVESTIGATION,
            crime_level=2,
            notes="auto interrogation test",
        )
        # Transition through valid states: UNDER_DETECTIVE_INVESTIGATION -> UNDER_SERGEANT_REVIEW -> WANTED -> ARRESTED
        suspect_obj.transition_to(Suspect.Status.UNDER_SERGEANT_REVIEW)
        suspect_obj.transition_to(Suspect.Status.WANTED)
        suspect_obj.transition_to(Suspect.Status.ARRESTED)

        suspect_obj.refresh_from_db()
        interrogation = Interrogation.objects.filter(case=self.case, suspect=auto_suspect_user).order_by("-id").first()
        self.assertIsNotNone(interrogation)
        self.assertEqual(interrogation.status, Interrogation.Status.PENDING)
        self.assertEqual(suspect_obj.status, Suspect.Status.PENDING_INTERROGATION)
        self.case.refresh_from_db()
        self.assertEqual(self.case.status, self.case.Status.INTERROGATION_STARTED)

    def test_chief_cannot_approve_when_not_their_turn(self):
        self.client.force_authenticate(user=self.chief)
        response = self.client.patch(self.approve_url, {"approve": True, "note": "Premature"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.interrogation.refresh_from_db()
        self.assertEqual(self.interrogation.status, Interrogation.Status.PENDING)

    def test_captain_cannot_approve_again_after_chief_review_starts(self):
        self.client.force_authenticate(user=self.detective)
        self.client.post(self.url, {"score": 8}, format="json")
        self.client.force_authenticate(user=self.sergeant)
        self.client.post(self.url, {"score": 9}, format="json")

        self.client.force_authenticate(user=self.captain)
        first_response = self.client.patch(
            self.approve_url,
            {"approve": True, "note": "Captain first approval"},
            format="json",
        )
        self.assertEqual(first_response.status_code, status.HTTP_200_OK)

        second_response = self.client.patch(
            self.approve_url,
            {"approve": True, "note": "Captain second approval"},
            format="json",
        )

        self.assertEqual(second_response.status_code, status.HTTP_403_FORBIDDEN)
        self.interrogation.refresh_from_db()
        self.assertEqual(self.interrogation.status, Interrogation.Status.CHIEF_REVIEW)
        self.assertEqual(self.interrogation.captain_note, "Captain first approval")


class InterrogationCreationSignalTests(TestCase):
    def setUp(self):
        self.reporting_officer = self._create_user("reporter_sig", 21)
        self.suspect_user = self._create_user("suspect_sig", 22)
        self.detective = self._create_user("detective_sig", 23)
        self.sergeant = self._create_user("sergeant_sig", 24)
        self.captain = self._create_user("captain_sig", 25)

        self.case = CrimeSceneCase.objects.create(
            title="Signal Case",
            description="Signal test case",
            location="District 9",
            occurred_at=timezone.now(),
            reporting_officer=self.reporting_officer,
            detective=self.detective,
            sergeant=self.sergeant,
            captain=self.captain,
        )

    def _create_user(self, username, seed):
        return User.objects.create_user(
            username=username,
            email=f"{username}@example.com",
            password="password123",
            phone=f"092200000{seed:02d}",
            national_id=f"{seed:010d}",
        )

    def test_interrogation_is_created_when_suspect_becomes_arrested(self):
        suspect = Suspect.objects.create(
            case=self.case,
            user=self.suspect_user,
            crime_level=2,
            status=Suspect.Status.WANTED,
        )

        self.assertFalse(
            Interrogation.objects.filter(case=self.case, suspect=self.suspect_user).exists()
        )

        suspect.transition_to(Suspect.Status.ARRESTED)

        qs = Interrogation.objects.filter(case=self.case, suspect=self.suspect_user)
        self.assertEqual(qs.count(), 1)
        interrogation = qs.first()
        self.assertEqual(interrogation.status, Interrogation.Status.PENDING)
        self.assertEqual(interrogation.location, self.case.location)

    def test_case_status_changes_to_interrogation_started_on_arrest(self):
        """Test that case status changes to INTERROGATION_STARTED when first suspect is arrested."""
        suspect = Suspect.objects.create(
            case=self.case,
            user=self.suspect_user,
            crime_level=2,
            status=Suspect.Status.WANTED,
        )

        # Initial status should be CREATED
        self.assertEqual(self.case.status, BaseCase.Status.CREATED)

        # Arrest the suspect
        suspect.transition_to(Suspect.Status.ARRESTED)

        # Refresh case from database
        self.case.refresh_from_db()

        # Case status should be INTERROGATION_STARTED
        self.assertEqual(self.case.status, BaseCase.Status.INTERROGATION_STARTED)

    def test_interrogation_creation_is_not_duplicated_after_arrest_save(self):
        suspect = Suspect.objects.create(
            case=self.case,
            user=self.suspect_user,
            crime_level=2,
            status=Suspect.Status.WANTED,
        )
        suspect.transition_to(Suspect.Status.ARRESTED)
        suspect.notes = "Updated after arrest"
        suspect.save()

        self.assertEqual(
            Interrogation.objects.filter(case=self.case, suspect=self.suspect_user).count(),
            1,
        )

    def test_case_moves_to_pretrial_when_all_suspects_are_interrogated(self):
        suspect_user_2 = self._create_user("suspect_sig_2", 26)
        suspect1 = Suspect.objects.create(
            case=self.case,
            user=self.suspect_user,
            crime_level=2,
            status=Suspect.Status.ARRESTED,
        )
        suspect2 = Suspect.objects.create(
            case=self.case,
            user=suspect_user_2,
            crime_level=3,
            status=Suspect.Status.ARRESTED,
        )

        Interrogation.objects.create(
            case=self.case,
            suspect=self.suspect_user,
            date_time=timezone.now(),
            location=self.case.location,
            status=Interrogation.Status.APPROVED,
        )
        self.case.refresh_from_db()
        self.assertEqual(self.case.status, CrimeSceneCase.Status.CREATED)

        Interrogation.objects.create(
            case=self.case,
            suspect=suspect_user_2,
            date_time=timezone.now(),
            location=self.case.location,
            status=Interrogation.Status.APPROVED,
        )
        self.case.refresh_from_db()
        self.assertEqual(self.case.status, CrimeSceneCase.Status.PRE_TRIAL_PREPARATION)

    def test_case_does_not_move_to_pretrial_if_any_suspect_not_interrogated(self):
        suspect_user_2 = self._create_user("suspect_sig_3", 27)
        Suspect.objects.create(
            case=self.case,
            user=self.suspect_user,
            crime_level=2,
            status=Suspect.Status.ARRESTED,
        )
        suspect2 = Suspect.objects.create(
            case=self.case,
            user=suspect_user_2,
            crime_level=3,
            status=Suspect.Status.ARRESTED,
        )

        Interrogation.objects.create(
            case=self.case,
            suspect=self.suspect_user,
            date_time=timezone.now(),
            location=self.case.location,
            status=Interrogation.Status.APPROVED,
        )

        self.case.refresh_from_db()
        self.assertEqual(self.case.status, CrimeSceneCase.Status.CREATED)
        self.assertTrue(
            Suspect.objects.filter(case=self.case, user=suspect2.user).exists()
        )

    def test_completed_interrogation_is_not_reopened_to_captain_review_by_scores(self):
        suspect = Suspect.objects.create(
            case=self.case,
            user=self.suspect_user,
            crime_level=2,
            status=Suspect.Status.PENDING_INTERROGATION,
        )

        interrogation = Interrogation.objects.create(
            case=self.case,
            suspect=suspect.user,
            date_time=timezone.now(),
            location=self.case.location,
            status=Interrogation.Status.COMPLETED,
            detective_score=7,
            sergeant_score=8,
            captain_note="Rejected by captain",
        )

        interrogation.refresh_from_db()
        self.assertEqual(interrogation.status, Interrogation.Status.COMPLETED)
