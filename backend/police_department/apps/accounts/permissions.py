from rest_framework.permissions import BasePermission

# custom permission class to check if user has a specific permission
class HasPerm(BasePermission):
    def __init__(self, perm):
        self.perm = perm

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.has_perm(self.perm))
    

# use this in views like:
# cases/views.py
# from rest_framework.views import APIView
# from rest_framework.response import Response
# from rest_framework import status
# from accounts.permissions import HasPerm

# class ProposeSuspectsView(APIView):
#     permission_classes = [HasPerm("cases.propose_suspects")]

#     def post(self, request, case_id):
#         # detective proposes suspects
#         return Response({"ok": True}, status=status.HTTP_200_OK)


# class ApproveSuspectsView(APIView):
#     permission_classes = [HasPerm("cases.approve_suspects")]

#     def post(self, request, case_id):
#         # sergeant approves/rejects
#         return Response({"ok": True}, status=status.HTTP_200_OK)