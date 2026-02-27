import { useEffect, useState } from "react";
import { Card, List, Tag, Skeleton, Alert, Button, Space, Typography } from "antd";
import { Link } from "react-router";
import type { DashboardModuleProps } from "../types";
import { getRoles, type Role } from "../../../lib/api";

const { Text } = Typography;

interface RolesState {
  data: Role[] | null;
  loading: boolean;
  error: string | null;
}

export function RoleManagementModule(_props: DashboardModuleProps) {
  const [state, setState] = useState<RolesState>({
    data: null,
    loading: true,
    error: null,
  });

  useEffect(() => {
    let isMounted = true;

    const load = async () => {
      try {
        const roles = await getRoles();
        if (!isMounted) return;
        setState({ data: roles, loading: false, error: null });
      } catch (err: any) {
        if (!isMounted) return;
        setState({
          data: null,
          loading: false,
          error:
            err?.message ??
            "Failed to load roles. You might not have permission.",
        });
      }
    };

    void load();
    return () => {
      isMounted = false;
    };
  }, []);

  if (state.loading) {
    return (
      <Card title="Role Management" bordered={false}>
        <Skeleton active paragraph={{ rows: 3 }} />
      </Card>
    );
  }

  if (state.error) {
    return (
      <Card title="Role Management" bordered={false}>
        <Alert
          type="error"
          message="Unable to load roles"
          description={state.error}
          showIcon
        />
      </Card>
    );
  }

  const roles = state.data ?? [];

  return (
    <Card
      title="Role Management"
      bordered={false}
      extra={
        <Button size="small">
          <Link to="/dashboard/admin/roles">Open Admin Panel</Link>
        </Button>
      }
    >
      {roles.length === 0 ? (
        <Alert
          type="info"
          message="No roles are configured yet."
          showIcon
        />
      ) : (
        <List
          size="small"
          dataSource={roles.slice(0, 5)}
          renderItem={(role) => (
            <List.Item
              actions={[
                <Link key="view" to={`/dashboard/admin/roles/${role.id}`}>
                  View
                </Link>,
              ]}
            >
              <List.Item.Meta
                title={
                  <Space>
                    <Text strong>{role.name}</Text>
                    {role.is_active ? (
                      <Tag color="green">Active</Tag>
                    ) : (
                      <Tag>Inactive</Tag>
                    )}
                  </Space>
                }
                description={
                  role.description
                    ? role.description
                    : "No description provided."
                }
              />
            </List.Item>
          )}
        />
      )}
    </Card>
  );
}

