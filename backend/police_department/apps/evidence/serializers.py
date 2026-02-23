from rest_framework import serializers
from .models import Testimony
from rest_framework import serializers

class TestimonySerializer(serializers.ModelSerializer):

    class Meta:
        model = Testimony
        fields = ['title', 'description', 'witness_name', 'recorded_by', 'case_serial', 'created_at']
        read_only_fields = ['recorded_by', 'created_at']
    
    



       