export const enum UserRole {
  CITIZEN = 1,
  POLICE_OFFICER,
  PATROL_OFFICER,
  CADET,
  DETECTIVE,
  SERGEANT,
  JUDGE,
  CHIEF,
  CAPTAIN,
  CORONER,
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
