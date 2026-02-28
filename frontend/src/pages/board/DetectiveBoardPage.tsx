import { useEffect, useMemo, useRef, useState } from "react";
import { useNavigate, useParams } from "react-router";
import {
  Alert,
  Avatar,
  Button,
  Card,
  Divider,
  Empty,
  Form,
  Input,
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
  deleteBoardItem,
  getBoardByCaseId,
  getBoardConnections,
  getBoardItems,
  getCaseDetail,
  getCaseEvidence,
  getCaseSuspects,
} from "../../lib/api";
import type { Evidence } from "../../types/evidence";
import { EvidenceTypeLabels } from "../../types/evidence";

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

interface CaseRelatedPerson {
  id: number;
  displayName: string;
  username?: string;
  nationalId?: string;
  labels: string[];
}

function formatPersonName(input?: {
  first_name?: string;
  last_name?: string;
  username?: string;
}) {
  if (!input) return "Unknown";
  const first = input.first_name?.trim();
  const last = input.last_name?.trim();
  if (first || last) return [first, last].filter(Boolean).join(" ");
  return input.username ?? "Unknown";
}

function compactText(value: string, max = 90) {
  if (!value) return "";
  return value.length > max ? `${value.slice(0, max)}...` : value;
}

function buildEvidenceSummary(evidence: Evidence): string {
  const details = evidence.details ?? {};
  if (evidence.evidence_type === "vehicle") {
    const vehicle = details as any;
    const bits = [vehicle.number, vehicle.model, vehicle.color].filter(Boolean);
    return bits.length > 0 ? bits.join(" | ") : compactText(evidence.description || "Vehicle evidence");
  }

  if (evidence.evidence_type === "biological") {
    const bio = details as any;
    const bits = [bio.sample_type, bio.dna_result].filter(Boolean);
    return bits.length > 0 ? bits.join(" | ") : compactText(evidence.description || "Biological evidence");
  }

  if (evidence.evidence_type === "testimony") {
    const testimony = details as any;
    return compactText(testimony.transcript || evidence.description || "Witness testimony");
  }

  if (evidence.evidence_type === "identification") {
    const identification = details as any;
    const owner = identification.owner ? `Owner #${identification.owner}` : null;
    const doc = identification.document_type || null;
    const bits = [doc, owner].filter(Boolean);
    return bits.length > 0
      ? bits.join(" | ")
      : compactText(evidence.description || "Identification evidence");
  }

  return compactText(evidence.description || "Evidence item");
}

