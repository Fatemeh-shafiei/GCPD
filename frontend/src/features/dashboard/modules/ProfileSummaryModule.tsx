import { Card, Descriptions, Typography } from "antd";
import type { DashboardModuleProps } from "../types";
import { getRoleName } from "../../../types/roles";

const { Text } = Typography;

export function ProfileSummaryModule({ user }: DashboardModuleProps) {
  return (
    <Card title="Profile" bordered={false}>
      <Descriptions column={1} size="small">
        <Descriptions.Item label="Name">
          {user.first_name} {user.last_name}
        </Descriptions.Item>
        <Descriptions.Item label="Username">{user.username}</Descriptions.Item>
        <Descriptions.Item label="Email">{user.email}</Descriptions.Item>
        <Descriptions.Item label="Role">
          <Text strong>{getRoleName(user.main_role)}</Text>
        </Descriptions.Item>
      </Descriptions>
    </Card>
  );
}

