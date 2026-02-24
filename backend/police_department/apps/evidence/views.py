from rest_framework import generics, status, filters
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from drf_spectacular.utils import extend_schema, extend_schema_view
from django_filters.rest_framework import DjangoFilterBackend

from .models import (
    Evidence, Testimony, Biological, Vehicle,
    Identification, OtherEvidence, EvidenceType
)
from .serializer import (
    TestimonySerializer, BiologicalSerializer, VehicleSerializer,
    IdentificationSerializer, OtherEvidenceSerializer, EvidenceTypeSerializer
)
from apps.accounts.permissions import HasPerm


@extend_schema_view(
    get=extend_schema(summary="List all evidence types"),
)
class EvidenceTypeListView(generics.ListAPIView):
    """List all available evidence types."""
    serializer_class = EvidenceTypeSerializer
    permission_classes = [IsAuthenticated, HasPerm('evidence.officer_view_evidence')]

    def list(self, request, *args, **kwargs):
        types = [
            {"value": choice[0], "label": choice[1]}
            for choice in EvidenceType.choices
        ]
        serializer = self.get_serializer(types, many=True)
        return Response(serializer.data)


# ==================== Testimony Evidence ====================
@extend_schema_view(
    get=extend_schema(summary="List all testimony evidence"),
    post=extend_schema(summary="Submit new testimony evidence"),
)
class TestimonyListCreateView(generics.ListCreateAPIView):
    """List and create Testimony evidence."""
    queryset = Testimony.objects.all()
    serializer_class = TestimonySerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['case']
    search_fields = ['title', 'description', 'transcript']
    ordering_fields = ['created_at', 'updated_at']

    def perform_create(self, serializer):
        serializer.save(recorded_by=self.request.user)


@extend_schema_view(
    get=extend_schema(summary="Retrieve testimony evidence"),
    put=extend_schema(summary="Update testimony evidence"),
    patch=extend_schema(summary="Partially update testimony evidence"),
    delete=extend_schema(summary="Delete testimony evidence"),
)
class TestimonyDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update, or delete a specific Testimony evidence."""
    queryset = Testimony.objects.all()
    serializer_class = TestimonySerializer
    permission_classes = [IsAuthenticated]


# ==================== Biological Evidence ====================
@extend_schema_view(
    get=extend_schema(summary="List all biological evidence"),
    post=extend_schema(summary="Submit new biological evidence"),
)
class BiologicalListCreateView(generics.ListCreateAPIView):
    """List and create Biological evidence."""
    queryset = Biological.objects.all()
    serializer_class = BiologicalSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['case', 'sample_type']
    search_fields = ['title', 'description', 'dna_result']
    ordering_fields = ['created_at', 'updated_at']

    def perform_create(self, serializer):
        serializer.save(recorded_by=self.request.user)


@extend_schema_view(
    get=extend_schema(summary="Retrieve biological evidence"),
    put=extend_schema(summary="Update biological evidence"),
    patch=extend_schema(summary="Partially update biological evidence"),
    delete=extend_schema(summary="Delete biological evidence"),
)
class BiologicalDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update, or delete a specific Biological evidence."""
    queryset = Biological.objects.all()
    serializer_class = BiologicalSerializer
    permission_classes = [IsAuthenticated]


# ==================== Vehicle Evidence ====================
@extend_schema_view(
    get=extend_schema(summary="List all vehicle evidence"),
    post=extend_schema(summary="Submit new vehicle evidence"),
)
class VehicleListCreateView(generics.ListCreateAPIView):
    """List and create Vehicle evidence."""
    queryset = Vehicle.objects.all()
    serializer_class = VehicleSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['case', 'is_license']
    search_fields = ['title', 'description', 'number', 'model', 'color']
    ordering_fields = ['created_at', 'updated_at']

    def perform_create(self, serializer):
        serializer.save(recorded_by=self.request.user)


@extend_schema_view(
    get=extend_schema(summary="Retrieve vehicle evidence"),
    put=extend_schema(summary="Update vehicle evidence"),
    patch=extend_schema(summary="Partially update vehicle evidence"),
    delete=extend_schema(summary="Delete vehicle evidence"),
)
class VehicleDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update, or delete a specific Vehicle evidence."""
    queryset = Vehicle.objects.all()
    serializer_class = VehicleSerializer
    permission_classes = [IsAuthenticated]


# ==================== Identification Evidence ====================
@extend_schema_view(
    get=extend_schema(summary="List all identification evidence"),
    post=extend_schema(summary="Submit new identification evidence"),
)
class IdentificationListCreateView(generics.ListCreateAPIView):
    """List and create Identification evidence."""
    queryset = Identification.objects.all()
    serializer_class = IdentificationSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['case', 'document_type']
    search_fields = ['title', 'description']
    ordering_fields = ['created_at', 'updated_at']

    def perform_create(self, serializer):
        serializer.save(recorded_by=self.request.user)


@extend_schema_view(
    get=extend_schema(summary="Retrieve identification evidence"),
    put=extend_schema(summary="Update identification evidence"),
    patch=extend_schema(summary="Partially update identification evidence"),
    delete=extend_schema(summary="Delete identification evidence"),
)
class IdentificationDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update, or delete a specific Identification evidence."""
    queryset = Identification.objects.all()
    serializer_class = IdentificationSerializer
    permission_classes = [IsAuthenticated]


# ==================== Other Evidence ====================
@extend_schema_view(
    get=extend_schema(summary="List all other evidence"),
    post=extend_schema(summary="Submit new other evidence"),
)
class OtherEvidenceListCreateView(generics.ListCreateAPIView):
    """List and create Other evidence."""
    queryset = OtherEvidence.objects.all()
    serializer_class = OtherEvidenceSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['case']
    search_fields = ['title', 'description']
    ordering_fields = ['created_at', 'updated_at']

    def perform_create(self, serializer):
        serializer.save(recorded_by=self.request.user)


@extend_schema_view(
    get=extend_schema(summary="Retrieve other evidence"),
    put=extend_schema(summary="Update other evidence"),
    patch=extend_schema(summary="Partially update other evidence"),
    delete=extend_schema(summary="Delete other evidence"),
)
class OtherEvidenceDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update, or delete a specific Other evidence."""
    queryset = OtherEvidence.objects.all()
    serializer_class = OtherEvidenceSerializer
    permission_classes = [IsAuthenticated]
