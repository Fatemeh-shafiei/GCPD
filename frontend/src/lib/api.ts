import { getAuthToken, getRefreshToken, useAuthStore } from "../store/authStore";
import type { UserRole } from "../types/roles";
import type {
  Board,
  BoardConnection,
  BoardItem,
  CreateBoardConnectionPayload,
  CreateBoardItemPayload,
  UpdateBoardItemPayload,
} from "../types/board";

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api";

export interface User {
  id: number;
  username: string;
  email: string;
  phone: string;
  national_id: string;
  first_name: string;
  last_name: string;
  main_role: UserRole;
  permissions: string[];
  is_active: boolean;
  is_staff: boolean;
  created_at: string;
  updated_at: string;
}

export interface LoginResponse {
  refresh: string;
  access: string;
  user: User;
}

export interface RefreshTokenResponse {
  access: string;
}

export interface SignupPayload {
  username: string;
  email: string;
  phone: string;
  national_id: string;
  first_name: string;
  last_name: string;
  password: string;
}

export interface LoginPayload {
  identifier: string;
  password: string;
}

// Complaint types
export interface Complaint {
  id: number;
  submitter: string;
  text: string;
  location: string;
  occurred_at: string;
  complainants: string[];
  status: string;
  status_display: string;
  rejection_count: number;
  assigned_cadet: string;
  assigned_officer: string;
  rejection_notes: { note: string; status: string; timestamp: string }[];
  created_at: string;
  updated_at: string;
}

export interface CreateComplaintPayload {
  text: string;
  location: string;
  occurred_at: string;
  complainant_national_ids?: string[];
}

export interface ReviewAction {
  action: "approve" | "return";
  rejection_note?: string;
}

async function handleResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    const formatError = (value: any): string | null => {
      if (value == null) return null;
      if (typeof value === "string") return value;
      if (Array.isArray(value)) {
        return value
          .map((item) => formatError(item))
          .filter(Boolean)
          .join(", ");
      }
      if (typeof value === "object") {
        if (typeof value.detail === "string") return value.detail;
        if (typeof value.message === "string") return value.message;
        if (value.non_field_errors) return formatError(value.non_field_errors);

        const parts = Object.entries(value)
          .map(([key, nested]) => {
            const formatted = formatError(nested);
            if (!formatted) return null;
            return `${key}: ${formatted}`;
          })
          .filter(Boolean);

        if (parts.length > 0) {
          return parts.join(" | ");
        }
      }
      return null;
    };

    throw new Error(formatError(errorData) || `HTTP ${response.status}`);
  }
  return response.json();
}

function getAuthHeaders(): HeadersInit {
  const token = getAuthToken();

  return {
    "Content-Type": "application/json",
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
  };
}

async function refreshAccessTokenAndStore(): Promise<string> {
  const state = useAuthStore.getState();
  const refresh = state.refreshToken || getRefreshToken();

  if (!refresh) {
    throw new Error("No refresh token available");
  }

  const response = await fetch(`${API_BASE_URL}/accounts/refresh/`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ refresh }),
  });

  const data = await handleResponse<RefreshTokenResponse>(response);

  // Update auth store with new access token, keep existing user and refresh
  const latestState = useAuthStore.getState();
  if (latestState.user) {
    latestState.setAuth(data.access, refresh, latestState.user);
  }

  return data.access;
}

async function authorizedFetch(
  input: RequestInfo | URL,
  init: RequestInit = {},
): Promise<Response> {
  const initialState = useAuthStore.getState();
  let token = initialState.accessToken;

  const buildHeaders = (tokenOverride?: string) => {
    const headers = new Headers(init.headers || {});
    if (tokenOverride) {
      headers.set("Authorization", `Bearer ${tokenOverride}`);
    }
    return headers;
  };

  let response = await fetch(input, {
    ...init,
    headers: buildHeaders(token || undefined),
  });

  if (
    (response.status === 401 || response.status === 403) &&
    (initialState.refreshToken || getRefreshToken())
  ) {
    try {
      const newAccess = await refreshAccessTokenAndStore();
      token = newAccess;

      response = await fetch(input, {
        ...init,
        headers: buildHeaders(token),
      });
    } catch {
      // If refresh fails, log the user out
      const latestState = useAuthStore.getState();
      if (latestState.logout) {
        latestState.logout();
      }
    }
  }

  return response;
}

export async function login(payload: LoginPayload): Promise<LoginResponse> {
  const response = await fetch(`${API_BASE_URL}/accounts/login/`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });
  return handleResponse<LoginResponse>(response);
}

export async function refreshAccessToken(): Promise<RefreshTokenResponse> {
  const access = await refreshAccessTokenAndStore();
  return { access };
}

export async function getUserProfile(accessTokenOverride?: string): Promise<User> {
  const headers = new Headers(getAuthHeaders());
  if (accessTokenOverride) {
    headers.set("Authorization", `Bearer ${accessTokenOverride}`);
  }

  const response = await authorizedFetch(`${API_BASE_URL}/accounts/me/`, {
    headers,
  });
  return handleResponse<User>(response);
}

export async function getActiveUsersCount(): Promise<number> {
  const response = await authorizedFetch(
    `${API_BASE_URL}/accounts/stats/active-users/`,
    {
      headers: getAuthHeaders(),
    },
  );
  const data = await handleResponse<{ count: number }>(response);
  return data.count;
}

