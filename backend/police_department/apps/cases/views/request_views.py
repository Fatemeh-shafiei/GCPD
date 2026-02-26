from django.core.exceptions import ValidationError

from rest_framework import generics, permissions, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response

from cases.models import ComplainantRequest
from cases.permissions import IsCadet, IsOwnerOrReadOnly
from cases.serializers.request_serializers import (
    ComplainantRequestCreateSerializer,
    ComplainantRequestListSerializer,
    ComplainantRequestDetailSerializer,
    ComplainantRequestUpdateSerializer,
)


class CaseComplainantRequestCreateView(generics.CreateAPIView):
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

    def create(self, request, *args, **kwargs):
        """
        Handle ValidationError from model/serializer clean methods.
        """
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            self.perform_create(serializer)
        except ValidationError as exc:
            detail = getattr(exc, "message_dict", None) or getattr(
                exc, "messages", None
            ) or str(exc)
            return Response({"detail": detail}, status=status.HTTP_400_BAD_REQUEST)

        headers = self.get_success_headers(serializer.data)
        return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)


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


class ComplainantRequestListView(generics.ListAPIView):
    """
    List all complainant requests.

    Restricted to admin users.
    """

    permission_classes = [permissions.IsAuthenticated, IsAdminUser]
    serializer_class = ComplainantRequestListSerializer

    def get_queryset(self):
        """
        Return all requests with related objects optimized.
        """
        return ComplainantRequest.objects.all().select_related(
            "requester", "assigned_cadet", "case"
        )


class ComplainantRequestDetailView(generics.RetrieveAPIView):
    """
    Retrieve a single complainant request.

    Access rules:
    - Request owner (requester) can view.
    - Cadets can view any request (for review).
    - Admin users can view all.
    """

    permission_classes = [permissions.IsAuthenticated]
    serializer_class = ComplainantRequestDetailSerializer
    queryset = ComplainantRequest.objects.select_related(
        "requester", "assigned_cadet", "case"
    )

    def get_object(self):
        """
        Enforce object-level permissions based on ownership, cadet role, or admin.
        """
        obj = super().get_object()
        request = self.request
        user = request.user

        # Admin users can always view
        if user.is_staff:
            return obj

        # Cadets can view for review
        if IsCadet().has_permission(request, self):
            return obj

        # Owner-based check using IsOwnerOrReadOnly
        if IsOwnerOrReadOnly().has_object_permission(request, self, obj):
            return obj

        raise PermissionDenied(
            "You do not have permission to view this complainant request."
        )


class ComplainantRequestReviewView(generics.UpdateAPIView):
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
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)

        try:
            self.perform_update(serializer)
        except ValidationError as exc:
            detail = getattr(exc, "message_dict", None) or getattr(
                exc, "messages", None
            ) or str(exc)
            return Response({"detail": detail}, status=status.HTTP_400_BAD_REQUEST)

        return Response(serializer.data, status=status.HTTP_200_OK)

