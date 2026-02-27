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

    class Meta:
        model = User
        fields = [
            "id", "username", "email", "phone", "national_id",
            "first_name", "last_name", "main_role",
            "password", "is_active", "is_staff",
            "created_at", "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at", "main_role", "is_active", "is_staff"]

    def get_main_role(self, obj):
        return obj.main_role.name if obj.main_role else None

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
            raise serializers.ValidationError("شماره تماس باید بین ۱۰ تا ۱۵ رقم عددی باشد.")
        return value

    def validate_national_id(self, value):
        if not re.match(r'^\d{10}$', value):
            raise serializers.ValidationError("کد ملی باید دقیقاً ۱۰ رقم عددی باشد.")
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