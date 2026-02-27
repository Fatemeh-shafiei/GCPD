import { useEffect, useState } from "react";
import { Card, List, Tag, Skeleton, Alert, Button } from "antd";
import { Link } from "react-router";
import type { DashboardModuleProps } from "../types";
import type { Board } from "../../../types/board";
import { getBoards } from "../../../lib/api";

interface BoardsState {
  data: Board[] | null;
  loading: boolean;
  error: string | null;
}

export function DetectiveBoardsModule(_props: DashboardModuleProps) {
  const [state, setState] = useState<BoardsState>({
    data: null,
    loading: true,
    error: null,
  });

  useEffect(() => {
    let isMounted = true;
    const fetchData = async () => {
      try {
        const boards = await getBoards();
        if (!isMounted) return;
        setState({ data: boards, loading: false, error: null });
      } catch (error: any) {
        if (!isMounted) return;
        setState({
          data: null,
          loading: false,
          error: error?.message ?? "Failed to load detective boards",
        });
      }
    };
    void fetchData();
    return () => {
      isMounted = false;
    };
  }, []);

  if (state.loading) {
    return (
      <Card title="Detective Boards" bordered={false}>
        <Skeleton active paragraph={{ rows: 3 }} />
      </Card>
    );
  }

  if (state.error) {
    return (
      <Card title="Detective Boards" bordered={false}>
        <Alert
          type="error"
          message="Unable to load boards"
          description={state.error}
          showIcon
        />
      </Card>
    );
  }

  const boards = state.data ?? [];

  return (
    <Card
      title="Detective Boards"
      bordered={false}
      extra={<Tag color="processing">Active: {boards.length}</Tag>}
    >
      {boards.length === 0 ? (
        <Alert
          type="info"
          message="No detective boards are currently assigned to you."
          showIcon
        />
      ) : (
        <List
          size="small"
          dataSource={boards.slice(0, 5)}
          renderItem={(board) => (
            <List.Item
              actions={[
                <Link
                  key="open"
                  to={`/dashboard/cases/${board.case}/board`}
                >
                  Open Board
                </Link>,
              ]}
            >
              <List.Item.Meta
                title={board.title}
                description={
                  board.case ? `Case #${board.case}` : "No case linked yet"
                }
              />
            </List.Item>
          )}
        />
      )}
      <Button style={{ marginTop: 16 }}>
        <Link to="/dashboard/boards">Go to Boards</Link>
      </Button>
    </Card>
  );
}

