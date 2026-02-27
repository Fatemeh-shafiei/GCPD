from rest_framework import serializers
from drf_spectacular.utils import extend_schema_field
from .models import Payment, PaymentVerification, PaymentType, PaymentGateway, PaymentStatus


class PaymentCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating a new payment.
    Used for bail and fine payments for suspects.
    
    Note: Reward payments are handled separately in the rewards app.
    """
    payment_type = serializers.ChoiceField(choices=PaymentType.choices)
    gateway = serializers.ChoiceField(choices=PaymentGateway.choices, required=False)
    callback_url = serializers.URLField(required=False)

    class Meta:
        model = Payment
        fields = [
            'suspect', 'payment_type', 'amount',
            'description', 'gateway', 'callback_url'
        ]

    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("Payment amount must be positive.")
        return value

    def validate(self, data):
        payment_type = data.get('payment_type')
        suspect = data.get('suspect')

        if not suspect:
            raise serializers.ValidationError(
                {"suspect": "Suspect is required for bail/fine payments."}
            )

        if payment_type not in [PaymentType.BAIL, PaymentType.FINE]:
            raise serializers.ValidationError(
                {"payment_type": "Only bail and fine payments are supported."}
            )

        return data

    def create(self, validated_data):
        # Set default callback URL if not provided
        if 'callback_url' not in validated_data:
            validated_data['callback_url'] = self.context.get(
                'request', None
            ).build_absolute_uri('/api/payments/callback/') if self.context.get('request') else "http://localhost:3000/payment/callback"

        return super().create(validated_data)


class PaymentSerializer(serializers.ModelSerializer):
    """
    Serializer for payment details.
    """
    payment_type_display = serializers.CharField(
        source='get_payment_type_display',
        read_only=True
    )
    status_display = serializers.CharField(
        source='get_status_display',
        read_only=True
    )
    gateway_display = serializers.CharField(
        source='get_gateway_display',
        read_only=True
    )
    payment_url = serializers.SerializerMethodField()
    suspect_details = serializers.SerializerMethodField()

    class Meta:
        model = Payment
        fields = [
            'id', 'payment_id', 'suspect', 'payment_type',
            'payment_type_display', 'amount', 'description',
            'gateway', 'gateway_display', 'authority', 'ref_id',
            'status', 'status_display', 'callback_url',
            'payment_url', 'suspect_details',
            'created_at', 'updated_at', 'paid_at'
        ]
        read_only_fields = [
            'id', 'payment_id', 'authority', 'ref_id',
            'status', 'created_at', 'updated_at', 'paid_at'
        ]

    @extend_schema_field(serializers.CharField())
    def get_payment_url(self, obj):
        return obj.get_payment_url()

    @extend_schema_field(serializers.DictField())
    def get_suspect_details(self, obj):
        if obj.suspect:
            return {
                'id': obj.suspect.id,
                'user': obj.suspect.user.username if obj.suspect.user else None,
                'case_id': obj.suspect.case.id if obj.suspect.case else None,
            }
        return None


class PaymentVerificationSerializer(serializers.ModelSerializer):
    """
    Serializer for payment verification details.
    """
    class Meta:
        model = PaymentVerification
        fields = [
            'id', 'payment', 'gateway_response',
            'verified_at', 'success', 'error_message'
        ]
        read_only_fields = fields


class PaymentCallbackSerializer(serializers.Serializer):
    """
    Serializer for payment callback from gateway.
    """
    authority = serializers.CharField(required=True)
    ref_id = serializers.CharField(required=False, allow_blank=True)
    status = serializers.CharField(required=True)
    
    def validate_status(self, value):
        # Zarinpal returns 'OK' for success
        if value not in ['OK', 'NOK', 'success', 'failed']:
            raise serializers.ValidationError("Invalid status from gateway.")
        return value


class BailPaymentSerializer(serializers.ModelSerializer):
    """
    Serializer for bail payment (for suspects).
    """
    suspect_details = serializers.SerializerMethodField()
    payment_url = serializers.SerializerMethodField()
    
    class Meta:
        model = Payment
        fields = [
            'id', 'payment_id', 'suspect', 'suspect_details',
            'amount', 'status', 'payment_url',
            'created_at', 'paid_at'
        ]
        read_only_fields = fields
    
    @extend_schema_field(serializers.DictField())
    def get_suspect_details(self, obj):
        if obj.suspect:
            return {
                'id': obj.suspect.id,
                'user': obj.suspect.user.username if obj.suspect.user else None,
                'case_title': obj.suspect.case.title if obj.suspect.case else None,
            }
        return None
    
    @extend_schema_field(serializers.CharField())
    def get_payment_url(self, obj):
        return obj.get_payment_url()


class FinePaymentSerializer(serializers.ModelSerializer):
    """
    Serializer for fine payment (for convicted suspects).
    """
    suspect_details = serializers.SerializerMethodField()
    payment_url = serializers.SerializerMethodField()
    
    class Meta:
        model = Payment
        fields = [
            'id', 'payment_id', 'suspect', 'suspect_details',
            'amount', 'status', 'payment_url',
            'created_at', 'paid_at'
        ]
        read_only_fields = fields
    
    @extend_schema_field(serializers.DictField())
    def get_suspect_details(self, obj):
        if obj.suspect:
            return {
                'id': obj.suspect.id,
                'user': obj.suspect.user.username if obj.suspect.user else None,
                'case_title': obj.suspect.case.title if obj.suspect.case else None,
            }
        return None
    
    @extend_schema_field(serializers.CharField())
    def get_payment_url(self, obj):
        return obj.get_payment_url()
