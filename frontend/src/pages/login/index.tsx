import { Form, Input, Button, Card, message } from "antd";
import { UserOutlined, LockOutlined } from "@ant-design/icons";
import { Link, useNavigate } from "react-router";
import { login } from "../../lib/api";
import { useAuth } from "../../store/authStore";
import { useState } from "react";

export default function LoginPage() {
  const [form] = Form.useForm();
  const navigate = useNavigate();
  const { setAuth } = useAuth();
  const [loading, setLoading] = useState(false);

  const onFinish = async (values: { identifier: string; password: string }) => {
    setLoading(true);
    try {
      const response = await login(values);
      setAuth(response.access, response.refresh, response.user);
      message.success("Login successful!");
      navigate("/dashboard");
    } catch (error) {
      message.error(error instanceof Error ? error.message : "Login failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center p-4">
      <Card className="w-full max-w-[400px]">
        <div className="text-center mb-6">
          <h3 className="m-0 text-xl font-semibold">GCPD Login</h3>
        </div>
        <Form
          form={form}
          name="login"
          onFinish={onFinish}
          layout="vertical"
          size="large"
        >
          <Form.Item
            name="identifier"
            label="Username, National ID, Phone, or Email"
            rules={[
              {
                required: true,
                message:
                  "Please enter your username, national ID, phone, or email",
              },
            ]}
          >
            <Input
              prefix={<UserOutlined />}
              placeholder="Enter username, national ID, phone, or email"
            />
          </Form.Item>

          <Form.Item
            name="password"
            label="Password"
            rules={[
              {
                required: true,
                message: "Please enter your password",
              },
            ]}
          >
            <Input.Password
              prefix={<LockOutlined />}
              placeholder="Enter password"
            />
          </Form.Item>

          <Form.Item>
            <Button
              type="primary"
              htmlType="submit"
              block
              size="large"
              loading={loading}
            >
              Log in
            </Button>
          </Form.Item>

          <div className="text-center">
            Don't have an account? <Link to="/signup">Sign up</Link>
          </div>
        </Form>
      </Card>
    </div>
  );
}
