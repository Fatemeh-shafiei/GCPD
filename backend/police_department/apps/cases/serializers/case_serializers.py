from rest_framework import serializers
from rest_framework.exceptions import NotFound
from apps.accounts.models import User
from apps.cases.models import ComplaintCase, CrimeSceneCase, Suspect, BaseCase
from apps.complaints.models import Complaint
from apps.accounts.serializer import UserPublicSerializer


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
        fields = ['id', 'title', 'description', 'location', 'occurred_at', 'witnesses']
        read_only_fields = ['id'] 
    
    def create(self, validated_data):
        user = self.context['request'].user
        case = CrimeSceneCase.objects.create(
            reporting_officer=user,
            **validated_data
        )
        return case


class CaseStatusUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer for updating case status which affects all suspects.
    Used when:
    - Detective submits suspects to sergeant (status -> suspect_assigned)
    - Sergeant approves suspects for review (status -> review)
    - Sergeant approves for arrest and interrogation (status -> arrest_and_interrogation)
    - Sergeant rejects entire case (status -> investigation_by_detective)
    """
    rejection_reason = serializers.CharField(
        required=False,
        allow_blank=True,
    )

    class Meta:
        model = BaseCase
        fields = ['status', 'rejection_reason']

    def validate(self, data):
        """Validate based on current case status and new status"""
        case = self.instance
        new_status = data.get('status')
        rejection_reason = data.get('rejection_reason', '')

        if not case:
            raise serializers.ValidationError("Case instance required")

        # Detective submitting suspects
        if (case.status == case.Status.INVESTIGATION_BY_DETECTIVE and
            new_status == case.Status.SUSPECT_ASSIGNED):

            if rejection_reason:
                raise serializers.ValidationError(
                    "There is no need to give a reason when sending to the sergeant."
                )

        # Sergeant approving suspects for review
        elif (case.status == case.Status.SUSPECT_ASSIGNED and
              new_status == case.Status.REVIEW):

            if rejection_reason:
                raise serializers.ValidationError(
                    "There is no need to give a reason when approving for review"
                )

        # Sergeant approving for arrest and interrogation
        elif (case.status == case.Status.REVIEW and
              new_status == case.Status.ARREST_AND_INTERROGATION):

            if rejection_reason:
                raise serializers.ValidationError(
                    "There is no need to give a reason when approving for arrest"
                )

        # Sergeant rejecting entire case (from suspect_assigned or review)
        elif (case.status in [case.Status.SUSPECT_ASSIGNED, case.Status.REVIEW] and
              new_status == case.Status.INVESTIGATION_BY_DETECTIVE):

            if not rejection_reason:
                raise serializers.ValidationError(
                    "The reason for rejecting the case is required."
                )

        else:
            raise serializers.ValidationError(
                f"Transition from {case.get_status_display()} to {dict(BaseCase.Status.choices)[new_status]} is not allowed"
            )

        return data

    def update(self, instance, validated_data):
        """Update case status and all suspects automatically"""
        new_status = validated_data.get('status')
        rejection_reason = validated_data.get('rejection_reason', '')

        # Get all suspects that are not acquitted
        suspects = instance.suspects.exclude(
            status=Suspect.Status.INVESTIGATION_ACQUITTED
        )

        if new_status == instance.Status.SUSPECT_ASSIGNED:
            # Detective submits suspects to sergeant
            for suspect in suspects:
                try:
                    if suspect.status != Suspect.Status.UNDER_SERGEANT_REVIEW:
                        suspect.transition_to(Suspect.Status.UNDER_SERGEANT_REVIEW)
                except Exception as e:
                    print(f"Error transitioning suspect {suspect.id}: {e}")

        elif new_status == instance.Status.REVIEW:
            # Sergeant is reviewing - suspects stay in UNDER_SERGEANT_REVIEW
            pass

        elif new_status == instance.Status.ARREST_AND_INTERROGATION:
            # All suspects go to WANTED status for arrest
            for suspect in suspects:
                try:
                    if suspect.status == Suspect.Status.UNDER_SERGEANT_REVIEW:
                        suspect.transition_to(Suspect.Status.WANTED)
                except Exception as e:
                    print(f"Error transitioning suspect {suspect.id}: {e}")

        elif new_status == instance.Status.INVESTIGATION_BY_DETECTIVE:
            if rejection_reason:
                instance.notes = f"{instance.notes}\n[Rejected by Sergeant: {rejection_reason}]" if instance.notes else f"Rejected by Sergeant: {rejection_reason}"
            
            for suspect in suspects:
                try:
                    if suspect.status == Suspect.Status.UNDER_SERGEANT_REVIEW:
                        suspect.transition_to(Suspect.Status.UNDER_DETECTIVE_INVESTIGATION)
                except Exception as e:
                    print(f"Error transitioning suspect {suspect.id}: {e}")
        
        # Update case status
        if new_status:
            instance.status = new_status
            instance.save()
        
        return instance


class SetPublicSerializer(serializers.Serializer):
    is_public = serializers.BooleanField(required=True)

class ComplainantCaseDetailSerializer(serializers.ModelSerializer):
    """
    Serializer for complainants to view case details.
    
    Shows case information but hides sensitive police details
    like detective notes, internal status history, etc.
    """
    case_type = serializers.CharField(source='get_case_type_display')
    complainants = UserPublicSerializer(many=True, read_only=True)
    suspects_count = serializers.IntegerField(source='suspects.count', read_only=True)
    created_at = serializers.DateTimeField(read_only=True)
    occurred_at = serializers.DateTimeField(read_only=True)
    updated_at = serializers.DateTimeField(read_only=True)
    
    detective_name = serializers.SerializerMethodField()
    sergeant_name = serializers.SerializerMethodField()
    captain_name = serializers.SerializerMethodField()
    
    class Meta:
        model = BaseCase
        fields = [
            'id', 'title', 'description', 'case_type', 'status',
            'created_at', 'updated_at', 'occurred_at', 'location',
            'is_public', 'complainants', 'suspects_count',
            'detective_name', 'sergeant_name', 'captain_name',
        ]
    
    def get_detective_name(self, obj):
        if obj.detective:
            return f"{obj.detective.first_name} {obj.detective.last_name}"
        return None
    
    def get_sergeant_name(self, obj):
        if obj.sergeant:
            return f"{obj.sergeant.first_name} {obj.sergeant.last_name}"
        return None
    
    def get_captain_name(self, obj):
        if obj.captain:
            return f"{obj.captain.first_name} {obj.captain.last_name}"
        return None
    
class CaseAssignmentSerializer(serializers.ModelSerializer):
    captain_id = serializers.IntegerField(write_only=True, required=False)
    detective_id = serializers.IntegerField(write_only=True, required=False)
    sergeant_id = serializers.IntegerField(write_only=True, required=False)
    police_officer_id = serializers.IntegerField(write_only=True, required=False)
    patrol_officer_id = serializers.IntegerField(write_only=True, required=False)
    
    class Meta:
        model = BaseCase
        fields = [
            'captain_id', 'detective_id', 'sergeant_id',
            'police_officer_id', 'patrol_officer_id'
        ]
    
    def validate(self, data):
        if not data:
            raise serializers.ValidationError(
                "At least one assignment field is required"
            )
        return data
    
    def get_target_user(self, user_id):
        try:
            return User.objects.get(id=user_id)
        except User.DoesNotExist:
            raise NotFound(f"User with id {user_id} not found")
    
    def update(self, instance, validated_data):
        user = self.context['request'].user
        
        # captain assignment
        if 'captain_id' in validated_data:
            captain = self.get_target_user(validated_data['captain_id'])
            instance.assign_captain(captain, user)

        # detective assignment  
        if 'detective_id' in validated_data:
            detective = self.get_target_user(validated_data['detective_id'])
            instance.assign_detective(detective, user)

        # sergeant assignment
        if 'sergeant_id' in validated_data:
            sergeant = self.get_target_user(validated_data['sergeant_id']) 
            instance.assign_sergeant(sergeant, user)

        # police officer assignment
        if 'police_officer_id' in validated_data:
            officer = self.get_target_user(validated_data['police_officer_id'])  
            instance.assign_police_officer(officer, user)

        # patrol officer assignment
        if 'patrol_officer_id' in validated_data:
            patrol = self.get_target_user(validated_data['patrol_officer_id']) 
            instance.assign_patrol_officer(patrol, user)
        return instance