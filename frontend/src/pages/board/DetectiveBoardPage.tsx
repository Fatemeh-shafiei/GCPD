import { useEffect, useMemo, useRef, useState } from "react";
import { useNavigate, useParams } from "react-router";
import {
  Alert,
  Button,
  Card,
  Empty,
  Form,
  Input,
  InputNumber,
  Modal,
  Segmented,
  Select,
  Skeleton,
  Space,
  Tag,
  Typography,
  Grid,
  message,
} from "antd";
import {
  ArrowLeftOutlined,
  ExportOutlined,
  LinkOutlined,
  NodeIndexOutlined,
  PlusOutlined,
  RedoOutlined,
  DeleteOutlined,
} from "@ant-design/icons";
import type { Board, BoardConnection, BoardItem } from "../../types/board";
import { BoardItemType } from "../../types/board";
import {
  createBoardConnection,
  createBoardItem,
  deleteBoardConnection,
  getBoardByCaseId,
  getBoardConnections,
  getBoardItems,
} from "../../lib/api";

const { Title, Text } = Typography;
const { useBreakpoint } = Grid;

const ITEM_WIDTH = 220;
const ITEM_HEIGHT = 112;
const CANVAS_HEIGHT = 900;
const CANVAS_WIDTH = 1400;

type ViewMode = "move" | "connect" | "delete";

interface PositionedItem extends BoardItem {
  x: number;
  y: number;
}

interface DragState {
  itemId: number;
  offsetX: number;
  offsetY: number;
}

interface CreateItemFormValues {
  item_type: (typeof BoardItemType)[keyof typeof BoardItemType];
  title: string;
  description?: string;
  related_evidence?: number;
  related_person?: number;
}

function getTypeColor(itemType: BoardItem["item_type"]): string {
  switch (itemType) {
    case BoardItemType.EVIDENCE:
      return "blue";
    case BoardItemType.PERSON:
      return "purple";
    case BoardItemType.LOCATION:
      return "orange";
    case BoardItemType.OTHER:
      return "cyan";
    default:
      return "default";
  }
}

function getTypeLabel(itemType: BoardItem["item_type"]): string {
  switch (itemType) {
    case BoardItemType.EVIDENCE:
      return "Evidence";
    case BoardItemType.PERSON:
      return "Person";
    case BoardItemType.LOCATION:
      return "Location";
    case BoardItemType.OTHER:
      return "Other";
    default:
      return itemType;
  }
}

function buildAutoLayout(
  items: BoardItem[],
  connections: BoardConnection[],
): Record<number, { x: number; y: number }> {
  if (items.length === 0) return {};

  const adjacency = new Map<number, Set<number>>();
  for (const item of items) adjacency.set(item.id, new Set<number>());

  for (const connection of connections) {
    adjacency.get(connection.from_item)?.add(connection.to_item);
    adjacency.get(connection.to_item)?.add(connection.from_item);
  }

  const sortedItems = [...items].sort((a, b) => a.id - b.id);
  const byId = new Map(sortedItems.map((item) => [item.id, item]));
  const visited = new Set<number>();
  const layers = new Map<number, number>();
  const groups = new Map<number, number[]>();

  const roots = [...sortedItems].sort((a, b) => {
    const degreeA = adjacency.get(a.id)?.size ?? 0;
    const degreeB = adjacency.get(b.id)?.size ?? 0;
    if (degreeA !== degreeB) return degreeB - degreeA;
    return a.id - b.id;
  });

  for (const root of roots) {
    if (visited.has(root.id)) continue;
    const queue: Array<{ id: number; level: number }> = [{ id: root.id, level: 0 }];
    visited.add(root.id);

    while (queue.length > 0) {
      const current = queue.shift();
      if (!current) break;

      layers.set(current.id, current.level);
      const layerItems = groups.get(current.level) ?? [];
      layerItems.push(current.id);
      groups.set(current.level, layerItems);

      const neighbors = [...(adjacency.get(current.id) ?? [])].sort((a, b) => a - b);
      for (const neighbor of neighbors) {
        if (visited.has(neighbor)) continue;
        visited.add(neighbor);
        queue.push({ id: neighbor, level: current.level + 1 });
      }
    }
  }

  const positions: Record<number, { x: number; y: number }> = {};
  const levels = [...groups.keys()].sort((a, b) => a - b);
  const horizontalGap = 260;
  const verticalGap = 150;
  const startX = 80;
  const startY = 80;

  for (const level of levels) {
    const ids = (groups.get(level) ?? []).sort((a, b) => a - b);
    ids.forEach((id, index) => {
      positions[id] = {
        x: startX + level * horizontalGap,
        y: startY + index * verticalGap,
      };
    });
  }

  // Ensure disconnected nodes that somehow missed BFS are still rendered.
  for (const item of sortedItems) {
    if (!positions[item.id]) {
      const fallbackIndex = Object.keys(positions).length;
      positions[item.id] = {
        x: startX + (fallbackIndex % 4) * horizontalGap,
        y: startY + Math.floor(fallbackIndex / 4) * verticalGap,
      };
    }
  }

  // Keep nodes in bounds.
  for (const item of sortedItems) {
    const pos = positions[item.id];
    positions[item.id] = {
      x: Math.max(16, Math.min(pos.x, CANVAS_WIDTH - ITEM_WIDTH - 16)),
      y: Math.max(16, Math.min(pos.y, CANVAS_HEIGHT - ITEM_HEIGHT - 16)),
    };
    byId.get(item.id);
  }

  return positions;
}

