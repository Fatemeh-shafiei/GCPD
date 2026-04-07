from django.shortcuts import render
from django.db.models import Q
from .models import Role, User
from .serializer import (
    UserSerializer,
    LoginSerializer,
    RoleSerializer,
    RoleCreateUpdateSerializer,
    RoleMinimalSerializer,
    RolePermissionsSerializer,
    AdminUserRoleSerializer,
    UserRoleAssignmentSerializer,
)
from apps.cases.models import BaseCase
from rest_framework.generics import CreateAPIView, ListAPIView, RetrieveAPIView, RetrieveUpdateDestroyAPIView
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework import status
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError
from django.contrib.auth import authenticate
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiExample
from rest_framework import generics
from apps.accounts.permissions import HasPerm, HasStaffOrPerm

# Create your views here.
@extend_schema(
    tags=["accounts"],
    summary="Create User",
    description="""
    Create a new user
    
    **Important:** 
    - New user role is set to Citizen by default
    """,
    responses={
        201: UserSerializer,
        400: {"type": "object", "properties": {"errors": {"type": "object"}}},
    },
)
class UserCreateView(CreateAPIView):
    queryset = User.objects.all()
    serializer_class = UserSerializer


class LoginView(APIView):
    permission_classes = []

    @extend_schema(
        tags=["accounts"],
        summary="Log in",
        description="Authenticate with username, email, phone, or national ID and return JWT refresh/access tokens plus the user profile.",
        request=LoginSerializer,
        responses={200: UserSerializer},
    )
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        identifier = serializer.validated_data["identifier"]
        password = serializer.validated_data["password"]
        
        # Authenticate using the custom backend (FlexibleAuthBackend)
        user = authenticate(request, identifier=identifier, password=password)
        if not user:
            return Response({"detail": "Invalid credentials"}, status=401)
        
        refresh = RefreshToken.for_user(user)
        return Response({
            "refresh": str(refresh),
            "access": str(refresh.access_token),
            "user": UserSerializer(user).data,
        })


class RefreshTokenView(APIView):
    permission_classes = []

    @extend_schema(
        tags=["accounts"],
        summary="Refresh access token",
        description="Exchange a valid refresh token for a new JWT access token.",
        request={"application/json": {"type": "object", "properties": {"refresh": {"type": "string"}}}},
        responses={200: {"type": "object", "properties": {"access": {"type": "string"}}}},
    )
    def post(self, request):
        refresh_token = request.data.get("refresh")
        if not refresh_token:
            return Response(
                {"detail": "Refresh token is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            refresh = RefreshToken(refresh_token)
            access_token = refresh.access_token
            return Response({"access": str(access_token)})
        except TokenError:
            return Response(
                {"detail": "Invalid or expired refresh token."},
                status=status.HTTP_401_UNAUTHORIZED,
            )


class ProfileView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["accounts"],
        summary="Get my profile",
        description="Return the authenticated user's profile and assigned role information.",
        responses={200: UserSerializer},
    )
    def get(self, request):
        serializer = UserSerializer(request.user)
        return Response(serializer.data)


class ActiveUsersCountView(APIView):
    permission_classes = []

    @extend_schema(
        tags=["accounts"],
        summary="Count active citizen users",
        description="Return the number of active users whose main role is Citizen.",
        responses={200: {"type": "object", "properties": {"count": {"type": "integer"}}}},
    )
    def get(self, request):
        return Response(
            {
                "count": User.objects.filter(
                    is_active=True,
                    main_role__name__iexact="Citizen",
                ).count()
            }
        )


class ActiveStaffCountView(APIView):
    permission_classes = []

    @extend_schema(
        tags=["accounts"],
        summary="Count active staff",
        description="Return the number of active non-citizen users in the system.",
        responses={200: {"type": "object", "properties": {"count": {"type": "integer"}}}},
    )
    def get(self, request):
        officer_roles_filter = (
            Q(main_role__name__icontains="officer")
            | Q(main_role__name__iexact="sergeant")
            | Q(main_role__name__iexact="captain")
            | Q(main_role__name__iexact="chief")
        )
        return Response(
            {
                "count": User.objects.filter(
                    is_active=True,
                )
                .exclude(main_role__name__iexact="Citizen")
                .count()
            }
        )


class SolvedCasesCountView(APIView):
    permission_classes = []

    @extend_schema(
        tags=["accounts"],
        summary="Count solved cases",
        description="Return the number of closed cases in the system.",
        responses={200: {"type": "object", "properties": {"count": {"type": "integer"}, "state": {"type": "string"}}}},
    )
    def get(self, request):
        solved_count = BaseCase.objects.filter(status=BaseCase.Status.CLOSED).count()
        return Response({"count": solved_count, "state": BaseCase.Status.CLOSED})


@extend_schema(
    tags=["accounts"],
    summary="List users for role assignment",
    description="Return system users with their current primary role for the admin role-management panel.",
    responses={200: AdminUserRoleSerializer(many=True)},
)
class UserRoleManagementListView(generics.ListAPIView):
    queryset = User.objects.select_related("main_role").all().order_by("username")
    serializer_class = AdminUserRoleSerializer
    permission_classes = [IsAuthenticated, HasStaffOrPerm("accounts.assign_role")]


@extend_schema(
    tags=["accounts"],
    summary="Update a user's primary role",
    description="Assign or clear a user's primary role for the admin role-management panel.",
    request=UserRoleAssignmentSerializer,
    responses={200: AdminUserRoleSerializer},
)
class UserRoleManagementUpdateView(generics.RetrieveUpdateAPIView):
    queryset = User.objects.select_related("main_role").all()
    permission_classes = [IsAuthenticated, HasStaffOrPerm("accounts.assign_role")]

    def get_serializer_class(self):
        if self.request.method in ("PUT", "PATCH"):
            return UserRoleAssignmentSerializer
        return AdminUserRoleSerializer

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)
        return Response(AdminUserRoleSerializer(instance).data)


