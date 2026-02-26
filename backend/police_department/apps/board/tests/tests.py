from django.test import TestCase
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from django.utils import timezone

from apps.cases.models import CrimeSceneCase, ComplaintCase
from apps.board.models import Board, BoardItem, BoardItemConnection
from apps.accounts.models import Role
from apps.complaints.models import Complaint

User = get_user_model()


class BoardModelTests(TestCase):
    """Tests for the Board model."""

    def setUp(self):
        self.detective_group = Group.objects.create(name='detective')
        self.detective_role = Role.objects.create(name="detective", group=self.detective_group)

        self.user = User.objects.create_user(
            username='testdetective',
            password='testpass',
            email="detective@example.com",
            first_name="Test",
            last_name="Detective",
            national_id="1234567890",
            phone="09123456789",
        )
        self.user.is_detective = True
        self.user.save()

        self.case = CrimeSceneCase.objects.create(
            title="Test Crime Scene",
            description="A test crime scene case",
            location="Test Location",
            occurred_at=timezone.now(),
            detective=self.user,
            reporting_officer=self.user,
        )

    def test_board_creation_with_factory_method(self):
        """Test board creation using the factory method."""
        board = Board.create_for_case(self.case)
        
        self.assertEqual(board.case, self.case)
        self.assertEqual(board.title, f"{self.case.title} Investigation Board")
        self.assertEqual(board.detective, self.user)
        self.assertTrue(board.is_active)

    def test_board_creation_without_detective_raises_error(self):
        """Test that creating a board without a detective raises ValidationError."""
        case_no_detective = CrimeSceneCase.objects.create(
            title="Case Without Detective",
            description="No detective assigned",
            location="Test Location",
            occurred_at=timezone.now(),
            reporting_officer=self.user,
        )
        
        with self.assertRaises(ValidationError):
            Board.create_for_case(case_no_detective)

    def test_board_creation_duplicate_raises_error(self):
        """Test that creating a duplicate board for the same case raises ValidationError."""
        Board.create_for_case(self.case)
        
        with self.assertRaises(ValidationError):
            Board.create_for_case(self.case)

    def test_board_str_representation(self):
        """Test the string representation of Board."""
        board = Board.create_for_case(self.case)
        expected_str = f"Board: {board.title} - Detective: {self.user.username}"
        self.assertEqual(str(board), expected_str)

    def test_detective_property(self):
        """Test the detective property returns the case's detective."""
        board = Board.create_for_case(self.case)
        self.assertEqual(board.detective, self.user)


class BoardItemModelTests(TestCase):
    """Tests for the BoardItem model."""

    def setUp(self):
        self.user = User.objects.create_user(
            username='testdetective',
            password='testpass',
            email="detective@example.com",
            first_name="Test",
            last_name="Detective",
            national_id="1234567890",
            phone="09123456789",
        )
        
        self.case = CrimeSceneCase.objects.create(
            title="Test Crime Scene",
            description="A test crime scene case",
            location="Test Location",
            occurred_at=timezone.now(),
            detective=self.user,
            reporting_officer=self.user,
        )
        
        self.board = Board.create_for_case(self.case)

    def test_board_item_creation(self):
        """Test creating a board item with valid data."""
        item = BoardItem.objects.create(
            board=self.board,
            item_type='evidence',
            title="Test Evidence Item",
            description="Test description",
        )
        
        self.assertEqual(item.board, self.board)
        self.assertEqual(item.item_type, 'evidence')
        self.assertEqual(item.title, "Test Evidence Item")

    def test_board_item_other_type_requires_description(self):
        """Test that 'other' item type requires a description."""
        item = BoardItem(
            board=self.board,
            item_type='other',
            title="Other Item",
            description="",
        )
        
        with self.assertRaises(ValidationError):
            item.save()

    def test_board_item_other_type_with_description(self):
        """Test that 'other' item type with description saves successfully."""
        item = BoardItem.objects.create(
            board=self.board,
            item_type='other',
            title="Other Item",
            description="Some description",
        )
        
        self.assertEqual(item.item_type, 'other')
        self.assertEqual(item.description, "Some description")

    def test_board_item_str_representation(self):
        """Test the string representation of BoardItem."""
        item = BoardItem.objects.create(
            board=self.board,
            item_type='person',
            title="Person of Interest",
        )
        
        expected_str = f"Person of Interest (person) - {self.board.title}"
        self.assertEqual(str(item), expected_str)

    def test_board_item_valid_item_types(self):
        """Test all valid item types can be created."""
        for item_type in ['evidence', 'person', 'location', 'other']:
            item = BoardItem.objects.create(
                board=self.board,
                item_type=item_type,
                title=f"Test {item_type}",
                description="Test" if item_type == 'other' else "",
            )
            self.assertEqual(item.item_type, item_type)


