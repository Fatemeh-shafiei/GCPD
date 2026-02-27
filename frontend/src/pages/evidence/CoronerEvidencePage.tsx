import { useState, useEffect } from "react";
import {
  Card,
  Typography,
  Table,
  Button,
  Space,
  Tag,
  Empty,
  Alert,
  Modal,
  Form,
  Input,
  message,
  Divider,
  Skeleton,
  Grid,
} from "antd";
import type { ColumnsType } from "antd/es/table";
import {
  ExperimentOutlined,
  EyeOutlined,
  CheckOutlined,
} from "@ant-design/icons";
import dayjs from "dayjs";
import type {
  SampleType,
  CoronerAssignedEvidence,
  CoronerBiologicalEvidence,
} from "../../types/evidence";
import { SampleTypeLabels } from "../../types/evidence";
import {
  getCoronerAssignedEvidence,
  getCoronerEvidence,
  updateCoronerEvidence,
} from "../../lib/api";

const { Title, Text } = Typography;
const { TextArea } = Input;
const { useBreakpoint } = Grid;

export default function CoronerEvidencePage() {
  const screens = useBreakpoint();
  const [evidence, setEvidence] = useState<CoronerAssignedEvidence[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [detailModal, setDetailModal] = useState<{
    visible: boolean;
    evidence: CoronerBiologicalEvidence | null;
  }>({ visible: false, evidence: null });
  const [submitting, setSubmitting] = useState(false);
  const [form] = Form.useForm();

  useEffect(() => {
    loadEvidence();
  }, []);

  const loadEvidence = async () => {
    setLoading(true);
    setError(null);

    try {
      const data = await getCoronerAssignedEvidence();
      setEvidence(data);
    } catch (err: any) {
      setError(err.message || "Failed to load evidence");
    } finally {
      setLoading(false);
    }
  };

  const handleViewDetails = async (id: number) => {
    try {
      const data = await getCoronerEvidence(id);
      setDetailModal({ visible: true, evidence: data });
      form.setFieldsValue({
        dna_result: data.dna_result || "",
        coroner_notes: data.coroner_notes || "",
        database_match: data.database_match || null,
      });
    } catch (err: any) {
      message.error(err.message || "Failed to load evidence details");
    }
  };

  const handleSubmitReview = async () => {
    if (!detailModal.evidence) return;

    setSubmitting(true);

    try {
      const values = await form.validateFields();
      await updateCoronerEvidence(detailModal.evidence.id, {
        dna_result: values.dna_result,
        coroner_notes: values.coroner_notes,
        database_match: values.database_match,
      });

      message.success("Evidence review submitted successfully");
      setDetailModal({ visible: false, evidence: null });
      form.resetFields();
      loadEvidence();
    } catch (err: any) {
      message.error(err.message || "Failed to submit review");
    } finally {
      setSubmitting(false);
    }
  };

  const handleModalClose = () => {
    setDetailModal({ visible: false, evidence: null });
    form.resetFields();
  };

  const columns: ColumnsType<CoronerAssignedEvidence> = [
    {
      title: "ID",
      dataIndex: "id",
      key: "id",
      width: 80,
      render: (id: number) => `#${id}`,
    },
    {
      title: "Title",
      dataIndex: "title",
      key: "title",
      render: (title: string, record: CoronerAssignedEvidence) => (
        <div>
          <Text strong>{title}</Text>
          <br />
          <Text type="secondary" style={{ fontSize: 12 }}>
            {record.description?.substring(0, 60) || "No description"}
            {record.description && record.description.length > 60 ? "..." : ""}
          </Text>
        </div>
      ),
    },
    {
      title: "Sample Type",
      dataIndex: "sample_type",
      key: "sample_type",
      width: 120,
      render: (type: SampleType) => (
        <Tag color="green">
          {SampleTypeLabels[type as keyof typeof SampleTypeLabels] || type}
        </Tag>
      ),
    },
    {
      title: "Case",
      dataIndex: "case_title",
      key: "case_title",
      width: 150,
      responsive: ["md"],
    },
    {
      title: "Created At",
      dataIndex: "created_at",
      key: "created_at",
      width: 150,
      render: (date: string) => dayjs(date).format("YYYY-MM-DD HH:mm"),
      responsive: ["lg"],
    },
    {
      title: "Actions",
      key: "actions",
      width: 120,
      render: (_: any, record: CoronerAssignedEvidence) => (
        <Button
          type="link"
          icon={<EyeOutlined />}
          onClick={() => handleViewDetails(record.id)}
        >
          Review
        </Button>
      ),
    },
  ];

  if (loading) {
    return (
      <Card>
        <Space direction="vertical" size={16} style={{ width: "100%" }}>
          <Skeleton active title={{ width: 260 }} paragraph={{ rows: 2 }} />
          <Skeleton active paragraph={{ rows: 6 }} />
        </Space>
      </Card>
    );
  }

  return (
    <>
      <Card
        title={
          <Space>
            <ExperimentOutlined />
            <Title level={screens.md ? 4 : 5} style={{ margin: 0 }}>
              Biological Evidence Review
            </Title>
          </Space>
        }
      >
        {error && (
          <Alert
            type="error"
            message="Error Loading Evidence"
            description={error}
            showIcon
            style={{ marginBottom: 16 }}
          />
        )}

        <Alert
          type="info"
          showIcon
          message="Coroner Dashboard"
          description="Review and analyze biological evidence assigned to you. Provide DNA results, lab reports, and your professional assessment."
          style={{ marginBottom: 16 }}
        />

        {evidence.length === 0 ? (
          <Empty
            description="No biological evidence assigned for review"
            image={Empty.PRESENTED_IMAGE_SIMPLE}
          />
        ) : (
          <Table
            columns={columns}
            dataSource={evidence}
            rowKey="id"
            size={screens.md ? "middle" : "small"}
            scroll={{ x: 860 }}
            pagination={{
              pageSize: 10,
              showSizeChanger: !!screens.md,
              showTotal: (total) => `Total ${total} items`,
            }}
          />
        )}
      </Card>

      {/* Detail Modal */}
      <Modal
        title={
          <Space>
            <ExperimentOutlined />
            <Title level={5} style={{ margin: 0 }}>
              Review Biological Evidence
            </Title>
          </Space>
        }
        open={detailModal.visible}
        onCancel={handleModalClose}
        footer={[
          <Button key="cancel" onClick={handleModalClose}>
            Cancel
          </Button>,
          <Button
            key="submit"
            type="primary"
            onClick={handleSubmitReview}
            loading={submitting}
            icon={<CheckOutlined />}
          >
            Submit Review
          </Button>,
        ]}
        width={screens.md ? 800 : "95%"}
      >
        {detailModal.evidence && (
          <div>
            <Alert
              type="info"
              showIcon
              message={detailModal.evidence.title}
              description={detailModal.evidence.description}
              style={{ marginBottom: 16 }}
            />

            <Space direction="vertical" style={{ width: "100%" }}>
              <div>
                <Text strong>Case:</Text> {detailModal.evidence.case_title} (#
                {detailModal.evidence.case})
              </div>
              <div>
                <Text strong>Location:</Text>{" "}
                {detailModal.evidence.case_location}
              </div>
              <div>
                <Text strong>Sample Type:</Text>{" "}
                <Tag color="green">
                  {
                    SampleTypeLabels[
                      detailModal.evidence
                        .sample_type as keyof typeof SampleTypeLabels
                    ]
                  }
                </Tag>
              </div>
              {detailModal.evidence.photos_url && (
                <div>
                  <Text strong>Photos:</Text>
                  <br />
                  <Button
                    type="link"
                    icon={<EyeOutlined />}
                    href={detailModal.evidence.photos_url}
                    target="_blank"
                  >
                    View Photos
                  </Button>
                </div>
              )}
              {detailModal.evidence.lab_report_url && (
                <div>
                  <Text strong>Lab Report:</Text>
                  <br />
                  <Button
                    type="link"
                    icon={<EyeOutlined />}
                    href={detailModal.evidence.lab_report_url}
                    target="_blank"
                  >
                    View Lab Report
                  </Button>
                </div>
              )}
            </Space>

            <Divider style={{ margin: "16px 0" }} />

            <Form form={form} layout="vertical">
              <Form.Item
                label="DNA Result"
                name="dna_result"
                tooltip="Enter DNA analysis results if available"
              >
                <TextArea
                  rows={4}
                  placeholder="Enter DNA analysis results..."
                />
              </Form.Item>

              <Form.Item
                label="Database Match (User ID)"
                name="database_match"
                tooltip="If matched with a user in the database, enter their ID"
              >
                <Input
                  type="number"
                  placeholder="Enter user ID if matched..."
                />
              </Form.Item>

              <Form.Item
                label="Coroner Notes"
                name="coroner_notes"
                tooltip="Add your professional notes and assessment"
              >
                <TextArea
                  rows={6}
                  placeholder="Enter your professional notes, observations, and conclusions..."
                />
              </Form.Item>
            </Form>
          </div>
        )}
      </Modal>
    </>
  );
}
