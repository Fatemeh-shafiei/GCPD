from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient
from rest_framework import status
from django.contrib.auth.models import Group, Permission

from ..models import (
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
        edit_delete_evidence_perm = Permission.objects.filter(
            content_type__app_label='evidence',
            codename='edit_delete_evidence'
        ).first()

        # Assign permissions to groups (include edit_delete if it exists)
        captain_perms = [review_evidence_perm, submit_evidence_perm, authority_view_evidence_perm]
        if edit_delete_evidence_perm:
            captain_perms.append(edit_delete_evidence_perm)
        captain_group.permissions.set(captain_perms)
        
        detective_perms = [review_evidence_perm, submit_evidence_perm]
        if edit_delete_evidence_perm:
            detective_perms.append(edit_delete_evidence_perm)
        detective_group.permissions.set(detective_perms)
        
        officer_perms = [review_evidence_perm, submit_evidence_perm]
        if edit_delete_evidence_perm:
            officer_perms.append(edit_delete_evidence_perm)
        officer_group.permissions.set(officer_perms)

    def _get_evidence_list(self, user, case_id):
        """Helper to get evidence list for a case."""
        self.client.force_authenticate(user=user)
        url = reverse('evidence:evidence-list', kwargs={'case_id': case_id})
        return self.client.get(url)

    def _get_evidence_detail(self, user, evidence_id):
        """Helper to get evidence detail by ID."""
        self.client.force_authenticate(user=user)
        url = reverse('evidence:evidence-detail', kwargs={'pk': evidence_id})
        return self.client.get(url)

    def test_evidence_list_requires_authentication(self):
        """Test that unauthenticated users cannot access evidence list."""
        url = reverse('evidence:evidence-list', kwargs={'case_id': self.case.id})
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
        url = reverse('evidence:evidence-list', kwargs={'case_id': self.case.id})
        response = self.client.get(url)

        # Should return 404 since user has no relation to the case
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        print(f"\n=== Unrelated User Access Test ===")
        print(f"Status: {response.status_code} (expected 404)")
        print(f"Response: {response.data}")

    def test_user_can_view_evidence_detail(self):
        """Test that a user related to the case can view evidence detail by ID."""
        response = self._get_evidence_detail(self.captain, self.biological.id)
        
        print(f"\n=== Evidence Detail Test (Captain viewing biological evidence) ===")
        print(f"Status: {response.status_code}")
        print(f"Response Data: {response.data}")
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['id'], self.biological.id)
        self.assertEqual(response.data['evidence_type'], 'biological')
        self.assertEqual(response.data['details']['sample_type'], 'blood')

    def test_unrelated_user_cannot_view_evidence_detail(self):
        """Test that users not related to the case cannot view evidence detail."""
        # Create an unrelated user
        unrelated_user = User.objects.create_user(
            username='unrelated2',
            email='unrelated2@test.com',
            password='testpass123',
            phone='09123456798',
            national_id='1234567898',
        )
        
        # Assign a role with review permission but not authority
        officer_role = Role.objects.get(name='Police Officer')
        unrelated_user.main_role = officer_role
        unrelated_user.save()
        unrelated_user.groups.add(officer_role.group)
        
        # Try to access evidence detail
        response = self._get_evidence_detail(unrelated_user, self.biological.id)
        
        print(f"\n=== Unrelated User Evidence Detail Test ===")
        print(f"Status: {response.status_code} (expected 404)")
        
        # Should return 404
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_chief_can_view_any_evidence_detail(self):
        """Test that Chiefs (authority_view_evidence) can view any evidence."""
        # Create a chief user
        chief_user = User.objects.create_user(
            username='chief',
            email='chief@test.com',
            password='testpass123',
            phone='09123456797',
            national_id='1234567897',
            first_name='Chief',
            last_name='User',
        )
        
        # Create Chief role with authority_view_evidence permission
        chief_group, _ = Group.objects.get_or_create(name='Chief')
        chief_role, _ = Role.objects.get_or_create(name='Chief', defaults={'group': chief_group})
        
        authority_perm = Permission.objects.filter(
            content_type__app_label='evidence',
            codename='authority_view_evidence'
        ).first()
        review_perm = Permission.objects.filter(
            content_type__app_label='evidence',
            codename='review_evidence'
        ).first()
        
        chief_group.permissions.set([authority_perm, review_perm])
        
        chief_user.main_role = chief_role
        chief_user.save()
        chief_user.groups.add(chief_role.group)
        
        # Chief can view evidence even though not related to the case
        response = self._get_evidence_detail(chief_user, self.biological.id)
        
        print(f"\n=== Chief Evidence Detail Test ===")
        print(f"Status: {response.status_code}")
        print(f"Response Data: {response.data}")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['id'], self.biological.id)
        self.assertEqual(response.data['details']['sample_type'], 'blood')

    def test_user_can_update_evidence(self):
        """Test that a user related to the case can update evidence."""
        self.client.force_authenticate(user=self.captain)
        url = reverse('evidence:evidence-detail', kwargs={'pk': self.biological.id})
        
        update_data = {
            'title': 'Updated Blood Sample',
            'description': 'Updated description',
        }
        
        response = self.client.patch(url, update_data, format='json')
        
        print(f"\n=== Update Evidence Test ===")
        print(f"Status: {response.status_code}")
        print(f"Response Data: {response.data}")
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['title'], 'Updated Blood Sample')
        self.assertEqual(response.data['description'], 'Updated description')

    def test_unrelated_user_cannot_update_evidence(self):
        """Test that unrelated users cannot update evidence."""
        unrelated_user = User.objects.create_user(
            username='unrelated3',
            email='unrelated3@test.com',
            password='testpass123',
            phone='09123456796',
            national_id='1234567896',
        )

        # Create a group with only review permission (no edit_delete)
        limited_group, _ = Group.objects.get_or_create(name='Limited User')
        review_perm = Permission.objects.filter(
            content_type__app_label='evidence',
            codename='review_evidence'
        ).first()
        limited_group.permissions.set([review_perm] if review_perm else [])
        
        unrelated_user.groups.add(limited_group)

        self.client.force_authenticate(user=unrelated_user)
        url = reverse('evidence:evidence-detail', kwargs={'pk': self.biological.id})

        update_data = {'title': 'Hacked Title'}
        response = self.client.patch(url, update_data, format='json')

        print(f"\n=== Unrelated User Update Test ===")
        print(f"Status: {response.status_code} (expected 404)")

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_user_can_delete_evidence(self):
        """Test that a user related to the case can delete evidence."""
        self.client.force_authenticate(user=self.captain)
        url = reverse('evidence:evidence-detail', kwargs={'pk': self.other.id})
        
        response = self.client.delete(url)
        
        print(f"\n=== Delete Evidence Test ===")
        print(f"Status: {response.status_code}")
        print(f"Response: {response.data}")
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['message'], 'Evidence deleted successfully.')
        
        # Verify evidence is deleted
        from ..models import OtherEvidence
        self.assertFalse(OtherEvidence.objects.filter(pk=self.other.id).exists())

    def test_unrelated_user_cannot_delete_evidence(self):
        """Test that unrelated users cannot delete evidence."""
        unrelated_user = User.objects.create_user(
            username='unrelated4',
            email='unrelated4@test.com',
            password='testpass123',
            phone='09123456795',
            national_id='1234567895',
        )

        # Create a group with only review permission (no edit_delete)
        limited_group, _ = Group.objects.get_or_create(name='Limited User 2')
        review_perm = Permission.objects.filter(
            content_type__app_label='evidence',
            codename='review_evidence'
        ).first()
        limited_group.permissions.set([review_perm] if review_perm else [])
        
        unrelated_user.groups.add(limited_group)

        self.client.force_authenticate(user=unrelated_user)
        url = reverse('evidence:evidence-detail', kwargs={'pk': self.biological.id})

        response = self.client.delete(url)

        print(f"\n=== Unrelated User Delete Test ===")
        print(f"Status: {response.status_code} (expected 404)")

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_chief_can_update_any_evidence(self):
        """Test that Chiefs can update any evidence."""
        chief_user = User.objects.create_user(
            username='chief2',
            email='chief2@test.com',
            password='testpass123',
            phone='09123456794',
            national_id='1234567894',
        )
        
        chief_group, _ = Group.objects.get_or_create(name='Chief')
        chief_role, _ = Role.objects.get_or_create(name='Chief', defaults={'group': chief_group})
        
        authority_perm = Permission.objects.filter(
            content_type__app_label='evidence',
            codename='authority_view_evidence'
        ).first()
        review_perm = Permission.objects.filter(
            content_type__app_label='evidence',
            codename='review_evidence'
        ).first()
        
        chief_group.permissions.set([authority_perm, review_perm])
        
        chief_user.main_role = chief_role
        chief_user.save()
        chief_user.groups.add(chief_role.group)
        
        self.client.force_authenticate(user=chief_user)
        url = reverse('evidence:evidence-detail', kwargs={'pk': self.biological.id})
        
        update_data = {'title': 'Chief Updated Title'}
        response = self.client.patch(url, update_data, format='json')
        
        print(f"\n=== Chief Update Evidence Test ===")
        print(f"Status: {response.status_code}")
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['title'], 'Chief Updated Title')

    def test_chief_can_delete_any_evidence(self):
        """Test that Chiefs can delete any evidence."""
        chief_user = User.objects.create_user(
            username='chief3',
            email='chief3@test.com',
            password='testpass123',
            phone='09123456793',
            national_id='1234567893',
        )
        
        chief_group, _ = Group.objects.get_or_create(name='Chief')
        chief_role, _ = Role.objects.get_or_create(name='Chief', defaults={'group': chief_group})
        
        authority_perm = Permission.objects.filter(
            content_type__app_label='evidence',
            codename='authority_view_evidence'
        ).first()
        review_perm = Permission.objects.filter(
            content_type__app_label='evidence',
            codename='review_evidence'
        ).first()
        
        chief_group.permissions.set([authority_perm, review_perm])
        
        chief_user.main_role = chief_role
        chief_user.save()
        chief_user.groups.add(chief_role.group)
        
        # Create a new evidence to delete (so we don't affect other tests)
        evidence_to_delete = OtherEvidence.objects.create(
            case=self.case,
            title='To Delete',
            description='Will be deleted by chief',
            files=['test.pdf'],
            recorded_by=self.officer,
        )
        
        self.client.force_authenticate(user=chief_user)
        url = reverse('evidence:evidence-detail', kwargs={'pk': evidence_to_delete.id})

        response = self.client.delete(url)

        print(f"\n=== Chief Delete Evidence Test ===")
        print(f"Status: {response.status_code}")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['message'], 'Evidence deleted successfully.')

    def test_coroner_can_view_assigned_evidence(self):
        """Test that coroner can view their assigned biological evidence."""
        # Create a coroner user
        coroner_user = User.objects.create_user(
            username='coroner_test1',
            email='coroner1@test.com',
            password='testpass123',
            phone='09123456701',
            national_id='1234567801',
            first_name='Coroner',
            last_name='User',
        )

        # Create Coroner role with coroner_view_evidence permission
        coroner_group, _ = Group.objects.get_or_create(name='Coroner')
        coroner_role, _ = Role.objects.get_or_create(name='Coroner', defaults={'group': coroner_group})

        coroner_perm = Permission.objects.filter(
            content_type__app_label='evidence',
            codename='coroner_view_evidence'
        ).first()

        coroner_group.permissions.set([coroner_perm] if coroner_perm else [])

        coroner_user.main_role = coroner_role
        coroner_user.save()
        coroner_user.groups.add(coroner_role.group)

        # Assign the biological evidence to the coroner
        self.biological.coroner = coroner_user
        self.biological.save()

        # Get assigned evidence list
        self.client.force_authenticate(user=coroner_user)
        url = reverse('evidence:coroner-assigned')
        response = self.client.get(url)

        print(f"\n=== Coroner Assigned Evidence List Test ===")
        print(f"Status: {response.status_code}")
        print(f"Response Data: {response.data}")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['id'], self.biological.id)

    def test_coroner_can_update_biological_evidence(self):
        """Test that coroner can update their assigned biological evidence."""
        coroner_user = User.objects.create_user(
            username='coroner_test2',
            email='coroner2@test.com',
            password='testpass123',
            phone='09123456702',
            national_id='1234567802',
        )

        coroner_group, _ = Group.objects.get_or_create(name='Coroner')
        coroner_role, _ = Role.objects.get_or_create(name='Coroner', defaults={'group': coroner_group})

        coroner_perm = Permission.objects.filter(
            content_type__app_label='evidence',
            codename='coroner_view_evidence'
        ).first()

        coroner_group.permissions.set([coroner_perm] if coroner_perm else [])

        coroner_user.main_role = coroner_role
        coroner_user.save()
        coroner_user.groups.add(coroner_role.group)

        # Assign the biological evidence to the coroner
        self.biological.coroner = coroner_user
        self.biological.save()

        # Update evidence
        self.client.force_authenticate(user=coroner_user)
        url = reverse('evidence:coroner-evidence-detail', kwargs={'pk': self.biological.id})

        update_data = {
            'coroner_notes': 'Sample analyzed. DNA matches suspect.',
            'dna_result': 'Positive match',
        }

        response = self.client.patch(url, update_data, format='json')

        print(f"\n=== Coroner Update Evidence Test ===")
        print(f"Status: {response.status_code}")
        print(f"Response Data: {response.data}")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['coroner_notes'], 'Sample analyzed. DNA matches suspect.')

    def test_coroner_cannot_view_unassigned_evidence(self):
        """Test that coroner cannot view biological evidence not assigned to them."""
        coroner_user = User.objects.create_user(
            username='coroner_test3',
            email='coroner3@test.com',
            password='testpass123',
            phone='09123456703',
            national_id='1234567803',
        )

        coroner_group, _ = Group.objects.get_or_create(name='Coroner')
        coroner_role, _ = Role.objects.get_or_create(name='Coroner', defaults={'group': coroner_group})

        coroner_perm = Permission.objects.filter(
            content_type__app_label='evidence',
            codename='coroner_view_evidence'
        ).first()

        coroner_group.permissions.set([coroner_perm] if coroner_perm else [])

        coroner_user.main_role = coroner_role
        coroner_user.save()
        coroner_user.groups.add(coroner_role.group)

        # Don't assign the evidence to this coroner
        self.biological.coroner = self.captain  # Assigned to someone else
        self.biological.save()

        # Try to access evidence detail
        self.client.force_authenticate(user=coroner_user)
        url = reverse('evidence:coroner-evidence-detail', kwargs={'pk': self.biological.id})
        response = self.client.get(url)

        print(f"\n=== Coroner Unassigned Evidence Test ===")
        print(f"Status: {response.status_code} (expected 404)")

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_non_coroner_cannot_access_coroner_endpoints(self):
        """Test that users without coroner permission cannot access coroner endpoints."""
        self.client.force_authenticate(user=self.officer)
        url = reverse('evidence:coroner-assigned')
        response = self.client.get(url)

        print(f"\n=== Non-Coroner Access Test ===")
        print(f"Status: {response.status_code} (expected 403)")

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class EvidenceFileUploadTest(TestCase):
    """Test file and image upload functionality for evidence."""

    def setUp(self):
        self.client = APIClient()
        self._setup_roles()
        
        # Create test user
        self.user = User.objects.create_user(
            username='evidence_uploader',
            email='uploader@test.com',
            password='testpass123',
            phone='09123456700',
            national_id='1234567800',
            first_name='Uploader',
            last_name='Test',
        )
        
        # Assign role with submit permission
        officer_role = Role.objects.get(name='Police Officer')
        self.user.main_role = officer_role
        self.user.save()
        self.user.groups.add(officer_role.group)
        
        # Create a case
        self.case = BaseCase.objects.create(
            title='File Upload Test Case',
            description='Test case for file uploads',
            location='Test Location',
            occurred_at='2024-01-01T10:00:00Z',
            case_type='complaint',
            captain=self.user,
        )
        
        # Create test files
        from django.core.files.uploadedfile import SimpleUploadedFile
        
        # Create a test image (1x1 pixel PNG)
        self.test_image = SimpleUploadedFile(
            "test_image.png",
            b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\x0f\x00\x00\x01\x01\x00\x05\x18\xd8N\x00\x00\x00\x00IEND\xaeB`\x82",
            content_type="image/png"
        )
        
        # Create a test PDF file
        self.test_file = SimpleUploadedFile(
            "test_document.pdf",
            b"%PDF-1.4 test content",
            content_type="application/pdf"
        )

    def _setup_roles(self):
        """Setup roles and permissions."""
        captain_group, _ = Group.objects.get_or_create(name='Captain')
        officer_group, _ = Group.objects.get_or_create(name='Police Officer')
        
        captain_role, _ = Role.objects.get_or_create(name='Captain', defaults={'group': captain_group})
        officer_role, _ = Role.objects.get_or_create(name='Police Officer', defaults={'group': officer_group})
        
        submit_perm = Permission.objects.filter(
            content_type__app_label='evidence',
            codename='submit_evidence'
        ).first()
        
        if submit_perm:
            officer_group.permissions.set([submit_perm])

    def test_biological_evidence_with_file_upload(self):
        """Test creating biological evidence with photo and lab report file uploads."""
        self.client.force_authenticate(user=self.user)
        url = reverse('evidence:create-evidence')
        
        # Create form data with files
        from io import BytesIO
        from PIL import Image
        
        # Create a proper test image
        img = Image.new('RGB', (100, 100), color='red')
        img_io = BytesIO()
        img.save(img_io, format='PNG')
        img_io.seek(0)
        
        test_image = SimpleUploadedFile("blood_sample.png", img_io.read(), content_type="image/png")
        
        response = self.client.post(url, {
            'evidence_type': 'biological',
            'case': self.case.id,
            'title': 'Blood Sample Evidence',
            'description': 'Blood sample from crime scene',
            'sample_type': 'blood',
            'photos': test_image,
            'lab_report': self.test_file,
        }, format='multipart')
        
        print(f"\n=== Biological Evidence File Upload Test ===")
        print(f"Status: {response.status_code}")
        print(f"Response Data: {response.data}")
        
        # Should succeed
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        
        # Verify evidence was created
        evidence_id = response.data['id']
        biological = Biological.objects.get(id=evidence_id)
        
        # Verify files were saved
        self.assertIsNotNone(biological.photos)
        self.assertIsNotNone(biological.lab_report)
        
        # Verify file paths contain expected patterns
        self.assertIn('evidence/images/biological/', biological.photos.name)
        self.assertIn('evidence/biological/', biological.lab_report.name)
        
        # Verify files exist on disk
        import os
        from django.conf import settings
        photos_path = os.path.join(settings.MEDIA_ROOT, biological.photos.name)
        lab_report_path = os.path.join(settings.MEDIA_ROOT, biological.lab_report.name)
        
        self.assertTrue(os.path.exists(photos_path), f"Photos file not found at {photos_path}")
        self.assertTrue(os.path.exists(lab_report_path), f"Lab report file not found at {lab_report_path}")
        
        print(f"\nPhotos saved at: {biological.photos.name}")
        print(f"Lab report saved at: {biological.lab_report.name}")
        print(f"Photos URL: {response.data['details']['photos']}")
        print(f"Lab report URL: {response.data['details']['lab_report']}")
        
        # Verify response contains absolute URLs
        self.assertIsNotNone(response.data['details']['photos'])
        self.assertIsNotNone(response.data['details']['lab_report'])
        self.assertIn('http', response.data['details']['photos'])
        self.assertIn('http', response.data['details']['lab_report'])

    def test_testimony_evidence_with_recording_upload(self):
        """Test creating testimony evidence with audio recording upload."""
        self.client.force_authenticate(user=self.user)
        url = reverse('evidence:create-evidence')
        
        # Create a test audio file (mock MP3)
        audio_file = SimpleUploadedFile(
            "testimony_recording.mp3",
            b"ID3 mock audio content",
            content_type="audio/mpeg"
        )
        
        response = self.client.post(url, {
            'evidence_type': 'testimony',
            'case': self.case.id,
            'title': 'Witness Testimony',
            'description': 'Witness statement recording',
            'witness_id': self.user.id,
            'transcript': 'I witnessed the event',
            'recording': audio_file,
        }, format='multipart')
        
        print(f"\n=== Testimony Evidence File Upload Test ===")
        print(f"Status: {response.status_code}")
        print(f"Response Data: {response.data}")
        
        # Should succeed
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        
        # Verify evidence was created
        evidence_id = response.data['id']
        testimony = Testimony.objects.get(id=evidence_id)
        
        # Verify file was saved
        self.assertIsNotNone(testimony.recording)
        
        # Verify file path contains expected pattern
        self.assertIn('evidence/testimony/', testimony.recording.name)
        
        # Verify file exists on disk
        import os
        from django.conf import settings
        recording_path = os.path.join(settings.MEDIA_ROOT, testimony.recording.name)
        
        self.assertTrue(os.path.exists(recording_path), f"Recording file not found at {recording_path}")
        
        print(f"\nRecording saved at: {testimony.recording.name}")
        print(f"Recording URL: {response.data['details']['recording']}")
        
        # Verify response contains absolute URL
        self.assertIsNotNone(response.data['details']['recording'])
        self.assertIn('http', response.data['details']['recording'])
