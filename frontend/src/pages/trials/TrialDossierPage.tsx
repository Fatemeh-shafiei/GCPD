import { useEffect, useMemo, useState } from "react";
import { useNavigate, useParams } from "react-router";
import {
  Alert,
  Button,
  Card,
  Descriptions,
  Empty,
  Form,
  Grid,
  Input,
  Modal,
  Progress,
  Select,
  Skeleton,
  Space,
  Steps,
  Table,
  Tag,
  Typography,
  message,
} from "antd";
import type { ColumnsType } from "antd/es/table";
import dayjs from "dayjs";
import {
  getTrialCaseDossier,
  submitTrialResult,
  type Evidence,
  type InterrogationFlow,
  type SuspectDossier,
  type TrialCaseDossier,
  type TrialDecisionFlow,
  type TrialResultPayload,
} from "../../lib/api";
import { getCaseStatusColor, getCaseStatusLabel } from "../../types/cases";

const { Title, Text, Paragraph } = Typography;
const { useBreakpoint } = Grid;

type VerdictValue = TrialResultPayload["verdict"];

interface VerdictFormValues {
  suspect_id: number;
  verdict: VerdictValue;
  title: string;
  description: string;
}

type DossierDetailPayload =
  | { type: "suspect"; record: SuspectDossier }
  | { type: "evidence"; record: Evidence }
  | { type: "interrogation"; record: InterrogationFlow }
  | { type: "decision"; record: TrialDecisionFlow };

function getTrialStatusColor(status: string): string {
  if (status === "scheduled") return "blue";
  if (status === "in_progress") return "processing";
  if (status === "completed") return "success";
  if (status === "cancelled") return "error";
  return "default";
}

function getVerdictColor(verdict: string): string {
  if (verdict === "convicted") return "volcano";
  if (verdict === "acquitted") return "green";
  return "default";
}

function getPersonName(suspect: SuspectDossier): string {
  const user = suspect.user;
  if (!user) return `Suspect #${suspect.id}`;
  const first = user.first_name?.trim();
  const last = user.last_name?.trim();
  const full = [first, last].filter(Boolean).join(" ").trim();
  return full || user.username || `User #${user.id}`;
}

