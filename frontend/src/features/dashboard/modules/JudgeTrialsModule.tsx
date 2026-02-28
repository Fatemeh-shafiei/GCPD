import { useEffect, useMemo, useState } from "react";
import {
  Alert,
  Button,
  Card,
  Grid,
  List,
  Skeleton,
  Space,
  Tag,
  Typography,
} from "antd";
import { Link } from "react-router";
import dayjs from "dayjs";
import type { DashboardModuleProps } from "../types";
import { getMyTrials, type TrialSummary } from "../../../lib/api";

const { Text } = Typography;
const { useBreakpoint } = Grid;

interface TrialsState {
  data: TrialSummary[] | null;
  loading: boolean;
  error: string | null;
}

function getTrialStatusColor(status: string): string {
  if (status === "scheduled") return "blue";
  if (status === "in_progress") return "processing";
  if (status === "completed") return "success";
  if (status === "cancelled") return "error";
  return "default";
}

export function JudgeTrialsModule(_props: DashboardModuleProps) {
  const screens = useBreakpoint();
  const isMobile = !screens.md;
  const [state, setState] = useState<TrialsState>({
    data: null,
    loading: true,
    error: null,
  });

  useEffect(() => {
    let isMounted = true;
    const load = async () => {
      try {
        const data = await getMyTrials();
        if (!isMounted) return;
        setState({ data, loading: false, error: null });
      } catch (error: any) {
        if (!isMounted) return;
        setState({
          data: null,
          loading: false,
          error: error?.message ?? "Failed to load assigned trials.",
        });
      }
    };
    void load();
    return () => {
      isMounted = false;
    };
  }, []);

  const rows = state.data ?? [];
  const statusCounts = useMemo(() => {
    const counts = {
      scheduled: 0,
      in_progress: 0,
      completed: 0,
      cancelled: 0,
    };
    for (const row of rows) {
      if (row.status in counts) {
        counts[row.status as keyof typeof counts] += 1;
      }
    }
    return counts;
  }, [rows]);

  if (state.loading) {
    return (
      <Card title="Judge Trials" bordered={false}>
        <Skeleton active paragraph={{ rows: 3 }} />
      </Card>
    );
  }

  if (state.error) {
    return (
      <Card title="Judge Trials" bordered={false}>
        <Alert
          type="error"
          showIcon
          message="Unable to load trials"
          description={state.error}
        />
      </Card>
    );
  }

  return (
    <Card
      title="Judge Trials"
      bordered={false}
      extra={<Tag color="processing">Assigned: {rows.length}</Tag>}
    >
      <Space wrap size={[6, 6]} style={{ marginBottom: 12 }}>
        <Tag color="blue">Scheduled: {statusCounts.scheduled}</Tag>
        <Tag color="processing">In Progress: {statusCounts.in_progress}</Tag>
        <Tag color="success">Completed: {statusCounts.completed}</Tag>
      </Space>

      {rows.length === 0 ? (
        <Alert
          type="info"
          showIcon
          message="No trials are currently assigned to you."
        />
      ) : (
        <List
          size="small"
          dataSource={rows.slice(0, 5)}
          renderItem={(trial) => (
            <List.Item>
              <div style={{ width: "100%" }}>
                <List.Item.Meta
                  title={
                    <Space wrap>
                      <Text strong>{`Trial #${trial.id}`}</Text>
                      <Tag color={getTrialStatusColor(trial.status)}>
                        {trial.status.replace(/_/g, " ")}
                      </Tag>
                    </Space>
                  }
                  description={
                    <Space direction="vertical" size={0}>
                      <Text type="secondary">{`Case #${trial.case_id}`}</Text>
                      <Text type="secondary" style={{ fontSize: 12 }}>
                        {trial.scheduled_at
                          ? `Scheduled: ${dayjs(trial.scheduled_at).format("YYYY-MM-DD HH:mm")}`
                          : "Not scheduled"}
                      </Text>
                    </Space>
                  }
                />
                <div style={{ marginTop: 8 }}>
                  <Link to={`/dashboard/trials/${trial.case_id}/dossier`}>
                    Open Dossier
                  </Link>
                </div>
              </div>
            </List.Item>
          )}
        />
      )}

      <Button block={isMobile} style={{ marginTop: 16 }}>
        <Link to="/dashboard/trials">Open Trial Center</Link>
      </Button>
    </Card>
  );
}
