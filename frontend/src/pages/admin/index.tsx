import { Navigate } from "react-router";
import { useAuth } from "../../store/authStore";
import { hasPermission } from "../../lib/permissions";

export default function AdminIndexPage() {
  const { user } = useAuth();

  if (hasPermission(user, "accounts.view_user")) {
    return <Navigate to="/dashboard/admin/users" replace />;
  }

  if (hasPermission(user, "accounts.manage_role")) {
    return <Navigate to="/dashboard/admin/roles" replace />;
  }

  return <Navigate to="/dashboard" replace />;
}
