from rest_framework import serializers
from apps.cases.models import BaseCase, Suspect
from apps.accounts.serializer import UserPublicSerializer
from apps.accounts.models import User


class SuspectListSerializer(serializers.ModelSerializer):
    """
    Serializer for listing suspects.
    Used in: GET /api/suspects/ and GET /api/cases/{id}/suspects/
    """
    user = UserPublicSerializer(read_only=True)
    case_title = serializers.CharField(source='case.title', read_only=True)
    case_number = serializers.CharField(source='case.id', read_only=True)
    
    class Meta:
        model = Suspect
        fields = [
            'id', 'user', 'case_id', 'case_number', 'case_title',
            'status', 'crime_level', 'wanted_score', 'created_at'
        ]
        read_only_fields = fields


class SuspectDetailSerializer(serializers.ModelSerializer):
    """
    Serializer for suspect details.
    Used in: GET /api/suspects/{id}/
    """
    user = UserPublicSerializer(read_only=True)
    case = serializers.StringRelatedField(read_only=True)
    
    class Meta:
        model = Suspect
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at', 'wanted_score']

class SuspectCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating a new suspect.
    Used in: POST /api/cases/{id}/suspects/
    """
    user_id = serializers.IntegerField(write_only=True)
    crime_level = serializers.IntegerField()
    photo = serializers.ImageField(
        required=False,
        allow_null=True,
        help_text="Allowed formats: jpg, jpeg, png, gif. Max size: 5MB"
    )
    
    class Meta:
        model = Suspect
        fields = ['user_id', 'crime_level', 'notes', 'photo']
    
    def validate_crime_level(self, value):
        if value < 1 or value > 4:
            raise serializers.ValidationError(
                "Crime level must be between 1 and 4"
            )
        return value
    
    def validate_photo(self, value):
        if value and value.size > 5 * 1024 * 1024:
            raise serializers.ValidationError(
                "Photo size must not exceed 5MB"
            )
        return value
    
    def validate(self, data):
        user_id = data.get('user_id')
        if user_id:
            try:
                User.objects.get(id=user_id)
            except User.DoesNotExist:
                raise serializers.ValidationError(
                    {"user_id": f"User with id {user_id} does not exist"}
                )
        return data
    
    def create(self, validated_data):
        case_id = self.context.get('case_id')
        if not case_id:
            raise serializers.ValidationError(
                {"case_id": "Case ID is required"}
            )
        
        # Get the case to access its status
        from apps.cases.models import ComplaintCase, CrimeSceneCase
        try:
            case = ComplaintCase.objects.get(id=case_id)
        except ComplaintCase.DoesNotExist:
            try:
                case = CrimeSceneCase.objects.get(id=case_id)
            except CrimeSceneCase.DoesNotExist:
                raise serializers.ValidationError(
                    {"case_id": "Case not found"}
                )
        
        # Check case status
        from apps.cases.models import BaseCase
        if case.status != BaseCase.Status.INVESTIGATION_BY_DETECTIVE:
            raise serializers.ValidationError(
                "Suspects can only be added during investigation phase"
            )
        
        return Suspect.objects.create(
            case_id=case_id,
            **validated_data
        )

class SuspectUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer for updating a single suspect.
    Used for editing info and for detective acquitting a suspect.
    """
    crime_level = serializers.IntegerField(required=False)
    photo = serializers.ImageField(
        required=False,
        allow_null=True,
        help_text="Allowed formats: jpg, jpeg, png, gif. Max size: 5MB"
    )
    reason = serializers.CharField(
        required=False,
        allow_blank=True,
        write_only=True,
        help_text="Reason for acquittal (required when status changes to investigation_acquitted)"
    )
    
    class Meta:
        model = Suspect
        fields = ['crime_level', 'notes', 'photo', 'status', 'reason']
    
    def validate_crime_level(self, value):
        if value is not None and (value < 1 or value > 4):
            raise serializers.ValidationError(
                "Crime level must be between 1 and 4"
            )
        return value
    
    def validate_photo(self, value):
        if value and value.size > 5 * 1024 * 1024:
            raise serializers.ValidationError(
                "Photo size must not exceed 5MB"
            )
        return value
    
    def validate_status(self, value):
        """Validate status change - only acquittal allowed at investigation stage"""
        if self.instance and value != self.instance.status:
            if self.instance.case.status == BaseCase.Status.INVESTIGATION_BY_DETECTIVE:
                if value != Suspect.Status.INVESTIGATION_ACQUITTED:
                    raise serializers.ValidationError(
                        "During investigation, you can only acquit a suspect. "
                        "Use case-level update to send suspects to sergeant."
                    )
            else:
                raise serializers.ValidationError(
                    "Status changes must be done through case-level updates."
                )
        
        return value
    
    def validate(self, data):
        """Additional validation for suspect updates"""
        if data.get('status'):
            if data['status'] == Suspect.Status.INVESTIGATION_ACQUITTED:
                if self.instance.status != Suspect.Status.UNDER_DETECTIVE_INVESTIGATION:
                    raise serializers.ValidationError({
                        "status": "Can only acquit a suspect who is under investigation"
                    })
                
                if not data.get('reason'):
                    raise serializers.ValidationError({
                        "reason": "Reason is required when acquitting a suspect"
                    })
            else:
                raise serializers.ValidationError({
                    "status": "Individual suspects can only be acquitted. Other status changes must be done through case-level updates."
                })
        
        return data

    def update(self, instance, validated_data):
        reason = validated_data.pop('reason', None)
        new_status = validated_data.get('status')
        
        # Update regular fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        
        # Add reason to notes if acquitted
        if new_status == Suspect.Status.INVESTIGATION_ACQUITTED and reason:
            acquittal_note = f"Acquitted by detective: {reason}"
            instance.notes = f"{instance.notes}\n{acquittal_note}" if instance.notes else acquittal_note
        
        instance.save()
        
        # Handle status change
        if new_status and new_status != instance.status:
            instance.transition_to(new_status)
        
        return instance

