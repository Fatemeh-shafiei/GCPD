import {
  canAccessInterrogations,
  isCadet,
  isCoroner,
  isDetective,
  isJudge,
  isReviewingOfficer,
} from "../../types/roles";
import type { DashboardModuleDefinition } from "./types";
import type { User } from "../../store/authStore";
import {
  ProfileSummaryModule,
  MyComplaintsModule,
  ComplaintReviewModule,
  CoronerEvidenceModule,
  CasesModule,
  DetectiveBoardsModule,
  IntensePursuitModule,
  RoleManagementModule,
  InterrogationModule,
  JudgeTrialsModule,
} from "./modules";
import {
  CheckCircleOutlined,
  DashboardOutlined,
  FileTextOutlined,
  ExperimentOutlined,
  OrderedListOutlined,
  SettingOutlined,
} from "@ant-design/icons";
import { hasPermission } from "../../lib/permissions";

const baseVisibility = () => true;

export const DASHBOARD_MODULES: DashboardModuleDefinition[] = [
  {
    id: "profile",
    title: "Profile & Role",
    description: "Your basic information and primary role in the department.",
    icon: <DashboardOutlined />,
    isVisible: baseVisibility,
    render: ({ user }) => <ProfileSummaryModule user={user} />,
  },
  {
    id: "my-complaints",
    title: "My Complaints",
    description: "Overview of complaints you have filed.",
    icon: <FileTextOutlined />,
    isVisible: baseVisibility,
    render: ({ user }) => <MyComplaintsModule user={user} />,
  },
  {
    id: "my-cases",
    title: "Cases",
    description:
      "Quick access to cases you are assigned to or involved in as a complainant.",
    icon: <OrderedListOutlined />,
    isVisible: baseVisibility,
    render: ({ user }) => <CasesModule user={user} />,
  },
  {
    id: "complaint-review",
    title: "Complaint Review Queue",
    description:
      "Complaints assigned to you for initial filtering and officer review.",
    icon: <FileTextOutlined />,
    isVisible: (user: User) =>
      isCadet(user.main_role) || isReviewingOfficer(user.main_role),
    render: ({ user }) => <ComplaintReviewModule user={user} />,
  },
  {
    id: "coroner-evidence",
    title: "Biological Evidence Queue",
    description: "Biological and medical evidence assigned to you as coroner.",
    icon: <ExperimentOutlined />,
    isVisible: (user: User) => isCoroner(user.main_role),
    render: ({ user }) => <CoronerEvidenceModule user={user} />,
  },
  {
    id: "detective-boards",
    title: "Detective Boards",
    description:
      "Boards and cases you are investigating, with quick access to the detective board.",
    icon: <DashboardOutlined />,
    isVisible: (user: User) => isDetective(user.main_role),
    render: ({ user }) => <DetectiveBoardsModule user={user} />,
  },
  {
    id: "intense-pursuit",
    title: "Intensive Pursuit",
    description:
      "Intensely wanted suspects ranked by severity and time under pursuit.",
    icon: <OrderedListOutlined />,
    isVisible: (_user: User) => true,
    render: ({ user }) => <IntensePursuitModule user={user} />,
  },
  {
    id: "interrogations",
    title: "Interrogation Workflow",
    description:
      "Score suspect guilt (detective/sergeant) and process captain/chief review decisions with notes.",
    icon: <CheckCircleOutlined />,
    isVisible: (user: User) => canAccessInterrogations(user.main_role),
    render: ({ user }) => <InterrogationModule user={user} />,
  },
  {
    id: "judge-trials",
    title: "Judge Trial Center",
    description:
      "Assigned trials, dossier access, verdict submission, and trial status tracking.",
    icon: <CheckCircleOutlined />,
    isVisible: (user: User) => isJudge(user.main_role),
    render: ({ user }) => <JudgeTrialsModule user={user} />,
  },
  {
    id: "role-management",
    title: "Admin: Role Management",
    description:
      "System-wide role configuration for staff/admin users.",
    icon: <SettingOutlined />,
    isVisible: (user: User) => hasPermission(user, "accounts.manage_role"),
    render: ({ user }) => <RoleManagementModule user={user} />,
  },
];
