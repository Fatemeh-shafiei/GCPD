import { useEffect, useState } from "react";
import { Alert, Button, Card, Grid, List, Skeleton, Space, Tag, Typography } from "antd";
import { Link } from "react-router";
import dayjs from "dayjs";
import type { DashboardModuleProps } from "../types";
import {
  getMyCases,
  getMyComplainantCases,
  type CaseSummary,
} from "../../../lib/api";
import { getCaseStatusColor, getCaseStatusLabel } from "../../../types/cases";

const { useBreakpoint } = Grid;
const { Text } = Typography;

interface CasesModuleState {
  assignedCases: CaseSummary[];
  complainantCases: CaseSummary[];
  loading: boolean;
  error: string | null;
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

function dedupeById(cases: CaseSummary[]): CaseSummary[] {
  const byId = new Map<number, CaseSummary>();
  for (const item of cases) {
    if (!byId.has(item.id)) {
      byId.set(item.id, item);
      continue;
    }

    const current = byId.get(item.id)!;
    if (dayjs(item.created_at).isAfter(dayjs(current.created_at))) {
      byId.set(item.id, item);
    }
  }

  return Array.from(byId.values()).sort((a, b) =>
    dayjs(b.created_at).valueOf() - dayjs(a.created_at).valueOf(),
  );
}

export function MyCasesModule(_props: DashboardModuleProps) {
  const screens = useBreakpoint();
  const [state, setState] = useState<CasesModuleState>({
    assignedCases: [],
    complainantCases: [],
    loading: true,
    error: null,
  });

  useEffect(() => {
    let mounted = true;

    const loadData = async () => {
      const [assignedResult, complainantResult] = await Promise.allSettled([
        getMyCases(),
        getMyComplainantCases(),
      ]);

      if (!mounted) return;

      let assignedCases: CaseSummary[] = [];
      let complainantCases: CaseSummary[] = [];
      const errors: string[] = [];

      if (assignedResult.status === "fulfilled") {
        assignedCases = assignedResult.value;
      } else {
        const message = getErrorMessage(assignedResult.reason);
        if (!isForbidden(message)) {
          errors.push(`Assigned cases: ${message}`);
        }
      }

      if (complainantResult.status === "fulfilled") {
        complainantCases = complainantResult.value;
      } else {
        errors.push(`Complainant cases: ${getErrorMessage(complainantResult.reason)}`);
      }

      setState({
        assignedCases,
        complainantCases,
        loading: false,
        error: errors.length > 0 ? errors.join(" | ") : null,
      });
    };

    void loadData();

    return () => {
      mounted = false;
    };
  }, []);

  if (state.loading) {
    return (
      <Card title="My Cases" bordered={false}>
        <Skeleton active paragraph={{ rows: 3 }} />
      </Card>
    );
  }

  const relatedCases = dedupeById([
    ...state.assignedCases,
    ...state.complainantCases,
  ]);

  return (
    <Card
      title="My Cases"
      bordered={false}
      extra={
        <Space wrap>
          <Tag color="processing">Related: {relatedCases.length}</Tag>
          <Tag color="blue">Assigned: {state.assignedCases.length}</Tag>
          <Tag color="default">As Complainant: {state.complainantCases.length}</Tag>
        </Space>
      }
    >
      {state.error && (
        <Alert
          type="warning"
          showIcon
          style={{ marginBottom: 12 }}
          message="Some case data could not be loaded"
          description={state.error}
        />
      )}

      {relatedCases.length === 0 ? (
        <Alert
          type="info"
          message="No case linked to your account yet."
          showIcon
        />
      ) : (
        <List
          size="small"
          dataSource={relatedCases.slice(0, 5)}
          renderItem={(item) => (
            <List.Item>
              <div
                style={{
                  width: "100%",
                  display: "flex",
                  gap: 12,
                  alignItems: screens.md ? "center" : "flex-start",
                  flexWrap: screens.md ? "nowrap" : "wrap",
                }}
              >
                <div style={{ minWidth: 0, flex: 1 }}>
                  <Text
                    strong
                    style={{
                      display: "block",
                      overflow: "hidden",
                      textOverflow: "ellipsis",
                      whiteSpace: "nowrap",
                    }}
                    title={item.title}
                  >
                    {item.title}
                  </Text>
                  <Text type="secondary" style={{ fontSize: 12 }}>
                    Case #{item.id} · {dayjs(item.created_at).format("YYYY-MM-DD")}
                  </Text>
                </div>

                <Tag
                  color={getCaseStatusColor(item.status)}
                  style={{ marginInlineEnd: 0, whiteSpace: "nowrap" }}
                >
                  {getCaseStatusLabel(item.status)}
                </Tag>

                <Link to={`/dashboard/cases/${item.id}`}>View</Link>
              </div>
            </List.Item>
          )}
        />
      )}

      <Space wrap style={{ marginTop: 16 }}>
        <Button type="primary" size={screens.md ? "middle" : "small"}>
          <Link to="/dashboard/cases">Open Cases</Link>
        </Button>
      </Space>
    </Card>
  );
}
