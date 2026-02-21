from django.shortcuts import render
from rest_framework.generics import CreateAPIView
from .models import Complaint
from .serializers import ComplaintSerializer
from rest_framework.permissions import IsAuthenticated
from apps.accounts.permissions import HasPerm
# Create your views here.

class ComplaintCreateView(CreateAPIView):
    queryset = Complaint.objects.all()
    serializer_class = ComplaintSerializer
    permission_classes = [IsAuthenticated, HasPerm("complaints.submit_complaint")]

    