export async function getActiveStaffCount(): Promise<number> {
  const response = await authorizedFetch(
    `${API_BASE_URL}/accounts/stats/active-staff/`,
    {
      headers: getAuthHeaders(),
    },
  );
  const data = await handleResponse<{ count: number }>(response);
  return data.count;
}

export interface SolvedCasesCount {
  count: number;
  state: string;
}

export async function getSolvedCasesCount(): Promise<SolvedCasesCount> {
  const response = await authorizedFetch(
    `${API_BASE_URL}/accounts/stats/solved-cases/`,
    {
      headers: getAuthHeaders(),
    },
  );
  return handleResponse<SolvedCasesCount>(response);
}

export async function signup(payload: SignupPayload): Promise<User> {
  const response = await fetch(`${API_BASE_URL}/accounts/register/`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });
  return handleResponse<User>(response);
}

// Complaint API functions
export async function createComplaint(
  payload: CreateComplaintPayload,
): Promise<Complaint> {
  const response = await authorizedFetch(`${API_BASE_URL}/complaints/`, {
    method: "POST",
    headers: getAuthHeaders(),
    body: JSON.stringify(payload),
  });
  return handleResponse<Complaint>(response);
}

export async function getComplaint(id: number): Promise<Complaint> {
  const response = await authorizedFetch(`${API_BASE_URL}/complaints/${id}/`, {
    headers: getAuthHeaders(),
  });
  return handleResponse<Complaint>(response);
}

export async function getUserComplaints(): Promise<Complaint[]> {
  const response = await authorizedFetch(`${API_BASE_URL}/complaints/`, {
    headers: getAuthHeaders(),
  });
  return handleResponse<Complaint[]>(response);
}

export async function getAllComplaints(): Promise<Complaint[]> {
  const response = await authorizedFetch(`${API_BASE_URL}/complaints/all/`, {
    headers: getAuthHeaders(),
  });
  return handleResponse<Complaint[]>(response);
}

// ============================================================================
// Case & suspect summary API functions (for dashboard and future pages)
// ============================================================================

export interface CaseSummary {
  id: number;
  title: string;
  location: string;
  status: string;
  created_at: string;
}

export interface CreateCrimeSceneCasePayload {
  title: string;
  description: string;
  location: string;
  occurred_at: string;
  witnesses: CrimeSceneWitness[];
}

export interface CrimeSceneWitness {
  name: string;
  phone?: string;
}

export interface CasePublicUser extends RawPublicUser {}

export interface CaseComplaintBrief {
  id: number;
  text: string;
  status: string;
  created_at: string;
}

export interface CaseDetail {
  id: number;
  title: string;
  status: string;
  description?: string;
  location?: string;
  case_type?: string;
  is_public?: boolean;
  created_at?: string;
  updated_at?: string;
  occurred_at?: string | null;
  complainants_count?: number;
  suspects_count?: number;
  captain_name?: string | null;
  detective_name?: string | null;
  sergeant_name?: string | null;
  detective?: CasePublicUser | null;
  sergeant?: CasePublicUser | null;
  captain?: CasePublicUser | null;
  police_officer?: CasePublicUser | null;
  patrol_officer?: CasePublicUser | null;
  reporting_officer?: CasePublicUser | null;
  complainants?: CasePublicUser[];
  suspects?: Array<Record<string, any>>;
  complaint?: CaseComplaintBrief | null;
  notes?: string;
  [key: string]: any;
}


interface RawPublicUser {
  id: number;
  username: string;
  first_name: string;
  last_name: string;
  national_id: string;
  main_role: number | string;
  role_name: string;
}

interface RawIntenseWantedSuspect {
  id: number;
  user_details?: RawPublicUser;
  user?: RawPublicUser;
  photo: string | null;
  crime_level: number;
  wanted_score: number;
  reward_amount: number;
  status: string;
  created_at: string;
}

export interface SuspectSummary {
  id: number;
  full_name: string;
  crime_level: string;
  days_under_pursuit: number;
  wanted_score: number;
  reward_amount: number;
  status: string;
  crime_level_raw: number;
  photo: string | null;
  national_id: string | null;
  role_name: string | null;
}

function mapRawIntenseWantedSuspect(
  item: RawIntenseWantedSuspect,
): SuspectSummary {
  const user = item.user_details ?? item.user;
  const first = user?.first_name?.trim();
  const last = user?.last_name?.trim();
  const hasName = first || last;
  const fullName = hasName
    ? [first, last].filter(Boolean).join(" ")
    : user?.username ?? "Unknown";

  const crimeLevel = item.crime_level ?? 0;

  let daysUnderPursuit = 0;
  if (crimeLevel && typeof item.wanted_score === "number") {
    daysUnderPursuit = Math.max(
      0,
      Math.floor(item.wanted_score / crimeLevel),
    );
  } else if (item.created_at) {
    const createdAt = new Date(item.created_at);
    const now = new Date();
    const diffMs = now.getTime() - createdAt.getTime();
    daysUnderPursuit = Math.max(
      0,
      Math.floor(diffMs / (1000 * 60 * 60 * 24)),
    );
  }

  let crimeLabel = "Unknown";
  switch (crimeLevel) {
    case 1:
      crimeLabel = "Level 1 (Major crime)";
      break;
    case 2:
      crimeLabel = "Level 2 (Serious crime)";
      break;
    case 3:
      crimeLabel = "Level 3 (Minor crime)";
      break;
    case 4:
      crimeLabel = "Critical level crime";
      break;
  }

  return {
    id: item.id,
    full_name: fullName,
    crime_level: crimeLabel,
    days_under_pursuit: daysUnderPursuit,
    wanted_score: item.wanted_score,
    reward_amount: item.reward_amount,
    status: item.status,
    crime_level_raw: crimeLevel,
    photo: item.photo ?? null,
    national_id: user?.national_id ?? null,
    role_name: user?.role_name ?? null,
  };
}

