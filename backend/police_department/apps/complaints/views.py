from rest_framework.generics import CreateAPIView, RetrieveUpdateAPIView, get_object_or_404, ListAPIView
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, permissions
from django.core.exceptions import ValidationError as DjangoValidationError
from django.contrib.auth import get_user_model
from django.db.models import Q

from .models import Complaint
from .serializers import (
    ComplaintSerializer,
    ComplaintCadetReviewSerializer,
    ComplaintOfficerReviewSerializer,
    ComplaintResubmissionSerializer,
)
from apps.accounts.permissions import HasPerm

User = get_user_model()


def _get_random_cadet():
    """Get a random user with cadet role."""
    cadets = User.objects.filter(groups__name__icontains="cadet", is_active=True)
    if cadets.exists():
        return cadets.order_by("?").first()
    return None


def _get_random_officer():
    """Get a random user with officer role."""
    officers = User.objects.filter(
        Q(groups__name__icontains="officer") | Q(groups__name__icontains="police"),
        is_active=True
    )
    if officers.exists():
        return officers.order_by("?").first()
    return None


class ComplaintCreateListView(CreateAPIView, ListAPIView):
    """
    List complaints or create a new complaint.
    GET: List complaints where authenticated user is submitter or a complainant
    POST: Create a new complaint (submitter is set from authenticated user)
    A random cadet and officer are assigned automatically on creation.
    """
    serializer_class = ComplaintSerializer
    permission_classes = [permissions.IsAuthenticated, HasPerm("complaints.submit_complaint")]

    def get_queryset(self):
        user = self.request.user
        # Return complaints where user is either submitter or a complainant
        return Complaint.objects.filter(
            Q(submitter=user) | Q(complainants=user)
        ).distinct().order_by('-created_at')

    def perform_create(self, serializer):
        # Assign random cadet and officer
        assigned_cadet = _get_random_cadet()
        assigned_officer = _get_random_officer()
        serializer.save(
            assigned_cadet=assigned_cadet,
            assigned_officer=assigned_officer
        )


class ComplaintDetailView(RetrieveUpdateAPIView):
    """
    Retrieve or update a complaint detail.
    """
    queryset = Complaint.objects.all()
    serializer_class = ComplaintSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        queryset = self.get_queryset()
        obj = get_object_or_404(queryset, pk=self.kwargs["pk"])
        self.check_object_permissions(self.request, obj)
        return obj

