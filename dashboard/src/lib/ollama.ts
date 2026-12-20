export interface OllamaOrchestrationInfo {
  auto: boolean;
  litellm_enabled?: boolean;
  providers: {
    ollama: string[];
    groq: string[];
    nvidia: string[];
    litellm?: string[];
  };
}

export interface OllamaModelsCatalog {
  models: string[];
  orchestration?: OllamaOrchestrationInfo;
}

export interface WslProject {
  name: string;
  has_git: boolean;
  branch: string | null;
}

export interface WslProjectsResponse {
  root_configured: boolean;
  projects: WslProject[];
}

export interface OllamaNodeProfile {
  id: string;
  name: string;
  endpoint: string;
  token: string;
}

export type OllamaChatMode = "chat" | "propose_diff";

export type OllamaTaskCategory =
  | "arquitectura"
  | "edicion_codigo"
  | "boilerplate"
  | "secretos_offline"
  | "vision"
  | "navegacion"
  | "auditoria"
  | "documentacion_wiki";

export type OllamaStackProfile = "python" | "nodejs" | "wordpress" | "otro";

export interface OllamaTelemetrySummary {
  days: number;
  total_calls: number;
  ok_calls: number;
  fail_calls: number;
  est_in_tokens: number;
  est_out_tokens: number;
  retries: number;
  truncated: number;
  quota_alerts: number;
  lowest_quota_remaining_pct: number | null;
  quota_alert_active: boolean;
  latest_quota_by_provider: Record<string, number>;
}

export interface OllamaMetaInfo {
  provider: string;
  model: string;
  reason?: string;
  fallback_from?: string;
}

export type OllamaStreamEvent =
  | { type: "meta"; provider: string; model: string; reason?: string; fallback_from?: string }
  | { type: "token"; content: string }
  | { type: "done" }
  | { type: "error"; detail: string };

export interface StreamOllamaOptions {
  project?: string;
  files?: string[];
  mode?: OllamaChatMode;
  taskCategory?: OllamaTaskCategory;
  stack?: OllamaStackProfile;
  onMeta?: (meta: OllamaMetaInfo) => void;
}

const CONNECT_TIMEOUT_MS = 20000;
const IDLE_TIMEOUT_MS = 45000;
const PROFILES_STORAGE_KEY = "xeon_ollama_profiles";
const ACTIVE_PROFILE_STORAGE_KEY = "xeon_ollama_active_profile_id";

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

export function normalizeOllamaAgentUrl(value: string): string {
  let url: URL;
  try {
    url = new URL(value.trim());
  } catch {
    throw new Error("Ingresa una URL válida del agente.");
  }

  const isTailnetHttps =
    url.protocol === "https:" &&
    url.hostname.endsWith(".ts.net") &&
    url.port === "";
  const isLocalDevelopment =
    url.protocol === "http:" &&
    ["localhost", "127.0.0.1"].includes(url.hostname) &&
    url.port === "8765";

  if (
    (!isTailnetHttps && !isLocalDevelopment) ||
    url.username ||
    url.password ||
    url.pathname !== "/" ||
    url.search ||
    url.hash
  ) {
    throw new Error(
      "Usa la URL HTTPS de Tailscale Serve o http://localhost:8765 en desarrollo.",
    );
  }

  return url.origin;
}

export function loadOllamaProfiles(): OllamaNodeProfile[] {
  if (typeof window === "undefined") {
    return [];
  }
  try {
    const raw = window.localStorage.getItem(PROFILES_STORAGE_KEY);
    if (!raw) {
      return [];
    }
    const parsed = JSON.parse(raw) as unknown;
    if (!Array.isArray(parsed)) {
      return [];
    }
    return parsed.filter(
      (item): item is OllamaNodeProfile =>
        isRecord(item) &&
        typeof item.id === "string" &&
        typeof item.name === "string" &&
        typeof item.endpoint === "string" &&
        typeof item.token === "string" &&
        item.endpoint.trim().length > 0 &&
        item.token.trim().length > 0,
    );
  } catch {
    return [];
  }
}

function saveOllamaProfiles(profiles: OllamaNodeProfile[]): void {
  if (typeof window !== "undefined") {
    window.localStorage.setItem(PROFILES_STORAGE_KEY, JSON.stringify(profiles));
  }
}

