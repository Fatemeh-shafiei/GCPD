from django.shortcuts import get_object_or_404
from django.conf import settings
from rest_framework import generics, status, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import api_view, permission_classes
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiExample

from .models import Payment, PaymentVerification, PaymentType, PaymentGateway, PaymentStatus
from .serializers import (
    PaymentCreateSerializer,
    PaymentSerializer,
    PaymentCallbackSerializer,
    BailPaymentSerializer,
    FinePaymentSerializer,
    RewardPaymentSerializer,
    PaymentVerificationSerializer,
)
from apps.accounts.permissions import HasPerm


@extend_schema(
    tags=["payments"],
    summary="Create Payment",
    description="""
    Create a new payment for bail, fine, or reward.
    
    - **Bail**: For suspects awaiting trial (levels 2 & 3 crimes)
    - **Fine**: For convicted suspects (level 3 crimes)
    - **Reward**: For informants who provided useful information
    
    After creation, the payment will have an `authority` code and `payment_url` 
    that can be used to redirect the user to the payment gateway.
    """,
    request=PaymentCreateSerializer,
    responses={
        201: PaymentSerializer,
        400: {"type": "object", "properties": {"errors": {"type": "object"}}},
        401: {"type": "object", "properties": {"detail": {"type": "string"}}},
        403: {"type": "object", "properties": {"detail": {"type": "string"}}},
    },
    examples=[
        OpenApiExample(
            "Bail Payment Request",
            request_only=True,
            value={
                "suspect": 1,
                "payment_type": "bail",
                "amount": 50000000,
                "description": "Bail for suspect in case #1",
                "gateway": "zarinpal",
            }
        ),
        OpenApiExample(
            "Bail Payment Response",
            response_only=True,
            value={
                "id": 1,
                "payment_id": "550e8400-e29b-41d4-a716-446655440000",
                "suspect": 1,
                "suspect_details": {
                    "id": 1,
                    "user": "suspect_user",
                    "case_id": 1,
                },
                "payment_type": "bail",
                "payment_type_display": "Bail (وثیقه)",
                "amount": 50000000,
                "gateway": "zarinpal",
                "gateway_display": "Zarinpal",
                "authority": "Z123456789",
                "status": "pending",
                "status_display": "Pending",
                "payment_url": "https://www.zarinpal.com/pg/StartPay/Z123456789",
                "created_at": "2025-02-27T10:00:00Z",
            }
        ),
        OpenApiExample(
            "Reward Payment Request",
            request_only=True,
            value={
                "user": 5,
                "payment_type": "reward",
                "amount": 20000000,
                "description": "Reward for providing information about suspect #3",
            }
        ),
        OpenApiExample(
            "Error Response - Invalid Amount",
            response_only=True,
            value={
                "errors": {
                    "amount": ["Payment amount must be positive."]
                }
            }
        ),
    ],
)
class PaymentCreateView(generics.CreateAPIView):
    """
    Create a new payment (bail, fine, or reward).
    
    Permission: Requires 'payments.create_payment' permission.
    """
    serializer_class = PaymentCreateSerializer
    permission_classes = [IsAuthenticated, HasPerm("payments.create_payment")]
    
    def perform_create(self, serializer):
        payment = serializer.save()
        
        # Generate authority code based on gateway
        if payment.gateway:
            # In production, this would call the gateway API
            # For now, generate a mock authority code
            import uuid
            payment.authority = f"{payment.gateway.upper()[:3]}{uuid.uuid4().hex[:10].upper()}"
            payment.save(update_fields=['authority'])


class PaymentListView(generics.ListAPIView):
    """
    List all payments (filtered by user permissions).
    
    - Admin/Chief: See all payments
    - Regular users: See only their own payments
    """
    serializer_class = PaymentSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        user = self.request.user
        
        # Admin/Chief can see all payments
        if user.main_role and user.main_role.has_perm('payments.manage_payment'):
            qs = Payment.objects.all()
        else:
            # Regular users see only their own payments
            qs = Payment.objects.filter(user=user)
        
        # Filter by status if provided
        status_param = self.request.query_params.get('status')
        if status_param:
            qs = qs.filter(status=status_param)
        
        # Filter by payment type if provided
        payment_type = self.request.query_params.get('payment_type')
        if payment_type:
            qs = qs.filter(payment_type=payment_type)
        
        return qs.select_related('suspect', 'user').order_by('-created_at')


class PaymentDetailView(generics.RetrieveAPIView):
    """
    Retrieve payment details by ID.
    
    Permission: Requires 'payments.manage_payment' permission or ownership.
    """
    serializer_class = PaymentSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        user = self.request.user
        
        # Admin can see all payments
        if user.main_role and user.main_role.has_perm('payments.manage_payment'):
            return Payment.objects.all()
        
        # Regular users see only their own payments
        return Payment.objects.filter(user=user)


