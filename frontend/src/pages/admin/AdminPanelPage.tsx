import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Alert,
  Button,
  Card,
  Col,
  Descriptions,
  Grid,
  Row,
  Skeleton,
  Space,
  Statistic,
  Table,
  Tag,
  Typography,
} from "antd";
import {
  CheckCircleOutlined,
  ReloadOutlined,
  SettingOutlined,
  TeamOutlined,
  UserOutlined,
} from "@ant-design/icons";
import dayjs from "dayjs";
import {
  getActiveStaffCount,
  getActiveUsersCount,
  getSolvedCasesCount,
  type SolvedCasesCount,
} from "../../lib/api";
import { useAuth } from "../../store/authStore";

const { Title, Text } = Typography;
const { useBreakpoint } = Grid;

function normalizeRole(role: unknown): string {
  return String(role ?? "").trim().toLowerCase();
}

function canAccessAdminPanel(role: unknown): boolean {
  const normalized = normalizeRole(role);
  return normalized.includes("chief") || normalized.includes("captain");
}

export default function AdminPanelPage() {
  const { user } = useAuth();
  const screens = useBreakpoint();

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeUsers, setActiveUsers] = useState<number | null>(null);
  const [activeOfficers, setActiveOfficers] = useState<number | null>(null);
  const [solvedCases, setSolvedCases] = useState<SolvedCasesCount | null>(null);
  const [lastSyncedAt, setLastSyncedAt] = useState<string | null>(null);

  const isAuthorized = canAccessAdminPanel(user?.main_role);

  const loadStats = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [usersCount, officersCount, solved] = await Promise.all([
        getActiveUsersCount(),
        getActiveStaffCount(),
        getSolvedCasesCount(),
      ]);
      setActiveUsers(usersCount);
      setActiveOfficers(officersCount);
      setSolvedCases(solved);
      setLastSyncedAt(new Date().toISOString());
    } catch (err) {
      const message =
        err instanceof Error
          ? err.message
          : "Unable to load admin panel statistics.";
      setError(message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!isAuthorized) return;
    void loadStats();
  }, [isAuthorized, loadStats]);

  const endpointRows = useMemo(
    () => [
      {
        key: "me",
        endpoint: "GET /api/accounts/me/",
        purpose: "Current admin profile",
        value: user
          ? `${user.first_name} ${user.last_name}`.trim() || user.username
          : "-",
      },
      {
        key: "active-users",
        endpoint: "GET /api/accounts/stats/active-users/",
        purpose: "Active citizen users",
        value: activeUsers ?? "-",
      },
      {
        key: "active-staff",
        endpoint: "GET /api/accounts/stats/active-staff/",
        purpose: "Active department staff",
        value: activeOfficers ?? "-",
      },
      {
        key: "solved-cases",
        endpoint: "GET /api/accounts/stats/solved-cases/",
        purpose: "Solved case count",
        value:
          solvedCases == null
            ? "-"
            : `${solvedCases.count} (${solvedCases.state})`,
      },
    ],
    [activeOfficers, activeUsers, solvedCases, user],
  );

  if (!isAuthorized) {
    return (
      <Card>
        <Alert
          type="error"
          showIcon
          message="Access denied"
          description="Only captain/chief roles can access the admin panel."
        />
      </Card>
    );
  }

  return (
    <Space direction="vertical" size={16} style={{ width: "100%" }}>
      <Card
        title={
          <Space>
            <SettingOutlined />
            <Title level={screens.md ? 4 : 5} style={{ margin: 0 }}>
              Admin Panel
            </Title>
          </Space>
        }
        extra={
          <Button
            icon={<ReloadOutlined />}
            onClick={() => void loadStats()}
            loading={loading}
            size={screens.md ? "middle" : "small"}
          >
            Refresh
          </Button>
        }
      >
        <Descriptions
          bordered
          size="small"
          column={{ xs: 1, sm: 1, md: 2 }}
          items={[
            {
              key: "name",
              label: "Admin User",
              children: user
                ? `${user.first_name} ${user.last_name}`.trim() || user.username
                : "-",
            },
            { key: "role", label: "Main Role", children: user?.main_role ?? "-" },
            {
              key: "synced",
              label: "Last Synced",
              children: lastSyncedAt
                ? dayjs(lastSyncedAt).format("YYYY-MM-DD HH:mm:ss")
                : "Not synced yet",
            },
            {
              key: "status",
              label: "Session",
              children: <Tag color="green">Authorized</Tag>,
            },
          ]}
        />
      </Card>

      {error && (
        <Alert
          type="error"
          showIcon
          message="Statistics fetch failed"
          description={error}
        />
      )}

      <Row gutter={[16, 16]}>
        <Col xs={24} md={8}>
          <Card>
            {loading ? (
              <Skeleton active paragraph={false} title={{ width: 140 }} />
            ) : (
              <Statistic
                title="Active Users"
                value={activeUsers ?? 0}
                prefix={<UserOutlined />}
              />
            )}
          </Card>
        </Col>
        <Col xs={24} md={8}>
          <Card>
            {loading ? (
              <Skeleton active paragraph={false} title={{ width: 140 }} />
            ) : (
              <Statistic
                title="Active Officers"
                value={activeOfficers ?? 0}
                prefix={<TeamOutlined />}
              />
            )}
          </Card>
        </Col>
        <Col xs={24} md={8}>
          <Card>
            {loading ? (
              <Skeleton active paragraph={false} title={{ width: 140 }} />
            ) : (
              <Statistic
                title="Solved Cases"
                value={solvedCases?.count ?? 0}
                prefix={<CheckCircleOutlined />}
              />
            )}
          </Card>
        </Col>
      </Row>

      <Card title="Connected Accounts Endpoints">
        <Table
          rowKey="key"
          pagination={false}
          size={screens.md ? "middle" : "small"}
          dataSource={endpointRows}
          columns={[
            { title: "Endpoint", dataIndex: "endpoint", key: "endpoint" },
            { title: "Purpose", dataIndex: "purpose", key: "purpose" },
            {
              title: "Current Value",
              dataIndex: "value",
              key: "value",
              render: (value: string | number) => <Text>{value}</Text>,
            },
          ]}
          scroll={{ x: 860 }}
        />
      </Card>
    </Space>
  );
}
