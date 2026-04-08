import { useState, useEffect } from "react";
import { useNavigate } from "react-router";
import {
  Table,
  Card,
  Typography,
  Tag,
  Space,
  Button,
  Tabs,
  Badge,
  Empty,
  Skeleton,
  Alert,
  Grid,
} from "antd";
import type { ColumnsType } from "antd/es/table";
import {
  FileTextOutlined,
  CheckCircleOutlined,
  ClockCircleOutlined,
  PlusOutlined,
  EyeOutlined,
} from "@ant-design/icons";
import dayjs from "dayjs";
import {
  getUserComplaints,
  getAssignedComplaints,
  getAllComplaints,
} from "../../lib/api";
import { useAuth } from "../../store/authStore";
import {
  ComplaintStatusLabels,
  ComplaintStatusColors,
  isCadet,
  isReviewingOfficer,
  type ComplaintStatusType,
} from "../../types/roles";
import type { Complaint } from "../../lib/api";
import { hasPermission } from "../../lib/permissions";

const { Title } = Typography;
const { useBreakpoint } = Grid;

interface ComplaintTableProps {
  complaints: Complaint[];
  loading: boolean;
  userType: "user" | "cadet" | "officer" | "admin";
  onViewDetail: (id: number) => void;
  isMobile: boolean;
}

const ComplaintTableComponent: React.FC<ComplaintTableProps> = ({
  complaints,
  loading,
  userType,
  onViewDetail,
  isMobile,
}) => {
  const columns: ColumnsType<Complaint> = [
    {
      title: "ID",
      dataIndex: "id",
      key: "id",
      width: 80,
      render: (id: number) => `#${id}`,
    },
    {
      title: "Description",
      dataIndex: "text",
      key: "text",
      ellipsis: true,
      render: (text: string) =>
        text.substring(0, 50) + (text.length > 50 ? "..." : ""),
    },
    {
      title: "Location",
      dataIndex: "location",
      key: "location",
      width: 150,
      responsive: ["md"],
    },
    ...(userType === "admin"
      ? [
          {
            title: "Submitter",
            dataIndex: "submitter",
            key: "submitter",
            width: 140,
            render: (submitter: string) => submitter || "-",
            responsive: ["md"] as ("md")[],
          },
          {
            title: "Complainants",
            dataIndex: "complainants",
            key: "complainants",
            width: 220,
            render: (complainants: string[]) =>
              complainants.length > 0 ? complainants.join(", ") : "-",
          },
        ]
      : []),
    {
      title: "Occurred At",
      dataIndex: "occurred_at",
      key: "occurred_at",
      width: 150,
      render: (date: string) => dayjs(date).format("YYYY-MM-DD HH:mm"),
      responsive: ["lg"],
    },
    {
      title: "Status",
      dataIndex: "status",
      key: "status",
      width: 180,
      render: (status: string) => {
        const complaintStatus = status as ComplaintStatusType;
        const color = ComplaintStatusColors[complaintStatus] || "default";
        const label = ComplaintStatusLabels[complaintStatus] || status;
        return <Tag color={color}>{label}</Tag>;
      },
    },
    {
      title: "Rejections",
      dataIndex: "rejection_count",
      key: "rejection_count",
      width: 100,
      render: (count: number) => (
        <Tag color={count >= 2 ? "red" : count === 1 ? "orange" : "green"}>
          {count}/3
        </Tag>
      ),
      responsive: ["md"],
    },
    {
      title: "Created",
      dataIndex: "created_at",
      key: "created_at",
      width: 150,
      render: (date: string) => dayjs(date).format("YYYY-MM-DD"),
      responsive: ["lg"],
    },
    {
      title: "Actions",
      key: "actions",
      width: 100,
      render: (_: any, record: Complaint) => (
        <Button
          type="link"
          icon={<EyeOutlined />}
          onClick={() => onViewDetail(record.id)}
        >
          View
        </Button>
      ),
    },
  ];

  if (loading) {
    return (
      <Skeleton active paragraph={{ rows: 5 }} />
    );
  }

  if (complaints.length === 0) {
    return (
      <Empty
        description={
          userType === "user"
            ? "No complaints filed yet"
            : userType === "admin"
              ? "No complaints or complainants available"
              : "No complaints assigned to you"
        }
      />
    );
  }

  return (
    <Table
      columns={columns}
      dataSource={complaints}
      rowKey="id"
      size={isMobile ? "small" : "middle"}
      scroll={{ x: 900 }}
      pagination={{
        pageSize: 10,
        showSizeChanger: !isMobile,
      }}
      onRow={(record) => ({
        onClick: () => onViewDetail(record.id),
        style: { cursor: "pointer" },
      })}
    />
  );
};

