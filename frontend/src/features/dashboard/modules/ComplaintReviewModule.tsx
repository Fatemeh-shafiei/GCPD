import { useEffect, useState } from "react";
import { Card, List, Tag, Skeleton, Alert, Button } from "antd";
import { Link } from "react-router";
import type { DashboardModuleProps } from "../types";
import type { Complaint } from "../../../lib/api";
import { getAssignedComplaints } from "../../../lib/api";

interface ComplaintsState {
  data: Complaint[] | null;
  loading: boolean;
  error: string | null;
}

export function ComplaintReviewModule(_props: DashboardModuleProps) {
  const [state, setState] = useState<ComplaintsState>({
    data: null,
    loading: true,
    error: null,
  });

  useEffect(() => {
    let isMounted = true;
    const fetchData = async () => {
      try {
        const complaints = await getAssignedComplaints();
        if (!isMounted) return;
        setState({ data: complaints, loading: false, error: null });
      } catch (error: any) {
        if (!isMounted) return;
        setState({
          data: null,
          loading: false,
          error: error?.message ?? "Failed to load review queue",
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
      <Card title="Complaint Review Queue" bordered={false}>
        <Skeleton active paragraph={{ rows: 3 }} />
      </Card>
    );
  }

  if (state.error) {
    return (
      <Card title="Complaint Review Queue" bordered={false}>
        <Alert
          type="error"
          message="Unable to load complaints assigned to you"
          description={state.error}
          showIcon
        />
      </Card>
    );
  }

  const complaints = state.data ?? [];

  return (
    <Card
      title="Complaint Review Queue"
      bordered={false}
      extra={<Tag color="processing">Assigned: {complaints.length}</Tag>}
    >
      {complaints.length === 0 ? (
        <Alert
          type="info"
          message="No complaints are currently assigned to you for review."
          showIcon
        />
      ) : (
        <List
          size="small"
          dataSource={complaints.slice(0, 5)}
          renderItem={(complaint) => (
            <List.Item
              actions={[
                <Link
                  key="view"
                  to={`/dashboard/complaints/${complaint.id}`}
                >
                  Open
                </Link>,
              ]}
            >
              <List.Item.Meta
                title={complaint.text}
                description={complaint.location}
              />
            </List.Item>
          )}
        />
      )}
      <Button style={{ marginTop: 16 }}>
        <Link to="/dashboard/complaints">Go to Complaints</Link>
      </Button>
    </Card>
  );
}

