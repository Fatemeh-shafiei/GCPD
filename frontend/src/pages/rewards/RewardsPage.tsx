import { useEffect, useMemo, useState } from "react";
import { MinusCircleOutlined, PlusOutlined } from "@ant-design/icons";
import {
  Alert,
  Button,
  Card,
  Empty,
  Form,
  Grid,
  Input,
  InputNumber,
  Modal,
  Select,
  Space,
  Table,
  Tag,
  Typography,
  message,
} from "antd";
import type { ColumnsType } from "antd/es/table";
import dayjs from "dayjs";
import {
  createRewardReport,
  getIntenseWantedSuspects,
  getMyRewards,
  getRewardReport,
  getRewardReports,
  reviewRewardReport,
  validateRewardCode,
  type IssuedRewardRecord,
  type RewardReportRecord,
  type RewardValidationResponse,
  type SuspectSummary,
} from "../../lib/api";
import { useAuth } from "../../store/authStore";

const { Title, Text, Paragraph } = Typography;
const { useBreakpoint } = Grid;

interface CreateReportFormValues {
  case_id?: string;
  suspect_id?: number | string;
  description?: string;
  info_entries?: Array<{
    key?: string;
    value?: string;
  }>;
}

interface ValidateFormValues {
  national_id: string;
  reward_code: string;
}

function getStatusColor(status: RewardReportRecord["status"]): string {
  if (status === "pending_officer_review") return "gold";
  if (status === "pending_investigator_review") return "processing";
  if (status === "approved") return "success";
  if (status === "rejected") return "error";
  return "default";
}

function getStatusLabel(status: RewardReportRecord["status"]): string {
  return status.replace(/_/g, " ");
}

function formatInfoValue(value: unknown): string {
  if (value === null || value === undefined) return "-";
  if (typeof value === "string") return value;
  if (typeof value === "number" || typeof value === "boolean") {
    return String(value);
  }
  return JSON.stringify(value, null, 2);
}

function formatRewardAmount(value: number): string {
  return new Intl.NumberFormat("en-US").format(value);
}

