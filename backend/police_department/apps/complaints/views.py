from django.shortcuts import render
from rest_framework.generics import CreateAPIView
from .models import Complaint
from .serializers import ComplaintSerializer
from rest_framework.permissions import AllowAny
# Create your views here.

class ComplaintCreateView(CreateAPIView):
    permission_classes = [AllowAny]
    serializer_class = ComplaintSerializer

