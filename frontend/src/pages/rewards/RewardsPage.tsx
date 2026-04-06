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
  Modal,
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
  getRewardReport,
  getRewardReports,
  reviewRewardReport,
  validateRewardCode,
  type RewardReportRecord,
  type RewardValidationResponse,
} from "../../lib/api";
import { useAuth } from "../../store/authStore";

const { Title, Text, Paragraph } = Typography;
const { useBreakpoint } = Grid;

interface CreateReportFormValues {
  case_id?: string;
  suspect_id?: string;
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
  const [error, setError] = useState<string | null>(null);
  const [validationResult, setValidationResult] =
    useState<RewardValidationResponse | null>(null);

  const [detailOpen, setDetailOpen] = useState(false);
  const [detailLoading, setDetailLoading] = useState(false);
  const [detailRecord, setDetailRecord] = useState<RewardReportRecord | null>(null);

  const [reviewOpen, setReviewOpen] = useState(false);
  const [reviewRecord, setReviewRecord] = useState<RewardReportRecord | null>(null);
  const [reviewAction, setReviewAction] = useState<"approve" | "reject">("approve");
  const [reviewNote, setReviewNote] = useState("");

  const tableY = screens.xl ? 420 : screens.md ? 340 : 260;

  const loadReports = async () => {
    setLoading(true);
    setError(null);
    try {
      const rows = await getRewardReports();
      setReports(rows);
    } catch (err) {
      const msg =
        err instanceof Error ? err.message : "Failed to load reward reports.";
      setError(msg);
      setReports([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadReports();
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
    setReviewOpen(true);
  };

  const submitReview = async () => {
    if (!reviewRecord) return;
    setReviewLoading(true);
    try {
      const result = await reviewRewardReport(reviewRecord.id, {
        action: reviewAction,
        note: reviewNote.trim() || undefined,
      });
      message.success(result.message || "Review submitted.");
      setReviewOpen(false);
      setReviewRecord(null);
      setReviewNote("");
      await loadReports();
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Failed to submit review.";
      message.error(msg);
    } finally {
      setReviewLoading(false);
    }
  };

  const onCreateReport = async (values: CreateReportFormValues) => {
    const parsedCaseId = values.case_id ? Number(values.case_id) : undefined;
    const parsedSuspectId = values.suspect_id
      ? Number(values.suspect_id)
      : undefined;

    if (
      (values.case_id && (!parsedCaseId || Number.isNaN(parsedCaseId))) ||
      (values.suspect_id && (!parsedSuspectId || Number.isNaN(parsedSuspectId)))
    ) {
      message.error("Case ID and Suspect ID must be valid numbers.");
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
          message.error("Each additional detail needs a label.");
          return;
        }

        if (!value) {
          message.error(`Please provide a value for "${key}".`);
          return;
        }

        if (key in infoObject) {
          message.error(`"${key}" is duplicated. Use each label only once.`);
          return;
        }

        infoObject[key] = value;
      }

      info = infoObject;
    }

    setSubmittingReport(true);
    try {
      await createRewardReport({
        case_id: parsedCaseId,
        suspect_id: parsedSuspectId,
        description: values.description?.trim() || undefined,
        info,
      });
      message.success("Reward report submitted.");
      createForm.resetFields();
      await loadReports();
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Failed to submit report.";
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
        render: (_value, record) => (
          <Space wrap>
            <Button
              size={screens.md ? "middle" : "small"}
              onClick={() => openDetails(record.id)}
            >
              Details
            </Button>

            {record.status === "pending_officer_review" && (
              <Button
                size={screens.md ? "middle" : "small"}
                type="primary"
                onClick={() => openReviewModal(record, "approve")}
              >
                Officer Approve
              </Button>
            )}

            {record.status === "pending_investigator_review" && (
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
        ),
      },
    ],
    [screens.md],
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
                label="Suspect ID (optional)"
                style={{ flex: 1, width: screens.md ? "50%" : "100%" }}
              >
                <Input inputMode="numeric" placeholder="e.g. 17" />
              </Form.Item>
            </Space>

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
        }}
        onOk={submitReview}
        okText={reviewAction === "approve" ? "Submit Approval" : "Submit Rejection"}
        okButtonProps={{ loading: reviewLoading, danger: reviewAction === "reject" }}
      >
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