class ComplaintCadetReviewView(APIView):
    """
    Cadet review endpoint.
    Cadet can either:
    - Approve: forward to officer (status -> under_officer_review)
    - Return: send back to complainant with note (status -> returned_to_complainant)

    If rejection_count reaches 3, complaint is auto-discarded.
    """
    permission_classes = [permissions.IsAuthenticated, HasPerm("complaints.review_complaint")]
    serializer_class = ComplaintCadetReviewSerializer

    def post(self, request, *args, **kwargs):
        pk = self.kwargs.get("pk")
        complaint = get_object_or_404(Complaint, pk=pk)

        # Check if user is the assigned cadet
        if not complaint.assigned_cadet or complaint.assigned_cadet != request.user:
            # Allow if user has review_complaint permission and is in cadet group
            if not request.user.groups.filter(name__icontains="cadet").exists():
                return Response(
                    {"error": "Only assigned cadet can review this complaint."},
                    status=status.HTTP_403_FORBIDDEN,
                )

        # Check current status
        if complaint.status not in [
            Complaint.Status.PENDING,
            Complaint.Status.UNDER_CADET_REVIEW,
            Complaint.Status.RETURNED_TO_COMPLAINANT,
        ]:
            return Response(
                {"error": f"Complaint is not in a state for cadet review. Current status: {complaint.status}"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Check if complaint is discarded
        if complaint.is_discarded():
            return Response(
                {"error": "This complaint has been discarded and cannot be reviewed."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = ComplaintCadetReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        action = serializer.validated_data["action"]
        rejection_note = serializer.validated_data.get("rejection_note", "")

        # If complaint is pending, transition to under_cadet_review first
        if complaint.status == Complaint.Status.PENDING:
            try:
                complaint.transition_to(Complaint.Status.UNDER_CADET_REVIEW)
            except DjangoValidationError as e:
                return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

        try:
            if action == "approve":
                # Forward to officer
                if not complaint.assigned_officer:
                    return Response(
                        {"error": "No officer assigned to this complaint."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )
                complaint.transition_to(Complaint.Status.UNDER_OFFICER_REVIEW)
            else:  # return
                complaint.transition_to(
                    Complaint.Status.RETURNED_TO_COMPLAINANT,
                    rejection_note=rejection_note,
                )
                # Check if auto-discarded
                if complaint.status == Complaint.Status.DISCARDED:
                    return Response(
                        {
                            "message": "Complaint discarded after maximum rejections.",
                            "rejection_count": complaint.rejection_count,
                        },
                        status=status.HTTP_200_OK,
                    )
        except DjangoValidationError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(
            {
                "message": f"Complaint {action}ed successfully.",
                "status": complaint.status,
                "rejection_count": complaint.rejection_count,
            },
            status=status.HTTP_200_OK,
        )


class ComplaintOfficerReviewView(APIView):
    """
    Officer review endpoint.
    Officer can either:
    - Approve: convert to case (status -> case_created)
    - Return: send back to cadet with note (status -> under_cadet_review)

    If rejection_count reaches 3, complaint is auto-discarded.
    """
    permission_classes = [permissions.IsAuthenticated, HasPerm("complaints.review_complaint")]
    serializer_class = ComplaintOfficerReviewSerializer

    def post(self, request, *args, **kwargs):
        pk = self.kwargs.get("pk")
        complaint = get_object_or_404(Complaint, pk=pk)

        # Check if user is the assigned officer
        if not complaint.assigned_officer or complaint.assigned_officer != request.user:
            # Allow if user has review_complaint permission and is in officer group
            if not request.user.groups.filter(name__icontains="officer").exists() or request.user.groups.filter(name__icontains="police").exists():
                return Response(
                    {"error": "Only assigned officer can review this complaint."},
                    status=status.HTTP_403_FORBIDDEN,
                )

        # Check current status
        if complaint.status != Complaint.Status.UNDER_OFFICER_REVIEW:
            return Response(
                {"error": f"Complaint is not in a state for officer review. Current status: {complaint.status}"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Check if complaint is discarded
        if complaint.is_discarded():
            return Response(
                {"error": "This complaint has been discarded and cannot be reviewed."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = ComplaintOfficerReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        action = serializer.validated_data["action"]
        rejection_note = serializer.validated_data.get("rejection_note", "")

        try:
            if action == "approve":
                # Convert to case (for now just change status)
                # TODO: Create actual Case object when Case model exists
                complaint.transition_to(Complaint.Status.CASE_CREATED)
                return Response(
                    {
                        "message": "Complaint approved and converted to case.",
                        "status": complaint.status,
                    },
                    status=status.HTTP_200_OK,
                )
            else:  # return
                complaint.transition_to(
                    Complaint.Status.UNDER_CADET_REVIEW,
                    rejection_note=rejection_note,
                )
        except DjangoValidationError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(
            {
                "message": f"Complaint returned to cadet.",
                "status": complaint.status,
                "rejection_count": complaint.rejection_count,
            },
            status=status.HTTP_200_OK,
        )


class ComplaintResubmissionView(APIView):
    """
    Complainant resubmit endpoint.
    After a complaint is returned to complainant, they can fix and resubmit.
    """
    permission_classes = [permissions.IsAuthenticated, HasPerm("complaints.edit_complaint")]
    serializer_class = ComplaintResubmissionSerializer

    def post(self, request, *args, **kwargs):
        pk = self.kwargs.get("pk")
        complaint = get_object_or_404(Complaint, pk=pk)

        # Check if user is the submitter or a complainant
        if complaint.submitter != request.user and not complaint.complainants.filter(pk=request.user.pk).exists():
            return Response(
                {"error": "Only the submitter or complainants can resubmit this complaint."},
                status=status.HTTP_403_FORBIDDEN,
            )

        # Check current status
        if complaint.status != Complaint.Status.RETURNED_TO_COMPLAINANT:
            return Response(
                {"error": f"Complaint is not in a state for resubmission. Current status: {complaint.status}"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Check if complaint is discarded
        if complaint.is_discarded():
            return Response(
                {"error": "This complaint has been discarded and cannot be resubmitted."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = ComplaintResubmissionSerializer(data=request.data, instance=complaint)
        serializer.is_valid(raise_exception=True)
        serializer.save()

        # Transition back to cadet review
        try:
            complaint.transition_to(Complaint.Status.UNDER_CADET_REVIEW)
        except DjangoValidationError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(
            {
                "message": "Complaint resubmitted successfully.",
                "status": complaint.status,
            },
            status=status.HTTP_200_OK,
        )
