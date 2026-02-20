from rest_framework import serializers
from .models import User, Role
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
import re

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True)

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "email",
            "phone",
            "national_id",
            "first_name",
            "last_name",
            "main_role",
            "password",
            "is_active",
            "is_staff",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at", "main_role", "is_active", "is_staff"]

    def create(self, validated_data):
        password = validated_data.pop("password")
        user = User.objects.create(**validated_data)
        validate_password(password, user=user)
        user.set_password(password)
        user.save()
        return user

        # if user.main_role and user.main_role.group:
        #     user.groups.set([user.main_role.group])
        # return user

    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)

        for attr, value in validated_data.items():
            setattr(instance, attr, value)

        if password:
            instance.set_password(password)

        instance.save()

        # # 🔐 Sync Role → Group
        # if instance.main_role and instance.main_role.group:
        #     instance.groups.set([instance.main_role.group])

        return instance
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
