export interface PermissionedUser {
  is_staff: boolean;
  permissions?: string[];
}

export function hasPermission(
  user: PermissionedUser | null | undefined,
  permission: string,
): boolean {
  if (!user) return false;
  if (user.is_staff) return true;
  return (user.permissions ?? []).includes(permission);
}

export function hasAnyPermission(
  user: PermissionedUser | null | undefined,
  permissions: string[],
): boolean {
  return permissions.some((permission) => hasPermission(user, permission));
}
