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
    ComplaintCaseDetailSerializer,
    CrimeSceneCaseDetailSerializer,
    CrimeSceneCaseCreateSerializer,
    CaseStatusUpdateSerializer,
    CaseListSerializer,
    SetPublicSerializer,
)


class CaseResolutionMixin:
    """
    Mixin providing common helpers for resolving cases across different views.

    It centralizes the logic for:
    - Getting a base case queryset with common optimizations.
    - Resolving the concrete case subclass (ComplaintCase or CrimeSceneCase).
    """

    lookup_field = "pk"

    def get_base_case_queryset(self):
        """
        Base queryset for all cases with common related fields optimized.
        """
        return (
            BaseCase.objects.select_related(
                "detective",
                "sergeant",
                "captain",
                "police_officer",
                "patrol_officer",
            ).prefetch_related(
                "complainants",
                "suspects",
                "crimescenecase__reporting_officer",
                "complaintcase__complaint",
            )
        )

    def get_base_case_object(self):
        """
        Return the `BaseCase` instance for the given lookup or raise 404.
        """
        pk = self.kwargs.get(self.lookup_field)
        try:
            return self.get_base_case_queryset().get(pk=pk)
        except BaseCase.DoesNotExist:
            raise Http404

    def get_concrete_case_object(self):
        """
        Return the concrete case instance (ComplaintCase or CrimeSceneCase)
        based on the `case_type` of the underlying `BaseCase`.
        """
        base_case = self.get_base_case_object()

        if base_case.case_type == BaseCase.CaseType.COMPLAINT:
            return (
                ComplaintCase.objects.select_related(
                    "detective",
                    "sergeant",
                    "captain",
                    "police_officer",
                    "patrol_officer",
                    "complaint",
                )
                .prefetch_related("complainants", "suspects")
                .get(pk=base_case.pk)
            )

        if base_case.case_type == BaseCase.CaseType.CRIME_SCENE:
            return (
                CrimeSceneCase.objects.select_related(
                    "detective",
                    "sergeant",
                    "captain",
                    "police_officer",
                    "patrol_officer",
                    "reporting_officer",
                )
                .prefetch_related("complainants", "suspects")
                .get(pk=base_case.pk)
            )

        # Fallback to base case if type is unexpected
        return base_case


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
        Return a single queryset of public cases using `BaseCase`.

        Using a single queryset preserves pagination and filtering behavior.
        """
        return (
            BaseCase.objects.filter(is_public=True)
            .select_related("captain")
            .prefetch_related("complainants", "suspects")
            .order_by("-created_at")
        )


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
        Return a queryset of cases where the user is involved as police,
        ordered by `-created_at`.
        """
        user = self.request.user

        base_filter = (
            Q(detective=user)
            | Q(sergeant=user)
            | Q(captain=user)
            | Q(police_officer=user)
            | Q(patrol_officer=user)
        )

        return (
            BaseCase.objects.filter(base_filter)
            .select_related("detective", "sergeant", "captain")
            .prefetch_related("complainants", "suspects")
            .order_by("-created_at")
            .distinct()
        )


class MyComplainantCaseListView(generics.ListAPIView):
    """
    List cases where the current user is a complainant.

    Only authenticated users can access their own complainant cases.
    """

    permission_classes = [permissions.IsAuthenticated]
    serializer_class = CaseListSerializer

    def get_queryset(self):
        """
        Return a queryset of cases where current user is in `complainants`.
        """
        user = self.request.user

        return (
            BaseCase.objects.filter(complainants=user)
            .select_related("captain")
            .prefetch_related("complainants", "suspects")
            .order_by("-created_at")
        )


