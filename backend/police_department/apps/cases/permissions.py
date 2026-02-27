from rest_framework import permissions


class IsDetective(permissions.BasePermission):
    """
    Allow access only to users with detective role/permission.
    Used for: suspect operations, investigation actions
    """
    def has_permission(self, request, view):
        return request.user.main_role.has_perm('cases.can_be_detective')


class IsSergeant(permissions.BasePermission):
    """
    Allow access only to users with sergeant role/permission.
    Used for: reviewing suspects, marking wanted
    """
    def has_permission(self, request, view):
        return request.user.main_role.has_perm('cases.can_be_sergeant')


class IsCaptain(permissions.BasePermission):
    """
    Allow access only to users with captain role/permission.
    Used for: case management, assignments
    """
    def has_permission(self, request, view):
        return request.user.main_role.has_perm('cases.can_be_captain')


class IsPoliceOfficer(permissions.BasePermission):
    """
    Allow access only to users with police officer role/permission.
    Used for: creating crime scene cases
    """
    def has_permission(self, request, view):
        return request.user.main_role.has_perm('cases.can_be_police_officer')


class IsPatrolOfficer(permissions.BasePermission):
    """
    Allow access only to users with patrol officer role/permission.
    Used for: creating crime scene cases
    """
    def has_permission(self, request, view):
        return request.user.main_role.has_perm('cases.can_be_patrol_officer')


class IsPoliceOrPatrolOfficer(permissions.BasePermission):
    """
    Allow access to both police and patrol officers.
    Used for: creating crime scene cases
    """
    def has_permission(self, request, view):
        return (request.user.main_role.has_perm('cases.can_be_police_officer') or 
                request.user.main_role.has_perm('cases.can_be_patrol_officer'))


class IsCadet(permissions.BasePermission):
    """
    Allow access only to users with cadet role/permission.
    Used for: reviewing complainant requests
    """
    def has_permission(self, request, view):
        return request.user.main_role.has_perm('cases.review_complainant_request')


class IsPoliceChief(permissions.BasePermission):
    """
    Allow access only to police chief (can assign captain).
    Used for: assigning captain to cases
    """
    def has_permission(self, request, view):
        return request.user.main_role.has_perm('cases.assign_captain')


# ========== Assignment Permissions ==========

class CanAssignCaptain(permissions.BasePermission):
    """
    Can assign captain to case (police chief only).
    """
    def has_permission(self, request, view):
        return request.user.main_role.has_perm('cases.assign_captain')


class CanAssignDetective(permissions.BasePermission):
    """
    Can assign detective to case (captain only).
    """
    def has_permission(self, request, view):
        return request.user.main_role.has_perm('cases.assign_detective')


class CanAssignSergeant(permissions.BasePermission):
    """
    Can assign sergeant to case (captain only).
    """
    def has_permission(self, request, view):
        return request.user.main_role.has_perm('cases.assign_sergeant')


class CanAssignPoliceOfficer(permissions.BasePermission):
    """
    Can assign police officer to case (detective only).
    """
    def has_permission(self, request, view):
        return request.user.main_role.has_perm('cases.can_be_detective')


class CanAssignPatrolOfficer(permissions.BasePermission):
    """
    Can assign patrol officer to case (detective only).
    """
    def has_permission(self, request, view):
        return request.user.main_role.has_perm('cases.can_be_detective')


# ========== Suspect Permissions ==========

class CanAddSuspectToCase(permissions.BasePermission):
    """
    Can add suspect to case (detective only).
    """
    def has_permission(self, request, view):
        return request.user.main_role.has_perm('cases.add_suspect_to_case')


class CanEditSuspectInfo(permissions.BasePermission):
    """
    Can edit suspect information (detective only).
    """
    def has_permission(self, request, view):
        return request.user.main_role.has_perm('cases.edit_suspect_info')


class CanDecideInvestigation(permissions.BasePermission):
    """
    Can decide investigation outcome (detective only).
    Used for: acquitting suspect or sending to sergeant
    """
    def has_permission(self, request, view):
        return request.user.main_role.has_perm('cases.decide_investigation')


class CanMarkSuspectWanted(permissions.BasePermission):
    """
    Can mark suspect as wanted (sergeant only).
    """
    def has_permission(self, request, view):
        return request.user.main_role.has_perm('cases.mark_suspect_wanted')


class CanMarkSuspectArrested(permissions.BasePermission):
    """
    Can mark suspect as arrested (sergeant or detective).
    """
    def has_permission(self, request, view):
        return request.user.main_role.has_perm('cases.mark_suspect_arrested')


