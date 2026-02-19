from django.shortcuts import render
from .models import Role, User
from .serializer import UserSerializer
from rest_framework.generics import CreateAPIView

# Create your views here.

class UserCreateView(CreateAPIView):
    queryset = User.objects.all()
    serializer_class = UserSerializer