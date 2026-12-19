/**
 * Cliente de Conexión HTTP hacia el Cloud Relay.
 */

import { getSessionToken, clearSessionToken } from "./crypto";

const DEFAULT_CLOUD_RELAY_URL = "https://xeon-nexus-cloud-relay.onrender.com";

export function getCloudRelayBaseUrl(): string {
  if (typeof window !== "undefined") {
    const custom = localStorage.getItem("xeon_relay_url");
    if (custom) return custom;
  }
  return process.env.NEXT_PUBLIC_CLOUD_RELAY_URL || DEFAULT_CLOUD_RELAY_URL;
}

export function setCloudRelayBaseUrl(url: string): void {
  if (typeof window !== "undefined") {
    localStorage.setItem("xeon_relay_url", url);
  }
}

export interface TelemetryData {
  node_name: string | null;
  timestamp: string | null;
  received_at?: string | null;
  online?: boolean;
  age_seconds?: number | null;
  hydrated?: boolean;
  cpu: {
    percent: number;
    cores_count: number;
  };
  memory: {
    total_mb: number;
    used_mb: number;
    free_mb: number;
    percent: number;
  };
  temperatures: Array<{
    label: string;
    celsius: number;
  }>;
  ai: {
    active: boolean;
    status: string;
    model: string | null;
    tok_s: number;
    ttft_ms: number;
  };
  mining: {
    active: boolean;
    status: string;
    hashrate: number;
    threads: number;
    accepted: number;
  };
  network: {
    cockpit_port: number;
    ilo_status: string;
  };
}

export interface ContainerMetric {
  status: string;
  rx_bytes: number;
  tx_bytes: number;
  rx_today?: number;
  tx_today?: number;
}

export interface MystNodeMetric {
  status: string;
  version?: string | null;
  uptime?: string | null;
  uptime_s?: number;
  monitoring_status?: string | null;
  services_running?: number;
  services_total?: number;
  authenticated?: boolean;
  earnings_total_myst?: number | null;
  earnings_claimable_myst?: number | null;
  earnings_30d_myst?: number | null;
  sessions_count_30d?: number | null;
  bytes_received_30d?: number | null;
  bytes_sent_30d?: number | null;
}

export interface DeviceMetrics {
  device: string;
  timestamp: number;
  received_at?: string;
  online?: boolean;
  age_seconds?: number | null;
  hydrated?: boolean;
  containers: Record<string, ContainerMetric>;
  myst?: MystNodeMetric | null;
}

export interface SnapshotResponse {
  server_time: string;
  supabase_enabled: boolean;
  telemetry_latest: TelemetryData;
  telemetry_by_node: Record<string, TelemetryData>;
  metrics_by_device: Record<string, DeviceMetrics>;
}

export interface ContainerHistoryRow {
  day: string;
  device: string;
  container: string;
  status: string;
  rx_bytes_today: number;
  tx_bytes_today: number;
  rx_bytes_total: number;
  tx_bytes_total: number;
  updated_at: string;
}

export interface ContainerHistoryResponse {
  enabled: boolean;
  days: number;
  history: ContainerHistoryRow[];
}