/**
 * Get cases where the current user is involved as an officer/detective.
 */
export async function getMyCases(): Promise<CaseSummary[]> {
  const response = await authorizedFetch(`${API_BASE_URL}/cases/my/`, {
    headers: getAuthHeaders(),
  });
  return handleResponse<CaseSummary[]>(response);
}

/**
 * Get cases where the current user is a complainant.
 */
export async function getMyComplainantCases(): Promise<CaseSummary[]> {
  const response = await authorizedFetch(
    `${API_BASE_URL}/cases/my-as-complainant/`,
    {
      headers: getAuthHeaders(),
    },
  );
  return handleResponse<CaseSummary[]>(response);
}

/**
 * Create a crime scene case.
 * Endpoint: POST /api/cases/crime-scene/
 */
export async function createCrimeSceneCase(
  payload: CreateCrimeSceneCasePayload,
): Promise<CaseDetail> {
  const response = await authorizedFetch(`${API_BASE_URL}/cases/crime-scene/`, {
    method: "POST",
    headers: getAuthHeaders(),
    body: JSON.stringify(payload),
  });
  return handleResponse<CaseDetail>(response);
}

/**
 * Get public cases (requires authentication in current backend setup).
 */
export async function getPublicCases(): Promise<CaseSummary[]> {
  const response = await authorizedFetch(`${API_BASE_URL}/cases/public/`, {
    headers: getAuthHeaders(),
  });
  return handleResponse<CaseSummary[]>(response);
}

/**
 * Get complainant requests created by the current user.
 */
export interface ComplainantRequestSummary {
  id: number;
  case_id: number;
  case_title?: string;
  reason: string;
  status: string;
  created_at: string;
}

export async function getMyComplainantRequests(): Promise<
  ComplainantRequestSummary[]
> {
  const response = await authorizedFetch(
    `${API_BASE_URL}/cases/complainant-requests/my/`,
    {
      headers: getAuthHeaders(),
    },
  );
  return handleResponse<ComplainantRequestSummary[]>(response);
}

/**
 * Update case status through the unified case update endpoint.
 */
export async function updateCaseStatus(
  caseId: number,
  payload: { status: string; rejection_reason?: string },
): Promise<any> {
  const response = await authorizedFetch(
    `${API_BASE_URL}/cases/${caseId}/update/`,
    {
      method: "PATCH",
      headers: getAuthHeaders(),
      body: JSON.stringify(payload),
    },
  );
  return handleResponse<any>(response);
}

/**
 * Toggle case public/private visibility.
 */
export async function updateCaseVisibility(
  caseId: number,
  isPublic: boolean,
): Promise<{ is_public: boolean }> {
  const response = await authorizedFetch(
    `${API_BASE_URL}/cases/${caseId}/update/`,
    {
      method: "PATCH",
      headers: getAuthHeaders(),
      body: JSON.stringify({ is_public: isPublic }),
    },
  );
  return handleResponse<{ is_public: boolean }>(response);
}

/**
 * Update case role assignments through the unified case update endpoint.
 */
export async function updateCaseAssignments(
  caseId: number,
  payload: Partial<{
    captain_id: number;
    detective_id: number;
    sergeant_id: number;
    police_officer_id: number;
    patrol_officer_id: number;
  }>,
): Promise<any> {
  const response = await authorizedFetch(
    `${API_BASE_URL}/cases/${caseId}/update/`,
    {
      method: "PATCH",
      headers: getAuthHeaders(),
      body: JSON.stringify(payload),
    },
  );
  return handleResponse<any>(response);
}

/**
 * Get full case detail by id (access level decided by backend).
 */
export async function getCaseDetail(caseId: number): Promise<CaseDetail> {
  const response = await authorizedFetch(`${API_BASE_URL}/cases/${caseId}/`, {
    headers: getAuthHeaders(),
  });
  return handleResponse<CaseDetail>(response);
}

/**
 * Get suspects for a specific case.
 */
export async function getCaseSuspects(caseId: number): Promise<any[]> {
  const response = await authorizedFetch(
    `${API_BASE_URL}/cases/${caseId}/suspects/`,
    {
      headers: getAuthHeaders(),
    },
  );
  return handleResponse<any[]>(response);
}

/**
 * Add suspect to a case.
 * Endpoint: POST /api/cases/{case_id}/suspects/create/
 */
export async function createCaseSuspect(
  caseId: number,
  payload: { user_id: number; crime_level: number; notes?: string },
): Promise<any> {
  const response = await authorizedFetch(
    `${API_BASE_URL}/cases/${caseId}/suspects/create/`,
    {
      method: "POST",
      headers: getAuthHeaders(),
      body: JSON.stringify(payload),
    },
  );
  return handleResponse<any>(response);
}