# ==================== Role Management Views ====================

@extend_schema(
    tags=["roles"],
    summary="List All Roles",
    description="Retrieve a list of all roles in the system. Requires admin or role management permission.",
    responses={
        200: RoleSerializer(many=True),
        401: {"type": "object", "properties": {"detail": {"type": "string"}}},
        403: {"type": "object", "properties": {"detail": {"type": "string"}}},
    },
    examples=[
        OpenApiExample(
            "Roles List Response",
            response_only=True,
            value=[
                {
                    "id": 1,
                    "name": "Citizen",
                    "description": "Regular citizen user",
                    "group_name": "Citizen",
                    "is_active": True,
                    "is_exclusive": False,
                    "permissions_count": 5,
                    "created_at": "2025-01-01T00:00:00Z",
                    "updated_at": "2025-01-01T00:00:00Z"
                },
                {
                    "id": 2,
                    "name": "Detective",
                    "description": "Police detective",
                    "group_name": "Detective",
                    "is_active": True,
                    "is_exclusive": True,
                    "permissions_count": 15,
                    "created_at": "2025-01-01T00:00:00Z",
                    "updated_at": "2025-01-01T00:00:00Z"
                }
            ]
        )
    ],
)
class RoleListView(generics.ListAPIView):
    """
    List all roles in the system.
    
    Permission: Requires 'accounts.manage_role' permission or admin access.
    """
    queryset = Role.objects.all().order_by('name')
    serializer_class = RoleSerializer
    permission_classes = [IsAuthenticated, HasPerm("accounts.manage_role")]


@extend_schema(
    tags=["roles"],
    summary="Create New Role",
    description="""
    Create a new role with optional permissions.
    
    This endpoint allows dynamic role creation without code changes.
    When a role is created, a corresponding Django Group is automatically created
    and linked to the role for permission management.
    
    **Permissions:**
    - Provide permission codenames in format 'app_label.codename'
    - Example: 'accounts.view_user', 'cases.add_suspect'
    """,
    request=RoleCreateUpdateSerializer,
    responses={
        201: RoleSerializer,
        400: {"type": "object", "properties": {"errors": {"type": "object"}}},
        401: {"type": "object", "properties": {"detail": {"type": "string"}}},
        403: {"type": "object", "properties": {"detail": {"type": "string"}}},
    },
    examples=[
        OpenApiExample(
            "Create Detective Role",
            request_only=True,
            value={
                "name": "Detective",
                "description": "Police detective with investigation permissions",
                "is_active": True,
                "is_exclusive": True,
                "permission_codenames": [
                    "cases.view_case",
                    "cases.add_suspect",
                    "evidence.view_evidence",
                    "board.edit_access_board"
                ]
            }
        ),
        OpenApiExample(
            "Create Role Response",
            response_only=True,
            value={
                "id": 5,
                "name": "Detective",
                "description": "Police detective with investigation permissions",
                "group_name": "Detective",
                "is_active": True,
                "is_exclusive": True,
                "permissions_count": 4,
                "created_at": "2025-02-27T10:00:00Z",
                "updated_at": "2025-02-27T10:00:00Z"
            }
        ),
        OpenApiExample(
            "Error - Duplicate Name",
            response_only=True,
            value={
                "errors": {
                    "name": ["A role with this name already exists."]
                }
            }
        )
    ],
)
class RoleCreateView(generics.CreateAPIView):
    """
    Create a new role dynamically.
    
    Permission: Requires 'accounts.manage_role' permission or admin access.
    """
    serializer_class = RoleCreateUpdateSerializer
    permission_classes = [IsAuthenticated, HasPerm("accounts.manage_role")]


@extend_schema(
    tags=["roles"],
    summary="Get Role Details",
    description="Retrieve details of a specific role by ID.",
    responses={
        200: RoleSerializer,
        404: {"type": "object", "properties": {"detail": {"type": "string"}}},
    },
)
class RoleDetailView(generics.RetrieveAPIView):
    """
    Retrieve details of a specific role.
    
    Permission: Requires 'accounts.manage_role' permission.
    """
    queryset = Role.objects.all()
    serializer_class = RoleSerializer
    permission_classes = [IsAuthenticated, HasPerm("accounts.manage_role")]


