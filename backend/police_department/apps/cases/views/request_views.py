from django.core.exceptions import ValidationError

from rest_framework import generics, permissions, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema, extend_schema_view

from apps.accounts.models import User
from apps.cases.models import ComplainantRequest
from apps.cases.permissions import IsCadet, IsOwnerOrReadOnly, CanViewAllRequests
from apps.cases.serializers.request_serializers import (
    ComplainantRequestCreateSerializer,
    ComplainantRequestListSerializer,
    ComplainantRequestDetailSerializer,
    ComplainantRequestUpdateSerializer,
)


class ValidationErrorResponseMixin:
    """
    Mixin providing a helper for returning consistent ValidationError responses.
    """

    @staticmethod
    def build_validation_error_response(exc: ValidationError):
        detail = getattr(exc, "message_dict", None) or getattr(
            exc, "messages", None
        ) or str(exc)
        return Response({"detail": detail}, status=status.HTTP_400_BAD_REQUEST)


@extend_schema_view(
    create=extend_schema(
        tags=["cases"],
        summary="Request complainant access",
        description="Submit a request to be added as a complainant on a public case.",
    ),
)
class CaseComplainantRequestCreateView(ValidationErrorResponseMixin, generics.CreateAPIView):
    """
    Create a new complainant request for a given case.

    The current authenticated user becomes the requester. Validation ensures:
    - Case exists and is public.
    - User is not already a complainant.
    - No existing pending request for the same case and user.
    """

    permission_classes = [permissions.IsAuthenticated]
    serializer_class = ComplainantRequestCreateSerializer

    def get_serializer_context(self):
        """
        Inject `case_id` into serializer context.
        """
        context = super().get_serializer_context()
        context["case_id"] = self.kwargs.get("case_id")
        return context

    def perform_create(self, serializer):
        """
        Assign a random cadet to the request.
        """
        # Find a random active cadet
        cadet = User.objects.filter(
            main_role__group__permissions__codename='review_complainant_request',
            is_active=True
        ).order_by('?').first()

        if not cadet:
            raise ValidationError(
                "No reviewer available to review requests. Please try again later."
            )

        # Add cadet to context so serializer can use it
        serializer.context['assigned_cadet'] = cadet
        serializer.save()

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            self.perform_create(serializer)  
        except ValidationError as exc:
            return self.build_validation_error_response(exc)

        headers = self.get_success_headers(serializer.data)
        return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)


@extend_schema_view(
    list=extend_schema(
        tags=["cases"],
        summary="List my complainant requests",
        description="Return complainant-access requests created by the authenticated user.",
    ),
)
class MyComplainantRequestListView(generics.ListAPIView):
    """
    List complainant requests created by the current user.
    """

    permission_classes = [permissions.IsAuthenticated]
    serializer_class = ComplainantRequestListSerializer

    def get_queryset(self):
        """
        Filter requests by current user as requester.
        """
        user = self.request.user
        return (
            ComplainantRequest.objects.filter(requester=user)
            .select_related("requester", "assigned_cadet", "case")
            .order_by("-created_at")
        )


@extend_schema_view(
    list=extend_schema(
        tags=["cases"],
        summary="List pending complainant requests",
        description="Return complainant-access requests that are waiting for cadet review.",
    ),
)
class PendingComplainantRequestListView(generics.ListAPIView):
    """
    List pending complainant requests for cadet review.

    Only cadets can access this endpoint.
    """

    permission_classes = [permissions.IsAuthenticated, IsCadet]
    serializer_class = ComplainantRequestListSerializer

    def get_queryset(self):
        """
        Return pending requests ordered by oldest first.
        """
        return (
            ComplainantRequest.objects.filter(
                status=ComplainantRequest.Status.PENDING
            )
            .select_related("requester", "assigned_cadet", "case")
            .order_by("created_at")
        )


@extend_schema_view(
    list=extend_schema(
        tags=["cases"],
        summary="List all complainant requests",
        description="Return all complainant-access requests for users with global request visibility permissions.",
    ),
)
class ComplainantRequestListView(generics.ListAPIView):
    """
    List all complainant requests.

    Restricted to users with `CanViewAllRequests` permission.
    """

    permission_classes = [permissions.IsAuthenticated, CanViewAllRequests]
    serializer_class = ComplainantRequestListSerializer

    def get_queryset(self):
        """
        Return all requests with related objects optimized.
        """
        return ComplainantRequest.objects.all().select_related(
            "requester", "assigned_cadet", "case"
        )


@extend_schema_view(
    retrieve=extend_schema(
        tags=["cases"],
        summary="Get complainant request details",
        description="Retrieve one complainant-access request if the caller is allowed to view it.",
    ),
)
class ComplainantRequestDetailView(generics.RetrieveAPIView):
    """
    Retrieve a single complainant request.

    Access rules:
    - Request owner (requester) can view.
    - Cadets can view pending or assigned requests.
    - Police personnel involved in the underlying case can view.
    - Users with `CanViewAllRequests` permission can view all.
    """

    permission_classes = [permissions.IsAuthenticated]
    serializer_class = ComplainantRequestDetailSerializer
    queryset = ComplainantRequest.objects.select_related(
        "requester", "assigned_cadet", "case"
    )

    def get_object(self):
        """
        Enforce object-level permissions based on ownership, cadet role,
        case involvement, or global view-all permission.
        """
        obj = super().get_object()
        request = self.request
        user = request.user

        # Users with global permission can always view
        if CanViewAllRequests().has_permission(request, self):
            return obj

        # Cadets can view only:
        # - Pending requests (for review)
        # - Requests already assigned to them
        if IsCadet().has_permission(request, self):
            if obj.status == ComplainantRequest.Status.PENDING:
                return obj
            if obj.assigned_cadet_id == user.id:
                return obj

        # Police personnel involved in the case can view
        case = obj.case
        if case is not None and user.is_authenticated:
            if user.id in {
                case.detective_id,
                case.sergeant_id,
                case.captain_id,
                case.police_officer_id,
                case.patrol_officer_id,
            }:
                return obj

        # Owner-based check using IsOwnerOrReadOnly
        if IsOwnerOrReadOnly().has_object_permission(request, self, obj):
            return obj

        raise PermissionDenied(
            "You do not have permission to view this complainant request."
        )


@extend_schema(
    tags=["cases"],
    summary="Review complainant request",
    description="Patch a complainant-access request to approve or reject it as the assigned cadet reviewer.",
)
class ComplainantRequestReviewView(ValidationErrorResponseMixin, generics.UpdateAPIView):
    """
    Review a complainant request (approve or reject).

    Only cadets can review requests. The serializer:
    - Ensures status transitions are valid.
    - Assigns the current user as `assigned_cadet`.
    - Calls model methods `approve()` or `reject()` accordingly.
    """

    permission_classes = [permissions.IsAuthenticated, IsCadet]
    serializer_class = ComplainantRequestUpdateSerializer
    queryset = ComplainantRequest.objects.select_related(
        "requester", "assigned_cadet", "case"
    )

    def patch(self, request, *args, **kwargs):
        """
        Handle partial updates with ValidationError handling.
        """
        partial = kwargs.pop("partial", False)
        instance = self.get_object()

        if instance.assigned_cadet_id != request.user.id:
            raise PermissionDenied("This request is assigned to another cadet.")
        
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)

        try:
            # Ensure the reviewing cadet is recorded
            serializer.save(assigned_cadet=self.request.user)
        except ValidationError as exc:
            return self.build_validation_error_response(exc)

        return Response(serializer.data, status=status.HTTP_200_OK)
