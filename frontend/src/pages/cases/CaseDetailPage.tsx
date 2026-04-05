import { useEffect, useMemo, useState } from "react";
import { useNavigate, useParams } from "react-router";
import {
  Alert,
  Button,
  Card,
  Descriptions,
  Divider,
  Empty,
  Grid,
  Input,
  List,
  Modal,
  Skeleton,
  Space,
  Tag,
  Typography,
  message,
} from "antd";
import { ArrowLeftOutlined, FileSearchOutlined } from "@ant-design/icons";
import dayjs from "dayjs";
import {
  arrestSuspect,
  createCaseSuspect,
  getCaseDetail,
  getCaseSuspects,
  updateCaseAssignments,
  updateCaseStatus,
  updateCaseVisibility,
  type CaseDetail,
  type CasePublicUser,
} from "../../lib/api";
import { canReviewEvidence, UserRole } from "../../types/roles";
import { getCaseStatusColor, getCaseStatusLabel } from "../../types/cases";
import { useAuth } from "../../store/authStore";

const { Title, Text, Paragraph } = Typography;
const { useBreakpoint } = Grid;

function fullName(user?: CasePublicUser | null): string {
  if (!user) return "Not assigned";
  const first = user.first_name?.trim();
  const last = user.last_name?.trim();
  const joined = [first, last].filter(Boolean).join(" ").trim();
  return joined || user.username || "Unknown";
}

function formatDate(value?: string | null): string {
  if (!value) return "-";
  return dayjs(value).format("YYYY-MM-DD HH:mm");
}

function isArrestableStatus(status?: string | null): boolean {
  const normalized = (status ?? "").toLowerCase();
  return normalized === "wanted" || normalized === "intense_wanted";
}

function getSuspectName(suspect: Record<string, any>): string {
  const user = suspect.user ?? suspect.user_details;
  if (user) return fullName(user);

  const first = suspect.first_name?.trim();
  const last = suspect.last_name?.trim();
  const joined = [first, last].filter(Boolean).join(" ").trim();
  if (joined) return joined;

  return suspect.title ?? `Suspect #${suspect.id ?? "?"}`;
}

type AssignmentField =
  | "captain_id"
  | "detective_id"
  | "sergeant_id"
  | "police_officer_id"
  | "patrol_officer_id";

const ASSIGNMENT_LABELS: Record<AssignmentField, string> = {
  captain_id: "Captain",
  detective_id: "Detective",
  sergeant_id: "Sergeant",
  police_officer_id: "Police Officer",
  patrol_officer_id: "Patrol Officer",
};