@extend_schema(
    tags=["roles"],
    summary="Get Role Permissions",
    description="Retrieve permissions assigned to a specific role (via linked Django Group).",
    responses={200: RolePermissionsSerializer, 404: {"type": "object", "properties": {"detail": {"type": "string"}}}},
)
class RolePermissionsDetailView(generics.RetrieveAPIView):
    """
    Retrieve a single role along with its assigned permissions.

    Permission: Requires 'accounts.manage_role' permission.
    """
    queryset = Role.objects.all()
    serializer_class = RolePermissionsSerializer
    permission_classes = [IsAuthenticated, HasPerm("accounts.manage_role")]


@extend_schema(
    tags=["roles"],
    summary="Update Role",
    description="""
    Update an existing role's details and permissions.
    
    **Note:** Role name changes will update the linked Django Group name.
    Permission changes will replace all existing permissions for the role.
    """,
    request=RoleCreateUpdateSerializer,
    responses={
        200: RoleSerializer,
        400: {"type": "object", "properties": {"errors": {"type": "object"}}},
        404: {"type": "object", "properties": {"detail": {"type": "string"}}},
    },
    examples=[
        OpenApiExample(
            "Update Role Permissions",
            request_only=True,
            value={
                "name": "Detective",
                "description": "Updated description",
                "is_active": True,
                "permission_codenames": [
                    "cases.view_case",
                    "cases.add_suspect",
                    "cases.delete_suspect",
                    "evidence.view_evidence"
                ]
            }
        )
    ],
)
class RoleUpdateView(generics.UpdateAPIView):
    """
    Update a role's details and permissions.
    
    Permission: Requires 'accounts.manage_role' permission.
    """
    queryset = Role.objects.all()
    serializer_class = RoleCreateUpdateSerializer
    permission_classes = [IsAuthenticated, HasPerm("accounts.manage_role")]


@extend_schema(
    tags=["roles"],
    summary="Delete Role",
    description="""
    Delete a role from the system.
    
    **Important:** 
    - Users assigned to this role will have their role set to NULL
    - The linked Django Group will also be deleted
    - This action cannot be undone
    """,
    parameters=[
        OpenApiParameter(
            name='pk',
            type=int,
            location=OpenApiParameter.PATH,
            description="Role ID",
            required=True,
        )
    ],
    responses={
        204: {"description": "Role successfully deleted"},
        404: {"type": "object", "properties": {"detail": {"type": "string"}}},
    },
)
class RoleDeleteView(generics.DestroyAPIView):
    """
    Delete a role from the system.
    
    Permission: Requires 'accounts.manage_role' permission.
    """
    queryset = Role.objects.all()
    serializer_class = RoleSerializer
    permission_classes = [IsAuthenticated, HasPerm("accounts.manage_role")]
    
    def perform_destroy(self, instance):
        # Set users with this role to have no role
        User.objects.filter(main_role=instance).update(main_role=None)
        instance.delete()


@extend_schema(
    tags=["roles"],
    summary="List Available Permissions",
    description="List all available permissions in the system that can be assigned to roles.",
    responses={
        200: {
            "type": "object",
            "properties": {
                "permissions": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "codename": {"type": "string"},
                            "name": {"type": "string"},
                            "app_label": {"type": "string"}
                        }
                    }
                }
            }
        }
    },
)
class AvailablePermissionsView(APIView):
    """
    List all available permissions for role assignment.
    
    Permission: Requires 'accounts.manage_role' permission.
    """
    permission_classes = [IsAuthenticated, HasPerm("accounts.manage_role")]
    
    def get(self, request):
        from django.contrib.auth.models import Permission
        
        permissions = Permission.objects.all().select_related('content_type')
        
        data = [
            {
                "codename": f"{perm.content_type.app_label}.{perm.codename}",
                "name": perm.name,
                "app_label": perm.content_type.app_label,
            }
            for perm in permissions
        ]
        
        return Response({"permissions": data})


@extend_schema(
    tags=["roles"],
    summary="Get Available Roles",
    description="Get list of active roles for user assignment (public endpoint).",
    responses={
        200: RoleMinimalSerializer(many=True),
    },
)
class AvailableRolesView(generics.ListAPIView):
    """
    List all active roles available for assignment.
    
    This is a public endpoint that returns only active roles
    with minimal information (id, name).
    """
    serializer_class = RoleMinimalSerializer
    permission_classes = []
    
    def get_queryset(self):
        return Role.objects.filter(is_active=True).order_by('name')


@extend_schema(
    tags=["roles"],
    summary="List Roles with Permissions",
    description="List all roles together with the permissions assigned to each role (via linked Django Group).",
    responses={200: RolePermissionsSerializer(many=True)},
)
class RolePermissionsListView(generics.ListAPIView):
    """
    Return all roles and their assigned permissions.
    Permission: Requires 'accounts.manage_role' or admin access.
    """
    queryset = Role.objects.all().order_by('name')
    serializer_class = RolePermissionsSerializer
    permission_classes = [IsAuthenticated, HasPerm("accounts.manage_role")]
