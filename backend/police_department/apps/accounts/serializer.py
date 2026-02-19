from rest_framework import serializers
from .models import User, Role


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
        read_only_fields = ["id", "created_at", "updated_at"]

    def create(self, validated_data):
        password = validated_data.pop("password")
        user = User.objects.create(**validated_data)
        user.set_password(password)
        user.save()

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


# class RoleSerializer(serializers.ModelSerializer):