export default function CaseDetailPage() {
  const { caseId } = useParams<{ caseId: string }>();
  const navigate = useNavigate();
  const screens = useBreakpoint();
  const { user } = useAuth();

  const [data, setData] = useState<CaseDetail | null>(null);
  const [caseSuspects, setCaseSuspects] = useState<Record<string, any>[] | null>(
    null,
  );
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [actionLoading, setActionLoading] = useState(false);
  const [rejectModalOpen, setRejectModalOpen] = useState(false);
  const [rejectReason, setRejectReason] = useState("");
  const [assignmentModalOpen, setAssignmentModalOpen] = useState(false);
  const [assignmentField, setAssignmentField] = useState<AssignmentField | null>(
    null,
  );
  const [assignmentUserId, setAssignmentUserId] = useState("");
  const [arrestModalOpen, setArrestModalOpen] = useState(false);
  const [arrestTarget, setArrestTarget] = useState<Record<string, any> | null>(
    null,
  );
  const [arrestNotes, setArrestNotes] = useState("");
  const [addSuspectModalOpen, setAddSuspectModalOpen] = useState(false);
  const [addSuspectUserId, setAddSuspectUserId] = useState("");
  const [addSuspectCrimeLevel, setAddSuspectCrimeLevel] = useState("2");
  const [addSuspectNotes, setAddSuspectNotes] = useState("");

  const parsedCaseId = Number(caseId);

  const loadData = async () => {
    if (!parsedCaseId || Number.isNaN(parsedCaseId)) {
      setError("Invalid case id.");
      setCaseSuspects(null);
      setLoading(false);
      return;
    }

    setLoading(true);
    setError(null);
    try {
      const caseData = await getCaseDetail(parsedCaseId);
      setData(caseData);
      try {
        const suspectsData = await getCaseSuspects(parsedCaseId);
        setCaseSuspects(suspectsData);
      } catch {
        setCaseSuspects(
          Array.isArray((caseData as any)?.suspects)
            ? ((caseData as any).suspects as Record<string, any>[])
            : null,
        );
      }
    } catch (err) {
      const msg =
        err instanceof Error ? err.message : "Failed to load case details.";
      setError(msg);
      setCaseSuspects(null);
      console.error("[CaseDetailPage] loadData failed", {
        caseId: parsedCaseId,
        message: msg,
        userId: user?.id,
        role: user?.main_role,
      });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadData();
  }, [parsedCaseId]);

  const assignedPeople = useMemo(() => {
    if (!data) return [];

    return [
      { role: "Detective", value: data.detective_name ?? fullName(data.detective) },
      { role: "Sergeant", value: data.sergeant_name ?? fullName(data.sergeant) },
      { role: "Captain", value: data.captain_name ?? fullName(data.captain) },
      { role: "Police Officer", value: fullName(data.police_officer) },
      { role: "Patrol Officer", value: fullName(data.patrol_officer) },
      { role: "Reporting Officer", value: fullName(data.reporting_officer) },
    ].filter((entry) => entry.value !== "Not assigned");
  }, [data]);

  const suspects = useMemo(() => {
    if (Array.isArray(caseSuspects)) return caseSuspects;
    return Array.isArray(data?.suspects) ? data.suspects : [];
  }, [caseSuspects, data]);
  const complainants = Array.isArray(data?.complainants) ? data.complainants : [];

  const isAssignedDetective =
    !!data && !!user && data.detective?.id === user.id;
  const isAssignedSergeant =
    !!data && !!user && data.sergeant?.id === user.id;
  const isAssignedCaptain =
    !!data && !!user && data.captain?.id === user.id;

  const normalizedRole = (user?.main_role ?? "")
    .toString()
    .trim()
    .toLowerCase();
  const isChief =
    normalizedRole === UserRole.CHIEF.toLowerCase() ||
    normalizedRole.includes("chief");
  const isCaptain =
    normalizedRole === UserRole.CAPTAIN.toLowerCase() ||
    normalizedRole.includes("captain");
  const isDetective =
    normalizedRole === UserRole.DETECTIVE.toLowerCase() ||
    normalizedRole.includes("detective");
  const isSergeant =
    normalizedRole === UserRole.SERGEANT.toLowerCase();
  const isPoliceOfficer =
    normalizedRole === UserRole.POLICE_OFFICER.toLowerCase() ||
    normalizedRole.includes("police officer");
  const isPatrolOfficer =
    normalizedRole === UserRole.PATROL_OFFICER.toLowerCase() ||
    normalizedRole.includes("patrol officer");
  const isAssignedPoliceOfficer =
    !!data && !!user && data.police_officer?.id === user.id;
  const isAssignedPatrolOfficer =
    !!data && !!user && data.patrol_officer?.id === user.id;
  const isRelatedOfficer =
    isAssignedDetective ||
    isAssignedSergeant ||
    isAssignedCaptain ||
    isAssignedPoliceOfficer ||
    isAssignedPatrolOfficer;
  const canViewSuspectsSection = isRelatedOfficer || isChief;
  const canArrestAsAssignedOfficer =
    (isPoliceOfficer && isAssignedPoliceOfficer) ||
    (isPatrolOfficer && isAssignedPatrolOfficer);

  const canSubmitToSergeant =
    isDetective &&
    isAssignedDetective &&
    data?.status === "investigation_by_detective";
  const canAddSuspect = canSubmitToSergeant;

  const canSergeantStartInterrogation =
    isSergeant &&
    isAssignedSergeant &&
    data?.status === "suspect_assigned";

  const canToggleVisibility = isCaptain || isChief;

  const canUpdateCaptainInStatus =
    !!data &&
    !["closed", "pre_trial_preparation", "trial_held"].includes(data.status);

  const isUnderCaptainReview = data?.status === "under_captain_review";

  const canAssignCaptain = isChief && canUpdateCaptainInStatus && !isUnderCaptainReview;
  

  const canAssignDetective =
    (isChief || (isCaptain && isAssignedCaptain)) && isUnderCaptainReview;

  const canAssignSergeant =
    isUnderCaptainReview &&
    (isChief || (isCaptain && isAssignedCaptain));

  const canAssignPoliceOfficer =
    isDetective &&
    isAssignedDetective &&
    data?.status === "investigation_by_detective";

  const canAssignPatrolOfficer =
    isDetective &&
    isAssignedDetective &&
    data?.status === "investigation_by_detective";

  const canAccessCaseEvidence = canReviewEvidence(user?.main_role);
  const canArrestSuspect = (suspect: Record<string, any>) =>
    canArrestAsAssignedOfficer && isArrestableStatus(suspect?.status);

  useEffect(() => {
    if (!user || !data) {
      console.log("[CaseDetailPage] action-visibility skipped", {
        hasUser: !!user,
        hasData: !!data,
        caseId: parsedCaseId,
        loading,
        error,
        role: user?.main_role,
      });
      return;
    }
    console.log(
      `[CaseDetailPage] isChief=${isChief} canAssignDetective=${canAssignDetective}`,
      {
        role: user.main_role,
        caseStatus: data.status,
        isAssignedCaptain,
        isUnderCaptainReview,
      },
    );
    console.log("[CaseDetailPage] action-visibility", {
      userId: user.id,
      username: user.username,
      role: user.main_role,
      normalizedRole,
      caseId: data.id,
      caseStatus: data.status,
      isAssignedCaptain,
      isAssignedDetective,
      isAssignedSergeant,
      checks: {
        isChief,
        isCaptain,
        isDetective,
        isSergeant,
        isPoliceOfficer,
        isPatrolOfficer,
        isAssignedPoliceOfficer,
        isAssignedPatrolOfficer,
        isRelatedOfficer,
        canViewSuspectsSection,
        canArrestAsAssignedOfficer,
        isUnderCaptainReview,
        canUpdateCaptainInStatus,
      },
      actions: {
        canAssignCaptain,
        canAssignDetective,
        canAssignSergeant,
        canAssignPoliceOfficer,
        canAssignPatrolOfficer,
        canToggleVisibility,
        canAddSuspect,
        canSubmitToSergeant,
        canSergeantStartInterrogation,
        canAccessCaseEvidence,
      },
    });
  }, [
    user,
    data,
    parsedCaseId,
    loading,
    error,
    normalizedRole,
    isAssignedCaptain,
    isAssignedDetective,
    isAssignedSergeant,
    isChief,
    isCaptain,
    isDetective,
    isSergeant,
    isPoliceOfficer,
    isPatrolOfficer,
    isAssignedPoliceOfficer,
    isAssignedPatrolOfficer,
    isRelatedOfficer,
    canViewSuspectsSection,
    canArrestAsAssignedOfficer,
    isUnderCaptainReview,
    canUpdateCaptainInStatus,
    canAssignCaptain,
    canAssignDetective,
    canAssignSergeant,
    canAssignPoliceOfficer,
    canAssignPatrolOfficer,
    canToggleVisibility,
    canAddSuspect,
    canSubmitToSergeant,
    canSergeantStartInterrogation,
    canAccessCaseEvidence,
  ]);

  const handleStatusAction = async (
    nextStatus: string,
    rejectionReason?: string,
  ) => {
    if (!data) return;
    setActionLoading(true);
    try {
      await updateCaseStatus(data.id, {
        status: nextStatus,
        rejection_reason: rejectionReason,
      });
      message.success("Case status updated.");
      await loadData();
    } catch (err) {
      const msg =
        err instanceof Error ? err.message : "Failed to update case status.";
      message.error(msg);
    } finally {
      setActionLoading(false);
    }
  };

  const handleToggleVisibility = async () => {
    if (!data) return;
    setActionLoading(true);
    try {
      const nextVisibility = !data.is_public;
      await updateCaseVisibility(data.id, nextVisibility);
      message.success(
        `Case is now ${nextVisibility ? "public" : "private"}.`,
      );
      await loadData();
    } catch (err) {
      const msg =
        err instanceof Error ? err.message : "Failed to change case visibility.";
      message.error(msg);
    } finally {
      setActionLoading(false);
    }
  };

  const openAssignmentModal = (field: AssignmentField) => {
    setAssignmentField(field);
    setAssignmentUserId("");
    setAssignmentModalOpen(true);
  };

  const handleAssignmentSubmit = async () => {
    if (!data || !assignmentField) return;
    const parsedUserId = Number(assignmentUserId);
    if (!parsedUserId || Number.isNaN(parsedUserId)) {
      message.error("Please enter a valid numeric user ID.");
      return;
    }

    setActionLoading(true);
    try {
      await updateCaseAssignments(data.id, {
        [assignmentField]: parsedUserId,
      });
      message.success(`${ASSIGNMENT_LABELS[assignmentField]} assignment updated.`);
      setAssignmentModalOpen(false);
      setAssignmentUserId("");
      setAssignmentField(null);
      await loadData();
    } catch (err) {
      const msg =
        err instanceof Error ? err.message : "Failed to update assignment.";
      message.error(msg);
    } finally {
      setActionLoading(false);
    }
  };

  const openArrestModal = (suspect: Record<string, any>) => {
    setArrestTarget(suspect);
    setArrestNotes("");
    setArrestModalOpen(true);
  };

  const handleArrestSubmit = async () => {
    if (!arrestTarget?.id) return;
    setActionLoading(true);
    try {
      const notes = arrestNotes.trim();
      await arrestSuspect(Number(arrestTarget.id), notes ? { notes } : {});
      message.success(`Suspect ${getSuspectName(arrestTarget)} arrested.`);
      setArrestModalOpen(false);
      setArrestTarget(null);
      setArrestNotes("");
      await loadData();
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Failed to arrest suspect.";
      message.error(msg);
    } finally {
      setActionLoading(false);
    }
  };

  const openAddSuspectModal = () => {
    setAddSuspectUserId("");
    setAddSuspectCrimeLevel("2");
    setAddSuspectNotes("");
    setAddSuspectModalOpen(true);
  };

  const handleAddSuspectSubmit = async () => {
    if (!data) return;
    const userId = Number(addSuspectUserId);
    const crimeLevel = Number(addSuspectCrimeLevel);
    if (!userId || Number.isNaN(userId)) {
      message.error("Please enter a valid suspect user ID.");
      return;
    }
    if (
      !crimeLevel ||
      Number.isNaN(crimeLevel) ||
      crimeLevel < 1 ||
      crimeLevel > 4
    ) {
      message.error("Crime level must be between 1 and 4.");
      return;
    }

    setActionLoading(true);
    try {
      await createCaseSuspect(data.id, {
        user_id: userId,
        crime_level: crimeLevel,
        notes: addSuspectNotes.trim() || undefined,
      });
      message.success("Suspect added to case.");
      setAddSuspectModalOpen(false);
      setAddSuspectUserId("");
      setAddSuspectCrimeLevel("2");
      setAddSuspectNotes("");
      await loadData();
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Failed to add suspect.";
      message.error(msg);
    } finally {
      setActionLoading(false);
    }
  };

  if (loading) {
    return (
      <Card>
        <Space direction="vertical" size={16} style={{ width: "100%" }}>
          <Skeleton active title={{ width: 260 }} paragraph={{ rows: 2 }} />
          <Skeleton active paragraph={{ rows: 8 }} />
        </Space>
      </Card>
    );
  }

  if (error || !data) {
    return (
      <Card>
        <Alert
          type="error"
          message="Error Loading Case"
          description={error || "Case not found."}
          showIcon
          action={
            <Button onClick={() => navigate("/dashboard/cases")}>Back to Cases</Button>
          }
        />
      </Card>
    );
  }

  return (
    <Card
      title={
        <Space wrap>
          <FileSearchOutlined />
          <Title level={screens.md ? 4 : 5} style={{ margin: 0 }}>
            Case #{data.id}
          </Title>
        </Space>
      }
      extra={
        <Space wrap>
          <Button
            icon={<ArrowLeftOutlined />}
            size={screens.md ? "middle" : "small"}
            onClick={() => navigate("/dashboard/cases")}
          >
            Back
          </Button>
          {canAccessCaseEvidence && (
            <Button
              type="primary"
              size={screens.md ? "middle" : "small"}
              onClick={() => navigate(`/dashboard/cases/${data.id}/evidence`)}
            >
              Case Evidence
            </Button>
          )}
          <Button
            size={screens.md ? "middle" : "small"}
            onClick={() => navigate(`/dashboard/cases/${data.id}/report`)}
          >
            Report
          </Button>
        </Space>
      }
    >
      <Descriptions
        bordered
        column={{ xxl: 2, xl: 2, lg: 2, md: 2, sm: 1, xs: 1 }}
        size="middle"
      >
        <Descriptions.Item label="Title">
          <Text strong>{data.title || "Untitled"}</Text>
        </Descriptions.Item>
        <Descriptions.Item label="Case Type">
          {data.case_type || "Unknown"}
        </Descriptions.Item>
        <Descriptions.Item label="Status">
          <Tag color={getCaseStatusColor(data.status)}>{getCaseStatusLabel(data.status)}</Tag>
        </Descriptions.Item>
        <Descriptions.Item label="Visibility">
          <Tag color={data.is_public ? "green" : "default"}>
            {data.is_public ? "Public" : "Private"}
          </Tag>
        </Descriptions.Item>
        <Descriptions.Item label="Location">{data.location || "-"}</Descriptions.Item>
        <Descriptions.Item label="Occurred At">{formatDate(data.occurred_at)}</Descriptions.Item>
        <Descriptions.Item label="Created At">{formatDate(data.created_at)}</Descriptions.Item>
        <Descriptions.Item label="Updated At">{formatDate(data.updated_at)}</Descriptions.Item>
        <Descriptions.Item label="Complainants Count">
          {data.complainants_count ?? complainants.length}
        </Descriptions.Item>
        <Descriptions.Item label="Suspects Count">
          {data.suspects_count ?? suspects.length}
        </Descriptions.Item>
        <Descriptions.Item label="Description" span={2}>
          <Paragraph style={{ whiteSpace: "pre-wrap", marginBottom: 0 }}>
            {data.description || "No description available."}
          </Paragraph>
        </Descriptions.Item>
      </Descriptions>

      {(canSubmitToSergeant ||
        canAddSuspect ||
        canSergeantStartInterrogation ||
        canToggleVisibility ||
        canAssignCaptain ||
        canAssignDetective ||
        canAssignSergeant ||
        canAssignPoliceOfficer ||
        canAssignPatrolOfficer) && (
        <>
          <Divider>Case Actions</Divider>
          <Space wrap>
            {canAddSuspect && (
              <Button
                loading={actionLoading}
                onClick={openAddSuspectModal}
              >
                Add Suspect
              </Button>
            )}

            {canSubmitToSergeant && (
              <Button
                type="primary"
                loading={actionLoading}
                onClick={() => handleStatusAction("suspect_assigned")}
              >
                Submit Suspects To Sergeant
              </Button>
            )}

            {canSergeantStartInterrogation && (
              <>
                <Button
                  type="primary"
                  loading={actionLoading}
                  onClick={() => handleStatusAction("interrogation_started")}
                >
                  Start Interrogation
                </Button>
                <Button
                  danger
                  loading={actionLoading}
                  onClick={() => setRejectModalOpen(true)}
                >
                  Return To Detective
                </Button>
              </>
            )}

            {canToggleVisibility && (
              <Button loading={actionLoading} onClick={handleToggleVisibility}>
                {data.is_public ? "Set Private" : "Set Public"}
              </Button>
            )}

            {canAssignCaptain && (
              <Button
                loading={actionLoading}
                onClick={() => openAssignmentModal("captain_id")}
              >
                Assign Captain
              </Button>
            )}
            
            {canAssignDetective && (
              <Button
                loading={actionLoading}
                onClick={() => openAssignmentModal("detective_id")}
              >
                Assign Detective
              </Button>
            )}

            {canAssignSergeant && (
              <Button
                loading={actionLoading}
                onClick={() => openAssignmentModal("sergeant_id")}
              >
                Assign Sergeant
              </Button>
            )}

            {canAssignPoliceOfficer && (
              <Button
                loading={actionLoading}
                onClick={() => openAssignmentModal("police_officer_id")}
              >
                Assign Police Officer
              </Button>
            )}

            {canAssignPatrolOfficer && (
              <Button
                loading={actionLoading}
                onClick={() => openAssignmentModal("patrol_officer_id")}
              >
                Assign Patrol Officer
              </Button>
            )}
          </Space>
        </>
      )}

      {data.complaint && (
        <>
          <Divider>Origin Complaint</Divider>
          <Alert
            type="info"
            showIcon
            message={`Complaint #${data.complaint.id}`}
            description={
              <Space direction="vertical" style={{ width: "100%" }}>
                <Text>{data.complaint.text}</Text>
                <Space>
                  <Tag>{data.complaint.status}</Tag>
                  <Button
                    type="link"
                    onClick={() => navigate(`/dashboard/complaints/${data.complaint?.id}`)}
                    style={{ paddingInline: 0 }}
                  >
                    Open Complaint
                  </Button>
                </Space>
              </Space>
            }
          />
        </>
      )}

      {assignedPeople.length > 0 && (
        <>
          <Divider>Assigned Personnel</Divider>
          <List
            size="small"
            dataSource={assignedPeople}
            renderItem={(item) => (
              <List.Item>
                <Text strong style={{ minWidth: 140 }}>
                  {item.role}:
                </Text>
                <Text>{item.value}</Text>
              </List.Item>
            )}
          />
        </>
      )}

      {complainants.length > 0 && (
        <>
          <Divider>Complainants</Divider>
          <List
            size="small"
            dataSource={complainants}
            renderItem={(entry) => (
              <List.Item>
                <Space>
                  <Text strong>{fullName(entry)}</Text>
                  <Text type="secondary">@{entry.username}</Text>
                </Space>
              </List.Item>
            )}
          />
        </>
      )}

      <Divider>Suspects</Divider>
      {!canViewSuspectsSection ? (
        <Alert
          type="info"
          showIcon
          message="Suspect list is visible only to officers assigned to this case."
        />
      ) : suspects.length === 0 ? (
        <Empty description="No suspect list available in your current access level." />
      ) : (
        <List
          size="small"
          dataSource={suspects}
          renderItem={(suspect: Record<string, any>) => (
            <List.Item
              actions={
                canArrestSuspect(suspect)
                  ? [
                      <Button
                        key="arrest"
                        type="primary"
                        danger
                        size="small"
                        loading={actionLoading && arrestTarget?.id === suspect.id}
                        onClick={() => openArrestModal(suspect)}
                      >
                        Arrest
                      </Button>,
                    ]
                  : undefined
              }
            >
              <Space>
                <Text strong>{getSuspectName(suspect)}</Text>
                {suspect.status && (
                  <Tag color={isArrestableStatus(suspect.status) ? "red" : "default"}>
                    {String(suspect.status).replace(/_/g, " ")}
                  </Tag>
                )}
                {suspect.crime_level && (
                  <Tag color="red">Level {suspect.crime_level}</Tag>
                )}
              </Space>
            </List.Item>
          )}
        />
      )}

      {data.notes && (
        <>
          <Divider>Case Notes</Divider>
          <Paragraph style={{ whiteSpace: "pre-wrap", marginBottom: 0 }}>
            {data.notes}
          </Paragraph>
        </>
      )}

      <Modal
        title="Return Case To Detective"
        open={rejectModalOpen}
        onCancel={() => {
          setRejectModalOpen(false);
          setRejectReason("");
        }}
        onOk={async () => {
          const reason = rejectReason.trim();
          if (!reason) {
            message.error("Rejection reason is required.");
            return;
          }
          setRejectModalOpen(false);
          await handleStatusAction("investigation_by_detective", reason);
          setRejectReason("");
        }}
        okButtonProps={{ danger: true, loading: actionLoading }}
        okText="Return Case"
      >
        <Text type="secondary">
          Provide the reason for sending this case back to detective investigation.
        </Text>
        <Input.TextArea
          rows={4}
          value={rejectReason}
          onChange={(event) => setRejectReason(event.target.value)}
          placeholder="Rejection reason..."
          style={{ marginTop: 12 }}
        />
      </Modal>

      <Modal
        title={
          assignmentField
            ? `Assign ${ASSIGNMENT_LABELS[assignmentField]}`
            : "Assign User"
        }
        open={assignmentModalOpen}
        onCancel={() => {
          setAssignmentModalOpen(false);
          setAssignmentField(null);
          setAssignmentUserId("");
        }}
        onOk={handleAssignmentSubmit}
        okText="Assign"
        okButtonProps={{ loading: actionLoading }}
      >
        <Text type="secondary">
          Enter target user ID for{" "}
          {assignmentField ? ASSIGNMENT_LABELS[assignmentField] : "assignment"}.
        </Text>
        <Input
          inputMode="numeric"
          value={assignmentUserId}
          onChange={(event) => setAssignmentUserId(event.target.value)}
          placeholder="e.g. 12"
          style={{ marginTop: 12 }}
        />
      </Modal>

      <Modal
        title="Add Suspect To Case"
        open={addSuspectModalOpen}
        onCancel={() => {
          setAddSuspectModalOpen(false);
          setAddSuspectUserId("");
          setAddSuspectCrimeLevel("2");
          setAddSuspectNotes("");
        }}
        onOk={handleAddSuspectSubmit}
        okText="Add Suspect"
        okButtonProps={{ loading: actionLoading }}
      >
        <Space direction="vertical" size={8} style={{ width: "100%" }}>
          <Text type="secondary">
            This action uses <Text code>/api/cases/{data.id}/suspects/create/</Text>.
          </Text>
          <Input
            inputMode="numeric"
            value={addSuspectUserId}
            onChange={(event) => setAddSuspectUserId(event.target.value)}
            placeholder="Suspect user ID (e.g. 42)"
          />
          <Input
            inputMode="numeric"
            value={addSuspectCrimeLevel}
            onChange={(event) => setAddSuspectCrimeLevel(event.target.value)}
            placeholder="Crime level (1 to 4)"
          />
          <Input.TextArea
            rows={4}
            value={addSuspectNotes}
            onChange={(event) => setAddSuspectNotes(event.target.value)}
            placeholder="Initial suspect notes (optional)..."
          />
        </Space>
      </Modal>

      <Modal
        title="Arrest Suspect"
        open={arrestModalOpen}
        onCancel={() => {
          setArrestModalOpen(false);
          setArrestTarget(null);
          setArrestNotes("");
        }}
        onOk={handleArrestSubmit}
        okText="Confirm Arrest"
        okButtonProps={{ danger: true, loading: actionLoading }}
      >
        <Space direction="vertical" size={8} style={{ width: "100%" }}>
          <Text>
            You are about to arrest{" "}
            <Text strong>{arrestTarget ? getSuspectName(arrestTarget) : "this suspect"}</Text>.
          </Text>
          <Text type="secondary">
            Optional arrest notes will be appended to suspect notes.
          </Text>
          <Input.TextArea
            rows={4}
            value={arrestNotes}
            onChange={(event) => setArrestNotes(event.target.value)}
            placeholder="Arrest notes (optional)..."
          />
        </Space>
      </Modal>
    </Card>
  );
}
