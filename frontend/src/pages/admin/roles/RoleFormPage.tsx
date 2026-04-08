import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router";
import {
  Card,
  Form,
  Input,
  Switch,
  Select,
  Button,
  Typography,
  Space,
  Skeleton,
  message,
  Tag,
  Empty,
  Divider,
  Flex,
} from "antd";
import {
  createRole,
  updateRole,
  getRolePermissions,
  getAvailablePermissions,
  type RoleCreateUpdatePayload,
  type PermissionOption,
} from "../../../lib/api";
import { useAuth } from "../../../store/authStore";
import { hasPermission } from "../../../lib/permissions";

const { Title, Paragraph } = Typography;
const { TextArea, Search } = Input;

interface FormValues {
  name: string;
  description?: string;
  is_active: boolean;
  is_exclusive: boolean;
  permission_codenames: string[];
}

export default function RoleFormPage() {
  const [form] = Form.useForm<FormValues>();
  const { id } = useParams<{ id: string }>();
  const isEdit = Boolean(id);
  const navigate = useNavigate();
  const { user } = useAuth();
  const canManageRoles = hasPermission(user, "accounts.manage_role");

  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [permissions, setPermissions] = useState<PermissionOption[]>([]);
  const [selectedPermissionCodes, setSelectedPermissionCodes] = useState<string[]>(
    [],
  );
  const [permissionSearch, setPermissionSearch] = useState("");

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
        const [perms, existingRole] = await Promise.all([
          getAvailablePermissions(),
          isEdit && id ? getRolePermissions(Number(id)) : Promise.resolve(null),
        ]);

        if (!isMounted) return;
        setPermissions(perms);
        if (existingRole) {
          const currentCodes = existingRole.permissions.map(
            (permission) => permission.codename,
          );
          setSelectedPermissionCodes(currentCodes);
          form.setFieldsValue({
            name: existingRole.name,
            description: existingRole.description,
            is_active: existingRole.is_active,
            is_exclusive: existingRole.is_exclusive,
            permission_codenames: currentCodes,
          });
        } else {
          form.setFieldsValue({
            name: "",
            description: "",
            is_active: true,
            is_exclusive: false,
            permission_codenames: [],
          });
        }
      } catch (err: any) {
        if (!isMounted) return;
        message.error(
          err?.message ??
            "Failed to load role data or permissions. You might not have permission.",
        );
      } finally {
        if (isMounted) setLoading(false);
      }
    };

    void load();
    return () => {
      isMounted = false;
    };
  }, [canManageRoles, form, id, isEdit]);

  const handleSubmit = async (values: FormValues) => {
    setSubmitting(true);

    const payload: RoleCreateUpdatePayload = {
      name: values.name,
      description: values.description,
      is_active: values.is_active,
      is_exclusive: values.is_exclusive,
      permission_codenames: selectedPermissionCodes,
    };

    try {
      if (isEdit && id) {
        await updateRole(Number(id), payload);
        message.success("Role updated successfully.");
      } else {
        await createRole(payload);
        message.success("Role created successfully.");
      }
      navigate("/dashboard/admin/roles");
    } catch (err: any) {
      message.error(err?.message ?? "Failed to save role.");
    } finally {
      setSubmitting(false);
    }
  };

  const selectedPermissions = permissions.filter((permission) =>
    selectedPermissionCodes.includes(permission.codename),
  );

  const availablePermissions = permissions.filter(
    (permission) => !selectedPermissionCodes.includes(permission.codename),
  );

  const filteredAvailablePermissions = availablePermissions.filter((permission) => {
    const query = permissionSearch.trim().toLowerCase();
    if (!query) return true;
    return (
      permission.name.toLowerCase().includes(query) ||
      permission.codename.toLowerCase().includes(query) ||
      permission.app_label.toLowerCase().includes(query)
    );
  });

  const addPermission = (codename: string) => {
    setSelectedPermissionCodes((prev) => {
      if (prev.includes(codename)) return prev;
      const next = [...prev, codename];
      form.setFieldValue("permission_codenames", next);
      return next;
    });
  };

  const removePermission = (codename: string) => {
    setSelectedPermissionCodes((prev) => {
      const next = prev.filter((item) => item !== codename);
      form.setFieldValue("permission_codenames", next);
      return next;
    });
  };

  if (loading) {
    return (
      <Card>
        <Skeleton active />
      </Card>
    );
  }

  return (
    <div>
      <Space
        style={{ marginBottom: 16, width: "100%", justifyContent: "space-between" }}
      >
        <div>
          <Title level={3} style={{ marginBottom: 0 }}>
            {isEdit ? "Edit Role" : "Create Role"}
          </Title>
          <Paragraph type="secondary" style={{ marginBottom: 0 }}>
            {isEdit
              ? "Update role details and adjust its permissions."
              : "Define a new role and choose its permissions."}
          </Paragraph>
        </div>
      </Space>

      <Card>
        <Form<FormValues>
          form={form}
          layout="vertical"
          onFinish={handleSubmit}
        >
          <Form.Item
            label="Name"
            name="name"
            rules={[
              { required: true, message: "Please enter a role name." },
              {
                max: 64,
                message: "Name must be at most 64 characters.",
              },
            ]}
          >
            <Input placeholder="e.g. Detective, Case Manager" />
          </Form.Item>

          <Form.Item label="Description" name="description">
            <TextArea
              placeholder="Short description of the role and its responsibilities."
              autoSize={{ minRows: 3, maxRows: 6 }}
            />
          </Form.Item>

          <Form.Item name="permission_codenames" hidden>
            <Input />
          </Form.Item>

          <Divider>Permissions</Divider>

          <Card
            size="small"
            title="Current permissions"
            style={{ marginBottom: 16 }}
          >
            {selectedPermissions.length === 0 ? (
              <Empty
                image={Empty.PRESENTED_IMAGE_SIMPLE}
                description="No permissions selected yet."
              />
            ) : (
              <Flex gap={8} wrap>
                {selectedPermissions.map((permission) => (
                  <Tag
                    key={permission.codename}
                    closable
                    onClose={(event) => {
                      event.preventDefault();
                      removePermission(permission.codename);
                    }}
                    color="blue"
                  >
                    {permission.app_label}: {permission.name}
                  </Tag>
                ))}
              </Flex>
            )}
          </Card>

          <Card
            size="small"
            title="Add permissions"
            extra={
              <span style={{ color: "rgba(0,0,0,0.45)" }}>
                {availablePermissions.length} available
              </span>
            }
          >
            <Search
              placeholder="Search available permissions by app, name, or codename"
              allowClear
              value={permissionSearch}
              onChange={(event) => setPermissionSearch(event.target.value)}
              style={{ marginBottom: 12 }}
            />

            <Select
              showSearch
              placeholder="Select a permission to add"
              optionFilterProp="label"
              style={{ width: "100%" }}
              value={undefined}
              onSelect={(value) => addPermission(String(value))}
              options={filteredAvailablePermissions.map((permission) => ({
                label: `${permission.app_label}: ${permission.name} (${permission.codename})`,
                value: permission.codename,
              }))}
              notFoundContent="No more matching permissions to add"
            />
          </Card>

          <Space size="large">
            <Form.Item
              label="Active"
              name="is_active"
              valuePropName="checked"
            >
              <Switch />
            </Form.Item>
            <Form.Item
              label="Exclusive Role"
              name="is_exclusive"
              valuePropName="checked"
              tooltip="Exclusive roles can be assigned to only one user at a time."
            >
              <Switch />
            </Form.Item>
          </Space>

          <Space style={{ marginTop: 16 }}>
            <Button type="primary" htmlType="submit" loading={submitting}>
              {isEdit ? "Save Changes" : "Create Role"}
            </Button>
            <Button onClick={() => navigate("/dashboard/admin/roles")}>
              Cancel
            </Button>
          </Space>
        </Form>
      </Card>
    </div>
  );
}
