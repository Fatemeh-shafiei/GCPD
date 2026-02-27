import {
  isCadet,
  isCoroner,
  isDetective,
  isReviewingOfficer,
} from "../../types/roles";
import type { DashboardModuleDefinition } from "./types";
import type { User } from "../../store/authStore";
import {
  ProfileSummaryModule,
  MyComplaintsModule,
  MyCasesModule,
  ComplaintReviewModule,
  CoronerEvidenceModule,
  DetectiveBoardsModule,
  IntensePursuitModule,
} from "./modules";
import {
  DashboardOutlined,
  FileTextOutlined,
  ExperimentOutlined,
  OrderedListOutlined,
  FolderOpenOutlined,
} from "@ant-design/icons";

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
    title: "My Cases",
    description:
      "Cases you are related to as assigned staff or complainant.",
    icon: <FolderOpenOutlined />,
    isVisible: baseVisibility,
    render: ({ user }) => <MyCasesModule user={user} />,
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
];
