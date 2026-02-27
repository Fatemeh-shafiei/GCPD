import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router";
import {
  Alert,
  Button,
  Card,
  Empty,
  Grid,
  Progress,
  Skeleton,
  Space,
  Table,
  Tag,
  Typography,
} from "antd";
import type { ColumnsType } from "antd/es/table";
import dayjs from "dayjs";
import { getMyTrials, type TrialSummary } from "../../lib/api";

const { Title, Text } = Typography;
const { useBreakpoint } = Grid;

interface TrialsState {
  loading: boolean;
  error: string | null;
  rows: TrialSummary[];
}

function getTrialStatusColor(status: string): string {
  if (status === "scheduled") return "blue";
  if (status === "in_progress") return "processing";
  if (status === "completed") return "success";
  if (status === "cancelled") return "error";
  return "default";
}

function getTrialProgressPercent(status: string): number {
  if (status === "scheduled") return 20;
  if (status === "in_progress") return 65;
  if (status === "completed") return 100;
  if (status === "cancelled") return 100;
  return 0;
}

export default function TrialsPage() {
  const navigate = useNavigate();
  const screens = useBreakpoint();
  const tableScrollY = screens.xl ? 560 : screens.md ? 440 : 320;
  const tableScrollX = screens.md ? 960 : 820;
  const [state, setState] = useState<TrialsState>({
    loading: true,
    error: null,
    rows: [],
  });

  useEffect(() => {
    let isMounted = true;
    const load = async () => {
      setState((prev) => ({ ...prev, loading: true, error: null }));
      try {
        const rows = await getMyTrials();
        if (!isMounted) return;
        setState({ loading: false, error: null, rows });
      } catch (err) {
        if (!isMounted) return;
        const message =
          err instanceof Error ? err.message : "Failed to load assigned trials.";
        setState({ loading: false, error: message, rows: [] });
      }
    };
    void load();
    return () => {
      isMounted = false;
    };
  }, []);

  const counts = useMemo(() => {
    const tracker = {
      scheduled: 0,
      in_progress: 0,
      completed: 0,
      cancelled: 0,
    };
    for (const row of state.rows) {
      if (row.status in tracker) {
        tracker[row.status as keyof typeof tracker] += 1;
      }
    }
    return tracker;
  }, [state.rows]);

  const columns: ColumnsType<TrialSummary> = [
    {
      title: "Trial",
      key: "trial",
      width: 190,
      render: (_value, record) => (
        <Space direction="vertical" size={0}>
          <Text strong>{`Trial #${record.id}`}</Text>
          <Text type="secondary" style={{ fontSize: 12 }}>{`Case #${record.case_id}`}</Text>
        </Space>
      ),
    },
    {
      title: "Status",
      dataIndex: "status",
      key: "status",
      width: 150,
      render: (status: string) => (
        <Tag color={getTrialStatusColor(status)}>{status.replace(/_/g, " ")}</Tag>
      ),
    },
    {
      title: "Progress",
      key: "progress",
      width: 220,
      responsive: ["sm"],
      render: (_value, record) => (
        <Progress
          percent={getTrialProgressPercent(record.status)}
          size="small"
          status={record.status === "cancelled" ? "exception" : undefined}
          showInfo={false}
        />
      ),
    },
    {
      title: "Scheduled",
      dataIndex: "scheduled_at",
      key: "scheduled_at",
      width: 180,
      responsive: ["lg"],
      render: (value: string | null) =>
        value ? dayjs(value).format("YYYY-MM-DD HH:mm") : "-",
    },
    {
      title: "Started",
      dataIndex: "started_at",
      key: "started_at",
      width: 180,
      responsive: ["lg"],
      render: (value: string | null) =>
        value ? dayjs(value).format("YYYY-MM-DD HH:mm") : "-",
    },
    {
      title: "Actions",
      key: "actions",
      width: 180,
      render: (_value, record) => (
        <Button
          size={screens.md ? "middle" : "small"}
          block={!screens.md}
          onClick={() => navigate(`/dashboard/trials/${record.case_id}/dossier`)}
        >
          Open Dossier
        </Button>
      ),
    },
  ];

  if (state.loading) {
    return (
      <Card>
        <Space direction="vertical" size={16} style={{ width: "100%" }}>
          <Skeleton active title={{ width: 260 }} paragraph={{ rows: 2 }} />
          <Skeleton active paragraph={{ rows: 8 }} />
        </Space>
      </Card>
    );
  }

  return (
    <Card>
      <Space direction="vertical" size={16} style={{ width: "100%" }}>
        <div>
          <Title level={screens.md ? 4 : 5} style={{ margin: 0 }}>
            Trial Center
          </Title>
          <Text type="secondary">
            Trials assigned to you as judge, with dossier access and verdict workflow.
          </Text>
        </div>

        <Space wrap size={[8, 8]}>
          <Tag color="blue">Scheduled: {counts.scheduled}</Tag>
          <Tag color="processing">In Progress: {counts.in_progress}</Tag>
          <Tag color="success">Completed: {counts.completed}</Tag>
          <Tag color="error">Cancelled: {counts.cancelled}</Tag>
        </Space>

        {state.error && (
          <Alert type="error" showIcon message="Unable to load trials" description={state.error} />
        )}

        {state.rows.length === 0 ? (
          <Empty
            image={Empty.PRESENTED_IMAGE_SIMPLE}
            description="No trials are currently assigned to your account."
          />
        ) : (
          <Table
            rowKey="id"
            columns={columns}
            dataSource={state.rows}
            size={screens.md ? "middle" : "small"}
            scroll={{ x: tableScrollX, y: tableScrollY }}
            pagination={{
              pageSize: screens.md ? 10 : 6,
              showSizeChanger: !!screens.md,
              showTotal: (total) => `Total ${total} trials`,
            }}
          />
        )}
      </Space>
    </Card>
  );
}
