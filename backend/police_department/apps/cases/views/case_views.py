from itertools import chain

from django.db.models import Q
from django.http import Http404

from rest_framework import generics, permissions, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

from cases.models import ComplaintCase, CrimeSceneCase, BaseCase
from cases.permissions import (
    IsPoliceUser,
    IsPoliceOrPatrolOfficer,
    CanChangeCasePublicStatus,
    IsDetective,
    IsSergeant,
)
from cases.serializers.case_serializers import (
    ComplaintCaseListSerializer,
    ComplaintCaseDetailSerializer,
    CrimeSceneCaseListSerializer,
    CrimeSceneCaseDetailSerializer,
    CrimeSceneCaseCreateSerializer,
    CaseStatusUpdateSerializer,
    CaseListSerializer,
    SetPublicSerializer,
)


class PublicCaseListView(generics.ListAPIView):
    """
    List all public cases (both complaint and crime scene).

    This endpoint is accessible to everyone (no authentication required) and
    only returns cases where `is_public=True`, ordered by `-created_at`.
    """

    permission_classes = [permissions.AllowAny]
    serializer_class = CaseListSerializer

    def get_queryset(self):
        """
        Return combined list of public complaint and crime scene cases,
        optimized with `select_related` and `prefetch_related`.
        """
        complaint_qs = (
            ComplaintCase.objects.filter(is_public=True)
            .select_related("captain")
            .prefetch_related("complainants", "suspects")
        )

        crime_scene_qs = (
            CrimeSceneCase.objects.filter(is_public=True)
            .select_related("captain")
            .prefetch_related("complainants", "suspects")
        )

        combined = list(chain(complaint_qs, crime_scene_qs))
        combined.sort(key=lambda c: c.created_at, reverse=True)
        return combined


class MyCaseListView(generics.ListAPIView):
    """
    List cases where the current user is involved as police personnel.

    Includes both complaint and crime scene cases where the user is assigned
    as detective, sergeant, captain, police officer, or patrol officer.
    """

    permission_classes = [permissions.IsAuthenticated, IsPoliceUser]
    serializer_class = CaseListSerializer

    def get_queryset(self):
        """
        Return distinct list of cases where current user is involved as
        police personnel, ordered by `-created_at`.
        """
        user = self.request.user

        base_filter = (
            Q(detective=user)
            | Q(sergeant=user)
            | Q(captain=user)
            | Q(police_officer=user)
            | Q(patrol_officer=user)
        )

        complaint_qs = (
            ComplaintCase.objects.filter(base_filter)
            .select_related("captain", "detective", "sergeant")
            .prefetch_related("complainants", "suspects")
            .distinct()
        )

        crime_scene_qs = (
            CrimeSceneCase.objects.filter(base_filter)
            .select_related("captain", "detective", "sergeant", "reporting_officer")
            .prefetch_related("complainants", "suspects")
            .distinct()
        )

        combined = list(chain(complaint_qs, crime_scene_qs))
        combined.sort(key=lambda c: c.created_at, reverse=True)
        return combined


class MyComplainantCaseListView(generics.ListAPIView):
    """
    List cases where the current user is a complainant.

    Only authenticated users can access their own complainant cases.
    """

    permission_classes = [permissions.IsAuthenticated]
    serializer_class = CaseListSerializer

    def get_queryset(self):
        """
        Return cases where current user is in the `complainants` relation.
        """
        user = self.request.user

        complaint_qs = (
            ComplaintCase.objects.filter(complainants=user)
            .select_related("captain")
            .prefetch_related("complainants", "suspects")
        )

        crime_scene_qs = (
            CrimeSceneCase.objects.filter(complainants=user)
            .select_related("captain", "reporting_officer")
            .prefetch_related("complainants", "suspects")
        )

        combined = list(chain(complaint_qs, crime_scene_qs))
        combined.sort(key=lambda c: c.created_at, reverse=True)
        return combined


