"""
Tests for evidence creation API endpoints.
"""
import uuid
from django.urls import reverse
from django.utils import timezone
from django.core.files.uploadedfile import SimpleUploadedFile
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from rest_framework.test import APITestCase
from rest_framework import status

from apps.evidence.models import (
    Evidence,
    Biological,
    Testimony,
    Vehicle,
    Identification,
    OtherEvidence,
    EvidenceType,
)
from apps.cases.models import CrimeSceneCase

User = get_user_model()


class EvidenceCreationTests(APITestCase):
    """Test cases for evidence creation endpoint."""

    def setUp(self):
        # Create test user with submit permission
        unique_id = uuid.uuid4().hex[:6]
        self.user = User.objects.create_user(
            username=f"tu_{unique_id}",
            email=f"tu_{unique_id}@ex.com",
            password="testpass123",
            phone=f"0912345601",
            national_id=f"1234567890",
        )

        # Grant submit_evidence permission
        perm = Permission.objects.get_by_natural_key("submit_evidence", "evidence", "evidence")
        self.user.user_permissions.add(perm)

        # Grant review_evidence permission for listing
        review_perm = Permission.objects.get_by_natural_key("review_evidence", "evidence", "evidence")
        self.user.user_permissions.add(review_perm)

        self.client.force_authenticate(self.user)

        # Create test case
        self.case = CrimeSceneCase.objects.create(
            title="Test case",
            location="Aachen",
            occurred_at=timezone.now(),
            captain=self.user,
            reporting_officer=self.user,
        )

        self.url = reverse("evidence:create-evidence")
        print(self.url)

    def _create_user(self, prefix):
        """Helper to create a unique user."""
        unique_id = uuid.uuid4().hex[:6]
        return User.objects.create_user(
            username=f"{prefix}_{unique_id}",
            email=f"{prefix}_{unique_id}@ex.com",
            password="testpass123",
            phone=f"0912345602",
            national_id=f"9876543210",
        )

    # def test_create_biological_evidence(self):
    #     """Test creating biological evidence with required fields."""
    #     data = {
    #         "evidence_type": "biological",
    #         "case": self.case.id,
    #         "title": "Blood sample from crime scene",
    #         "description": "Found near the entrance",
    #         "sample_type": "blood",
    #     }

    #     response = self.client.post(self.url, data, format="json")

    #     self.assertEqual(response.status_code, status.HTTP_201_CREATED)
    #     self.assertEqual(response.data["title"], data["title"])
    #     self.assertEqual(response.data["evidence_type"], "biological")
    #     self.assertEqual(response.data["case_id"], self.case.id)
    #     self.assertEqual(response.data["details"]["sample_type"], "blood")
    #     # dna_result is empty string by default
    #     self.assertEqual(response.data["details"]["dna_result"], "")

    #     # Verify database
    #     self.assertTrue(Biological.objects.filter(pk=response.data["id"]).exists())

    # def test_create_biological_evidence_with_files(self):
    #     """Test creating biological evidence with photo and lab report."""
    #     # Create test files
    #     photo = SimpleUploadedFile(
    #         "test_photo.jpg",
    #         b"file_content",
    #         content_type="image/jpeg"
    #     )
    #     lab_report = SimpleUploadedFile(
    #         "lab_report.pdf",
    #         b"file_content",
    #         content_type="application/pdf"
    #     )

    #     data = {
    #         "evidence_type": "biological",
    #         "case": self.case.id,
    #         "title": "DNA sample",
    #         "description": "Hair sample for DNA analysis",
    #         "sample_type": "hair",
    #         "photos": photo,
    #         "lab_report": lab_report,
    #     }

    #     response = self.client.post(self.url, data, format="multipart")

    #     # Note: might fail if attachments table doesn't exist yet
    #     if response.status_code == status.HTTP_201_CREATED:
    #         self.assertIsNotNone(response.data["details"]["photos"])
    #         self.assertIsNotNone(response.data["details"]["lab_report"])

    # def test_create_biological_evidence_missing_sample_type(self):
    #     """Test that biological evidence requires sample_type."""
    #     data = {
    #         "evidence_type": "biological",
    #         "case": self.case.id,
    #         "title": "Missing sample type",
    #         "description": "This should fail",
    #     }

    #     response = self.client.post(self.url, data, format="json")

    #     self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    #     self.assertIn("sample_type", response.data)

    # def test_create_testimony_evidence(self):
    #     """Test creating testimony evidence."""
    #     witness = self._create_user("w")

    #     data = {
    #         "evidence_type": "testimony",
    #         "case": self.case.id,
    #         "title": "Witness statement",
    #         "description": "Eyewitness account of the incident",
    #         "witness_id": witness.id,
    #         "transcript": "The suspect was wearing a red jacket and blue jeans.",
    #     }

    #     response = self.client.post(self.url, data, format="json")

    #     self.assertEqual(response.status_code, status.HTTP_201_CREATED)
    #     self.assertEqual(response.data["details"]["witness"], witness.id)
    #     self.assertEqual(
    #         response.data["details"]["transcript"],
    #         data["transcript"]
    #     )

    #     # Verify database
    #     testimony = Testimony.objects.get(pk=response.data["id"])
    #     self.assertEqual(testimony.witness, witness)

    # def test_create_testimony_evidence_minimal(self):
    #     """Test creating testimony with only transcript (minimal valid)."""
    #     data = {
    #         "evidence_type": "testimony",
    #         "case": self.case.id,
    #         "title": "Brief statement",
    #         "description": "",
    #         "transcript": "I saw something suspicious.",
    #     }

    #     response = self.client.post(self.url, data, format="json")

    #     self.assertEqual(response.status_code, status.HTTP_201_CREATED)
    #     self.assertEqual(response.data["details"]["transcript"], data["transcript"])

    # def test_create_testimony_evidence_no_content(self):
    #     """Test that testimony requires at least one content field."""
    #     data = {
    #         "evidence_type": "testimony",
    #         "case": self.case.id,
    #         "title": "Empty testimony",
    #         "description": "",
    #     }

    #     response = self.client.post(self.url, data, format="json")

    #     self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    #     self.assertIn("non_field_errors", response.data)

    # def test_create_vehicle_evidence(self):
    #     """Test creating vehicle evidence."""
    #     data = {
    #         "evidence_type": "vehicle",
    #         "case": self.case.id,
    #         "title": "Suspect vehicle",
    #         "description": "Black Toyota Camry seen near crime scene",
    #         "number": "ABC-1234",
    #         "is_license": True,
    #         "model": "Toyota Camry",
    #         "color": "Black",
    #     }

    #     response = self.client.post(self.url, data, format="json")

    #     self.assertEqual(response.status_code, status.HTTP_201_CREATED)
    #     self.assertEqual(response.data["details"]["number"], data["number"])
    #     self.assertEqual(response.data["details"]["model"], data["model"])
    #     self.assertEqual(response.data["details"]["color"], data["color"])
    #     self.assertTrue(response.data["details"]["is_license"])

    #     # Verify database
    #     vehicle = Vehicle.objects.get(pk=response.data["id"])
    #     self.assertEqual(vehicle.number, data["number"])

    # def test_create_vehicle_evidence_missing_number(self):
    #     """Test that vehicle evidence requires number."""
    #     data = {
    #         "evidence_type": "vehicle",
    #         "case": self.case.id,
    #         "title": "Vehicle without number",
    #         "description": "This should fail",
    #         "model": "Toyota",
    #         "color": "Red",
    #     }

    #     response = self.client.post(self.url, data, format="json")

    #     self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    #     self.assertIn("number", response.data)

    # def test_create_identification_evidence(self):
    #     """Test creating identification evidence."""
    #     owner = self._create_user("o")

    #     data = {
    #         "evidence_type": "identification",
    #         "case": self.case.id,
    #         "title": "Found national ID",
    #         "description": "National ID card found at scene",
    #         "owner_id": owner.id,
    #         "document_type": "national_id",
    #         "key_values": {
    #             "name": "John Doe",
    #             "id_number": "123456789",
    #             "expiry": "2030-01-01",
    #         },
    #     }

    #     response = self.client.post(self.url, data, format="json")

    #     self.assertEqual(response.status_code, status.HTTP_201_CREATED)
    #     self.assertEqual(response.data["details"]["owner"], owner.id)
    #     self.assertEqual(response.data["details"]["document_type"], "national_id")
    #     self.assertEqual(
    #         response.data["details"]["key_values"]["name"],
    #         "John Doe"
    #     )

    #     # Verify database
    #     identification = Identification.objects.get(pk=response.data["id"])
    #     self.assertEqual(identification.owner, owner)

    # def test_create_identification_evidence_missing_document_type(self):
    #     """Test that identification evidence requires document_type."""
    #     data = {
    #         "evidence_type": "identification",
    #         "case": self.case.id,
    #         "title": "ID without type",
    #         "description": "This should fail",
    #         "key_values": {"name": "Test"},
    #     }

    #     response = self.client.post(self.url, data, format="json")

    #     self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    #     self.assertIn("document_type", response.data)

    # def test_create_other_evidence(self):
    #     """Test creating other/miscellaneous evidence."""
    #     data = {
    #         "evidence_type": "other",
    #         "case": self.case.id,
    #         "title": "Miscellaneous item",
    #         "description": "Item that doesn't fit other categories",
    #     }

    #     response = self.client.post(self.url, data, format="json")

    #     self.assertEqual(response.status_code, status.HTTP_201_CREATED)
    #     self.assertEqual(response.data["evidence_type"], "other")
    #     self.assertEqual(response.data["details"], {})

    #     # Verify database
    #     self.assertTrue(OtherEvidence.objects.filter(pk=response.data["id"]).exists())

    # def test_create_evidence_missing_title(self):
    #     """Test that all evidence types require title."""
    #     data = {
    #         "evidence_type": "biological",
    #         "case": self.case.id,
    #         "description": "No title provided",
    #         "sample_type": "blood",
    #     }

    #     response = self.client.post(self.url, data, format="json")

    #     self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    #     self.assertIn("title", response.data)

    # def test_create_evidence_invalid_case(self):
    #     """Test creating evidence with non-existent case."""
    #     data = {
    #         "evidence_type": "biological",
    #         "case": 99999,
    #         "title": "Invalid case",
    #         "description": "This should fail",
    #         "sample_type": "blood",
    #     }

    #     response = self.client.post(self.url, data, format="json")

    #     self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    # def test_create_evidence_invalid_type(self):
    #     """Test creating evidence with invalid evidence_type."""
    #     data = {
    #         "evidence_type": "invalid_type",
    #         "case": self.case.id,
    #         "title": "Invalid type",
    #         "description": "This should fail",
    #     }

    #     response = self.client.post(self.url, data, format="json")

    #     self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    #     self.assertIn("evidence_type", response.data)

    # def test_create_evidence_extra_fields_rejected(self):
    #     """Test that extra fields not allowed for evidence type are rejected."""
    #     data = {
    #         "evidence_type": "biological",
    #         "case": self.case.id,
    #         "title": "Biological with extra fields",
    #         "description": "Testing field validation",
    #         "sample_type": "blood",
    #         "number": "ABC-123",  # vehicle field, not allowed for biological
    #     }

    #     response = self.client.post(self.url, data, format="json")

    #     self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    #     # Should have an error about extra fields
    #     self.assertTrue(
    #         "non_field_errors" in response.data or
    #         any("not allowed" in str(v).lower() for v in response.data.values())
    #     )

    # def test_create_evidence_response_format(self):
    #     """Test the complete response format for created evidence."""
    #     data = {
    #         "evidence_type": "biological",
    #         "case": self.case.id,
    #         "title": "Complete response test",
    #         "description": "Testing full response structure",
    #         "sample_type": "dna",
    #     }

    #     response = self.client.post(self.url, data, format="json")

    #     self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    #     # Check top-level fields
    #     self.assertIn("id", response.data)
    #     self.assertIn("case_id", response.data)
    #     self.assertIn("title", response.data)
    #     self.assertIn("description", response.data)
    #     self.assertIn("evidence_type", response.data)
    #     self.assertIn("recorded_by", response.data)
    #     self.assertIn("created_at", response.data)
    #     self.assertIn("updated_at", response.data)
    #     self.assertIn("details", response.data)
    #     self.assertIn("attachments", response.data)

    #     # Check details structure for biological
    #     details = response.data["details"]
    #     self.assertIn("sample_type", details)
    #     self.assertIn("photos", details)
    #     self.assertIn("lab_report", details)
    #     self.assertIn("dna_result", details)
    #     self.assertIn("database_match", details)
    #     self.assertIn("coroner", details)

    #     # Check attachments is a list
    #     self.assertIsInstance(response.data["attachments"], list)

    # def test_unauthenticated_user_cannot_create(self):
    #     """Test that unauthenticated users cannot create evidence."""
    #     self.client.logout()

    #     data = {
    #         "evidence_type": "biological",
    #         "case": self.case.id,
    #         "title": "Unauthenticated",
    #         "sample_type": "blood",
    #     }

    #     response = self.client.post(self.url, data, format="json")

    #     self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    # def test_user_without_permission_cannot_create(self):
    #     """Test that users without submit_evidence permission cannot create."""
    #     user_no_perm = self._create_user("np")
    #     self.client.force_authenticate(user_no_perm)

    #     data = {
    #         "evidence_type": "biological",
    #         "case": self.case.id,
    #         "title": "No permission",
    #         "sample_type": "blood",
    #     }

    #     response = self.client.post(self.url, data, format="json")

    #     self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
