from rest_framework.generics import CreateAPIView, RetrieveUpdateAPIView, get_object_or_404, ListAPIView, RetrieveAPIView
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, permissions
from django.core.exceptions import ValidationError as DjangoValidationError
from django.contrib.auth import get_user_model
from django.db.models import Q
from drf_spectacular.utils import extend_schema, extend_schema_view, OpenApiParameter, OpenApiExample
from .models import Complaint
from .serializers import (
    ComplaintSerializer,
    ComplaintCadetReviewSerializer,
    ComplaintOfficerReviewSerializer,
    ComplaintResubmissionSerializer,
)
from apps.accounts.permissions import HasPerm, HasStaffOrPerm

User = get_user_model()


def _is_officer_user(user) -> bool:
    """True if user is an officer (reviewing officer) and not a cadet."""
    role_name = (
        getattr(getattr(user, "main_role", None), "name", "") or ""
    ).lower()
    return "officer" in role_name and "cadet" not in role_name


@extend_schema(
    tags=["complaints"],
    summary="List or Create Complaints",
    description="""
    **GET**: List complaints where authenticated user is submitter or a complainant.
    
    **POST**: Create a new complaint. Submitter is set from authenticated user.
    A random cadet and officer are assigned automatically on creation.
    
    **Complaint Process:**
    1. User submits complaint
    2. Cadet reviews (approve → officer, return → user)
    3. Officer reviews (approve → case created, return → cadet)
    4. If returned 3 times, complaint is discarded
    """,
    request=ComplaintSerializer,
    responses={
        200: ComplaintSerializer(many=True),
        201: ComplaintSerializer,
        400: {"type": "object", "properties": {"errors": {"type": "object"}}},
        401: {"type": "object", "properties": {"detail": {"type": "string"}}},
    },
    examples=[
        OpenApiExample(
            "Create Complaint Request",
            request_only=True,
            value={
                "text": "My neighbor stole my bicycle on February 20th at 10 PM.",
                "location": "Tehran, District 5, Street X, Alley Y",
                "occurred_at": "2025-02-20T22:00:00Z",
                "complainant_national_ids": ["1234567890", "0987654321"]
            }
        ),
        OpenApiExample(
            "Create Complaint Response",
            response_only=True,
            value={
                "id": 1,
                "submitter": "user123",
                "text": "My neighbor stole my bicycle...",
                "location": "Tehran, District 5...",
                "status": "pending",
                "status_display": "pending_review",
                "rejection_count": 0,
                "rejection_notes": "",
                "created_at": "2025-02-27T10:00:00Z"
            }
        ),
        OpenApiExample(
            "Error - Invalid National ID",
            response_only=True,
            value={
                "errors": {
                    "complainant_national_ids": ["Unknown national IDs: ['1234567890']"]
                }
            }
        ),
    ],
)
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
        # Serializer creates complaint and assigns cadet/officer (excluding submitter and complainants)
        serializer.save()


@extend_schema_view(
    update=extend_schema(
        tags=["complaints"],
        summary="Replace complaint details",
        description="Replace an existing complaint record when the caller is allowed to edit it.",
    ),
    partial_update=extend_schema(
        tags=["complaints"],
        summary="Update complaint details",
        description="Partially update an existing complaint record when the caller is allowed to edit it.",
    ),
)
class ComplaintDetailView(RetrieveUpdateAPIView):
    """
    Retrieve or update a complaint detail.
    """
    queryset = Complaint.objects.all()
    serializer_class = ComplaintSerializer
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        tags=["complaints"],
        summary="Get Complaint Details",
        description="Retrieve details of a specific complaint by ID.",
        parameters=[
            OpenApiParameter(
                name='pk',
                type=int,
                location=OpenApiParameter.PATH,
                description="Complaint ID",
                required=True,
            )
        ],
        responses={
            200: ComplaintSerializer,
            404: {"type": "object", "properties": {"detail": {"type": "string"}}},
        },
    )
    def get(self, request, *args, **kwargs):
        return self.retrieve(request, *args, **kwargs)

    def get_object(self):
        queryset = self.get_queryset()
        obj = get_object_or_404(queryset, pk=self.kwargs["pk"])
        self.check_object_permissions(self.request, obj)
        return obj


