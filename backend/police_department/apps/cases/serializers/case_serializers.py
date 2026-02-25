# cases/serializers/case_serializers.py
from rest_framework import serializers
from cases.models import ComplaintCase, CrimeSceneCase
from complaints.models import Complaint
from accounts.serializer import UserPublicSerializer


class ComplaintBriefSerializer(serializers.ModelSerializer):
    class Meta:
        model = Complaint
        fields = ['id', 'text', 'status', 'created_at']


class CaseListSerializer(serializers.ModelSerializer):
    case_type = serializers.CharField(source='get_case_type_display')
    complainants_count = serializers.IntegerField(source='complainants.count', read_only=True)
    suspects_count = serializers.IntegerField(source='suspects.count', read_only=True)
    captain_name = serializers.SerializerMethodField()
    
    class Meta:
        model = ComplaintCase
        fields = [
            'id', 'title', 'case_type', 'status', 'created_at', 'occurred_at',
            'location', 'is_public', 'complainants_count', 'suspects_count',
            'captain_name'
        ]
    
    def get_captain_name(self, obj):
        if obj.captain:
            return f"{obj.captain.first_name} {obj.captain.last_name}"
        return None


class ComplaintCaseListSerializer(CaseListSerializer):
    class Meta(CaseListSerializer.Meta):
        model = ComplaintCase
        fields = CaseListSerializer.Meta.fields


class ComplaintCaseDetailSerializer(serializers.ModelSerializer):
    detective = UserPublicSerializer(read_only=True)
    sergeant = UserPublicSerializer(read_only=True)
    captain = UserPublicSerializer(read_only=True)
    police_officer = UserPublicSerializer(read_only=True)
    patrol_officer = UserPublicSerializer(read_only=True)
    complainants = UserPublicSerializer(many=True, read_only=True)
    complaint = ComplaintBriefSerializer(read_only=True)
    
    class Meta:
        model = ComplaintCase
        fields = '__all__'


class CrimeSceneCaseListSerializer(CaseListSerializer):
    reporting_officer_name = serializers.SerializerMethodField()
    
    class Meta(CaseListSerializer.Meta):
        model = CrimeSceneCase
        fields = CaseListSerializer.Meta.fields + ['reporting_officer_name']
    
    def get_reporting_officer_name(self, obj):
        return f"{obj.reporting_officer.first_name} {obj.reporting_officer.last_name}"


class CrimeSceneCaseDetailSerializer(serializers.ModelSerializer):
    detective = UserPublicSerializer(read_only=True)
    sergeant = UserPublicSerializer(read_only=True)
    captain = UserPublicSerializer(read_only=True)
    police_officer = UserPublicSerializer(read_only=True)
    patrol_officer = UserPublicSerializer(read_only=True)
    reporting_officer = UserPublicSerializer(read_only=True)
    
    class Meta:
        model = CrimeSceneCase
        fields = '__all__'


class CrimeSceneCaseCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = CrimeSceneCase
        fields = ['title', 'description', 'location', 'occurred_at', 'witnesses']
    
    def create(self, validated_data):
        user = self.context['request'].user
        case = CrimeSceneCase.objects.create(
            reporting_officer=user,
            **validated_data
        )
        return case


class SetPublicSerializer(serializers.Serializer):
    is_public = serializers.BooleanField(required=True)