# apps/accounts/management/commands/create_test_users.py
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db import transaction
from apps.accounts.models import Role
from apps.cases.models import BaseCase
from apps.complaints.models import Complaint
from apps.evidence.models import Evidence, Biological, Testimony, Vehicle, Identification, OtherEvidence
import random

User = get_user_model()

class Command(BaseCommand):
    help = "Create test users with different roles for frontend testing"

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
        if options.get('clean'):
            self.clean_test_users()

        self.create_test_users()
        
        if options.get('with_data'):
            self.create_sample_data()
            
        self.stdout.write(
            self.style.SUCCESS("Test users created successfully!")
        )
        self.print_login_info()

    def clean_test_users(self):
        """Remove existing test users"""
        test_usernames = [
            'admin_user', 'chief_user', 'captain_user', 'sergeant_user',
            'detective_user', 'officer_user', 'patrol_user', 'cadet_user',
            'citizen_user', 'judge_user', 'coroner_user', 'suspect_user'
        ]
        
        deleted_count = User.objects.filter(username__in=test_usernames).count()
        User.objects.filter(username__in=test_usernames).delete()
        
        self.stdout.write(f"✓ Deleted {deleted_count} existing test users")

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
        ]

        for user_data in test_users:
            role_name = user_data.pop('role')
            
            # Create user
            user, created = User.objects.get_or_create(
                username=user_data['username'],
                defaults=user_data
            )
            
            if created:
                user.set_password(user_data['password'])
                
                # Assign role
                try:
                    role = Role.objects.get(name=role_name)
                    user.main_role = role
                    user.groups.add(role.group)
                except Role.DoesNotExist:
                    self.stdout.write(
                        self.style.WARNING(f"Role '{role_name}' not found for {user.username}")
                    )
                
                user.save()
                self.stdout.write(f"✓ Created user: {user.username} ({role_name})")
            else:
                self.stdout.write(f"• User already exists: {user.username}")

    def create_sample_data(self):
        """Create sample cases, complaints, and evidence for testing"""
        
        # Get test users
        detective = User.objects.get(username='detective_user')
        officer = User.objects.get(username='officer_user')
        citizen = User.objects.get(username='citizen_user')
        cadet = User.objects.get(username='cadet_user')
        sergeant = User.objects.get(username='sergeant_user')
        
        # Create sample cases
        case1 = BaseCase.objects.create(
            title="Theft at Downtown Store",
            description="Robbery reported at electronics store",
            location="Downtown Electronics Store",
            occurred_at="2024-01-15 14:30:00+00:00",
            crime_level=BaseCase.CrimeLevel.LEVEL_3,
            status=BaseCase.Status.UNDER_INVESTIGATION,
            assigned_detective=detective,
            assigned_officer=officer,
        )
        
        case2 = BaseCase.objects.create(
            title="Car Theft Investigation",
            description="Luxury car reported stolen",
            location="Parking Garage - Mall",
            occurred_at="2024-01-20 09:15:00+00:00",
            crime_level=BaseCase.CrimeLevel.LEVEL_2,
            status=BaseCase.Status.EVIDENCE_COLLECTION,
            assigned_detective=detective,
            assigned_officer=officer,
        )
        
        case3 = BaseCase.objects.create(
            title="Homicide Investigation",
            description="Suspicious death reported",
            location="Residential Area - Oak Street",
            occurred_at="2024-01-25 22:45:00+00:00",
            crime_level=BaseCase.CrimeLevel.LEVEL_1,
            status=BaseCase.Status.UNDER_INVESTIGATION,
            assigned_detective=detective,
            assigned_officer=officer,
        )
        
        # Create sample complaints
        complaint1 = Complaint.objects.create(
            submitter=citizen,
            text="I witnessed a theft at the electronics store. The suspect was wearing a red jacket.",
            location="Downtown Electronics Store",
            occurred_at="2024-01-15 14:30:00+00:00",
            status=Complaint.Status.UNDER_CADET_REVIEW,
            assigned_cadet=cadet,
            assigned_officer=officer,
            case=case1,
        )
        
        complaint2 = Complaint.objects.create(
            submitter=citizen,
            text="My car was stolen from the mall parking garage. License plate ABC-123.",
            location="Mall Parking Garage",
            occurred_at="2024-01-20 09:15:00+00:00",
            status=Complaint.Status.CASE_CREATED,
            assigned_cadet=cadet,
            assigned_officer=officer,
            case=case2,
        )
        
        # Create sample evidence
        # Biological evidence
        bio_evidence = Biological.objects.create(
            case=case3,
            title="Blood Sample",
            description="Blood found at crime scene",
            recorded_by=officer,
            sample_type=Biological.SampleType.BLOOD,
            dna_result="DNA analysis in progress",
            coroner=User.objects.get(username='coroner_user'),
        )
        
        # Testimony evidence
        testimony = Testimony.objects.create(
            case=case1,
            title="Witness Statement",
            description="Eyewitness account of the theft",
            recorded_by=officer,
            witness=citizen,
            transcript="I saw a person in red jacket breaking into the store around 2:30 PM.",
        )
        
        # Vehicle evidence
        vehicle = Vehicle.objects.create(
            case=case2,
            title="Stolen Vehicle",
            description="Luxury sedan reported stolen",
            recorded_by=officer,
            number="ABC123",
            is_license=True,
            model="BMW 320i",
            color="Black",
        )
        
        # Other evidence
        other_evidence = OtherEvidence.objects.create(
            case=case1,
            title="Security Camera Footage",
            description="CCTV footage from store cameras",
            recorded_by=officer,
        )
        
        self.stdout.write("✓ Created sample cases, complaints, and evidence")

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