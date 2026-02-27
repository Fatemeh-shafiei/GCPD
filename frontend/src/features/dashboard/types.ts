import type { ReactNode } from "react";
import type { User } from "../../store/authStore";

export type DashboardModuleId =
  | "profile"
  | "my-complaints"
  | "complaint-review"
  | "coroner-evidence"
  | "detective-boards"
  | "my-cases"
  | "my-complainant-cases"
  | "intense-pursuit"
  | "interrogations"
  | "judge-trials"
  | "rewards"
  | "role-management";

export interface DashboardModuleProps {
  user: User;
}

export interface DashboardModuleDefinition {
  id: DashboardModuleId;
  title: string;
  description: string;
  /**
   * Optional Ant Design icon element to show in the card header.
   */
  icon?: ReactNode;
  /**
   * Visibility predicate based on the current user.
   */
  isVisible: (user: User) => boolean;
  /**
   * Render function that returns the module body.
   */
  render: (props: DashboardModuleProps) => ReactNode;
}
