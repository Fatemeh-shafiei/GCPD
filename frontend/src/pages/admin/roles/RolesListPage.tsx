import { useEffect, useState } from "react";
import { useNavigate, Link } from "react-router";
import { Table, Button, Tag, Space, Typography, message } from "antd";
import type { ColumnsType } from "antd/es/table";
import { getRoles, deleteRole, type Role } from "../../../lib/api";
import { useAuth } from "../../../store/authStore";
import { hasPermission } from "../../../lib/permissions";

const { Title, Paragraph } = Typography;

export default function RolesListPage() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const canManageRoles = hasPermission(user, "accounts.manage_role");

  const [loading, setLoading] = useState(true);
  const [roles, setRoles] = useState<Role[]>([]);

  useEffect(() => {
    if (!canManageRoles) {
      navigate("/dashboard", { replace: true });
      return;
    }
  }, [canManageRoles, navigate]);

  useEffect(() => {
    if (!canManageRoles) {
      setLoading(false);
      return;
    }

    let isMounted = true;

    const load = async () => {
      try {
        const data = await getRoles();
        if (!isMounted) return;
        setRoles(data);
      } catch (err: any) {
        if (!isMounted) return;
        message.error(
          err?.message ?? "Failed to load roles. You might not have permission.",
        );
      } finally {
        if (isMounted) setLoading(false);
      }
    };

    void load();
    return () => {
      isMounted = false;
    };
  }, [canManageRoles]);

  const handleDelete = async (role: Role) => {
    // Basic safety: avoid deleting core roles from UI
    if (["Citizen"].includes(role.name)) {
      message.warning("This core role cannot be deleted from the UI.");
      return;
    }

    try {
      await deleteRole(role.id);
      setRoles((prev) => prev.filter((r) => r.id !== role.id));
      message.success("Role deleted.");
    } catch (err: any) {
      message.error(err?.message ?? "Failed to delete role.");
    }
  };

  const columns: ColumnsType<Role> = [
    {
      title: "Name",
      dataIndex: "name",
      key: "name",
      render: (text: string, record) => (
        <Link to={`/dashboard/admin/roles/${record.id}`}>{text}</Link>
      ),
    },
    {
      title: "Description",
      dataIndex: "description",
      key: "description",
      ellipsis: true,
    },
    {
      title: "Group",
      dataIndex: "group_name",
      key: "group_name",
      render: (value: string | null) => value || "-",
    },
    {
      title: "Permissions",
      dataIndex: "permissions_count",
      key: "permissions_count",
      width: 120,
    },
    {
      title: "Status",
      dataIndex: "is_active",
      key: "is_active",
      width: 120,
      render: (active: boolean) => (
        <Tag color={active ? "green" : "default"}>
          {active ? "Active" : "Inactive"}
        </Tag>
      ),
    },
    {
      title: "Exclusive",
      dataIndex: "is_exclusive",
      key: "is_exclusive",
      width: 120,
      render: (exclusive: boolean) =>
        exclusive ? <Tag color="blue">Exclusive</Tag> : <Tag>Shared</Tag>,
    },
    {
      title: "Actions",
      key: "actions",
      width: 200,
      render: (_value, record) => (
        <Space>
          <Button
            size="small"
            onClick={() =>
              navigate(`/dashboard/admin/roles/${record.id}/edit`)
            }
          >
            Edit
          </Button>
          <Button
            size="small"
            danger
            onClick={() => {
              void handleDelete(record);
            }}
          >
            Delete
          </Button>
        </Space>
      ),
    },
  ];

  return (
    <div>
      <Space
        style={{ marginBottom: 16, width: "100%", justifyContent: "space-between" }}
      >
        <div>
          <Title level={3} style={{ marginBottom: 0 }}>
            Role Management
          </Title>
          <Paragraph type="secondary" style={{ marginBottom: 0 }}>
            Create, update, and manage system roles and their permissions.
          </Paragraph>
        </div>
        <Button
          type="primary"
          onClick={() => navigate("/dashboard/admin/roles/create")}
        >
          New Role
        </Button>
      </Space>

      <Table<Role>
        rowKey="id"
        loading={loading}
        dataSource={roles}
        columns={columns}
        pagination={{ pageSize: 10 }}
      />
    </div>
  );
}
