import { useEffect, useState } from "react";
import { Card, List, Skeleton, Alert, Button, Tag, Space } from "antd";
import { Link } from "react-router";
import type { DashboardModuleProps } from "../types";
import { getMyCases, getMyComplainantCases, type CaseSummary } from "../../../lib/api";

interface CasesState {
  loading: boolean;
  error: string | null;
  policeCases: CaseSummary[];
  complainantCases: CaseSummary[];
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
      try {
        const [police, complainant] = await Promise.allSettled([
          getMyCases(),
          getMyComplainantCases(),
        ]);

        if (!isMounted) return;

        const policeCases =
          police.status === "fulfilled" ? police.value.slice(0, 5) : [];
        const complainantCases =
          complainant.status === "fulfilled"
            ? complainant.value.slice(0, 5)
            : [];

        const errorMessages: string[] = [];
        if (police.status === "rejected" && police.reason instanceof Error) {
          errorMessages.push(police.reason.message);
        }
        if (
          complainant.status === "rejected" &&
          complainant.reason instanceof Error
        ) {
          errorMessages.push(complainant.reason.message);
        }

        setState({
          loading: false,
          error: errorMessages[0] ?? null,
          policeCases,
          complainantCases,
        });
      } catch (err) {
        if (!isMounted) return;
        const message =
          err instanceof Error ? err.message : "Failed to load cases.";
        setState({
          loading: false,
          error: message,
          policeCases: [],
          complainantCases: [],
        });
      }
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
          type="error"
          message="Unable to load cases"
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
              <Space
                style={{ marginBottom: 4, fontSize: 12 }}
                direction="horizontal"
              >
                <Tag color="blue">Assigned as police</Tag>
              </Space>
              <List
                size="small"
                dataSource={state.policeCases}
                renderItem={(item) => (
                  <List.Item
                    actions={[
                      <Link
                        key="report"
                        to={`/dashboard/cases/${item.id}/report`}
                      >
                        Report
                      </Link>,
                    ]}
                  >
                    <List.Item.Meta
                      title={item.title || `Case #${item.id}`}
                      description={item.location || "No location specified"}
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
                      <Link
                        key="report"
                        to={`/dashboard/cases/${item.id}/report`}
                      >
                        Report
                      </Link>,
                    ]}
                  >
                    <List.Item.Meta
                      title={item.title || `Case #${item.id}`}
                      description={item.location || "No location specified"}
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