/**
 * Arrest a suspect (assigned police/patrol officer only).
 */
export async function arrestSuspect(
  suspectId: number,
  payload: { notes?: string } = {},
): Promise<any> {
  const response = await authorizedFetch(
    `${API_BASE_URL}/cases/suspects/${suspectId}/arrest/`,
    {
      method: "PATCH",
      headers: getAuthHeaders(),
      body: JSON.stringify(payload),
    },
  );
  return handleResponse<any>(response);
}

// ============================================================================
// Interrogations API Functions
// ============================================================================

export interface InterrogationSuspectData {
  id: number;
  username: string;
  first_name: string;
  last_name: string;
  main_role: number | string | null;
  main_role_name: string | null;
  is_active: boolean;
}

export interface InterrogationRecord {
  id: number;
  suspect: number | null;
  suspect_username: string | null;
  case: number;
  case_title: string;
  date_time: string;
  location: string;
  notes: string;
  status: "pending" | "captain_review" | "chief_review" | "approved" | "completed";
  captain_note: string;
  chief_note: string;
  detective_score: number | null;
  sergeant_score: number | null;
  suspect_data?: InterrogationSuspectData;
}

export interface InterrogationScorePayload {
  score: number;
}

export interface InterrogationApprovalPayload {
  approve: boolean;
  note?: string;
}

export async function getInterrogations(): Promise<InterrogationRecord[]> {
  const response = await authorizedFetch(`${API_BASE_URL}/interrogations/`, {
    headers: getAuthHeaders(),
  });
  return handleResponse<InterrogationRecord[]>(response);
}

export async function getInterrogation(
  interrogationId: number,
): Promise<InterrogationRecord> {
  const response = await authorizedFetch(
    `${API_BASE_URL}/interrogations/${interrogationId}/`,
    {
      headers: getAuthHeaders(),
    },
  );
  return handleResponse<InterrogationRecord>(response);
}

export async function submitInterrogationScore(
  interrogationId: number,
  payload: InterrogationScorePayload,
): Promise<InterrogationRecord> {
  const response = await authorizedFetch(
    `${API_BASE_URL}/interrogations/${interrogationId}/score/`,
    {
      method: "POST",
      headers: getAuthHeaders(),
      body: JSON.stringify(payload),
    },
  );
  return handleResponse<InterrogationRecord>(response);
}

export async function submitInterrogationApproval(
  interrogationId: number,
  payload: InterrogationApprovalPayload,
): Promise<InterrogationRecord> {
  const response = await authorizedFetch(
    `${API_BASE_URL}/interrogations/${interrogationId}/`,
    {
      method: "PATCH",
      headers: getAuthHeaders(),
      body: JSON.stringify(payload),
    },
  );
  return handleResponse<InterrogationRecord>(response);
}

/**
 * Get suspects under intensive pursuit (ranked on the backend).
 */
export async function getIntenseWantedSuspects(): Promise<SuspectSummary[]> {
  const response = await authorizedFetch(
    `${API_BASE_URL}/cases/suspects/intense-wanted/`,
    {
      headers: getAuthHeaders(),
    },
  );
  const raw = await handleResponse<RawIntenseWantedSuspect[]>(response);
  return raw.map(mapRawIntenseWantedSuspect);
}

export async function updateComplaint(
  id: number,
  payload: Partial<CreateComplaintPayload>,
): Promise<Complaint> {
  const response = await authorizedFetch(`${API_BASE_URL}/complaints/${id}/`, {
    method: "PATCH",
    headers: getAuthHeaders(),
    body: JSON.stringify(payload),
  });
  return handleResponse<Complaint>(response);
}

export async function submitCadetReview(
  id: number,
  payload: ReviewAction,
): Promise<Complaint> {
  const response = await authorizedFetch(
    `${API_BASE_URL}/complaints/${id}/reviews/cadet/`,
    {
      method: "POST",
      headers: getAuthHeaders(),
      body: JSON.stringify(payload),
    },
  );
  return handleResponse<Complaint>(response);
}

export async function submitOfficerReview(
  id: number,
  payload: ReviewAction,
): Promise<Complaint> {
  const response = await authorizedFetch(
    `${API_BASE_URL}/complaints/${id}/reviews/officer/`,
    {
      method: "POST",
      headers: getAuthHeaders(),
      body: JSON.stringify(payload),
    },
  );
  return handleResponse<Complaint>(response);
}

export async function resubmitComplaint(
  id: number,
  payload: CreateComplaintPayload,
): Promise<Complaint> {
  const response = await authorizedFetch(
    `${API_BASE_URL}/complaints/${id}/resubmissions/`,
    {
      method: "POST",
      headers: getAuthHeaders(),
      body: JSON.stringify(payload),
    },
  );
  return handleResponse<Complaint>(response);
}

export async function getAssignedComplaints(): Promise<Complaint[]> {
  const response = await authorizedFetch(`${API_BASE_URL}/complaints/assigned/`, {
    headers: getAuthHeaders(),
  });
  return handleResponse<Complaint[]>(response);
}