export default function ComplaintsPage() {
  const navigate = useNavigate();
  const { user } = useAuth();
  const screens = useBreakpoint();
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [userComplaints, setUserComplaints] = useState<Complaint[]>([]);
  const [assignedComplaints, setAssignedComplaints] = useState<Complaint[]>([]);
  const [allComplaints, setAllComplaints] = useState<Complaint[]>([]);
  const [activeTab, setActiveTab] = useState<string>("filed");

  const userRole = user!.main_role;
  const isCadetUser = isCadet(userRole);
  const isOfficerUser = isReviewingOfficer(userRole) && !isCadetUser;
  const isCivilian = !isReviewingOfficer(userRole);
  const canViewAllComplaints = hasPermission(user, "complaints.view_complaint");

  useEffect(() => {
    loadComplaints();
  }, []);

  const loadComplaints = async () => {
    setLoading(true);
    setError(null);

    try {
      // Load user's filed complaints (as submitter or complainant)
      const filed = await getUserComplaints();
      setUserComplaints(filed);

      // Load assigned complaints if user is cadet or officer
      if (isCadetUser || isOfficerUser) {
        const assigned = await getAssignedComplaints();
        setAssignedComplaints(assigned);
      }

      if (canViewAllComplaints) {
        const all = await getAllComplaints();
        setAllComplaints(all);
      }
    } catch (err: any) {
      setError(err.message || "Failed to load complaints");
    } finally {
      setLoading(false);
    }
  };

  const handleViewDetail = (id: number) => {
    navigate(`/dashboard/complaints/${id}`);
  };

  const handleFileNew = () => {
    navigate("/dashboard/complaints/file");
  };

  // Determine which tabs to show
  const tabs = [];

  // For all users: show filed complaints tab
  if (userComplaints.length > 0 || isCivilian) {
    tabs.push({
      key: "filed",
      label: (
        <Space>
          <FileTextOutlined />
          My Complaints
          <Badge count={userComplaints.length} showZero={false} />
        </Space>
      ),
      children: (
        <ComplaintTableComponent
          complaints={userComplaints}
          loading={loading}
          userType="user"
          onViewDetail={handleViewDetail}
          isMobile={!screens.md}
        />
      ),
    });
  }

  // For cadets: show assigned complaints tab
  if (isCadetUser) {
    tabs.push({
      key: "assigned",
      label: (
        <Space>
          <ClockCircleOutlined />
          For Review (Cadet)
          <Badge count={assignedComplaints.length} showZero={false} />
        </Space>
      ),
      children: (
        <ComplaintTableComponent
          complaints={assignedComplaints}
          loading={loading}
          userType="cadet"
          onViewDetail={handleViewDetail}
          isMobile={!screens.md}
        />
      ),
    });
  }

  // For officers: show assigned complaints tab
  if (isOfficerUser) {
    tabs.push({
      key: "officer",
      label: (
        <Space>
          <CheckCircleOutlined />
          For Approval (Officer)
          <Badge count={assignedComplaints.length} showZero={false} />
        </Space>
      ),
      children: (
        <ComplaintTableComponent
          complaints={assignedComplaints}
          loading={loading}
          userType="officer"
          onViewDetail={handleViewDetail}
          isMobile={!screens.md}
        />
      ),
    });
  }

  if (canViewAllComplaints) {
    tabs.push({
      key: "all-complaints",
      label: (
        <Space>
          <EyeOutlined />
          All Complainants
          <Badge count={allComplaints.length} showZero={false} />
        </Space>
      ),
      children: (
        <ComplaintTableComponent
          complaints={allComplaints}
          loading={loading}
          userType="admin"
          onViewDetail={handleViewDetail}
          isMobile={!screens.md}
        />
      ),
    });
  }

  return (
    <Card
      title={
        <Space>
          <FileTextOutlined />
          <Title level={screens.md ? 4 : 5} style={{ margin: 0 }}>
            Complaints
          </Title>
        </Space>
      }
      extra={
        isCivilian && (
          <Button
            type="primary"
            icon={<PlusOutlined />}
            onClick={handleFileNew}
            size={screens.md ? "middle" : "small"}
          >
            File New Complaint
          </Button>
        )
      }
    >
      {error && (
        <Alert
          type="error"
          title="Error Loading Complaints"
          description={error}
          showIcon
          style={{ marginBottom: 16 }}
          action={
            <Button size="small" onClick={loadComplaints}>
              Retry
            </Button>
          }
        />
      )}

      {tabs.length > 0 ? (
        <Tabs
          activeKey={
            tabs.some((tab) => tab.key === activeTab) ? activeTab : tabs[0].key
          }
          onChange={setActiveTab}
          items={tabs}
          destroyOnHidden
          tabBarGutter={screens.md ? 24 : 8}
        />
      ) : (
        <Empty description="No complaints available" />
      )}
    </Card>
  );
}