export function getActiveOllamaProfileId(): string {
  if (typeof window === "undefined") {
    return "";
  }
  return window.localStorage.getItem(ACTIVE_PROFILE_STORAGE_KEY) || "";
}

export function setActiveOllamaProfileId(profileId: string): void {
  if (typeof window === "undefined") {
    return;
  }
  if (profileId) {
    window.localStorage.setItem(ACTIVE_PROFILE_STORAGE_KEY, profileId);
  } else {
    window.localStorage.removeItem(ACTIVE_PROFILE_STORAGE_KEY);
  }
}

export function upsertOllamaProfile(input: {
  id?: string;
  name: string;
  endpoint: string;
  token: string;
}): { profiles: OllamaNodeProfile[]; saved: OllamaNodeProfile } {
  const normalizedEndpoint = normalizeOllamaAgentUrl(input.endpoint);
  const cleanToken = requireToken(input.token);
  const cleanName = input.name.trim() || new URL(normalizedEndpoint).hostname;
  const existing = loadOllamaProfiles();

  const targetId =
    input.id ||
    existing.find((p) => p.endpoint === normalizedEndpoint)?.id ||
    `node-${Date.now()}`;

  const saved: OllamaNodeProfile = {
    id: targetId,
    name: cleanName,
    endpoint: normalizedEndpoint,
    token: cleanToken,
  };

  const next = existing.some((p) => p.id === targetId)
    ? existing.map((p) => (p.id === targetId ? saved : p))
    : [...existing, saved];

  saveOllamaProfiles(next);
  setActiveOllamaProfileId(saved.id);
  return { profiles: next, saved };
}

export function deleteOllamaProfile(profileId: string): OllamaNodeProfile[] {
  const next = loadOllamaProfiles().filter((p) => p.id !== profileId);
  saveOllamaProfiles(next);
  if (getActiveOllamaProfileId() === profileId) {
    setActiveOllamaProfileId(next[0]?.id || "");
  }
  return next;
}

async function readJson(response: Response): Promise<unknown> {
  try {
    return (await response.json()) as unknown;
  } catch (error) {
    if (error instanceof SyntaxError) {
      throw new Error("El agente devolvió una respuesta JSON inválida.");
    }
    throw error;
  }
}

function responseError(payload: unknown, statusCode: number): Error {
  if (isRecord(payload) && typeof payload.detail === "string") {
    return new Error(payload.detail);
  }
  return new Error(`El agente respondió HTTP ${statusCode}.`);
}

function requireToken(token: string): string {
  const normalized = token.trim();
  if (!normalized) {
    throw new Error("Ingresa el token privado de este agente.");
  }
  return normalized;
}

async function fetchAgentJson(
  endpoint: string,
  token: string,
  path: string,
  options?: { method?: "GET" | "POST" | "DELETE"; body?: unknown },
): Promise<unknown> {
  const baseUrl = normalizeOllamaAgentUrl(endpoint);
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), CONNECT_TIMEOUT_MS);
  const method = options?.method || "GET";
  const headers: Record<string, string> = {
    Authorization: `Bearer ${requireToken(token)}`,
  };
  let body: string | undefined;
  if (options?.body !== undefined) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(options.body);
  }
  let response: Response;

  try {
    response = await fetch(`${baseUrl}${path}`, {
      method,
      headers,
      body,
      signal: controller.signal,
    });
  } catch (error) {
    if (controller.signal.aborted) {
      throw new Error("El agente no respondió en 20 segundos.");
    }
    if (error instanceof TypeError) {
      throw new Error(
        "No se alcanzó el agente. Verifica Tailscale, Tailscale Serve y el origen CORS.",
      );
    }
    throw error;
  } finally {
    clearTimeout(timeout);
  }

  const payload = await readJson(response);
  if (!response.ok) {
    throw responseError(payload, response.status);
  }
  return payload;
}

