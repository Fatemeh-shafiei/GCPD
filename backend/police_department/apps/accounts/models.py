from django.db import models
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin, BaseUserManager, Group
from django.utils import timezone
from django.core.validators import RegexValidator



class Role(models.Model):

    name = models.CharField(max_length=64, unique=True)
    description = models.TextField(blank=True, default="")

    group = models.OneToOneField(
        Group,
        on_delete=models.PROTECT,
        related_name="role",
        null=True,
        blank=True,
    )
    def has_perm(self, permission_string):
        if not self.group:
            return False
        
        try:
            app_label, codename = permission_string.split('.')
            return self.group.permissions.filter(
                content_type__app_label=app_label,
                codename=codename
            ).exists()
        except ValueError:
            return False
    is_active = models.BooleanField(default=True)
    is_exclusive = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        indexes = [models.Index(fields=["name"]), models.Index(fields=["is_active"])]

    def __str__(self) -> str:
        return self.name

    def has_perm(self, permission_string):
        if not self.group:
            return False
        
        try:
            app_label, codename = permission_string.split('.')
            return self.group.permissions.filter(
                content_type__app_label=app_label,
                codename=codename
            ).exists()
        except ValueError:
            return False

class UserManager(BaseUserManager):
    def create_user(self, username: str, email: str, password=None, **extra_fields):
        if not username:
            raise ValueError("username is required")
        if not email:
            raise ValueError("email is required")

        email = self.normalize_email(email)
        user = self.model(username=username, email=email, **extra_fields)
        user.set_password(password)  # hashes password
        user.save(using=self._db)
        return user

    def create_superuser(self, username: str, email: str, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")

        return self.create_user(username=username, email=email, password=password, **extra_fields)


phone_validator = RegexValidator(
    regex=r'^\d{10,15}$',
    message="شماره تماس باید بین ۱۰ تا ۱۵ رقم عددی باشد."
)

national_id_validator = RegexValidator(
    regex=r'^\d{10}$',
    message="کد ملی باید دقیقاً ۱۰ رقم عددی باشد."
)

class User(AbstractBaseUser, PermissionsMixin):
    id = models.BigAutoField(primary_key=True)

    username = models.CharField(max_length=64, unique=True)
    email = models.EmailField(unique=True)

    phone = models.CharField(max_length=15, unique=True, validators=[phone_validator])
    national_id = models.CharField(max_length=10, unique=True, validators=[national_id_validator])

    first_name = models.CharField(max_length=64, blank=True, default="")
    last_name = models.CharField(max_length=64, blank=True, default="")

    # Main role (RBAC)
    main_role = models.ForeignKey(
        Role,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="users",
    )

    # Required by Django admin/auth flows
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = UserManager()

    USERNAME_FIELD = "username"
    REQUIRED_FIELDS = ["email", "phone", "national_id"]

    class Meta:
        indexes = [
            models.Index(fields=["username"]),
            models.Index(fields=["email"]),
            models.Index(fields=["phone"]),
            models.Index(fields=["national_id"]),
            models.Index(fields=["is_active"]),
            models.Index(fields=["is_staff"]),
        ]

    def __str__(self) -> str:
        return self.username

    @property
    def full_name(self) -> str:
        return (self.first_name + " " + self.last_name).strip()