export async function getAssignedComplaint(id: number): Promise<Complaint> {
  const response = await authorizedFetch(
    `${API_BASE_URL}/complaints/assigned/${id}/`,
    {
      headers: getAuthHeaders(),
    },
  );
  return handleResponse<Complaint>(response);
}

export async function getComplaintForResubmission(
  id: number,
): Promise<Complaint> {
  const response = await authorizedFetch(
    `${API_BASE_URL}/complaints/${id}/resubmissions/`,
    {
      headers: getAuthHeaders(),
    },
  );
  return handleResponse<Complaint>(response);
}

// ============================================================================
// Evidence API Functions
// ============================================================================

import type {
  Evidence,
  CreateEvidencePayload,
  CoronerBiologicalEvidence,
  CoronerAssignedEvidence,
} from "../types/evidence";
export type {
  Evidence,
  CreateEvidencePayload,
  CoronerBiologicalEvidence,
  CoronerAssignedEvidence,
};

/**
 * Create evidence (supports both JSON and multipart/form-data for file uploads)
 */
export async function createEvidence(
  payload: CreateEvidencePayload,
  files?: Record<string, File>,
): Promise<Evidence> {
  const token = getAuthToken();
  const headers: HeadersInit = {
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
  };

  let body: BodyInit;

  if (files && Object.keys(files).length > 0) {
    // Use FormData for file uploads
    const formData = new FormData();

    // Add all payload fields
    Object.entries(payload).forEach(([key, value]) => {
      if (value !== null && value !== undefined) {
        if (typeof value === "object" && !(value instanceof File)) {
          formData.append(key, JSON.stringify(value));
        } else {
          formData.append(key, value as any);
        }
      }
    });

    // Add additional files
    Object.entries(files).forEach(([key, file]) => {
      if (file) {
        formData.append(key, file);
      }
    });

    body = formData;
    // Don't set Content-Type - browser will set it with boundary
  } else {
    // Use JSON for simple payloads
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(payload);
  }

  const response = await authorizedFetch(`${API_BASE_URL}/evidence/`, {
    method: "POST",
    headers,
    body,
  });
  return handleResponse<Evidence>(response);
}

/**
 * Get all evidence for a specific case
 */
export async function getCaseEvidence(caseId: number): Promise<Evidence[]> {
  const response = await authorizedFetch(
    `${API_BASE_URL}/evidence/case/${caseId}/`,
    {
      headers: getAuthHeaders(),
    },
  );
  return handleResponse<Evidence[]>(response);
}

/**
 * Get single evidence by ID
 */
export async function getEvidence(id: number): Promise<Evidence> {
  const response = await authorizedFetch(`${API_BASE_URL}/evidence/${id}/`, {
    headers: getAuthHeaders(),
  });
  return handleResponse<Evidence>(response);
}

/**
 * Update evidence (partial update)
 */
export async function updateEvidence(
  id: number,
  payload: Partial<{ title: string; description: string }>,
): Promise<Evidence> {
  const response = await authorizedFetch(`${API_BASE_URL}/evidence/${id}/`, {
    method: "PATCH",
    headers: getAuthHeaders(),
    body: JSON.stringify(payload),
  });
  return handleResponse<Evidence>(response);
}

/**
 * Delete evidence
 */
export async function deleteEvidence(id: number): Promise<{ message: string }> {
  const response = await authorizedFetch(`${API_BASE_URL}/evidence/${id}/`, {
    method: "DELETE",
    headers: getAuthHeaders(),
  });
  return handleResponse<{ message: string }>(response);
}

/**
 * Upload additional attachments to evidence
 */
