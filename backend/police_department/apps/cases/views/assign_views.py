from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.http import Http404

from rest_framework import generics, permissions, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

from cases.models import BaseCase
from cases.permissions import (
    CanAssignCaptain,
    CanAssignDetective,
    CanAssignSergeant,
    CanAssignPoliceOfficer,
    CanAssignPatrolOfficer,
)
from cases.serializers.case_serializers import ComplaintCaseDetailSerializer
from cases.views.case_views import CaseResolutionMixin


User = get_user_model()


class BaseAssignView(CaseResolutionMixin, generics.UpdateAPIView):
    """
    Base view for assignment operations on cases.

    Subclasses must implement:
    - `check_assignment_permissions(case, target_user)`
    - `perform_assignment(case, target_user)`
    """

    http_method_names = ["patch"]
    serializer_class = ComplaintCaseDetailSerializer
    lookup_field = "pk"

    def get_object(self):
        """
        Resolve the concrete case object using the shared mixin.
        """
        return self.get_concrete_case_object()

    def get_target_user(self):
        """
        Retrieve the target user from `request.data['user_id']`.
        """
        user_id = self.request.data.get("user_id")
        if not user_id:
            raise PermissionDenied("Field 'user_id' is required.")

        try:
            return User.objects.get(pk=user_id)
        except User.DoesNotExist:
            raise Http404

    def check_assignment_permissions(self, case: BaseCase, target_user: User):
        """
        Subclasses implement view-level ownership and permission checks.
        """
        raise NotImplementedError

    def perform_assignment(self, case: BaseCase, target_user: User) -> BaseCase:
        """
        Subclasses implement model-level assignment call.
        """
        raise NotImplementedError

    def patch(self, request, *args, **kwargs):
        """
        Handle PATCH requests for assignment operations.
        """
        case = self.get_object()
        target_user = self.get_target_user()

        self.check_assignment_permissions(case, target_user)

        try:
            updated_case = self.perform_assignment(case, target_user)
        except ValidationError as exc:
            detail = getattr(exc, "message_dict", None) or getattr(
                exc, "messages", None
            ) or str(exc)
            return Response({"detail": detail}, status=status.HTTP_400_BAD_REQUEST)

        serializer = self.get_serializer(updated_case)
        return Response(serializer.data, status=status.HTTP_200_OK)


class AssignCaptainView(BaseAssignView):
    """
    Assign a captain to a case.

    Only users with `cases.assign_captain` (Police Chief) can perform
    this operation. This supports hard-assign for any eligible user.
    """

    permission_classes = [permissions.IsAuthenticated, CanAssignCaptain]

    def check_assignment_permissions(self, case: BaseCase, target_user: User):
        """
        Rely on permission class and model validation for business rules.
        """
        # No per-case ownership check; Police Chief can assign any captain.
        return

    def perform_assignment(self, case: BaseCase, target_user: User) -> BaseCase:
        """
        Use the model method to assign captain.
        """
        return case.assign_captain(user=target_user, assigned_by=self.request.user)


class AssignDetectiveView(BaseAssignView):
    """
    Assign a detective to a case.

    Only the captain of the same case (with `cases.assign_detective`)
    can assign a detective to that case.
    """

    permission_classes = [permissions.IsAuthenticated, CanAssignDetective]

    def check_assignment_permissions(self, case: BaseCase, target_user: User):
        """
        Ensure the requesting user is the captain of this case,
        unless they have hard-assign authority via `cases.assign_detective`.
        """
        request_user = self.request.user
        if case.captain_id != request_user.id and not request_user.has_perm(
            "cases.assign_detective"
        ):
            raise PermissionDenied(
                "Only the captain of this case (or an authorized user) can assign a detective."
            )

    def perform_assignment(self, case: BaseCase, target_user: User) -> BaseCase:
        """
        Use the model method to assign detective.
        """
        return case.assign_detective(user=target_user, assigned_by=self.request.user)


class AssignSergeantView(BaseAssignView):
    """
    Assign a sergeant to a case.

    Only the captain of the same case (with `cases.assign_sergeant`)
    can assign a sergeant to that case.
    """

    permission_classes = [permissions.IsAuthenticated, CanAssignSergeant]

    def check_assignment_permissions(self, case: BaseCase, target_user: User):
        """
        Ensure the requesting user is the captain of this case,
        unless they have hard-assign authority via `cases.assign_sergeant`.
        """
        request_user = self.request.user
        if case.captain_id != request_user.id and not request_user.has_perm(
            "cases.assign_sergeant"
        ):
            raise PermissionDenied(
                "Only the captain of this case (or an authorized user) can assign a sergeant."
            )

    def perform_assignment(self, case: BaseCase, target_user: User) -> BaseCase:
        """
        Use the model method to assign sergeant.
        """
        return case.assign_sergeant(user=target_user, assigned_by=self.request.user)


class AssignPoliceOfficerView(BaseAssignView):
    """
    Assign a police officer to a case.

    Only the detective of the same case (with `cases.can_be_detective`)
    can assign a police officer to that case.
    """

    permission_classes = [permissions.IsAuthenticated, CanAssignPoliceOfficer]

    def check_assignment_permissions(self, case: BaseCase, target_user: User):
        """
        Ensure the requesting user is the detective of this case.
        """
        request_user = self.request.user
        if case.detective_id != request_user.id:
            raise PermissionDenied(
                "Only the detective of this case can assign a police officer."
            )

    def perform_assignment(self, case: BaseCase, target_user: User) -> BaseCase:
        """
        Use the model method to assign police officer.
        """
        return case.assign_police_officer(user=target_user, assigned_by=self.request.user)


class AssignPatrolOfficerView(BaseAssignView):
    """
    Assign a patrol officer to a case.

    Only the detective of the same case (with `cases.can_be_detective`)
    can assign a patrol officer to that case.
    """

    permission_classes = [permissions.IsAuthenticated, CanAssignPatrolOfficer]

    def check_assignment_permissions(self, case: BaseCase, target_user: User):
        """
        Ensure the requesting user is the detective of this case.
        """
        request_user = self.request.user
        if case.detective_id != request_user.id:
            raise PermissionDenied(
                "Only the detective of this case can assign a patrol officer."
            )

    def perform_assignment(self, case: BaseCase, target_user: User) -> BaseCase:
        """
        Use the model method to assign patrol officer.
        """
        return case.assign_patrol_officer(user=target_user, assigned_by=self.request.user)

