import io
from PIL import Image

from django.urls import reverse
from django.utils import timezone
from django.core.files.uploadedfile import SimpleUploadedFile
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from rest_framework.test import APITestCase
from django.core.management import call_command
from rest_framework.test import APIClient

from apps.evidence.models import Biological, EvidenceType
from apps.cases.models import CrimeSceneCase
from apps.accounts.models import Role

User = get_user_model()


class BiologicalFileTests(APITestCase):
    def setUp(self):
        self.client = APIClient()
        call_command('bootstrap_roles')
        captain_role = Role.objects.get(name='Captain')
        police_officer_role = Role.objects.get(name='Police Officer')

        self.user = User.objects.create_user(
            username="testuser",
            email="testuser@example.com",
            password="testpass123",
            phone="09123456789",
            national_id="1234567890",
            main_role= captain_role,
        )

        self.police_officer = User.objects.create_user(
            username='police_officer',
            email='officer@test.com',
            password='test123',
            phone='09222222222',
            national_id='2222222222',
            main_role=police_officer_role
        )

        self.client.force_authenticate(self.user)

        self.case = CrimeSceneCase.objects.create(
            title="Test case",
            location="Aachen",
            occurred_at=timezone.now(),
            captain=self.user,
            reporting_officer=self.police_officer,
        )

    def _make_test_png(self):
        buf = io.BytesIO()
        img = Image.new("RGB", (64, 64))
        img.save(buf, format="PNG")
        buf.seek(0)
        return SimpleUploadedFile("test.png", buf.read(), content_type="image/png")

    def test_biological_photo_upload_and_url(self):
        Biological.objects.create(
            case=self.case,
            title="Bio evidence",
            description="",
            evidence_type=EvidenceType.BIOLOGICAL,
            sample_type=Biological.SampleType.BLOOD,  # if required by your model
            photos=self._make_test_png(),
            recorded_by=self.user,
        )

        url = reverse("evidence:evidence-list", kwargs={"case_id": self.case.id})
        res = self.client.get(url)

        self.assertEqual(res.status_code, 200)
        self.assertGreaterEqual(len(res.data), 1)

        details = res.data[0]["details"]
        self.assertIsNotNone(details["photos"])
        self.assertTrue(details["photos"].startswith("http"))