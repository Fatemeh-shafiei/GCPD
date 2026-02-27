import { useState, useEffect } from "react";
import { useParams, useNavigate } from "react-router";
import {
  Card,
  Typography,
  Descriptions,
  Tag,
  Space,
  Button,
  Timeline,
  Alert,
  Modal,
  Form,
  Input,
  Divider,
  List,
  Badge,
  DatePicker,
  Skeleton,
  Grid,
} from "antd";
import {
  FileTextOutlined,
  ArrowLeftOutlined,
  CheckCircleOutlined,
  CloseCircleOutlined,
  EditOutlined,
  ExclamationCircleOutlined,
  UserOutlined,
  ClockCircleOutlined,
} from "@ant-design/icons";
import dayjs from "dayjs";
import {
  getComplaint,
  getAssignedComplaint,
  getComplaintForResubmission,
  submitCadetReview,
  submitOfficerReview,
  resubmitComplaint,
} from "../../lib/api";
import { useAuth } from "../../store/authStore";
import {
  ComplaintStatus,
  ComplaintStatusLabels,
  ComplaintStatusColors,
  isCadet,
  isReviewingOfficer,
  type ComplaintStatusType,
} from "../../types/roles";
import type { Complaint } from "../../lib/api";

const { Title, Text, Paragraph } = Typography;
const { TextArea } = Input;
const { useBreakpoint } = Grid;

