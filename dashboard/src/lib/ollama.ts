export interface OllamaModelsResponse {
  models: string[];
}

export type OllamaStreamEvent =
  | { type: "token"; content: string }
  | { type: "done" }
  | { type: "error"; detail: string };

const CONNECT_TIMEOUT_MS = 20000;
const IDLE_TIMEOUT_MS = 30000;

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

export async function fetchOllamaModels(
  endpoint: string,
  token: string,
): Promise<string[]> {
  const baseUrl = normalizeOllamaAgentUrl(endpoint);
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), CONNECT_TIMEOUT_MS);
  let response: Response;

  try {
    response = await fetch(`${baseUrl}/api/models`, {
      headers: { Authorization: `Bearer ${requireToken(token)}` },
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
  if (!isRecord(payload) || !Array.isArray(payload.models)) {
    throw new Error("El agente devolvió una lista de modelos inválida.");
  }

  const models = payload.models.filter(
    (model): model is string => typeof model === "string",
  );
  return models;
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
          reject(new Error("Ollama no envió datos durante 30 segundos."));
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
): Promise<void> {
  const baseUrl = normalizeOllamaAgentUrl(endpoint);
  const controller = new AbortController();
  const connectTimeout = setTimeout(
    () => controller.abort(),
    CONNECT_TIMEOUT_MS,
  );
  let response: Response;

  try {
    response = await fetch(`${baseUrl}/api/chat`, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${requireToken(token)}`,
        "Content-Type": "application/json",
        Accept: "text/event-stream",
      },
      body: JSON.stringify({ model, prompt }),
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
    if (event.type === "token") {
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
