import { useEffect, useState } from "react";
import { Card, List, Tag, Skeleton, Alert, Button } from "antd";
import { Link } from "react-router";
import type { DashboardModuleProps } from "../types";
import type { CoronerAssignedEvidence } from "../../../types/evidence";
import { getCoronerAssignedEvidence } from "../../../lib/api";

interface EvidenceState {
  data: CoronerAssignedEvidence[] | null;
  loading: boolean;
  error: string | null;
}

export function CoronerEvidenceModule(_props: DashboardModuleProps) {
  const [state, setState] = useState<EvidenceState>({
    data: null,
    loading: true,
    error: null,
  });

  useEffect(() => {
    let isMounted = true;
    const fetchData = async () => {
      try {
        const evidences = await getCoronerAssignedEvidence();
        if (!isMounted) return;
        setState({ data: evidences, loading: false, error: null });
      } catch (error: any) {
        if (!isMounted) return;
        setState({
          data: null,
          loading: false,
          error: error?.message ?? "Failed to load biological evidence",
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
      <Card title="Biological Evidence Queue" bordered={false}>
        <Skeleton active paragraph={{ rows: 3 }} />
      </Card>
    );
  }

  if (state.error) {
    return (
      <Card title="Biological Evidence Queue" bordered={false}>
        <Alert
          type="error"
          message="Unable to load biological evidence assigned to you"
          description={state.error}
          showIcon
        />
      </Card>
    );
  }

  const evidences = state.data ?? [];

  return (
    <Card
      title="Biological Evidence Queue"
      bordered={false}
      extra={<Tag color="processing">Assigned: {evidences.length}</Tag>}
    >
      {evidences.length === 0 ? (
        <Alert
          type="info"
          message="No biological evidence is currently assigned to you."
          showIcon
        />
      ) : (
        <List
          size="small"
          dataSource={evidences.slice(0, 5)}
          renderItem={(item) => (
            <List.Item>
          <List.Item.Meta
            title={item.title}
            description={item.case_title}
          />
            </List.Item>
          )}
        />
      )}
      <Button style={{ marginTop: 16 }}>
        <Link to="/dashboard/coroner/evidence">Go to Coroner Evidence</Link>
      </Button>
    </Card>
  );
}