class CanArrestSuspect(permissions.BasePermission):
    """
    Can arrest a suspect (police officer or patrol officer assigned to the case).
    Only for suspects in WANTED or INTENSE_WANTED status.
    """
    def has_permission(self, request, view):
        return (request.user.main_role.has_perm('cases.can_be_police_officer') or
                request.user.main_role.has_perm('cases.can_be_patrol_officer'))


# ========== View Permissions (All Police) ==========

class ViewCaseHistory(permissions.BasePermission):
    """
    Can view case history (all police).
    """
    def has_permission(self, request, view):
        return request.user.main_role.has_perm('cases.view_case_history')


class ViewSuspects(permissions.BasePermission):
    """
    Can view suspects list (all police).
    """
    def has_permission(self, request, view):
        return request.user.main_role.has_perm('cases.view_suspects')


class ViewSuspectDetails(permissions.BasePermission):
    """
    Can view suspect details (all police).
    """
    def has_permission(self, request, view):
        return request.user.main_role.has_perm('cases.view_suspect_details')


class ViewSuspectHistory(permissions.BasePermission):
    """
    Can view suspect status history (all police).
    """
    def has_permission(self, request, view):
        return request.user.main_role.has_perm('cases.view_suspect_history')


# ========== Complainant Request Permissions ==========

class CanReviewComplainantRequest(permissions.BasePermission):
    """
    Can review complainant requests (cadet only).
    """
    def has_permission(self, request, view):
        return request.user.main_role.has_perm('cases.review_complainant_request')


class IsOwnerOrReadOnly(permissions.BasePermission):
    """
    Allow edit only to the owner of the object.
    Used for: complainant requests (users can view their own requests)
    """
    def has_object_permission(self, request, view, obj):
        # Read permissions are allowed to any authenticated user
        if request.method in permissions.SAFE_METHODS:
            return True
        
        # Write permissions only to the requester
        if hasattr(obj, 'requester'):
            return obj.requester == request.user
        
        return False


class CanViewAllRequests(permissions.BasePermission):
    """
    Allow access to view all complainant requests.
    For admins, police chief, and other authorized roles.
    """
    def has_permission(self, request, view):
        return request.user.main_role.has_perm('cases.view_all_complainant_requests')


# ========== Case Permissions ==========

class CanChangeCasePublicStatus(permissions.BasePermission):
    """
    Can change case public/private status (captain or police chief).
    """
    def has_permission(self, request, view):
        return request.user.main_role.has_perm('cases.change_case_public_status')


class CanApproveCrimeScene(permissions.BasePermission):
    """
    Can approve crime scene case (captain only).
    """
    def has_permission(self, request, view):
        return request.user.main_role.has_perm('cases.approve_crime_scene')


# ========== Combined Permissions (for views with multiple roles) ==========

class IsDetectiveOrSergeant(permissions.BasePermission):
    """
    Allow access to detectives and sergeants.
    """
    def has_permission(self, request, view):
        return (request.user.main_role.has_perm('cases.can_be_detective') or 
                request.user.main_role.has_perm('cases.can_be_sergeant'))


class IsCaptainOrPoliceChief(permissions.BasePermission):
    """
    Allow access to captains and police chief.
    """
    def has_permission(self, request, view):
        return (request.user.main_role.has_perm('cases.can_be_captain') or 
                request.user.main_role.has_perm('cases.assign_captain'))


class IsPoliceUser(permissions.BasePermission):
    """
    Allow access to all police personnel (any role).
    """
    def has_permission(self, request, view):
        police_permissions = [
            'cases.can_be_detective',
            'cases.can_be_sergeant',
            'cases.can_be_captain',
            'cases.can_be_police_officer',
            'cases.can_be_patrol_officer',
            # Police chief does not have a dedicated "can_be_chief" flag; instead
            # they are identified by high-level case management permissions such
            # as assigning captains. Treat that as sufficient to be considered
            # a police user for case access.
            'cases.assign_captain',
        ]
        return any(
            getattr(request.user, "main_role", None)
            and request.user.main_role.has_perm(perm)
            for perm in police_permissions
        )
    
class CanViewAllCaseDetails(permissions.BasePermission):
    """
    Allow access to view all cases with full details.
    For police chief, captain, and other high-level roles.
    """
    def has_permission(self, request, view):
        return request.user.main_role.has_perm('cases.view_all_case_details')