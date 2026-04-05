export const enum UserRole {
  CITIZEN = "Citizen",
  POLICE_OFFICER = "Police Officer",
  PATROL_OFFICER = "Patrol Officer",
  CADET = "Cadet",
  DETECTIVE = "Detective",
  SERGEANT = "Sergeant",
  JUDGE = "Judge",
  CHIEF = "Chief",
  CAPTAIN = "Captain",
  CORONER = "Coroner",
}

/**
 * Complaint status enum matching backend models
 */
export const ComplaintStatus = {
  PENDING: "pending",
  UNDER_CADET_REVIEW: "under_cadet_review",
  RETURNED_TO_COMPLAINANT: "returned_to_complainant",
  UNDER_OFFICER_REVIEW: "under_officer_review",
  CASE_CREATED: "case_created",
  CLOSED: "closed",
  DISCARDED: "discarded",
} as const;

export type ComplaintStatusType =
  (typeof ComplaintStatus)[keyof typeof ComplaintStatus];

/**
 * User-friendly status labels
 */
export const ComplaintStatusLabels: Record<ComplaintStatusType, string> = {
  [ComplaintStatus.PENDING]: "Pending Review",
  [ComplaintStatus.UNDER_CADET_REVIEW]: "Under Cadet Review",
  [ComplaintStatus.RETURNED_TO_COMPLAINANT]: "Returned for Correction",
  [ComplaintStatus.UNDER_OFFICER_REVIEW]: "Under Officer Review",
  [ComplaintStatus.CASE_CREATED]: "Case Created",
  [ComplaintStatus.CLOSED]: "Closed",
  [ComplaintStatus.DISCARDED]: "Discarded",
};

/**
 * Status badge colors for UI
 */
export const ComplaintStatusColors: Record<ComplaintStatusType, string> = {
  [ComplaintStatus.PENDING]: "default",
  [ComplaintStatus.UNDER_CADET_REVIEW]: "processing",
  [ComplaintStatus.RETURNED_TO_COMPLAINANT]: "warning",
  [ComplaintStatus.UNDER_OFFICER_REVIEW]: "processing",
  [ComplaintStatus.CASE_CREATED]: "success",
  [ComplaintStatus.CLOSED]: "success",
  [ComplaintStatus.DISCARDED]: "error",
};

/**
 * Helper to check if user has review permissions (cadet or higher)
 * Based on backend RBAC: roles with "complaints.review_complaint" permission
 */
export const isReviewingOfficer = (
  role: UserRole | null | undefined,
): boolean => {
  if (!role) return false;
  const reviewingRoles: UserRole[] = [
    UserRole.POLICE_OFFICER,
    UserRole.PATROL_OFFICER,
  ];
  return reviewingRoles.includes(role);
};

/**
 * Helper to check if user is a cadet
 */
export const isCadet = (role: UserRole | null | undefined): boolean => {
  return role === UserRole.CADET;
};

/**
 * Helper to check if user can file complaints (civilian)
 */
export const canFileComplaint = (
  _role: UserRole | null | undefined,
): boolean => {
  // All users can file complaints
  return true;
};

/**
 * Helper to check if user can submit evidence
 * Based on backend RBAC (bootstrap_roles.py):
 * - Police Officer: evidence.submit_evidence
 * - Patrol Officer: evidence.submit_evidence
 *
 * Note: Detective can review evidence but NOT submit (they use detective board)
 * Other ranks (Sergeant, Captain, Chief) supervise but don't directly submit evidence
 */
export const canSubmitEvidence = (
  role: UserRole | null | undefined,
): boolean => {
  if (!role) return false;
  const submittingRoles: UserRole[] = [
    UserRole.POLICE_OFFICER,
    UserRole.PATROL_OFFICER,
  ];
  return submittingRoles.includes(role);
};

/**
 * Helper to check if user can review evidence
 * Based on backend RBAC (bootstrap_roles.py):
 * - Police Officer: evidence.review_evidence
 * - Patrol Officer: evidence.review_evidence
 * - Detective: evidence.review_evidence
 */
export const canReviewEvidence = (
  role: UserRole | null | undefined,
): boolean => {
  if (!role) return false;
  const reviewingRoles: UserRole[] = [
    UserRole.POLICE_OFFICER,
    UserRole.PATROL_OFFICER,
    UserRole.DETECTIVE,
    UserRole.SERGEANT,
    UserRole.CHIEF,
  ];
  return reviewingRoles.includes(role);
};

/**
 * Helper to check if user can create crime scene cases.
 * Based on backend tests/permissions this is available to police roles.
 */
export const canCreateCrimeSceneCase = (
  role: UserRole | null | undefined,
): boolean => {
  if (!role) return false;
  const normalized = String(role).trim().toLowerCase();
  if (!normalized) return false;
  return (
    normalized.includes("officer") ||
    normalized.includes("detective") ||
    normalized.includes("sergeant") ||
    normalized.includes("captain") ||
    normalized.includes("chief")
  );
};

/**
 * Helper to check if user is a coroner
 * Coroner has special permissions for biological evidence
 * Based on backend: evidence.coroner_view_evidence
 */
export const isCoroner = (role: UserRole | null | undefined): boolean => {
  return role === UserRole.CORONER;
};

/**
 * Helper to check if user is a detective
 */
export const isDetective = (role: UserRole | null | undefined): boolean => {
  return role === UserRole.DETECTIVE;
};

/**
 * Helper to check if user is a sergeant
 */
export const isSergeant = (role: UserRole | null | undefined): boolean => {
  return role === UserRole.SERGEANT;
};

/**
 * Helper to check if user is a judge
 */
export const isJudge = (role: UserRole | null | undefined): boolean => {
  return role === UserRole.JUDGE;
};

/**
 * Helper to check if user is a captain
 */
export const isCaptain = (role: UserRole | null | undefined): boolean => {
  return role === UserRole.CAPTAIN;
};

/**
 * Helper to check if user is a chief
 */
export const isChief = (role: UserRole | null | undefined): boolean => {
  return role === UserRole.CHIEF;
};

/**
 * Interrogation workflow access:
 * - Detective / Sergeant: scoring
 * - Captain / Chief: review and approval
 */
export const canAccessInterrogations = (
  role: UserRole | null | undefined,
): boolean => {
  return (
    isDetective(role) ||
    isSergeant(role) ||
    isCaptain(role) ||
    isChief(role)
  );
};

/**
 * Helper to check if user can access coroner evidence
 */
export const canAccessCoronerEvidence = (
  role: UserRole | null | undefined,
): boolean => {
  return isCoroner(role);
};

/**
 * Helper to check if user has authority over all evidence (chief)
 * Based on backend: evidence.authority_view_evidence
 */
export const hasEvidenceAuthority = (
  role: UserRole | null | undefined,
): boolean => {
  return role === UserRole.CHIEF;
};

/**
 * Get user-friendly role name
 */
export const getRoleName = (role: UserRole | null | undefined): string => {
  if (!role) return "Unknown";
  const roleNames: Record<UserRole, string> = {
    [UserRole.CITIZEN]: "Citizen",
    [UserRole.POLICE_OFFICER]: "Police Officer",
    [UserRole.PATROL_OFFICER]: "Patrol Officer",
    [UserRole.CADET]: "Cadet",
    [UserRole.DETECTIVE]: "Detective",
    [UserRole.SERGEANT]: "Sergeant",
    [UserRole.JUDGE]: "Judge",
    [UserRole.CHIEF]: "Police Chief",
    [UserRole.CAPTAIN]: "Captain",
    [UserRole.CORONER]: "Coroner",
  };
  return roleNames[role];
};
