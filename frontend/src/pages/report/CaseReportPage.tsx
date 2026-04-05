import { useEffect, useMemo, useState } from "react";
import { useNavigate, useParams } from "react-router";
import {
  Alert,
  Button,
  Card,
  Col,
  Descriptions,
  Empty,
  Grid,
  Row,
  Skeleton,
  Space,
  Table,
  Tag,
  Typography,
} from "antd";
import type { ColumnsType } from "antd/es/table";
import dayjs from "dayjs";
import { useAuth } from "../../store/authStore";
import { UserRole } from "../../types/roles";
import {
  getCaseDetail,
  getCaseEvidence,
  getCaseSuspects,
  getTrialCaseDossier,
  type Evidence,
  type InterrogationFlow,
  type SuspectDossier,
  type TrialCaseDossier,
  type TrialDecisionFlow,
} from "../../lib/api";

const { Title, Text } = Typography;
const { useBreakpoint } = Grid;

type AnySuspect = SuspectDossier & {
  user?: any;
};

interface FallbackReportData {
  caseDetail: any | null;
  suspects: AnySuspect[];
  evidence: Evidence[];
}

export default function CaseReportPage() {
  const { caseId } = useParams<{ caseId: string }>();
  const navigate = useNavigate();
  const { user } = useAuth();
  const screens = useBreakpoint();

  const isJudge = user?.main_role === UserRole.JUDGE;

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [dossier, setDossier] = useState<TrialCaseDossier | null>(null);
  const [fallback, setFallback] = useState<FallbackReportData | null>(null);

  useEffect(() => {
    const loadReport = async () => {
      if (!caseId) {
        setError("Case id is missing from URL.");
        setLoading(false);
        return;
      }

      setLoading(true);
      setError(null);
      setDossier(null);
      setFallback(null);

      try {
        const data = await getTrialCaseDossier(Number(caseId));
        setDossier(data);
      } catch (err) {
        const message =
          err instanceof Error ? err.message : "Failed to load trial dossier.";

        if (isJudge) {
          setError(message);
          setLoading(false);
          return;
        }

        // Non-judge fallback: compose report from granular endpoints.
        try {
          const [caseDetail, suspects, evidence] = await Promise.all([
            getCaseDetail(Number(caseId)),
            getCaseSuspects(Number(caseId)),
            getCaseEvidence(Number(caseId)),
          ]);

          setFallback({
            caseDetail,
            suspects: (suspects ?? []) as AnySuspect[],
            evidence: evidence ?? [],
          });
        } catch (fallbackErr) {
          const fbMessage =
            fallbackErr instanceof Error
              ? fallbackErr.message
              : "Failed to load case report.";
          setError(fbMessage);
        }
      } finally {
        setLoading(false);
      }
    };

    void loadReport();
  }, [caseId, isJudge]);

  const caseMeta = useMemo(() => {
    if (dossier) {
      return dossier.case;
    }
    return fallback?.caseDetail ?? null;
  }, [dossier, fallback]);

  const suspects: AnySuspect[] = useMemo(() => {
    if (dossier) {
      return (dossier.suspects ?? []) as AnySuspect[];
    }
    return fallback?.suspects ?? [];
  }, [dossier, fallback]);

  const evidence: Evidence[] = useMemo(() => {
    if (dossier) {
      return dossier.evidence ?? [];
    }
    return fallback?.evidence ?? [];
  }, [dossier, fallback]);

  const interrogations: InterrogationFlow[] = useMemo(() => {
    if (dossier) {
      return dossier.interrogations ?? [];
    }
    return [];
  }, [dossier]);

  const trialDecisions: TrialDecisionFlow[] = useMemo(() => {
    if (dossier) {
      return dossier.flows?.trial_decisions ?? [];
    }
    return [];
  }, [dossier]);

  const renderCaseHeader = () => {
    const title = caseMeta?.title || `Case #${caseMeta?.id ?? caseId}`;
    const status = caseMeta?.status as string | undefined;
    const occurredAt = caseMeta?.occurred_at as string | undefined;
    const createdAt = caseMeta?.created_at as string | undefined;
    const location = caseMeta?.location as string | undefined;

    const trial = dossier?.trial ?? null;

    return (
      <Card type="inner">
        <Row gutter={[16, 16]}>
          <Col xs={24} md={14}>
            <Space direction="vertical" size={4}>
              <Title level={screens.md ? 4 : 5} style={{ margin: 0 }}>
                {title}
              </Title>
              <Space wrap>
                {status && (
                  <Tag color="blue" style={{ textTransform: "capitalize" }}>
                    {status.replace(/_/g, " ")}
                  </Tag>
                )}
                {caseMeta?.case_type && (
                  <Tag>
                    {(caseMeta.case_type as string).replace(/_/g, " ")}
                  </Tag>
                )}
              </Space>
              <Text type="secondary">
                Occurred at:{" "}
                {occurredAt
                  ? dayjs(occurredAt).format("YYYY-MM-DD HH:mm")
                  : "Unknown"}
              </Text>
              <Text type="secondary">
                Created at:{" "}
                {createdAt
                  ? dayjs(createdAt).format("YYYY-MM-DD HH:mm")
                  : "Unknown"}
              </Text>
              {location && (
                <Text type="secondary">Location: {location}</Text>
              )}
            </Space>
          </Col>
          <Col xs={24} md={10}>
            <Descriptions
              size={screens.md ? "small" : "small"}
              column={1}
              labelStyle={{ fontWeight: 500 }}
            >
              {trial && (
                <>
                  <Descriptions.Item label="Judge">
                    {trial.judge
                      ? `${trial.judge.first_name} ${trial.judge.last_name}`.trim() ||
                        trial.judge.username
                      : "Not assigned"}
                  </Descriptions.Item>
                  <Descriptions.Item label="Courtroom">
                    {trial.courtroom || "-"}
                  </Descriptions.Item>
                  <Descriptions.Item label="Trial Status">
                    <Tag color="purple" style={{ textTransform: "capitalize" }}>
                      {trial.status.replace(/_/g, " ")}
                    </Tag>
                  </Descriptions.Item>
                </>
              )}
            </Descriptions>
          </Col>
        </Row>
      </Card>
    );
  };

  const suspectColumns: ColumnsType<AnySuspect> = [
    {
      title: "Suspect",
      key: "suspect",
      render: (_, record) => {
        const user = record.user;
        const fullName = user
          ? `${user.first_name} ${user.last_name}`.trim() || user.username
          : "Unknown";
        return (
          <Space direction="vertical" size={0}>
            <Text strong>{fullName}</Text>
            {user?.national_id && (
              <Text type="secondary" style={{ fontSize: 12 }}>
                National ID: {user.national_id}
              </Text>
            )}
          </Space>
        );
      },
    },
    {
      title: "Status",
      dataIndex: "status",
      key: "status",
      width: 160,
      render: (status: string) => (
        <Tag color="volcano" style={{ textTransform: "capitalize" }}>
          {status.replace(/_/g, " ")}
        </Tag>
      ),
    },
    {
      title: "Crime Level",
      dataIndex: "crime_level",
      key: "crime_level",
      width: 120,
      render: (value: number | null) =>
        value ? `Level ${value}` : "Not set",
    },
    {
      title: "Reward Amount",
      dataIndex: "reward_amount",
      key: "reward_amount",
      width: 160,
      render: (value: number) =>
        typeof value === "number"
          ? `${value.toLocaleString("en-US")} Rials`
          : "-",
    },
  ];

  const evidenceColumns: ColumnsType<Evidence> = [
    {
      title: "Title",
      dataIndex: "title",
      key: "title",
      render: (title: string, record: Evidence) => (
        <Space direction="vertical" size={0}>
          <Text strong>{title}</Text>
          <Text type="secondary" style={{ fontSize: 12 }}>
            {record.description?.slice(0, 80) ||
              "No description provided."}
            {record.description && record.description.length > 80 ? "..." : ""}
          </Text>
        </Space>
      ),
    },
    {
      title: "Type",
      dataIndex: "evidence_type",
      key: "evidence_type",
      width: 130,
      render: (value: string) => (
        <Tag color="geekblue" style={{ textTransform: "capitalize" }}>
          {value.replace(/_/g, " ")}
        </Tag>
      ),
    },
    {
      title: "Registered At",
      dataIndex: "created_at",
      key: "created_at",
      width: 180,
      render: (value: string) =>
        value ? dayjs(value).format("YYYY-MM-DD HH:mm") : "-",
    },
  ];

  const interrogationColumns: ColumnsType<InterrogationFlow> = [
    {
      title: "Suspect",
      key: "suspect",
      render: (_, record) => {
        const user = record.suspect_data as any;
        const fullName = user
          ? `${user.first_name} ${user.last_name}`.trim() || user.username
          : "Unknown";
        return <Text strong>{fullName}</Text>;
      },
    },
    {
      title: "Date",
      dataIndex: "date_time",
      key: "date_time",
      width: 180,
      render: (value: string) =>
        value ? dayjs(value).format("YYYY-MM-DD HH:mm") : "-",
    },
    {
      title: "Status",
      dataIndex: "review_outcome",
      key: "review_outcome",
      width: 140,
      render: (value: InterrogationFlow["review_outcome"]) => {
        let color: string = "default";
        if (value === "approved") color = "green";
        else if (value === "rejected") color = "red";
        else color = "gold";
        return (
          <Tag color={color} style={{ textTransform: "capitalize" }}>
            {value}
          </Tag>
        );
      },
    },
  ];

  const decisionsColumns: ColumnsType<TrialDecisionFlow> = [
    {
      title: "Suspect",
      key: "suspect",
      render: (_, record) => {
        const user = record.suspect?.user as any;
        const fullName = user
          ? `${user.first_name} ${user.last_name}`.trim() || user.username
          : "Unknown";
        return <Text strong>{fullName}</Text>;
      },
    },
    {
      title: "Verdict",
      dataIndex: "verdict",
      key: "verdict",
      width: 160,
      render: (value: string) => {
        const normalized = value.replace(/_/g, " ");
        const isConvicted = value.toLowerCase().includes("convicted");
        const color = isConvicted ? "red" : "green";
        return (
          <Tag color={color} style={{ textTransform: "capitalize" }}>
            {normalized}
          </Tag>
        );
      },
    },
    {
      title: "Title",
      dataIndex: "title",
      key: "title",
    },
    {
      title: "Decided At",
      dataIndex: "decided_at",
      key: "decided_at",
      width: 180,
      render: (value: string) =>
        value ? dayjs(value).format("YYYY-MM-DD HH:mm") : "-",
    },
  ];

  if (loading) {
    return (
      <Card>
        <Space direction="vertical" size={16} style={{ width: "100%" }}>
          <Skeleton
            active
            title={{ width: 260 }}
            paragraph={{ rows: 2, width: "90%" }}
          />
          <Skeleton active paragraph={{ rows: 6 }} />
        </Space>
      </Card>
    );
  }

  if (error) {
    return (
      <Card>
        <Space direction="vertical" size={16} style={{ width: "100%" }}>
          <Title level={screens.md ? 4 : 5} style={{ margin: 0 }}>
            Case Report
          </Title>
          <Alert
            type="error"
            showIcon
            message="Could not load case report"
            description={error}
          />
          <Button
            onClick={() => navigate(-1)}
            size={screens.md ? "middle" : "small"}
          >
            Go Back
          </Button>
        </Space>
      </Card>
    );
  }

  if (!dossier && !fallback) {
    return (
      <Card>
        <Empty description="No report data is available for this case." />
        <Button
          style={{ marginTop: 16 }}
          onClick={() => navigate(-1)}
          size={screens.md ? "middle" : "small"}
        >
          Go Back
        </Button>
      </Card>
    );
  }

  return (
    <Card>
      <Space direction="vertical" size={16} style={{ width: "100%" }}>
        <Space
          direction={screens.md ? "horizontal" : "vertical"}
          style={{ width: "100%", justifyContent: "space-between" }}
        >
          <div>
            <Title level={screens.md ? 4 : 5} style={{ margin: 0 }}>
              General Case Report
            </Title>
            <Text type="secondary">
              Aggregated view of case details, suspects, evidence, interrogations
              and trial decisions.
            </Text>
          </div>
          <Button
            onClick={() => navigate(`/dashboard/cases/${caseId}/evidence`)}
            size={screens.md ? "middle" : "small"}
          >
            Back to Case Evidence
          </Button>
        </Space>

        {renderCaseHeader()}

        <Row gutter={[16, 16]}>
          <Col xs={24} lg={14}>
            <Card
              type="inner"
              title="Suspects"
              style={{ marginTop: 16 }}
              bodyStyle={{ paddingTop: 12 }}
            >
              {suspects.length === 0 ? (
                <Empty
                  description="No suspects are currently associated with this case."
                  image={Empty.PRESENTED_IMAGE_SIMPLE}
                />
              ) : (
                <Table
                  columns={suspectColumns}
                  dataSource={suspects}
                  rowKey="id"
                  size={screens.md ? "middle" : "small"}
                  scroll={{ x: 700 }}
                  pagination={{
                    pageSize: 5,
                    showSizeChanger: !!screens.md,
                    showTotal: (total) => `Total ${total} suspects`,
                  }}
                />
              )}
            </Card>
          </Col>

          <Col xs={24} lg={10}>
            <Card
              type="inner"
              title="Evidence Summary"
              style={{ marginTop: 16 }}
              bodyStyle={{ paddingTop: 12 }}
            >
              {evidence.length === 0 ? (
                <Empty
                  description="No evidence has been registered for this case yet."
                  image={Empty.PRESENTED_IMAGE_SIMPLE}
                />
              ) : (
                <Table
                  columns={evidenceColumns}
                  dataSource={evidence.slice(0, 5)}
                  rowKey="id"
                  size={screens.md ? "middle" : "small"}
                  pagination={false}
                  scroll={{ x: 500 }}
                />
              )}
            </Card>
          </Col>
        </Row>

        {interrogations.length > 0 && (
          <Card
            type="inner"
            title="Interrogations & Reviews"
            style={{ marginTop: 16 }}
            bodyStyle={{ paddingTop: 12 }}
          >
            <Table
              columns={interrogationColumns}
              dataSource={interrogations}
              rowKey="id"
              size={screens.md ? "middle" : "small"}
              scroll={{ x: 600 }}
              pagination={{
                pageSize: 5,
                showSizeChanger: !!screens.md,
              }}
            />
          </Card>
        )}

        {trialDecisions.length > 0 && (
          <Card
            type="inner"
            title="Trial Decisions"
            style={{ marginTop: 16 }}
            bodyStyle={{ paddingTop: 12 }}
          >
            <Table
              columns={decisionsColumns}
              dataSource={trialDecisions}
              rowKey="id"
              size={screens.md ? "middle" : "small"}
              scroll={{ x: 700 }}
              pagination={false}
            />
          </Card>
        )}
      </Space>
    </Card>
  );
}

