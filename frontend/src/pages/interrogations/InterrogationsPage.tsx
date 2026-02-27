import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router";
import {
  Alert,
  Button,
  Card,
  Descriptions,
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
import { CheckCircleOutlined, EditOutlined } from "@ant-design/icons";
import dayjs from "dayjs";
import { useAuth } from "../../store/authStore";
import {
  getCaseDetail,
  getInterrogations,
  submitInterrogationApproval,
  submitInterrogationScore,
  type CaseDetail,
  type InterrogationRecord,
} from "../../lib/api";
import {
  canAccessInterrogations,
  isCaptain,
  isChief,
  isDetective,
  isSergeant,
} from "../../types/roles";
import { getCaseStatusColor, getCaseStatusLabel } from "../../types/cases";

const { Title, Text } = Typography;
const { TextArea } = Input;
const { useBreakpoint } = Grid;

const INTERROGATION_STATUS_LABELS: Record<InterrogationRecord["status"], string> = {
  pending: "Pending Scores",
  captain_review: "Captain Review",
  chief_review: "Chief Review",
  approved: "Approved",
  completed: "Completed",
};

const INTERROGATION_STATUS_COLORS: Record<InterrogationRecord["status"], string> = {
  pending: "default",
  captain_review: "processing",
  chief_review: "gold",
  approved: "success",
  completed: "purple",
};

export default function InterrogationsPage() {
  const navigate = useNavigate();
  const screens = useBreakpoint();
  const { user } = useAuth();

  const [rows, setRows] = useState<InterrogationRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [selectedRecord, setSelectedRecord] = useState<InterrogationRecord | null>(null);
  const [selectedCase, setSelectedCase] = useState<CaseDetail | null>(null);
  const [selectedCaseLoading, setSelectedCaseLoading] = useState(false);
  const [selectedCaseError, setSelectedCaseError] = useState<string | null>(null);
  const [caseCache, setCaseCache] = useState<Record<number, CaseDetail>>({});

  const [scoreModalOpen, setScoreModalOpen] = useState(false);
  const [approvalModalOpen, setApprovalModalOpen] = useState(false);
  const [activeRecord, setActiveRecord] = useState<InterrogationRecord | null>(null);
  const [scoreValue, setScoreValue] = useState<number>(5);
  const [approvalForm] = Form.useForm();

  const role = user?.main_role;
  const canScoreAsDetective = isDetective(role);
  const canScoreAsSergeant = isSergeant(role);
  const canApproveAsCaptain = isCaptain(role);
  const canApproveAsChief = isChief(role);

  const getUserName = (value: any): string => {
    if (!value) return "-";
    const first = value.first_name?.trim();
    const last = value.last_name?.trim();
    const full = [first, last].filter(Boolean).join(" ").trim();
    return full || value.username || "-";
  };

  const loadCaseForRecord = async (record: InterrogationRecord) => {
    setSelectedRecord(record);
    setSelectedCaseError(null);

    const cached = caseCache[record.case];
    if (cached) {
      setSelectedCase(cached);
      return;
    }

    setSelectedCaseLoading(true);
    try {
      const detail = await getCaseDetail(record.case);
      setSelectedCase(detail);
      setCaseCache((prev) => ({
        ...prev,
        [record.case]: detail,
      }));
    } catch (err: any) {
      setSelectedCase(null);
      setSelectedCaseError(err?.message ?? "Failed to load selected case context.");
    } finally {
      setSelectedCaseLoading(false);
    }
  };

  const loadInterrogations = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await getInterrogations();
      setRows(data);
      if (data.length === 0) {
        setSelectedRecord(null);
        setSelectedCase(null);
        setSelectedCaseError(null);
        return;
      }
      const keepCurrent = selectedRecord
        ? data.find((row) => row.id === selectedRecord.id)
        : null;
      void loadCaseForRecord(keepCurrent ?? data[0]);
    } catch (err: any) {
      setError(err?.message ?? "Failed to load interrogations");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadInterrogations();
  }, []);

  const canScore = (record: InterrogationRecord): boolean => {
    if (record.status !== "pending") return false;
    if (canScoreAsDetective && record.detective_score === null) return true;
    if (canScoreAsSergeant && record.sergeant_score === null) return true;
    return false;
  };

  const canReview = (record: InterrogationRecord): boolean => {
    if (canApproveAsCaptain && record.status === "captain_review") return true;
    if (canApproveAsChief && record.status === "chief_review") return true;
    return false;
  };

  const pendingActionCount = useMemo(() => {
    return rows.filter((row) => canScore(row) || canReview(row)).length;
  }, [rows, role]);

  const openScoreModal = (record: InterrogationRecord) => {
    setActiveRecord(record);
    setScoreValue(5);
    setScoreModalOpen(true);
  };

  const openApprovalModal = (record: InterrogationRecord) => {
    setActiveRecord(record);
    approvalForm.setFieldsValue({
      approve: true,
      note: "",
    });
    setApprovalModalOpen(true);
  };

  const handleScoreSubmit = async () => {
    if (!activeRecord) return;
    setSubmitting(true);
    try {
      await submitInterrogationScore(activeRecord.id, { score: scoreValue });
      message.success("Interrogation score submitted.");
      setScoreModalOpen(false);
      setActiveRecord(null);
      await loadInterrogations();
    } catch (err: any) {
      message.error(err?.message ?? "Failed to submit score.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleApprovalSubmit = async () => {
    if (!activeRecord) return;
    setSubmitting(true);
    try {
      const values = await approvalForm.validateFields();
      await submitInterrogationApproval(activeRecord.id, {
        approve: values.approve,
        note: values.note?.trim() || "",
      });
      message.success("Interrogation decision submitted.");
      setApprovalModalOpen(false);
      setActiveRecord(null);
      approvalForm.resetFields();
      await loadInterrogations();
    } catch (err: any) {
      message.error(err?.message ?? "Failed to submit decision.");
    } finally {
      setSubmitting(false);
    }
  };

  const columns: ColumnsType<InterrogationRecord> = [
    {
      title: "Case",
      key: "case",
      render: (_value, record) => (
        <Space direction="vertical" size={0}>
          <Text strong>{record.case_title || `Case #${record.case}`}</Text>
          <Text type="secondary" style={{ fontSize: 12 }}>
            Interrogation #{record.id}
          </Text>
        </Space>
      ),
    },
    {
      title: "Suspect",
      key: "suspect",
      width: 180,
      render: (_value, record) => record.suspect_username || "-",
    },
    {
      title: "Status",
      dataIndex: "status",
      key: "status",
      width: 150,
      render: (status: InterrogationRecord["status"]) => (
        <Tag color={INTERROGATION_STATUS_COLORS[status]}>
          {INTERROGATION_STATUS_LABELS[status]}
        </Tag>
      ),
    },
    {
      title: "Scores",
      key: "scores",
      width: 220,
      render: (_value, record) => (
        <Space direction="vertical" size={0}>
          <Text type="secondary">
            Detective: {record.detective_score ?? "-"}
          </Text>
          <Text type="secondary">
            Sergeant: {record.sergeant_score ?? "-"}
          </Text>
        </Space>
      ),
      responsive: ["md"],
    },
    {
      title: "Session",
      key: "session",
      width: 220,
      render: (_value, record) => (
        <Space direction="vertical" size={0}>
          <Text type="secondary">{record.location || "-"}</Text>
          <Text type="secondary" style={{ fontSize: 12 }}>
            {dayjs(record.date_time).format("YYYY-MM-DD HH:mm")}
          </Text>
        </Space>
      ),
      responsive: ["lg"],
    },
    {
      title: "Actions",
      key: "actions",
      width: 240,
      render: (_value, record) => (
        <Space wrap>
          {canScore(record) && (
            <Button
              type="primary"
              size="small"
              icon={<EditOutlined />}
              onClick={() => openScoreModal(record)}
            >
              Score
            </Button>
          )}
          {canReview(record) && (
            <Button
              size="small"
              icon={<CheckCircleOutlined />}
              onClick={() => openApprovalModal(record)}
            >
              Review
            </Button>
          )}
          {!canScore(record) && !canReview(record) && (
            <Text type="secondary">No action</Text>
          )}
        </Space>
      ),
    },
  ];

  if (!canAccessInterrogations(role)) {
    return (
      <Card>
        <Alert
          type="warning"
          showIcon
          message="Interrogation Access Restricted"
          description="Only Detective, Sergeant, Captain, and Chief roles can access interrogation workflow actions."
        />
      </Card>
    );
  }

  return (
    <>
      <Card
        title={
          <Space>
            <Title level={screens.md ? 4 : 5} style={{ margin: 0 }}>
              Interrogation Workflow
            </Title>
          </Space>
        }
      >
        {error && (
          <Alert
            type="error"
            showIcon
            message="Error Loading Interrogations"
            description={error}
            style={{ marginBottom: 16 }}
          />
        )}

        <Space style={{ marginBottom: 12 }}>
          <Tag color="processing">Visible: {rows.length}</Tag>
          <Tag color={pendingActionCount > 0 ? "orange" : "default"}>
            Pending Actions: {pendingActionCount}
          </Tag>
          <Button onClick={loadInterrogations} loading={loading}>
            Refresh
          </Button>
        </Space>

        {selectedRecord && (
          <Card
            size="small"
            title={
              <Space wrap>
                <Text strong>{`Selected Interrogation #${selectedRecord.id}`}</Text>
                <Tag color={INTERROGATION_STATUS_COLORS[selectedRecord.status]}>
                  {INTERROGATION_STATUS_LABELS[selectedRecord.status]}
                </Tag>
                <Tag color="blue">{`Case #${selectedRecord.case}`}</Tag>
              </Space>
            }
            extra={
              <Button
                size="small"
                onClick={() => navigate(`/dashboard/cases/${selectedRecord.case}`)}
              >
                Open Case
              </Button>
            }
            style={{ marginBottom: 16 }}
          >
            {selectedCaseLoading ? (
              <Text type="secondary">Loading case details...</Text>
            ) : selectedCaseError ? (
              <Alert type="warning" showIcon message={selectedCaseError} />
            ) : selectedCase ? (
              <Descriptions
                size="small"
                bordered
                column={screens.md ? 2 : 1}
                labelStyle={{ width: screens.md ? 180 : undefined }}
              >
                <Descriptions.Item label="Case Title">
                  {selectedCase.title || selectedRecord.case_title || `Case #${selectedRecord.case}`}
                </Descriptions.Item>
                <Descriptions.Item label="Case Status">
                  <Tag color={getCaseStatusColor(selectedCase.status || "")}>
                    {getCaseStatusLabel(selectedCase.status || "-")}
                  </Tag>
                </Descriptions.Item>
                <Descriptions.Item label="Interrogation Date">
                  {dayjs(selectedRecord.date_time).format("YYYY-MM-DD HH:mm")}
                </Descriptions.Item>
                <Descriptions.Item label="Session Location">
                  {selectedRecord.location || "-"}
                </Descriptions.Item>
                <Descriptions.Item label="Suspect">
                  {selectedRecord.suspect_username || "-"}
                </Descriptions.Item>
                <Descriptions.Item label="Detective / Sergeant Score">
                  {selectedRecord.detective_score ?? "-"} / {selectedRecord.sergeant_score ?? "-"}
                </Descriptions.Item>
                <Descriptions.Item label="Detective">
                  {selectedCase.detective_name || getUserName(selectedCase.detective)}
                </Descriptions.Item>
                <Descriptions.Item label="Sergeant">
                  {selectedCase.sergeant_name || getUserName(selectedCase.sergeant)}
                </Descriptions.Item>
                <Descriptions.Item label="Captain">
                  {selectedCase.captain_name || getUserName(selectedCase.captain)}
                </Descriptions.Item>
                <Descriptions.Item label="Police / Patrol Officer">
                  {`${getUserName(selectedCase.police_officer)} / ${getUserName(
                    selectedCase.patrol_officer,
                  )}`}
                </Descriptions.Item>
              </Descriptions>
            ) : (
              <Text type="secondary">Select an interrogation to load case details.</Text>
            )}
          </Card>
        )}

        {rows.length === 0 && !loading ? (
          <Empty
            image={Empty.PRESENTED_IMAGE_SIMPLE}
            description="No interrogations available for your current role scope."
          />
        ) : (
          <Table
            rowKey="id"
            loading={loading}
            columns={columns}
            dataSource={rows}
            size={screens.md ? "middle" : "small"}
            scroll={{ x: 980 }}
            rowClassName={(record) =>
              selectedRecord?.id === record.id ? "interrogation-row-selected" : ""
            }
            onRow={(record) => ({
              onClick: () => {
                void loadCaseForRecord(record);
              },
              style: { cursor: "pointer" },
            })}
            pagination={{
              pageSize: 10,
              showSizeChanger: !!screens.md,
              showTotal: (total) => `Total ${total} interrogations`,
            }}
          />
        )}
      </Card>

      <Modal
        open={scoreModalOpen}
        title={`Submit Score${activeRecord ? ` • #${activeRecord.id}` : ""}`}
        onCancel={() => {
          setScoreModalOpen(false);
          setActiveRecord(null);
        }}
        onOk={handleScoreSubmit}
        okText="Submit Score"
        okButtonProps={{ loading: submitting }}
      >
        <Space direction="vertical" style={{ width: "100%" }}>
          <Text type="secondary">
            Enter guilt probability score from 1 (very low) to 10 (very high).
          </Text>
          <InputNumber
            min={1}
            max={10}
            value={scoreValue}
            onChange={(value) => setScoreValue(Number(value) || 1)}
            style={{ width: 180 }}
          />
        </Space>
      </Modal>

      <Modal
        open={approvalModalOpen}
        title={`Review Decision${activeRecord ? ` • #${activeRecord.id}` : ""}`}
        onCancel={() => {
          setApprovalModalOpen(false);
          setActiveRecord(null);
          approvalForm.resetFields();
        }}
        onOk={handleApprovalSubmit}
        okText="Submit Decision"
        okButtonProps={{ loading: submitting }}
      >
        <Form form={approvalForm} layout="vertical">
          <Form.Item
            label="Decision"
            name="approve"
            rules={[{ required: true, message: "Please select a decision." }]}
          >
            <Select
              options={[
                { label: "Approve", value: true },
                { label: "Reject", value: false },
              ]}
            />
          </Form.Item>

          <Form.Item label="Note" name="note">
            <TextArea
              rows={4}
              placeholder="Optional note for your approval/rejection decision."
              maxLength={1000}
            />
          </Form.Item>
        </Form>
      </Modal>
    </>
  );
}
