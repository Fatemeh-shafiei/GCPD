import { useState, useEffect } from "react";
import { useNavigate, useParams } from "react-router";
import {
  Card,
  Typography,
  Table,
  Button,
  Space,
  Tag,
  Empty,
  Skeleton,
  Alert,
  Badge,
  Popconfirm,
  message,
  Grid,
} from "antd";
import type { ColumnsType } from "antd/es/table";
import {
  PlusOutlined,
  EyeOutlined,
  DeleteOutlined,
  FileTextOutlined,
  ExperimentOutlined,
  CarOutlined,
  IdcardOutlined,
  FileOutlined,
} from "@ant-design/icons";
import dayjs from "dayjs";
import {
  EvidenceTypeLabels,
  EvidenceType,
  type Evidence,
} from "../../types/evidence";
import { getCaseEvidence, deleteEvidence } from "../../lib/api";
import { useAuth } from "../../store/authStore";
import { canSubmitEvidence } from "../../types/roles";

const { Title, Text } = Typography;
const { useBreakpoint } = Grid;

// Get icon for evidence type
const getEvidenceIcon = (type: EvidenceType) => {
  switch (type) {
    case EvidenceType.TESTIMONY:
      return <FileTextOutlined />;
    case EvidenceType.BIOLOGICAL:
      return <ExperimentOutlined />;
    case EvidenceType.VEHICLE:
      return <CarOutlined />;
    case EvidenceType.IDENTIFICATION:
      return <IdcardOutlined />;
    case EvidenceType.OTHER:
      return <FileOutlined />;
    default:
      return <FileOutlined />;
  }
};

// Get color for evidence type
const getEvidenceTypeColor = (type: EvidenceType): string => {
  switch (type) {
    case EvidenceType.TESTIMONY:
      return "blue";
    case EvidenceType.BIOLOGICAL:
      return "green";
    case EvidenceType.VEHICLE:
      return "orange";
    case EvidenceType.IDENTIFICATION:
      return "purple";
    case EvidenceType.OTHER:
      return "cyan";
    default:
      return "default";
  }
};

export default function EvidenceListPage() {
  const navigate = useNavigate();
  const { caseId } = useParams<{ caseId: string }>();
  const { user } = useAuth();
  const screens = useBreakpoint();
  const [evidence, setEvidence] = useState<Evidence[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    loadEvidence();
  }, [caseId]);

  const loadEvidence = async () => {
    if (!caseId) return;

    setLoading(true);
    setError(null);

    try {
      const data = await getCaseEvidence(parseInt(caseId));
      setEvidence(data);
    } catch (err: any) {
      setError(err.message || "Failed to load evidence");
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (id: number) => {
    try {
      await deleteEvidence(id);
      message.success("Evidence deleted successfully");
      loadEvidence();
    } catch (err: any) {
      message.error(err.message || "Failed to delete evidence");
    }
  };

  const handleAddEvidence = () => {
    navigate(`/dashboard/cases/${caseId}/evidence/new`);
  };

  const handleViewEvidence = (id: number) => {
    navigate(`/dashboard/cases/${caseId}/evidence/${id}`);
  };

  const columns: ColumnsType<Evidence> = [
    {
      title: "Type",
      dataIndex: "evidence_type",
      key: "evidence_type",
      width: 120,
      render: (type: EvidenceType) => (
        <Space>
          {getEvidenceIcon(type)}
          <Tag color={getEvidenceTypeColor(type)}>
            {EvidenceTypeLabels[type]}
          </Tag>
        </Space>
      ),
    },
    {
      title: "Title",
      dataIndex: "title",
      key: "title",
      render: (title: string, record: Evidence) => (
        <div>
          <Text strong>{title}</Text>
          <br />
          <Text type="secondary" style={{ fontSize: 12 }}>
            {record.description?.substring(0, 80) || "No description"}
            {record.description && record.description.length > 80 ? "..." : ""}
          </Text>
        </div>
      ),
    },
    {
      title: "Recorded By",
      dataIndex: "recorded_by",
      key: "recorded_by",
      width: 120,
      render: (id: number) => `User #${id}`,
      responsive: ["md"],
    },
    {
      title: "Date",
      dataIndex: "created_at",
      key: "created_at",
      width: 150,
      render: (date: string) => dayjs(date).format("YYYY-MM-DD HH:mm"),
    },
    {
      title: "Attachments",
      dataIndex: "attachments",
      key: "attachments",
      width: 100,
      render: (attachments: any[]) => (
        <Badge count={attachments.length} showZero />
      ),
      responsive: ["md"],
    },
    {
      title: "Actions",
      key: "actions",
      width: 150,
      render: (_: any, record: Evidence) => (
        <Space>
          <Button
            type="link"
            icon={<EyeOutlined />}
            onClick={() => handleViewEvidence(record.id)}
          >
            View
          </Button>
          {canSubmitEvidence(user?.main_role) && (
            <Popconfirm
              title="Delete Evidence"
              description="Are you sure you want to delete this evidence?"
              onConfirm={() => handleDelete(record.id)}
              okText="Yes"
              cancelText="No"
            >
              <Button type="link" danger icon={<DeleteOutlined />}>
                Delete
              </Button>
            </Popconfirm>
          )}
        </Space>
      ),
    },
  ];

  if (loading) {
    return (
      <Card>
        <Space direction="vertical" size={16} style={{ width: "100%" }}>
          <Skeleton active title={{ width: 220 }} paragraph={{ rows: 2 }} />
          <Skeleton active paragraph={{ rows: 6 }} />
        </Space>
      </Card>
    );
  }

  return (
    <Card
      title={
        <Space>
          <Title level={screens.md ? 4 : 5} style={{ margin: 0 }}>
            Case Evidence
          </Title>
        </Space>
      }
      extra={
        canSubmitEvidence(user?.main_role) && (
          <Button
            type="primary"
            icon={<PlusOutlined />}
            onClick={handleAddEvidence}
            size={screens.md ? "middle" : "small"}
          >
            Add Evidence
          </Button>
        )
      }
    >
      {error && (
        <Alert
          type="error"
          message="Error Loading Evidence"
          description={error}
          showIcon
          style={{ marginBottom: 16 }}
        />
      )}

      <Alert
        type="info"
        showIcon
        message="Case Evidence"
        description="All evidence items registered for this case. Evidence is crucial for investigation and trial."
        style={{ marginBottom: 16 }}
      />

      {evidence.length === 0 ? (
        <Empty
          description="No evidence registered yet"
          image={Empty.PRESENTED_IMAGE_SIMPLE}
        >
          {canSubmitEvidence(user?.main_role) && (
            <Button type="primary" onClick={handleAddEvidence}>
              Add First Evidence
            </Button>
          )}
        </Empty>
      ) : (
        <Table
          columns={columns}
          dataSource={evidence}
          rowKey="id"
          size={screens.md ? "middle" : "small"}
          scroll={{ x: 900 }}
          pagination={{
            pageSize: 10,
            showSizeChanger: !!screens.md,
            showTotal: (total) => `Total ${total} items`,
          }}
        />
      )}

      <div style={{ marginTop: 24, textAlign: "center" }}>
        <Button
          block={!screens.md}
          onClick={() => navigate(`/dashboard/cases/${caseId}`)}
        >
          Back to Case
        </Button>
      </div>
    </Card>
  );
}
