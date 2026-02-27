from rest_framework import serializers
from apps.cases.models import ComplainantRequest, ComplaintCase
from apps.accounts.serializer import UserPublicSerializer


class ComplainantRequestListSerializer(serializers.ModelSerializer):
    """
    Serializer for listing complainant requests.
    Used in: 
    - GET /api/complainant-requests/my/
    - GET /api/complainant-requests/pending/
    - GET /api/complainant-requests/
    """
    requester = UserPublicSerializer(read_only=True)
    assigned_cadet = UserPublicSerializer(read_only=True)
    case_title = serializers.CharField(source='case.title', read_only=True)
    case_number = serializers.CharField(source='case.id', read_only=True)
    
    class Meta:
        model = ComplainantRequest
        fields = [
            'id', 'requester', 'case_id', 'case_number', 'case_title',
            'reason', 'status', 'created_at', 'assigned_cadet', 'reviewed_at'
        ]
        read_only_fields = ['id', 'created_at', 'reviewed_at']


class ComplainantRequestDetailSerializer(serializers.ModelSerializer):
    """
    Serializer for complainant request details.
    Used in: GET /api/complainant-requests/{id}/
    """
    requester = UserPublicSerializer(read_only=True)
    assigned_cadet = UserPublicSerializer(read_only=True)
    case = serializers.StringRelatedField(read_only=True)
    
    class Meta:
        model = ComplainantRequest
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'reviewed_at']


class ComplainantRequestCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating a new complainant request.
    Used in: POST /api/cases/{id}/request-complainant/
    """
    class Meta:
        model = ComplainantRequest
        fields = ['reason']
    
    def validate(self, data):
        """Check if user already has pending request for this case"""
        case_id = self.context.get('case_id')
        user = self.context['request'].user
        
        # Check if case exists and is public
        try:
            case = ComplaintCase.objects.get(id=case_id)
            if not case.is_public:
                raise serializers.ValidationError(
                    "Cannot request to be complainant in a private case"
                )
        except ComplaintCase.DoesNotExist:
            raise serializers.ValidationError("Case not found")
        
        # Check if user is already a complainant
        if case.complainants.filter(id=user.id).exists():
            raise serializers.ValidationError(
                "You are already a complainant in this case"
            )
        
        # Check for existing pending request
        existing = ComplainantRequest.objects.filter(
            case_id=case_id,
            requester=user,
            status=ComplainantRequest.Status.PENDING
        ).exists()
        
        if existing:
            raise serializers.ValidationError(
                "You already have a pending request for this case"
            )
        
        return data
    
    def create(self, validated_data):
        case_id = self.context.get('case_id')
        user = self.context['request'].user
        
        # Get assigned_cadet from context or validated_data
        assigned_cadet = self.context.get('assigned_cadet')
        
        return ComplainantRequest.objects.create(
            case_id=case_id,
            requester=user,
            reason=validated_data['reason'],
            assigned_cadet=assigned_cadet
        )


class ComplainantRequestUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer for updating complainant request status (approve/reject).
    Used in: PATCH /api/complainant-requests/{id}/
    """
    rejection_reason = serializers.CharField(
        required=False,
        allow_blank=True,
        help_text="Required when rejecting a request"
    )
    
    class Meta:
        model = ComplainantRequest
        fields = ['status', 'rejection_reason']
    
    def validate_status(self, value):
        """Only allow changing from PENDING to APPROVED/REJECTED"""
        if self.instance and self.instance.status != ComplainantRequest.Status.PENDING:
            raise serializers.ValidationError(
                "Can only change status of pending requests"
            )
        
        if value not in [ComplainantRequest.Status.APPROVED, ComplainantRequest.Status.REJECTED]:
            raise serializers.ValidationError(
                "Status can only be changed to approved or rejected"
            )
        
        return value
    
    def validate(self, data):
        """Additional validation based on status"""
        if data.get('status') == ComplainantRequest.Status.REJECTED:
            if not data.get('rejection_reason'):
                raise serializers.ValidationError({
                    "rejection_reason": "Rejection reason is required when rejecting a request"
                })
        
        return data
    
    def update(self, instance, validated_data):
        new_status = validated_data.get('status')
        rejection_reason = validated_data.get('rejection_reason', '')
        
        # Assign current user as cadet who reviewed
        instance.assigned_cadet = self.context['request'].user
        
        if new_status == ComplainantRequest.Status.APPROVED:
            instance.approve()  # This method adds to case complainants
        else:  # REJECTED
            instance.reject(rejection_reason)
        
        return instance