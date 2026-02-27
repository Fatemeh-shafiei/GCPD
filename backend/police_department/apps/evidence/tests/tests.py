from django.test import TestCase
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from rest_framework.test import APIClient
from django.core.management import call_command

from apps.evidence.models import (
    Evidence,
    EvidenceType,
    Biological,
    Testimony,
    Vehicle,
    Identification,
    OtherEvidence,
    EvidenceAttachment,
)
from apps.cases.models import CrimeSceneCase, ComplaintCase
from apps.accounts.models import Role

User = get_user_model()


class EvidenceModelTests(TestCase):
    """Tests for the Evidence model and its subclasses."""

    def setUp(self):
        """Initial setup for each test - create users with different roles"""
        self.client = APIClient()
        
        # Bootstrap roles
        call_command('bootstrap_roles')

        # Get role instances
        self.coroner_role = Role.objects.get(name='Coroner')
        self.citizen_role = Role.objects.get(name='Citizen')

        self.user = User.objects.create_user(
            username='testuser',
            password='testpass',
            email="test@example.com",
            first_name="Test",
            last_name="User",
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

    def test_biological_evidence_creation(self):
        """Test creating biological evidence."""
        bio = Biological.objects.create(
            case=self.case,
            title="Blood Sample",
            description="Blood found at scene",
            sample_type=Biological.SampleType.BLOOD,
            recorded_by=self.user,
        )
        
        self.assertEqual(bio.evidence_type, EvidenceType.BIOLOGICAL)
        self.assertEqual(bio.sample_type, Biological.SampleType.BLOOD)
        self.assertEqual(str(bio), "Biological: Blood Sample")

    def test_testimony_evidence_creation(self):
        """Test creating testimony evidence."""
        witness = User.objects.create_user(
            username='witness',
            password='testpass',
            email="witness@example.com",
            national_id="0987654321",
            phone="09123456780",
        )
        
        testimony = Testimony.objects.create(
            case=self.case,
            title="Witness Statement",
            description="Eyewitness account",
            witness=witness,
            transcript="The suspect was wearing a red jacket",
            recorded_by=self.user,
        )
        
        self.assertEqual(testimony.evidence_type, EvidenceType.TESTIMONY)
        self.assertEqual(testimony.witness, witness)
        self.assertEqual(str(testimony), "Testimony: Witness Statement")

    def test_vehicle_evidence_creation(self):
        """Test creating vehicle evidence."""
        vehicle = Vehicle.objects.create(
            case=self.case,
            title="Suspect Vehicle",
            description="Black Toyota Camry",
            number="ABC-1234",
            is_license=True,
            model="Toyota Camry",
            color="Black",
            recorded_by=self.user,
        )
        
        self.assertEqual(vehicle.evidence_type, EvidenceType.VEHICLE)
        self.assertEqual(vehicle.number, "ABC-1234")
        self.assertEqual(str(vehicle), "Vehicle: Suspect Vehicle")

    def test_identification_evidence_creation(self):
        """Test creating identification evidence."""
        identification = Identification.objects.create(
            case=self.case,
            title="National ID Card",
            description="ID found at scene",
            document_type=Identification.DocumentType.NATIONAL_ID,
            key_values={"name": "John Doe", "number": "123456"},
            recorded_by=self.user,
        )
        
        self.assertEqual(identification.evidence_type, EvidenceType.IDENTIFICATION)
        self.assertEqual(identification.document_type, Identification.DocumentType.NATIONAL_ID)
        self.assertEqual(str(identification), "Identification: National ID Card")

    def test_other_evidence_creation(self):
        """Test creating other evidence."""
        other = OtherEvidence.objects.create(
            case=self.case,
            title="Misc Item",
            description="Unidentified object",
            recorded_by=self.user,
        )
        
        self.assertEqual(other.evidence_type, EvidenceType.OTHER)
        self.assertEqual(str(other), "Other: Misc Item")

    def test_biological_evidence_assign_coroner(self):
        """Test assigning coroner to biological evidence."""

        coroner = User.objects.create_user(
            username='coroner',
            password='testpass',
            email="coroner@example.com",
            national_id="1111111111",
            phone="09123456781",
            main_role= self.coroner_role
        )
        # Assign coroner permission
        bio = Biological.objects.create(
            case=self.case,
            title="DNA Sample",
            sample_type=Biological.SampleType.DNA,
            recorded_by=self.user,
        )

        bio.assign_coroner(coroner)
        self.assertEqual(bio.coroner, coroner)

    def test_biological_evidence_assign_coroner_no_permission_raises_error(self):
        """Test that assigning coroner without permission raises error."""
        coroner = User.objects.create_user(
            username='coroner',
            password='testpass',
            email="coroner@example.com",
            national_id="1111111111",
            phone="09123456781",
            main_role=self.citizen_role,
        )
        
        bio = Biological.objects.create(
            case=self.case,
            title="DNA Sample",
            sample_type=Biological.SampleType.DNA,
            recorded_by=self.user,
        )
        
        with self.assertRaises(ValidationError):
            bio.assign_coroner(coroner)

    def test_vehicle_evidence_clean_license_required(self):
        """Test that vehicle with is_license=True requires number."""
        vehicle = Vehicle(
            case=self.case,
            title="Suspect Vehicle",
            number="",
            is_license=True,
            recorded_by=self.user,
        )
        
        with self.assertRaises(ValidationError):
            vehicle.clean()


class EvidenceAttachmentModelTests(TestCase):
    """Tests for the EvidenceAttachment model."""

    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass',
            email="test@example.com",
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
        
        self.evidence = Biological.objects.create(
            case=self.case,
            title="Blood Sample",
            sample_type=Biological.SampleType.BLOOD,
            recorded_by=self.user,
        )

    def test_attachment_creation(self):
        """Test creating an evidence attachment."""
        attachment = EvidenceAttachment.objects.create(
            evidence=self.evidence,
            kind=EvidenceAttachment.Kind.IMAGE,
            caption="Crime scene photo",
        )
        
        self.assertEqual(attachment.evidence, self.evidence)
        self.assertEqual(attachment.kind, EvidenceAttachment.Kind.IMAGE)
        self.assertEqual(attachment.caption, "Crime scene photo")

    def test_attachment_default_kind(self):
        """Test that attachment kind defaults to OTHER."""
        attachment = EvidenceAttachment.objects.create(
            evidence=self.evidence,
        )
        
        self.assertEqual(attachment.kind, EvidenceAttachment.Kind.OTHER)

    def test_attachment_str_representation(self):
        """Test the string representation of EvidenceAttachment."""
        attachment = EvidenceAttachment.objects.create(
            evidence=self.evidence,
            kind=EvidenceAttachment.Kind.DOCUMENT,
            caption="Lab Report",
        )
        
        # Default Django representation
        self.assertIn("EvidenceAttachment", str(attachment))


class EvidenceSerializerTests(TestCase):
    """Tests for Evidence serializers."""

    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass',
            email="test@example.com",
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

    def test_evidence_detail_serializer_includes_details(self):
        """Test that EvidenceDetailSerializer includes type-specific details."""
        from apps.evidence.serializers import EvidenceDetailSerializer
        
        bio = Biological.objects.create(
            case=self.case,
            title="Blood Sample",
            sample_type=Biological.SampleType.BLOOD,
            dna_result="Match found",
            recorded_by=self.user,
        )
        
        serializer = EvidenceDetailSerializer(bio, context={'request': None})
        data = serializer.data
        
        self.assertEqual(data['title'], "Blood Sample")
        self.assertEqual(data['evidence_type'], EvidenceType.BIOLOGICAL)
        self.assertIn('details', data)
        self.assertEqual(data['details']['sample_type'], Biological.SampleType.BLOOD)
        self.assertEqual(data['details']['dna_result'], "Match found")

    def test_evidence_detail_serializer_includes_attachments(self):
        """Test that EvidenceDetailSerializer includes attachments."""
        from apps.evidence.serializers import EvidenceDetailSerializer
        
        bio = Biological.objects.create(
            case=self.case,
            title="Blood Sample",
            sample_type=Biological.SampleType.BLOOD,
            recorded_by=self.user,
        )
        
        EvidenceAttachment.objects.create(
            evidence=bio,
            kind=EvidenceAttachment.Kind.IMAGE,
            caption="Photo 1",
        )
        
        serializer = EvidenceDetailSerializer(bio, context={'request': None})
        data = serializer.data
        
        self.assertEqual(len(data['attachments']), 1)
        self.assertEqual(data['attachments'][0]['caption'], "Photo 1")


class EvidenceAttachmentSerializerTests(TestCase):
    """Tests for EvidenceAttachmentSerializer."""

    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass',
            email="test@example.com",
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
        
        self.evidence = Biological.objects.create(
            case=self.case,
            title="Blood Sample",
            sample_type=Biological.SampleType.BLOOD,
            recorded_by=self.user,
        )

    def test_attachment_serializer_includes_file_url(self):
        """Test that EvidenceAttachmentSerializer includes file_url."""
        from apps.evidence.serializers import EvidenceAttachmentSerializer
        
        attachment = EvidenceAttachment.objects.create(
            evidence=self.evidence,
            kind=EvidenceAttachment.Kind.DOCUMENT,
            caption="Lab Report",
        )
        
        serializer = EvidenceAttachmentSerializer(attachment, context={'request': None})
        data = serializer.data
        
        self.assertIn('file_url', data)
        self.assertIn('caption', data)
        self.assertEqual(data['caption'], "Lab Report")


class CoronerSerializerTests(TestCase):
    """Tests for Coroner serializers."""

    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass',
            email="test@example.com",
            national_id="1234567890",
            phone="09123456789",
        )
        
        self.coroner = User.objects.create_user(
            username='coroner',
            password='testpass',
            email="coroner@example.com",
            national_id="1111111111",
            phone="09123456781",
        )
        
        self.case = CrimeSceneCase.objects.create(
            title="Test Crime Scene",
            description="A test crime scene case",
            location="Test Location",
            occurred_at=timezone.now(),
            detective=self.user,
            reporting_officer=self.user,
        )

    def test_coroner_biological_evidence_serializer(self):
        """Test CoronerBiologicalEvidenceSerializer includes case info."""
        from apps.evidence.serializers import CoronerBiologicalEvidenceSerializer
        
        bio = Biological.objects.create(
            case=self.case,
            title="DNA Sample",
            sample_type=Biological.SampleType.DNA,
            coroner=self.coroner,
            coroner_notes="Sample collected properly",
            recorded_by=self.user,
        )
        
        serializer = CoronerBiologicalEvidenceSerializer(bio, context={'request': None})
        data = serializer.data
        
        self.assertEqual(data['case_title'], self.case.title)
        self.assertEqual(data['case_location'], self.case.location)
        self.assertEqual(data['coroner_notes'], "Sample collected properly")
        self.assertEqual(data['sample_type'], Biological.SampleType.DNA)

    def test_coroner_assigned_evidence_serializer(self):
        """Test CoronerAssignedEvidenceSerializer."""
        from apps.evidence.serializers import CoronerAssignedEvidenceSerializer
        
        bio = Biological.objects.create(
            case=self.case,
            title="DNA Sample",
            sample_type=Biological.SampleType.DNA,
            coroner=self.coroner,
            recorded_by=self.user,
        )
        
        serializer = CoronerAssignedEvidenceSerializer(bio, context={'request': None})
        data = serializer.data
        
        self.assertEqual(data['case_title'], self.case.title)
        self.assertEqual(data['sample_type'], Biological.SampleType.DNA)


class EvidencePermissionTests(TestCase):
    """Tests for Evidence permissions."""

    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass',
            email="test@example.com",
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

    def test_evidence_has_correct_permissions_defined(self):
        """Test that Evidence model has correct permissions."""
        from django.contrib.contenttypes.models import ContentType
        
        content_type = ContentType.objects.get_for_model(Evidence)
        permissions = [
            'review_evidence',
            'submit_evidence',
            'authority_view_evidence',
            'edit_delete_evidence',
        ]
        
        for perm_codename in permissions:
            self.assertTrue(
                Permission.objects.filter(
                    content_type=content_type,
                    codename=perm_codename
                ).exists(),
                f"Permission {perm_codename} should exist"
            )

    def test_biological_evidence_has_coroner_permission(self):
        """Test that Biological model has coroner permission."""
        from django.contrib.contenttypes.models import ContentType
        
        content_type = ContentType.objects.get_for_model(Biological)
        
        self.assertTrue(
            Permission.objects.filter(
                content_type=content_type,
                codename='coroner_view_evidence'
            ).exists(),
            "Permission coroner_view_evidence should exist"
        )
