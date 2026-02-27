import { useEffect, useState } from "react";
import { useNavigate } from "react-router";
import { Alert, Button, Card, Empty, Grid, Skeleton, Space, Table, Tag, Typography } from "antd";
import { RightOutlined } from "@ant-design/icons";
import { getBoards } from "../../lib/api";
import type { Board } from "../../types/board";

const { Title, Text } = Typography;
const { useBreakpoint } = Grid;

export default function BoardsPage() {
  const navigate = useNavigate();
  const screens = useBreakpoint();
  const [boards, setBoards] = useState<Board[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const loadBoards = async () => {
      setLoading(true);
      setError(null);
      try {
        const data = await getBoards();
        setBoards(data);
      } catch (err) {
        const messageText = err instanceof Error ? err.message : "Failed to load boards.";
        setError(messageText);
      } finally {
        setLoading(false);
      }
    };

    void loadBoards();
  }, []);

  if (loading) {
    return (
      <Card>
        <Space direction="vertical" size={16} style={{ width: "100%" }}>
          <Skeleton active title={{ width: 200 }} paragraph={false} />
          <Skeleton active paragraph={{ rows: 4 }} />
        </Space>
      </Card>
    );
  }

  return (
    <Card>
      <Space direction="vertical" size={16} style={{ width: "100%" }}>
        <Title level={4} style={{ margin: 0 }}>
          Detective Boards
        </Title>

        {error && (
          <Alert
            type="error"
            showIcon
            message="Could not load detective boards"
            description={error}
          />
        )}

        {boards.length === 0 ? (
          <Empty
            description="No detective boards are assigned to you yet."
            image={Empty.PRESENTED_IMAGE_SIMPLE}
          />
        ) : (
          <Table
            dataSource={boards}
            rowKey="id"
            size={screens.md ? "middle" : "small"}
            scroll={{ x: 700 }}
            columns={[
              {
                title: "Board",
                key: "title",
                render: (_, board: Board) => (
                  <Space direction="vertical" size={0}>
                    <Text strong>{board.title}</Text>
                    <Text type="secondary">Case #{board.case ?? "N/A"}</Text>
                  </Space>
                ),
              },
              {
                title: "Status",
                dataIndex: "is_active",
                key: "is_active",
                width: 140,
                responsive: ["md"],
                render: (isActive: boolean) => (
                  <Tag color={isActive ? "green" : "default"}>
                    {isActive ? "Active" : "Inactive"}
                  </Tag>
                ),
              },
              {
                title: "Actions",
                key: "actions",
                width: 180,
                render: (_, board: Board) => (
                  <Button
                    type="primary"
                    icon={<RightOutlined />}
                    disabled={!board.case}
                    size={screens.md ? "middle" : "small"}
                    onClick={() => {
                      if (!board.case) return;
                      navigate(`/dashboard/cases/${board.case}/board`);
                    }}
                  >
                    Open Board
                  </Button>
                ),
              },
            ]}
          />
        )}
      </Space>
    </Card>
  );
}
