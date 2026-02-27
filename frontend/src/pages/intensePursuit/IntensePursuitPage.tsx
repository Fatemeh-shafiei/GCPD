import { useEffect, useState } from "react";
import { Card, Table, Tag, Alert, Skeleton, Avatar, Typography, Grid } from "antd";
import type { ColumnsType } from "antd/es/table";
import type { SuspectSummary } from "../../lib/api";
import { getIntenseWantedSuspects } from "../../lib/api";

const { Paragraph, Text, Title } = Typography;
const { useBreakpoint } = Grid;

interface PageState {
  data: SuspectSummary[] | null;
  loading: boolean;
  error: string | null;
}

export default function IntensePursuitPage() {
  const screens = useBreakpoint();
  const [state, setState] = useState<PageState>({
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

  const suspects = state.data ?? [];

  const formatReward = (value: number) =>
    new Intl.NumberFormat("fa-IR").format(value);

  const getCrimeLevelTagColor = (level: number) => {
    switch (level) {
      case 4:
        return "red";
      case 1:
        return "orange";
      case 2:
        return "gold";
      case 3:
        return "blue";
      default:
        return "default";
    }
  };

  const columns: ColumnsType<SuspectSummary> = [
    {
      title: "#",
      dataIndex: "rank",
      key: "rank",
      render: (_value, _record, index) => index + 1,
      width: 60,
    },
    {
      title: "Photo",
      dataIndex: "photo",
      key: "photo",
      render: (_value, record) => {
        const initials = record.full_name
          .split(" ")
          .filter(Boolean)
          .map((part) => part[0]?.toUpperCase())
          .join("")
          .slice(0, 2);

        return (
          <Avatar src={record.photo || undefined}>
            {!record.photo && initials}
          </Avatar>
        );
      },
      width: 80,
    },
    {
      title: "Name",
      dataIndex: "full_name",
      key: "full_name",
      render: (value: string, record) => (
        <div>
          <Text strong>{value}</Text>
          {record.role_name && (
            <div>
              <Text type="secondary" style={{ fontSize: 12 }}>
                {record.role_name}
              </Text>
            </div>
          )}
        </div>
      ),
    },
    {
      title: "Crime Level",
      dataIndex: "crime_level",
      key: "crime_level",
      render: (_value, record) => (
        <Tag color={getCrimeLevelTagColor(record.crime_level_raw)}>
          {record.crime_level}
        </Tag>
      ),
    },
    {
      title: "Days Under Pursuit",
      dataIndex: "days_under_pursuit",
      key: "days_under_pursuit",
      render: (value: number) => <Text>{value}</Text>,
    },
    {
      title: "Wanted Score",
      dataIndex: "wanted_score",
      key: "wanted_score",
      render: (value: number) => <Text>{value}</Text>,
      responsive: ["md"],
    },
    {
      title: "Reward (Rials)",
      dataIndex: "reward_amount",
      key: "reward_amount",
      render: (value: number) => (
        <Text strong>{formatReward(value)} ریال</Text>
      ),
    },
    {
      title: "Status",
      dataIndex: "status",
      key: "status",
      render: (value: string) => (
        <Tag color={value === "intense_wanted" ? "red" : "default"}>
          {value}
        </Tag>
      ),
      responsive: ["md"],
    },
  ];

  return (
    <Card>
      <Title level={3} style={{ marginBottom: 8 }}>
        Intensive Pursuit
      </Title>
      <Paragraph type="secondary" style={{ marginBottom: 16 }}>
        Suspects who have been under pursuit for more than one month, ranked by
        time under pursuit and crime severity. Reward is calculated as
        {" "}
        max(Lj) · max(Di) · 20,000,000.
      </Paragraph>

      {state.loading && (
        <div style={{ paddingTop: 16 }}>
          <Skeleton active paragraph={{ rows: 5 }} />
        </div>
      )}

      {!state.loading && state.error && (
        <Alert
          type="error"
          message="Unable to load intensive pursuit list"
          description={state.error}
          showIcon
          style={{ marginTop: 16 }}
        />
      )}

      {!state.loading && !state.error && suspects.length === 0 && (
        <Alert
          type="info"
          message="No suspects are currently under intensive pursuit."
          showIcon
          style={{ marginTop: 16 }}
        />
      )}

      {!state.loading && !state.error && suspects.length > 0 && (
        <Table<SuspectSummary>
          style={{ marginTop: 16 }}
          rowKey={(record) => record.id}
          dataSource={suspects}
          columns={columns}
          size={screens.md ? "middle" : "small"}
          scroll={{ x: 980 }}
          pagination={false}
        />
      )}
    </Card>
  );
}
