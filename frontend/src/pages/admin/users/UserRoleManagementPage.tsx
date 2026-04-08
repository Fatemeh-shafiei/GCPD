import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router";
import {
  Button,
  Card,
  Input,
  message,
  Select,
  Space,
  Table,
  Tag,
  Typography,
} from "antd";
import type { ColumnsType } from "antd/es/table";
import {
  getAvailableRoles,
  getUsersForRoleManagement,
  updateUserRole,
  type AdminUserRoleRecord,
  type RoleMinimal,
} from "../../../lib/api";
import { useAuth } from "../../../store/authStore";
import { hasPermission } from "../../../lib/permissions";

const { Title, Paragraph, Text } = Typography;
const { Search } = Input;

export default function UserRoleManagementPage() {
  const navigate = useNavigate();
  const { user } = useAuth();
  const canViewUsers = hasPermission(user, "accounts.view_user");
  const canAssignRoles = hasPermission(user, "accounts.assign_role");

  const [loading, setLoading] = useState(true);
  const [savingUserId, setSavingUserId] = useState<number | null>(null);
  const [users, setUsers] = useState<AdminUserRoleRecord[]>([]);
  const [roles, setRoles] = useState<RoleMinimal[]>([]);
  const [search, setSearch] = useState("");
  const [pendingRoles, setPendingRoles] = useState<Record<number, number | null>>(
    {},
  );

  useEffect(() => {
    if (!canViewUsers) {
      navigate("/dashboard", { replace: true });
      return;
    }
  }, [canViewUsers, navigate]);

  useEffect(() => {
    if (!canViewUsers) {
      setLoading(false);
      return;
    }

    let isMounted = true;

    const load = async () => {
      try {
        const [userRows, availableRoles] = await Promise.all([
          getUsersForRoleManagement(),
          getAvailableRoles(),
        ]);

        if (!isMounted) return;
        setUsers(userRows);
        setRoles(availableRoles.filter((role) => role.is_active));
        setPendingRoles(
          Object.fromEntries(userRows.map((row) => [row.id, row.main_role])),
        );
      } catch (err: any) {
        if (!isMounted) return;
        message.error(
          err?.message ?? "Failed to load users or roles for admin management.",
        );
      } finally {
        if (isMounted) setLoading(false);
      }
    };

    void load();
    return () => {
      isMounted = false;
    };
  }, [canViewUsers]);

  const filteredUsers = useMemo(() => {
    const query = search.trim().toLowerCase();
    if (!query) return users;

    return users.filter((record) => {
      const haystacks = [
        record.username,
        record.full_name,
        record.email,
        record.phone,
        record.national_id,
        record.role_name ?? "",
      ];
      return haystacks.some((value) => value.toLowerCase().includes(query));
    });
  }, [search, users]);

  const exclusiveRoleAssignments = useMemo(() => {
    const assignments = new Map<number, AdminUserRoleRecord>();
    for (const userRow of users) {
      if (userRow.main_role != null) {
        assignments.set(userRow.main_role, userRow);
      }
    }
    return assignments;
  }, [users]);

  const handleRoleSelection = (userId: number, roleId: number | null) => {
    setPendingRoles((prev) => ({
      ...prev,
      [userId]: roleId,
    }));
  };

  const handleSaveRole = async (record: AdminUserRoleRecord) => {
    if (!canAssignRoles) {
      message.error("You do not have permission to change roles.");
      return;
    }

    const nextRoleId = pendingRoles[record.id] ?? null;
    if (nextRoleId === record.main_role) {
      message.info("No role change to save for this user.");
      return;
    }

    setSavingUserId(record.id);
    try {
      const updated = await updateUserRole(record.id, nextRoleId);
      setUsers((prev) =>
        prev.map((userRow) => (userRow.id === updated.id ? updated : userRow)),
      );
      setPendingRoles((prev) => ({
        ...prev,
        [updated.id]: updated.main_role,
      }));
      message.success(`Updated role for ${updated.username}.`);
    } catch (err: any) {
      message.error(err?.message ?? "Failed to update user role.");
    } finally {
      setSavingUserId(null);
    }
  };

  const columns: ColumnsType<AdminUserRoleRecord> = [
    {
      title: "User",
      key: "user",
      render: (_value, record) => (
        <Space direction="vertical" size={0}>
          <Text strong>{record.full_name || record.username}</Text>
          <Text type="secondary">@{record.username}</Text>
        </Space>
      ),
    },
    {
      title: "Contact",
      key: "contact",
      render: (_value, record) => (
        <Space direction="vertical" size={0}>
          <Text>{record.email}</Text>
          <Text type="secondary">{record.phone}</Text>
        </Space>
      ),
    },
    {
      title: "Current Role",
      key: "role",
      render: (_value, record) =>
        record.role_name ? <Tag color="blue">{record.role_name}</Tag> : <Tag>No role</Tag>,
    },
    {
      title: "Change Role",
      key: "change-role",
      render: (_value, record) => {
        if (!canAssignRoles) {
          return <Text type="secondary">Read only</Text>;
        }

        const options = roles.map((role) => {
          const assignedUser = exclusiveRoleAssignments.get(role.id);
          const isTakenByAnotherUser =
            role.is_exclusive &&
            assignedUser != null &&
            assignedUser.id !== record.id;

          const assignedUserName =
            assignedUser?.full_name || assignedUser?.username || "another user";

          return {
            label: isTakenByAnotherUser
              ? `${role.name} (assigned to ${assignedUserName})`
              : role.is_exclusive
                ? `${role.name} (exclusive)`
                : role.name,
            value: role.id,
            disabled: isTakenByAnotherUser,
          };
        });

        return (
          <Select
            style={{ width: 260 }}
            value={pendingRoles[record.id] ?? null}
            placeholder="Select role"
            allowClear
            onChange={(value) =>
              handleRoleSelection(record.id, value == null ? null : Number(value))
            }
            options={options}
          />
        );
      },
    },
    {
      title: "Actions",
      key: "actions",
      render: (_value, record) => (
        <Button
          type="primary"
          size="small"
          loading={savingUserId === record.id}
          disabled={
            !canAssignRoles ||
            (pendingRoles[record.id] ?? null) === record.main_role
          }
          onClick={() => {
            void handleSaveRole(record);
          }}
        >
          {canAssignRoles ? "Save Role" : "Read Only"}
        </Button>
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
            User Role Management
          </Title>
          <Paragraph type="secondary" style={{ marginBottom: 0 }}>
            {canAssignRoles
              ? "Review system users and update their assigned role. Exclusive roles such as Captain and Chief can only belong to one user at a time."
              : "Review system users and their assigned roles. Your current access is read only."}
          </Paragraph>
        </div>
      </Space>

      <Card>
        <Search
          allowClear
          placeholder="Search by username, full name, email, phone, national ID, or role"
          value={search}
          onChange={(event) => setSearch(event.target.value)}
          style={{ marginBottom: 16, maxWidth: 520 }}
        />

        <Table<AdminUserRoleRecord>
          rowKey="id"
          loading={loading}
          columns={columns}
          dataSource={filteredUsers}
          pagination={{ pageSize: 10 }}
        />
      </Card>
    </div>
  );
}
