import { useState } from "react";
import { useNavigate, useParams } from "react-router";
import {
  Form,
  Input,
  Button,
  Card,
  Typography,
  Alert,
  Spin,
  Space,
  Upload,
} from "antd";
import { ArrowLeftOutlined, UploadOutlined } from "@ant-design/icons";
import { EvidenceType } from "../../types/evidence";
import type { OtherEvidencePayload } from "../../types/evidence";
import { createEvidence, uploadEvidenceAttachments } from "../../lib/api";

const { Title, Text } = Typography;
const { TextArea } = Input;

export default function OtherEvidenceForm() {
  const navigate = useNavigate();
  const { caseId } = useParams<{ caseId: string }>();
  const [form] = Form.useForm();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [files, setFiles] = useState<File[]>([]);
  const [success, setSuccess] = useState<{ id: number } | null>(null);

  const handleBack = () => {
    navigate(`/dashboard/cases/${caseId}/evidence/new`);
  };

  const handleFileChange = (info: any) => {
    setFiles(info.fileList.map((file: any) => file.originFileObj));
  };

  const onFinish = async (values: any) => {
    if (!caseId) {
      setError("Case ID is missing");
      return;
    }

    setLoading(true);
    setError(null);

    try {
      const payload: OtherEvidencePayload = {
        evidence_type: EvidenceType.OTHER,
        case: parseInt(caseId),
        title: values.title,
        description: values.description || "",
      };

      // Create the evidence first
      const evidence = await createEvidence(payload);

      // Then upload any additional files as attachments
      if (files.length > 0) {
        await uploadEvidenceAttachments(evidence.id, files);
      }

      setSuccess({ id: evidence.id });
      form.resetFields();
      setFiles([]);
    } catch (err: any) {
      setError(err.message || "Failed to submit evidence");
    } finally {
      setLoading(false);
    }
  };

  if (success) {
    return (
      <Card>
        <Alert
          type="success"
          showIcon
          message="Evidence Registered Successfully"
          description={
            <Space direction="vertical" style={{ width: "100%" }}>
              <Text>
                The evidence item has been registered and added to the case.
              </Text>
              <Text>
                Evidence ID: <strong>#{success.id}</strong>
              </Text>
              <Button
                type="primary"
                onClick={() =>
                  navigate(`/dashboard/cases/${caseId}/evidence/${success.id}`)
                }
              >
                View Evidence
              </Button>
              <Button
                onClick={() => {
                  setSuccess(null);
                  form.resetFields();
                  setFiles([]);
                }}
              >
                Register Another Item
              </Button>
            </Space>
          }
        />
      </Card>
    );
  }

  return (
    <Card
      title={
        <Space>
          <Button icon={<ArrowLeftOutlined />} onClick={handleBack}>
            Back
          </Button>
          <Title level={4} style={{ margin: 0 }}>
            Register Other Evidence Item
          </Title>
        </Space>
      }
    >
      <Spin spinning={loading}>
        {error && (
          <Alert
            type="error"
            message="Submission Failed"
            description={error}
            showIcon
            style={{ marginBottom: 16 }}
          />
        )}

        <Alert
          type="info"
          showIcon
          message="Other Evidence"
          description="Register miscellaneous evidence items that don't fit into other categories. You can attach photos, documents, or other files."
          style={{ marginBottom: 24 }}
        />

        <Form
          form={form}
          layout="vertical"
          onFinish={onFinish}
          autoComplete="off"
        >
          <Form.Item
            label="Title"
            name="title"
            rules={[
              { required: true, message: "Please enter a title" },
              { min: 3, message: "Title must be at least 3 characters" },
            ]}
          >
            <Input placeholder="e.g., Clothing Item Found at Scene" />
          </Form.Item>

          <Form.Item
            label="Description"
            name="description"
            rules={[
              {
                min: 10,
                message: "Description must be at least 10 characters",
              },
            ]}
          >
            <TextArea
              rows={6}
              placeholder="Provide a detailed description of the evidence item..."
            />
          </Form.Item>

          <Form.Item
            label="Attached Files (Optional)"
            tooltip="Upload photos, documents, or other files related to this evidence (max 20MB each)"
          >
            <Upload
              multiple
              onChange={handleFileChange}
              beforeUpload={() => false}
              maxCount={5}
            >
              <Button icon={<UploadOutlined />}>Select Files</Button>
            </Upload>
            {files.length > 0 && (
              <Text type="secondary" style={{ display: "block", marginTop: 8 }}>
                {files.length} file(s) selected
              </Text>
            )}
          </Form.Item>

          <Form.Item>
            <Space>
              <Button type="primary" htmlType="submit" loading={loading}>
                Register Evidence
              </Button>
              <Button onClick={handleBack}>Cancel</Button>
            </Space>
          </Form.Item>
        </Form>
      </Spin>
    </Card>
  );
}
