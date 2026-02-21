# accounts/services.py
def sync_user_group_from_role(user):
    """
    Ensure the user is in exactly the group linked to their role.
    """
    if not user.role or not user.role.group:
        user.groups.clear()
        return

    role_group = user.role.group
    user.groups.set([role_group])  # exactly one group
    # This replaces all the user’s current groups with exactly this list.
    # So it:
    # removes any old groups
    # adds only the role’s group
    # If you used user.groups.add(role_group) instead, 
    # the user could keep old groups too — 
    # which violates your “single role” model.