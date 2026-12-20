const API_BASE = "/api/v1";

export function getToken(): string | null {
  return localStorage.getItem("mngre_token");
}

export function setToken(token: string | null): void {
  if (token) localStorage.setItem("mngre_token", token);
  else localStorage.removeItem("mngre_token");
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const token = getToken();
  const headers: Record<string, string> = {
    ...(init.headers as Record<string, string> | undefined),
  };
  if (!(init.body instanceof FormData) && !(init.body instanceof URLSearchParams)) {
    headers["Content-Type"] = headers["Content-Type"] ?? "application/json";
  }
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const res = await fetch(`${API_BASE}${path}`, { ...init, headers });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`HTTP ${res.status}: ${text}`);
  }
  return res.json() as Promise<T>;
}

export interface HealthResponse {
  status: string;
  service: string;
  version: string;
}

export interface DeviceSummary {
  device_ref: string;
  device_model: string;
  os_version: string;
  status: string;
  created_at: string;
}

export interface DataQualitySummary {
  total_records: number;
  missingness_pct: Record<string, number>;
  stale_records_count: number;
  stale_threshold_seconds: number;
  source_distribution: Record<string, number>;
  rat_distribution: Record<string, number>;
  unique_cells: number;
  unique_devices: number;
}

export interface PositionEstimateOut {
  request_id: string;
  status: string;
  latitude: number | null;
  longitude: number | null;
  crs: string;
  method: string;
  radius_m: number | null;
  confidence_level: number | null;
  calibration_status: string;
  sources: string[];
  warnings: string[];
  failure_reason?: string | null;
  algorithm_version: string;
  timestamp: string;
}

export interface OperatorStatus {
  provider_name: string;
  status: string;
  supported_interfaces: string[];
  missing_capabilities: string[];
  notes: string;
}

export const api = {
  health: () => request<HealthResponse>("/health"),
  register: (email: string, password: string, role = "researcher") =>
    request<{ id: number; email: string; role: string }>("/users/register", {
      method: "POST",
      body: JSON.stringify({ email, password, role }),
    }),
  login: async (email: string, password: string) => {
    const form = new URLSearchParams({ username: email, password });
    const res = await request<{ access_token: string; role: string }>("/auth/token", {
      method: "POST",
      body: form,
    });
    setToken(res.access_token);
    return res;
  },
  listDevices: () => request<DeviceSummary[]>("/devices"),
  enrollDevice: (raw_identifier: string, device_model: string, os_version: string) =>
    request<{ device_ref: string; status: string }>("/devices/enroll", {
      method: "POST",
      body: JSON.stringify({ raw_identifier, device_model, os_version }),
    }),
  grantConsent: (device_ref: string, purpose = "controlled_research") =>
    request<{ authorisation_ref: string; status: string }>("/consents", {
      method: "POST",
      body: JSON.stringify({ device_ref, purpose, scope: "cellular_and_gnss" }),
    }),
  revokeConsent: (authorisation_ref: string) =>
    request<{ authorisation_ref: string; status: string }>(`/consents/${authorisation_ref}/revoke`, {
      method: "POST",
    }),
  dataQuality: () => request<DataQualitySummary>("/data-quality"),
  operatorStatus: () => request<OperatorStatus>("/integrations/operator"),
  estimatePosition: (
    device_ref: string,
    authorisation_ref: string,
    method: "cell_id" | "weighted_centroid" | "multilateration_nls"
  ) =>
    request<PositionEstimateOut>("/position/estimate", {
      method: "POST",
      body: JSON.stringify({ device_ref, authorisation_ref, method, purpose: "controlled_research" }),
    }),
};
