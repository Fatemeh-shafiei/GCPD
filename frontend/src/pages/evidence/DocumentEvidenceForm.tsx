import {
  ArrowLeftOutlined,
  DeleteOutlined,
  PlusOutlined,
  UploadOutlined,
} from "@ant-design/icons";
import {
  Alert,
  Button,
  Card,
  Divider,
  Form,
  Input,
  Select,
  Space,
  Spin,
  Typography,
  Upload,
} from "antd";
import { useState } from "react";
import { useNavigate, useParams } from "react-router";
import { createEvidence } from "../../lib/api";
import type { IdentificationEvidencePayload } from "../../types/evidence";
import {
  DocumentType,
  DocumentTypeLabels,
  EvidenceType,
} from "../../types/evidence";

const { Title, Text } = Typography;
const { TextArea } = Input;

interface KeyValueField {
  key: string;
  value: string;
}

export default function DocumentEvidenceForm() {
  const navigate = useNavigate();
  const { caseId } = useParams<{ caseId: string }>();
  const [form] = Form.useForm();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [documentScanFile, setDocumentScanFile] = useState<File | null>(null);
  const [documentPhotoFile, setDocumentPhotoFile] = useState<File | null>(null);
  const [keyValueFields, setKeyValueFields] = useState<KeyValueField[]>([
    { key: "", value: "" },
  ]);
  const [success, setSuccess] = useState<{ id: number } | null>(null);

  const handleBack = () => {
    navigate(`/dashboard/cases/${caseId}/evidence/new`);
  };

  const handleDocumentScanChange = (info: any) => {
    if (info.fileList.length > 0) {
      setDocumentScanFile(info.fileList[0].originFileObj);
    } else {
      setDocumentScanFile(null);
    }
  };

  const handleDocumentPhotoChange = (info: any) => {
    if (info.fileList.length > 0) {
      setDocumentPhotoFile(info.fileList[0].originFileObj);
    } else {
      setDocumentPhotoFile(null);
    }
  };

  const handleAddKeyValueField = () => {
    setKeyValueFields([...keyValueFields, { key: "", value: "" }]);
  };

  const handleRemoveKeyValueField = (index: number) => {
    if (keyValueFields.length === 1) {
      setKeyValueFields([{ key: "", value: "" }]);
    } else {
      setKeyValueFields(keyValueFields.filter((_, i) => i !== index));
    }
  };

  const handleKeyValueChange = (
    index: number,
    field: "key" | "value",
    value: string,
  ) => {
    const newFields = [...keyValueFields];
    newFields[index][field] = value;
    setKeyValueFields(newFields);
  };

  const onFinish = async (values: any) => {
    if (!caseId) {
      setError("Case ID is missing");
      return;
    }

    setLoading(true);
    setError(null);

    try {
      // Build key_values from the dynamic fields
      const keyValues: Record<string, string> = {};
      keyValueFields.forEach((field) => {
        if (field.key.trim()) {
          keyValues[field.key.trim()] = field.value.trim();
        }
      });

      const payload: IdentificationEvidencePayload = {
        evidence_type: EvidenceType.IDENTIFICATION,
        case: parseInt(caseId),
        title: values.title,
        description: values.description || "",
        document_type: values.document_type,
        owner_id: values.owner_id || null,
        key_values: keyValues,
      };

      const files: Record<string, File> = {};
      if (documentScanFile) files.document_scan = documentScanFile;
      if (documentPhotoFile) files.document_photo = documentPhotoFile;

      const evidence = await createEvidence(payload, files);
      setSuccess({ id: evidence.id });
      form.resetFields();
      setDocumentScanFile(null);
      setDocumentPhotoFile(null);
      setKeyValueFields([{ key: "", value: "" }]);
    } catch (err: any) {
      setError(err.message || "Failed to submit identification evidence");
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
          message="Identification Document Registered Successfully"
          description={
            <Space direction="vertical" style={{ width: "100%" }}>
              <Text>
                The identification document has been registered and added to the
                case.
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
                  setKeyValueFields([{ key: "", value: "" }]);
                }}
              >
                Register Another Document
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
            Register Identification Document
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
          message="Identification Document"
          description="Register found identification documents such as national ID cards, passports, or driver's licenses."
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
            <Input placeholder="e.g., National ID Card Found at Scene" />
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
              placeholder="Describe where and how this document was found..."
            />
          </Form.Item>

          <Form.Item
            label="Document Type"
            name="document_type"
            rules={[
              { required: true, message: "Please select a document type" },
            ]}
          >
            <Select placeholder="Select document type">
              <Select.Option value={DocumentType.NATIONAL_ID}>
                {DocumentTypeLabels[DocumentType.NATIONAL_ID]}
              </Select.Option>
              <Select.Option value={DocumentType.PASSPORT}>
                {DocumentTypeLabels[DocumentType.PASSPORT]}
              </Select.Option>
              <Select.Option value={DocumentType.DRIVER_LICENSE}>
                {DocumentTypeLabels[DocumentType.DRIVER_LICENSE]}
              </Select.Option>
            </Select>
          </Form.Item>

          <Form.Item
            label="Owner (Optional)"
            name="owner_id"
            tooltip="If the owner is a registered user, select them here"
          >
            <Select
              placeholder="Select owner (optional)"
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
            label="Document Scan"
            tooltip="Upload scanned copy of the document (PDF, DOC, DOCX, TXT, max 20MB)"
          >
            <Upload
              maxCount={1}
              accept=".pdf,.doc,.docx,.txt"
              onChange={handleDocumentScanChange}
              beforeUpload={() => false}
            >
              <Button icon={<UploadOutlined />}>Select Document Scan</Button>
            </Upload>
            {documentScanFile && (
              <Text type="secondary" style={{ display: "block", marginTop: 8 }}>
                Selected: {documentScanFile.name}
              </Text>
            )}
          </Form.Item>

          <Form.Item
            label="Document Photo (Optional)"
            tooltip="Upload photo of the document (JPG, PNG, WEBP, max 20MB)"
          >
            <Upload
              maxCount={1}
              accept="image/jpeg,image/jpg,image/png,image/webp"
              onChange={handleDocumentPhotoChange}
              beforeUpload={() => false}
            >
              <Button icon={<UploadOutlined />}>Select Document Photo</Button>
            </Upload>
            {documentPhotoFile && (
              <Text type="secondary" style={{ display: "block", marginTop: 8 }}>
                Selected: {documentPhotoFile.name}
              </Text>
            )}
          </Form.Item>

          <Divider />

          <div style={{ marginBottom: 16 }}>
            <Space>
              <Title level={5} style={{ margin: 0 }}>
                Additional Information
              </Title>
              <Text type="secondary">
                Add any visible information from the document as key-value pairs
              </Text>
            </Space>
          </div>

          {keyValueFields.map((field, index) => (
            <Space
              key={index}
              wrap
              style={{ marginBottom: 8, width: "100%" }}
            >
              <Input
                placeholder="Key (e.g., Name, Number)"
                value={field.key}
                onChange={(e) =>
                  handleKeyValueChange(index, "key", e.target.value)
                }
                style={{ minWidth: 160, flex: "1 1 220px" }}
              />
              <Input
                placeholder="Value"
                value={field.value}
                onChange={(e) =>
                  handleKeyValueChange(index, "value", e.target.value)
                }
                style={{ minWidth: 160, flex: "2 1 280px" }}
              />
              <Button
                icon={<PlusOutlined />}
                onClick={handleAddKeyValueField}
                type="dashed"
              />
              <Button
                icon={<DeleteOutlined />}
                onClick={() => handleRemoveKeyValueField(index)}
                danger
                disabled={keyValueFields.length === 1}
              />
            </Space>
          ))}

          <Form.Item>
            <Space>
              <Button type="primary" htmlType="submit" loading={loading}>
                Register Document
              </Button>
              <Button onClick={handleBack}>Cancel</Button>
            </Space>
          </Form.Item>
        </Form>
      </Spin>
    </Card>
  );
}