export async function fetchOllamaCatalog(
  endpoint: string,
  token: string,
): Promise<OllamaModelsCatalog> {
  const payload = await fetchAgentJson(endpoint, token, "/api/models");
  if (!isRecord(payload) || !Array.isArray(payload.models)) {
    throw new Error("El agente devolvió una lista de modelos inválida.");
  }

  const models = payload.models.filter(
    (model): model is string => typeof model === "string",
  );

  let orchestration: OllamaOrchestrationInfo | undefined;
  if (isRecord(payload.orchestration) && isRecord(payload.orchestration.providers)) {
    const p = payload.orchestration.providers;
    const toStringList = (val: unknown): string[] =>
      Array.isArray(val) ? val.filter((x): x is string => typeof x === "string") : [];
    orchestration = {
      auto: Boolean(payload.orchestration.auto),
      litellm_enabled: Boolean(payload.orchestration.litellm_enabled),
      providers: {
        ollama: toStringList(p.ollama),
        groq: toStringList(p.groq),
        nvidia: toStringList(p.nvidia),
        litellm: toStringList(p.litellm),
      },
    };
  }

  return { models, orchestration };
}

export async function fetchOllamaModels(
  endpoint: string,
  token: string,
): Promise<string[]> {
  const catalog = await fetchOllamaCatalog(endpoint, token);
  return catalog.models;
}

export async function fetchWslProjects(
  endpoint: string,
  token: string,
): Promise<WslProjectsResponse> {
  const payload = await fetchAgentJson(endpoint, token, "/api/projects");
  if (!isRecord(payload) || !Array.isArray(payload.projects)) {
    return { root_configured: false, projects: [] };
  }

  const projects = payload.projects
    .filter(
      (item): item is Record<string, unknown> =>
        isRecord(item) && typeof item.name === "string",
    )
    .map((item) => ({
      name: item.name as string,
      has_git: Boolean(item.has_git),
      branch: typeof item.branch === "string" ? item.branch : null,
    }));

  return {
    root_configured: Boolean(payload.root_configured),
    projects,
  };
}

export async function fetchWslProjectFiles(
  endpoint: string,
  token: string,
  project: string,
): Promise<string[]> {
  const encoded = encodeURIComponent(project);
  const payload = await fetchAgentJson(
    endpoint,
    token,
    `/api/projects/${encoded}/files`,
  );
  if (!isRecord(payload) || !Array.isArray(payload.files)) {
    return [];
  }
  return payload.files.filter((item): item is string => typeof item === "string");
}