@extend_schema(
    tags=["complaints"],
    summary="List Assigned Complaints",
    description="List complaints assigned to the authenticated user (cadet or officer).",
    responses={
        200: ComplaintSerializer(many=True),
        401: {"type": "object", "properties": {"detail": {"type": "string"}}},
    },
)
class AssignedComplaintListView(ListAPIView):
    """
    List complaints assigned to the authenticated user (cadet or officer).
    GET: Officers only see complaints in UNDER_OFFICER_REVIEW assigned to them.
         Cadets see complaints assigned to them as cadet or officer.
    """
    serializer_class = ComplaintSerializer
    permission_classes = [permissions.IsAuthenticated, HasPerm("complaints.review_complaint")]

    def get_queryset(self):
        user = self.request.user
        if _is_officer_user(user):
            return Complaint.objects.filter(
                assigned_officer=user,
                status=Complaint.Status.UNDER_OFFICER_REVIEW,
            ).order_by('-created_at')
        return Complaint.objects.filter(
            Q(assigned_cadet=user) | Q(assigned_officer=user)
        ).order_by('-created_at')


@extend_schema(
    tags=["complaints"],
    summary="Get assigned complaint details",
    description="Retrieve one complaint currently assigned to the authenticated cadet or officer.",
)
class AssignedComplaintDetailView(RetrieveAPIView):
    """
    Retrieve a specific complaint assigned to the authenticated user (cadet or officer).
    GET: Officers only see complaints in UNDER_OFFICER_REVIEW assigned to them.
    """
    serializer_class = ComplaintSerializer
    permission_classes = [permissions.IsAuthenticated, HasPerm("complaints.review_complaint")]

    def get_queryset(self):
        user = self.request.user
        if _is_officer_user(user):
            return Complaint.objects.filter(
                assigned_officer=user,
                status=Complaint.Status.UNDER_OFFICER_REVIEW,
            )
        return Complaint.objects.filter(
            Q(assigned_cadet=user) | Q(assigned_officer=user)
        )


@extend_schema(
    tags=["complaints"],
    summary="List all complaints",
    description="List all complaints in the system for staff/admin users or roles with complaint view access.",
    responses={
        200: ComplaintSerializer(many=True),
        401: {"type": "object", "properties": {"detail": {"type": "string"}}},
        403: {"type": "object", "properties": {"detail": {"type": "string"}}},
    },
)
class AllComplaintListView(ListAPIView):
    serializer_class = ComplaintSerializer
    permission_classes = [
        permissions.IsAuthenticated,
        HasStaffOrPerm("complaints.view_complaint"),
    ]

    def get_queryset(self):
        return Complaint.objects.all().order_by("-created_at")

@extend_schema(
    tags=["complaints"],
    summary="Cadet Review Complaint",
    description="""
    Cadet review endpoint for complaints.
    
    **Cadet can either:**
    - **Approve**: Forward to officer (status → under_officer_review)
    - **Return**: Send back to complainant with note (status → returned_to_complainant)
    
    If rejection_count reaches 3, complaint is auto-discarded.
    
    **Status Transitions:**
    - pending → under_cadet_review (automatic)
    - under_cadet_review → under_officer_review (approve)
    - under_cadet_review → returned_to_complainant (return)
    - returned_to_complainant → under_cadet_review (resubmit)
    - returned_to_complainant → discarded (after 3 returns)
    """,
    request=ComplaintCadetReviewSerializer,
    responses={
        200: {"type": "object", "properties": {
            "message": {"type": "string"},
            "status": {"type": "string"},
            "rejection_count": {"type": "integer"}
        }},
        400: {"type": "object", "properties": {"error": {"type": "string"}}},
        403: {"type": "object", "properties": {"error": {"type": "string"}}},
        404: {"type": "object", "properties": {"detail": {"type": "string"}}},
    },
    examples=[
        OpenApiExample(
            "Approve Complaint",
            request_only=True,
            value={"action": "approve"}
        ),
        OpenApiExample(
            "Return Complaint",
            request_only=True,
            value={
                "action": "return",
                "rejection_note": "Please provide more details about the incident location."
            }
        ),
        OpenApiExample(
            "Approval Response",
            response_only=True,
            value={
                "message": "Complaint approved and forwarded to officer.",
                "status": "under_officer_review"
            }
        ),
        OpenApiExample(
            "Return Response",
            response_only=True,
            value={
                "message": "Complaint returned to complainant.",
                "status": "returned_to_complainant",
                "rejection_count": 1
            }
        ),
        OpenApiExample(
            "Discarded Response",
            response_only=True,
            value={
                "message": "Complaint discarded after maximum rejections.",
                "rejection_count": 3
            }
        ),
    ],
)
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


