import { Form, Input, Button, Card } from "antd";
import { UserOutlined, LockOutlined } from "@ant-design/icons";
import { Link } from "react-router";

export default function LoginPage() {
  const [form] = Form.useForm();

  const onFinish = (values: any) => {
    console.log("Login submitted:", values);
  };

  return (
    <div className="min-h-screen flex items-center justify-center">
      <Card className="w-[400px]">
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
            <Button type="primary" htmlType="submit" block size="large">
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
