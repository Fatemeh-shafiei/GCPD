import { useEffect, useMemo, useState } from "react";
import { Alert, Button, Card, List, Skeleton, Space, Tag, Typography } from "antd";
import { Link } from "react-router";
import dayjs from "dayjs";
import type { DashboardModuleProps } from "../types";
import { getInterrogations, type InterrogationRecord } from "../../../lib/api";
import {
  isDetective,
  isSergeant,
  isCaptain,
  isChief,
  type UserRole,
} from "../../../types/roles";

const { Text } = Typography;

interface InterrogationState {
  data: InterrogationRecord[] | null;
  loading: boolean;
  error: string | null;
}

function getActionableCount(
  records: InterrogationRecord[],
  role: UserRole | null | undefined,
) {
  if (isDetective(role)) {
    return records.filter(
      (row) => row.status === "pending" && row.detective_score === null,
    ).length;
  }
  if (isSergeant(role)) {
    return records.filter(
      (row) => row.status === "pending" && row.sergeant_score === null,
    ).length;
  }
  if (isCaptain(role)) {
    return records.filter((row) => row.status === "captain_review").length;
  }
  if (isChief(role)) {
    return records.filter((row) => row.status === "chief_review").length;
  }
  return 0;
}

function getStatusColor(status: InterrogationRecord["status"]) {
  const map: Record<InterrogationRecord["status"], string> = {
    pending: "default",
    captain_review: "processing",
    chief_review: "gold",
    approved: "success",
    completed: "purple",
  };
  return map[status] ?? "default";
}

export function InterrogationModule(props: DashboardModuleProps) {
  const [state, setState] = useState<InterrogationState>({
    data: null,
    loading: true,
    error: null,
  });

  useEffect(() => {
    let isMounted = true;
    const load = async () => {
      try {
        const data = await getInterrogations();
        if (!isMounted) return;
        setState({ data, loading: false, error: null });
      } catch (error: any) {
        if (!isMounted) return;
        setState({
          data: null,
          loading: false,
          error: error?.message ?? "Failed to load interrogations",
        });
      }
    };
    void load();
    return () => {
      isMounted = false;
    };
  }, []);

  const rows = state.data ?? [];
  const actionableCount = useMemo(
    () => getActionableCount(rows, props.user.main_role),
    [rows, props.user.main_role],
  );

  if (state.loading) {
    return (
      <Card title="Interrogation Workflow" bordered={false}>
        <Skeleton active paragraph={{ rows: 3 }} />
      </Card>
    );
  }

  if (state.error) {
    return (
      <Card title="Interrogation Workflow" bordered={false}>
        <Alert
          type="error"
          message="Unable to load interrogation queue"
          description={state.error}
          showIcon
        />
      </Card>
    );
  }

  return (
    <Card
      title="Interrogation Workflow"
      bordered={false}
      extra={<Tag color="processing">Pending Actions: {actionableCount}</Tag>}
    >
      {rows.length === 0 ? (
        <Alert
          type="info"
          showIcon
          message="No interrogations are currently visible for your role."
        />
      ) : (
        <List
          size="small"
          dataSource={rows.slice(0, 5)}
          renderItem={(item) => (
            <List.Item
              actions={[
                <Tag key="status" color={getStatusColor(item.status)}>
                  {item.status.replace(/_/g, " ")}
                </Tag>,
              ]}
            >
              <List.Item.Meta
                title={item.case_title || `Case #${item.case}`}
                description={
                  <Space size={6} wrap>
                    <Text type="secondary">Suspect: {item.suspect_username || "-"}</Text>
                    <Text type="secondary">
                      {dayjs(item.date_time).format("YYYY-MM-DD HH:mm")}
                    </Text>
                  </Space>
                }
              />
            </List.Item>
          )}
        />
      )}

      <Button style={{ marginTop: 16 }}>
        <Link to="/dashboard/interrogations">Open Interrogation Center</Link>
      </Button>
    </Card>
  );
}