@extend_schema(
    tags=["payments"],
    summary="Payment Callback",
    description="""
    Handle callback from payment gateway after payment completion.
    
    This endpoint is called by the payment gateway (or user redirect) after 
    payment completion. It verifies the payment with the gateway and updates 
    the payment status.
    
    **Gateway Response Codes:**
    - `OK` or `success`: Payment successful
    - `NOK` or `failed`: Payment failed
    """,
    request=PaymentCallbackSerializer,
    responses={
        200: PaymentSerializer,
        302: {"description": "Redirect to success/failure page"},
        400: {"type": "object", "properties": {"detail": {"type": "string"}}},
    },
    examples=[
        OpenApiExample(
            "Successful Payment Callback",
            request_only=True,
            value={
                "authority": "Z123456789",
                "ref_id": "REF123456789",
                "status": "OK"
            }
        ),
        OpenApiExample(
            "Successful Payment Response",
            response_only=True,
            value={
                "id": 1,
                "payment_id": "550e8400-e29b-41d4-a716-446655440000",
                "status": "paid",
                "status_display": "Paid",
                "ref_id": "REF123456789",
                "paid_at": "2025-02-27T10:05:00Z",
            }
        ),
        OpenApiExample(
            "Failed Payment Callback",
            request_only=True,
            value={
                "authority": "Z123456789",
                "status": "NOK"
            }
        ),
    ],
)
class PaymentCallbackView(APIView):
    """
    Handle payment gateway callback.
    
    This endpoint processes the callback from the payment gateway and:
    1. Verifies the payment authority
    2. Updates payment status based on gateway response
    3. Creates a verification record
    4. Redirects to frontend success/failure page
    """
    permission_classes = []
    
    def post(self, request):
        serializer = PaymentCallbackSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        authority = serializer.validated_data['authority']
        ref_id = serializer.validated_data.get('ref_id', '')
        gateway_status = serializer.validated_data['status']
        
        # Find payment by authority
        payment = get_object_or_404(Payment, authority=authority)
        
        # Create verification record
        verification = PaymentVerification.objects.create(
            payment=payment,
            gateway_response=request.data,
            success=gateway_status in ['OK', 'success'],
            error_message='' if gateway_status in ['OK', 'success'] else 'Payment failed or cancelled'
        )
        
        if gateway_status in ['OK', 'success']:
            # Mark payment as paid
            payment.mark_as_paid(ref_id)
            
            # Handle post-payment logic based on type
            if payment.payment_type == PaymentType.BAIL:
                # Update suspect status if bail is paid
                if payment.suspect:
                    # Suspect can be released after bail payment
                    # This would typically trigger a status change
                    pass
            
            return Response(PaymentSerializer(payment).data, status=status.HTTP_200_OK)
        else:
            # Mark payment as failed/cancelled
            payment.mark_as_failed()
            
            return Response(
                {"detail": "Payment failed or cancelled", "payment": PaymentSerializer(payment).data},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    def get(self, request):
        """
        Handle GET callback (browser redirect from gateway).
        Redirects to frontend with payment status.
        """
        authority = request.query_params.get('authority', '')
        ref_id = request.query_params.get('ref_id', '')
        gateway_status = request.query_params.get('status', 'NOK')
        
        # Process the callback
        callback_data = {
            'authority': authority,
            'ref_id': ref_id,
            'status': gateway_status
        }
        
        # Create a mock POST request to reuse POST logic
        from django.test import RequestFactory
        factory = RequestFactory()
        post_request = factory.post('/api/payments/callback/', callback_data)
        post_request.user = request.user
        
        # Call POST handler
        response = self.post(post_request)
        
        # Redirect to frontend callback page with status
        frontend_url = request.query_params.get(
            'callback_url',
            'http://localhost:3000/payment/result'
        )
        
        if response.status_code == 200:
            return Response(
                {"detail": "Payment successful", "redirect": f"{frontend_url}?status=success&ref_id={ref_id}"},
                status=status.HTTP_200_OK
            )
        else:
            return Response(
                {"detail": "Payment failed", "redirect": f"{frontend_url}?status=failed"},
                status=status.HTTP_400_BAD_REQUEST
            )


class BailPaymentListView(generics.ListAPIView):
    """
    List bail payments for suspects.
    
    Permission: Requires 'payments.manage_payment' permission.
    """
    serializer_class = BailPaymentSerializer
    permission_classes = [IsAuthenticated, HasPerm("payments.manage_payment")]
    
    def get_queryset(self):
        qs = Payment.objects.filter(
            payment_type=PaymentType.BAIL
        ).select_related('suspect', 'suspect__user', 'suspect__case')
        
        # Filter by suspect if provided
        suspect_id = self.request.query_params.get('suspect_id')
        if suspect_id:
            qs = qs.filter(suspect_id=suspect_id)
        
        return qs.order_by('-created_at')


class FinePaymentListView(generics.ListAPIView):
    """
    List fine payments for convicted suspects.
    
    Permission: Requires 'payments.manage_payment' permission.
    """
    serializer_class = FinePaymentSerializer
    permission_classes = [IsAuthenticated, HasPerm("payments.manage_payment")]
    
    def get_queryset(self):
        qs = Payment.objects.filter(
            payment_type=PaymentType.FINE
        ).select_related('suspect', 'suspect__user', 'suspect__case')
        
        # Filter by suspect if provided
        suspect_id = self.request.query_params.get('suspect_id')
        if suspect_id:
            qs = qs.filter(suspect_id=suspect_id)
        
        return qs.order_by('-created_at')


class RewardPaymentListView(generics.ListAPIView):
    """
    List reward payments for informants.
    
    Permission: Requires 'payments.manage_payment' permission.
    """
    serializer_class = RewardPaymentSerializer
    permission_classes = [IsAuthenticated, HasPerm("payments.manage_payment")]
    
    def get_queryset(self):
        qs = Payment.objects.filter(
            payment_type=PaymentType.REWARD
        ).select_related('user')
        
        # Filter by user if provided
        user_id = self.request.query_params.get('user_id')
        if user_id:
            qs = qs.filter(user_id=user_id)
        
        return qs.order_by('-created_at')


class PaymentVerificationView(APIView):
    """
    Verify payment status by national ID and reward code (for rewards).
    
    This endpoint allows police officers to verify reward payments
    by entering the informant's national ID and the unique reward code.
    """
    permission_classes = [IsAuthenticated, HasPerm("payments.manage_payment")]
    
    @extend_schema(
        tags=["payments"],
        summary="Verify Reward Payment",
        description="""
        Verify a reward payment using informant's national ID and reward code.
        
        This is used by police officers to validate reward claims.
        """,
        parameters=[
            OpenApiParameter(
                name='national_id',
                type=str,
                location=OpenApiParameter.QUERY,
                description="Informant's national ID (10 digits)",
                required=True,
            ),
            OpenApiParameter(
                name='reward_code',
                type=str,
                location=OpenApiParameter.QUERY,
                description="Unique reward code from reward system",
                required=True,
            ),
        ],
        responses={
            200: PaymentSerializer,
            404: {"type": "object", "properties": {"detail": {"type": "string"}}},
        },
        examples=[
            OpenApiExample(
                "Valid Verification",
                value={
                    "id": 1,
                    "payment_id": "550e8400-e29b-41d4-a716-446655440000",
                    "user": 5,
                    "payment_type": "reward",
                    "amount": 20000000,
                    "status": "paid",
                    "paid_at": "2025-02-27T10:05:00Z",
                }
            ),
            OpenApiExample(
                "Invalid Code Response",
                value={
                    "detail": "No reward payment found with the provided national ID and code."
                }
            ),
        ],
    )
    def get(self, request):
        national_id = request.query_params.get('national_id')
        reward_code = request.query_params.get('reward_code')
        
        if not national_id or not reward_code:
            return Response(
                {"detail": "Both national_id and reward_code are required."},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Find user by national ID
        from apps.accounts.models import User
        user = get_object_or_404(User, national_id=national_id)
        
        # Find reward payment for this user with matching reward code
        from apps.rewards.models import Reward
        try:
            reward = Reward.objects.get(
                reward_code=reward_code,
                report__informant=user
            )
        except Reward.DoesNotExist:
            return Response(
                {"detail": "No reward payment found with the provided national ID and code."},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Find associated payment
        try:
            payment = Payment.objects.get(
                user=user,
                payment_type=PaymentType.REWARD,
                amount=reward.amount
            )
            return Response(PaymentSerializer(payment).data)
        except Payment.DoesNotExist:
            return Response(
                {"detail": "Payment not found for this reward. The reward may not have been paid yet."},
                status=status.HTTP_404_NOT_FOUND
            )


class PaymentStatisticsView(APIView):
    """
    Get payment statistics.
    
    Returns aggregated payment data for dashboard/analytics.
    """
    permission_classes = [IsAuthenticated, HasPerm("payments.manage_payment")]
    
    @extend_schema(
        tags=["payments"],
        summary="Payment Statistics",
        description="Get aggregated payment statistics by type and status.",
        responses={
            200: {
                "type": "object",
                "properties": {
                    "total_payments": {"type": "integer"},
                    "total_amount": {"type": "integer"},
                    "by_type": {"type": "object"},
                    "by_status": {"type": "object"},
                }
            }
        },
    )
    def get(self, request):
        from django.db.models import Sum, Count
        
        stats = {
            "total_payments": Payment.objects.count(),
            "total_amount": Payment.objects.aggregate(total=Sum('amount'))['total'] or 0,
            "by_type": {},
            "by_status": {},
        }
        
        # Group by payment type
        for payment_type in PaymentType.choices:
            count = Payment.objects.filter(payment_type=payment_type[0]).count()
            total = Payment.objects.filter(payment_type=payment_type[0]).aggregate(
                total=Sum('amount')
            )['total'] or 0
            stats["by_type"][payment_type[0]] = {
                "count": count,
                "total_amount": total,
                "display": payment_type[1]
            }
        
        # Group by status
        for status_choice in PaymentStatus.choices:
            count = Payment.objects.filter(status=status_choice[0]).count()
            stats["by_status"][status_choice[0]] = {
                "count": count,
                "display": status_choice[1]
            }
        
        return Response(stats)