export default function TrialDossierPage() {
  const { caseId } = useParams<{ caseId: string }>();
  const navigate = useNavigate();
  const screens = useBreakpoint();
  const isMobile = !screens.md;
  const baseTableY = screens.xl ? 380 : screens.md ? 320 : 240;
  const [form] = Form.useForm<VerdictFormValues>();

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [dossier, setDossier] = useState<TrialCaseDossier | null>(null);
  const [verdictModalOpen, setVerdictModalOpen] = useState(false);
  const [verdictTarget, setVerdictTarget] = useState<SuspectDossier | null>(null);
  const [detailPayload, setDetailPayload] = useState<DossierDetailPayload | null>(null);

  const numericCaseId = Number(caseId);

  const loadDossier = async () => {
    if (!numericCaseId || Number.isNaN(numericCaseId)) {
      setError("Invalid case id.");
      setLoading(false);
      return;
    }

    setLoading(true);
    setError(null);
    try {
      const data = await getTrialCaseDossier(numericCaseId);
      setDossier(data);
    } catch (err) {
      const messageText =
        err instanceof Error ? err.message : "Failed to load trial dossier.";
      setError(messageText);
      setDossier(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadDossier();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [numericCaseId]);

  const decisionsBySuspect = useMemo(() => {
    const map = new Map<number, TrialDecisionFlow>();
    for (const decision of dossier?.flows?.trial_decisions ?? []) {
      map.set(decision.suspect.id, decision);
    }
    return map;
  }, [dossier]);

  const totalSuspects = dossier?.suspects?.length ?? 0;
  const decidedCount = dossier?.flows?.trial_decisions?.length ?? 0;
  const pendingCount = Math.max(0, totalSuspects - decidedCount);
  const canSubmitVerdict =
    dossier?.trial.status !== "completed" && dossier?.trial.status !== "cancelled";

  const trialStepCurrent = useMemo(() => {
    if (!dossier) return 0;
    if (dossier.trial.status === "scheduled") return 0;
    if (dossier.trial.status === "in_progress") return 1;
    return 2;
  }, [dossier]);

  const openVerdictModal = (suspect: SuspectDossier) => {
    const existing = decisionsBySuspect.get(suspect.id);
    setVerdictTarget(suspect);
    form.setFieldsValue({
      suspect_id: suspect.id,
      verdict: (existing?.verdict as VerdictValue | undefined) ?? "convicted",
      title: existing?.title ?? "",
      description: existing?.description ?? "",
    });
    setVerdictModalOpen(true);
  };

  const closeVerdictModal = () => {
    setVerdictModalOpen(false);
    setVerdictTarget(null);
    form.resetFields();
  };

  const openDetailModal = (payload: DossierDetailPayload) => {
    setDetailPayload(payload);
  };

  const closeDetailModal = () => {
    setDetailPayload(null);
  };

  const getUserDisplay = (user: any): string => {
    if (!user) return "-";
    const full = `${user.first_name ?? ""} ${user.last_name ?? ""}`.trim();
    return full || user.username || "-";
  };

  const getDetailTitle = (): string => {
    if (!detailPayload) return "Details";
    if (detailPayload.type === "suspect") return `Suspect Details • ${getPersonName(detailPayload.record)}`;
    if (detailPayload.type === "evidence") return `Evidence Details • ${detailPayload.record.title}`;
    if (detailPayload.type === "interrogation")
      return `Interrogation Details • #${detailPayload.record.id}`;
    return `Trial Decision Details • #${detailPayload.record.id}`;
  };

  const handleSubmitVerdict = async () => {
    if (!dossier) return;
    try {
      const values = await form.validateFields();
      setSubmitting(true);
      await submitTrialResult(dossier.trial.id, values);
      message.success("Verdict recorded successfully.");
      closeVerdictModal();
      await loadDossier();
    } catch (err) {
      const messageText =
        err instanceof Error ? err.message : "Failed to submit verdict.";
      if (messageText) {
        message.error(messageText);
      }
    } finally {
      setSubmitting(false);
    }
  };

  const suspectColumns: ColumnsType<SuspectDossier> = [
    {
      title: "Suspect",
      key: "suspect",
      render: (_value, record) => (
        <Space direction="vertical" size={0}>
          <Button
            type="link"
            size="small"
            style={{ padding: 0, height: "auto", fontWeight: 600 }}
            onClick={() => openDetailModal({ type: "suspect", record })}
          >
            {getPersonName(record)}
          </Button>
          <Text type="secondary" style={{ fontSize: 12 }}>
            {record.user?.national_id ? `National ID: ${record.user.national_id}` : `ID: ${record.id}`}
          </Text>
        </Space>
      ),
    },
    {
      title: "Current Status",
      dataIndex: "status",
      key: "status",
      width: 170,
      render: (value: string) => <Tag color="default">{value.replace(/_/g, " ")}</Tag>,
    },
    {
      title: "Trial Verdict",
      key: "trial_verdict",
      width: 170,
      render: (_value, record) => {
        const decision = decisionsBySuspect.get(record.id);
        if (!decision) {
          return <Tag>pending</Tag>;
        }
        return (
          <Tag color={getVerdictColor(decision.verdict)}>
            {decision.verdict.replace(/_/g, " ")}
          </Tag>
        );
      },
    },
    {
      title: "Action",
      key: "action",
      width: 250,
      render: (_value, record) => {
        const decision = decisionsBySuspect.get(record.id);
        return (
          <Space wrap>
            <Button
              size={screens.md ? "middle" : "small"}
              type={decision ? "default" : "primary"}
              disabled={!canSubmitVerdict}
              onClick={() => openVerdictModal(record)}
            >
              {decision ? "Update Verdict" : "Submit Verdict"}
            </Button>
            <Button
              size={screens.md ? "middle" : "small"}
              onClick={() => openDetailModal({ type: "suspect", record })}
            >
              Details
            </Button>
          </Space>
        );
      },
    },
  ];

  const evidenceColumns: ColumnsType<Evidence> = [
    {
      title: "Evidence",
      key: "evidence",
      render: (_value, record) => (
        <Space direction="vertical" size={0}>
          <Button
            type="link"
            size="small"
            style={{ padding: 0, height: "auto", fontWeight: 600 }}
            onClick={() => openDetailModal({ type: "evidence", record })}
          >
            {record.title}
          </Button>
          <Text type="secondary" style={{ fontSize: 12 }}>
            {record.description || "No description"}
          </Text>
        </Space>
      ),
    },
    {
      title: "Type",
      dataIndex: "evidence_type",
      key: "evidence_type",
      width: 150,
      render: (value: string) => <Tag color="geekblue">{value.replace(/_/g, " ")}</Tag>,
    },
    {
      title: "Created",
      dataIndex: "created_at",
      key: "created_at",
      width: 170,
      render: (value: string) => dayjs(value).format("YYYY-MM-DD HH:mm"),
    },
    {
      title: "Actions",
      key: "actions",
      width: 220,
      render: (_value, record) => (
        <Space wrap>
          <Button
            size={screens.md ? "middle" : "small"}
            onClick={() => openDetailModal({ type: "evidence", record })}
          >
            Details
          </Button>
          <Button
            size={screens.md ? "middle" : "small"}
            onClick={() => navigate(`/dashboard/cases/${dossier?.case?.id}/evidence/${record.id}`)}
          >
            Open Evidence
          </Button>
        </Space>
      ),
    },
  ];

  const interrogationColumns: ColumnsType<InterrogationFlow> = [
    {
      title: "Suspect",
      key: "suspect",
      render: (_value, record) => {
        const suspect = record.suspect_data;
        const fullName = suspect
          ? `${suspect.first_name} ${suspect.last_name}`.trim() || suspect.username
          : `User #${record.suspect}`;
        return (
          <Button
            type="link"
            size="small"
            style={{ padding: 0, height: "auto" }}
            onClick={() => openDetailModal({ type: "interrogation", record })}
          >
            {fullName}
          </Button>
        );
      },
    },
    {
      title: "Review Status",
      dataIndex: "review_outcome",
      key: "review_outcome",
      width: 150,
      render: (value: string) => (
        <Tag color={value === "approved" ? "success" : value === "rejected" ? "error" : "default"}>
          {value}
        </Tag>
      ),
    },
    {
      title: "Detective/Sergeant",
      key: "scores",
      width: 190,
      render: (_value, record) => (
        <Text type="secondary">
          {record.detective_score ?? "-"} / {record.sergeant_score ?? "-"}
        </Text>
      ),
    },
    {
      title: "Date",
      dataIndex: "date_time",
      key: "date_time",
      width: 170,
      render: (value: string) => dayjs(value).format("YYYY-MM-DD HH:mm"),
    },
    {
      title: "Actions",
      key: "actions",
      width: 130,
      render: (_value, record) => (
        <Button
          size={screens.md ? "middle" : "small"}
          onClick={() => openDetailModal({ type: "interrogation", record })}
        >
          Details
        </Button>
      ),
    },
  ];

  const decisionColumns: ColumnsType<TrialDecisionFlow> = [
    {
      title: "Suspect",
      key: "suspect",
      render: (_value, record) => (
        <Button
          type="link"
          size="small"
          style={{ padding: 0, height: "auto" }}
          onClick={() => openDetailModal({ type: "decision", record })}
        >
          {getPersonName(record.suspect)}
        </Button>
      ),
    },
    {
      title: "Verdict",
      dataIndex: "verdict",
      key: "verdict",
      width: 130,
      render: (value: string) => (
        <Tag color={getVerdictColor(value)}>{value.replace(/_/g, " ")}</Tag>
      ),
    },
    {
      title: "Title",
      dataIndex: "title",
      key: "title",
      render: (value: string) => value || "-",
    },
    {
      title: "Decided At",
      dataIndex: "decided_at",
      key: "decided_at",
      width: 170,
      render: (value: string) => dayjs(value).format("YYYY-MM-DD HH:mm"),
    },
    {
      title: "Actions",
      key: "actions",
      width: 220,
      render: (_value, record) => (
        <Space wrap>
          <Button
            size={screens.md ? "middle" : "small"}
            onClick={() => openDetailModal({ type: "decision", record })}
          >
            Details
          </Button>
          <Button
            size={screens.md ? "middle" : "small"}
            disabled={!canSubmitVerdict}
            onClick={() => openVerdictModal(record.suspect)}
          >
            Update Verdict
          </Button>
        </Space>
      ),
    },
  ];

  if (loading) {
    return (
      <Card>
        <Space direction="vertical" size={16} style={{ width: "100%" }}>
          <Skeleton active title={{ width: 240 }} paragraph={{ rows: 3 }} />
          <Skeleton active paragraph={{ rows: 10 }} />
        </Space>
      </Card>
    );
  }

  if (error || !dossier) {
    return (
      <Card>
        <Alert
          type="error"
          showIcon
          message="Unable to load trial dossier"
          description={error || "Trial dossier not found."}
          action={<Button onClick={() => navigate("/dashboard/trials")}>Back</Button>}
        />
      </Card>
    );
  }

  return (
    <Card>
      <Space direction="vertical" size={16} style={{ width: "100%" }}>
        <Space
          direction={isMobile ? "vertical" : "horizontal"}
          style={{ width: "100%", justifyContent: "space-between" }}
        >
          <div>
            <Title level={screens.md ? 4 : 5} style={{ margin: 0 }}>
              Trial Case Dossier
            </Title>
            <Text type="secondary">
              Complete case dossier with suspect outcomes, evidence, interrogations, and verdict flow.
            </Text>
          </div>
          <Space direction={isMobile ? "vertical" : "horizontal"} style={{ width: isMobile ? "100%" : "auto" }}>
            <Button block={isMobile} onClick={() => navigate("/dashboard/trials")}>Back to Trials</Button>
            <Button block={isMobile} onClick={() => navigate(`/dashboard/cases/${dossier.case?.id}/report`)}>
              Open General Report
            </Button>
          </Space>
        </Space>

        <Card
          type="inner"
          title={
            <span style={{ overflowWrap: "anywhere" }}>
              {`Case #${dossier.case?.id} • ${dossier.case?.title || "-"}`}
            </span>
          }
        >
          <Descriptions
            size="small"
            bordered
            column={screens.md ? 2 : 1}
            labelStyle={{ width: screens.md ? 180 : undefined }}
          >
            <Descriptions.Item label="Case Status">
              <Tag color={getCaseStatusColor(dossier.case?.status || "")}>
                {getCaseStatusLabel(dossier.case?.status || "-")}
              </Tag>
            </Descriptions.Item>
            <Descriptions.Item label="Trial Status">
              <Tag color={getTrialStatusColor(dossier.trial.status)}>
                {dossier.trial.status.replace(/_/g, " ")}
              </Tag>
            </Descriptions.Item>
            <Descriptions.Item label="Judge">
              {dossier.trial.judge
                ? `${dossier.trial.judge.first_name} ${dossier.trial.judge.last_name}`.trim() ||
                  dossier.trial.judge.username
                : "Not assigned"}
            </Descriptions.Item>
            <Descriptions.Item label="Started At">
              {dossier.trial.started_at
                ? dayjs(dossier.trial.started_at).format("YYYY-MM-DD HH:mm")
                : "-"}
            </Descriptions.Item>
          </Descriptions>
          {dossier.case?.description && (
            <Paragraph type="secondary" style={{ marginTop: 12, marginBottom: 0 }}>
              {dossier.case.description}
            </Paragraph>
          )}
        </Card>

        <Card type="inner" title="Trial Status Tracking">
          <Space direction="vertical" size={12} style={{ width: "100%" }}>
            <Steps
              current={trialStepCurrent}
              status={dossier.trial.status === "cancelled" ? "error" : "process"}
              direction={screens.md ? "horizontal" : "vertical"}
              items={[
                { title: "Scheduled" },
                { title: "In Progress" },
                { title: dossier.trial.status === "cancelled" ? "Cancelled" : "Completed" },
              ]}
            />
            <Space wrap>
              <Tag color="blue">Suspects: {totalSuspects}</Tag>
              <Tag color="processing">Decisions: {decidedCount}</Tag>
              <Tag color={pendingCount > 0 ? "gold" : "success"}>Pending: {pendingCount}</Tag>
            </Space>
            <Progress
              percent={totalSuspects > 0 ? Math.round((decidedCount / totalSuspects) * 100) : 0}
              status={pendingCount > 0 ? "active" : "success"}
            />
          </Space>
        </Card>

        <Card type="inner" title="Suspects & Verdict Submission">
          <Table
            rowKey="id"
            columns={suspectColumns}
            dataSource={dossier.suspects}
            size={screens.md ? "middle" : "small"}
            scroll={{ x: 900, y: baseTableY }}
            pagination={{ pageSize: screens.md ? 8 : 5, showSizeChanger: !!screens.md }}
          />
        </Card>

        <Card type="inner" title={`Interrogations (${dossier.interrogations.length})`}>
          {dossier.interrogations.length === 0 ? (
            <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="No interrogation records." />
          ) : (
            <Table
              rowKey="id"
              columns={interrogationColumns}
              dataSource={dossier.interrogations}
              size={screens.md ? "middle" : "small"}
              scroll={{ x: 860, y: baseTableY }}
              pagination={{ pageSize: screens.md ? 6 : 4, showSizeChanger: false }}
            />
          )}
        </Card>

        <Card type="inner" title={`Evidence (${dossier.evidence.length})`}>
          {dossier.evidence.length === 0 ? (
            <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="No evidence records." />
          ) : (
            <Table
              rowKey="id"
              columns={evidenceColumns}
              dataSource={dossier.evidence}
              size={screens.md ? "middle" : "small"}
              scroll={{ x: 820, y: baseTableY }}
              pagination={{ pageSize: screens.md ? 6 : 4, showSizeChanger: false }}
            />
          )}
        </Card>

        <Card type="inner" title={`Trial Decisions (${dossier.flows.trial_decisions.length})`}>
          {dossier.flows.trial_decisions.length === 0 ? (
            <Alert
              type="info"
              showIcon
              message="No trial decisions recorded yet."
              description="Use the verdict action in the suspects table to record the first verdict."
            />
          ) : (
            <Table
              rowKey="id"
              columns={decisionColumns}
              dataSource={dossier.flows.trial_decisions}
              size={screens.md ? "middle" : "small"}
              scroll={{ x: 900, y: baseTableY }}
              pagination={{ pageSize: screens.md ? 6 : 4, showSizeChanger: false }}
            />
          )}
        </Card>
      </Space>

      <Modal
        title={`Submit Verdict${verdictTarget ? ` • ${getPersonName(verdictTarget)}` : ""}`}
        open={verdictModalOpen}
        width={isMobile ? "95vw" : 640}
        onCancel={closeVerdictModal}
        onOk={handleSubmitVerdict}
        okText="Save Verdict"
        okButtonProps={{ loading: submitting, disabled: !canSubmitVerdict }}
      >
        <Form<VerdictFormValues> form={form} layout="vertical">
          <Form.Item
            name="suspect_id"
            label="Suspect"
            rules={[{ required: true, message: "Please choose a suspect." }]}
          >
            <Select
              options={dossier.suspects.map((suspect) => ({
                value: suspect.id,
                label: `${getPersonName(suspect)} (ID: ${suspect.id})`,
              }))}
            />
          </Form.Item>

          <Form.Item
            name="verdict"
            label="Verdict"
            rules={[{ required: true, message: "Please select verdict." }]}
          >
            <Select
              options={[
                { value: "convicted", label: "Convicted" },
                { value: "acquitted", label: "Acquitted" },
              ]}
            />
          </Form.Item>

          <Form.Item
            name="title"
            label="Decision Title"
            rules={[
              { required: true, message: "Title is required." },
              { max: 200, message: "Maximum 200 characters." },
            ]}
          >
            <Input maxLength={200} placeholder="e.g. Final Verdict After Hearing" />
          </Form.Item>

          <Form.Item
            name="description"
            label="Decision Description"
            rules={[{ required: true, message: "Description is required." }]}
          >
            <Input.TextArea
              rows={4}
              placeholder="Write the legal reasoning and key decision points."
            />
          </Form.Item>
        </Form>
      </Modal>

      <Modal
        title={getDetailTitle()}
        open={!!detailPayload}
        width={isMobile ? "95vw" : 760}
        footer={
          <Button onClick={closeDetailModal}>
            Close
          </Button>
        }
        onCancel={closeDetailModal}
      >
        {detailPayload?.type === "suspect" && (
          <Descriptions
            size="small"
            bordered
            column={1}
            labelStyle={{ width: 170 }}
          >
            <Descriptions.Item label="Name">
              {getPersonName(detailPayload.record)}
            </Descriptions.Item>
            <Descriptions.Item label="Username">
              {detailPayload.record.user?.username || "-"}
            </Descriptions.Item>
            <Descriptions.Item label="National ID">
              {detailPayload.record.user?.national_id || "-"}
            </Descriptions.Item>
            <Descriptions.Item label="Status">
              <Tag>{detailPayload.record.status.replace(/_/g, " ")}</Tag>
            </Descriptions.Item>
            <Descriptions.Item label="Crime Level">
              {detailPayload.record.crime_level ?? "-"}
            </Descriptions.Item>
            <Descriptions.Item label="Wanted Score">
              {detailPayload.record.wanted_score ?? "-"}
            </Descriptions.Item>
            <Descriptions.Item label="Reward Amount">
              {detailPayload.record.reward_amount?.toLocaleString("en-US") ?? "-"}
            </Descriptions.Item>
            <Descriptions.Item label="Arrest Date">
              {detailPayload.record.arrest_date
                ? dayjs(detailPayload.record.arrest_date).format("YYYY-MM-DD HH:mm")
                : "-"}
            </Descriptions.Item>
            <Descriptions.Item label="Notes">
              {detailPayload.record.notes || "-"}
            </Descriptions.Item>
            <Descriptions.Item label="Status History">
              <pre style={{ margin: 0, maxHeight: 220, overflow: "auto", whiteSpace: "pre-wrap" }}>
                {JSON.stringify(detailPayload.record.status_history ?? [], null, 2)}
              </pre>
            </Descriptions.Item>
          </Descriptions>
        )}

        {detailPayload?.type === "evidence" && (
          <Descriptions
            size="small"
            bordered
            column={1}
            labelStyle={{ width: 170 }}
          >
            <Descriptions.Item label="Title">
              {detailPayload.record.title}
            </Descriptions.Item>
            <Descriptions.Item label="Type">
              <Tag color="geekblue">{detailPayload.record.evidence_type.replace(/_/g, " ")}</Tag>
            </Descriptions.Item>
            <Descriptions.Item label="Description">
              {detailPayload.record.description || "-"}
            </Descriptions.Item>
            <Descriptions.Item label="Recorded By">
              {detailPayload.record.recorded_by ?? "-"}
            </Descriptions.Item>
            <Descriptions.Item label="Created At">
              {dayjs(detailPayload.record.created_at).format("YYYY-MM-DD HH:mm")}
            </Descriptions.Item>
            <Descriptions.Item label="Updated At">
              {dayjs(detailPayload.record.updated_at).format("YYYY-MM-DD HH:mm")}
            </Descriptions.Item>
            <Descriptions.Item label="Attachments">
              {(detailPayload.record.attachments ?? []).length === 0 ? (
                "-"
              ) : (
                <Space direction="vertical" size={4}>
                  {detailPayload.record.attachments.map((attachment) => (
                    <a
                      key={attachment.id}
                      href={attachment.file_url}
                      target="_blank"
                      rel="noreferrer"
                    >
                      {`${attachment.kind} #${attachment.id}${attachment.caption ? ` • ${attachment.caption}` : ""}`}
                    </a>
                  ))}
                </Space>
              )}
            </Descriptions.Item>
            <Descriptions.Item label="Details JSON">
              <pre style={{ margin: 0, maxHeight: 220, overflow: "auto", whiteSpace: "pre-wrap" }}>
                {JSON.stringify(detailPayload.record.details ?? {}, null, 2)}
              </pre>
            </Descriptions.Item>
          </Descriptions>
        )}

        {detailPayload?.type === "interrogation" && (
          <Descriptions
            size="small"
            bordered
            column={1}
            labelStyle={{ width: 170 }}
          >
            <Descriptions.Item label="Interrogation ID">
              {detailPayload.record.id}
            </Descriptions.Item>
            <Descriptions.Item label="Suspect">
              {getUserDisplay(detailPayload.record.suspect_data)}
            </Descriptions.Item>
            <Descriptions.Item label="Status">
              <Tag>{detailPayload.record.status.replace(/_/g, " ")}</Tag>
            </Descriptions.Item>
            <Descriptions.Item label="Review Outcome">
              <Tag>{detailPayload.record.review_outcome}</Tag>
            </Descriptions.Item>
            <Descriptions.Item label="Date/Time">
              {dayjs(detailPayload.record.date_time).format("YYYY-MM-DD HH:mm")}
            </Descriptions.Item>
            <Descriptions.Item label="Location">
              {detailPayload.record.location || "-"}
            </Descriptions.Item>
            <Descriptions.Item label="Detective Score">
              {detailPayload.record.detective_score ?? "-"}
            </Descriptions.Item>
            <Descriptions.Item label="Sergeant Score">
              {detailPayload.record.sergeant_score ?? "-"}
            </Descriptions.Item>
            <Descriptions.Item label="Captain Note">
              {detailPayload.record.captain_note || "-"}
            </Descriptions.Item>
            <Descriptions.Item label="Chief Note">
              {detailPayload.record.chief_note || "-"}
            </Descriptions.Item>
            <Descriptions.Item label="Notes">
              {detailPayload.record.notes || "-"}
            </Descriptions.Item>
          </Descriptions>
        )}

        {detailPayload?.type === "decision" && (
          <Descriptions
            size="small"
            bordered
            column={1}
            labelStyle={{ width: 170 }}
          >
            <Descriptions.Item label="Decision ID">
              {detailPayload.record.id}
            </Descriptions.Item>
            <Descriptions.Item label="Suspect">
              {getPersonName(detailPayload.record.suspect)}
            </Descriptions.Item>
            <Descriptions.Item label="Verdict">
              <Tag color={getVerdictColor(detailPayload.record.verdict)}>
                {detailPayload.record.verdict.replace(/_/g, " ")}
              </Tag>
            </Descriptions.Item>
            <Descriptions.Item label="Title">
              {detailPayload.record.title || "-"}
            </Descriptions.Item>
            <Descriptions.Item label="Description">
              {detailPayload.record.description || "-"}
            </Descriptions.Item>
            <Descriptions.Item label="Decided By">
              {getUserDisplay(detailPayload.record.decided_by)}
            </Descriptions.Item>
            <Descriptions.Item label="Decided At">
              {dayjs(detailPayload.record.decided_at).format("YYYY-MM-DD HH:mm")}
            </Descriptions.Item>
          </Descriptions>
        )}
      </Modal>
    </Card>
  );
}
