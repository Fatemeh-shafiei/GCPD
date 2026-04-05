from django.db.models import Q
from django.shortcuts import get_object_or_404
from apps.cases.utils import get_cases_visible_to_user, is_case_visible_to_user
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework.response import Response
from rest_framework import status
from apps.accounts.permissions import HasPerm
from .models import Evidence, Biological, EvidenceAttachment
from .serializers import (
    EvidenceCreateSerializer,
    EvidenceDetailSerializer,
    EvidenceUpdateSerializer,
    CoronerBiologicalEvidenceSerializer,
    CoronerAssignedEvidenceSerializer,
    EvidenceAttachmentSerializer,
)

from drf_spectacular.utils import extend_schema, extend_schema_view, OpenApiExample

@extend_schema(
    tags=["evidence"],
    summary="Create evidence",
    description=(
        "Register a new evidence record for a case. Supports biological, testimony, "
        "vehicle, identification, and other evidence payloads."
    ),
    request=EvidenceCreateSerializer,
    responses={201: EvidenceDetailSerializer},
    examples=[
        OpenApiExample(
            "Biological Evidence (JSON)",
            request_only=True,
            value={
                "evidence_type": "biological",
                "case": 1,
                "title": "Blood sample",
                "description": "Found at scene",
                "sample_type": "blood",
            },
        ),
        OpenApiExample(
            "Testimony Evidence (JSON)",
            request_only=True,
            value={
                "evidence_type": "testimony",
                "case": 1,
                "title": "Witness statement",
                "description": "Eyewitness account",
                "witness_id": 5,
                "transcript": "The suspect was wearing...",
            },
        ),
        OpenApiExample(
            "Vehicle Evidence (JSON)",
            request_only=True,
            value={
                "evidence_type": "vehicle",
                "case": 1,
                "title": "Suspect vehicle",
                "description": "Found near scene",
                "number": "ABC-1234",
                "is_license": True,
                "model": "Toyota Camry",
                "color": "Black",
            },
        ),
        OpenApiExample(
            "Identification Evidence (JSON)",
            request_only=True,
            value={
                "evidence_type": "identification",
                "case": 1,
                "title": "Found ID card",
                "description": "National ID found at scene",
                "document_type": "national_id",
                "key_values": {"name": "John Doe", "number": "123456"},
            },
        ),
        OpenApiExample(
            "Other Evidence (JSON)",
            request_only=True,
            value={
                "evidence_type": "other",
                "case": 1,
                "title": "Misc item",
                "description": "Description of the other evidence",
            },
        ),
    ],
)
class EvidenceCreateView(generics.CreateAPIView):
    permission_classes = [IsAuthenticated, HasPerm("evidence.submit_evidence")]
    serializer_class = EvidenceCreateSerializer
    parser_classes = (JSONParser, MultiPartParser, FormParser)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # Your serializer already sets recorded_by=request.user internally
        instance = serializer.save()

        response_serializer = EvidenceDetailSerializer(instance, context={"request": request})
        return Response(response_serializer.data, status=status.HTTP_201_CREATED)

@extend_schema_view(
    list=extend_schema(
        tags=["evidence"],
        summary="List case evidence",
        description="Return all evidence items attached to the specified case that the current user can review.",
    ),
)
class EvidenceListByCaseView(generics.ListAPIView):
    permission_classes = [IsAuthenticated, HasPerm("evidence.review_evidence")]
    serializer_class = EvidenceDetailSerializer

    def get_queryset(self):
        case_id = self.kwargs["case_id"]
        user = self.request.user

        # Get the case and check if user has access
        visible_cases = get_cases_visible_to_user(user)
        case = get_object_or_404(visible_cases, pk=case_id)

        # Return evidence for this case
        qs = (
            Evidence.objects
            .filter(case=case)
            .select_related("biological", "testimony", "vehicle", "identification", "otherevidence")
        )

        return qs

@extend_schema_view(
    post=extend_schema(
        tags=["evidence"],
        summary="Upload evidence attachments",
        description=(
            "Upload one or more files for an existing evidence record using multipart form data. "
            "Send files in the `files` field and optionally provide `kind`."
        ),
        request=EvidenceAttachmentSerializer(many=True),
        responses={201: EvidenceAttachmentSerializer(many=True)},
    ),
)
class EvidenceAttachmentUploadView(APIView):
    parser_classes = (MultiPartParser, FormParser)

    def post(self, request, pk):
        evidence = get_object_or_404(Evidence, pk=pk)

        # permission check: ensure user can edit/submit evidence for that case
        # (reuse your case visibility logic)

        files = request.FILES.getlist("files")
        if not files:
            return Response({"detail": "Send files as 'files'."}, status=400)

        kind = request.data.get("kind", EvidenceAttachment.Kind.OTHER)

        created = []
        for f in files:
            att = EvidenceAttachment.objects.create(
                evidence=evidence,
                kind=kind,
                file=f,
            )
            created.append(att)

        data = EvidenceAttachmentSerializer(created, many=True, context={"request": request}).data
        return Response(data, status=status.HTTP_201_CREATED)

