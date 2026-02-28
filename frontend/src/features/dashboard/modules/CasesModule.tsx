import { useEffect, useState } from "react";
import {
  Card,
  List,
  Skeleton,
  Alert,
  Button,
  Tag,
  Space,
  Typography,
  Grid,
} from "antd";
import { Link } from "react-router";
import dayjs from "dayjs";
import type { DashboardModuleProps } from "../types";
import { getMyCases, getMyComplainantCases, type CaseSummary } from "../../../lib/api";
import { getCaseStatusColor, getCaseStatusLabel } from "../../../types/cases";

const { Text } = Typography;
const { useBreakpoint } = Grid;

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
  const screens = useBreakpoint();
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
  const isCompact = !screens.md;
  const titleFontSize = isCompact ? 15 : 16;
  const metaFontSize = isCompact ? 12 : 13;

  const renderCaseRow = (item: CaseSummary) => (
    <List.Item style={{ paddingBlock: 14 }}>
      <div
        style={{
          width: "100%",
          display: "flex",
          flexDirection: isCompact ? "column" : "row",
          alignItems: isCompact ? "flex-start" : "center",
          justifyContent: "space-between",
          gap: isCompact ? 8 : 12,
        }}
      >
        <Space
          direction="vertical"
          size={4}
          style={{
            minWidth: 0,
            flex: "1 1 auto",
          }}
        >
          <Space size={[8, 6]} wrap>
            <Text
              strong
              style={{
                fontSize: titleFontSize,
                lineHeight: 1.35,
                overflowWrap: "anywhere",
              }}
            >
              {item.title || `Case #${item.id}`}
            </Text>
            <Tag color={getCaseStatusColor(item.status)}>
              {getCaseStatusLabel(item.status)}
            </Tag>
          </Space>
          <Text type="secondary" style={{ fontSize: metaFontSize }}>
            {item.location || "No location"} · {dayjs(item.created_at).format("YYYY-MM-DD")}
          </Text>
        </Space>

        <Space
          split={<Text type="secondary">|</Text>}
          size={isCompact ? 6 : 10}
          wrap
          style={{ whiteSpace: "nowrap" }}
        >
          <Link to={`/dashboard/cases/${item.id}`}>View</Link>
          <Link to={`/dashboard/cases/${item.id}/report`}>Report</Link>
        </Space>
      </div>
    </List.Item>
  );

  return (
    <Card
      title="My Cases"
      bordered={false}
      extra={
        <Link to="/dashboard/cases">
          <Button size="small">Open Cases</Button>
        </Link>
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
                renderItem={renderCaseRow}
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
                renderItem={renderCaseRow}
              />
            </>
          )}
        </>
      )}
    </Card>
  );
}