class BoardItemConnectionModelTests(TestCase):
    """Tests for the BoardItemConnection model."""

    def setUp(self):
        self.user = User.objects.create_user(
            username='testdetective',
            password='testpass',
            email="detective@example.com",
            national_id="1234567890",
            phone="09123456789",
        )
        
        self.case = CrimeSceneCase.objects.create(
            title="Test Crime Scene",
            description="A test crime scene case",
            location="Test Location",
            occurred_at=timezone.now(),
            detective=self.user,
            reporting_officer=self.user,
        )
        
        self.board = Board.create_for_case(self.case)
        
        self.item1 = BoardItem.objects.create(
            board=self.board,
            item_type='evidence',
            title="Evidence A",
        )
        
        self.item2 = BoardItem.objects.create(
            board=self.board,
            item_type='person',
            title="Person B",
        )

    def test_connection_creation(self):
        """Test creating a connection between two board items."""
        connection = BoardItemConnection.objects.create(
            board=self.board,
            from_item=self.item1,
            to_item=self.item2,
        )
        
        self.assertEqual(connection.board, self.board)
        self.assertEqual(connection.from_item, self.item1)
        self.assertEqual(connection.to_item, self.item2)

    def test_self_connection_raises_error(self):
        """Test that connecting an item to itself raises ValidationError."""
        connection = BoardItemConnection(
            board=self.board,
            from_item=self.item1,
            to_item=self.item1,
        )
        
        with self.assertRaises(ValidationError):
            connection.clean()

    def test_cross_board_connection_raises_error(self):
        """Test that connecting items from different boards raises ValidationError."""
        other_board = Board.create_for_case(
            CrimeSceneCase.objects.create(
                title="Other Case",
                description="Another case",
                location="Other Location",
                occurred_at=timezone.now(),
                detective=self.user,
                reporting_officer=self.user,
            )
        )
        
        other_item = BoardItem.objects.create(
            board=other_board,
            item_type='evidence',
            title="Other Evidence",
        )
        
        connection = BoardItemConnection(
            board=self.board,
            from_item=self.item1,
            to_item=other_item,
        )
        
        with self.assertRaises(ValidationError):
            connection.clean()

    def test_connection_str_representation(self):
        """Test the string representation of BoardItemConnection."""
        connection = BoardItemConnection.objects.create(
            board=self.board,
            from_item=self.item1,
            to_item=self.item2,
        )
        
        expected_str = f"Evidence A → Person B"
        self.assertIn("Evidence A", str(connection))
        self.assertIn("Person B", str(connection))

    def test_duplicate_connection_prevented(self):
        """Test that duplicate connections between same items are prevented."""
        BoardItemConnection.objects.create(
            board=self.board,
            from_item=self.item1,
            to_item=self.item2,
        )
        
        with self.assertRaises(Exception):  # IntegrityError from unique_together
            BoardItemConnection.objects.create(
                board=self.board,
                from_item=self.item1,
                to_item=self.item2,
            )


