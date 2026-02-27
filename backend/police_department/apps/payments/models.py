import uuid
from django.db import models
from django.conf import settings
from django.utils import timezone
from django.core.exceptions import ValidationError


class PaymentType(models.TextChoices):
    """Type of payment."""
    BAIL = "bail", "Bail (وثیقه)"
    FINE = "fine", "Fine (جریمه)"
    REWARD = "reward", "Reward (پاداش)"


class PaymentGateway(models.TextChoices):
    """Supported payment gateways."""
    ZARINPAL = "zarinpal", "Zarinpal"
    IDPAY = "idpay", "IDPay"
    BITPAY = "bitpay", "BitPay"


class PaymentStatus(models.TextChoices):
    """Payment status choices."""
    PENDING = "pending", "Pending"
    PAID = "paid", "Paid"
    FAILED = "failed", "Failed"
    CANCELLED = "cancelled", "Cancelled"


class Payment(models.Model):
    """
    Payment model for handling bail, fine, and reward payments.
    
    Supports multiple payment gateways (Zarinpal, IDPay, BitPay).
    Tracks payment status and gateway authority codes.
    """
    id = models.BigAutoField(primary_key=True)
    
    # Unique payment identifier
    payment_id = models.UUIDField(
        default=uuid.uuid4,
        editable=False,
        unique=True,
        db_index=True,
        verbose_name="Payment ID"
    )
    
    # Related suspect (for bail/fine) or user (for reward)
    suspect = models.ForeignKey(
        'cases.Suspect',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='payments',
        verbose_name="Suspect"
    )
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='payments',
        verbose_name="User"
    )
    
    # Payment type and amount
    payment_type = models.CharField(
        max_length=20,
        choices=PaymentType.choices,
        verbose_name="Payment Type"
    )
    
    amount = models.BigIntegerField(
        verbose_name="Amount (Rials)"
    )
    
    description = models.TextField(
        blank=True,
        default="",
        verbose_name="Description"
    )
    
    # Gateway information
    gateway = models.CharField(
        max_length=20,
        choices=PaymentGateway.choices,
        null=True,
        blank=True,
        verbose_name="Payment Gateway"
    )
    
    authority = models.CharField(
        max_length=100,
        blank=True,
        default="",
        verbose_name="Gateway Authority Code"
    )
    
    ref_id = models.CharField(
        max_length=100,
        blank=True,
        default="",
        verbose_name="Gateway Reference ID"
    )
    
    status = models.CharField(
        max_length=20,
        choices=PaymentStatus.choices,
        default=PaymentStatus.PENDING,
        db_index=True,
        verbose_name="Status"
    )
    
    # Callback URL for gateway redirect
    callback_url = models.URLField(
        default="http://localhost:3000/payment/callback",
        verbose_name="Callback URL"
    )
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Created At")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Updated At")
    paid_at = models.DateTimeField(null=True, blank=True, verbose_name="Paid At")
    
    class Meta:
        db_table = "payments_payment"
        verbose_name = "Payment"
        verbose_name_plural = "Payments"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['payment_id']),
            models.Index(fields=['status']),
            models.Index(fields=['payment_type']),
            models.Index(fields=['suspect', 'status']),
            models.Index(fields=['user', 'status']),
        ]
        permissions = [
            ("create_payment", "Can create payment"),
            ("manage_payment", "Can manage payments (verify/cancel)"),
            ("access_payment_gateway", "Can access payment gateway"),
        ]
    
    def __str__(self):
        return f"Payment #{self.id} - {self.get_payment_type_display()} - {self.amount:,} Rials ({self.status})"
    
    def clean(self):
        super().clean()
        
        if self.amount is not None and self.amount <= 0:
            raise ValidationError({"amount": "Payment amount must be positive."})
        
        if not self.suspect_id and not self.user_id:
            raise ValidationError("At least one of suspect or user must be set.")
        
        if self.suspect_id and self.payment_type == PaymentType.REWARD:
            raise ValidationError({"payment_type": "Reward payments cannot be linked to suspects."})
        
        if self.user_id and self.payment_type in [PaymentType.BAIL, PaymentType.FINE]:
            raise ValidationError({"payment_type": "Bail/Fine payments must be linked to a suspect."})
    
    def mark_as_paid(self, ref_id=None):
        """Mark payment as paid and record payment timestamp."""
        self.status = PaymentStatus.PAID
        self.paid_at = timezone.now()
        if ref_id:
            self.ref_id = ref_id
        self.save(update_fields=['status', 'paid_at', 'ref_id', 'updated_at'])
    
    def mark_as_failed(self):
        """Mark payment as failed."""
        self.status = PaymentStatus.FAILED
        self.save(update_fields=['status', 'updated_at'])
    
    def mark_as_cancelled(self):
        """Mark payment as cancelled."""
        self.status = PaymentStatus.CANCELLED
        self.save(update_fields=['status', 'updated_at'])
    
    def get_payment_url(self):
        """
        Generate payment URL based on gateway.
        In production, this would call gateway API to get actual payment URL.
        """
        if self.gateway == PaymentGateway.ZARINPAL:
            return f"https://www.zarinpal.com/pg/StartPay/{self.authority}"
        elif self.gateway == PaymentGateway.IDPAY:
            return f"https://idpay.ir/p/ws/{self.authority}"
        elif self.gateway == PaymentGateway.BITPAY:
            return f"https://bitpay.ir/payment/{self.authority}"
        return None
    
    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class PaymentVerification(models.Model):
    """
    Track payment verification attempts and responses from gateway.
    """
    payment = models.ForeignKey(
        Payment,
        on_delete=models.CASCADE,
        related_name='verifications',
        verbose_name="Payment"
    )
    
    gateway_response = models.JSONField(
        default=dict,
        blank=True,
        verbose_name="Gateway Response"
    )
    
    verified_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Verified At"
    )
    
    success = models.BooleanField(
        default=False,
        verbose_name="Success"
    )
    
    error_message = models.TextField(
        blank=True,
        default="",
        verbose_name="Error Message"
    )
    
    class Meta:
        db_table = "payments_paymentverification"
        verbose_name = "Payment Verification"
        verbose_name_plural = "Payment Verifications"
        ordering = ['-verified_at']
    
    def __str__(self):
        return f"Verification for Payment #{self.payment_id} - {'Success' if self.success else 'Failed'}"
