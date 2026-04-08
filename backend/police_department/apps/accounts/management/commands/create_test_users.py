# apps/accounts/management/commands/create_test_users.py
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.core.management import call_command
from django.contrib.auth import get_user_model
from django.db import connection, transaction
from django.db.models import Q
from django.db.models.deletion import ProtectedError
from django.db.utils import ProgrammingError
from django.utils import timezone

from apps.accounts.models import Role
from apps.cases.models import BaseCase, CrimeSceneCase, Suspect
from apps.evidence.models import Biological, Identification, OtherEvidence, Testimony, Vehicle
from apps.interrogations.models import Interrogation
from apps.trials.models import Trial

User = get_user_model()

ROLE_FALLBACKS = {
    "System Administrator": "Chief",
    "Suspect": "Citizen",
}

class Command(BaseCommand):
    help = "Create test users with different roles for frontend testing"
    SAMPLE_CASE_TITLE_PREFIX = "[TEST DATA]"

    def add_arguments(self, parser):
        parser.add_argument(
            '--clean',
            action='store_true',
            help='Delete existing test users before creating new ones',
        )
        parser.add_argument(
            '--with-data',
            action='store_true',
            help='Create sample cases, complaints, and evidence',
        )

    @transaction.atomic
    def handle(self, *args, **options):
        self._payments_table_available = self._table_exists("payments_payment")
        self.ensure_roles_and_permissions()

        if options.get('clean'):
            self.clean_test_users()

        self.create_test_users()
        
        if options.get('with_data'):
            self.create_sample_data()
            
        self.stdout.write(
            self.style.SUCCESS("Test users created successfully!")
        )
        self.print_login_info()

    def ensure_roles_and_permissions(self):
        """Ensure Role->Group->Permission mappings exist before creating users."""
        call_command("bootstrap_roles", verbosity=0)

    def clean_test_users(self):
        """Remove existing test users"""
        if not self._payments_table_available:
            self.stdout.write(
                self.style.WARNING(
                    "⚠ Skipping user cleanup because payments table is missing. "
                    "Existing test users will be updated in-place."
                )
            )
            return

        test_usernames = [
            'admin_user', 'chief_user', 'captain_user', 'sergeant_user',
            'detective_user', 'officer_user', 'patrol_user', 'cadet_user',
            'citizen_user', 'judge_user', 'coroner_user', 'suspect_user',
            'intense_pursuit_user',
        ]

        test_users_qs = User.objects.filter(username__in=test_usernames)
        deleted_count = test_users_qs.count()
        if deleted_count == 0:
            self.stdout.write("✓ No existing test users to delete")
            return

        test_user_ids = list(test_users_qs.values_list("id", flat=True))
        try:
            self._cleanup_related_data_for_test_users(test_user_ids)
        except ProgrammingError as exc:
            self.stdout.write(
                self.style.WARNING(
                    "⚠ Skipping related-data cleanup due to database schema mismatch.\n"
                    f"ProgrammingError: {exc}"
                )
            )
            return

        try:
            test_users_qs.delete()
            self.stdout.write(f"✓ Deleted {deleted_count} existing test users")
        except (ProtectedError, ProgrammingError) as exc:
            self.stdout.write(
                self.style.WARNING(
                    "⚠ Could not delete all test users due to protected relations/schema mismatch. "
                    "Existing test users will be updated in-place instead.\n"
                    f"{exc.__class__.__name__}: {exc}"
                )
            )

    def _cleanup_related_data_for_test_users(self, user_ids):
        """Delete records that would block deleting test users (PROTECT relations)."""
        from apps.cases.models import ComplaintCase, ComplainantRequest
        from apps.complaints.models import Complaint
        from apps.evidence.models import Evidence
        from apps.interrogations.models import Interrogation
        from apps.rewards.models import Report, Reward
        from apps.trials.models import TrialDecision

        case_ids = set(
            BaseCase.objects.filter(
                Q(detective_id__in=user_ids)
                | Q(sergeant_id__in=user_ids)
                | Q(captain_id__in=user_ids)
                | Q(police_officer_id__in=user_ids)
                | Q(patrol_officer_id__in=user_ids)
                | Q(complainants__id__in=user_ids)
            )
            .distinct()
            .values_list("id", flat=True)
        )
        case_ids.update(
            CrimeSceneCase.objects.filter(reporting_officer_id__in=user_ids).values_list("id", flat=True)
        )
        case_ids.update(
            Suspect.objects.filter(user_id__in=user_ids).values_list("case_id", flat=True)
        )
        case_ids.update(
            ComplaintCase.objects.filter(complaint__submitter_id__in=user_ids).values_list("id", flat=True)
        )
        case_ids.update(
            ComplainantRequest.objects.filter(requester_id__in=user_ids).values_list("case_id", flat=True)
        )
        case_ids = {case_id for case_id in case_ids if case_id}

        suspect_ids = set(
            Suspect.objects.filter(
                Q(case_id__in=case_ids) | Q(user_id__in=user_ids)
            ).values_list("id", flat=True)
        )

        complaint_ids = set(
            Complaint.objects.filter(
                Q(submitter_id__in=user_ids)
                | Q(complainants__id__in=user_ids)
                | Q(assigned_cadet_id__in=user_ids)
                | Q(assigned_officer_id__in=user_ids)
                | Q(case__id__in=case_ids)
            )
            .distinct()
            .values_list("id", flat=True)
        )

        # Remove data that protects suspects/cases/users first.
        Reward.objects.filter(
            Q(report__informant_id__in=user_ids)
            | Q(report__suspect_id__in=suspect_ids)
            | Q(report__case_id__in=case_ids)
        ).delete()
        Report.objects.filter(
            Q(informant_id__in=user_ids)
            | Q(suspect_id__in=suspect_ids)
            | Q(case_id__in=case_ids)
        ).delete()

        TrialDecision.objects.filter(
            Q(suspect_id__in=suspect_ids)
            | Q(decided_by_id__in=user_ids)
            | Q(trial__case_id__in=case_ids)
        ).delete()
        Trial.objects.filter(
            Q(case_id__in=case_ids) | Q(judge_id__in=user_ids)
        ).delete()

        Interrogation.objects.filter(
            Q(case_id__in=case_ids) | Q(suspect_id__in=user_ids)
        ).delete()
        Evidence.objects.filter(
            Q(case_id__in=case_ids) | Q(recorded_by_id__in=user_ids)
        ).delete()
        ComplainantRequest.objects.filter(
            Q(case_id__in=case_ids)
            | Q(requester_id__in=user_ids)
            | Q(assigned_cadet_id__in=user_ids)
        ).delete()

        Suspect.objects.filter(
            Q(id__in=suspect_ids) | Q(case_id__in=case_ids) | Q(user_id__in=user_ids)
        ).delete()
        BaseCase.objects.filter(id__in=case_ids).delete()
        Complaint.objects.filter(
            Q(id__in=complaint_ids)
            | Q(submitter_id__in=user_ids)
            | Q(complainants__id__in=user_ids)
        ).distinct().delete()

    def create_test_users(self):
        """Create test users for each role"""
        
        # Test user data with different roles
        test_users = [
            {
                'username': 'admin_user',
                'email': 'admin@police.test',
                'password': 'admin123',
                'first_name': 'System',
                'last_name': 'Administrator',
                'phone': '09120000001',
                'national_id': '0000000001',
                'role': 'System Administrator',
                'is_staff': True,
                'is_superuser': True,
            },
            {
                'username': 'chief_user',
                'email': 'chief@police.test',
                'password': 'chief123',
                'first_name': 'John',
                'last_name': 'Chief',
                'phone': '09120000002',
                'national_id': '0000000002',
                'role': 'Chief',
            },
            {
                'username': 'captain_user',
                'email': 'captain@police.test',
                'password': 'captain123',
                'first_name': 'Sarah',
                'last_name': 'Captain',
                'phone': '09120000003',
                'national_id': '0000000003',
                'role': 'Captain',
            },
            {
                'username': 'sergeant_user',
                'email': 'sergeant@police.test',
                'password': 'sergeant123',
                'first_name': 'Mike',
                'last_name': 'Sergeant',
                'phone': '09120000004',
                'national_id': '0000000004',
                'role': 'Sergeant',
            },
            {
                'username': 'detective_user',
                'email': 'detective@police.test',
                'password': 'detective123',
                'first_name': 'Emma',
                'last_name': 'Detective',
                'phone': '09120000005',
                'national_id': '0000000005',
                'role': 'Detective',
            },
            {
                'username': 'officer_user',
                'email': 'officer@police.test',
                'password': 'officer123',
                'first_name': 'David',
                'last_name': 'Officer',
                'phone': '09120000006',
                'national_id': '0000000006',
                'role': 'Police Officer',
            },
            {
                'username': 'patrol_user',
                'email': 'patrol@police.test',
                'password': 'patrol123',
                'first_name': 'Lisa',
                'last_name': 'Patrol',
                'phone': '09120000007',
                'national_id': '0000000007',
                'role': 'Patrol Officer',
            },
            {
                'username': 'cadet_user',
                'email': 'cadet@police.test',
                'password': 'cadet123',
                'first_name': 'Alex',
                'last_name': 'Cadet',
                'phone': '09120000008',
                'national_id': '0000000008',
                'role': 'Cadet',
            },
            {
                'username': 'citizen_user',
                'email': 'citizen@test.com',
                'password': 'citizen123',
                'first_name': 'Jane',
                'last_name': 'Citizen',
                'phone': '09120000009',
                'national_id': '0000000009',
                'role': 'Citizen',
            },
            {
                'username': 'judge_user',
                'email': 'judge@court.test',
                'password': 'judge123',
                'first_name': 'Robert',
                'last_name': 'Judge',
                'phone': '09120000010',
                'national_id': '0000000010',
                'role': 'Judge',
            },
            {
                'username': 'coroner_user',
                'email': 'coroner@lab.test',
                'password': 'coroner123',
                'first_name': 'Dr. Maria',
                'last_name': 'Coroner',
                'phone': '09120000011',
                'national_id': '0000000011',
                'role': 'Coroner',
            },
            {
                'username': 'suspect_user',
                'email': 'suspect@test.com',
                'password': 'suspect123',
                'first_name': 'Criminal',
                'last_name': 'Suspect',
                'phone': '09120000012',
                'national_id': '0000000012',
                'role': 'Suspect',
            },
            {
                'username': 'intense_pursuit_user',
                'email': 'intense@pursuit.test',
                'password': 'intense123',
                'first_name': 'Nina',
                'last_name': 'Pursuit',
                'phone': '09120000013',
                'national_id': '0000000013',
                'role': 'Citizen',
            },
        ]

        for user_data in test_users:
            role_name = user_data.pop("role")
            resolved_role_name = ROLE_FALLBACKS.get(role_name, role_name)
            password = user_data.pop("password")

            role = Role.objects.filter(name=resolved_role_name).select_related("group").first()
            if not role:
                self.stdout.write(
                    self.style.ERROR(
                        f"Role '{resolved_role_name}' not found for {user_data['username']}. "
                        "Run `python manage.py bootstrap_roles`."
                    )
                )
                continue

            user, created = User.objects.get_or_create(
                username=user_data["username"],
                defaults=user_data,
            )

            changed = created
            for field, value in user_data.items():
                if getattr(user, field) != value:
                    setattr(user, field, value)
                    changed = True

            if created or not user.check_password(password):
                user.set_password(password)
                changed = True

            if user.main_role_id != role.id:
                user.main_role = role
                changed = True

            if changed:
                user.save()

            if role.group:
                user.groups.set([role.group])
            else:
                user.groups.clear()

            if role_name != resolved_role_name:
                self.stdout.write(
                    self.style.WARNING(
                        f"• Mapped role '{role_name}' -> '{resolved_role_name}' for {user.username}"
                    )
                )

            if created:
                self.stdout.write(f"✓ Created user: {user.username} ({resolved_role_name})")
            elif changed:
                self.stdout.write(f"↻ Updated user: {user.username} ({resolved_role_name})")
            else:
                self.stdout.write(f"• User already up-to-date: {user.username}")

    def create_sample_data(self):
        """Create sample cases, suspects, interrogations, and evidence for testing."""
        from apps.rewards.models import Report

        users = self._get_sample_users()
        self._reset_existing_sample_data()

        arrest_case = self._create_assigned_crime_scene_case(
            title=f"{self.SAMPLE_CASE_TITLE_PREFIX} Arrest Workflow",
            description="Assigned workflow case with wanted suspects ready for arrest.",
            location="Central District - Market Street",
            occurred_at=timezone.now() - timedelta(days=3, hours=4),
            reporting_officer=users["officer"],
            chief=users["chief"],
            captain=users["captain"],
            detective=users["detective"],
            sergeant=users["sergeant"],
            police_officer=users["officer"],
            patrol_officer=users["patrol"],
        )
        arrest_case.complainants.add(users["citizen"])
        arrest_case.status = BaseCase.Status.SUSPECT_ASSIGNED
        arrest_case.save(update_fields=["status", "updated_at"])

        suspect_wanted = Suspect.objects.create(
            case=arrest_case,
            user=users["suspect"],
            crime_level=3,
            notes="Seeded suspect for officer/patrol arrest testing.",
        )
        suspect_wanted.transition_to(Suspect.Status.UNDER_SERGEANT_REVIEW)
        suspect_wanted.transition_to(Suspect.Status.WANTED)

        suspect_intense = Suspect.objects.create(
            case=arrest_case,
            user=users["intense_pursuit"],
            crime_level=4,
            notes="Dedicated intense-pursuit suspect seeded for rewards and pursuit-list testing.",
        )
        suspect_intense.transition_to(Suspect.Status.UNDER_SERGEANT_REVIEW)
        suspect_intense.transition_to(Suspect.Status.WANTED)
        suspect_intense.transition_to(Suspect.Status.INTENSE_WANTED)
        intense_pursuit_days = 45
        intense_created_at = timezone.now() - timedelta(days=intense_pursuit_days)
        Suspect.objects.filter(pk=suspect_intense.pk).update(
            created_at=intense_created_at,
            wanted_score=intense_pursuit_days * suspect_intense.crime_level,
        )

        interrogation_case = self._create_assigned_crime_scene_case(
            title=f"{self.SAMPLE_CASE_TITLE_PREFIX} Interrogation Workflow",
            description="Assigned workflow case with one arrested suspect and pending interrogation.",
            location="North Precinct - Warehouse 7",
            occurred_at=timezone.now() - timedelta(days=1, hours=2),
            reporting_officer=users["patrol"],
            chief=users["chief"],
            captain=users["captain"],
            detective=users["detective"],
            sergeant=users["sergeant"],
            police_officer=users["officer"],
            patrol_officer=users["patrol"],
        )
        interrogation_case.complainants.add(users["citizen"])
        interrogation_case.status = BaseCase.Status.SUSPECT_ASSIGNED
        interrogation_case.save(update_fields=["status", "updated_at"])

        interrogation_suspect = Suspect.objects.create(
            case=interrogation_case,
            user=users["judge"],
            crime_level=2,
            notes="Seeded suspect that is already arrested for interrogation flow testing.",
        )
        interrogation_suspect.transition_to(Suspect.Status.UNDER_SERGEANT_REVIEW)
        interrogation_suspect.transition_to(Suspect.Status.WANTED)
        interrogation_suspect.transition_to(Suspect.Status.ARRESTED)

        detective_queue_report = Report.objects.create(
            informant=users["citizen"],
            case=arrest_case,
            suspect=suspect_wanted,
            description="Seeded reward report that has already been forwarded by the police officer and is waiting for detective review.",
            officer_review_note="Forwarded to detective as part of seeded workflow data.",
            info={
                "source": "seeded test data",
                "priority": "detective queue",
            },
        )
        detective_queue_report.transition_to(Report.Status.PENDING_INVESTIGATOR_REVIEW)

        self._create_sample_evidence(arrest_case, interrogation_case, users)

        interrogation_count = Interrogation.objects.filter(case=interrogation_case).count()
        self.stdout.write(
            "✓ Seeded workflow data: "
            f"{arrest_case.title} (case #{arrest_case.id}) and "
            f"{interrogation_case.title} (case #{interrogation_case.id}), "
            f"with {interrogation_count} interrogation record(s) and "
            f"reward report #{detective_queue_report.id} pending detective review"
        )
        self.stdout.write(
            self.style.SUCCESS(
                "✓ Intensive pursuit seeded user "
                f"{users['intense_pursuit'].username} -> suspect #{suspect_intense.id} "
                f"(case #{arrest_case.id})"
            )
        )

    def _get_sample_users(self):
        return {
            "chief": User.objects.get(username="chief_user"),
            "captain": User.objects.get(username="captain_user"),
            "sergeant": User.objects.get(username="sergeant_user"),
            "detective": User.objects.get(username="detective_user"),
            "officer": User.objects.get(username="officer_user"),
            "patrol": User.objects.get(username="patrol_user"),
            "citizen": User.objects.get(username="citizen_user"),
            "intense_pursuit": User.objects.get(username="intense_pursuit_user"),
            "judge": User.objects.get(username="judge_user"),
            "coroner": User.objects.get(username="coroner_user"),
            "suspect": User.objects.get(username="suspect_user"),
        }

    def _reset_existing_sample_data(self):
        from apps.rewards.models import Report, Reward

        if not self._payments_table_available:
            self.stdout.write(
                self.style.WARNING(
                    "⚠ Skipping sample data reset because payments table is missing."
                )
            )
            return

        sample_cases = BaseCase.objects.filter(
            title__startswith=self.SAMPLE_CASE_TITLE_PREFIX
        )
        if not sample_cases.exists():
            return

        case_ids = list(sample_cases.values_list("id", flat=True))
        Reward.objects.filter(report__case_id__in=case_ids).delete()
        Report.objects.filter(case_id__in=case_ids).delete()
        Trial.objects.filter(case_id__in=case_ids).delete()
        Interrogation.objects.filter(case_id__in=case_ids).delete()
        Suspect.objects.filter(case_id__in=case_ids).delete()
        sample_cases.delete()
        self.stdout.write("↻ Removed existing sample workflow cases and linked records")

    def _table_exists(self, table_name):
        with connection.cursor() as cursor:
            return table_name in connection.introspection.table_names(cursor)

    def _create_assigned_crime_scene_case(
        self,
        *,
        title,
        description,
        location,
        occurred_at,
        reporting_officer,
        chief,
        captain,
        detective,
        sergeant,
        police_officer,
        patrol_officer,
    ):
        case = CrimeSceneCase.objects.create(
            title=title,
            description=description,
            location=location,
            occurred_at=occurred_at,
            reporting_officer=reporting_officer,
        )
        case.assign_captain(captain, assigned_by=chief)
        case.assign_detective(detective, assigned_by=captain)
        case.assign_sergeant(sergeant, assigned_by=captain)
        case.assign_police_officer(police_officer, assigned_by=detective)
        case.assign_patrol_officer(patrol_officer, assigned_by=detective)
        return case

    def _create_sample_evidence(self, arrest_case, interrogation_case, users):
        Testimony.objects.create(
            case=arrest_case,
            title="Shopkeeper Testimony",
            description="Witness saw the suspect fleeing the market.",
            recorded_by=users["officer"],
            witness=users["citizen"],
            transcript=(
                "I identified the suspect near the back entrance and informed patrol units."
            ),
        )
        Vehicle.objects.create(
            case=arrest_case,
            title="Getaway Vehicle Evidence",
            description="Vehicle spotted by patrol camera around the incident location.",
            recorded_by=users["patrol"],
            number="PD-48217",
            is_license=True,
            model="Toyota Camry",
            color="Silver",
        )
        OtherEvidence.objects.create(
            case=arrest_case,
            title="Market CCTV Clips",
            description="Compiled footage from three camera angles.",
            recorded_by=users["detective"],
        )
        Identification.objects.create(
            case=arrest_case,
            title="Suspect Wallet ID Card",
            description="ID card recovered near the exit route and linked to the suspect profile.",
            recorded_by=users["officer"],
            owner=users["suspect"],
            document_type=Identification.DocumentType.NATIONAL_ID,
            key_values={
                "national_id": users["suspect"].national_id,
                "note": "Matched against suspect file in arrest workflow case",
            },
        )
        Biological.objects.create(
            case=arrest_case,
            title="Door Handle Fingerprint",
            description="Fingerprint sample lifted from the forced entry point.",
            recorded_by=users["patrol"],
            sample_type=Biological.SampleType.FINGERPRINT,
            dna_result="Pattern consistent with suspect profile pending confirmation.",
            database_match=users["suspect"],
            coroner=users["coroner"],
        )

        Biological.objects.create(
            case=interrogation_case,
            title="Fingerprint Lift",
            description="Fingerprint recovered from interrogation-case scene object.",
            recorded_by=users["officer"],
            sample_type=Biological.SampleType.FINGERPRINT,
            dna_result="Pending comparison with criminal database.",
            coroner=users["coroner"],
        )
        Identification.objects.create(
            case=interrogation_case,
            title="Recovered Identification",
            description="Identity card found near warehouse entry point.",
            recorded_by=users["detective"],
            owner=users["judge"],
            document_type=Identification.DocumentType.NATIONAL_ID,
            key_values={"national_id": users["judge"].national_id, "issuer": "National Registry"},
        )
        OtherEvidence.objects.create(
            case=interrogation_case,
            title="Interrogation Notes Packet",
            description="Initial notes prepared before scoring stage.",
            recorded_by=users["sergeant"],
        )

    def print_login_info(self):
        """Print login information for all test users"""
        
        self.stdout.write("\n" + "="*60)
        self.stdout.write(self.style.SUCCESS("TEST USER LOGIN INFORMATION"))
        self.stdout.write("="*60)
        
        test_users = [
            ('admin_user', 'admin123', 'System Administrator'),
            ('chief_user', 'chief123', 'Police Chief'),
            ('captain_user', 'captain123', 'Captain'),
            ('sergeant_user', 'sergeant123', 'Sergeant'),
            ('detective_user', 'detective123', 'Detective'),
            ('officer_user', 'officer123', 'Police Officer'),
            ('patrol_user', 'patrol123', 'Patrol Officer'),
            ('cadet_user', 'cadet123', 'Cadet'),
            ('citizen_user', 'citizen123', 'Citizen'),
            ('intense_pursuit_user', 'intense123', 'Intense Pursuit Seed User'),
            ('judge_user', 'judge123', 'Judge'),
            ('coroner_user', 'coroner123', 'Coroner'),
            # ('suspect_user', 'suspect123', 'Suspect'),
        ]
        for username, password, role in test_users:
            self.stdout.write(f"👤 {role:<18} | {username:<12} | {password}")
        
        self.stdout.write("\n📧 Email format: {username}@{domain}.test")
        self.stdout.write("📱 Phone format: 0912000000{n}")
        self.stdout.write("🆔 National ID: 000000000{n}")
        self.stdout.write("="*60 + "\n")
