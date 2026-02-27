import { useEffect, useState } from "react";
import { Card, List, Skeleton, Alert, Button, Tag, Space, Typography } from "antd";
import { Link } from "react-router";
import dayjs from "dayjs";
import type { DashboardModuleProps } from "../types";
import { getMyCases, getMyComplainantCases, type CaseSummary } from "../../../lib/api";
import { getCaseStatusColor, getCaseStatusLabel } from "../../../types/cases";

const { Text } = Typography;

interface CasesState {
  loading: boolean;
  error: string | null;
  policeCases: CaseSummary[];
  complainantCases: CaseSummary[];
}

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

export function CasesModule(_props: DashboardModuleProps) {
  const [state, setState] = useState<CasesState>({
    loading: true,
    error: null,
    policeCases: [],
    complainantCases: [],
  });

  useEffect(() => {
    let isMounted = true;

    const load = async () => {
      const [police, complainant] = await Promise.allSettled([
        getMyCases(),
        getMyComplainantCases(),
      ]);

      if (!isMounted) return;

      const policeCases = police.status === "fulfilled" ? police.value.slice(0, 5) : [];
      const complainantCases =
        complainant.status === "fulfilled" ? complainant.value.slice(0, 5) : [];

      const errorMessages: string[] = [];
      if (police.status === "rejected") {
        const msg = getErrorMessage(police.reason);
        if (!isForbidden(msg)) errorMessages.push(msg);
      }
      if (complainant.status === "rejected") {
        errorMessages.push(getErrorMessage(complainant.reason));
      }

      setState({
        loading: false,
        error: errorMessages[0] ?? null,
        policeCases,
        complainantCases,
      });
    };

    void load();
    return () => {
      isMounted = false;
    };
  }, []);

  if (state.loading) {
    return (
      <Card title="My Cases" bordered={false}>
        <Skeleton active paragraph={{ rows: 3 }} />
      </Card>
    );
  }

  const hasAnyCases =
    state.policeCases.length > 0 || state.complainantCases.length > 0;

  return (
    <Card
      title="My Cases"
      bordered={false}
      extra={
        <Button size="small">
          <Link to="/dashboard/cases">Open Cases</Link>
        </Button>
      }
    >
      {state.error && (
        <Alert
          type="warning"
          message="Some case data could not be loaded"
          description={state.error}
          showIcon
          style={{ marginBottom: 8 }}
        />
      )}

      {!hasAnyCases ? (
        <Alert
          type="info"
          showIcon
          message="No cases are currently associated with your account."
        />
      ) : (
        <>
          {state.policeCases.length > 0 && (
            <>
              <Space style={{ marginBottom: 4, fontSize: 12 }} direction="horizontal">
                <Tag color="blue">Assigned as police</Tag>
              </Space>
              <List
                size="small"
                dataSource={state.policeCases}
                renderItem={(item) => (
                  <List.Item
                    actions={[
                      <Link key="view" to={`/dashboard/cases/${item.id}`}>
                        View
                      </Link>,
                      <Link key="report" to={`/dashboard/cases/${item.id}/report`}>
                        Report
                      </Link>,
                    ]}
                  >
                    <List.Item.Meta
                      title={
                        <Space>
                          <span>{item.title || `Case #${item.id}`}</span>
                          <Tag color={getCaseStatusColor(item.status)}>
                            {getCaseStatusLabel(item.status)}
                          </Tag>
                        </Space>
                      }
                      description={
                        <Text type="secondary" style={{ fontSize: 12 }}>
                          {item.location || "No location"} ·{" "}
                          {dayjs(item.created_at).format("YYYY-MM-DD")}
                        </Text>
                      }
                    />
                  </List.Item>
                )}
              />
            </>
          )}

          {state.complainantCases.length > 0 && (
            <>
              <Space
                style={{ marginTop: 8, marginBottom: 4, fontSize: 12 }}
                direction="horizontal"
              >
                <Tag color="gold">As complainant</Tag>
              </Space>
              <List
                size="small"
                dataSource={state.complainantCases}
                renderItem={(item) => (
                  <List.Item
                    actions={[
                      <Link key="view" to={`/dashboard/cases/${item.id}`}>
                        View
                      </Link>,
                      <Link key="report" to={`/dashboard/cases/${item.id}/report`}>
                        Report
                      </Link>,
                    ]}
                  >
                    <List.Item.Meta
                      title={
                        <Space>
                          <span>{item.title || `Case #${item.id}`}</span>
                          <Tag color={getCaseStatusColor(item.status)}>
                            {getCaseStatusLabel(item.status)}
                          </Tag>
                        </Space>
                      }
                      description={
                        <Text type="secondary" style={{ fontSize: 12 }}>
                          {item.location || "No location"} ·{" "}
                          {dayjs(item.created_at).format("YYYY-MM-DD")}
                        </Text>
                      }
                    />
                  </List.Item>
                )}
              />
            </>
          )}
        </>
      )}
    </Card>
  );
}
