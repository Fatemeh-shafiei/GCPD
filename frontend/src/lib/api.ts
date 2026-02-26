import { getAuthToken } from "../store/authStore";
import type { UserRole } from "../types/roles";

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
    throw new Error(
      errorData.detail ||
        errorData.message ||
        JSON.stringify(errorData) ||
        `HTTP ${response.status}`,
    );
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
  const response = await fetch(`${API_BASE_URL}/complaints/`, {
    method: "POST",
    headers: getAuthHeaders(),
    body: JSON.stringify(payload),
  });
  return handleResponse<Complaint>(response);
}

export async function getComplaint(id: number): Promise<Complaint> {
  const response = await fetch(`${API_BASE_URL}/complaints/${id}/`, {
    headers: getAuthHeaders(),
  });
  return handleResponse<Complaint>(response);
}

export async function getUserComplaints(): Promise<Complaint[]> {
  const response = await fetch(`${API_BASE_URL}/complaints/`, {
    headers: getAuthHeaders(),
  });
  return handleResponse<Complaint[]>(response);
}

export async function updateComplaint(
  id: number,
  payload: Partial<CreateComplaintPayload>,
): Promise<Complaint> {
  const response = await fetch(`${API_BASE_URL}/complaints/${id}/`, {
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
  const response = await fetch(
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
  const response = await fetch(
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
  const response = await fetch(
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
  const response = await fetch(`${API_BASE_URL}/complaints/assigned/`, {
    headers: getAuthHeaders(),
  });
  return handleResponse<Complaint[]>(response);
}

export async function getAssignedComplaint(id: number): Promise<Complaint> {
  const response = await fetch(`${API_BASE_URL}/complaints/assigned/${id}/`, {
    headers: getAuthHeaders(),
  });
  return handleResponse<Complaint>(response);
}

export async function getComplaintForResubmission(
  id: number,
): Promise<Complaint> {
  const response = await fetch(
    `${API_BASE_URL}/complaints/${id}/resubmissions/`,
    {
      headers: getAuthHeaders(),
    },
  );
  return handleResponse<Complaint>(response);
}
