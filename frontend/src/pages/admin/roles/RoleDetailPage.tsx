import { useEffect, useState } from "react";
import { useNavigate, useParams, Link } from "react-router";
import {
  Card,
  Descriptions,
  Tag,
  Space,
  Typography,
  Button,
  Skeleton,
  message,
  Empty,
  Divider,
  Flex,
} from "antd";
import {
  getRolePermissions,
  type RoleWithPermissions,
  type PermissionOption,
} from "../../../lib/api";
import { useAuth } from "../../../store/authStore";
import { hasPermission } from "../../../lib/permissions";

const { Title, Text } = Typography;

function groupPermissionsByApp(permissions: PermissionOption[]) {
  return permissions.reduce<Record<string, PermissionOption[]>>((acc, perm) => {
    if (!acc[perm.app_label]) {
      acc[perm.app_label] = [];
    }
    acc[perm.app_label].push(perm);
    return acc;
  }, {});
}

export default function RoleDetailPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { user } = useAuth();
  const canManageRoles = hasPermission(user, "accounts.manage_role");

  const [loading, setLoading] = useState(true);
  const [role, setRole] = useState<RoleWithPermissions | null>(null);

  useEffect(() => {
    if (!canManageRoles) {
      navigate("/dashboard", { replace: true });
      return;
    }
  }, [canManageRoles, navigate]);

  useEffect(() => {
    if (!id) return;
    if (!canManageRoles) {
      setLoading(false);
      return;
    }
    let isMounted = true;

    const load = async () => {
      try {
        const data = await getRolePermissions(Number(id));
        if (!isMounted) return;
        setRole(data);
      } catch (err: any) {
        if (!isMounted) return;
        message.error(err?.message ?? "Failed to load role.");
      } finally {
        if (isMounted) setLoading(false);
      }
    };

    void load();
    return () => {
      isMounted = false;
    };
  }, [canManageRoles, id]);

  if (loading) {
    return (
      <Card>
        <Skeleton active />
      </Card>
    );
  }

  if (!role) {
    return (
      <Card>
        <Title level={4}>Role not found</Title>
        <Button type="primary">
          <Link to="/dashboard/admin/roles">Back to Roles</Link>
        </Button>
      </Card>
    );
  }

  const permissionsByApp = groupPermissionsByApp(role.permissions);

  return (
    <div>
      <Space
        style={{ marginBottom: 16, width: "100%", justifyContent: "space-between" }}
      >
        <Title level={3} style={{ marginBottom: 0 }}>
          Role: {role.name}
        </Title>
        <Space>
          <Button
            onClick={() =>
              navigate(`/dashboard/admin/roles/${role.id}/edit`)
            }
          >
            Edit
          </Button>
          <Button>
            <Link to="/dashboard/admin/roles">Back to Roles</Link>
          </Button>
        </Space>
      </Space>

      <Card>
        <Descriptions column={1} bordered size="small">
          <Descriptions.Item label="Name">{role.name}</Descriptions.Item>
          <Descriptions.Item label="Description">
            {role.description || "-"}
          </Descriptions.Item>
          <Descriptions.Item label="Group">
            {role.group_name || "-"}
          </Descriptions.Item>
          <Descriptions.Item label="Active">
            <Tag color={role.is_active ? "green" : "default"}>
              {role.is_active ? "Active" : "Inactive"}
            </Tag>
          </Descriptions.Item>
          <Descriptions.Item label="Exclusive">
            {role.is_exclusive ? (
              <Tag color="blue">Exclusive</Tag>
            ) : (
              <Tag>Shared</Tag>
            )}
          </Descriptions.Item>
          <Descriptions.Item label="Permissions Count">
            {role.permissions.length}
          </Descriptions.Item>
        </Descriptions>
      </Card>

      <Card style={{ marginTop: 16 }}>
        <Title level={5} style={{ marginTop: 0 }}>
          Current Permissions
        </Title>
        {role.permissions.length === 0 ? (
          <Empty
            image={Empty.PRESENTED_IMAGE_SIMPLE}
            description="This role does not have any permissions yet."
          />
        ) : (
          Object.entries(permissionsByApp).map(([appLabel, items]) => (
            <div key={appLabel}>
              <Text strong>{appLabel}</Text>
              <Flex gap={8} wrap style={{ marginTop: 8 }}>
                {items.map((permission) => (
                  <Tag key={permission.codename} color="blue">
                    {permission.name}
                  </Tag>
                ))}
              </Flex>
              <Divider style={{ margin: "16px 0" }} />
            </div>
          ))
        )}
      </Card>
    </div>
  );
}
