from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework import status
from django.contrib.auth.models import Group, Permission

from .models import (
    Evidence,
    EvidenceType,
    Biological,
    Testimony,
    Vehicle,
    Identification,
    OtherEvidence,
)
from apps.cases.models import BaseCase
from apps.accounts.models import Role

User = get_user_model()


class EvidenceDetailSerializerTest(TestCase):
    """Test the EvidenceDetailSerializer and EvidenceListByCaseView endpoint."""

    def setUp(self):
        self.client = APIClient()

        # Create roles and permissions for test users
        self._setup_roles()

        # Create users with different roles
        self.captain = User.objects.create_user(
            username='captain',
            email='captain@test.com',
            password='testpass123',
            phone='09123456789',
            national_id='1234567890',
            first_name='Captain',
            last_name='Test',
        )

        self.detective = User.objects.create_user(
            username='detective',
            email='detective@test.com',
            password='testpass123',
            phone='09123456780',
            national_id='1234567891',
            first_name='Detective',
            last_name='Test',
        )

        self.officer = User.objects.create_user(
            username='officer',
            email='officer@test.com',
            password='testpass123',
            phone='09123456781',
            national_id='1234567892',
            first_name='Officer',
            last_name='Test',
        )

        # Assign roles to users (to get permissions)
        captain_role = Role.objects.get(name='Captain')
        detective_role = Role.objects.get(name='Detective')
        officer_role = Role.objects.get(name='Police Officer')

        self.captain.main_role = captain_role
        self.captain.save()
        self.captain.groups.add(captain_role.group)

        self.detective.main_role = detective_role
        self.detective.save()
        self.detective.groups.add(detective_role.group)

        self.officer.main_role = officer_role
        self.officer.save()
        self.officer.groups.add(officer_role.group)

        # Create a case
        self.case = BaseCase.objects.create(
            title='Test Case',
            description='Test case for evidence',
            location='Test Location',
            occurred_at='2024-01-01T10:00:00Z',
            case_type='complaint',
            captain=self.captain,
            detective=self.detective,
            police_officer=self.officer,
        )

        # Create different types of evidence
        self.biological = Biological.objects.create(
            case=self.case,
            title='Blood Sample',
            description='Blood sample from crime scene',
            sample_type='blood',
            images=['image1.jpg', 'image2.jpg'],
            dna_result='DNA Match Found',
            recorded_by=self.officer,
        )

        self.testimony = Testimony.objects.create(
            case=self.case,
            title='Witness Testimony',
            description='Witness statement',
            witness=self.captain,
            transcript='I saw the suspect at the scene',
            media_files=['audio1.mp3'],
            recorded_by=self.officer,
        )

        self.vehicle = Vehicle.objects.create(
            case=self.case,
            title='Suspect Vehicle',
            description='Black sedan seen near crime scene',
            number='ABC123',
            is_license=True,
            model='Toyota Camry',
            color='Black',
            images=['vehicle1.jpg'],
            recorded_by=self.officer,
        )

        self.identification = Identification.objects.create(
            case=self.case,
            title='National ID',
            description='ID found at scene',
            document_type='national_id',
            key_values={'id_number': '9876543210', 'name': 'John Doe'},
            recorded_by=self.officer,
        )

        self.other = OtherEvidence.objects.create(
            case=self.case,
            title='Other Evidence',
            description='Miscellaneous items',
            files=['document1.pdf', 'photo1.jpg'],
            recorded_by=self.officer,
        )

    def _setup_roles(self):
        """Create roles and assign permissions for testing."""
        # Create groups
        captain_group, _ = Group.objects.get_or_create(name='Captain')
        detective_group, _ = Group.objects.get_or_create(name='Detective')
        officer_group, _ = Group.objects.get_or_create(name='Police Officer')

        # Create roles
        captain_role, _ = Role.objects.get_or_create(name='Captain', defaults={'group': captain_group})
        detective_role, _ = Role.objects.get_or_create(name='Detective', defaults={'group': detective_group})
        officer_role, _ = Role.objects.get_or_create(name='Police Officer', defaults={'group': officer_group})

        # Get permissions (use .first() to handle duplicates in test DB)
        review_evidence_perm = Permission.objects.filter(
            content_type__app_label='evidence',
            codename='review_evidence'
        ).first()
        submit_evidence_perm = Permission.objects.filter(
            content_type__app_label='evidence',
            codename='submit_evidence'
        ).first()
        authority_view_evidence_perm = Permission.objects.filter(
            content_type__app_label='evidence',
            codename='authority_view_evidence'
        ).first()

        # Assign permissions to groups
        captain_group.permissions.set([review_evidence_perm, submit_evidence_perm, authority_view_evidence_perm])
        detective_group.permissions.set([review_evidence_perm, submit_evidence_perm])
        officer_group.permissions.set([review_evidence_perm, submit_evidence_perm])

    def _get_evidence_list(self, user, case_id):
        """Helper to get evidence list for a case."""
        self.client.force_authenticate(user=user)
        url = reverse('evidence:evidence view', kwargs={'case_id': case_id})
        return self.client.get(url)

    def test_evidence_list_requires_authentication(self):
        """Test that unauthenticated users cannot access evidence list."""
        url = reverse('evidence:evidence view', kwargs={'case_id': self.case.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_captain_can_view_evidence_list(self):
        """Test that captain can view all evidence in their case."""
        response = self._get_evidence_list(self.captain, self.case.id)
        print(f"\n=== Captain Response Status: {response.status_code} ===")
        print(f"=== Captain Response Data: {response.data} ===")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 5)
        print("\n=== Captain View Evidence List ===")
        print(f"Count: {len(response.data)}")
        for item in response.data:
            print(f"\n--- Evidence ID: {item['id']} ---")
            print(f"Title: {item['title']}")
            print(f"Type: {item['evidence_type']}")
            print(f"Details: {item['details']}")

    def test_detective_can_view_evidence_list(self):
        """Test that detective can view all evidence in their case."""
        response = self._get_evidence_list(self.detective, self.case.id)
        print(f"\n=== Detective Response Status: {response.status_code} ===")
        print(f"=== Detective Response Data: {response.data} ===")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 5)
        print("\n=== Detective View Evidence List ===")
        print(f"Count: {len(response.data)}")
        for item in response.data:
            print(f"\n--- Evidence ID: {item['id']} ---")
            print(f"Title: {item['title']}")
            print(f"Type: {item['evidence_type']}")
            print(f"Details: {item['details']}")

    def test_officer_can_view_evidence_list(self):
        """Test that officer can view all evidence in their case."""
        response = self._get_evidence_list(self.officer, self.case.id)
        print(f"\n=== Officer Response Status: {response.status_code} ===")
        print(f"=== Officer Response Data: {response.data} ===")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 5)
        print("\n=== Officer View Evidence List ===")
        print(f"Count: {len(response.data)}")
        for item in response.data:
            print(f"\n--- Evidence ID: {item['id']} ---")
            print(f"Title: {item['title']}")
            print(f"Type: {item['evidence_type']}")
            print(f"Details: {item['details']}")

    def test_biological_evidence_details(self):
        """Test that biological evidence returns correct details."""
        response = self._get_evidence_list(self.captain, self.case.id)
        print(f"\n=== Biological Test Response: {response.data} ===")
        biological_data = next(
            item for item in response.data 
            if item['id'] == self.biological.id
        )
        
        print("\n=== Biological Evidence Details ===")
        print(f"ID: {biological_data['id']}")
        print(f"Title: {biological_data['title']}")
        print(f"Type: {biological_data['evidence_type']}")
        print(f"Details: {biological_data['details']}")
        
        self.assertEqual(biological_data['evidence_type'], 'biological')
        self.assertEqual(biological_data['details']['sample_type'], 'blood')
        self.assertEqual(biological_data['details']['images'], ['image1.jpg', 'image2.jpg'])
        self.assertEqual(biological_data['details']['dna_result'], 'DNA Match Found')
        # database_match and coroner should be null
        self.assertIsNone(biological_data['details']['database_match'])
        self.assertIsNone(biological_data['details']['coroner'])

    def test_testimony_evidence_details(self):
        """Test that testimony evidence returns correct details."""
        response = self._get_evidence_list(self.captain, self.case.id)
        print(f"\n=== Testimony Test Response: {response.data} ===")
        testimony_data = next(
            item for item in response.data 
            if item['id'] == self.testimony.id
        )
        
        print("\n=== Testimony Evidence Details ===")
        print(f"ID: {testimony_data['id']}")
        print(f"Title: {testimony_data['title']}")
        print(f"Type: {testimony_data['evidence_type']}")
        print(f"Details: {testimony_data['details']}")
        
        self.assertEqual(testimony_data['evidence_type'], 'testimony')
        self.assertEqual(testimony_data['details']['witness'], self.captain.id)
        self.assertEqual(testimony_data['details']['transcript'], 'I saw the suspect at the scene')
        self.assertEqual(testimony_data['details']['media_files'], ['audio1.mp3'])

    def test_vehicle_evidence_details(self):
        """Test that vehicle evidence returns correct details."""
        response = self._get_evidence_list(self.captain, self.case.id)
        print(f"\n=== Vehicle Test Response: {response.data} ===")
        vehicle_data = next(
            item for item in response.data 
            if item['id'] == self.vehicle.id
        )
        
        print("\n=== Vehicle Evidence Details ===")
        print(f"ID: {vehicle_data['id']}")
        print(f"Title: {vehicle_data['title']}")
        print(f"Type: {vehicle_data['evidence_type']}")
        print(f"Details: {vehicle_data['details']}")
        
        self.assertEqual(vehicle_data['evidence_type'], 'vehicle')
        self.assertEqual(vehicle_data['details']['number'], 'ABC123')
        self.assertTrue(vehicle_data['details']['is_license'])
        self.assertEqual(vehicle_data['details']['model'], 'Toyota Camry')
        self.assertEqual(vehicle_data['details']['color'], 'Black')
        self.assertEqual(vehicle_data['details']['images'], ['vehicle1.jpg'])

    def test_identification_evidence_details(self):
        """Test that identification evidence returns correct details."""
        response = self._get_evidence_list(self.captain, self.case.id)
        print(f"\n=== Identification Test Response: {response.data} ===")
        id_data = next(
            item for item in response.data 
            if item['id'] == self.identification.id
        )
        
        print("\n=== Identification Evidence Details ===")
        print(f"ID: {id_data['id']}")
        print(f"Title: {id_data['title']}")
        print(f"Type: {id_data['evidence_type']}")
        print(f"Details: {id_data['details']}")
        
        self.assertEqual(id_data['evidence_type'], 'identification')
        self.assertEqual(id_data['details']['document_type'], 'national_id')
        self.assertEqual(id_data['details']['key_values'], {'id_number': '9876543210', 'name': 'John Doe'})
        self.assertIsNone(id_data['details']['owner'])

    def test_other_evidence_details(self):
        """Test that other evidence returns correct details."""
        response = self._get_evidence_list(self.captain, self.case.id)
        print(f"\n=== Other Test Response: {response.data} ===")
        other_data = next(
            item for item in response.data 
            if item['id'] == self.other.id
        )
        
        print("\n=== Other Evidence Details ===")
        print(f"ID: {other_data['id']}")
        print(f"Title: {other_data['title']}")
        print(f"Type: {other_data['evidence_type']}")
        print(f"Details: {other_data['details']}")
        
        self.assertEqual(other_data['evidence_type'], 'other')
        self.assertEqual(other_data['details']['files'], ['document1.pdf', 'photo1.jpg'])

    def test_common_fields_present(self):
        """Test that all common fields are present in response."""
        response = self._get_evidence_list(self.captain, self.case.id)
        
        required_fields = ['id', 'case_id', 'title', 'description', 'evidence_type', 
                          'recorded_by', 'created_at', 'updated_at', 'details']
        
        for item in response.data:
            print(f"\n=== Checking fields for Evidence ID: {item['id']} ===")
            for field in required_fields:
                self.assertIn(field, item, f"Field '{field}' missing from evidence {item['id']}")
                print(f"✓ {field}: present")

    def test_user_cannot_access_unrelated_case(self):
        """Test that users cannot access evidence from cases they're not related to."""
        # Create a user with no relation to the case
        unrelated_user = User.objects.create_user(
            username='unrelated',
            email='unrelated@test.com',
            password='testpass123',
            phone='09123456799',
            national_id='1234567899',
            first_name='Unrelated',
            last_name='User',
        )
        
        # Assign a role with review permission
        officer_role = Role.objects.get(name='Police Officer')
        unrelated_user.main_role = officer_role
        unrelated_user.save()
        unrelated_user.groups.add(officer_role.group)
        
        # Try to access the case evidence
        self.client.force_authenticate(user=unrelated_user)
        url = reverse('evidence:evidence view', kwargs={'case_id': self.case.id})
        response = self.client.get(url)
        
        # Should return 404 since user has no relation to the case
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        print(f"\n=== Unrelated User Access Test ===")
        print(f"Status: {response.status_code} (expected 404)")
        print(f"Response: {response.data}")
