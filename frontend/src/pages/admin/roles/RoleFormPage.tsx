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
} from "antd";
import {
  createRole,
  updateRole,
  getRole,
  getAvailablePermissions,
  type Role,
  type RoleCreateUpdatePayload,
  type PermissionOption,
} from "../../../lib/api";
import { useAuth } from "../../../store/authStore";

const { Title, Paragraph } = Typography;
const { TextArea } = Input;

interface FormValues {
  name: string;
  description?: string;
  is_active: boolean;
  is_exclusive: boolean;
  permission_codenames: string[];
}

export default function RoleFormPage() {
  const { id } = useParams<{ id: string }>();
  const isEdit = Boolean(id);
  const navigate = useNavigate();
  const { user } = useAuth();

  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [role, setRole] = useState<Role | null>(null);
  const [permissions, setPermissions] = useState<PermissionOption[]>([]);

  useEffect(() => {
    if (!user?.is_staff) {
      navigate("/dashboard", { replace: true });
      return;
    }
  }, [user, navigate]);

  useEffect(() => {
    let isMounted = true;

    const load = async () => {
      try {
        const [perms, existingRole] = await Promise.all([
          getAvailablePermissions(),
          isEdit && id ? getRole(Number(id)) : Promise.resolve(null),
        ]);

        if (!isMounted) return;
        setPermissions(perms);
        if (existingRole) {
          setRole(existingRole);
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
  }, [id, isEdit]);

  const handleSubmit = async (values: FormValues) => {
    setSubmitting(true);

    const payload: RoleCreateUpdatePayload = {
      name: values.name,
      description: values.description,
      is_active: values.is_active,
      is_exclusive: values.is_exclusive,
      permission_codenames: values.permission_codenames,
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

  const initialPermissions: string[] = [];

  const initialValues: Partial<FormValues> = role
    ? {
        name: role.name,
        description: role.description,
        is_active: role.is_active,
        is_exclusive: role.is_exclusive,
        permission_codenames: initialPermissions,
      }
    : {
        name: "",
        description: "",
        is_active: true,
        is_exclusive: false,
        permission_codenames: [],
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
          layout="vertical"
          initialValues={initialValues}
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

          <Form.Item
            label="Permissions"
            name="permission_codenames"
            tooltip="Choose backend permissions this role should have."
          >
            <Select
              mode="multiple"
              placeholder="Search permissions by name or codename"
              optionFilterProp="label"
              options={permissions.map((perm) => ({
                label: `${perm.app_label}: ${perm.name} (${perm.codename})`,
                value: perm.codename,
              }))}
            />
          </Form.Item>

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
              tooltip="Exclusive roles are intended to be the user's primary role."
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

