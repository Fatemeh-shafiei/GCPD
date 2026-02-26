from typing import Any
from apps.cases.models import BaseCase
from django.contrib.auth import get_user_model

User = get_user_model()

def user_is_related_to_case(case: BaseCase, user: User) -> bool:
    if case is None or user is None or not getattr(user, "is_authenticated", False):
        return False
    related_users = [u for u in case.get_related_officers().values() if u is not None]
    return user in related_users