export async function loginUser(username: string, passwordHash: string): Promise<string> {
  const baseUrl = getCloudRelayBaseUrl();
  const res = await fetch(`${baseUrl}/api/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password_hash: passwordHash }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "Error de autenticación" }));
    throw new Error(err.detail || "Credenciales inválidas");
  }
  const data = await res.json();
  return data.access_token;
}

export async function fetchContainerMetrics(): Promise<Record<string, DeviceMetrics>> {
  const token = getSessionToken();
  const baseUrl = getCloudRelayBaseUrl();
  const res = await fetch(`${baseUrl}/api/metrics`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  if (res.status === 401) {
    clearSessionToken();
    if (typeof window !== "undefined") {
      window.location.href = "./login/";
    }
    throw new Error("Sesión expirada");
  }
  if (!res.ok) {
    throw new Error(`Error HTTP ${res.status} al consultar métricas de contenedores`);
  }
  return res.json();
}

export async function fetchSnapshot(): Promise<SnapshotResponse> {
  const token = getSessionToken();
  const baseUrl = getCloudRelayBaseUrl();
  const res = await fetch(`${baseUrl}/api/snapshot`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  if (res.status === 401) {
    clearSessionToken();
    if (typeof window !== "undefined") {
      window.location.href = "./login/";
    }
    throw new Error("Sesión expirada");
  }
  if (!res.ok) {
    throw new Error(`Error HTTP ${res.status} al consultar snapshot`);
  }
  return res.json();
}

export async function fetchContainerHistory(days: number = 7): Promise<ContainerHistoryResponse> {
  const token = getSessionToken();
  const baseUrl = getCloudRelayBaseUrl();
  const res = await fetch(`${baseUrl}/api/metrics/history?days=${days}`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  if (res.status === 401) {
    clearSessionToken();
    if (typeof window !== "undefined") {
      window.location.href = "./login/";
    }
    throw new Error("Sesión expirada");
  }
  if (!res.ok) {
    throw new Error(`Error HTTP ${res.status} al consultar histórico de tráfico`);
  }
  return res.json();
}

export async function fetchLatestTelemetry(): Promise<TelemetryData> {
  const token = getSessionToken();
  const baseUrl = getCloudRelayBaseUrl();
  const res = await fetch(`${baseUrl}/api/telemetry/latest`, {
    headers: {
      Authorization: `Bearer ${token}`,
    },
  });

  if (res.status === 401) {
    clearSessionToken();
    if (typeof window !== "undefined") {
      window.location.href = "./login/";
    }
    throw new Error("Sesión expirada");
  }

  if (!res.ok) {
    throw new Error(`Error HTTP ${res.status} al consultar telemetría`);
  }

  return res.json();
}

export interface AiAliasSummary {
  alias: string;
  requests: number;
  ok_count: number;
  error_count: number;
  count_429: number;
  prompt_tokens: number;
  cached_tokens: number;
  completion_tokens: number;
  cache_hit_pct: number;
  p50_latency_ms: number;
  p95_latency_ms: number;
}

export interface AiUsageSummaryResponse {
  source: string;
  supabase_enabled: boolean;
  hours: number;
  totals: {
    requests: number;
    ok_count: number;
    error_count: number;
    count_429: number;
    prompt_tokens: number;
    cached_tokens: number;
    completion_tokens: number;
    cache_hit_pct: number;
  };
  by_alias: AiAliasSummary[];
}

export async function fetchAiSummary(hours: number = 24): Promise<AiUsageSummaryResponse> {
  const token = getSessionToken();
  const baseUrl = getCloudRelayBaseUrl();
  const res = await fetch(`${baseUrl}/api/ai/summary?hours=${hours}`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  if (res.status === 401) {
    clearSessionToken();
    if (typeof window !== "undefined") {
      window.location.href = "./login/";
    }
    throw new Error("Sesión expirada");
  }
  if (!res.ok) {
    throw new Error(`Error HTTP ${res.status} al consultar resumen IA`);
  }
  return res.json();
}

export interface AgentRunRow {
  run_id: string;
  source: string;
  repo: string;
  task_id?: string | null;
  status: string;
  elapsed_s?: number | null;
  changed_files?: string[];
  model?: string | null;
  started_at?: string | null;
  updated_at?: string | null;
}

export interface AgentRunsResponse {
  source: string;
  supabase_enabled: boolean;
  runs: AgentRunRow[];
}

export async function fetchAgentRuns(limit: number = 20): Promise<AgentRunsResponse> {
  const token = getSessionToken();
  const baseUrl = getCloudRelayBaseUrl();
  const res = await fetch(`${baseUrl}/api/agents/runs?limit=${limit}`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  if (res.status === 401) {
    clearSessionToken();
    if (typeof window !== "undefined") {
      window.location.href = "./login/";
    }
    throw new Error("Sesión expirada");
  }
  if (!res.ok) {
    throw new Error(`Error HTTP ${res.status} al consultar ejecuciones de agentes`);
  }
  return res.json();
}
