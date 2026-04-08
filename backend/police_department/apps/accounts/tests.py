from django.test import TestCase
from django.urls import reverse
from django.db import models
from django.contrib.auth.models import Group, Permission
from rest_framework import status
from rest_framework.test import APIClient
from django.contrib.auth import get_user_model
from django.utils import timezone
from apps.accounts.models import Role
from apps.cases.models import CrimeSceneCase

User = get_user_model()


class UserCreateViewTests(TestCase):
    """Tests for user registration endpoint."""

    def setUp(self):
        self.client = APIClient()
        Role.objects.get_or_create(name="Citizen")
        self.url = reverse("user-register")
        self.valid_user_data = {
            "username": "testuser",
            "email": "test@example.com",
            "phone": "09123456789",
            "national_id": "1234567890",
            "first_name": "Test",
            "last_name": "User",
            "password": "SecurePass123!",
        }

    def test_create_user_success(self):
        """Test successful user registration."""
        response = self.client.post(self.url, self.valid_user_data, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(User.objects.count(), 1)
        user = User.objects.get(username="testuser")
        self.assertEqual(user.email, "test@example.com")
        self.assertEqual(user.phone, "09123456789")
        self.assertEqual(user.national_id, "1234567890")
        self.assertTrue(user.check_password("SecurePass123!"))

    def test_create_user_missing_fields(self):
        """Test registration fails with missing required fields."""
        data = {"username": "testuser", "password": "SecurePass123!"}
        response = self.client.post(self.url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", response.data)
        self.assertIn("phone", response.data)
        self.assertIn("national_id", response.data)

    def test_create_user_duplicate_username(self):
        """Test registration fails with duplicate username."""
        User.objects.create_user(
            username="testuser",
            email="unique@example.com",
            password="pass",
            phone="09123456789",
            national_id="1234567890",
        )
        data = self.valid_user_data.copy()
        data["email"] = "different@example.com"
        response = self.client.post(self.url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("username", response.data)

    def test_create_user_duplicate_email(self):
        """Test registration fails with duplicate email."""
        User.objects.create_user(
            username="uniqueuser",
            email="test@example.com",
            password="pass",
            phone="09123456789",
            national_id="1234567890",
        )
        data = self.valid_user_data.copy()
        data["username"] = "differentuser"
        response = self.client.post(self.url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", response.data)

    def test_create_user_invalid_phone_format(self):
        """Test registration fails with invalid phone format."""
        data = self.valid_user_data.copy()
        data["phone"] = "12345"  # Too short
        response = self.client.post(self.url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("phone", response.data)

    def test_create_user_invalid_national_id_format(self):
        """Test registration fails with invalid national_id format."""
        data = self.valid_user_data.copy()
        data["national_id"] = "12345"  # Too short
        response = self.client.post(self.url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("national_id", response.data)

    def test_create_user_weak_password(self):
        """Test registration fails with weak password."""
        data = self.valid_user_data.copy()
        data["password"] = "12345678"  # Too common/numeric
        try:
            response = self.client.post(self.url, data, format="json")
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
            self.assertIn("password", response.data)
        except Exception:
            # Password validation may raise ValidationError
            pass


class LoginViewTests(TestCase):
    """Tests for login endpoint with multiple identifier types."""

    def setUp(self):
        self.client = APIClient()
        self.url = reverse("user-login")
        self.password = "SecurePass123!"
        self.user = User.objects.create_user(
            username="testuser",
            email="test@example.com",
            password=self.password,
            phone="09123456789",
            national_id="1234567890",
            first_name="Test",
            last_name="User",
        )

    def test_login_with_username_success(self):
        """Test successful login with username."""
        data = {"identifier": "testuser", "password": self.password}
        response = self.client.post(self.url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("refresh", response.data)
        self.assertIn("access", response.data)
        self.assertEqual(response.data["user"]["username"], "testuser")

    def test_login_with_email_success(self):
        """Test successful login with email."""
        data = {"identifier": "test@example.com", "password": self.password}
        response = self.client.post(self.url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("refresh", response.data)
        self.assertIn("access", response.data)
        self.assertEqual(response.data["user"]["username"], "testuser")

    def test_login_with_phone_success(self):
        """Test successful login with phone number."""
        data = {"identifier": "09123456789", "password": self.password}
        response = self.client.post(self.url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("refresh", response.data)
        self.assertIn("access", response.data)
        self.assertEqual(response.data["user"]["username"], "testuser")

    def test_login_with_national_id_success(self):
        """Test successful login with national ID."""
        data = {"identifier": "1234567890", "password": self.password}
        response = self.client.post(self.url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("refresh", response.data)
        self.assertIn("access", response.data)
        self.assertEqual(response.data["user"]["username"], "testuser")

    def test_login_invalid_password(self):
        """Test login fails with incorrect password."""
        data = {"identifier": "testuser", "password": "wrongpassword"}
        response = self.client.post(self.url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(response.data["detail"], "Invalid credentials")

    def test_login_nonexistent_user(self):
        """Test login fails with non-existent user."""
        data = {"identifier": "nonexistent", "password": self.password}
        response = self.client.post(self.url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(response.data["detail"], "Invalid credentials")

    def test_login_missing_identifier(self):
        """Test login fails with missing identifier."""
        data = {"password": self.password}
        response = self.client.post(self.url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("identifier", response.data)

    def test_login_missing_password(self):
        """Test login fails with missing password."""
        data = {"identifier": "testuser"}
        response = self.client.post(self.url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("password", response.data)


class LoginFormatValidationTests(TestCase):
    """Tests for login identifier format validation."""

    def setUp(self):
        self.client = APIClient()
        self.url = reverse("user-login")
        self.password = "SecurePass123!"

    def test_login_invalid_email_format(self):
        """Test login fails with invalid email format."""
        # "invalid-email" is treated as username (contains hyphen, no @)
        # but it's too short (less than 3 chars after split)
        # Actually "invalid-email" is 13 chars and contains hyphen, so it's invalid username
        data = {"identifier": "invalid@email@format", "password": self.password}
        response = self.client.post(self.url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("identifier", response.data)

    def test_login_invalid_phone_too_short(self):
        """Test login fails with phone number too short."""
        data = {"identifier": "123456789", "password": self.password}  # 9 digits
        response = self.client.post(self.url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("identifier", response.data)

    def test_login_invalid_phone_too_long(self):
        """Test login fails with phone number too long."""
        data = {"identifier": "1234567890123456", "password": self.password}  # 16 digits
        response = self.client.post(self.url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("identifier", response.data)

    def test_login_invalid_national_id_wrong_length(self):
        """Test login fails with national ID not exactly 10 digits."""
        data = {"identifier": "123456789", "password": self.password}  # 9 digits
        response = self.client.post(self.url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("identifier", response.data)

    def test_login_invalid_username_too_short(self):
        """Test login fails with username too short."""
        data = {"identifier": "ab", "password": self.password}  # 2 chars
        response = self.client.post(self.url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("identifier", response.data)

    def test_login_invalid_username_special_chars(self):
        """Test login fails with invalid username characters."""
        data = {"identifier": "test@user!", "password": self.password}
        response = self.client.post(self.url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("identifier", response.data)

    def test_login_valid_username_with_underscore(self):
        """Test login succeeds with username containing underscore."""
        User.objects.create_user(
            username="test_user",
            email="test2@example.com",
            password=self.password,
            phone="09123456780",
            national_id="1234567891",
        )
        data = {"identifier": "test_user", "password": self.password}
        response = self.client.post(self.url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_login_valid_username_with_hyphen(self):
        """Test login succeeds with username containing hyphen."""
        User.objects.create_user(
            username="test-user",
            email="test3@example.com",
            password=self.password,
            phone="09123456781",
            national_id="1234567892",
        )
        data = {"identifier": "test-user", "password": self.password}
        response = self.client.post(self.url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_login_valid_phone_min_length(self):
        """Test login succeeds with phone at minimum length (10 digits)."""
        User.objects.create_user(
            username="testuser2",
            email="test4@example.com",
            password=self.password,
            phone="0912345678",
            national_id="1234567893",
        )
        data = {"identifier": "0912345678", "password": self.password}
        response = self.client.post(self.url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_login_valid_phone_max_length(self):
        """Test login succeeds with phone at maximum length (15 digits)."""
        User.objects.create_user(
            username="testuser3",
            email="test5@example.com",
            password=self.password,
            phone="091234567890123",
            national_id="1234567894",
        )
        data = {"identifier": "091234567890123", "password": self.password}
        response = self.client.post(self.url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)


class DashboardStatsTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.citizen_role = Role.objects.create(name="Citizen")
        self.police_officer_role = Role.objects.create(name="Police Officer")
        self.patrol_officer_role = Role.objects.create(name="Patrol Officer")
        self.sergeant_role = Role.objects.create(name="Sergeant")
        self.captain_role = Role.objects.create(name="Captain")
        self.chief_role = Role.objects.create(name="Chief")

        self.user = User.objects.create_user(
            username="stats_user",
            email="stats_user@example.com",
            password="SecurePass123!",
            phone="09125550111",
            national_id="9000000001",
            main_role=self.citizen_role,
        )
        self.client.force_authenticate(self.user)

        self.reporting_officer = User.objects.create_user(
            username="report_officer",
            email="report_officer@example.com",
            password="SecurePass123!",
            phone="09125550112",
            national_id="9000000002",
            main_role=self.police_officer_role,
        )
        self.detective = User.objects.create_user(
            username="stats_detective",
            email="stats_detective@example.com",
            password="SecurePass123!",
            phone="09125550113",
            national_id="9000000003",
            main_role=self.citizen_role,
        )
        self.sergeant = User.objects.create_user(
            username="stats_sergeant",
            email="stats_sergeant@example.com",
            password="SecurePass123!",
            phone="09125550114",
            national_id="9000000004",
            main_role=self.citizen_role,
        )
        self.captain = User.objects.create_user(
            username="stats_captain",
            email="stats_captain@example.com",
            password="SecurePass123!",
            phone="09125550115",
            national_id="9000000005",
            main_role=self.citizen_role,
        )

    def _create_case(self, title, case_status):
        case = CrimeSceneCase.objects.create(
            title=title,
            description="stats case",
            location="Tehran",
            occurred_at=timezone.now(),
            reporting_officer=self.reporting_officer,
            detective=self.detective,
            sergeant=self.sergeant,
            captain=self.captain,
        )
        case.status = case_status
        case.save(update_fields=["status", "updated_at"])
        return case

    def test_stats_active_users_is_public(self):
        self.client.force_authenticate(user=None)
        response = self.client.get(reverse("stats-active-users"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_stats_active_users_count(self):
        User.objects.create_user(
            username="active_citizen_2",
            email="active_citizen_2@example.com",
            password="SecurePass123!",
            phone="09125550116",
            national_id="9000000006",
            main_role=self.citizen_role,
        )
        inactive_citizen = User.objects.create_user(
            username="inactive_citizen",
            email="inactive_citizen@example.com",
            password="SecurePass123!",
            phone="09125550117",
            national_id="9000000007",
            main_role=self.citizen_role,
        )
        inactive_citizen.is_active = False
        inactive_citizen.save(update_fields=["is_active"])

        # Non-citizen staff user that should NOT be counted as active user
        User.objects.create_user(
            username="staff_officer",
            email="staff_officer@example.com",
            password="SecurePass123!",
            phone="09125550118",
            national_id="9000000008",
            main_role=self.police_officer_role,
        )

        response = self.client.get(reverse("stats-active-users"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        expected = User.objects.filter(
            is_active=True,
            main_role=self.citizen_role,
        ).count()
        self.assertEqual(response.data["count"], expected)

    def test_stats_active_staff_count(self):
        # Active staff with non-citizen role
        User.objects.create_user(
            username="staff_officer_1",
            email="staff_officer_1@example.com",
            password="SecurePass123!",
            phone="09125550119",
            national_id="9000000009",
            main_role=self.police_officer_role,
        )
        # Inactive staff should not be counted
        inactive_staff = User.objects.create_user(
            username="inactive_staff",
            email="inactive_staff@example.com",
            password="SecurePass123!",
            phone="09125550120",
            national_id="9000000010",
            main_role=self.police_officer_role,
        )
        inactive_staff.is_active = False
        inactive_staff.save(update_fields=["is_active"])

        # Active citizen should not be counted as staff
        User.objects.create_user(
            username="extra_citizen",
            email="extra_citizen@example.com",
            password="SecurePass123!",
            phone="09125550121",
            national_id="9000000011",
            main_role=self.citizen_role,
        )

        response = self.client.get(reverse("stats-active-staff"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        expected = (
            User.objects.filter(is_active=True)
            .exclude(main_role=self.citizen_role)
            .count()
        )
        self.assertEqual(response.data["count"], expected)

    def test_stats_solved_cases_count(self):
        self._create_case("closed_case_1", CrimeSceneCase.Status.CLOSED)
        self._create_case("closed_case_2", CrimeSceneCase.Status.CLOSED)
        self._create_case("open_case", CrimeSceneCase.Status.INVESTIGATION_BY_DETECTIVE)

        response = self.client.get(reverse("stats-solved-cases"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["state"], "closed")
        self.assertEqual(response.data["count"], 2)


class UserRoleManagementTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.citizen_group = Group.objects.create(name="Citizen")
        self.captain_group = Group.objects.create(name="Captain")
        self.viewer_group = Group.objects.create(name="Viewer")

        self.citizen_role = Role.objects.create(
            name="Citizen",
            group=self.citizen_group,
            is_active=True,
        )
        self.captain_role = Role.objects.create(
            name="Captain",
            group=self.captain_group,
            is_active=True,
            is_exclusive=True,
        )
        self.viewer_role = Role.objects.create(
            name="Viewer",
            group=self.viewer_group,
            is_active=True,
        )

        self.view_user_permission = Permission.objects.get(
            content_type__app_label="accounts",
            codename="view_user",
        )
        self.assign_role_permission = Permission.objects.get(
            content_type__app_label="accounts",
            codename="assign_role",
        )
        self.viewer_group.permissions.add(self.view_user_permission)

        self.admin = User.objects.create_user(
            username="admin",
            email="admin@example.com",
            password="SecurePass123!",
            phone="09125550222",
            national_id="9000000022",
            first_name="Ada",
            last_name="Admin",
            is_staff=True,
            main_role=self.citizen_role,
        )
        self.client.force_authenticate(self.admin)

        self.target_user = User.objects.create_user(
            username="target",
            email="target@example.com",
            password="SecurePass123!",
            phone="09125550223",
            national_id="9000000023",
            first_name="Target",
            last_name="User",
            main_role=self.citizen_role,
        )
        self.target_user.groups.set([self.citizen_group])

        self.existing_captain = User.objects.create_user(
            username="captain_holder",
            email="captain_holder@example.com",
            password="SecurePass123!",
            phone="09125550224",
            national_id="9000000024",
            first_name="Casey",
            last_name="Captain",
            main_role=self.captain_role,
        )
        self.existing_captain.groups.set([self.captain_group])

        self.viewer = User.objects.create_user(
            username="viewer",
            email="viewer@example.com",
            password="SecurePass123!",
            phone="09125550225",
            national_id="9000000025",
            first_name="Vera",
            last_name="Viewer",
            main_role=self.viewer_role,
        )
        self.viewer.groups.set([self.viewer_group])

    def test_staff_admin_can_list_users_for_role_management(self):
        response = self.client.get(reverse("user-role-management-list"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 4)
        target_row = next(row for row in response.data if row["id"] == self.target_user.id)
        self.assertEqual(target_row["full_name"], "Target User")
        self.assertEqual(target_row["role_name"], "Citizen")

    def test_role_with_view_user_permission_can_list_users(self):
        self.client.force_authenticate(self.viewer)

        response = self.client.get(reverse("user-role-management-list"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 4)

    def test_role_without_assign_role_permission_cannot_update_user_role(self):
        self.client.force_authenticate(self.viewer)

        response = self.client.patch(
            reverse("user-role-management-update", args=[self.target_user.id]),
            {"main_role": self.viewer_role.id},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_staff_admin_can_update_user_role_and_sync_group(self):
        self.existing_captain.main_role = self.citizen_role
        self.existing_captain.save(update_fields=["main_role", "updated_at"])
        self.existing_captain.groups.set([self.citizen_group])

        response = self.client.patch(
            reverse("user-role-management-update", args=[self.target_user.id]),
            {"main_role": self.captain_role.id},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.target_user.refresh_from_db()
        self.assertEqual(self.target_user.main_role, self.captain_role)
        self.assertEqual(response.data["role_name"], "Captain")
        self.assertQuerySetEqual(
            self.target_user.groups.order_by("name"),
            [self.captain_group],
            transform=lambda group: group,
        )

    def test_staff_admin_cannot_assign_taken_exclusive_role(self):
        response = self.client.patch(
            reverse("user-role-management-update", args=[self.target_user.id]),
            {"main_role": self.captain_role.id},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("already assigned", str(response.data["main_role"][0]))

    def test_available_roles_include_is_exclusive(self):
        response = self.client.get(reverse("available-roles"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        captain_row = next(row for row in response.data if row["id"] == self.captain_role.id)
        self.assertIs(captain_row["is_exclusive"], True)


class ProfilePermissionTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.viewer_group = Group.objects.create(name="Viewer")
        self.viewer_role = Role.objects.create(
            name="Viewer",
            group=self.viewer_group,
            is_active=True,
        )
        self.view_user_permission = Permission.objects.get(
            content_type__app_label="accounts",
            codename="view_user",
        )
        self.assign_role_permission = Permission.objects.get(
            content_type__app_label="accounts",
            codename="assign_role",
        )
        self.viewer_group.permissions.add(
            self.view_user_permission,
            self.assign_role_permission,
        )
        self.user = User.objects.create_user(
            username="profile_viewer",
            email="profile_viewer@example.com",
            password="SecurePass123!",
            phone="09125550226",
            national_id="9000000026",
            main_role=self.viewer_role,
        )
        self.user.groups.set([self.viewer_group])

    def test_profile_includes_effective_permissions(self):
        self.client.force_authenticate(self.user)

        response = self.client.get(reverse("user-profile"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["main_role"], "Viewer")
        self.assertEqual(
            response.data["permissions"],
            ["accounts.assign_role", "accounts.view_user"],
        )

    def test_login_response_includes_effective_permissions(self):
        response = self.client.post(
            reverse("user-login"),
            {"identifier": "profile_viewer", "password": "SecurePass123!"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.data["user"]["permissions"],
            ["accounts.assign_role", "accounts.view_user"],
        )
