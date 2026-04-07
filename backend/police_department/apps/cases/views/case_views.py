from django.db.models import Q
from django.http import Http404

from rest_framework import generics, permissions, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema, extend_schema_view

from apps.cases.models import ComplaintCase, CrimeSceneCase, BaseCase
from apps.cases.permissions import (
    CanApproveCrimeScene,
    IsPoliceUser,
    CanChangeCasePublicStatus,
    IsDetective, IsSergeant,
)
from apps.cases.serializers.case_serializers import (
    CaseAssignmentSerializer,
    ComplainantCaseDetailSerializer,
    ComplaintCaseDetailSerializer,
    CrimeSceneCaseDetailSerializer, CrimeSceneCaseCreateSerializer,
    CaseStatusUpdateSerializer, CaseListSerializer,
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


@extend_schema_view(
    list=extend_schema(
        tags=["cases"],
        summary="List public cases",
        description="Return publicly visible cases ordered by newest first.",
    ),
)
class PublicCaseListView(generics.ListAPIView):
    """
    List all public cases (both complaint and crime scene).

    This endpoint is accessible to everyone (no authentication required) and
    only returns cases where `is_public=True`, ordered by `-created_at`.
    """

    permission_classes = [permissions.IsAuthenticated]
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


@extend_schema_view(
    list=extend_schema(
        tags=["cases"],
        summary="List my assigned cases",
        description="Return cases where the authenticated police user is assigned or, for supervisors, all visible cases.",
    ),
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
        Return a queryset of cases relevant to the current police user,
        ordered by `-created_at`.

        - For regular police roles (detective/sergeant/captain/officers), this
          returns only cases where they are directly assigned.
        - For high-level roles with `cases.view_all_case_details` (e.g. police
          chief), this returns **all** cases so they can supervise the whole
          caseload.
        """
        user = self.request.user

        # Police chief / high-level supervisors: can see all cases
        if (
            getattr(user, "main_role", None)
            and user.main_role.has_perm("cases.view_all_case_details")
        ):
            return (
                BaseCase.objects.all()
                .select_related("detective", "sergeant", "captain")
                .prefetch_related("complainants", "suspects")
                .order_by("-created_at")
                .distinct()
            )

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


@extend_schema_view(
    list=extend_schema(
        tags=["cases"],
        summary="List my complainant cases",
        description="Return cases where the authenticated user is registered as a complainant.",
    ),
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

@extend_schema_view(
    retrieve=extend_schema(
        tags=["cases"],
        summary="Get case details",
        description="Retrieve one case and return the detail shape allowed for the current caller's access level.",
    ),
)
class CaseDetailView(CaseResolutionMixin, generics.RetrieveAPIView):
    """
    Retrieve details of a single case (complaint or crime scene).

    Access rules:
    - Public users: only basic info (CaseListSerializer)
    - Complainants: can see case details but NOT sensitive police info
    - Involved police: can see all details
    - Police chief/admins: can see all details regardless of involvement
    - Others: denied access to private cases
    """

    permission_classes = [permissions.AllowAny]
    lookup_field = "pk"

    _case_instance = None
    _access_level = "none"  # none, public, complainant, police_involved, god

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

        can_view_all_details = (
            user.is_authenticated 
            and user.main_role.has_perm('cases.view_all_case_details')
        )


        if can_view_all_details:
            self._access_level = "god"
        elif is_involved_police:
            self._access_level = "police_involved"
        elif is_complainant:
            self._access_level = "complainant"
        elif is_public:
            self._access_level = "public"
        else:
            self._access_level = "none"

        # enforce access
        if self._access_level == "none" and not is_public:
            raise PermissionDenied(
                "You do not have permission to access this case."
            )

        self._case_instance = case
        return case

    def get_serializer_class(self):
        """
        Choose serializer based on access level and case type.
        """
        case = self.get_object()
        access = self._access_level

        if access in ["none", "public"]:
            return CaseListSerializer

        if access == "complainant":
            return ComplainantCaseDetailSerializer 

        if access == "police_involved" or access == "god":
            if isinstance(case, ComplaintCase):
                return ComplaintCaseDetailSerializer
            if isinstance(case, CrimeSceneCase):
                return CrimeSceneCaseDetailSerializer

        return CaseListSerializer


@extend_schema_view(
    create=extend_schema(
        tags=["cases"],
        summary="Create crime scene case",
        description="Create a new crime scene case and assign the authenticated creator as the reporting officer.",
    ),
)
class CrimeSceneCaseCreateView(generics.CreateAPIView):
    """
    Create a new crime scene case.

    Only authenticated police or patrol officers are allowed to create
    crime scene cases. The `reporting_officer` field is automatically
    set to the current user.
    """

    permission_classes = [permissions.IsAuthenticated, CanApproveCrimeScene]
    serializer_class = CrimeSceneCaseCreateSerializer
    queryset = CrimeSceneCase.objects.all()

    def perform_create(self, serializer):
        """
        Ensure the reporting officer is set to the current user.
        """
        serializer.save()


@extend_schema(
    tags=["cases"],
    summary="Update case workflow or assignments",
    description=(
        "Patch a case to change workflow status, toggle public visibility, or assign captain, detective, "
        "sergeant, police officer, or patrol officer depending on the caller's permissions."
    ),
)
class CaseUpdateView(CaseResolutionMixin, generics.UpdateAPIView):
    """
    Update case fields via PATCH.

    Supported operations:
    - Status updates (`status` field) for case-level suspect operations:
      * `investigation_by_detective` -> `suspect_assigned`:
        only the detective assigned to the case.
      * `suspect_assigned` -> `review`:
        only the sergeant assigned to the case (approve for review).
      * `review` -> `arrest_and_interrogation`:
        only the sergeant assigned to the case (approve for arrest).
      * `suspect_assigned` or `review` -> `investigation_by_detective`:
        only the sergeant assigned to the case (reject).

    - Public status toggle (`is_public` field):
      * Only users with `CanChangeCasePublicStatus` permission
        (captain or police chief) can change this.

    The appropriate serializer and permission checks are selected based
    on the fields present in the request body.
    """

    http_method_names = ["patch"]
    permission_classes = [permissions.AllowAny]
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
        operation = self.get_operation_type()
        if operation == "status":
            return CaseStatusUpdateSerializer
        if operation == "public":
            return SetPublicSerializer
        if operation == "assignment":
            return CaseAssignmentSerializer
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

        # Sergeant approving suspects for review
        elif (
            current_status == BaseCase.Status.SUSPECT_ASSIGNED
            and new_status == BaseCase.Status.ARREST_AND_INTERROGATION
        ):
            is_sergeant = IsSergeant().has_permission(self.request, self)
            if not (is_sergeant and case.sergeant_id == user.id):
                raise PermissionDenied(
                    "Only the assigned sergeant can approve suspects for review."
                )

        # Sergeant rejecting the case (back to detective investigation)
        elif (
            current_status in [BaseCase.Status.SUSPECT_ASSIGNED]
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
        - detective_id: requires `cases.assign_detective`, `cases.assign_captain`, or requester is case captain
        - sergeant_id: requires `cases.assign_sergeant`, `cases.assign_captain`, or requester is case captain
        - police_officer_id: requester is case detective
        - patrol_officer_id: requester is case detective
        """
        user = self.request.user

        # Captain assignment (police chief or similar via permission)
        if "captain_id" in data:
            if not user.main_role.has_perm("cases.assign_captain"):
                raise PermissionDenied(
                    "You do not have permission to assign a captain to this case."
                )

        # Detective assignment
        if "detective_id" in data:
            if (
                not user.main_role.has_perm("cases.assign_detective")
                and not user.main_role.has_perm("cases.assign_captain")
                and case.captain_id != user.id
            ):
                raise PermissionDenied(
                    "You need assign_detective/assign_captain permission, or be the case captain."
                )

        # Sergeant assignment
        if "sergeant_id" in data:
            if (
                not user.main_role.has_perm("cases.assign_sergeant")
                and not user.main_role.has_perm("cases.assign_captain")
                and case.captain_id != user.id
            ):
                raise PermissionDenied(
                    "You need assign_sergeant/assign_captain permission, or be the case captain."
                )

        # Police officer assignment
        if "police_officer_id" in data:
            if case.detective_id != user.id: # TODO : add permision (for hard assign)
                raise PermissionDenied(
                    "Only the detective of this case can assign a police officer."
                )

        # Patrol officer assignment
        if "patrol_officer_id" in data:
            if case.detective_id != user.id: # TODO : add permision (for hard assign)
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
            serializer = CaseAssignmentSerializer(
                instance=case, data=data, partial=True,
                context={'request': request}
            )
            serializer.is_valid(raise_exception=True)
            try:
                updated_case = serializer.save()
            except Exception as e:
                print(f"Error in assignment: {e}")
                print(f"Exception type: {type(e)}")
                return Response(
                    {"detail": str(e)},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            output_serializer = ComplaintCaseDetailSerializer(
                updated_case, context={'request': request}
            )
            return Response(output_serializer.data, status=status.HTTP_200_OK)

        serializer.is_valid(raise_exception=True)

        if operation == "status":
            serializer.save()
            return Response(serializer.data, status=status.HTTP_200_OK)

        # Public toggle
        is_public = serializer.validated_data.get("is_public")
        case.set_public(is_public, changed_by=request.user)
        return Response({"is_public": case.is_public}, status=status.HTTP_200_OK)
