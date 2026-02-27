import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router";
import {
  Alert,
  Badge,
  Button,
  Card,
  Empty,
  Grid,
  Space,
  Table,
  Tabs,
  Tag,
  Typography,
} from "antd";
import type { TabsProps } from "antd";
import type { ColumnsType } from "antd/es/table";
import {
  FileTextOutlined,
  FolderOpenOutlined,
  GlobalOutlined,
  ReloadOutlined,
} from "@ant-design/icons";
import dayjs from "dayjs";
import {
  getMyCases,
  getMyComplainantCases,
  getPublicCases,
  type CaseSummary,
} from "../../lib/api";
import { getCaseStatusColor, getCaseStatusLabel } from "../../types/cases";

const { Title, Text } = Typography;
const { useBreakpoint } = Grid;

function getErrorMessage(error: unknown): string {
  if (error instanceof Error) return error.message;
  if (typeof error === "string") return error;
  return "Unknown error";
}

function isForbidden(message: string): boolean {
  const normalized = message.toLowerCase();
  return (
    normalized.includes("403") ||
    normalized.includes("permission") ||
    normalized.includes("forbidden")
  );
}

function formatCaseType(caseType?: string): string {
  if (!caseType) return "Unknown";
  return caseType;
}

interface CaseTableProps {
  cases: CaseSummary[];
  loading: boolean;
  isMobile: boolean;
  onOpenDetail: (id: number) => void;
  emptyText: string;
}

function CaseTable({
  cases,
  loading,
  isMobile,
  onOpenDetail,
  emptyText,
}: CaseTableProps) {
  const columns: ColumnsType<CaseSummary> = [
    {
      title: "ID",
      dataIndex: "id",
      key: "id",
      width: 80,
      render: (id: number) => `#${id}`,
    },
    {
      title: "Title",
      dataIndex: "title",
      key: "title",
      render: (title: string, record: CaseSummary) => (
        <div style={{ minWidth: 0 }}>
          <Text
            strong
            style={{
              display: "block",
              overflow: "hidden",
              textOverflow: "ellipsis",
              whiteSpace: "nowrap",
            }}
            title={title}
          >
            {title}
          </Text>
          <Text type="secondary" style={{ fontSize: 12 }}>
            {record.complainants_count ?? 0} complainants · {record.suspects_count ?? 0}{" "}
            suspects
          </Text>
        </div>
      ),
    },
    {
      title: "Type",
      dataIndex: "case_type",
      key: "case_type",
      width: 150,
      render: (value?: string) => formatCaseType(value),
      responsive: ["md"],
    },
    {
      title: "Status",
      dataIndex: "status",
      key: "status",
      width: 180,
      render: (status: string) => (
        <Tag color={getCaseStatusColor(status)}>{getCaseStatusLabel(status)}</Tag>
      ),
    },
    {
      title: "Location",
      dataIndex: "location",
      key: "location",
      width: 180,
      ellipsis: true,
      responsive: ["lg"],
    },
    {
      title: "Public",
      dataIndex: "is_public",
      key: "is_public",
      width: 110,
      render: (isPublic?: boolean) => (
        <Tag color={isPublic ? "green" : "default"}>
          {isPublic ? "Public" : "Private"}
        </Tag>
      ),
      responsive: ["md"],
    },
    {
      title: "Created",
      dataIndex: "created_at",
      key: "created_at",
      width: 160,
      render: (value: string) => dayjs(value).format("YYYY-MM-DD"),
      responsive: ["lg"],
    },
    {
      title: "Actions",
      key: "actions",
      width: 110,
      render: (_: unknown, record: CaseSummary) => (
        <Button type="link" onClick={() => onOpenDetail(record.id)}>
          View
        </Button>
      ),
    },
  ];

  if (!loading && cases.length === 0) {
    return <Empty description={emptyText} />;
  }

  return (
    <Table<CaseSummary>
      columns={columns}
      dataSource={cases}
      loading={loading}
      rowKey="id"
      size={isMobile ? "small" : "middle"}
      scroll={{ x: 980 }}
      pagination={{
        pageSize: 10,
        showSizeChanger: !isMobile,
      }}
      onRow={(record) => ({
        onClick: () => onOpenDetail(record.id),
        style: { cursor: "pointer" },
      })}
    />
  );
}