export async function uploadEvidenceAttachments(
  evidenceId: number,
  files: File[],
  kind?: string,
): Promise<any[]> {
  const token = getAuthToken();
  const formData = new FormData();

  files.forEach((file) => {
    formData.append("files", file);
  });

  if (kind) {
    formData.append("kind", kind);
  }

  const response = await authorizedFetch(
    `${API_BASE_URL}/evidence/${evidenceId}/attachments/`,
    {
      method: "POST",
      headers: {
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: formData,
    },
  );
  return handleResponse<any[]>(response);
}

// ============================================================================
// Coroner Evidence API Functions
// ============================================================================

/**
 * Get biological evidence assigned to the current coroner
 */
export async function getCoronerAssignedEvidence(): Promise<
  CoronerAssignedEvidence[]
> {
  const response = await authorizedFetch(
    `${API_BASE_URL}/evidence/coroner/assigned/`,
    {
      headers: getAuthHeaders(),
    },
  );
  return handleResponse<CoronerAssignedEvidence[]>(response);
}

/**
 * Get/update biological evidence (coroner only)
 */
export async function getCoronerEvidence(
  id: number,
): Promise<CoronerBiologicalEvidence> {
  const response = await authorizedFetch(
    `${API_BASE_URL}/evidence/coroner/${id}/`,
    {
      headers: getAuthHeaders(),
    },
  );
  return handleResponse<CoronerBiologicalEvidence>(response);
}

/**
 * Update biological evidence (coroner only)
 */
export async function updateCoronerEvidence(
  id: number,
  payload: Partial<{
    dna_result: string;
    database_match: number | null;
    coroner_notes: string;
  }>,
): Promise<CoronerBiologicalEvidence> {
  const response = await authorizedFetch(
    `${API_BASE_URL}/evidence/coroner/${id}/`,
    {
      method: "PATCH",
      headers: getAuthHeaders(),
      body: JSON.stringify(payload),
    },
  );
  return handleResponse<CoronerBiologicalEvidence>(response);
}

// ============================================================================
// Detective Board API Functions
// ============================================================================

/**
 * Get all boards visible to the current detective.
 */
export async function getBoards(): Promise<Board[]> {
  const response = await authorizedFetch(`${API_BASE_URL}/board/`, {
    headers: getAuthHeaders(),
  });
  return handleResponse<Board[]>(response);
}

/**
 * Get board by id.
 */
export async function getBoard(id: number): Promise<Board> {
  const response = await authorizedFetch(`${API_BASE_URL}/board/${id}/`, {
    headers: getAuthHeaders(),
  });
  return handleResponse<Board>(response);
}

/**
 * Resolve board by case id from detective-visible boards.
 */
export async function getBoardByCaseId(caseId: number): Promise<Board | null> {
  const boards = await getBoards();
  return boards.find((board) => board.case === caseId) ?? null;
}

/**
 * Get board items.
 */
export async function getBoardItems(boardId: number): Promise<BoardItem[]> {
  const response = await authorizedFetch(
    `${API_BASE_URL}/board/${boardId}/board-items/`,
    {
      headers: getAuthHeaders(),
    },
  );
  return handleResponse<BoardItem[]>(response);
}

/**
 * Create a board item.
 */
export async function createBoardItem(
  boardId: number,
  payload: CreateBoardItemPayload,
): Promise<BoardItem> {
  const response = await authorizedFetch(
    `${API_BASE_URL}/board/${boardId}/board-items/`,
    {
      method: "POST",
      headers: getAuthHeaders(),
      body: JSON.stringify({
        board: boardId,
        ...payload,
      }),
    },
  );
  return handleResponse<BoardItem>(response);
}

/**
 * Update a board item.
 */
export async function updateBoardItem(
  boardId: number,
  itemId: number,
  payload: UpdateBoardItemPayload,
): Promise<BoardItem> {
  const response = await authorizedFetch(
    `${API_BASE_URL}/board/${boardId}/board-items/${itemId}/`,
    {
      method: "PATCH",
      headers: getAuthHeaders(),
      body: JSON.stringify(payload),
    },
  );
  return handleResponse<BoardItem>(response);
}

/**
 * Delete a board item.
 */
export async function deleteBoardItem(
  boardId: number,
  itemId: number,
): Promise<void> {
  const response = await authorizedFetch(
    `${API_BASE_URL}/board/${boardId}/board-items/${itemId}/`,
    {
      method: "DELETE",
      headers: getAuthHeaders(),
    },
  );

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(
      errorData.detail || errorData.message || `HTTP ${response.status}`,
    );
  }
}

/**
 * Get board connections.
 */
export async function getBoardConnections(
  boardId: number,
): Promise<BoardConnection[]> {
  const response = await authorizedFetch(
    `${API_BASE_URL}/board/${boardId}/connections/`,
    {
      headers: getAuthHeaders(),
    },
  );
  return handleResponse<BoardConnection[]>(response);
}

/**
 * Create board connection.
 */
export async function createBoardConnection(
  boardId: number,
  payload: CreateBoardConnectionPayload,
): Promise<BoardConnection> {
  const response = await authorizedFetch(
    `${API_BASE_URL}/board/${boardId}/connections/`,
    {
      method: "POST",
      headers: getAuthHeaders(),
      body: JSON.stringify({
        board: boardId,
        ...payload,
      }),
    },
  );
  return handleResponse<BoardConnection>(response);
}

/**
 * Delete board connection.
 */
export async function deleteBoardConnection(
  boardId: number,
  connectionId: number,
): Promise<void> {
  const response = await authorizedFetch(
    `${API_BASE_URL}/board/${boardId}/connections/${connectionId}/`,
    {
      method: "DELETE",
      headers: getAuthHeaders(),
    },
  );

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(
      errorData.detail || errorData.message || `HTTP ${response.status}`,
    );
  }
}

// ============================================================================
// Trials & General Reporting API Functions
// ============================================================================

