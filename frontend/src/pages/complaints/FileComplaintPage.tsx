import { useState } from "react";
import { useNavigate } from "react-router";
import {
  Form,
  Input,
  Button,
  DatePicker,
  Card,
  Typography,
  Alert,
  Spin,
  Divider,
  Tag,
  Space,
  Grid,
} from "antd";
import { FileTextOutlined, PlusOutlined, CloseOutlined } from "@ant-design/icons";
import dayjs from "dayjs";
import { createComplaint } from "../../lib/api";

const { Title, Text } = Typography;
const { TextArea } = Input;
const { useBreakpoint } = Grid;

export default function FileComplaintPage() {
  const navigate = useNavigate();
  const screens = useBreakpoint();
  const [form] = Form.useForm();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<{ id: number } | null>(null);
  const [nationalIds, setNationalIds] = useState<string[]>([]);
  const [inputValue, setInputValue] = useState("");

  const handleAddNationalId = () => {
    if (inputValue && inputValue.length === 10 && !nationalIds.includes(inputValue)) {
      setNationalIds([...nationalIds, inputValue]);
      setInputValue("");
    }
  };

  const handleRemoveNationalId = (id: string) => {
    setNationalIds(nationalIds.filter((item) => item !== id));
  };

  const handleInputKeyPress = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === "Enter") {
      e.preventDefault();
      handleAddNationalId();
    }
  };

  const onFinish = async (values: any) => {
    setLoading(true);
    setError(null);

    try {
      const payload = {
        text: values.description,
        location: values.location,
        occurred_at: values.occurred_at.toISOString(),
        complainant_national_ids: nationalIds,
      };

      const complaint = await createComplaint(payload);
      setSuccess({ id: complaint.id });
      form.resetFields();
      setNationalIds([]);
    } catch (err: any) {
      setError(err.message || "Failed to submit complaint. Please try again.");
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
          message="Complaint Submitted Successfully"
          description={
            <Space direction="vertical" style={{ width: "100%" }}>
              <Text>
                Your complaint has been submitted and is under review by the cadet.
              </Text>
              <Text>
                Complaint ID: <strong>#{success.id}</strong>
              </Text>
              <Space
                wrap
                style={{ width: "100%" }}
                size={screens.md ? "middle" : "small"}
              >
                <Button
                  type="primary"
                  block={!screens.md}
                  onClick={() => navigate(`/dashboard/complaints/${success.id}`)}
                >
                  View Status
                </Button>
                <Button
                  block={!screens.md}
                  onClick={() => {
                    setSuccess(null);
                    form.resetFields();
                  }}
                >
                  File Another Complaint
                </Button>
              </Space>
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
          <FileTextOutlined />
          <Title level={4} style={{ margin: 0 }}>
            File a Complaint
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

        <Form
          form={form}
          layout="vertical"
          onFinish={onFinish}
          autoComplete="off"
        >
          <Form.Item
            label="Description"
            name="description"
            rules={[
              { required: true, message: "Please enter a description" },
              { min: 20, message: "Description must be at least 20 characters" },
            ]}
          >
            <TextArea
              rows={6}
              placeholder="Provide a detailed description of the incident..."
            />
          </Form.Item>

          <Form.Item
            label="Location"
            name="location"
            rules={[{ required: true, message: "Please enter the location" }]}
          >
            <Input placeholder="Where did the incident occur?" />
          </Form.Item>

          <Form.Item
            label="Date and Time of Incident"
            name="occurred_at"
            rules={[{ required: true, message: "Please select the date and time" }]}
          >
            <DatePicker
              showTime
              style={{ width: "100%" }}
              disabledDate={(current) => current && current > dayjs().endOf("day")}
              placeholder="When did the incident occur?"
            />
          </Form.Item>

          <Divider />

          <Title level={5}>Additional Complainants (Optional)</Title>
          <Text type="secondary" style={{ display: "block", marginBottom: 8 }}>
            Add national IDs of other people filing this complaint with you
          </Text>

          <Space.Compact style={{ width: "100%", marginBottom: 8 }}>
            <Input
              placeholder="Enter 10-digit national ID"
              value={inputValue}
              onChange={(e) => setInputValue(e.target.value)}
              onKeyPress={handleInputKeyPress}
              maxLength={10}
            />
            <Button
              type="primary"
              icon={<PlusOutlined />}
              onClick={handleAddNationalId}
              disabled={inputValue.length !== 10}
            >
              Add
            </Button>
          </Space.Compact>

          {nationalIds.length > 0 && (
            <div style={{ marginTop: 8 }}>
              {nationalIds.map((id) => (
                <Tag
                  key={id}
                  closable
                  onClose={() => handleRemoveNationalId(id)}
                  closeIcon={<CloseOutlined />}
                  style={{ marginBottom: 4 }}
                >
                  {id}
                </Tag>
              ))}
            </div>
          )}

          <Divider />

          <Form.Item>
            <Space>
              <Button type="primary" htmlType="submit" loading={loading}>
                Submit Complaint
              </Button>
              <Button onClick={() => navigate("/dashboard")}>
                Cancel
              </Button>
            </Space>
          </Form.Item>
        </Form>
      </Spin>
    </Card>
  );
}
