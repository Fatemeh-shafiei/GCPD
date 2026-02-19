# backends.py
from django.contrib.auth import get_user_model
User = get_user_model()

class FlexibleAuthBackend:
    def authenticate(self, request, identifier=None, password=None):
        for field in ['username', 'email', 'phone', 'national_id']:
            try:
                user = User.objects.get(**{field: identifier})
                if user.check_password(password):
                    return user
            except User.DoesNotExist:
                continue
        return None

    def get_user(self, user_id):
        try:
            return User.objects.get(pk=user_id)
        except User.DoesNotExist:
            return None
        