class CaseDetailView(generics.RetrieveAPIView):
    """
    Retrieve details of a single case (complaint or crime scene).

    Access rules:
    - If `case.is_public=True`: anyone can view a limited representation.
    - If `case.is_public=False`: only police personnel involved in the case,
      complainants, or users with police permissions can access.

    Serializer selection:
    - Limited access: `CaseListSerializer` (summary information).
    - Full access: type-specific detail serializer
      (`ComplaintCaseDetailSerializer` or `CrimeSceneCaseDetailSerializer`).
    """

    permission_classes = [permissions.AllowAny]
    lookup_field = "pk"

    _case_instance = None
    _has_full_access = False

    def get_object(self):
        """
        Resolve case by ID across both ComplaintCase and CrimeSceneCase,
        apply object-level access checks, and cache the result.
        """
        if self._case_instance is not None:
            return self._case_instance

        pk = self.kwargs.get(self.lookup_field)
        case = None

        # Try complaint case first
        try:
            case = (
                ComplaintCase.objects.select_related(
                    "detective",
                    "sergeant",
                    "captain",
                    "police_officer",
                    "patrol_officer",
                    "complaint",
                )
                .prefetch_related("complainants", "suspects")
                .get(pk=pk)
            )
        except ComplaintCase.DoesNotExist:
            # Fallback to crime scene case
            try:
                case = (
                    CrimeSceneCase.objects.select_related(
                        "detective",
                        "sergeant",
                        "captain",
                        "police_officer",
                        "patrol_officer",
                        "reporting_officer",
                    )
                    .prefetch_related("complainants", "suspects")
                    .get(pk=pk)
                )
            except CrimeSceneCase.DoesNotExist:
                raise Http404

        request = self.request
        user = request.user

        is_public = case.is_public
        is_complainant = (
            user.is_authenticated
            and case.complainants.filter(id=user.id).exists()
        )

        is_involved_police = (
            user.is_authenticated
            and (
                case.detective_id == user.id
                or case.sergeant_id == user.id
                or case.captain_id == user.id
                or case.police_officer_id == user.id
                or case.patrol_officer_id == user.id
            )
        )

        has_police_permission = (
            user.is_authenticated and IsPoliceUser().has_permission(request, self)
        )

        # Determine full access
        has_full_access = is_involved_police or is_complainant or has_police_permission

        # Enforce access
        if not is_public and not has_full_access:
            raise PermissionDenied(
                "You do not have permission to access this case."
            )

        self._case_instance = case
        self._has_full_access = has_full_access
        return case

    def get_serializer_class(self):
        """
        Choose serializer based on case type and access level.
        """
        case = self.get_object()

        if not getattr(self, "_has_full_access", False):
            return CaseListSerializer

        if isinstance(case, ComplaintCase):
            return ComplaintCaseDetailSerializer
        if isinstance(case, CrimeSceneCase):
            return CrimeSceneCaseDetailSerializer

        # Fallback to generic list serializer
        return CaseListSerializer


class CrimeSceneCaseCreateView(generics.CreateAPIView):
    """
    Create a new crime scene case.

    Only authenticated police or patrol officers are allowed to create
    crime scene cases. The `reporting_officer` field is automatically
    set to the current user.
    """

    permission_classes = [permissions.IsAuthenticated, IsPoliceOrPatrolOfficer]
    serializer_class = CrimeSceneCaseCreateSerializer
    queryset = CrimeSceneCase.objects.all()

    def perform_create(self, serializer):
        """
        Ensure the reporting officer is set to the current user.
        """
        serializer.save()