export default function ComplaintDetailPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { user } = useAuth();
  const screens = useBreakpoint();
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [complaint, setComplaint] = useState<Complaint | null>(null);
  const [reviewAction, setReviewAction] = useState<"approve" | "return" | null>(
    null,
  );
  const [reviewModalOpen, setReviewModalOpen] = useState(false);
  const [resubmitMode, setResubmitMode] = useState(false);
  const [resubmitForm] = Form.useForm();
  const [reviewForm] = Form.useForm();
  const [processing, setProcessing] = useState(false);

  const userRole = user!.main_role;
  const isCadetUser = isCadet(userRole);
  const isOfficerUser = isReviewingOfficer(userRole) && !isCadetUser;
  const isCivilian = !isReviewingOfficer(userRole);

  useEffect(() => {
    if (id) {
      loadComplaint(parseInt(id));
    }
  }, [id]);

  const loadComplaint = async (complaintId: number) => {
    setLoading(true);
    setError(null);

    try {
      let data: Complaint;

      // Try to load as assigned complaint first (for cadets/officers)
      if (isCadetUser || isOfficerUser) {
        try {
          data = await getAssignedComplaint(complaintId);
          setComplaint(data);
          setLoading(false);
          return;
        } catch (err) {
          // Not assigned to this user, try regular complaint endpoint
        }
      }

      // Load as regular complaint (for civilians or non-assigned)
      data = await getComplaint(complaintId);
      setComplaint(data);
    } catch (err: any) {
      setError(err.message || "Failed to load complaint");
    } finally {
      setLoading(false);
    }
  };

  const handleReviewSubmit = async (values: any) => {
    if (!complaint) return;

    setProcessing(true);
    try {
      const payload = {
        action: reviewAction!,
        rejection_note: values.rejection_note || "",
      };

      let result;
      if (isCadetUser) {
        result = await submitCadetReview(complaint.id, payload);
      } else {
        result = await submitOfficerReview(complaint.id, payload);
      }

      setComplaint(result);
      setReviewModalOpen(false);
      setReviewAction(null);
      reviewForm.resetFields();

      Modal.success({
        title: "Review Submitted",
        content: `Complaint has been ${payload.action === "approve" ? "approved" : "returned"}.`,
      });
    } catch (err: any) {
      Modal.error({
        title: "Review Failed",
        content: err.message || "Failed to submit review",
      });
    } finally {
      setProcessing(false);
    }
  };

  const handleResubmit = async (values: any) => {
    if (!complaint) return;

    setProcessing(true);
    try {
      const payload = {
        text: values.text,
        location: values.location,
        occurred_at: dayjs(values.occurred_at).toISOString(),
      };

      const result = await resubmitComplaint(parseInt(id!), payload);
      setComplaint(result);
      setResubmitMode(false);
      resubmitForm.resetFields();

      Modal.success({
        title: "Complaint Resubmitted",
        content: "Your complaint has been resubmitted and is under review.",
      });
    } catch (err: any) {
      Modal.error({
        title: "Resubmission Failed",
        content: err.message || "Failed to resubmit complaint",
      });
    } finally {
      setProcessing(false);
    }
  };

  const openReviewModal = (action: "approve" | "return") => {
    setReviewAction(action);
    setReviewModalOpen(true);
    if (action === "return") {
      reviewForm.setFieldsValue({ rejection_note: "" });
    }
  };

  const openResubmitMode = async () => {
    if (!complaint) return;

    try {
      // Load complaint with rejection notes for editing
      const data = await getComplaintForResubmission(complaint.id);
      setComplaint(data);
      resubmitForm.setFieldsValue({
        text: data.text,
        location: data.location,
        occurred_at: dayjs(data.occurred_at),
      });
      setResubmitMode(true);
    } catch (err: any) {
      Modal.error({
        title: "Failed to Load",
        content: err.message || "Failed to load complaint for editing",
      });
    }
  };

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

  if (error || !complaint) {
    return (
      <Card>
        <Alert
          type="error"
          message="Error Loading Complaint"
          description={error || "Complaint not found"}
          showIcon
          action={
            <Button onClick={() => navigate("/dashboard/complaints")}>
              Back to Complaints
            </Button>
          }
        />
      </Card>
    );
  }

  const statusColor =
    ComplaintStatusColors[complaint.status as ComplaintStatusType] || "default";
  const statusLabel =
    ComplaintStatusLabels[complaint.status as ComplaintStatusType] ||
    complaint.status;

  const canReview = isCadetUser || isOfficerUser;

  const canResubmit =
    isCivilian &&
    complaint.status === ComplaintStatus.RETURNED_TO_COMPLAINANT &&
    (complaint.submitter === user?.username || complaint.created_at); // User is submitter

  const isDiscarded = complaint.status === ComplaintStatus.DISCARDED;

  return (
    <Card
      title={
        <Space wrap>
          <FileTextOutlined />
          <Title level={screens.md ? 4 : 5} style={{ margin: 0 }}>
            Complaint #{complaint.id}
          </Title>
        </Space>
      }
      extra={
        <Space wrap>
          <Button
            icon={<ArrowLeftOutlined />}
            onClick={() => navigate("/dashboard/complaints")}
            size={screens.md ? "middle" : "small"}
          >
            Back
          </Button>
          {canResubmit && !resubmitMode && (
            <Button
              type="primary"
              icon={<EditOutlined />}
              onClick={openResubmitMode}
              size={screens.md ? "middle" : "small"}
            >
              Edit & Resubmit
            </Button>
          )}
          {canReview && !resubmitMode && !isDiscarded && (
            <Space wrap>
              <Button
                danger
                icon={<CloseCircleOutlined />}
                onClick={() => openReviewModal("return")}
                size={screens.md ? "middle" : "small"}
              >
                Return
              </Button>
              <Button
                type="primary"
                icon={<CheckCircleOutlined />}
                onClick={() => openReviewModal("approve")}
                size={screens.md ? "middle" : "small"}
              >
                Approve
              </Button>
            </Space>
          )}
        </Space>
      }
    >
      {isDiscarded && (
        <Alert
          type="error"
          message="Complaint Discarded"
          description={`This complaint has been discarded after ${complaint.rejection_count} rejections.`}
          showIcon
          style={{ marginBottom: 16 }}
        />
      )}

      {complaint.status === ComplaintStatus.RETURNED_TO_COMPLAINANT &&
        canResubmit && (
          <Alert
            type="warning"
            message="Action Required"
            description="This complaint has been returned for correction. Please review the rejection notes below and resubmit."
            showIcon
            style={{ marginBottom: 16 }}
            action={
              <Button type="primary" onClick={openResubmitMode}>
                Edit & Resubmit
              </Button>
            }
          />
        )}

      {resubmitMode ? (
        <Card title="Edit Complaint for Resubmission">
          <Form form={resubmitForm} layout="vertical" onFinish={handleResubmit}>
            {/* Show rejection notes at the top */}
            {complaint.rejection_notes &&
              complaint.rejection_notes.length > 0 && (
                <Alert
                  type="warning"
                  message="Rejection Notes"
                  description={
                    <List
                      size="small"
                      dataSource={complaint.rejection_notes}
                      renderItem={(item) => (
                        <List.Item>
                          <Space direction="vertical" style={{ width: "100%" }}>
                            <Text strong>{item.note}</Text>
                            <Text type="secondary">
                              Status: {item.status} |{" "}
                              {dayjs(item.timestamp).format("YYYY-MM-DD HH:mm")}
                            </Text>
                          </Space>
                        </List.Item>
                      )}
                    />
                  }
                  showIcon
                  style={{ marginBottom: 16 }}
                />
              )}

            <Form.Item
              label="Description"
              name="text"
              rules={[
                { required: true, message: "Please enter a description" },
                {
                  min: 20,
                  message: "Description must be at least 20 characters",
                },
              ]}
            >
              <TextArea rows={6} />
            </Form.Item>

            <Form.Item
              label="Location"
              name="location"
              rules={[{ required: true, message: "Please enter the location" }]}
            >
              <Input />
            </Form.Item>

            <Form.Item
              label="Date and Time"
              name="occurred_at"
              rules={[
                { required: true, message: "Please select the date and time" },
              ]}
            >
              <DatePicker showTime style={{ width: "100%" }} />
            </Form.Item>

            <Form.Item>
              <Space>
                <Button type="primary" htmlType="submit" loading={processing}>
                  Resubmit
                </Button>
                <Button onClick={() => setResubmitMode(false)}>Cancel</Button>
              </Space>
            </Form.Item>
          </Form>
        </Card>
      ) : (
        <>
          <Descriptions bordered column={1} size="middle">
            <Descriptions.Item label="Status">
              <Tag color={statusColor}>{statusLabel}</Tag>
              {complaint.rejection_count > 0 && (
                <Badge
                  count={`${complaint.rejection_count}/3 rejections`}
                  style={{ marginLeft: 8 }}
                />
              )}
            </Descriptions.Item>

            <Descriptions.Item label="Description">
              <Paragraph style={{ whiteSpace: "pre-wrap" }}>
                {complaint.text}
              </Paragraph>
            </Descriptions.Item>

            <Descriptions.Item label="Location">
              {complaint.location}
            </Descriptions.Item>

            <Descriptions.Item label="Occurred At">
              <Space>
                <ClockCircleOutlined />
                {dayjs(complaint.occurred_at).format("YYYY-MM-DD HH:mm:ss")}
              </Space>
            </Descriptions.Item>

            <Descriptions.Item label="Submitter">
              <Space>
                <UserOutlined />
                {complaint.submitter}
              </Space>
            </Descriptions.Item>

            {complaint.complainants && complaint.complainants.length > 0 && (
              <Descriptions.Item label="Complainants">
                <Space direction="vertical">
                  {complaint.complainants.map((complainant, idx) => (
                    <Tag key={idx} icon={<UserOutlined />}>
                      {complainant}
                    </Tag>
                  ))}
                </Space>
              </Descriptions.Item>
            )}

            {isCadetUser || isOfficerUser ? (
              <>
                <Descriptions.Item label="Assigned Cadet">
                  {complaint.assigned_cadet || "Not assigned"}
                </Descriptions.Item>
                <Descriptions.Item label="Assigned Officer">
                  {complaint.assigned_officer || "Not assigned"}
                </Descriptions.Item>
              </>
            ) : null}

            <Descriptions.Item label="Created At">
              {dayjs(complaint.created_at).format("YYYY-MM-DD HH:mm:ss")}
            </Descriptions.Item>

            <Descriptions.Item label="Updated At">
              {dayjs(complaint.updated_at).format("YYYY-MM-DD HH:mm:ss")}
            </Descriptions.Item>
          </Descriptions>

          {/* Rejection Notes Timeline */}
          {complaint.rejection_notes &&
            complaint.rejection_notes.length > 0 && (
              <>
                <Divider>
                  <ExclamationCircleOutlined /> Rejection History
                </Divider>
                <Timeline
                  items={complaint.rejection_notes.map((note, idx) => ({
                    key: idx,
                    color: "red",
                    children: (
                      <Card size="small" style={{ marginTop: 8 }}>
                        <Text strong>{note.note}</Text>
                        <br />
                        <Text type="secondary" style={{ fontSize: 12 }}>
                          Status: {note.status} |{" "}
                          {dayjs(note.timestamp).format("YYYY-MM-DD HH:mm")}
                        </Text>
                      </Card>
                    ),
                  }))}
                />
              </>
            )}
        </>
      )}

      {/* Review Modal */}
      <Modal
        title={
          reviewAction === "approve" ? "Approve Complaint" : "Return Complaint"
        }
        open={reviewModalOpen}
        onCancel={() => {
          setReviewModalOpen(false);
          setReviewAction(null);
          reviewForm.resetFields();
        }}
        footer={null}
        width={screens.md ? 520 : "95%"}
      >
        {reviewAction === "approve" ? (
          <div>
            <Paragraph>
              Are you sure you want to approve this complaint?
              {isCadetUser
                ? " It will be forwarded to the assigned officer for final review."
                : " This will create a case from this complaint."}
            </Paragraph>
            <Space style={{ marginTop: 16 }}>
              <Button
                onClick={() => {
                  setReviewModalOpen(false);
                  setReviewAction(null);
                }}
              >
                Cancel
              </Button>
              <Button
                type="primary"
                icon={<CheckCircleOutlined />}
                loading={processing}
                onClick={() => handleReviewSubmit({})}
              >
                Approve
              </Button>
            </Space>
          </div>
        ) : (
          <Form
            form={reviewForm}
            layout="vertical"
            onFinish={handleReviewSubmit}
          >
            <Paragraph>
              Please provide a reason for returning this complaint:
            </Paragraph>
            <Form.Item
              name="rejection_note"
              rules={[
                { required: true, message: "Please enter a rejection note" },
                {
                  min: 10,
                  message: "Rejection note must be at least 10 characters",
                },
              ]}
            >
              <TextArea
                rows={4}
                placeholder="Explain what needs to be corrected..."
              />
            </Form.Item>
            <Space style={{ marginTop: 16 }}>
              <Button
                onClick={() => {
                  setReviewModalOpen(false);
                  setReviewAction(null);
                  reviewForm.resetFields();
                }}
              >
                Cancel
              </Button>
              <Button
                danger
                icon={<CloseCircleOutlined />}
                htmlType="submit"
                loading={processing}
              >
                Return
              </Button>
            </Space>
          </Form>
        )}
      </Modal>
    </Card>
  );
}