class BoardSignalTests(TestCase):
    """Tests for board creation signals."""

    def setUp(self):
        self.detective_group = Group.objects.create(name='detective')
        self.detective_role = Role.objects.create(name="detective", group=self.detective_group)

        self.user = User.objects.create_user(
            username='testdetective',
            password='testpass',
            email="detective@example.com",
            first_name="Test",
            last_name="Detective",
            national_id="1234567890",
            phone="09123456789",
        )
        self.user.is_detective = True
        self.user.save()

    def _make_complaint(self, status=Complaint.Status.UNDER_OFFICER_REVIEW):
        return Complaint.objects.create(
            submitter=self.user,
            text="Test complaint",
            location="Test location",
            occurred_at=timezone.now(),
            status=status,
        )

    def test_board_created_when_detective_assigned_to_complaint_case(self):
        """Test that a Board is created when detective is assigned to a ComplaintCase."""
        complaint = self._make_complaint(status=Complaint.Status.UNDER_OFFICER_REVIEW)
        complaint.transition_to(Complaint.Status.CASE_CREATED)
        
        case = ComplaintCase.objects.get(complaint=complaint)
        
        # Assign detective after case creation
        case.detective = self.user
        case.save()
        
        # Check that a board was created
        self.assertTrue(Board.objects.filter(case=case).exists())
        board = Board.objects.get(case=case)
        self.assertEqual(board.detective, self.user)

    def test_board_created_when_detective_assigned_to_crime_scene_case(self):
        """Test that a Board is created when detective is assigned to a CrimeSceneCase."""
        # Create case without detective
        case = CrimeSceneCase.objects.create(
            title="Crime Scene Without Detective",
            description="No detective initially",
            location="Test Location",
            occurred_at=timezone.now(),
            reporting_officer=self.user,
        )
        
        # Verify no board exists yet
        self.assertFalse(Board.objects.filter(case=case).exists())
        
        # Assign detective
        case.detective = self.user
        case.save()
        
        # Check that a board was created
        self.assertTrue(Board.objects.filter(case=case).exists())
        board = Board.objects.get(case=case)
        self.assertEqual(board.detective, self.user)

    def test_board_not_created_without_detective(self):
        """Test that no board is created when case has no detective."""
        case = CrimeSceneCase.objects.create(
            title="Case Without Detective",
            description="No detective",
            location="Test Location",
            occurred_at=timezone.now(),
            reporting_officer=self.user,
        )
        
        self.assertFalse(Board.objects.filter(case=case).exists())


class BoardSerializerTests(TestCase):
    """Tests for Board serializers."""

    def setUp(self):
        self.user = User.objects.create_user(
            username='testdetective',
            password='testpass',
            email="detective@example.com",
            first_name="Test",
            last_name="Detective",
            national_id="1234567890",
            phone="09123456789",
        )
        
        self.case = CrimeSceneCase.objects.create(
            title="Test Crime Scene",
            description="A test crime scene case",
            location="Test Location",
            occurred_at=timezone.now(),
            detective=self.user,
            reporting_officer=self.user,
        )
        
        self.board = Board.create_for_case(self.case)

    def test_board_serializer_includes_detective_info(self):
        """Test that BoardSerializer includes detective information."""
        from apps.board.serializers import BoardSerializer
        
        serializer = BoardSerializer(self.board)
        data = serializer.data
        
        self.assertIn('detective', data)
        self.assertEqual(data['detective']['id'], self.user.id)
        self.assertEqual(data['detective']['username'], self.user.username)
        self.assertEqual(data['detective']['first_name'], self.user.first_name)
        self.assertEqual(data['detective']['last_name'], self.user.last_name)

    def test_board_serializer_includes_items(self):
        """Test that BoardSerializer includes board items."""
        from apps.board.serializers import BoardSerializer
        
        BoardItem.objects.create(
            board=self.board,
            item_type='evidence',
            title="Evidence Item",
        )
        
        serializer = BoardSerializer(self.board)
        data = serializer.data
        
        self.assertIn('items', data)
        self.assertEqual(len(data['items']), 1)
        self.assertEqual(data['items'][0]['title'], "Evidence Item")

    def test_board_serializer_includes_connections(self):
        """Test that BoardSerializer includes board item connections."""
        from apps.board.serializers import BoardSerializer
        
        item1 = BoardItem.objects.create(
            board=self.board,
            item_type='evidence',
            title="Evidence A",
        )
        item2 = BoardItem.objects.create(
            board=self.board,
            item_type='person',
            title="Person B",
        )
        BoardItemConnection.objects.create(
            board=self.board,
            from_item=item1,
            to_item=item2,
        )
        
        serializer = BoardSerializer(self.board)
        data = serializer.data
        
        self.assertIn('connections', data)
        self.assertEqual(len(data['connections']), 1)