class CaseDetailView(CaseResolutionMixin, generics.RetrieveAPIView):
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
        Resolve case by ID, apply object-level access checks, and cache it.
        """
        if self._case_instance is not None:
            return self._case_instance

        case = self.get_concrete_case_object()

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


class CaseUpdateView(CaseResolutionMixin, generics.UpdateAPIView):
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
        Use the shared mixin to resolve the concrete case object.
        """
        if self._case_instance is not None:
            return self._case_instance

        self._case_instance = self.get_concrete_case_object()
        return self._case_instance

    def get_operation_type(self):
        """
        Determine the type of update operation based on request data.

        Returns:
            "status" for status updates,
            "public" for public/private toggle,
            "assignment" for assignment operations,
            None if unsupported.
        """
        data = self.request.data or {}
        if "status" in data:
            return "status"
        if "is_public" in data:
            return "public"
        assignment_fields = {
            "captain_id",
            "detective_id",
            "sergeant_id",
            "police_officer_id",
            "patrol_officer_id",
        }
        if assignment_fields.intersection(data.keys()):
            return "assignment"
        return None

    def get_serializer_class(self):
        """
        Select appropriate serializer based on operation type.
        """
        operation = self.get_operation_type()
        if operation == "status":
            return CaseStatusUpdateSerializer
        if operation in {"public", "assignment"}:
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

    def check_assignment_permissions(self, case, data):
        """
        Enforce permissions and ownership checks for assignment operations.

        Supported fields:
        - captain_id: requires `cases.assign_captain`
        - detective_id: requires `cases.assign_detective` and requester is case captain
        - sergeant_id: requires `cases.assign_sergeant` and requester is case captain
        - police_officer_id: requester is case detective
        - patrol_officer_id: requester is case detective
        """
        user = self.request.user

        # Captain assignment (police chief or similar via permission)
        if "captain_id" in data:
            if not user.has_perm("cases.assign_captain"):
                raise PermissionDenied(
                    "You do not have permission to assign a captain to this case."
                )

        # Detective assignment
        if "detective_id" in data:
            if not user.has_perm("cases.assign_detective") or case.captain_id != user.id:
                raise PermissionDenied(
                    "Only the captain of this case with assign permission can assign a detective."
                )

        # Sergeant assignment
        if "sergeant_id" in data:
            if not user.has_perm("cases.assign_sergeant") or case.captain_id != user.id:
                raise PermissionDenied(
                    "Only the captain of this case with assign permission can assign a sergeant."
                )

        # Police officer assignment
        if "police_officer_id" in data:
            if case.detective_id != user.id:
                raise PermissionDenied(
                    "Only the detective of this case can assign a police officer."
                )

        # Patrol officer assignment
        if "patrol_officer_id" in data:
            if case.detective_id != user.id:
                raise PermissionDenied(
                    "Only the detective of this case can assign a patrol officer."
                )

    def patch(self, request, *args, **kwargs):
        """
        Handle PATCH requests for both status updates and public toggle,
        with explicit permission and ownership checks.
        """
        operation = self.get_operation_type()
        if operation is None:
            return Response(
                {
                    "detail": (
                        "Unsupported update. Provide 'status', 'is_public', "
                        "or one of assignment fields: captain_id, detective_id, "
                        "sergeant_id, police_officer_id, patrol_officer_id."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        case = self.get_object()
        data = request.data or {}

        if operation == "status":
            self.check_status_update_permissions(case)
            serializer = CaseStatusUpdateSerializer(
                instance=case, data=data, partial=True
            )
        elif operation == "public":
            self.check_public_toggle_permissions()
            serializer = SetPublicSerializer(data=data, partial=True)
        else:  # assignment
            self.check_assignment_permissions(case, data)
            # We update assignment fields directly without using serializer
            allowed_fields = {
                "captain_id",
                "detective_id",
                "sergeant_id",
                "police_officer_id",
                "patrol_officer_id",
            }
            updates = {field: value for field, value in data.items() if field in allowed_fields}
            for field, value in updates.items():
                setattr(case, field.replace("_id", ""), None if value is None else value)
            case.save(update_fields=[f.replace("_id", "") for f in updates.keys()])
            return Response(status=status.HTTP_200_OK)

        serializer.is_valid(raise_exception=True)

        if operation == "status":
            serializer.save()
            return Response(serializer.data, status=status.HTTP_200_OK)

        # Public toggle
        is_public = serializer.validated_data.get("is_public")
        case.set_public(is_public, changed_by=request.user)
        return Response({"is_public": case.is_public}, status=status.HTTP_200_OK)