class CaseUpdateView(generics.UpdateAPIView):
    """
    Update case fields via PATCH.

    Supported operations:
    - Status updates (`status` field) for case-level suspect operations:
      * `investigation_by_detective` -> `suspect_assigned`:
        only the detective assigned to the case.
      * `suspect_assigned` -> `interrogation_started`:
        only the sergeant assigned to the case.
      * `suspect_assigned` -> `investigation_by_detective`:
        only the sergeant assigned to the case (reject).

    - Public status toggle (`is_public` field):
      * Only users with `CanChangeCasePublicStatus` permission
        (captain or police chief) can change this.

    The appropriate serializer and permission checks are selected based
    on the fields present in the request body.
    """

    http_method_names = ["patch"]
    permission_classes = [permissions.IsAuthenticated, IsPoliceUser]
    lookup_field = "pk"

    _case_instance = None

    def get_object(self):
        """
        Resolve case by ID across both ComplaintCase and CrimeSceneCase,
        optimized with relations, and cache the result.
        """
        if self._case_instance is not None:
            return self._case_instance

        pk = self.kwargs.get(self.lookup_field)

        try:
            case = (
                ComplaintCase.objects.select_related(
                    "detective",
                    "sergeant",
                    "captain",
                    "police_officer",
                    "patrol_officer",
                    "complaint",
                )
                .prefetch_related("complainants", "suspects")
                .get(pk=pk)
            )
        except ComplaintCase.DoesNotExist:
            try:
                case = (
                    CrimeSceneCase.objects.select_related(
                        "detective",
                        "sergeant",
                        "captain",
                        "police_officer",
                        "patrol_officer",
                        "reporting_officer",
                    )
                    .prefetch_related("complainants", "suspects")
                    .get(pk=pk)
                )
            except CrimeSceneCase.DoesNotExist:
                raise Http404

        self._case_instance = case
        return case

    def get_operation_type(self):
        """
        Determine the type of update operation based on request data.

        Returns:
            "status" for status updates,
            "public" for public/private toggle,
            None if unsupported.
        """
        data = self.request.data or {}
        if "status" in data:
            return "status"
        if "is_public" in data:
            return "public"
        return None

    def get_serializer_class(self):
        """
        Select appropriate serializer based on operation type.
        """
        operation = self.get_operation_type()
        if operation == "status":
            return CaseStatusUpdateSerializer
        if operation == "public":
            return SetPublicSerializer
        return CaseStatusUpdateSerializer

    def check_status_update_permissions(self, case):
        """
        Enforce role and ownership checks for status transitions.
        """
        user = self.request.user
        new_status = self.request.data.get("status")

        if not new_status:
            raise PermissionDenied("No status provided for update.")

        current_status = case.status

        # Detective sending suspects to sergeant
        if (
            current_status == BaseCase.Status.INVESTIGATION_BY_DETECTIVE
            and new_status == BaseCase.Status.SUSPECT_ASSIGNED
        ):
            is_detective = IsDetective().has_permission(self.request, self)
            if not (is_detective and case.detective_id == user.id):
                raise PermissionDenied(
                    "Only the assigned detective can submit suspects to the sergeant."
                )

        # Sergeant approving suspects (start interrogation)
        elif (
            current_status == BaseCase.Status.SUSPECT_ASSIGNED
            and new_status == BaseCase.Status.INTERROGATION_STARTED
        ):
            is_sergeant = IsSergeant().has_permission(self.request, self)
            if not (is_sergeant and case.sergeant_id == user.id):
                raise PermissionDenied(
                    "Only the assigned sergeant can start interrogation."
                )

        # Sergeant rejecting the case (back to detective investigation)
        elif (
            current_status == BaseCase.Status.SUSPECT_ASSIGNED
            and new_status == BaseCase.Status.INVESTIGATION_BY_DETECTIVE
        ):
            is_sergeant = IsSergeant().has_permission(self.request, self)
            if not (is_sergeant and case.sergeant_id == user.id):
                raise PermissionDenied(
                    "Only the assigned sergeant can return the case to detective."
                )
        else:
            # Let serializer handle invalid transitions
            return

    def check_public_toggle_permissions(self):
        """
        Enforce permissions for changing case public/private status.
        """
        if not CanChangeCasePublicStatus().has_permission(self.request, self):
            raise PermissionDenied(
                "You do not have permission to change case public status."
            )

    def patch(self, request, *args, **kwargs):
        """
        Handle PATCH requests for both status updates and public toggle,
        with explicit permission and ownership checks.
        """
        operation = self.get_operation_type()
        if operation is None:
            return Response(
                {"detail": "Unsupported update. Provide 'status' or 'is_public'."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        case = self.get_object()

        if operation == "status":
            self.check_status_update_permissions(case)
            serializer = CaseStatusUpdateSerializer(
                instance=case, data=request.data, partial=True
            )
        else:  # operation == "public"
            self.check_public_toggle_permissions()
            serializer = SetPublicSerializer(data=request.data, partial=True)

        serializer.is_valid(raise_exception=True)

        if operation == "status":
            serializer.save()
            return Response(serializer.data, status=status.HTTP_200_OK)

        # Public toggle
        is_public = serializer.validated_data.get("is_public")
        case.set_public(is_public, changed_by=request.user)
        return Response({"is_public": case.is_public}, status=status.HTTP_200_OK)