export default function RewardsPage() {
  const screens = useBreakpoint();
  const { user } = useAuth();
  const [createForm] = Form.useForm<CreateReportFormValues>();
  const [validateForm] = Form.useForm<ValidateFormValues>();

  const [loading, setLoading] = useState(true);
  const [submittingReport, setSubmittingReport] = useState(false);
  const [validatingCode, setValidatingCode] = useState(false);
  const [reviewLoading, setReviewLoading] = useState(false);

  const [reports, setReports] = useState<RewardReportRecord[]>([]);
  const [issuedRewards, setIssuedRewards] = useState<IssuedRewardRecord[]>([]);
  const [intenseWantedSuspects, setIntenseWantedSuspects] = useState<
    SuspectSummary[]
  >([]);
  const [error, setError] = useState<string | null>(null);
  const [createError, setCreateError] = useState<string | null>(null);
  const [validationResult, setValidationResult] =
    useState<RewardValidationResponse | null>(null);

  const [detailOpen, setDetailOpen] = useState(false);
  const [detailLoading, setDetailLoading] = useState(false);
  const [detailRecord, setDetailRecord] = useState<RewardReportRecord | null>(null);

  const [reviewOpen, setReviewOpen] = useState(false);
  const [reviewRecord, setReviewRecord] = useState<RewardReportRecord | null>(null);
  const [reviewAction, setReviewAction] = useState<"approve" | "reject">("approve");
  const [reviewNote, setReviewNote] = useState("");
  const [manualRewardAmount, setManualRewardAmount] = useState<number | null>(null);

  const tableY = screens.xl ? 420 : screens.md ? 340 : 260;
  const normalizedUserRole = String(user?.main_role ?? "").trim().toLowerCase();
  const canUseOfficerReviewUi = normalizedUserRole === "police officer";
  const canUseInvestigatorReviewUi = normalizedUserRole === "detective";

  const loadReports = async () => {
    setLoading(true);
    setError(null);
    try {
      const [rows, rewards] = await Promise.all([
        getRewardReports(),
        getMyRewards(),
      ]);
      setReports(rows);
      setIssuedRewards(rewards);
    } catch (err) {
      const msg =
        err instanceof Error ? err.message : "Failed to load reward reports.";
      setError(msg);
      setReports([]);
      setIssuedRewards([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadReports();
  }, []);

  useEffect(() => {
    let isMounted = true;

    const loadIntenseWantedSuspects = async () => {
      try {
        const suspects = await getIntenseWantedSuspects();
        if (!isMounted) return;
        setIntenseWantedSuspects(suspects);
      } catch {
        if (!isMounted) return;
        setIntenseWantedSuspects([]);
      }
    };

    void loadIntenseWantedSuspects();
    return () => {
      isMounted = false;
    };
  }, []);

  const openDetails = async (reportId: number) => {
    setDetailOpen(true);
    setDetailLoading(true);
    try {
      const row = await getRewardReport(reportId);
      setDetailRecord(row);
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Failed to load details.";
      message.error(msg);
      setDetailOpen(false);
    } finally {
      setDetailLoading(false);
    }
  };

  const openReviewModal = (
    record: RewardReportRecord,
    action: "approve" | "reject",
  ) => {
    setReviewRecord(record);
    setReviewAction(action);
    setReviewNote("");
    setManualRewardAmount(null);
    setReviewOpen(true);
  };

  const requiresManualRewardAmount =
    reviewAction === "approve" &&
    reviewRecord?.status === "pending_investigator_review" &&
    reviewRecord?.suspect_id == null;

  const submitReview = async () => {
    if (!reviewRecord) return;
    if (requiresManualRewardAmount && (!manualRewardAmount || manualRewardAmount < 1)) {
      message.error(
        "Please enter the reward amount for a case-only report before approving it.",
      );
      return;
    }
    setReviewLoading(true);
    try {
      const result = await reviewRewardReport(reviewRecord.id, {
        action: reviewAction,
        note: reviewNote.trim() || undefined,
        reward_amount: requiresManualRewardAmount
          ? manualRewardAmount ?? undefined
          : undefined,
      });
      message.success(result.message || "Review submitted.");
      setReviewOpen(false);
      setReviewRecord(null);
      setReviewNote("");
      setManualRewardAmount(null);
      await loadReports();
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Failed to submit review.";
      message.error(msg);
    } finally {
      setReviewLoading(false);
    }
  };

  const onCreateReport = async (values: CreateReportFormValues) => {
    setCreateError(null);

    const parsedCaseId = values.case_id ? Number(values.case_id) : undefined;
    const parsedSuspectId = values.suspect_id
      ? Number(values.suspect_id)
      : undefined;
    const trimmedDescription = values.description?.trim() || "";

    if (
      (values.case_id && (!parsedCaseId || Number.isNaN(parsedCaseId))) ||
      (values.suspect_id && (!parsedSuspectId || Number.isNaN(parsedSuspectId)))
    ) {
      const msg = "Case ID and Suspect ID must be valid numbers.";
      setCreateError(msg);
      message.error(msg);
      return;
    }

    let info: Record<string, unknown> | undefined;
    const infoEntries =
      values.info_entries?.filter(
        (entry) => entry?.key?.trim() || entry?.value?.trim(),
      ) ?? [];

    if (infoEntries.length > 0) {
      const infoObject: Record<string, unknown> = {};

      for (const entry of infoEntries) {
        const key = entry.key?.trim();
        const value = entry.value?.trim();

        if (!key) {
          const msg = "Each additional detail needs a label.";
          setCreateError(msg);
          message.error(msg);
          return;
        }

        if (!value) {
          const msg = `Please provide a value for "${key}".`;
          setCreateError(msg);
          message.error(msg);
          return;
        }

        if (key in infoObject) {
          const msg = `"${key}" is duplicated. Use each label only once.`;
          setCreateError(msg);
          message.error(msg);
          return;
        }

        infoObject[key] = value;
      }

      info = infoObject;
    }

    if (!parsedCaseId && !parsedSuspectId) {
      const msg = "Please provide at least a Case ID or a Suspect ID.";
      setCreateError(msg);
      message.error(msg);
      return;
    }

    if (!trimmedDescription && !info) {
      const msg =
        "Please provide a description or add at least one additional detail.";
      setCreateError(msg);
      message.error(msg);
      return;
    }

    setSubmittingReport(true);
    try {
      await createRewardReport({
        case_id: parsedCaseId,
        suspect_id: parsedSuspectId,
        description: trimmedDescription || undefined,
        info,
      });
      message.success("Reward report submitted.");
      setCreateError(null);
      createForm.resetFields();
      await loadReports();
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Failed to submit report.";
      setCreateError(msg);
      message.error(msg);
    } finally {
      setSubmittingReport(false);
    }
  };

  const onValidateCode = async (values: ValidateFormValues) => {
    setValidatingCode(true);
    try {
      const result = await validateRewardCode({
        national_id: values.national_id.trim(),
        reward_code: values.reward_code.trim(),
      });
      setValidationResult(result);
      if (result.valid) {
        message.success("Reward code is valid.");
      } else {
        message.warning(result.message || "Code is invalid.");
      }
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Failed to validate code.";
      message.error(msg);
      setValidationResult(null);
    } finally {
      setValidatingCode(false);
    }
  };

  const columns: ColumnsType<RewardReportRecord> = useMemo(
    () => [
      {
        title: "Report",
        key: "report",
        render: (_value, record) => (
          <Space direction="vertical" size={0}>
            <Text strong>{`#${record.id}`}</Text>
            <Text type="secondary" style={{ fontSize: 12 }}>
              Informant: {record.informant_id}
            </Text>
            {record.issued_reward?.reward_code ? (
              <Text style={{ fontSize: 12 }}>
                Code: <Text code>{record.issued_reward.reward_code}</Text>
              </Text>
            ) : null}
          </Space>
        ),
      },
      {
        title: "Status",
        dataIndex: "status",
        key: "status",
        width: 210,
        render: (value: RewardReportRecord["status"]) => (
          <Tag color={getStatusColor(value)}>{getStatusLabel(value)}</Tag>
        ),
      },
      {
        title: "Case / Suspect",
        key: "links",
        width: 170,
        responsive: ["md"],
        render: (_value, record) => (
          <Space direction="vertical" size={0}>
            <Text type="secondary">Case: {record.case_id ?? "-"}</Text>
            <Text type="secondary">Suspect: {record.suspect_id ?? "-"}</Text>
            {record.issued_reward ? (
              <Text type="secondary">
                Reward: {formatRewardAmount(record.issued_reward.amount)}
              </Text>
            ) : null}
          </Space>
        ),
      },
      {
        title: "Created",
        dataIndex: "created_at",
        key: "created_at",
        width: 160,
        responsive: ["lg"],
        render: (value: string) => dayjs(value).format("YYYY-MM-DD HH:mm"),
      },
      {
        title: "Actions",
        key: "actions",
        width: 280,
        render: (_value, record) => {
          const isOwnReport = record.informant_id === user?.id;
          const showOfficerApprove =
            !isOwnReport &&
            canUseOfficerReviewUi &&
            record.can_review_as_officer === true;
          const showInvestigatorActions =
            !isOwnReport &&
            canUseInvestigatorReviewUi &&
            record.can_review_as_investigator === true;

          return (
            <Space wrap>
              <Button
                size={screens.md ? "middle" : "small"}
                onClick={() => openDetails(record.id)}
              >
                Details
              </Button>
              {showOfficerApprove && (
                <Button
                  size={screens.md ? "middle" : "small"}
                  type="primary"
                  onClick={() => openReviewModal(record, "approve")}
                >
                  Officer Approve
                </Button>
              )}

              {showInvestigatorActions && (
                <>
                  <Button
                    size={screens.md ? "middle" : "small"}
                    type="primary"
                    onClick={() => openReviewModal(record, "approve")}
                  >
                    Investigator Approve
                  </Button>
                  <Button
                    size={screens.md ? "middle" : "small"}
                    danger
                    onClick={() => openReviewModal(record, "reject")}
                  >
                    Reject
                  </Button>
                </>
              )}
            </Space>
          );
        },
      },
    ],
    [canUseInvestigatorReviewUi, canUseOfficerReviewUi, screens.md, user?.id],
  );

  const issuedRewardColumns: ColumnsType<IssuedRewardRecord> = useMemo(
    () => [
      {
        title: "Code",
        dataIndex: "reward_code",
        key: "reward_code",
        render: (value: string) => <Text code>{value}</Text>,
      },
      {
        title: "Amount",
        dataIndex: "amount",
        key: "amount",
        render: (value: number) => formatRewardAmount(value),
      },
      {
        title: "Report",
        dataIndex: "report_id",
        key: "report_id",
        render: (value: number) => `#${value}`,
      },
      {
        title: "Case / Suspect",
        key: "case_suspect",
        responsive: ["md"],
        render: (_value, record) => (
          <Space direction="vertical" size={0}>
            <Text type="secondary">Case: {record.case_id ?? "-"}</Text>
            <Text type="secondary">Suspect: {record.suspect_id ?? "-"}</Text>
          </Space>
        ),
      },
      {
        title: "Status",
        dataIndex: "is_active",
        key: "is_active",
        render: (value: boolean) => (
          <Tag color={value ? "success" : "default"}>
            {value ? "active" : "inactive"}
          </Tag>
        ),
      },
      {
        title: "Issued",
        dataIndex: "created_at",
        key: "created_at",
        responsive: ["lg"],
        render: (value: string) => dayjs(value).format("YYYY-MM-DD HH:mm"),
      },
    ],
    [],
  );

  return (
    <Card>
      <Space direction="vertical" size={16} style={{ width: "100%" }}>
        <Space
          direction={screens.md ? "horizontal" : "vertical"}
          style={{ width: "100%", justifyContent: "space-between" }}
        >
          <div>
            <Title level={screens.md ? 4 : 5} style={{ margin: 0 }}>
              Reward System
            </Title>
            <Text type="secondary">
              Submit reward reports, review queue items, and validate reward
              codes.
            </Text>
          </div>
          {user && (
            <Text type="secondary">
              Signed in as <span style={{ fontWeight: 500 }}>{user.username}</span>
            </Text>
          )}
        </Space>

        <Card
          type="inner"
          title="Issued Rewards"
          extra={<Button onClick={() => void loadReports()}>Refresh</Button>}
        >
          {!loading && issuedRewards.length === 0 ? (
            <Empty
              image={Empty.PRESENTED_IMAGE_SIMPLE}
              description="No reward codes have been issued to you yet."
            />
          ) : (
            <Table
              rowKey="id"
              columns={issuedRewardColumns}
              loading={loading}
              dataSource={issuedRewards}
              size={screens.md ? "middle" : "small"}
              scroll={{ x: 900 }}
              pagination={false}
            />
          )}
        </Card>

        <Card
          type="inner"
          title="Reward Reports"
          extra={<Button onClick={() => void loadReports()}>Refresh</Button>}
        >
          {error && (
            <Alert
              type="error"
              showIcon
              message="Unable to load reward reports"
              description={error}
              style={{ marginBottom: 12 }}
            />
          )}

          {!loading && !error && reports.length === 0 ? (
            <Empty
              image={Empty.PRESENTED_IMAGE_SIMPLE}
              description="No reward reports in your current scope."
            />
          ) : (
            <Table
              rowKey="id"
              columns={columns}
              loading={loading}
              dataSource={reports}
              size={screens.md ? "middle" : "small"}
              scroll={{ x: 1080, y: tableY }}
              pagination={{
                pageSize: screens.md ? 8 : 5,
                showSizeChanger: !!screens.md,
              }}
            />
          )}
        </Card>

        <Card type="inner" title="Submit Reward Report">
          {createError && (
            <Alert
              type="error"
              showIcon
              message="Unable to submit reward report"
              description={createError}
              style={{ marginBottom: 12 }}
            />
          )}
          <Form<CreateReportFormValues>
            form={createForm}
            layout="vertical"
            onFinish={onCreateReport}
          >
            <Space
              direction={screens.md ? "horizontal" : "vertical"}
              size={12}
              style={{ width: "100%" }}
            >
              <Form.Item
                name="case_id"
                label="Case ID (optional)"
                style={{ flex: 1, width: screens.md ? "50%" : "100%" }}
              >
                <Input inputMode="numeric" placeholder="e.g. 33" />
              </Form.Item>
              <Form.Item
                name="suspect_id"
                label="Suspect (optional)"
                style={{ flex: 1, width: screens.md ? "50%" : "100%" }}
              >
                <Select
                  showSearch
                  allowClear
                  placeholder="Search intense pursuit suspects"
                  optionFilterProp="label"
                  options={intenseWantedSuspects.map((suspect) => ({
                    value: suspect.id,
                    label:
                      `${suspect.full_name} · ID ${suspect.id} · ` +
                      `${formatRewardAmount(suspect.reward_amount)} Rials`,
                  }))}
                />
              </Form.Item>
            </Space>
            <Text type="secondary" style={{ marginBottom: 12, display: "block" }}>
              Search the intensive-pursuit list here to use the correct suspect
              ID automatically. The `#` column on the pursuit page is only the
              ranking, not the actual suspect ID.
            </Text>

            <Form.Item name="description" label="Description (optional)">
              <Input.TextArea
                rows={screens.md ? 4 : 3}
                placeholder="Narrative summary of the report..."
              />
            </Form.Item>

            <Form.List name="info_entries">
              {(fields, { add, remove }) => (
                <Card
                  size="small"
                  title="Additional Details (optional)"
                  extra={
                    <Button
                      type="dashed"
                      size="small"
                      icon={<PlusOutlined />}
                      onClick={() => add({ key: "", value: "" })}
                    >
                      Add Detail
                    </Button>
                  }
                >
                  <Space direction="vertical" size={12} style={{ width: "100%" }}>
                    {fields.length === 0 ? (
                      <Text type="secondary">
                        Add structured details like source, witness name, contact
                        method, or location.
                      </Text>
                    ) : null}
                    {fields.map(({ key, ...restField }, index) => (
                      <div
                        key={key}
                        style={{
                          display: "flex",
                          gap: 12,
                          width: "100%",
                          flexDirection: screens.md ? "row" : "column",
                          alignItems: screens.md ? "flex-start" : "stretch",
                        }}
                      >
                        <Form.Item
                          {...restField}
                          name={[restField.name, "key"]}
                          label="Label"
                          style={{ flex: 1, marginBottom: 0 }}
                        >
                          <Input placeholder="e.g. Source" />
                        </Form.Item>
                        <Form.Item
                          {...restField}
                          name={[restField.name, "value"]}
                          label="Value"
                          style={{ flex: 2, marginBottom: 0 }}
                        >
                          <Input placeholder="e.g. Anonymous caller near central square" />
                        </Form.Item>
                        <Button
                          danger
                          type="text"
                          icon={<MinusCircleOutlined />}
                          onClick={() => remove(index)}
                          style={{ marginTop: screens.md ? 30 : 0 }}
                        >
                          Remove
                        </Button>
                      </div>
                    ))}
                  </Space>
                </Card>
              )}
            </Form.List>

            <Button type="primary" htmlType="submit" loading={submittingReport}>
              Submit Report
            </Button>
          </Form>
        </Card>

        <Card type="inner" title="Validate Reward Code">
          <Form<ValidateFormValues>
            form={validateForm}
            layout="vertical"
            onFinish={onValidateCode}
          >
            <Space
              direction={screens.md ? "horizontal" : "vertical"}
              size={12}
              style={{ width: "100%" }}
            >
              <Form.Item
                name="national_id"
                label="National ID"
                rules={[{ required: true, message: "National ID is required." }]}
                style={{ flex: 1, width: screens.md ? "50%" : "100%" }}
              >
                <Input inputMode="numeric" maxLength={10} placeholder="10-digit national ID" />
              </Form.Item>
              <Form.Item
                name="reward_code"
                label="Reward Code"
                rules={[{ required: true, message: "Reward code is required." }]}
                style={{ flex: 1, width: screens.md ? "50%" : "100%" }}
              >
                <Input placeholder="e.g. AB12CD34EF56" />
              </Form.Item>
            </Space>

            <Button type="primary" htmlType="submit" loading={validatingCode}>
              Validate Code
            </Button>
          </Form>

          {validationResult && (
            <Alert
              style={{ marginTop: 12 }}
              type={validationResult.valid ? "success" : "warning"}
              showIcon
              message={validationResult.valid ? "Valid Reward Code" : "Invalid Reward Code"}
              description={
                <Space direction="vertical" size={4} style={{ width: "100%" }}>
                  <Text>{validationResult.message}</Text>
                  {validationResult.valid && (
                    <>
                      <Text>{`Reward ID: ${validationResult.reward_id}`}</Text>
                      <Text>{`Report ID: ${validationResult.report_id}`}</Text>
                      <Text>{`Amount: ${validationResult.amount}`}</Text>
                    </>
                  )}
                </Space>
              }
            />
          )}
        </Card>
      </Space>

      <Modal
        title={detailRecord ? `Reward Report #${detailRecord.id}` : "Reward Report"}
        open={detailOpen}
        onCancel={() => {
          setDetailOpen(false);
          setDetailRecord(null);
        }}
        footer={<Button onClick={() => setDetailOpen(false)}>Close</Button>}
      >
        {detailLoading && <Paragraph type="secondary">Loading details...</Paragraph>}
        {!detailLoading && detailRecord && (
          <Space direction="vertical" size={10} style={{ width: "100%" }}>
            <Space wrap>
              <Tag color={getStatusColor(detailRecord.status)}>
                {getStatusLabel(detailRecord.status)}
              </Tag>
              <Text type="secondary">
                {dayjs(detailRecord.created_at).format("YYYY-MM-DD HH:mm")}
              </Text>
            </Space>
            <Text>{`Case ID: ${detailRecord.case_id ?? "-"}`}</Text>
            <Text>{`Suspect ID: ${detailRecord.suspect_id ?? "-"}`}</Text>
            <Paragraph style={{ marginBottom: 0 }}>
              <Text strong>Description</Text>
              <br />
              {detailRecord.description || "-"}
            </Paragraph>
            <Paragraph style={{ marginBottom: 0 }}>
              <Text strong>Officer Note</Text>
              <br />
              {detailRecord.officer_review_note || "-"}
            </Paragraph>
            <Paragraph style={{ marginBottom: 0 }}>
              <Text strong>Investigator Note</Text>
              <br />
              {detailRecord.investigator_review_note || "-"}
            </Paragraph>
            {detailRecord.issued_reward ? (
              <Card size="small">
                <Space direction="vertical" size={2}>
                  <Text strong>Issued Reward</Text>
                  <Text>
                    Code: <Text code>{detailRecord.issued_reward.reward_code}</Text>
                  </Text>
                  <Text>
                    Amount: {formatRewardAmount(detailRecord.issued_reward.amount)}
                  </Text>
                  <Text type="secondary">
                    Status: {detailRecord.issued_reward.is_active ? "Active" : "Inactive"}
                  </Text>
                </Space>
              </Card>
            ) : null}
            <div>
              <Text strong>Additional Details</Text>
              <div style={{ marginTop: 8 }}>
                {Object.keys(detailRecord.info ?? {}).length === 0 ? (
                  <Text type="secondary">No extra details submitted.</Text>
                ) : (
                  <Space direction="vertical" size={8} style={{ width: "100%" }}>
                    {Object.entries(detailRecord.info ?? {}).map(([key, value]) => (
                      <Card key={key} size="small">
                        <Space direction="vertical" size={2}>
                          <Text strong>{key}</Text>
                          <Text style={{ whiteSpace: "pre-wrap" }}>
                            {formatInfoValue(value)}
                          </Text>
                        </Space>
                      </Card>
                    ))}
                  </Space>
                )}
              </div>
            </div>
          </Space>
        )}
      </Modal>

      <Modal
        title={`${
          reviewAction === "approve" ? "Approve" : "Reject"
        } Reward Report${reviewRecord ? ` #${reviewRecord.id}` : ""}`}
        open={reviewOpen}
        onCancel={() => {
          setReviewOpen(false);
          setReviewRecord(null);
          setReviewNote("");
          setManualRewardAmount(null);
        }}
        onOk={submitReview}
        okText={reviewAction === "approve" ? "Submit Approval" : "Submit Rejection"}
        okButtonProps={{ loading: reviewLoading, danger: reviewAction === "reject" }}
      >
        {requiresManualRewardAmount && (
          <>
            <Text type="secondary">Reward amount for this case-only report:</Text>
            <InputNumber
              min={1}
              value={manualRewardAmount}
              onChange={(value) => setManualRewardAmount(value ?? null)}
              placeholder="Enter reward amount"
              style={{ width: "100%", marginTop: 10, marginBottom: 12 }}
            />
          </>
        )}
        <Text type="secondary">Optional review note:</Text>
        <Input.TextArea
          rows={4}
          value={reviewNote}
          onChange={(event) => setReviewNote(event.target.value)}
          placeholder="Write reviewer note..."
          style={{ marginTop: 10 }}
        />
      </Modal>
    </Card>
  );
}
