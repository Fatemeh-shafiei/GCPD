from rest_framework import serializers
from .models import User, Role
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
import re
from django.db import transaction

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True)
    main_role = serializers.SerializerMethodField()
    permissions = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id", "username", "email", "phone", "national_id",
            "first_name", "last_name", "main_role", "permissions",
            "password", "is_active", "is_staff",
            "created_at", "updated_at",
        ]
        read_only_fields = [
            "id",
            "created_at",
            "updated_at",
            "main_role",
            "is_active",
            "is_staff",
        ]

    def get_main_role(self, obj):
        return obj.main_role.name if obj.main_role else None

    def get_permissions(self, obj):
        return sorted(obj.get_all_permissions())

    @transaction.atomic
    def create(self, validated_data):
        password = validated_data.pop("password")

        # 1) pick a default role (MUST exist in DB)
        default_role = Role.objects.filter(name="Citizen").first()
        if not default_role:
            raise serializers.ValidationError("Default role 'Citizen' is not configured.")
        # 2) create user with that role
        user = User.objects.create(main_role=default_role, **validated_data)

        validate_password(password, user=user)
        user.set_password(password)
        user.save()

        # 3) (optional but important for permissions) sync django group membership
        # if default_role has a linked Group:
        if getattr(default_role, "group", None):
            user.groups.set([default_role.group])
        else:
            user.groups.clear()

        return user
    
    def validate_phone(self, value):
        if not re.match(r'^\d{10,15}$', value):
            raise serializers.ValidationError("Invalid phone number")
        return value

    def validate_national_id(self, value):
        if not re.match(r'^\d{10}$', value):
            raise serializers.ValidationError("Invalid national ID")
        return value


class LoginSerializer(serializers.Serializer):
    """Login with username, email, phone, or national_id."""

    identifier = serializers.CharField(required=True, help_text="Username, email, phone, or national_id")
    password = serializers.CharField(required=True, write_only=True)

    def validate_identifier(self, value):
        """Validate identifier format."""
        import re

        # Check for email (contains @)
        if '@' in value:
            email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
            if not re.match(email_pattern, value):
                raise serializers.ValidationError("Invalid email format.")
            return value

        # Check for numeric identifiers (phone or national_id)
        if value.isdigit():
            if len(value) < 10:
                raise serializers.ValidationError(
                    "Identifier too short. Phone: 10-15 digits, National ID: 10 digits."
                )
            if len(value) > 15:
                raise serializers.ValidationError(
                    "Identifier too long. Phone: 10-15 digits, National ID: 10 digits."
                )
            # 10-15 digits: valid for phone (10-15) or national_id (10)
            return value

        # Check for username (alphanumeric, underscores, hyphens, 3-64 chars)
        username_pattern = r'^[a-zA-Z0-9_-]{3,64}$'
        if re.match(username_pattern, value):
            return value

        raise serializers.ValidationError(
            "Invalid identifier format. Must be a valid username, email, phone (10-15 digits), or national ID (10 digits)."
        )




# class RoleSerializer(serializers.ModelSerializer):


class UserPublicSerializer(serializers.ModelSerializer):
    role_name = serializers.CharField(source='main_role.name', read_only=True)
    class Meta:
        model = User
        fields = [
            'id',
            'username',
            'first_name',
            'last_name',
            'national_id',
            'main_role',
            'role_name'
        ]
        read_only_fields = fields


class AdminUserRoleSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(read_only=True)
    role_name = serializers.CharField(source="main_role.name", read_only=True)

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "first_name",
            "last_name",
            "full_name",
            "email",
            "phone",
            "national_id",
            "is_active",
            "is_staff",
            "main_role",
            "role_name",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class UserRoleAssignmentSerializer(serializers.ModelSerializer):
    main_role = serializers.PrimaryKeyRelatedField(
        queryset=Role.objects.all(),
        allow_null=True,
        required=True,
    )

    class Meta:
        model = User
        fields = ["main_role"]

    def validate_main_role(self, value):
        if value is None:
            return value

        if not value.is_active:
            raise serializers.ValidationError("Only active roles can be assigned.")

        if value.is_exclusive:
            user = self.instance
            if user and value.users.exclude(pk=user.pk).exists():
                raise serializers.ValidationError(
                    "This exclusive role is already assigned to another user."
                )

        return value

    def update(self, instance, validated_data):
        next_role = validated_data["main_role"]
        instance.main_role = next_role
        instance.save(update_fields=["main_role", "updated_at"])

        if next_role and getattr(next_role, "group", None):
            instance.groups.set([next_role.group])
        else:
            instance.groups.clear()

        return instance