@extend_schema(
    tags=["complaints"],
    summary="Officer Review Complaint",
    description="""
    Officer review endpoint for complaints.
    
    **Officer can either:**
    - **Approve**: Convert to case (status → case_created)
    - **Return**: Send back to cadet with note (status → under_cadet_review)
    
    Note: Officer returns to cadet, not directly to complainant.
    """,
    request=ComplaintOfficerReviewSerializer,
    responses={
        200: {"type": "object", "properties": {
            "message": {"type": "string"},
            "status": {"type": "string"},
            "rejection_count": {"type": "integer"}
        }},
        400: {"type": "object", "properties": {"error": {"type": "string"}}},
        403: {"type": "object", "properties": {"error": {"type": "string"}}},
    },
    examples=[
        OpenApiExample(
            "Approve Complaint",
            request_only=True,
            value={"action": "approve"}
        ),
        OpenApiExample(
            "Return to Cadet",
            request_only=True,
            value={
                "action": "return",
                "rejection_note": "Need more evidence before proceeding."
            }
        ),
        OpenApiExample(
            "Approval Response",
            response_only=True,
            value={
                "message": "Complaint approved and converted to case.",
                "status": "case_created"
            }
        ),
    ],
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


@extend_schema(
    tags=["complaints"],
    summary="Resubmit Complaint",
    description="""
    Complainant resubmit endpoint after complaint is returned.
    
    **GET**: Retrieve complaint with rejection notes for editing.
    
    **POST**: Submit the edited complaint (transitions back to under_cadet_review).
    
    Only the original submitter or complainants can resubmit.
    """,
    request=ComplaintResubmissionSerializer,
    responses={
        200: ComplaintSerializer,
        400: {"type": "object", "properties": {"error": {"type": "string"}}},
        403: {"type": "object", "properties": {"error": {"type": "string"}}},
    },
    examples=[
        OpenApiExample(
            "Resubmit Request",
            request_only=True,
            value={
                "text": "Updated complaint text with more details...",
                "location": "Updated location",
                "occurred_at": "2025-02-20T22:00:00Z"
            }
        ),
        OpenApiExample(
            "Resubmit Response",
            response_only=True,
            value={
                "id": 1,
                "status": "under_cadet_review",
                "status_display": "under_review",
                "rejection_count": 1
            }
        ),
    ],
)
class ComplaintResubmissionView(APIView):
    """
    Complainant resubmit endpoint.
    After a complaint is returned to complainant, they can fix and resubmit.
    GET: Retrieve complaint with rejection notes for editing
    POST: Submit the edited complaint
    """
    permission_classes = [permissions.IsAuthenticated, HasPerm("complaints.edit_complaint")]
    serializer_class = ComplaintResubmissionSerializer

    def get(self, request, *args, **kwargs):
        """Get complaint details with rejection notes for editing."""
        pk = self.kwargs.get("pk")
        complaint = get_object_or_404(Complaint, pk=pk)

        # Check if user is the submitter or a complainant
        if complaint.submitter != request.user and not complaint.complainants.filter(pk=request.user.pk).exists():
            return Response(
                {"error": "Only the submitter or complainants can access this complaint."},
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

        serializer = ComplaintResubmissionSerializer(complaint)
        return Response(serializer.data)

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