export default function DetectiveBoardPage() {
  const { caseId } = useParams<{ caseId: string }>();
  const navigate = useNavigate();
  const screens = useBreakpoint();
  const [form] = Form.useForm<CreateItemFormValues>();
  const boardRef = useRef<HTMLDivElement | null>(null);

  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [board, setBoard] = useState<Board | null>(null);
  const [items, setItems] = useState<BoardItem[]>([]);
  const [connections, setConnections] = useState<BoardConnection[]>([]);
  const [viewMode, setViewMode] = useState<ViewMode>("move");
  const [selectedFromItemId, setSelectedFromItemId] = useState<number | null>(null);
  const [dragState, setDragState] = useState<DragState | null>(null);
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [dragOverrides, setDragOverrides] = useState<Record<number, { x: number; y: number }>>({});

  const autoPositions = useMemo(
    () => buildAutoLayout(items, connections),
    [items, connections],
  );

  const positionedItems = useMemo<PositionedItem[]>(() => {
    return items.map((item) => {
      const override = dragOverrides[item.id];
      const fallback = autoPositions[item.id] ?? { x: 50, y: 50 };
      return {
        ...item,
        x: override?.x ?? fallback.x,
        y: override?.y ?? fallback.y,
      };
    });
  }, [autoPositions, dragOverrides, items]);

  const positionById = useMemo(() => {
    return new Map(positionedItems.map((item) => [item.id, item]));
  }, [positionedItems]);

  useEffect(() => {
    const loadBoardData = async () => {
      if (!caseId) {
        setError("Case id is missing from URL.");
        setLoading(false);
        return;
      }

      setLoading(true);
      setError(null);

      try {
        const resolvedBoard = await getBoardByCaseId(Number(caseId));
        if (!resolvedBoard) {
          setBoard(null);
          setItems([]);
          setConnections([]);
          return;
        }

        setBoard(resolvedBoard);
        setItems(resolvedBoard.items ?? []);
        setConnections(resolvedBoard.connections ?? []);
        setDragOverrides({});
      } catch (err) {
        const messageText =
          err instanceof Error ? err.message : "Failed to load detective board.";
        setError(messageText);
      } finally {
        setLoading(false);
      }
    };

    void loadBoardData();
  }, [caseId]);

  const reloadBoardData = async () => {
    if (!board) return;

    const [nextItems, nextConnections] = await Promise.all([
      getBoardItems(board.id),
      getBoardConnections(board.id),
    ]);
    setItems(nextItems);
    setConnections(nextConnections);
    setSelectedFromItemId(null);
  };

  const onItemClick = async (itemId: number) => {
    if (!board) return;

    if (viewMode === "connect") {
      if (!selectedFromItemId) {
        setSelectedFromItemId(itemId);
        return;
      }

      if (selectedFromItemId === itemId) {
        setSelectedFromItemId(null);
        return;
      }

      try {
        await createBoardConnection(board.id, {
          from_item: selectedFromItemId,
          to_item: itemId,
        });
        message.success("Connection added.");
        await reloadBoardData();
      } catch (err) {
        const messageText =
          err instanceof Error ? err.message : "Failed to create connection.";
        message.error(messageText);
      }
    }
  };

  const onDeleteConnection = async (connectionId: number) => {
    if (!board || viewMode !== "delete") return;
    try {
      await deleteBoardConnection(board.id, connectionId);
      message.success("Connection removed.");
      await reloadBoardData();
    } catch (err) {
      const messageText =
        err instanceof Error ? err.message : "Failed to delete connection.";
      message.error(messageText);
    }
  };

  const onStartDrag = (
    event: React.MouseEvent<HTMLDivElement>,
    item: PositionedItem,
  ) => {
    if (viewMode !== "move") return;
    const container = boardRef.current;
    if (!container) return;
    const rect = container.getBoundingClientRect();
    const pointerX = event.clientX - rect.left;
    const pointerY = event.clientY - rect.top;

    setDragState({
      itemId: item.id,
      offsetX: pointerX - item.x,
      offsetY: pointerY - item.y,
    });
  };

  const onBoardMouseMove = (event: React.MouseEvent<HTMLDivElement>) => {
    if (!dragState || viewMode !== "move") return;
    const container = boardRef.current;
    if (!container) return;
    const rect = container.getBoundingClientRect();
    const pointerX = event.clientX - rect.left;
    const pointerY = event.clientY - rect.top;

    const nextX = Math.max(
      8,
      Math.min(pointerX - dragState.offsetX, CANVAS_WIDTH - ITEM_WIDTH - 8),
    );
    const nextY = Math.max(
      8,
      Math.min(pointerY - dragState.offsetY, CANVAS_HEIGHT - ITEM_HEIGHT - 8),
    );

    setDragOverrides((current) => ({
      ...current,
      [dragState.itemId]: { x: nextX, y: nextY },
    }));
  };

  const onBoardMouseUp = () => {
    setDragState(null);
  };

  const onResetLayout = () => {
    setDragOverrides({});
    message.success("Layout reset.");
  };

  const onCreateItem = async () => {
    if (!board) return;

    try {
      const values = await form.validateFields();
      setSubmitting(true);
      await createBoardItem(board.id, {
        item_type: values.item_type,
        title: values.title,
        description: values.description ?? "",
        related_evidence: values.related_evidence ?? null,
        related_person: values.related_person ?? null,
      });
      message.success("Board item created.");
      form.resetFields();
      setShowCreateModal(false);
      await reloadBoardData();
    } catch (err) {
      if (err instanceof Error) {
        message.error(err.message);
      }
    } finally {
      setSubmitting(false);
    }
  };

  const onExport = async () => {
    const container = boardRef.current;
    if (!container || !board) return;
    try {
      const html2canvas = (await import("html2canvas")).default;
      const canvas = await html2canvas(container, {
        backgroundColor: "#111",
        useCORS: true,
        width: CANVAS_WIDTH,
        height: CANVAS_HEIGHT,
      });
      const imageUrl = canvas.toDataURL("image/png");
      const link = document.createElement("a");
      link.href = imageUrl;
      link.download = `case-${caseId}-board-${board.id}.png`;
      link.click();
      message.success("Board image exported.");
    } catch (err) {
      const messageText = err instanceof Error ? err.message : "Export failed.";
      message.error(messageText);
    }
  };

  const modeLabel = useMemo(() => {
    if (viewMode === "connect" && selectedFromItemId) {
      return "Choose another card to create a connection.";
    }
    if (viewMode === "delete") {
      return "Click any red line to remove it.";
    }
    return "Drag cards to inspect relationships.";
  }, [selectedFromItemId, viewMode]);

  if (loading) {
    return (
      <Card>
        <Space direction="vertical" size={16} style={{ width: "100%" }}>
          <Space>
            <Skeleton.Button active style={{ width: 140 }} />
            <Skeleton.Input active style={{ width: 220 }} />
          </Space>
          <Skeleton active paragraph={{ rows: 4 }} />
        </Space>
      </Card>
    );
  }

  return (
    <Card>
      <Space direction="vertical" size={16} style={{ width: "100%" }}>
        <Space
          direction={screens.md ? "horizontal" : "vertical"}
          style={{ width: "100%", justifyContent: "space-between" }}
        >
          <Space wrap>
            <Button
              icon={<ArrowLeftOutlined />}
              onClick={() => navigate(`/dashboard/cases/${caseId}/evidence`)}
              size={screens.md ? "middle" : "small"}
            >
              Back To Evidence
            </Button>
            <Title level={screens.md ? 4 : 5} style={{ margin: 0 }}>
              {board?.title ?? "Detective Board"}
            </Title>
          </Space>

          {board && (
            <Space wrap>
              <Segmented<ViewMode>
                value={viewMode}
                onChange={(value) => {
                  setViewMode(value);
                  setSelectedFromItemId(null);
                }}
                options={[
                  {
                    label: "Move",
                    value: "move",
                    icon: <NodeIndexOutlined />,
                  },
                  {
                    label: "Connect",
                    value: "connect",
                    icon: <LinkOutlined />,
                  },
                  {
                    label: "Delete Line",
                    value: "delete",
                    icon: <DeleteOutlined />,
                  },
                ]}
              />
              <Button
                icon={<RedoOutlined />}
                onClick={onResetLayout}
                size={screens.md ? "middle" : "small"}
              >
                Reset Layout
              </Button>
              <Button
                icon={<ExportOutlined />}
                onClick={onExport}
                size={screens.md ? "middle" : "small"}
              >
                Export Image
              </Button>
              <Button
                type="primary"
                icon={<PlusOutlined />}
                onClick={() => setShowCreateModal(true)}
                size={screens.md ? "middle" : "small"}
              >
                Add Item
              </Button>
            </Space>
          )}
        </Space>

        {error && (
          <Alert
            type="error"
            showIcon
            message="Could not load detective board"
            description={error}
          />
        )}

        {!board ? (
          <Empty
            description="No detective board found for this case."
            image={Empty.PRESENTED_IMAGE_SIMPLE}
          />
        ) : (
          <>
            <Alert type="info" showIcon message="Board Mode" description={modeLabel} />


            <div
              ref={boardRef}
              style={{
                position: "relative",
                width: "100%",
                minHeight: screens.md ? CANVAS_HEIGHT : 560,
                background:
                  "radial-gradient(circle at 20% 20%, #1f1f1f 0, #121212 40%, #0b0b0b 100%)",
                borderRadius: 8,
                border: "1px solid #2d2d2d",
                overflow: "auto",
                cursor: viewMode === "move" ? "grab" : "default",
              }}
              onMouseMove={onBoardMouseMove}
              onMouseLeave={onBoardMouseUp}
              onMouseUp={onBoardMouseUp}
            >
              <svg
                width={CANVAS_WIDTH}
                height={CANVAS_HEIGHT}
                style={{
                  position: "absolute",
                  inset: 0,
                  // Enable hit-testing only in delete mode so cards remain easy to interact with.
                  pointerEvents: viewMode === "delete" ? "auto" : "none",
                }}
              >
                {connections.map((connection) => {
                  const fromItem = positionById.get(connection.from_item);
                  const toItem = positionById.get(connection.to_item);
                  if (!fromItem || !toItem) return null;

                  const x1 = fromItem.x + ITEM_WIDTH / 2;
                  const y1 = fromItem.y + ITEM_HEIGHT / 2;
                  const x2 = toItem.x + ITEM_WIDTH / 2;
                  const y2 = toItem.y + ITEM_HEIGHT / 2;

                  return (
                    <line
                      key={connection.id}
                      x1={x1}
                      y1={y1}
                      x2={x2}
                      y2={y2}
                      stroke="#d72d2d"
                      strokeWidth={viewMode === "delete" ? 10 : 3}
                      opacity={0.9}
                      style={{
                        pointerEvents: viewMode === "delete" ? "visibleStroke" : "none",
                        cursor: viewMode === "delete" ? "pointer" : "default",
                      }}
                      onClick={(event) => {
                        event.stopPropagation();
                        void onDeleteConnection(connection.id);
                      }}
                    />
                  );
                })}
              </svg>

              <div
                style={{
                  position: "relative",
                  width: CANVAS_WIDTH,
                  height: CANVAS_HEIGHT,
                  pointerEvents: viewMode === "delete" ? "none" : "auto",
                }}
              >
                {positionedItems.map((item) => {
                  const isConnectSelection = selectedFromItemId === item.id;
                  return (
                    <div
                      key={item.id}
                      style={{
                        position: "absolute",
                        left: item.x,
                        top: item.y,
                        width: ITEM_WIDTH,
                        height: ITEM_HEIGHT,
                        padding: 12,
                        borderRadius: 8,
                        backgroundColor: isConnectSelection ? "#173148" : "#1a1a1a",
                        border: isConnectSelection ? "1px solid #359BB7" : "1px solid #2d2d2d",
                        boxShadow: "0 4px 12px rgba(0,0,0,0.25)",
                        userSelect: "none",
                        cursor: viewMode === "move" ? "grab" : "pointer",
                      }}
                      onMouseDown={(event) => onStartDrag(event, item)}
                      onClick={() => {
                        void onItemClick(item.id);
                      }}
                    >
                      <Space
                        size={8}
                        style={{
                          width: "100%",
                          justifyContent: "space-between",
                          alignItems: "start",
                        }}
                      >
                        <Text strong ellipsis style={{ color: "#f5f5f5", maxWidth: 130 }}>
                          {item.title}
                        </Text>
                        <Tag color={getTypeColor(item.item_type)} style={{ marginInlineEnd: 0 }}>
                          {getTypeLabel(item.item_type)}
                        </Tag>
                      </Space>
                      <Text
                        type="secondary"
                        style={{
                          display: "inline-block",
                          marginTop: 8,
                          fontSize: 12,
                          lineHeight: "18px",
                          color: "#c8c8c8",
                        }}
                      >
                        {item.description || "No description"}
                      </Text>
                    </div>
                  );
                })}
              </div>
            </div>
          </>
        )}
      </Space>

      <Modal
        title="Add Board Item"
        open={showCreateModal}
        onCancel={() => setShowCreateModal(false)}
        onOk={() => {
          void onCreateItem();
        }}
        okButtonProps={{ loading: submitting }}
      >
        <Form<CreateItemFormValues>
          form={form}
          layout="vertical"
          initialValues={{
            item_type: BoardItemType.OTHER,
          }}
        >
          <Form.Item
            name="item_type"
            label="Item Type"
            rules={[{ required: true, message: "Please choose an item type." }]}
          >
            <Select
              options={[
                { value: BoardItemType.EVIDENCE, label: "Evidence" },
                { value: BoardItemType.PERSON, label: "Person" },
                { value: BoardItemType.LOCATION, label: "Location" },
                { value: BoardItemType.OTHER, label: "Other" },
              ]}
            />
          </Form.Item>

          <Form.Item
            name="title"
            label="Title"
            rules={[{ required: true, message: "Please enter a title." }]}
          >
            <Input maxLength={200} />
          </Form.Item>

          <Form.Item
            noStyle
            shouldUpdate={(previous, current) => previous.item_type !== current.item_type}
          >
            {({ getFieldValue }) => (
              <Form.Item
                name="description"
                label="Description"
                rules={
                  getFieldValue("item_type") === BoardItemType.OTHER
                    ? [{ required: true, message: "Description is required for Other." }]
                    : []
                }
              >
                <Input.TextArea rows={3} />
              </Form.Item>
            )}
          </Form.Item>

          <Form.Item name="related_evidence" label="Related Evidence Id">
            <InputNumber min={1} style={{ width: "100%" }} />
          </Form.Item>

          <Form.Item name="related_person" label="Related Person Id">
            <InputNumber min={1} style={{ width: "100%" }} />
          </Form.Item>
        </Form>
      </Modal>
    </Card>
  );
}
