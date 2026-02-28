import { useEffect, useMemo, useState } from "react";
import {
  Alert,
  Button,
  Card,
  Descriptions,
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
import {
  getCaseDetail,
  getInterrogations,
  type CaseDetail,
  type InterrogationRecord,
} from "../../../lib/api";
import {
  isDetective,
  isSergeant,
  isCaptain,
  isChief,
  type UserRole,
} from "../../../types/roles";
import { getCaseStatusColor, getCaseStatusLabel } from "../../../types/cases";

const { Text } = Typography;
const { useBreakpoint } = Grid;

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
  const screens = useBreakpoint();
  const [state, setState] = useState<InterrogationState>({
    data: null,
    loading: true,
    error: null,
  });
  const [selectedRecord, setSelectedRecord] = useState<InterrogationRecord | null>(null);
  const [selectedCase, setSelectedCase] = useState<CaseDetail | null>(null);
  const [caseLoading, setCaseLoading] = useState(false);
  const [caseError, setCaseError] = useState<string | null>(null);
  const [caseCache, setCaseCache] = useState<Record<number, CaseDetail>>({});

  const getUserName = (value: any): string => {
    if (!value) return "-";
    const first = value.first_name?.trim();
    const last = value.last_name?.trim();
    const full = [first, last].filter(Boolean).join(" ").trim();
    return full || value.username || "-";
  };

  const selectInterrogation = async (record: InterrogationRecord) => {
    setSelectedRecord(record);
    setCaseError(null);
    const cached = caseCache[record.case];
    if (cached) {
      setSelectedCase(cached);
      return;
    }

    setCaseLoading(true);
    try {
      const detail = await getCaseDetail(record.case);
      setSelectedCase(detail);
      setCaseCache((prev) => ({
        ...prev,
        [record.case]: detail,
      }));
    } catch (error: any) {
      setSelectedCase(null);
      setCaseError(error?.message ?? "Failed to load case details.");
    } finally {
      setCaseLoading(false);
    }
  };

  useEffect(() => {
    let isMounted = true;
    const load = async () => {
      try {
        const data = await getInterrogations();
        if (!isMounted) return;
        setState({ data, loading: false, error: null });
        if (data.length > 0) {
          void selectInterrogation(data[0]);
        }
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
        <>
          <List
            size="small"
            dataSource={rows.slice(0, 5)}
            renderItem={(item) => {
              const selected = selectedRecord?.id === item.id;
              return (
                <List.Item
                  onClick={() => {
                    void selectInterrogation(item);
                  }}
                  style={{
                    cursor: "pointer",
                    background: selected ? "rgba(24, 144, 255, 0.12)" : undefined,
                    borderRadius: 8,
                    paddingInline: 8,
                  }}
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
              );
            }}
          />

          {selectedRecord && (
            <Card
              size="small"
              style={{ marginTop: 12 }}
              title={`Selected Case #${selectedRecord.case}`}
            >
              {caseLoading ? (
                <Text type="secondary">Loading case context...</Text>
              ) : caseError ? (
                <Alert type="warning" showIcon message={caseError} />
              ) : selectedCase ? (
                <Descriptions
                  size="small"
                  column={1}
                  labelStyle={{ width: screens.md ? 140 : 120 }}
                >
                  <Descriptions.Item label="Case Title">
                    {selectedCase.title || selectedRecord.case_title || "-"}
                  </Descriptions.Item>
                  <Descriptions.Item label="Case Status">
                    <Tag color={getCaseStatusColor(selectedCase.status || "")}>
                      {getCaseStatusLabel(selectedCase.status || "-")}
                    </Tag>
                  </Descriptions.Item>
                  <Descriptions.Item label="Location">
                    {selectedRecord.location || "-"}
                  </Descriptions.Item>
                  <Descriptions.Item label="Detective">
                    {selectedCase.detective_name || getUserName(selectedCase.detective)}
                  </Descriptions.Item>
                  <Descriptions.Item label="Sergeant">
                    {selectedCase.sergeant_name || getUserName(selectedCase.sergeant)}
                  </Descriptions.Item>
                </Descriptions>
              ) : (
                <Text type="secondary">Select an interrogation to load case info.</Text>
              )}
            </Card>
          )}
        </>
      )}

      <Button style={{ marginTop: 16 }}>
        <Link to="/dashboard/interrogations">Open Interrogation Center</Link>
      </Button>
    </Card>
  );
}