export function validateLineRange(raw: string): string {
  const trimmed = raw.trim();
  if (!trimmed) {
    return "";
  }
  const match = /^(?:#?L)?(\d+)-L?(\d+)$/i.exec(trimmed);
  if (!match) {
    throw new Error("Rango inválido. Usa el formato #L10-L45 (o déjalo vacío).");
  }
  const start = Number.parseInt(match[1], 10);
  const end = Number.parseInt(match[2], 10);
  if (start < 1 || end < start || end > 5000) {
    throw new Error("El rango de líneas debe cumplir 1 <= inicio <= fin <= 5000.");
  }
  return `#L${start}-L${end}`;
}

export async function fetchTelemetrySummary(
  endpoint: string,
  token: string,
): Promise<OllamaTelemetrySummary | null> {
  try {
    const payload = await fetchAgentJson(endpoint, token, "/api/telemetry/summary");
    if (!isRecord(payload) || typeof payload.total_calls !== "number") {
      return null;
    }
    const latestQuota: Record<string, number> = {};
    if (isRecord(payload.latest_quota_by_provider)) {
      for (const [k, v] of Object.entries(payload.latest_quota_by_provider)) {
        if (typeof v === "number") {
          latestQuota[k] = v;
        }
      }
    }
    return {
      days: typeof payload.days === "number" ? payload.days : 7,
      total_calls: payload.total_calls,
      ok_calls: typeof payload.ok_calls === "number" ? payload.ok_calls : 0,
      fail_calls: typeof payload.fail_calls === "number" ? payload.fail_calls : 0,
      est_in_tokens: typeof payload.est_in_tokens === "number" ? payload.est_in_tokens : 0,
      est_out_tokens: typeof payload.est_out_tokens === "number" ? payload.est_out_tokens : 0,
      retries: typeof payload.retries === "number" ? payload.retries : 0,
      truncated: typeof payload.truncated === "number" ? payload.truncated : 0,
      quota_alerts: typeof payload.quota_alerts === "number" ? payload.quota_alerts : 0,
      lowest_quota_remaining_pct:
        typeof payload.lowest_quota_remaining_pct === "number"
          ? payload.lowest_quota_remaining_pct
          : null,
      quota_alert_active: Boolean(payload.quota_alert_active),
      latest_quota_by_provider: latestQuota,
    };
  } catch {
    return null;
  }
}

function parseEventFrame(frame: string): OllamaStreamEvent | null {
  const dataLine = frame
    .split(/\r?\n/)
    .find((line) => line.startsWith("data:"));
  if (!dataLine) {
    return null;
  }

  let payload: unknown;
  try {
    payload = JSON.parse(dataLine.slice(5).trim()) as unknown;
  } catch (error) {
    if (error instanceof SyntaxError) {
      throw new Error("El agente envió un evento inválido.");
    }
    throw error;
  }

  if (!isRecord(payload) || typeof payload.type !== "string") {
    throw new Error("El agente envió un evento inválido.");
  }
  if (
    payload.type === "meta" &&
    typeof payload.provider === "string" &&
    typeof payload.model === "string"
  ) {
    return {
      type: "meta",
      provider: payload.provider,
      model: payload.model,
      reason: typeof payload.reason === "string" ? payload.reason : undefined,
      fallback_from:
        typeof payload.fallback_from === "string" ? payload.fallback_from : undefined,
    };
  }
  if (payload.type === "token" && typeof payload.content === "string") {
    return { type: "token", content: payload.content };
  }
  if (payload.type === "done") {
    return { type: "done" };
  }
  if (payload.type === "error" && typeof payload.detail === "string") {
    return { type: "error", detail: payload.detail };
  }
  throw new Error("El agente envió un tipo de evento desconocido.");
}

async function readWithIdleTimeout(
  reader: ReadableStreamDefaultReader<Uint8Array>,
  controller: AbortController,
): Promise<ReadableStreamReadResult<Uint8Array>> {
  let timeout: ReturnType<typeof setTimeout> | undefined;
  try {
    return await Promise.race([
      reader.read(),
      new Promise<ReadableStreamReadResult<Uint8Array>>((_, reject) => {
        timeout = setTimeout(() => {
          controller.abort();
          reject(new Error("El modelo no envió datos durante 45 segundos."));
        }, IDLE_TIMEOUT_MS);
      }),
    ]);
  } finally {
    if (timeout) {
      clearTimeout(timeout);
    }
  }
}

export async function streamOllamaPrompt(
  endpoint: string,
  token: string,
  model: string,
  prompt: string,
  onToken: (token: string) => void,
  options?: StreamOllamaOptions,
): Promise<void> {
  const baseUrl = normalizeOllamaAgentUrl(endpoint);
  const controller = new AbortController();
  const connectTimeout = setTimeout(
    () => controller.abort(),
    CONNECT_TIMEOUT_MS,
  );
  let response: Response;

  const requestBody: Record<string, unknown> = {
    model,
    prompt,
    mode: options?.mode || "chat",
  };
  if (options?.taskCategory) {
    requestBody.task_category = options.taskCategory;
  }
  if (options?.stack) {
    requestBody.stack = options.stack;
  }
  if (options?.project) {
    requestBody.project = options.project;
    if (options.files && options.files.length > 0) {
      requestBody.files = options.files;
    }
  }

  try {
    response = await fetch(`${baseUrl}/api/chat`, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${requireToken(token)}`,
        "Content-Type": "application/json",
        Accept: "text/event-stream",
      },
      body: JSON.stringify(requestBody),
      signal: controller.signal,
    });
  } catch (error) {
    if (controller.signal.aborted) {
      throw new Error("El agente no respondió en 20 segundos.");
    }
    if (error instanceof TypeError) {
      throw new Error(
        "No se alcanzó el agente. Verifica Tailscale, Tailscale Serve y el origen CORS.",
      );
    }
    throw error;
  } finally {
    clearTimeout(connectTimeout);
  }

  if (!response.ok) {
    throw responseError(await readJson(response), response.status);
  }
  if (!response.body) {
    throw new Error("El agente no habilitó la respuesta progresiva.");
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let completed = false;

  const processFrame = (frame: string): void => {
    const event = parseEventFrame(frame);
    if (!event) {
      return;
    }
    if (event.type === "meta") {
      options?.onMeta?.({
        provider: event.provider,
        model: event.model,
        reason: event.reason,
        fallback_from: event.fallback_from,
      });
    } else if (event.type === "token") {
      onToken(event.content);
    } else if (event.type === "error") {
      throw new Error(event.detail);
    } else {
      completed = true;
    }
  };

  while (!completed) {
    const result = await readWithIdleTimeout(reader, controller);
    if (result.done) {
      buffer += decoder.decode();
      if (buffer.trim()) {
        processFrame(buffer);
      }
      break;
    }

    buffer += decoder.decode(result.value, { stream: true });
    const frames = buffer.split(/\r?\n\r?\n/);
    buffer = frames.pop() || "";
    for (const frame of frames) {
      processFrame(frame);
      if (completed) {
        break;
      }
    }
  }

  if (!completed) {
    throw new Error("La conexión terminó antes de completar la respuesta.");
  }
}

export interface DshJob {
  job_id: string;
  repo: string;
  status: string;
  max_tasks: number;
  created_at: string;
  finished_at: string | null;
  elapsed_s: number | null;
  returncode: number | null;
}

export interface DshJobsResponse {
  active_job_id: string | null;
  allowed_repos: string[];
  jobs: DshJob[];
}

export async function fetchDshJobs(
  endpoint: string,
  token: string,
): Promise<DshJobsResponse> {
  const payload = await fetchAgentJson(endpoint, token, "/api/agents/jobs");
  if (!isRecord(payload)) {
    throw new Error("Respuesta inválida de /api/agents/jobs.");
  }
  return {
    active_job_id:
      typeof payload.active_job_id === "string" ? payload.active_job_id : null,
    allowed_repos: Array.isArray(payload.allowed_repos)
      ? payload.allowed_repos.filter((x): x is string => typeof x === "string")
      : [],
    jobs: Array.isArray(payload.jobs) ? (payload.jobs as DshJob[]) : [],
  };
}

export async function launchDshJob(
  endpoint: string,
  token: string,
  input: { repo: string; brief: string; max_tasks: number },
): Promise<DshJob> {
  const payload = await fetchAgentJson(endpoint, token, "/api/agents/jobs", {
    method: "POST",
    body: input,
  });
  if (!isRecord(payload) || !isRecord(payload.job)) {
    throw new Error("Respuesta inválida al lanzar el job dsh.");
  }
  return payload.job as unknown as DshJob;
}

export async function cancelDshJob(
  endpoint: string,
  token: string,
  jobId: string,
): Promise<DshJob> {
  const payload = await fetchAgentJson(
    endpoint,
    token,
    `/api/agents/jobs/${encodeURIComponent(jobId)}`,
    { method: "DELETE" },
  );
  if (!isRecord(payload) || !isRecord(payload.job)) {
    throw new Error("Respuesta inválida al cancelar el job dsh.");
  }
  return payload.job as unknown as DshJob;
}

export interface LocalServiceInfo {
  name: string;
  kind: "docker" | "process" | "script";
  state: string;
  managed_pid?: number | null;
  actions: string[];
}

export async function fetchLocalServices(
  endpoint: string,
  token: string,
): Promise<LocalServiceInfo[]> {
  const payload = await fetchAgentJson(endpoint, token, "/api/services");
  if (!isRecord(payload) || !Array.isArray(payload.services)) {
    throw new Error("Respuesta inválida de /api/services.");
  }
  return payload.services as LocalServiceInfo[];
}

export async function runLocalServiceAction(
  endpoint: string,
  token: string,
  serviceName: string,
  action: string,
): Promise<{ name: string; action: string; status: string; detail?: string }> {
  const payload = await fetchAgentJson(
    endpoint,
    token,
    `/api/services/${encodeURIComponent(serviceName)}/${encodeURIComponent(action)}`,
    { method: "POST" },
  );
  if (!isRecord(payload)) {
    throw new Error("Respuesta inválida al ejecutar acción de servicio.");
  }
  return payload as { name: string; action: string; status: string; detail?: string };
}
