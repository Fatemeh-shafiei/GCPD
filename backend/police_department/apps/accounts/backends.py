# backends.py
from django.contrib.auth.backends import BaseBackend
from django.contrib.auth import get_user_model
import re

User = get_user_model()


class FlexibleAuthBackend(BaseBackend):
    """
    Authenticate users by username, email, phone, or national_id with format validation.

    Format rules:
    - username: alphanumeric, underscores, hyphens, 3-64 chars
    - email: standard email format
    - phone: 10-15 digits
    - national_id: exactly 10 digits
    """

    def authenticate(self, request, identifier=None, password=None, **kwargs):
        if not identifier or not password:
            return None

        # Determine identifier type and validate format
        identifier_type = self._get_identifier_type(identifier)
        if identifier_type is None:
            return None

        lookup_fields = self._get_lookup_fields(identifier_type, identifier)
        if not lookup_fields:
            return None

        for lookup_field in lookup_fields:
            try:
                user = User.objects.get(**{lookup_field: identifier})
                if user.check_password(password):
                    return user
            except (User.DoesNotExist, User.MultipleObjectsReturned):
                continue
        return None

    def get_user(self, user_id):
        try:
            return User.objects.get(pk=user_id)
        except User.DoesNotExist:
            return None

    def _get_identifier_type(self, identifier: str) -> str | None:
        """
        Determine the type of identifier and validate its format.
        Returns: 'username', 'email', 'phone', 'national_id', or None if invalid.
        """
        # Check for email (contains @)
        if '@' in identifier:
            email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
            if re.match(email_pattern, identifier):
                return 'email'
            return None

        # Check for phone number (10-15 digits) - check before national_id
        if re.match(r'^\d{10,15}$', identifier):
            return 'phone'

        # Check for username (alphanumeric, underscores, hyphens, 3-64 chars)
        username_pattern = r'^[a-zA-Z0-9_-]{3,64}$'
        if re.match(username_pattern, identifier):
            return 'username'

        return None

    def _get_lookup_fields(self, identifier_type: str, identifier: str) -> list[str] | None:
        """
        Map identifier type to model field name(s).
        For 10-digit numbers, try both phone and national_id.
        """
        if identifier_type == 'phone':
            if len(identifier) == 10:
                # 10-digit numbers could be phone or national_id
                return ['phone', 'national_id']
            return ['phone']
        
        mapping = {
            'username': ['username'],
            'email': ['email'],
            'national_id': ['national_id'],
        }
        return mapping.get(identifier_type)

