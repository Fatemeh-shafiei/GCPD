# example of a management command to set up RBAC groups and permissions
# management/commands/rbac.py
# run once with: python manage.py rbac
# from cases.models import Case
# from accounts.models import Role

# class Command(BaseCommand):
#     def handle(self, *args, **kwargs):
#         ct = ContentType.objects.get_for_model(Case)
#         p_propose = Permission.objects.get(content_type=ct, codename="propose_suspects")
#         p_approve = Permission.objects.get(content_type=ct, codename="approve_suspects")
#         detective_group, _ = Group.objects.get_or_create(name="Detective")
#         sergeant_group, _ = Group.objects.get_or_create(name="Sergeant")
#         detective_group.permissions.add(p_propose)
#         sergeant_group.permissions.add(p_approve)
#         # Link Roles to Groups (Role exists in your DB)
#         Role.objects.update_or_create(name="Detective", defaults={"group": detective_group})
#         Role.objects.update_or_create(name="Sergeant", defaults={"group": sergeant_group})
#         self.stdout.write(self.style.SUCCESS("RBAC bootstrapped"))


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




# Your “dashboard modules” endpoint returns modules by checking perms:

# modules = []
# if request.user.has_perm("cases.propose_suspects"):
#     modules.append({"key": "detective_board", "title": "Detective Board"})
# if request.user.has_perm("cases.approve_suspects"):
#     modules.append({"key": "suspect_approvals", "title": "Suspect Approvals"})
# return Response(modules)