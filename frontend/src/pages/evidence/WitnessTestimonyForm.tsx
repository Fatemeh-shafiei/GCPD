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
  Select,
} from "antd";
import { ArrowLeftOutlined, UploadOutlined } from "@ant-design/icons";
import { EvidenceType } from "../../types/evidence";
import type { TestimonyPayload } from "../../types/evidence";
import { createEvidence } from "../../lib/api";

const { Title, Text } = Typography;
const { TextArea } = Input;

export default function WitnessTestimonyForm() {
  const navigate = useNavigate();
  const { caseId } = useParams<{ caseId: string }>();
  const [form] = Form.useForm();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [recordingFile, setRecordingFile] = useState<File | null>(null);
  const [documentsFile, setDocumentsFile] = useState<File | null>(null);
  const [success, setSuccess] = useState<{ id: number } | null>(null);

  const handleBack = () => {
    navigate(`/dashboard/cases/${caseId}/evidence/new`);
  };

  const handleRecordingChange = (info: any) => {
    if (info.fileList.length > 0) {
      setRecordingFile(info.fileList[0].originFileObj);
    } else {
      setRecordingFile(null);
    }
  };

  const handleDocumentsChange = (info: any) => {
    if (info.fileList.length > 0) {
      setDocumentsFile(info.fileList[0].originFileObj);
    } else {
      setDocumentsFile(null);
    }
  };

  const onFinish = async (values: any) => {
    if (!caseId) {
      setError("Case ID is missing");
      return;
    }

    setLoading(true);
    setError(null);

    try {
      const payload: TestimonyPayload = {
        evidence_type: EvidenceType.TESTIMONY,
        case: parseInt(caseId),
        title: values.title,
        description: values.description || "",
        witness_id: values.witness_id || null,
        transcript: values.transcript || "",
      };

      const files: Record<string, File> = {};
      if (recordingFile) files.recording = recordingFile;
      if (documentsFile) files.documents = documentsFile;

      const evidence = await createEvidence(payload, files);
      setSuccess({ id: evidence.id });
      form.resetFields();
      setRecordingFile(null);
      setDocumentsFile(null);
    } catch (err: any) {
      setError(err.message || "Failed to submit testimony evidence");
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
          message="Testimony Evidence Registered Successfully"
          description={
            <Space direction="vertical" style={{ width: "100%" }}>
              <Text>
                The witness testimony has been registered and added to the case.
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
                }}
              >
                Register Another Testimony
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
            Register Witness Testimony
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
          message="Witness Testimony"
          description="Record testimony from witnesses or local residents. You can include audio/video recordings and supporting documents."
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
            <Input placeholder="e.g., John Doe's Statement" />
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
              rows={4}
              placeholder="Provide a brief description of this testimony..."
            />
          </Form.Item>

          <Form.Item
            label="Witness (Optional)"
            name="witness_id"
            tooltip="If the witness is a registered user, select them here"
          >
            <Select
              placeholder="Select witness (optional)"
              allowClear
              showSearch
              optionFilterProp="children"
              filterOption={(input, option) =>
                (option?.label ?? "")
                  .toLowerCase()
                  .includes(input.toLowerCase())
              }
              options={[
                // In a real app, fetch users from API
                { value: 1, label: "Example User 1" },
                { value: 2, label: "Example User 2" },
              ]}
            />
          </Form.Item>

          <Form.Item
            label="Testimony Transcript"
            name="transcript"
            tooltip="Written transcript of the witness statement"
            rules={[
              {
                required: !recordingFile && !documentsFile,
                message: "Provide either a transcript, recording, or documents",
              },
            ]}
          >
            <TextArea
              rows={8}
              placeholder="Enter the full transcript of the witness testimony..."
            />
          </Form.Item>

          <Form.Item
            label="Audio/Video Recording (Optional)"
            tooltip="Upload audio or video recording of the testimony"
          >
            <Upload
              maxCount={1}
              accept="audio/*,video/*"
              onChange={handleRecordingChange}
              beforeUpload={() => false} // Prevent auto upload
            >
              <Button icon={<UploadOutlined />}>Select Recording File</Button>
            </Upload>
            {recordingFile && (
              <Text type="secondary" style={{ display: "block", marginTop: 8 }}>
                Selected: {recordingFile.name}
              </Text>
            )}
          </Form.Item>

          <Form.Item
            label="Supporting Documents (Optional)"
            tooltip="Upload signed statements or other documents"
          >
            <Upload
              maxCount={1}
              accept=".pdf,.doc,.docx,.txt"
              onChange={handleDocumentsChange}
              beforeUpload={() => false} // Prevent auto upload
            >
              <Button icon={<UploadOutlined />}>Select Document File</Button>
            </Upload>
            {documentsFile && (
              <Text type="secondary" style={{ display: "block", marginTop: 8 }}>
                Selected: {documentsFile.name}
              </Text>
            )}
          </Form.Item>

          <Form.Item>
            <Space>
              <Button type="primary" htmlType="submit" loading={loading}>
                Register Testimony
              </Button>
              <Button onClick={handleBack}>Cancel</Button>
            </Space>
          </Form.Item>
        </Form>
      </Spin>
    </Card>
  );
}
