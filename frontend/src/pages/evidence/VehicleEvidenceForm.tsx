import { useState, useEffect } from "react";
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
  Switch,
} from "antd";
import { ArrowLeftOutlined, UploadOutlined } from "@ant-design/icons";
import { EvidenceType } from "../../types/evidence";
import type { VehicleEvidencePayload } from "../../types/evidence";
import { createEvidence } from "../../lib/api";

const { Title, Text } = Typography;
const { TextArea } = Input;

export default function VehicleEvidenceForm() {
  const navigate = useNavigate();
  const { caseId } = useParams<{ caseId: string }>();
  const [form] = Form.useForm();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [isLicense, setIsLicense] = useState(true);
  const [photosFile, setPhotosFile] = useState<File | null>(null);
  const [additionalImagesFile, setAdditionalImagesFile] = useState<File | null>(
    null,
  );
  const [registrationDocFile, setRegistrationDocFile] = useState<File | null>(
    null,
  );
  const [success, setSuccess] = useState<{ id: number } | null>(null);

  const handleBack = () => {
    navigate(`/dashboard/cases/${caseId}/evidence/new`);
  };

  useEffect(() => {
    form.setFieldsValue({ is_license: isLicense });
  }, [isLicense, form]);

  const handlePhotosChange = (info: any) => {
    if (info.fileList.length > 0) {
      setPhotosFile(info.fileList[0].originFileObj);
    } else {
      setPhotosFile(null);
    }
  };

  const handleAdditionalImagesChange = (info: any) => {
    if (info.fileList.length > 0) {
      setAdditionalImagesFile(info.fileList[0].originFileObj);
    } else {
      setAdditionalImagesFile(null);
    }
  };

  const handleRegistrationDocChange = (info: any) => {
    if (info.fileList.length > 0) {
      setRegistrationDocFile(info.fileList[0].originFileObj);
    } else {
      setRegistrationDocFile(null);
    }
  };

  const onFinish = async (values: any) => {
    if (!caseId) {
      setError("Case ID is missing");
      return;
    }

    // Validation: number is required when is_license is true
    if (values.is_license && !values.number?.trim()) {
      setError("License plate number is required");
      return;
    }

    // Validation: number is required when is_license is false (serial number)
    if (!values.is_license && !values.number?.trim()) {
      setError("Chassis/serial number is required");
      return;
    }

    setLoading(true);
    setError(null);

    try {
      const payload: VehicleEvidencePayload = {
        evidence_type: EvidenceType.VEHICLE,
        case: parseInt(caseId),
        title: values.title,
        description: values.description || "",
        number: values.number,
        is_license: values.is_license !== undefined ? values.is_license : true,
        model: values.model || "",
        color: values.color || "",
      };

      const files: Record<string, File> = {};
      if (photosFile) files.vehicle_photos = photosFile;
      if (additionalImagesFile)
        files.vehicle_additional_images = additionalImagesFile;
      if (registrationDocFile) files.registration_doc = registrationDocFile;

      const evidence = await createEvidence(payload, files);
      setSuccess({ id: evidence.id });
      form.resetFields();
      setPhotosFile(null);
      setAdditionalImagesFile(null);
      setRegistrationDocFile(null);
      setIsLicense(true);
    } catch (err: any) {
      setError(err.message || "Failed to submit vehicle evidence");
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
          message="Vehicle Evidence Registered Successfully"
          description={
            <Space direction="vertical" style={{ width: "100%" }}>
              <Text>
                The vehicle information has been registered and added to the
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
                  setIsLicense(true);
                }}
              >
                Register Another Vehicle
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
            Register Vehicle Evidence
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
          message="Vehicle Evidence"
          description="Register information about a vehicle related to the case. Include license plate or serial number, model, color, and photos."
          style={{ marginBottom: 24 }}
        />

        <Form
          form={form}
          layout="vertical"
          onFinish={onFinish}
          autoComplete="off"
          initialValues={{ is_license: true }}
        >
          <Form.Item
            label="Title"
            name="title"
            rules={[
              { required: true, message: "Please enter a title" },
              { min: 3, message: "Title must be at least 3 characters" },
            ]}
          >
            <Input placeholder="e.g., Suspect Vehicle - Toyota Camry" />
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
              placeholder="Describe the vehicle and its relation to the case..."
            />
          </Form.Item>

          <Form.Item
            label="Number Type"
            tooltip="Toggle between license plate and chassis/serial number"
          >
            <Space>
              <Text>License Plate</Text>
              <Switch
                checked={isLicense}
                onChange={(checked) => setIsLicense(checked)}
                checkedChildren="Plate"
                unCheckedChildren="Serial"
              />
              <Text>Chassis/Serial</Text>
            </Space>
          </Form.Item>

          <Form.Item
            label={isLicense ? "License Plate Number" : "Chassis/Serial Number"}
            name="number"
            rules={[
              {
                required: true,
                message: isLicense
                  ? "License plate number is required"
                  : "Chassis/serial number is required",
              },
            ]}
          >
            <Input
              placeholder={
                isLicense ? "e.g., ABC-1234" : "e.g., 1HGBH41JXMN109186"
              }
            />
          </Form.Item>

          <Form.Item label="Vehicle Model" name="model">
            <Input placeholder="e.g., Toyota Camry 2020" />
          </Form.Item>

          <Form.Item label="Color" name="color">
            <Input placeholder="e.g., Black" />
          </Form.Item>

          <Form.Item
            label="Vehicle Photos"
            tooltip="Upload photos of the vehicle (JPG, PNG, WEBP, max 20MB)"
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
            label="Additional Images (Optional)"
            tooltip="Upload additional images showing damage, interior, etc."
          >
            <Upload
              maxCount={1}
              accept="image/jpeg,image/jpg,image/png,image/webp"
              onChange={handleAdditionalImagesChange}
              beforeUpload={() => false}
            >
              <Button icon={<UploadOutlined />}>
                Select Additional Images
              </Button>
            </Upload>
            {additionalImagesFile && (
              <Text type="secondary" style={{ display: "block", marginTop: 8 }}>
                Selected: {additionalImagesFile.name}
              </Text>
            )}
          </Form.Item>

          <Form.Item
            label="Registration Document (Optional)"
            tooltip="Upload vehicle registration document (PDF, DOC, DOCX, TXT, max 20MB)"
          >
            <Upload
              maxCount={1}
              accept=".pdf,.doc,.docx,.txt"
              onChange={handleRegistrationDocChange}
              beforeUpload={() => false}
            >
              <Button icon={<UploadOutlined />}>
                Select Registration Document
              </Button>
            </Upload>
            {registrationDocFile && (
              <Text type="secondary" style={{ display: "block", marginTop: 8 }}>
                Selected: {registrationDocFile.name}
              </Text>
            )}
          </Form.Item>

          <Form.Item>
            <Space>
              <Button type="primary" htmlType="submit" loading={loading}>
                Register Vehicle
              </Button>
              <Button onClick={handleBack}>Cancel</Button>
            </Space>
          </Form.Item>
        </Form>
      </Spin>
    </Card>
  );
}