function parseNumericUserId(value: unknown): number | null {
  if (typeof value === "number" && Number.isFinite(value)) return value;
  if (typeof value === "string" && value.trim() !== "") {
    const parsed = Number(value);
    return Number.isFinite(parsed) ? parsed : null;
  }
  return null;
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
  const [caseEvidence, setCaseEvidence] = useState<Evidence[]>([]);
  const [relatedPeople, setRelatedPeople] = useState<CaseRelatedPerson[]>([]);
  const [viewMode, setViewMode] = useState<ViewMode>("move");
  const [selectedFromItemId, setSelectedFromItemId] = useState<number | null>(null);
  const [dragState, setDragState] = useState<DragState | null>(null);
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [dragOverrides, setDragOverrides] = useState<Record<number, { x: number; y: number }>>({});
  const [quickAddKey, setQuickAddKey] = useState<string | null>(null);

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

  const evidenceById = useMemo(() => {
    return new Map(caseEvidence.map((evidence) => [evidence.id, evidence]));
  }, [caseEvidence]);

  const peopleById = useMemo(() => {
    return new Map(relatedPeople.map((person) => [person.id, person]));
  }, [relatedPeople]);

  const evidenceOptions = useMemo(
    () =>
      caseEvidence.map((evidence) => ({
        value: evidence.id,
        label: `#${evidence.id} • ${evidence.title}`,
      })),
    [caseEvidence],
  );

  const peopleOptions = useMemo(
    () =>
      relatedPeople.map((person) => ({
        value: person.id,
        label: `${person.displayName} (${person.labels.join(", ")})`,
      })),
    [relatedPeople],
  );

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
        const numericCaseId = Number(caseId);
        const [resolvedBoard, caseDetail, evidence, suspects] = await Promise.all([
          getBoardByCaseId(numericCaseId),
          getCaseDetail(numericCaseId),
          getCaseEvidence(numericCaseId),
          getCaseSuspects(numericCaseId).catch(() => []),
        ]);

        setCaseEvidence(evidence);

        const peopleMap = new Map<number, CaseRelatedPerson>();
        const userDirectory = new Map<number, any>();
        const officerIds = new Set<number>();

        const registerKnownUser = (rawUser: any) => {
          if (!rawUser?.id) return;
          userDirectory.set(rawUser.id, rawUser);
        };

        const registerOfficer = (rawUser: any) => {
          if (!rawUser?.id) return;
          officerIds.add(rawUser.id);
          userDirectory.set(rawUser.id, rawUser);
        };

        registerOfficer(caseDetail.detective);
        registerOfficer(caseDetail.sergeant);
        registerOfficer(caseDetail.captain);
        registerOfficer(caseDetail.police_officer);
        registerOfficer(caseDetail.patrol_officer);
        registerOfficer(caseDetail.reporting_officer);
        (caseDetail.complainants ?? []).forEach(registerKnownUser);

        const upsertPerson = (userId: number, label: string) => {
          if (officerIds.has(userId)) return;

          const rawUser = userDirectory.get(userId);
          const existing = peopleMap.get(userId);
          const displayName = rawUser
            ? formatPersonName(rawUser)
            : `User #${userId}`;

          if (existing) {
            if (!existing.labels.includes(label)) {
              existing.labels.push(label);
            }
            peopleMap.set(userId, existing);
            return;
          }

          peopleMap.set(userId, {
            id: userId,
            displayName,
            username: rawUser?.username,
            nationalId: rawUser?.national_id,
            labels: [label],
          });
        };

        (suspects ?? []).forEach((suspect: any) => {
          if (!suspect?.user?.id) return;
          userDirectory.set(suspect.user.id, suspect.user);
          upsertPerson(suspect.user.id, `Suspect: ${suspect.status ?? "unknown"}`);
        });

        for (const evidenceItem of evidence) {
          const details = (evidenceItem.details ?? {}) as Record<string, unknown>;
          const evidenceLinkedPeople = [
            { id: parseNumericUserId(details.witness), label: `Witness (Evidence #${evidenceItem.id})` },
            { id: parseNumericUserId(details.owner), label: `Owner (Evidence #${evidenceItem.id})` },
            { id: parseNumericUserId(details.database_match), label: `Database Match (Evidence #${evidenceItem.id})` },
            { id: parseNumericUserId(details.coroner), label: `Coroner Review (Evidence #${evidenceItem.id})` },
          ];

          for (const personRef of evidenceLinkedPeople) {
            if (!personRef.id) continue;
            upsertPerson(personRef.id, personRef.label);
          }
        }

        setRelatedPeople(
          Array.from(peopleMap.values()).sort((a, b) =>
            a.displayName.localeCompare(b.displayName),
          ),
        );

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

  const onDeleteItem = (item: BoardItem) => {
    if (!board) return;

    Modal.confirm({
      title: "Delete board item?",
      content: `This will remove "${item.title}" and all its connections.`,
      okText: "Delete",
      okButtonProps: { danger: true },
      cancelText: "Cancel",
      onOk: async () => {
        try {
          await deleteBoardItem(board.id, item.id);
          message.success("Board item deleted.");
          await reloadBoardData();
        } catch (err) {
          const messageText =
            err instanceof Error ? err.message : "Failed to delete board item.";
          message.error(messageText);
        }
      },
    });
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

  const onQuickAddEvidence = async (evidence: Evidence) => {
    if (!board) return;

    if (
      items.some(
        (item) =>
          item.item_type === BoardItemType.EVIDENCE &&
          item.related_evidence === evidence.id,
      )
    ) {
      message.info("This evidence is already on the board.");
      return;
    }

    const key = `evidence-${evidence.id}`;
    setQuickAddKey(key);
    try {
      await createBoardItem(board.id, {
        item_type: BoardItemType.EVIDENCE,
        title: evidence.title,
        description: buildEvidenceSummary(evidence),
        related_evidence: evidence.id,
      });
      message.success(`Evidence #${evidence.id} added to board.`);
      await reloadBoardData();
    } catch (err) {
      const messageText =
        err instanceof Error ? err.message : "Failed to add evidence to board.";
      message.error(messageText);
    } finally {
      setQuickAddKey(null);
    }
  };

  const onQuickAddPerson = async (person: CaseRelatedPerson) => {
    if (!board) return;

    if (
      items.some(
        (item) =>
          item.item_type === BoardItemType.PERSON &&
          item.related_person === person.id,
      )
    ) {
      message.info("This person is already on the board.");
      return;
    }

    const key = `person-${person.id}`;
    setQuickAddKey(key);
    try {
      await createBoardItem(board.id, {
        item_type: BoardItemType.PERSON,
        title: person.displayName,
        description: person.labels.join(" | "),
        related_person: person.id,
      });
      message.success(`${person.displayName} added to board.`);
      await reloadBoardData();
    } catch (err) {
      const messageText =
        err instanceof Error ? err.message : "Failed to add person to board.";
      message.error(messageText);
    } finally {
      setQuickAddKey(null);
    }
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
  const isMobile = !screens.md;
  const shouldStackHeaderActions = !screens.lg;
  const carouselCardWidth = screens.sm ? 280 : 236;
  const viewModeOptions = useMemo(
    () => [
      {
        label: "Move",
        value: "move" as const,
        icon: <NodeIndexOutlined />,
      },
      {
        label: "Connect",
        value: "connect" as const,
        icon: <LinkOutlined />,
      },
      {
        label: isMobile ? "Delete" : "Delete Line",
        value: "delete" as const,
        icon: <DeleteOutlined />,
      },
    ],
    [isMobile],
  );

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
        <div
          style={{
            width: "100%",
            display: "flex",
            flexDirection: isMobile ? "column" : "row",
            justifyContent: "space-between",
            alignItems: isMobile ? "stretch" : "flex-start",
            gap: 12,
          }}
        >
          <Space
            wrap
            size={[8, 8]}
            style={{
              flex: "1 1 420px",
              minWidth: 0,
            }}
          >
            <Button
              icon={<ArrowLeftOutlined />}
              onClick={() => navigate(`/dashboard/cases/${caseId}/evidence`)}
              size={screens.md ? "middle" : "small"}
              style={{ whiteSpace: "nowrap" }}
            >
              {isMobile ? "Back" : "Back To Evidence"}
            </Button>
            <Title
              level={screens.md ? 4 : 5}
              style={{
                margin: 0,
                minWidth: 0,
                overflowWrap: "anywhere",
              }}
            >
              {board?.title ?? "Detective Board"}
            </Title>
          </Space>

          {board && (
            <div
              style={{
                flex: shouldStackHeaderActions ? "1 1 100%" : "0 1 auto",
                minWidth: isMobile ? 0 : 320,
                width: isMobile ? "100%" : "auto",
                display: "flex",
                flexDirection: "column",
                alignItems: isMobile ? "stretch" : "flex-end",
                gap: 8,
              }}
            >
              <Segmented<ViewMode>
                value={viewMode}
                onChange={(value) => {
                  setViewMode(value);
                  setSelectedFromItemId(null);
                }}
                options={viewModeOptions}
                block={isMobile}
                size={isMobile ? "small" : "middle"}
              />
              <Space
                wrap
                size={[8, 8]}
                style={{
                  justifyContent: isMobile ? "flex-start" : "flex-end",
                }}
              >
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
            </div>
          )}
        </div>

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

            <Card
              size="small"
              title="Case Evidence Carousel"
              extra={<Text type="secondary">{caseEvidence.length} item(s)</Text>}
            >
              {caseEvidence.length === 0 ? (
                <Empty
                  image={Empty.PRESENTED_IMAGE_SIMPLE}
                  description="No evidence is registered for this case yet."
                />
              ) : (
                <div
                  style={{
                    display: "flex",
                    gap: 12,
                    overflowX: "auto",
                    paddingBottom: 8,
                  }}
                >
                  {caseEvidence.map((evidence) => (
                    <Card
                      key={evidence.id}
                      size="small"
                      style={{
                        minWidth: carouselCardWidth,
                        maxWidth: carouselCardWidth,
                        flex: "0 0 auto",
                      }}
                      title={
                        <Space size={8}>
                          <Tag color="blue">{EvidenceTypeLabels[evidence.evidence_type]}</Tag>
                          <Text type="secondary">#{evidence.id}</Text>
                        </Space>
                      }
                    >
                      <Space direction="vertical" size={6} style={{ width: "100%" }}>
                        <Text strong>{evidence.title}</Text>
                        <Text type="secondary">{buildEvidenceSummary(evidence)}</Text>
                        <Text type="secondary" style={{ fontSize: 12 }}>
                          Recorded by user #{evidence.recorded_by}
                        </Text>
                        <Text type="secondary" style={{ fontSize: 12 }}>
                          {new Date(evidence.created_at).toLocaleString()}
                        </Text>
                        <Button
                          type="primary"
                          size="small"
                          loading={quickAddKey === `evidence-${evidence.id}`}
                          onClick={() => {
                            void onQuickAddEvidence(evidence);
                          }}
                        >
                          Add Evidence To Board
                        </Button>
                      </Space>
                    </Card>
                  ))}
                </div>
              )}
            </Card>

            <Card
              size="small"
              title="Suspects & Evidence-Linked People"
              extra={<Text type="secondary">{relatedPeople.length} person(s)</Text>}
            >
              {relatedPeople.length === 0 ? (
                <Empty
                  image={Empty.PRESENTED_IMAGE_SIMPLE}
                  description="No suspects or evidence-linked people found for this case."
                />
              ) : (
                <div
                  style={{
                    display: "flex",
                    gap: 12,
                    overflowX: "auto",
                    paddingBottom: 8,
                  }}
                >
                  {relatedPeople.map((person) => (
                    <Card
                      key={person.id}
                      size="small"
                      style={{
                        minWidth: carouselCardWidth,
                        maxWidth: carouselCardWidth,
                        flex: "0 0 auto",
                      }}
                    >
                      <Space align="start" style={{ width: "100%" }}>
                        <Avatar>{person.displayName.charAt(0).toUpperCase()}</Avatar>
                        <Space direction="vertical" size={2} style={{ width: "100%" }}>
                          <Text strong>{person.displayName}</Text>
                          {person.username && (
                            <Text type="secondary" style={{ fontSize: 12 }}>
                              @{person.username}
                            </Text>
                          )}
                          <Text type="secondary" style={{ fontSize: 12 }}>
                            User #{person.id}
                          </Text>
                        </Space>
                      </Space>
                      <Divider style={{ margin: "10px 0" }} />
                      <Space wrap size={[6, 6]}>
                        {person.labels.map((label) => (
                          <Tag key={`${person.id}-${label}`}>{label}</Tag>
                        ))}
                      </Space>
                      <div style={{ marginTop: 10 }}>
                        <Button
                          type="primary"
                          size="small"
                          loading={quickAddKey === `person-${person.id}`}
                          onClick={() => {
                            void onQuickAddPerson(person);
                          }}
                        >
                          Add Person To Board
                        </Button>
                      </div>
                    </Card>
                  ))}
                </div>
              )}
            </Card>

            <div
              ref={boardRef}
              style={{
                position: "relative",
                width: "100%",
                minHeight: screens.lg ? CANVAS_HEIGHT : screens.md ? 680 : 520,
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
                        <Space size={6}>
                          <Tag color={getTypeColor(item.item_type)} style={{ marginInlineEnd: 0 }}>
                            {getTypeLabel(item.item_type)}
                          </Tag>
                          <Button
                            type="text"
                            danger
                            size="small"
                            icon={<DeleteOutlined />}
                            style={{ paddingInline: 4, color: "#ff7875" }}
                            onClick={(event) => {
                              event.stopPropagation();
                              onDeleteItem(item);
                            }}
                          />
                        </Space>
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
                      {item.item_type === BoardItemType.EVIDENCE && item.related_evidence && (
                        <Text
                          style={{
                            display: "inline-block",
                            marginTop: 6,
                            fontSize: 11,
                            color: "#8ecae6",
                          }}
                        >
                          Linked: #{item.related_evidence}{" "}
                          {evidenceById.get(item.related_evidence)?.title ?? "Evidence"}
                        </Text>
                      )}
                      {item.item_type === BoardItemType.PERSON && item.related_person && (
                        <Text
                          style={{
                            display: "inline-block",
                            marginTop: 6,
                            fontSize: 11,
                            color: "#b8c0cc",
                          }}
                        >
                          Linked Person: {peopleById.get(item.related_person)?.displayName ?? "Person"} (
                          #{item.related_person})
                        </Text>
                      )}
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

          <Form.Item
            noStyle
            shouldUpdate={(prev, next) =>
              prev.item_type !== next.item_type ||
              prev.related_evidence !== next.related_evidence ||
              prev.related_person !== next.related_person
            }
          >
            {({ getFieldValue }) => {
              const selectedType = getFieldValue("item_type");

              if (selectedType === BoardItemType.EVIDENCE) {
                return (
                  <Form.Item
                    name="related_evidence"
                    label="Related Evidence"
                    rules={[
                      { required: true, message: "Please select evidence from this case." },
                    ]}
                  >
                    <Select
                      showSearch
                      optionFilterProp="label"
                      options={evidenceOptions}
                      placeholder="Choose evidence from this case"
                      onChange={(value) => {
                        const selected = evidenceById.get(value);
                        if (!selected) return;
                        if (!form.getFieldValue("title")) {
                          form.setFieldValue("title", selected.title);
                        }
                        if (!form.getFieldValue("description")) {
                          form.setFieldValue("description", buildEvidenceSummary(selected));
                        }
                      }}
                    />
                  </Form.Item>
                );
              }

              if (selectedType === BoardItemType.PERSON) {
                return (
                  <Form.Item
                    name="related_person"
                    label="Related Person"
                    rules={[
                      { required: true, message: "Please select a related person." },
                    ]}
                  >
                    <Select
                      showSearch
                      optionFilterProp="label"
                      options={peopleOptions}
                      placeholder="Choose person related to this case"
                      onChange={(value) => {
                        const selected = peopleById.get(value);
                        if (!selected) return;
                        if (!form.getFieldValue("title")) {
                          form.setFieldValue("title", selected.displayName);
                        }
                        if (!form.getFieldValue("description")) {
                          form.setFieldValue("description", selected.labels.join(" | "));
                        }
                      }}
                    />
                  </Form.Item>
                );
              }

              return null;
            }}
          </Form.Item>
        </Form>
      </Modal>
    </Card>
  );
}