@extend_schema_view(
    retrieve=extend_schema(
        tags=["evidence"],
        summary="Get evidence details",
        description="Retrieve one evidence record with its typed detail fields and attachments.",
    ),
    update=extend_schema(
        tags=["evidence"],
        summary="Replace evidence fields",
        description="Replace the editable common fields of an evidence record.",
    ),
    partial_update=extend_schema(
        tags=["evidence"],
        summary="Update evidence fields",
        description="Partially update the editable common fields of an evidence record.",
    ),
    destroy=extend_schema(
        tags=["evidence"],
        summary="Delete evidence",
        description="Delete an evidence record that the current user is allowed to manage.",
    ),
)
class EvidenceDetailUpdateDestroyView(generics.RetrieveUpdateDestroyAPIView):
    """
    Retrieve, update, or delete a specific piece of evidence by ID.

    Permission requirements:
    - GET: requires 'evidence.review_evidence' permission + case relation (or chief)
    - PUT/PATCH/DELETE: requires 'evidence.edit_delete_evidence' permission + case relation (or chief)
    - Chiefs (with 'evidence.authority_view_evidence') can perform any operation on any evidence
    """
    serializer_class = EvidenceDetailSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """
        Return queryset with related evidence types pre-fetched.
        """
        return (
            Evidence.objects
            .select_related("biological", "testimony", "vehicle", "identification", "otherevidence")
        )

    def get_object(self):
        """
        Get the evidence object, checking user permissions.

        Chiefs can access any evidence; others must be related to the case.
        """
        user = self.request.user
        evidence = get_object_or_404(self.get_queryset(), pk=self.kwargs["pk"])

        # Chiefs (authority_view_evidence) can access any evidence
        if user.main_role.has_perm("evidence.authority_view_evidence"):
            return evidence

        # Check permission based on method
        if self.request.method in ['GET', 'HEAD', 'OPTIONS']:
            required_perm = "evidence.review_evidence"
        else:
            required_perm = "evidence.edit_delete_evidence"

        if not user.main_role.has_perm(required_perm):
            raise get_object_or_404(Evidence, pk=-1)

        # Other users must be related to the case
        if not is_case_visible_to_user(evidence.case, user):
            # Raise 404 to not leak information about existence of evidence
            raise get_object_or_404(Evidence, pk=-1)  # Invalid pk to return 404

        return evidence

    def get_serializer_class(self):
        """
        Return the appropriate serializer based on the request method.
        """
        if self.request.method in ['PUT', 'PATCH']:
            return EvidenceUpdateSerializer
        return EvidenceDetailSerializer

    def perform_destroy(self, instance):
        """
        Delete the evidence instance.
        """
        instance.delete()

    def destroy(self, request, *args, **kwargs):
        """
        Delete evidence and return appropriate response.
        """
        instance = self.get_object()
        self.perform_destroy(instance)
        return Response(
            {"message": "Evidence deleted successfully."},
            status=status.HTTP_200_OK
        )

    def update(self, request, *args, **kwargs):
        """
        Update evidence and return appropriate response.
        """
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)
        
        # Return the updated evidence with full details
        detail_serializer = EvidenceDetailSerializer(instance, context=self.get_serializer_context())
        return Response(detail_serializer.data)

    def perform_update(self, serializer):
        """
        Save the updated evidence.
        """
        serializer.save()


# ------------------------
# Coroner Evidence Views
# ------------------------
@extend_schema_view(
    list=extend_schema(
        tags=["evidence"],
        summary="List assigned coroner evidence",
        description="Return biological evidence currently assigned to the authenticated coroner.",
    ),
)
class CoronerAssignedEvidenceListView(generics.ListAPIView):
    """
    List all biological evidence assigned to the requesting coroner.
    
    Permission: Requires 'evidence.coroner_view_evidence' permission
    """
    serializer_class = CoronerAssignedEvidenceSerializer
    permission_classes = [IsAuthenticated, HasPerm("evidence.coroner_view_evidence")]

    def get_queryset(self):
        """
        Return biological evidence assigned to the requesting coroner.
        """
        user = self.request.user
        return (
            Biological.objects
            .filter(coroner=user)
            .select_related('case')
            .order_by('-created_at')
        )


@extend_schema_view(
    retrieve=extend_schema(
        tags=["evidence"],
        summary="Get assigned biological evidence",
        description="Retrieve one biological evidence record assigned to the authenticated coroner.",
    ),
    update=extend_schema(
        tags=["evidence"],
        summary="Replace biological evidence review",
        description="Replace coroner review fields for an assigned biological evidence record.",
    ),
    partial_update=extend_schema(
        tags=["evidence"],
        summary="Update biological evidence review",
        description="Partially update coroner review fields for an assigned biological evidence record.",
    ),
)
class CoronerEvidenceDetailView(generics.RetrieveUpdateAPIView):
    """
    Retrieve or update a specific biological evidence by ID.
    
    Permission requirements:
    - User must have 'evidence.coroner_view_evidence' permission
    - User must be assigned as the coroner for this evidence
    """
    serializer_class = CoronerBiologicalEvidenceSerializer
    permission_classes = [IsAuthenticated, HasPerm("evidence.coroner_view_evidence")]

    def get_queryset(self):
        """
        Return queryset of biological evidence with related data.
        """
        return (
            Biological.objects
            .select_related('case', 'coroner', 'database_match')
        )

    def get_object(self):
        """
        Get the biological evidence object, checking user permissions.
        
        User must be assigned as the coroner for this evidence.
        """
        user = self.request.user
        evidence = get_object_or_404(self.get_queryset(), pk=self.kwargs["pk"])

        # Check if user is the assigned coroner
        if evidence.coroner != user:
            # Raise 404 to not leak information
            raise get_object_or_404(Biological, pk=-1)

        return evidence

    def update(self, request, *args, **kwargs):
        """
        Update biological evidence and return appropriate response.
        """
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)
        
        # Return the updated evidence with full details
        return Response(serializer.data)

    def perform_update(self, serializer):
        """
        Save the updated biological evidence.
        """
        serializer.save()
