import { useEffect, useState } from "react";
import { Card, List, Tag, Skeleton, Alert, Button, Space, Grid, Typography } from "antd";
import { Link } from "react-router";
import type { DashboardModuleProps } from "../types";
import {
  ComplaintStatus,
  ComplaintStatusColors,
  ComplaintStatusLabels,
  type ComplaintStatusType,
} from "../../../types/roles";
import type { Complaint } from "../../../lib/api";
import { getUserComplaints } from "../../../lib/api";

interface ComplaintsState {
  data: Complaint[] | null;
  loading: boolean;
  error: string | null;
}

const { useBreakpoint } = Grid;
const { Text } = Typography;

export function MyComplaintsModule(_props: DashboardModuleProps) {
  const screens = useBreakpoint();
  const [state, setState] = useState<ComplaintsState>({
    data: null,
    loading: true,
    error: null,
  });

  useEffect(() => {
    let isMounted = true;
    const fetchData = async () => {
      try {
        const complaints = await getUserComplaints();
        if (!isMounted) return;
        setState({ data: complaints, loading: false, error: null });
      } catch (error: any) {
        if (!isMounted) return;
        setState({
          data: null,
          loading: false,
          error: error?.message ?? "Failed to load complaints",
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
      <Card title="My Complaints" bordered={false}>
        <Skeleton active paragraph={{ rows: 3 }} />
      </Card>
    );
  }

  if (state.error) {
    return (
      <Card title="My Complaints" bordered={false}>
        <Alert
          type="error"
          message="Unable to load complaints"
          description={state.error}
          showIcon
        />
      </Card>
    );
  }

  const complaints = state.data ?? [];
  const openCount = complaints.filter(
    (c) =>
      c.status !== ComplaintStatus.CLOSED &&
      c.status !== ComplaintStatus.DISCARDED,
  ).length;
  const closedCount = complaints.length - openCount;

  return (
    <Card
      title="My Complaints"
      bordered={false}
      extra={
        <Space wrap>
          <Tag color="processing">Open: {openCount}</Tag>
          <Tag color="default">Closed: {closedCount}</Tag>
        </Space>
      }
    >
      {complaints.length === 0 ? (
        <Alert
          type="info"
          message="You have not filed any complaints yet."
          showIcon
        />
      ) : (
        <List
          size="small"
          dataSource={complaints.slice(0, 5)}
          renderItem={(complaint) => (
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
                <div style={{ flex: 1, minWidth: 0 }}>
                  <Text
                    strong
                    style={{
                      display: "block",
                      overflow: "hidden",
                      textOverflow: "ellipsis",
                      whiteSpace: "nowrap",
                    }}
                    title={complaint.text}
                  >
                    {complaint.text}
                  </Text>
                  <Text
                    type="secondary"
                    style={{
                      display: "block",
                      overflow: "hidden",
                      textOverflow: "ellipsis",
                      whiteSpace: "nowrap",
                    }}
                    title={complaint.location}
                  >
                    {complaint.location}
                  </Text>
                </div>

                <Tag
                  style={{ marginInlineEnd: 0, whiteSpace: "nowrap" }}
                  color={
                    ComplaintStatusColors[
                      complaint.status as ComplaintStatusType
                    ] || "default"
                  }
                >
                  {ComplaintStatusLabels[
                    complaint.status as ComplaintStatusType
                  ] ?? complaint.status}
                </Tag>

                <Link to={`/dashboard/complaints/${complaint.id}`}>View</Link>
              </div>
            </List.Item>
          )}
        />
      )}
      <Space wrap style={{ marginTop: 16 }}>
        <Button type="primary" size={screens.md ? "middle" : "small"}>
          <Link to="/dashboard/complaints/file">File Complaint</Link>
        </Button>
        <Button size={screens.md ? "middle" : "small"}>
          <Link to="/dashboard/complaints">View All</Link>
        </Button>
      </Space>
    </Card>
  );
}