export interface TrialSummary {
  id: number;
  case_id: number;
  judge: User | null;
  courtroom: string | null;
  scheduled_at: string | null;
  started_at: string | null;
  ended_at: string | null;
  summary: string | null;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface SuspectDossier {
  id: number;
  case_id: number;
  user: User | null;
  status: string;
  status_history: any[];
  arrest_date: string | null;
  crime_level: number | null;
  wanted_score: number;
  reward_amount: number;
  notes: string | null;
  photo: string | null;
  created_at: string;
  updated_at: string;
}

export interface InterrogationFlow {
  id: number;
  case_id: number;
  suspect: number;
  suspect_data: User | null;
  date_time: string;
  location: string;
  notes: string;
  status: string;
  detective_score: number | null;
  sergeant_score: number | null;
  captain_note: string | null;
  chief_note: string | null;
  review_outcome: "approved" | "rejected" | "pending";
}

export interface TrialDecisionFlow {
  id: number;
  trial_id: number;
  suspect: SuspectDossier;
  verdict: string;
  title: string;
  description: string;
  decided_by: User | null;
  decided_at: string;
  created_at: string;
  updated_at: string;
}

export interface TrialFlowsSummary {
  case_status_history: any[];
  suspect_status_histories: {
    suspect_id: number;
    suspect_user_id: number | null;
    suspect_username: string | null;
    history: any[];
  }[];
  interrogation_reviews: InterrogationFlow[];
  trial_decisions: TrialDecisionFlow[];
}

export interface TrialCaseDossier {
  trial: TrialSummary;
  case: any;
  suspects: SuspectDossier[];
  evidence: Evidence[];
  interrogations: InterrogationFlow[];
  flows: TrialFlowsSummary;
}

export interface TrialResultPayload {
  suspect_id: number;
  verdict: "acquitted" | "convicted";
  title: string;
  description: string;
}

/**
 * Get trials assigned to the current judge.
 */
export async function getMyTrials(): Promise<TrialSummary[]> {
  const response = await authorizedFetch(`${API_BASE_URL}/trials/my/`, {
    headers: getAuthHeaders(),
  });
  return handleResponse<TrialSummary[]>(response);
}

/**
 * Get full aggregated dossier for a trial case (judge-facing).
 */
export async function getTrialCaseDossier(
  caseId: number,
): Promise<TrialCaseDossier> {
  const response = await authorizedFetch(
    `${API_BASE_URL}/trials/cases/${caseId}/dossier/`,
    {
      headers: getAuthHeaders(),
    },
  );
  return handleResponse<TrialCaseDossier>(response);
}

/**
 * Submit or update one trial verdict for a suspect.
 */
export async function submitTrialResult(
  trialId: number,
  payload: TrialResultPayload,
): Promise<TrialDecisionFlow> {
  const response = await authorizedFetch(
    `${API_BASE_URL}/trials/${trialId}/result/`,
    {
      method: "POST",
      headers: getAuthHeaders(),
      body: JSON.stringify(payload),
    },
  );
  return handleResponse<TrialDecisionFlow>(response);
}

// ============================================================================
// Rewards API Functions
// ============================================================================

export interface RewardReportRecord {
  id: number;
  informant_id: number;
  suspect_id: number | null;
  case_id: number | null;
  status:
    | "pending_officer_review"
    | "pending_investigator_review"
    | "approved"
    | "rejected";
  can_review_as_officer?: boolean;
  can_review_as_investigator?: boolean;
  description: string;
  officer_review_note: string;
  investigator_review_note: string;
  issued_reward?: {
    id: number;
    amount: number;
    reward_code: string;
    is_active: boolean;
    created_at: string;
  } | null;
  info: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

export interface IssuedRewardRecord {
  id: number;
  report_id: number;
  report_status: string;
  case_id: number | null;
  suspect_id: number | null;
  amount: number;
  reward_code: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface CreateRewardReportPayload {
  suspect_id?: number;
  case_id?: number;
  description?: string;
  info?: Record<string, unknown>;
}

export interface ReviewRewardReportPayload {
  action: "approve" | "reject";
  note?: string;
  reward_amount?: number;
}

export interface RewardValidationPayload {
  national_id: string;
  reward_code: string;
}

export interface RewardValidationResponse {
  valid: boolean;
  message: string;
  reward_id?: number;
  report_id?: number;
  amount?: number;
  informant?: {
    id: number;
    name: string;
    national_id: string;
  };
}

export async function getRewardReports(): Promise<RewardReportRecord[]> {
  const response = await authorizedFetch(`${API_BASE_URL}/rewards/reports/`, {
    headers: getAuthHeaders(),
  });
  return handleResponse<RewardReportRecord[]>(response);
}

export async function getMyRewards(): Promise<IssuedRewardRecord[]> {
  const response = await authorizedFetch(`${API_BASE_URL}/rewards/my/`, {
    headers: getAuthHeaders(),
  });
  return handleResponse<IssuedRewardRecord[]>(response);
}

export async function getRewardReport(
  reportId: number,
): Promise<RewardReportRecord> {
  const response = await authorizedFetch(
    `${API_BASE_URL}/rewards/reports/${reportId}/`,
    {
      headers: getAuthHeaders(),
    },
  );
  return handleResponse<RewardReportRecord>(response);
}

export async function createRewardReport(
  payload: CreateRewardReportPayload,
): Promise<RewardReportRecord> {
  const response = await authorizedFetch(`${API_BASE_URL}/rewards/reports/`, {
    method: "POST",
    headers: getAuthHeaders(),
    body: JSON.stringify(payload),
  });
  return handleResponse<RewardReportRecord>(response);
}

export async function reviewRewardReport(
  reportId: number,
  payload: ReviewRewardReportPayload,
): Promise<{ id: number; status: string; message: string }> {
  const response = await authorizedFetch(
    `${API_BASE_URL}/rewards/reports/${reportId}/reviews/`,
    {
      method: "POST",
      headers: getAuthHeaders(),
      body: JSON.stringify(payload),
    },
  );
  return handleResponse<{ id: number; status: string; message: string }>(
    response,
  );
}

export async function validateRewardCode(
  payload: RewardValidationPayload,
): Promise<RewardValidationResponse> {
  const response = await authorizedFetch(
    `${API_BASE_URL}/rewards/reward-validations/`,
    {
      method: "POST",
      headers: getAuthHeaders(),
      body: JSON.stringify(payload),
    },
  );
  return handleResponse<RewardValidationResponse>(response);
}

// ============================================================================
// Admin Role Management API Functions
// ============================================================================

export interface Role {
  id: number;
  name: string;
  description: string;
  group: number | null;
  group_name: string | null;
  is_active: boolean;
  is_exclusive: boolean;
  permissions_count: number;
  created_at: string;
  updated_at: string;
}

export interface RoleWithPermissions {
  id: number;
  name: string;
  description: string;
  group_name: string | null;
  is_active: boolean;
  is_exclusive: boolean;
  permissions: PermissionOption[];
}

export interface RoleMinimal {
  id: number;
  name: string;
  is_active: boolean;
  is_exclusive: boolean;
}

export interface AdminUserRoleRecord {
  id: number;
  username: string;
  first_name: string;
  last_name: string;
  full_name: string;
  email: string;
  phone: string;
  national_id: string;
  is_active: boolean;
  is_staff: boolean;
  main_role: number | null;
  role_name: string | null;
  created_at: string;
  updated_at: string;
}

export interface PermissionOption {
  codename: string;
  name: string;
  app_label: string;
}

export interface RoleCreateUpdatePayload {
  name: string;
  description?: string;
  is_active?: boolean;
  is_exclusive?: boolean;
  /**
   * List of permission codenames in "app_label.codename" format.
   * Example: "accounts.manage_role"
   */
  permission_codenames?: string[];
}

/**
 * List all roles in the system (admin-only).
 */
export async function getRoles(): Promise<Role[]> {
  const response = await authorizedFetch(`${API_BASE_URL}/accounts/roles/`, {
    headers: getAuthHeaders(),
  });
  return handleResponse<Role[]>(response);
}

/**
 * Get details for a single role by id.
 */
export async function getRole(roleId: number): Promise<Role> {
  const response = await authorizedFetch(
    `${API_BASE_URL}/accounts/roles/${roleId}/`,
    {
      headers: getAuthHeaders(),
    },
  );
  return handleResponse<Role>(response);
}

/**
 * Get a single role together with its current permissions.
 */
export async function getRolePermissions(
  roleId: number,
): Promise<RoleWithPermissions> {
  const response = await authorizedFetch(
    `${API_BASE_URL}/accounts/roles/${roleId}/permissions/`,
    {
      headers: getAuthHeaders(),
    },
  );
  return handleResponse<RoleWithPermissions>(response);
}

/**
 * Create a new role.
 */
export async function createRole(
  payload: RoleCreateUpdatePayload,
): Promise<Role> {
  const response = await authorizedFetch(
    `${API_BASE_URL}/accounts/roles/create/`,
    {
      method: "POST",
      headers: getAuthHeaders(),
      body: JSON.stringify(payload),
    },
  );
  return handleResponse<Role>(response);
}

/**
 * Update an existing role.
 */
export async function updateRole(
  roleId: number,
  payload: RoleCreateUpdatePayload,
): Promise<Role> {
  const response = await authorizedFetch(
    `${API_BASE_URL}/accounts/roles/${roleId}/update/`,
    {
      method: "PATCH",
      headers: getAuthHeaders(),
      body: JSON.stringify(payload),
    },
  );
  return handleResponse<Role>(response);
}

/**
 * Delete a role.
 */
export async function deleteRole(roleId: number): Promise<void> {
  const response = await authorizedFetch(
    `${API_BASE_URL}/accounts/roles/${roleId}/delete/`,
    {
      method: "DELETE",
      headers: getAuthHeaders(),
    },
  );

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(
      (errorData as any).detail ||
        (errorData as any).message ||
        `HTTP ${response.status}`,
    );
  }
}

/**
 * Get all available permissions that can be assigned to roles.
 */
export async function getAvailablePermissions(): Promise<PermissionOption[]> {
  const response = await authorizedFetch(
    `${API_BASE_URL}/accounts/roles/permissions/`,
    {
      headers: getAuthHeaders(),
    },
  );
  const data = await handleResponse<{ permissions: PermissionOption[] }>(
    response,
  );
  return data.permissions;
}

/**
 * Get all active roles that can be assigned to users.
 * Public endpoint, but we still hit it with auth headers when available.
 */
export async function getAvailableRoles(): Promise<RoleMinimal[]> {
  const response = await authorizedFetch(
    `${API_BASE_URL}/accounts/roles/available/`,
    {
      headers: getAuthHeaders(),
    },
  );
  return handleResponse<RoleMinimal[]>(response);
}

/**
 * List users for admin role assignment.
 */
export async function getUsersForRoleManagement(): Promise<
  AdminUserRoleRecord[]
> {
  const response = await authorizedFetch(`${API_BASE_URL}/accounts/users/`, {
    headers: getAuthHeaders(),
  });
  return handleResponse<AdminUserRoleRecord[]>(response);
}

/**
 * Update a user's main role.
 */
export async function updateUserRole(
  userId: number,
  mainRoleId: number | null,
): Promise<AdminUserRoleRecord> {
  const response = await authorizedFetch(
    `${API_BASE_URL}/accounts/users/${userId}/role/`,
    {
      method: "PATCH",
      headers: getAuthHeaders(),
      body: JSON.stringify({ main_role: mainRoleId }),
    },
  );
  return handleResponse<AdminUserRoleRecord>(response);
}
