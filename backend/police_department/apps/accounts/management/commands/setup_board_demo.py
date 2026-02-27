# apps/accounts/management/commands/setup_board_demo.py
"""
Management command to set up demo data for the detective board system.
Creates users with proper roles/permissions, cases, evidence, boards, and interrogations.

Usage:
    python manage.py setup_board_demo --reset
"""
from django.core.management.base import BaseCommand
from django.core.management import call_command
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.db import connection
from django.db.utils import ProgrammingError
from django.utils import timezone
from datetime import timedelta

from apps.accounts.models import Role
from apps.complaints.models import Complaint
from apps.cases.models import ComplaintCase, Suspect
from apps.evidence.models import Testimony, Biological, Vehicle, Identification, OtherEvidence
from apps.board.models import Board, BoardItem, BoardItemConnection
from apps.interrogations.models import Interrogation

User = get_user_model()


class Command(BaseCommand):
    help = "Set up demo data for detective board system"

    def add_arguments(self, parser):
        parser.add_argument(
            '--reset',
            action='store_true',
            help='Reset all demo data before creating',
        )

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS("\n🚀 Setting up Board Demo Data...\n"))

        if options.get('reset'):
            self._reset_demo_data()

        self._require_core_tables()

        # Ensure permissions are set up
        self.stdout.write("📋 Setting up roles and permissions...")
        call_command('bootstrap_roles')
        self._ensure_board_permissions()

        # Create demo data
        users = self._create_users()
        cases = self._create_cases(users)
        evidence = self._create_evidence(users, cases)
        suspects = self._create_suspects(users, cases)
        interrogations = self._create_interrogations(users, cases, suspects)
        boards = self._create_boards(users, cases)
        self._create_board_items(users, boards, evidence, suspects)
        self._create_connections(boards)

        self._print_summary(users, cases, boards)

    def _reset_demo_data(self):
        """Remove existing demo data"""
        self.stdout.write("🧹 Removing existing demo data...")

        existing_tables = set(connection.introspection.table_names())

        def safe_delete(queryset, required_tables, label):
            missing = [t for t in required_tables if t not in existing_tables]
            if missing:
                self.stdout.write(
                    f"   ⚠️  Skipping {label}: missing table(s) {', '.join(missing)} "
                    f"(run migrations first)"
                )
                return
            try:
                queryset.delete()
            except ProgrammingError as e:
                self.stdout.write(f"   ⚠️  Skipping {label}: {e}")
        
        # Delete in reverse dependency order
        safe_delete(
            BoardItemConnection.objects.filter(board__case__title__startswith='[DEMO]'),
            ['board_boarditemconnection', 'board_board', 'cases_basecase'],
            'board connections',
        )
        safe_delete(
            BoardItem.objects.filter(board__case__title__startswith='[DEMO]'),
            ['board_boarditem', 'board_board', 'cases_basecase'],
            'board items',
        )
        safe_delete(
            Board.objects.filter(case__title__startswith='[DEMO]'),
            ['board_board', 'cases_basecase'],
            'boards',
        )
        
        safe_delete(
            Interrogation.objects.filter(case__title__startswith='[DEMO]'),
            ['interrogations_interrogation', 'cases_basecase'],
            'interrogations',
        )
        safe_delete(
            Suspect.objects.filter(case__title__startswith='[DEMO]'),
            ['cases_suspect', 'cases_basecase'],
            'suspects',
        )
        
        safe_delete(
            Testimony.objects.filter(case__title__startswith='[DEMO]'),
            ['evidence_testimony', 'cases_basecase'],
            'testimony evidence',
        )
        safe_delete(
            Biological.objects.filter(case__title__startswith='[DEMO]'),
            ['evidence_biological', 'cases_basecase'],
            'biological evidence',
        )
        safe_delete(
            Vehicle.objects.filter(case__title__startswith='[DEMO]'),
            ['evidence_vehicle', 'cases_basecase'],
            'vehicle evidence',
        )
        safe_delete(
            Identification.objects.filter(case__title__startswith='[DEMO]'),
            ['evidence_identification', 'cases_basecase'],
            'identification evidence',
        )
        safe_delete(
            OtherEvidence.objects.filter(case__title__startswith='[DEMO]'),
            ['evidence_otherevidence', 'cases_basecase'],
            'other evidence',
        )
        
        safe_delete(
            ComplaintCase.objects.filter(title__startswith='[DEMO]'),
            ['cases_complaintcase', 'cases_basecase'],
            'complaint cases',
        )
        safe_delete(
            Complaint.objects.filter(text__startswith='[DEMO]'),
            ['complaints_complaint'],
            'complaints',
        )
        
        safe_delete(
            User.objects.filter(username__startswith='demo_'),
            [User._meta.db_table],
            'demo users',
        )
        
        self.stdout.write("   ✅ Demo data removed\n")

    def _require_core_tables(self):
        """
        Fail early with a clear message when the local DB is not migrated.
        This avoids deep stack traces during demo setup.
        """
        required_tables = [
            'accounts_user',
            'cases_basecase',
            'cases_complaintcase',
            'cases_suspect',
            'complaints_complaint',
            'board_board',
            'board_boarditem',
            'board_boarditemconnection',
            'interrogations_interrogation',
        ]
        existing_tables = set(connection.introspection.table_names())
        missing = [t for t in required_tables if t not in existing_tables]
        if missing:
            missing_str = ", ".join(missing)
            raise RuntimeError(
                "Database schema is incomplete for demo setup. Missing table(s): "
                f"{missing_str}. Run migrations first with: "
                "'python manage.py migrate'. If migrations are marked applied but "
                "tables are missing, recreate the local DB or repair migration state."
            )

    def _ensure_board_permissions(self):
        """Ensure board-specific permissions exist"""
        from django.contrib.contenttypes.models import ContentType
        board_ct = ContentType.objects.get_for_model(Board)
        
        perms = [
            ('view_access_board', 'Can view detective board'),
            ('edit_access_board', 'Can edit detective board'),
            ('supervise_board', 'Can supervise detective board'),
        ]
        
        for codename, name in perms:
            Permission.objects.get_or_create(
                codename=codename,
                content_type=board_ct,
                defaults={'name': name}
            )

    def _create_users(self):
        """Create demo users"""
        self.stdout.write("👤 Creating demo users...")
        
        users_data = [
            {
                'username': 'demo_detective',
                'password': 'detective123',
                'email': 'detective@demo.test',
                'first_name': 'Emma',
                'last_name': 'Holmes',
                'phone': '09121111001',
                'national_id': '1111111001',
                'group': 'Detective',
                'key': 'detective',
            },
            {
                'username': 'demo_sergeant',
                'password': 'sergeant123',
                'email': 'sergeant@demo.test',
                'first_name': 'Sarah',
                'last_name': 'Miller',
                'phone': '09121111002',
                'national_id': '1111111002',
                'group': 'Sergeant',
                'key': 'sergeant',
            },
            {
                'username': 'demo_captain',
                'password': 'captain123',
                'email': 'captain@demo.test',
                'first_name': 'James',
                'last_name': 'Gordon',
                'phone': '09121111003',
                'national_id': '1111111003',
                'group': 'Captain',
                'key': 'captain',
            },
            {
                'username': 'demo_suspect',
                'password': 'suspect123',
                'email': 'suspect@demo.test',
                'first_name': 'Robert',
                'last_name': 'Wilson',
                'phone': '09121111004',
                'national_id': '1111111004',
                'group': 'Citizen',
                'key': 'suspect',
            },
            {
                'username': 'demo_witness',
                'password': 'witness123',
                'email': 'witness@demo.test',
                'first_name': 'Jane',
                'last_name': 'Smith',
                'phone': '09121111005',
                'national_id': '1111111005',
                'group': 'Citizen',
                'key': 'witness',
            },
        ]
        
        users = {}
        for data in users_data:
            group_name = data.pop('group')
            user_key = data.pop('key')
            password = data.pop('password')
            
            user, created = User.objects.get_or_create(
                username=data['username'],
                defaults={
                    'email': data['email'],
                    'first_name': data['first_name'],
                    'last_name': data['last_name'],
                    'phone': data['phone'],
                    'national_id': data['national_id'],
                }
            )

            # Keep demo users fresh and usable on reruns.
            user.email = data['email']
            user.first_name = data['first_name']
            user.last_name = data['last_name']
            user.phone = data['phone']
            user.national_id = data['national_id']
            user.set_password(password)

            group = Group.objects.get(name=group_name)
            user.groups.add(group)

            try:
                role = Role.objects.get(name=group_name)
                user.main_role = role
            except Role.DoesNotExist:
                pass

            user.save()

            if created:
                self.stdout.write(f"   ✅ Created {user.username} ({group_name})")
            else:
                self.stdout.write(f"   ♻️  Updated {user.username} ({group_name})")
            
            users[user_key] = user
        
        self.stdout.write("")
        return users

    def _create_cases(self, users):
        """Create demo cases"""
        self.stdout.write("📋 Creating demo cases...")
        
        captain = users.get('captain')
        detective = users.get('detective')
        sergeant = users.get('sergeant')
        witness = users.get('witness')
        
        cases_data = [
            {
                'title': '[DEMO] Jewelry Store Robbery',
                'description': 'Armed robbery at downtown jewelry store. Suspects fled in a red vehicle.',
                'location': 'Downtown Jewelry Store, 123 Main St',
                'text': 'Armed robbery at downtown jewelry store. Two suspects with handguns stole jewelry worth $50,000.',
            },
            {
                'title': '[DEMO] Vehicle Theft',
                'description': 'Luxury vehicle stolen from mall parking garage.',
                'location': 'City Mall Parking Garage, Level 2',
                'text': 'Black BMW 320i stolen from secured parking garage. Keys were not taken - vehicle was hotwired.',
            },
        ]
        
        cases = []
        for data in cases_data:
            # Create complaint first
            complaint = Complaint.objects.create(
                submitter=witness,
                status=Complaint.Status.CASE_CREATED,
                text=data['text'],
                location=data['location'],
                occurred_at=timezone.now() - timedelta(days=3),
            )
            
            # Create case from complaint
            case = ComplaintCase.create_from_complaint(complaint)
            case.title = data['title']
            case.description = data['description']
            case.captain = captain
            case.detective = detective
            case.sergeant = sergeant
            case.status = ComplaintCase.Status.INVESTIGATION_BY_DETECTIVE
            case.save()
            
            cases.append(case)
            self.stdout.write(f"   ✅ Created case: {case.title}")
        
        self.stdout.write("")
        return cases

    def _create_evidence(self, users, cases):
        """Create demo evidence"""
        self.stdout.write("🔍 Creating demo evidence...")
        
        detective = users.get('detective')
        witness = users.get('witness')
        suspect = users.get('suspect')
        
        evidence = {'case_0': [], 'case_1': []}
        
        # Case 1: Jewelry Store Robbery evidence
        case1 = cases[0]
        
        testimony1 = Testimony.objects.create(
            case=case1,
            title="[DEMO] Store Owner Testimony",
            description="Eyewitness account from jewelry store owner",
            witness=witness,
            transcript="Two suspects entered at 3 PM wearing masks. One had a handgun. They demanded access to the safe and fled in a red sedan.",
            recorded_by=detective,
        )
        evidence['case_0'].append(testimony1)
        self.stdout.write(f"   ✅ Created testimony: {testimony1.title}")
        
        biological1 = Biological.objects.create(
            case=case1,
            title="[DEMO] Fingerprints from Counter",
            description="Latent fingerprints found on jewelry display counter",
            sample_type=Biological.SampleType.FINGERPRINT,
            dna_result="Partial match found in database",
            database_match=suspect,
            recorded_by=detective,
        )
        evidence['case_0'].append(biological1)
        self.stdout.write(f"   ✅ Created biological: {biological1.title}")
        
        vehicle1 = Vehicle.objects.create(
            case=case1,
            title="[DEMO] Getaway Vehicle",
            description="Red sedan used in robbery escape",
            number="XYZ-789",
            is_license=True,
            model="Honda Civic",
            color="Red",
            recorded_by=detective,
        )
        evidence['case_0'].append(vehicle1)
        self.stdout.write(f"   ✅ Created vehicle: {vehicle1.title}")
        
        # Case 2: Vehicle Theft evidence
        case2 = cases[1]
        
        vehicle2 = Vehicle.objects.create(
            case=case2,
            title="[DEMO] Stolen BMW",
            description="Luxury BMW 320i reported stolen",
            number="ABC-123",
            is_license=True,
            model="BMW 320i",
            color="Black",
            recorded_by=detective,
        )
        evidence['case_1'].append(vehicle2)
        self.stdout.write(f"   ✅ Created vehicle: {vehicle2.title}")
        
        id1 = Identification.objects.create(
            case=case2,
            title="[DEMO] Driver License Found",
            description="Driver license found near vehicle",
            document_type=Identification.DocumentType.DRIVER_LICENSE,
            owner=suspect,
            key_values={'name': 'Robert Wilson', 'number': 'DL123456'},
            recorded_by=detective,
        )
        evidence['case_1'].append(id1)
        self.stdout.write(f"   ✅ Created identification: {id1.title}")
        
        self.stdout.write("")
        return evidence

    def _create_suspects(self, users, cases):
        """Create demo suspects"""
        self.stdout.write("🎭 Creating demo suspects...")
        
        suspect_user = users.get('suspect')
        
        suspects = {'case_0': [], 'case_1': []}
        
        for i, case in enumerate(cases):
            suspect = Suspect.objects.create(
                case=case,
                user=suspect_user,
                crime_level=3 if i == 0 else 2,
                status=Suspect.Status.UNDER_DETECTIVE_INVESTIGATION,
                notes=f"Suspect in {case.title}",
            )
            suspects[f'case_{i}'].append(suspect)
            self.stdout.write(f"   ✅ Created suspect for {case.title}")
        
        self.stdout.write("")
        return suspects

    def _create_interrogations(self, users, cases, suspects):
        """Create demo interrogations"""
        self.stdout.write("🔍 Creating demo interrogations...")
        
        interrogations = []
        
        for i, case in enumerate(cases):
            case_suspects = suspects.get(f'case_{i}', [])
            for suspect in case_suspects:
                interrogation = Interrogation.objects.create(
                    suspect=suspect.user,
                    case=case,
                    date_time=timezone.now() + timedelta(days=1),
                    location=f'Interrogation Room {i+1}',
                    notes=f'Initial interrogation for {case.title}',
                )
                interrogations.append(interrogation)
                self.stdout.write(f"   ✅ Created interrogation for {suspect.user.username}")
        
        self.stdout.write("")
        return interrogations

    def _create_boards(self, users, cases):
        """Create detective boards for cases"""
        self.stdout.write("📌 Creating detective boards...")
        
        boards = []
        for case in cases:
            try:
                board = Board.create_for_case(case)
                boards.append(board)
                self.stdout.write(f"   ✅ Created board: {board.title}")
            except Exception as e:
                existing_board = Board.objects.filter(case=case).first()
                if existing_board:
                    boards.append(existing_board)
                    self.stdout.write(f"   ♻️  Reusing board: {existing_board.title}")
                else:
                    self.stdout.write(f"   ⚠️  Board error for {case.title}: {e}")
        
        self.stdout.write("")
        return boards

    def _create_board_items(self, users, boards, evidence, suspects):
        """Create board items"""
        self.stdout.write("📝 Creating board items...")
        
        detective = users.get('detective')
        
        for i, board in enumerate(boards):
            case_key = f'case_{i}'
            case_evidence = evidence.get(case_key, [])
            case_suspects = suspects.get(case_key, [])
            
            # Evidence items
            for ev in case_evidence:
                item = BoardItem.objects.create(
                    board=board,
                    item_type='evidence',
                    title=ev.title.replace('[DEMO] ', ''),
                    description=ev.description,
                    related_evidence=ev,
                    added_by=detective,
                )
                self.stdout.write(f"   ✅ Added evidence item: {item.title}")
            
            # Suspect items
            for suspect in case_suspects:
                item = BoardItem.objects.create(
                    board=board,
                    item_type='person',
                    title=f"Suspect: {suspect.user.full_name or suspect.user.username}",
                    description=suspect.notes,
                    related_person=suspect.user,
                    added_by=detective,
                )
                self.stdout.write(f"   ✅ Added suspect item: {item.title}")
            
            # Note items
            notes = [
                ('Investigation Timeline', 'Key dates and events'),
                ('Lead Follow-ups', 'Potential leads to investigate'),
                ('Case Theory', 'Working theory about the crime'),
            ]
            for title, desc in notes:
                BoardItem.objects.create(
                    board=board,
                    item_type='other',
                    title=title,
                    description=desc,
                    added_by=detective,
                )
        
        self.stdout.write("")

    def _create_connections(self, boards):
        """Create connections between board items"""
        self.stdout.write("🔗 Creating board item connections...")
        
        connections_count = 0
        for board in boards:
            items = list(board.items.all())
            
            # Connect first evidence to first person (if both exist)
            evidence_items = [i for i in items if i.item_type == 'evidence']
            person_items = [i for i in items if i.item_type == 'person']
            
            if evidence_items and person_items:
                _, created = BoardItemConnection.objects.get_or_create(
                    board=board,
                    from_item=evidence_items[0],
                    to_item=person_items[0],
                )
                if created:
                    connections_count += 1
        
        self.stdout.write(f"   ✅ Created {connections_count} connections\n")

    def _print_summary(self, users, cases, boards):
        """Print summary and access info"""
        self.stdout.write(self.style.SUCCESS("=" * 60))
        self.stdout.write(self.style.SUCCESS("🎯 BOARD DEMO DATA READY"))
        self.stdout.write(self.style.SUCCESS("=" * 60))
        
        self.stdout.write("\n👥 USER CREDENTIALS:")
        self.stdout.write("-" * 50)
        credentials = [
            ('demo_detective', 'detective123', 'Detective'),
            ('demo_sergeant', 'sergeant123', 'Sergeant'),
            ('demo_captain', 'captain123', 'Captain'),
            ('demo_suspect', 'suspect123', 'Suspect'),
            ('demo_witness', 'witness123', 'Witness'),
        ]
        for username, password, role in credentials:
            self.stdout.write(f"   {role:<12} | {username:<15} | {password}")
        
        self.stdout.write("\n📊 DATA SUMMARY:")
        self.stdout.write("-" * 50)
        self.stdout.write(f"   Cases: {len(cases)}")
        self.stdout.write(f"   Boards: {len(boards)}")
        self.stdout.write(f"   Board Items: {BoardItem.objects.filter(board__in=boards).count() if boards else 0}")
        self.stdout.write(f"   Connections: {BoardItemConnection.objects.filter(board__in=boards).count() if boards else 0}")
        
        self.stdout.write("\n🌐 API ENDPOINTS:")
        self.stdout.write("-" * 50)
        self.stdout.write("   GET  /api/board/              - List boards")
        self.stdout.write("   GET  /api/board/{id}/         - Board detail")
        self.stdout.write("   GET  /api/board/{id}/board-items/ - Board items")
        self.stdout.write("   GET  /api/board/{id}/connections/ - Board connections")
        self.stdout.write("   POST /api/interrogations/{id}/score/ - Score interrogation")
        
        self.stdout.write("\n📌 BOARD IDs:")
        self.stdout.write("-" * 50)
        for board in boards:
            case_title = board.case.title.replace('[DEMO] ', '')
            self.stdout.write(f"   Board #{board.id}: {case_title}")
        
        self.stdout.write("\n" + self.style.SUCCESS("=" * 60))
        self.stdout.write(self.style.SUCCESS("🚀 Demo data ready for frontend testing!"))
        self.stdout.write(self.style.SUCCESS("=" * 60) + "\n")