export default function CasesPage() {
  const navigate = useNavigate();
  const screens = useBreakpoint();

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [involvedCases, setInvolvedCases] = useState<CaseSummary[]>([]);
  const [complainantCases, setComplainantCases] = useState<CaseSummary[]>([]);
  const [publicCases, setPublicCases] = useState<CaseSummary[]>([]);

  const [canViewInvolvedTab, setCanViewInvolvedTab] = useState(true);

  const loadCases = async () => {
    setLoading(true);
    setError(null);

    const [involvedResult, complainantResult, publicResult] =
      await Promise.allSettled([
        getMyCases(),
        getMyComplainantCases(),
        getPublicCases(),
      ]);

    const errors: string[] = [];

    if (involvedResult.status === "fulfilled") {
      setCanViewInvolvedTab(true);
      setInvolvedCases(involvedResult.value);
    } else {
      const message = getErrorMessage(involvedResult.reason);
      if (isForbidden(message)) {
        setCanViewInvolvedTab(false);
        setInvolvedCases([]);
      } else {
        errors.push(`Assigned cases: ${message}`);
      }
    }

    if (complainantResult.status === "fulfilled") {
      setComplainantCases(complainantResult.value);
    } else {
      errors.push(`Complainant cases: ${getErrorMessage(complainantResult.reason)}`);
      setComplainantCases([]);
    }

    if (publicResult.status === "fulfilled") {
      setPublicCases(publicResult.value);
    } else {
      errors.push(`Public cases: ${getErrorMessage(publicResult.reason)}`);
      setPublicCases([]);
    }

    if (errors.length > 0) {
      setError(errors.join(" | "));
    }

    setLoading(false);
  };

  useEffect(() => {
    void loadCases();
  }, []);

  const tabItems = useMemo(() => {
    const items: TabsProps["items"] = [];

    if (canViewInvolvedTab) {
      items.push({
        key: "involved",
        label: (
          <Space>
            <FolderOpenOutlined />
            Assigned To Me
            <Badge count={involvedCases.length} showZero={false} />
          </Space>
        ),
        children: (
          <CaseTable
            cases={involvedCases}
            loading={loading}
            isMobile={!screens.md}
            onOpenDetail={(id) => navigate(`/dashboard/cases/${id}`)}
            emptyText="No cases are currently assigned to you."
          />
        ),
      });
    }

    items.push({
      key: "complainant",
      label: (
        <Space>
          <FileTextOutlined />
          My Case Requests
          <Badge count={complainantCases.length} showZero={false} />
        </Space>
      ),
      children: (
        <CaseTable
          cases={complainantCases}
          loading={loading}
          isMobile={!screens.md}
          onOpenDetail={(id) => navigate(`/dashboard/cases/${id}`)}
          emptyText="No cases found where you are a complainant."
        />
      ),
    });

    items.push({
      key: "public",
      label: (
        <Space>
          <GlobalOutlined />
          Public Cases
          <Badge count={publicCases.length} showZero={false} />
        </Space>
      ),
      children: (
        <CaseTable
          cases={publicCases}
          loading={loading}
          isMobile={!screens.md}
          onOpenDetail={(id) => navigate(`/dashboard/cases/${id}`)}
          emptyText="No public cases available."
        />
      ),
    });

    return items;
  }, [
    canViewInvolvedTab,
    complainantCases,
    involvedCases,
    loading,
    navigate,
    publicCases,
    screens.md,
  ]);

  return (
    <Card
      title={
        <Space>
          <FolderOpenOutlined />
          <Title level={screens.md ? 4 : 5} style={{ margin: 0 }}>
            Cases
          </Title>
        </Space>
      }
      extra={
        <Space wrap>
          <Button
            type="primary"
            size={screens.md ? "middle" : "small"}
            onClick={() => navigate("/dashboard/complaints/file")}
          >
            File Complaint
          </Button>
          <Button
            icon={<ReloadOutlined />}
            size={screens.md ? "middle" : "small"}
            onClick={loadCases}
          >
            Refresh
          </Button>
        </Space>
      }
    >
      {error && (
        <Alert
          type="error"
          message="Some case data could not be loaded"
          description={error}
          showIcon
          style={{ marginBottom: 16 }}
        />
      )}

      <Tabs
        items={tabItems}
        destroyOnHidden
        tabBarGutter={screens.md ? 24 : 8}
      />
    </Card>
  );
}
