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
  Radio,
} from "antd";
import { ArrowLeftOutlined, UploadOutlined } from "@ant-design/icons";
import {
  EvidenceType,
  SampleType,
  SampleTypeLabels,
} from "../../types/evidence";
import type { BiologicalEvidencePayload } from "../../types/evidence";
import { createEvidence } from "../../lib/api";

const { Title, Text } = Typography;
const { TextArea } = Input;

export default function BiologicalEvidenceForm() {
  const navigate = useNavigate();
  const { caseId } = useParams<{ caseId: string }>();
  const [form] = Form.useForm();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [photosFile, setPhotosFile] = useState<File | null>(null);
  const [labReportFile, setLabReportFile] = useState<File | null>(null);
  const [success, setSuccess] = useState<{ id: number } | null>(null);

  const handleBack = () => {
    navigate(`/dashboard/cases/${caseId}/evidence/new`);
  };

  const handlePhotosChange = (info: any) => {
    if (info.fileList.length > 0) {
      setPhotosFile(info.fileList[0].originFileObj);
    } else {
      setPhotosFile(null);
    }
  };

  const handleLabReportChange = (info: any) => {
    if (info.fileList.length > 0) {
      setLabReportFile(info.fileList[0].originFileObj);
    } else {
      setLabReportFile(null);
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
      const payload: BiologicalEvidencePayload = {
        evidence_type: EvidenceType.BIOLOGICAL,
        case: parseInt(caseId),
        title: values.title,
        description: values.description || "",
        sample_type: values.sample_type,
        dna_result: values.dna_result || "",
      };

      const files: Record<string, File> = {};
      if (photosFile) files.photos = photosFile;
      if (labReportFile) files.lab_report = labReportFile;

      const evidence = await createEvidence(payload, files);
      setSuccess({ id: evidence.id });
      form.resetFields();
      setPhotosFile(null);
      setLabReportFile(null);
    } catch (err: any) {
      setError(err.message || "Failed to submit biological evidence");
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
          message="Biological Evidence Registered Successfully"
          description={
            <Space direction="vertical" style={{ width: "100%" }}>
              <Text>
                The biological evidence has been registered. It will be reviewed
                by a coroner.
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
                Register Another Evidence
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
            Register Biological/Medical Evidence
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
          message="Biological Evidence"
          description="Submit biological samples such as blood, hair, fingerprints, or DNA. This evidence requires coroner review and approval."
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
            <Input placeholder="e.g., Blood Sample from Crime Scene" />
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
              placeholder="Describe where and how this evidence was collected..."
            />
          </Form.Item>

          <Form.Item
            label="Sample Type"
            name="sample_type"
            rules={[{ required: true, message: "Please select a sample type" }]}
          >
            <Radio.Group buttonStyle="solid">
              <Radio.Button value={SampleType.BLOOD}>
                {SampleTypeLabels[SampleType.BLOOD]}
              </Radio.Button>
              <Radio.Button value={SampleType.HAIR}>
                {SampleTypeLabels[SampleType.HAIR]}
              </Radio.Button>
              <Radio.Button value={SampleType.FINGERPRINT}>
                {SampleTypeLabels[SampleType.FINGERPRINT]}
              </Radio.Button>
              <Radio.Button value={SampleType.DNA}>
                {SampleTypeLabels[SampleType.DNA]}
              </Radio.Button>
              <Radio.Button value={SampleType.OTHER}>
                {SampleTypeLabels[SampleType.OTHER]}
              </Radio.Button>
            </Radio.Group>
          </Form.Item>

          <Form.Item
            label="Photos of Sample"
            tooltip="Upload clear photos of the biological sample (JPG, PNG, WEBP, max 20MB)"
          >
            <Upload
              maxCount={1}
              accept="image/jpeg,image/jpg,image/png,image/webp"
              onChange={handlePhotosChange}
              beforeUpload={() => false}
            >
              <Button icon={<UploadOutlined />}>Select Photo File</Button>
            </Upload>
            {photosFile && (
              <Text type="secondary" style={{ display: "block", marginTop: 8 }}>
                Selected: {photosFile.name}
              </Text>
            )}
          </Form.Item>

          <Form.Item
            label="Laboratory Report (Optional)"
            tooltip="Upload lab analysis report (PDF, DOC, DOCX, TXT, max 20MB)"
          >
            <Upload
              maxCount={1}
              accept=".pdf,.doc,.docx,.txt"
              onChange={handleLabReportChange}
              beforeUpload={() => false}
            >
              <Button icon={<UploadOutlined />}>Select Lab Report</Button>
            </Upload>
            {labReportFile && (
              <Text type="secondary" style={{ display: "block", marginTop: 8 }}>
                Selected: {labReportFile.name}
              </Text>
            )}
          </Form.Item>

          <Form.Item
            label="DNA Result (Optional)"
            name="dna_result"
            tooltip="Enter DNA analysis results if available"
          >
            <TextArea rows={4} placeholder="Enter DNA analysis results..." />
          </Form.Item>

          <Alert
            type="warning"
            showIcon
            message="Coroner Review Required"
            description="This evidence will be assigned to a coroner for review and approval before it can be used in the investigation."
            style={{ marginBottom: 16 }}
          />

          <Form.Item>
            <Space>
              <Button type="primary" htmlType="submit" loading={loading}>
                Register Biological Evidence
              </Button>
              <Button onClick={handleBack}>Cancel</Button>
            </Space>
          </Form.Item>
        </Form>
      </Spin>
    </Card>
  );
}