class SuspectWantedSerializer(serializers.ModelSerializer):
    """
    Serializer for wanted suspect calculations.
    Shows suspects with INTENSE_WANTED status including photo, details, and reward amount.
    """
    reward_amount = serializers.SerializerMethodField()
    user_details = UserPublicSerializer(source='user', read_only=True)
    
    class Meta:
        model = Suspect
        fields = [
            'id', 
            'user_details', 
            'photo', 
            'crime_level', 
            'wanted_score', 
            'reward_amount', 
            'status',
            'created_at'
        ]
        read_only_fields = fields
    
    def get_reward_amount(self, obj):
        return obj.reward_amount
    
    def to_representation(self, instance):
        data = super().to_representation(instance)
        # For backward compatibility, also include user field
        data['user'] = data['user_details']
        return data


class SuspectArrestSerializer(serializers.Serializer):
    """
    Serializer for arresting a suspect by police/patrol officer.
    Used in: POST /api/suspects/{id}/arrest/
    """
    notes = serializers.CharField(
        required=False,
        allow_blank=True,
        help_text="Optional notes about the arrest"
    )

    def validate(self, data):
        """Validate that suspect can be arrested"""
        suspect = self.instance
        if not suspect:
            raise serializers.ValidationError("Suspect not found")

        # Check if suspect is in WANTED or INTENSE_WANTED status
        if suspect.status not in [Suspect.Status.WANTED, Suspect.Status.INTENSE_WANTED]:
            raise serializers.ValidationError(
                f"Can only arrest suspects in WANTED or INTENSE_WANTED status. "
                f"Current status: {suspect.get_status_display()}"
            )

        return data

    def update(self, instance, validated_data):
        """Transition suspect to ARRESTED status"""
        notes = validated_data.get('notes', '')

        # Transition to ARRESTED (this will also update case status and set arrest_date)
        instance.transition_to(Suspect.Status.ARRESTED)

        # Add arrest notes if provided
        if notes:
            arrest_note = f"Arrest notes by officer: {notes}"
            instance.notes = f"{instance.notes}\n{arrest_note}" if instance.notes else arrest_note
            # Use update_fields to avoid overwriting arrest_date set by transition_to
            instance.save(update_fields=['notes', 'updated_at'])

        return instance