from django.db.models import Q, query
from django.shortcuts import get_object_or_404
from apps.cases.models import BaseCase
from rest_framework import generics, status, filters
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend

from apps.accounts.permissions import HasPerm
from .models import Evidence, Biological
from .serializers import (
    EvidenceCreateSerializer,
    EvidenceDetailSerializer,
)

# TODO: first add an endpoint which gets case id and shows the evidence related to it
# TODO: then add permission handling for the get request
# TODO: post gets case serial and creates the evidence and adds the case to the evidence

class EvidenceCreateView(generics.CreateAPIView):
    permission_classes = [IsAuthenticated, HasPerm("evidence.submit_evidence")]
    serializer_class = EvidenceCreateSerializer

    def perform_create(self, serializer):
        serializer.save(recorded_by=self.request.user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class EvidenceListByCaseView(generics.ListAPIView):
    permission_classes = [IsAuthenticated, HasPerm("evidence.review_evidence")]
    serializer_class = EvidenceDetailSerializer

    def get_queryset(self):
        case_id = self.kwargs["case_id"]
        user = self.request.user

        qs = (
            Evidence.objects
            .filter(case_id=case_id)
            .select_related("biological", "testimony", "vehicle", "identification", "otherevidence")
        )

        if user.has_perm("evidence.authority_view_evidence"):
            return qs

        return qs.filter(case__in=BaseCase.objects.visible_to(user))



# class EvidenceDetailView(generics.RetrieveUpdateAPIView):
#     queryset = Evidence.objects.all()

#     def get_permissions(self):
#         if self.request.method == "GET":
#             return [IsAuthenticated(), CanViewEvidence()]
#         if self.request.method == "PATCH":
#             return [IsAuthenticated(), CanPatchEvidence()]
#         return [IsAuthenticated()]

#     def get_serializer_class(self):
#         if self.request.method == "PATCH":
#             user = self.request.user
#             obj = getattr(self, "_obj_cache", None)
#             if obj is None:
#                 obj = self.get_object()
#                 self._obj_cache = obj

#             # officer patches base evidence fields
#             if user.has_perm("evidence.officer_view_evidence"):
#                 return EvidenceOfficerPatchSerializer

#             # coroner patches biological results only
#             if user.has_perm("evidence.coroner_view_evidence"):
#                 return BiologicalCoronerPatchSerializer

#         return EvidenceDetailSerializer

