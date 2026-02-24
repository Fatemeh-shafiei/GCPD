from django.db.models import Q
from django.shortcuts import get_object_or_404
from apps.cases.models import BaseCase
from apps.cases.utils import get_cases_visible_to_user, is_case_visible_to_user
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from apps.accounts.permissions import HasPerm
from .models import Evidence
from .serializers import (
    EvidenceCreateSerializer,
    EvidenceDetailSerializer,
    EvidenceUpdateSerializer,
)


class EvidenceCreateView(generics.CreateAPIView):
    permission_classes = [IsAuthenticated, HasPerm("evidence.submit_evidence")]
    serializer_class = EvidenceCreateSerializer

    def perform_create(self, serializer):
        serializer.save(recorded_by=self.request.user)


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
        if user.has_perm("evidence.authority_view_evidence"):
            return evidence

        # Check permission based on method
        if self.request.method in ['GET', 'HEAD', 'OPTIONS']:
            required_perm = "evidence.review_evidence"
        else:
            required_perm = "evidence.edit_delete_evidence"

        if not user.has_perm(required_perm):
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