class RoleSerializer(serializers.ModelSerializer):
    """
    Serializer for Role CRUD operations.
    Allows creating, updating, and deleting roles dynamically.
    """
    group_name = serializers.CharField(source='group.name', read_only=True)
    permissions_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Role
        fields = [
            'id', 'name', 'description', 'group', 'group_name',
            'is_active', 'is_exclusive', 'permissions_count',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'group', 'group_name', 'created_at', 'updated_at', 'permissions_count']
    
    def get_permissions_count(self, obj):
        if obj.group:
            return obj.group.permissions.count()
        return 0
    
    def validate_name(self, value):
        """Ensure role name is unique and valid."""
        if not value.strip():
            raise serializers.ValidationError("Role name cannot be empty.")
        
        # Check for existing role with same name (case-insensitive)
        if Role.objects.filter(name__iexact=value).exclude(pk=self.instance.pk if self.instance else None).exists():
            raise serializers.ValidationError("A role with this name already exists.")
        
        return value


class RoleCreateUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating and updating roles with permission assignment.
    """
    permission_codenames = serializers.ListField(
        child=serializers.CharField(),
        required=False,
        write_only=True,
        help_text="List of permission codenames (e.g., 'accounts.view_user')"
    )
    
    class Meta:
        model = Role
        fields = [
            'id', 'name', 'description', 'is_active', 'is_exclusive',
            'permission_codenames', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def validate_permission_codenames(self, value):
        """Validate permission codenames exist."""
        from django.contrib.auth.models import Permission
        
        valid_perms = []
        for codename in value:
            try:
                app_label, codename_only = codename.split('.')
                perm = Permission.objects.filter(
                    content_type__app_label=app_label,
                    codename=codename_only
                ).first()
                if perm:
                    valid_perms.append(perm)
                else:
                    raise serializers.ValidationError(f"Permission '{codename}' does not exist.")
            except ValueError:
                raise serializers.ValidationError(f"Invalid permission format: '{codename}'. Use 'app_label.codename'")
        
        return valid_perms
    
    def create(self, validated_data):
        permissions = validated_data.pop('permission_codenames', [])
        
        # Create Django Group for the role
        from django.contrib.auth.models import Group
        group = Group.objects.create(name=validated_data['name'])
        
        # Assign permissions to group
        if permissions:
            group.permissions.set(permissions)
        
        # Create Role linked to the group
        role = Role.objects.create(group=group, **validated_data)
        
        return role
    
    def update(self, instance, validated_data):
        permissions = validated_data.pop('permission_codenames', None)
        
        # Update role fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        
        # Update group permissions if provided
        if permissions is not None and instance.group:
            instance.group.permissions.set(permissions)
        
        instance.save()
        return instance


class RoleMinimalSerializer(serializers.ModelSerializer):
    """Minimal role serializer for user display."""
    class Meta:
        model = Role
        fields = ['id', 'name', 'is_active', 'is_exclusive']
        read_only_fields = fields


class RolePermissionsSerializer(serializers.ModelSerializer):
    """Read-only serializer returning a role and its assigned permissions.

    Returns permissions coming from the linked Django Group as a list of
    objects with fields: codename (app_label.codename), name, app_label.
    """
    permissions = serializers.SerializerMethodField()
    group_name = serializers.CharField(source='group.name', read_only=True)

    class Meta:
        model = Role
        fields = [
            'id', 'name', 'description', 'group_name', 'is_active', 'is_exclusive', 'permissions'
        ]
        read_only_fields = fields

    def get_permissions(self, obj):
        group = getattr(obj, 'group', None)
        if not group:
            return []

        perms = group.permissions.select_related('content_type').all()
        return [
            {
                'codename': f"{p.content_type.app_label}.{p.codename}",
                'name': p.name,
                'app_label': p.content_type.app_label,
            }
            for p in perms
        ]
