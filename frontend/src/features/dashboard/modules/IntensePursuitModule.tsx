import { useEffect, useState } from "react";
import { Card, List, Tag, Skeleton, Alert, Button } from "antd";
import { Link } from "react-router";
import type { DashboardModuleProps } from "../types";
import type { SuspectSummary } from "../../../lib/api";
import { getIntenseWantedSuspects } from "../../../lib/api";

interface IntensePursuitState {
  data: SuspectSummary[] | null;
  loading: boolean;
  error: string | null;
}

export function IntensePursuitModule(_props: DashboardModuleProps) {
  const [state, setState] = useState<IntensePursuitState>({
    data: null,
    loading: true,
    error: null,
  });

  useEffect(() => {
    let isMounted = true;

    const fetchData = async () => {
      try {
        const suspects = await getIntenseWantedSuspects();
        if (!isMounted) return;
        setState({ data: suspects, loading: false, error: null });
      } catch (error: any) {
        if (!isMounted) return;
        setState({
          data: null,
          loading: false,
          error:
            error?.message ??
            "Failed to load suspects under intensive pursuit.",
        });
      }
    };

    fetchData();

    return () => {
      isMounted = false;
    };
  }, []);

  if (state.loading) {
    return (
      <Card title="Intensive Pursuit" bordered={false}>
        <Skeleton active paragraph={{ rows: 3 }} />
      </Card>
    );
  }

  if (state.error) {
    return (
      <Card title="Intensive Pursuit" bordered={false}>
        <Alert
          type="error"
          message="Unable to load intensive pursuit list"
          description={state.error}
          showIcon
        />
      </Card>
    );
  }

  const suspects = state.data ?? [];

  const formatReward = (value: number) =>
    new Intl.NumberFormat("fa-IR").format(value);

  return (
    <Card
      title="Intensive Pursuit"
      bordered={false}
      extra={
        <Tag color={suspects.length ? "processing" : "default"}>
          Suspects: {suspects.length}
        </Tag>
      }
    >
      {suspects.length === 0 ? (
        <Alert
          type="info"
          message="No suspects are currently under intensive pursuit."
          showIcon
        />
      ) : (
        <List
          size="small"
          dataSource={suspects.slice(0, 5)}
          renderItem={(item, index) => (
            <List.Item>
              <List.Item.Meta
                title={`${index + 1}. ${item.full_name}`}
                description={
                  <>
                    <Tag color="geekblue">{item.crime_level}</Tag>
                    <Tag color="gold">
                      Days: {item.days_under_pursuit.toString()}
                    </Tag>
                    <Tag color="red">
                      Reward: {formatReward(item.reward_amount)} ریال
                    </Tag>
                  </>
                }
              />
            </List.Item>
          )}
        />
      )}
      <Button style={{ marginTop: 16 }}>
        <Link to="/dashboard/intense-pursuit">View full list</Link>
      </Button>
    </Card>
  );
}

