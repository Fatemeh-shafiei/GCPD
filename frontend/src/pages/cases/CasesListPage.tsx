import { useEffect, useState } from "react";
import { useNavigate } from "react-router";
import {
  Alert,
  Button,
  Card,
  DatePicker,
  Empty,
  Form,
  Grid,
  Input,
  Skeleton,
  Space,
  Table,
  Tag,
  Typography,
  message,
} from "antd";
import type { ColumnsType } from "antd/es/table";
import type { Dayjs } from "dayjs";
import dayjs from "dayjs";
import {
  createCrimeSceneCase,
  getMyCases,
  getMyComplainantCases,
  type CaseSummary,
} from "../../lib/api";
import { useAuth } from "../../store/authStore";
import { getCaseStatusColor, getCaseStatusLabel } from "../../types/cases";
import { canCreateCrimeSceneCase } from "../../types/roles";

const { Title, Text } = Typography;
const { useBreakpoint } = Grid;

interface CasesSection {
  title: string;
  description: string;
  cases: CaseSummary[];
}

interface CrimeSceneCaseFormValues {
  title: string;
  description: string;
  location: string;
  occurred_at: Dayjs;
  witnesses_text?: string;
}

export default function CasesListPage() {
  const navigate = useNavigate();
  const { user } = useAuth();
  const screens = useBreakpoint();
  const [form] = Form.useForm<CrimeSceneCaseFormValues>();

  const [loading, setLoading] = useState(true);
  const [creating, setCreating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [policeCases, setPoliceCases] = useState<CaseSummary[]>([]);
  const [complainantCases, setComplainantCases] = useState<CaseSummary[]>([]);
  const sectionTableHeight = screens.xl ? 430 : screens.md ? 360 : 300;
  const tableScrollX = screens.md ? 1100 : 900;
  const canCreateCase = canCreateCrimeSceneCase(user?.main_role);

  const loadCases = async () => {
    setLoading(true);
    setError(null);

    let nextPoliceCases: CaseSummary[] = [];
    let nextComplainantCases: CaseSummary[] = [];
    const errors: string[] = [];

    try {
      nextPoliceCases = await getMyCases();
    } catch (err) {
      if (err instanceof Error) {
        errors.push(err.message);
      }
    }

    try {
      nextComplainantCases = await getMyComplainantCases();
    } catch (err) {
      if (err instanceof Error) {
        errors.push(err.message);
      }
    }

    setPoliceCases(nextPoliceCases);
    setComplainantCases(nextComplainantCases);

    if (!nextPoliceCases.length && !nextComplainantCases.length && errors.length) {
      setError(errors[0]);
    }

    setLoading(false);
  };

  useEffect(() => {
    void loadCases();
  }, []);

  const handleCreateCrimeSceneCase = async (values: CrimeSceneCaseFormValues) => {
    let witnessesPayload: unknown = "";
    const rawWitnesses = values.witnesses_text?.trim();
    if (rawWitnesses) {
      try {
        witnessesPayload = JSON.parse(rawWitnesses);
      } catch {
        message.error("Witnesses must be valid JSON (or leave it empty).");
        return;
      }
    }

    setCreating(true);
    try {
      const created = await createCrimeSceneCase({
        title: values.title.trim(),
        description: values.description.trim(),
        location: values.location.trim(),
        occurred_at: values.occurred_at.toISOString(),
        witnesses: witnessesPayload,
      });
      message.success("Crime scene case created.");
      form.resetFields();
      await loadCases();
      if (created?.id) {
        navigate(`/dashboard/cases/${created.id}`);
      }
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Failed to create case.";
      message.error(msg);
    } finally {
      setCreating(false);
    }
  };

  const columns: ColumnsType<CaseSummary> = [
    {
      title: "Case",
      dataIndex: "title",
      key: "title",
      render: (title: string, record: CaseSummary) => (
        <Space direction="vertical" size={0}>
          <Text strong>{title || `Case #${record.id}`}</Text>
          <Text type="secondary" style={{ fontSize: 12 }}>
            ID: {record.id}
          </Text>
        </Space>
      ),
    },
    {
      title: "Location",
      dataIndex: "location",
      key: "location",
      width: 160,
      responsive: ["md"],
      render: (value: string) =>
        value ? (
          <Text>{value}</Text>
        ) : (
          <Text type="secondary">Not specified</Text>
        ),
    },
    {
      title: "Status",
      dataIndex: "status",
      key: "status",
      width: 140,
      render: (status: string) => (
        <Tag color={getCaseStatusColor(status)}>
          {getCaseStatusLabel(status)}
        </Tag>
      ),
    },
    {
      title: "Created At",
      dataIndex: "created_at",
      key: "created_at",
      width: 180,
      responsive: ["md"],
      render: (value: string) =>
        value ? dayjs(value).format("YYYY-MM-DD HH:mm") : "-",
    },
    {
      title: "Actions",
      key: "actions",
      width: 260,
      render: (_, record: CaseSummary) => (
        <Space wrap={false} style={{ whiteSpace: "nowrap" }}>
          <Button
            size={screens.md ? "middle" : "small"}
            onClick={() => navigate(`/dashboard/cases/${record.id}`)}
          >
            View
          </Button>
          <Button
            size={screens.md ? "middle" : "small"}
            onClick={() => navigate(`/dashboard/cases/${record.id}/evidence`)}
          >
            Evidence
          </Button>
          <Button
            size={screens.md ? "middle" : "small"}
            onClick={() => navigate(`/dashboard/cases/${record.id}/board`)}
          >
            Board
          </Button>
          <Button
            type="primary"
            size={screens.md ? "middle" : "small"}
            onClick={() => navigate(`/dashboard/cases/${record.id}/report`)}
          >
            Report
          </Button>
        </Space>
      ),
    },
  ];

  if (loading) {
    return (
      <Card>
        <Space direction="vertical" size={16} style={{ width: "100%" }}>
          <Skeleton
            active
            title={{ width: 220 }}
            paragraph={{ rows: 2, width: "90%" }}
          />
          <Skeleton active paragraph={{ rows: 6 }} />
        </Space>
      </Card>
    );
  }

  const sections: CasesSection[] = [];

  if (policeCases.length > 0) {
    sections.push({
      title: "Cases I am assigned to",
      description:
        "Cases where you are involved as detective, officer, sergeant, captain, or patrol officer.",
      cases: policeCases,
    });
  }

  if (complainantCases.length > 0) {
    sections.push({
      title: "Cases I am a complainant in",
      description:
        "Cases that originated from complaints you have filed or been added to as complainant.",
      cases: complainantCases,
    });
  }

  return (
    <Card>
      <Space direction="vertical" size={16} style={{ width: "100%" }}>
        <Space
          direction={screens.md ? "horizontal" : "vertical"}
          style={{ width: "100%", justifyContent: "space-between" }}
        >
          <div>
            <Title level={screens.md ? 4 : 5} style={{ margin: 0 }}>
              Cases
            </Title>
            <Text type="secondary">
              Overview of cases you are involved in as police personnel or
              complainant.
            </Text>
          </div>
          {user && (
            <Text type="secondary">
              Signed in as{" "}
              <span style={{ fontWeight: 500 }}>{user.username}</span>
            </Text>
          )}
        </Space>

        {error && (
          <Alert
            type="error"
            showIcon
            message="Unable to load cases"
            description={error}
          />
        )}

        {canCreateCase && (
          <Card
            type="inner"
            title="Create Crime Scene Case"
            style={{ marginTop: 8 }}
          >
            <Form<CrimeSceneCaseFormValues>
              form={form}
              layout="vertical"
              onFinish={handleCreateCrimeSceneCase}
            >
              <Form.Item
                name="title"
                label="Title"
                rules={[
                  { required: true, message: "Title is required." },
                  { max: 255, message: "Maximum 255 characters." },
                ]}
              >
                <Input placeholder="Case title" />
              </Form.Item>

              <Form.Item
                name="description"
                label="Description"
                rules={[{ required: true, message: "Description is required." }]}
              >
                <Input.TextArea
                  rows={screens.md ? 4 : 3}
                  placeholder="Describe the incident details."
                />
              </Form.Item>

              <Space
                direction={screens.md ? "horizontal" : "vertical"}
                style={{ width: "100%" }}
                size={12}
              >
                <Form.Item
                  name="location"
                  label="Location"
                  rules={[{ required: true, message: "Location is required." }]}
                  style={{ flex: 1, width: screens.md ? "50%" : "100%" }}
                >
                  <Input placeholder="Crime location" />
                </Form.Item>

                <Form.Item
                  name="occurred_at"
                  label="Occurred At"
                  rules={[{ required: true, message: "Occurred time is required." }]}
                  style={{ flex: 1, width: screens.md ? "50%" : "100%" }}
                >
                  <DatePicker
                    showTime
                    style={{ width: "100%" }}
                    placeholder="Select date and time"
                  />
                </Form.Item>
              </Space>

              <Form.Item
                name="witnesses_text"
                label="Witnesses (optional JSON)"
                extra='Example: [{"name":"Witness 1","phone":"0912..."}]'
              >
                <Input.TextArea
                  rows={screens.md ? 3 : 2}
                  placeholder='[] or [{"name":"..."}]'
                />
              </Form.Item>

              <Button type="primary" htmlType="submit" loading={creating}>
                Create Case
              </Button>
            </Form>
          </Card>
        )}

        {sections.length === 0 ? (
          <Empty
            description="No cases are currently associated with your account."
            image={Empty.PRESENTED_IMAGE_SIMPLE}
          />
        ) : (
          sections.map((section) => (
            <Card
              key={section.title}
              type="inner"
              title={section.title}
              style={{ marginTop: 8 }}
            >
              <Text type="secondary" style={{ display: "block", marginBottom: 12 }}>
                {section.description}
              </Text>
              <Table
                columns={columns}
                dataSource={section.cases}
                rowKey="id"
                size={screens.md ? "middle" : "small"}
                scroll={{ x: tableScrollX, y: sectionTableHeight }}
                pagination={{
                  pageSize: 10,
                  showSizeChanger: !!screens.md,
                  showTotal: (total) => `Total ${total} cases`,
                }}
              />
            </Card>
          ))
        )}
      </Space>
    </Card>
  );
}
