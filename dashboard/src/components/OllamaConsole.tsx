"use client";

import React, { FormEvent, useCallback, useEffect, useMemo, useState } from "react";
import {
  BookmarkPlus,
  Bot,
  ChevronDown,
  ChevronUp,
  FileCode2,
  FolderGit2,
  KeyRound,
  LoaderCircle,
  RefreshCw,
  Send,
  ShieldCheck,
  Sparkles,
  Trash2,
} from "lucide-react";
import {
  deleteOllamaProfile,
  fetchOllamaCatalog,
  fetchTelemetrySummary,
  fetchWslProjectFiles,
  fetchWslProjects,
  getActiveOllamaProfileId,
  loadOllamaProfiles,
  normalizeOllamaAgentUrl,
  OllamaChatMode,
  OllamaMetaInfo,
  OllamaNodeProfile,
  OllamaOrchestrationInfo,
  OllamaStackProfile,
  OllamaTaskCategory,
  OllamaTelemetrySummary,
  setActiveOllamaProfileId,
  streamOllamaPrompt,
  upsertOllamaProfile,
  validateLineRange,
  WslProject,
} from "../lib/ollama";

const MAX_SELECTED_FILES = 5;

export default function OllamaConsole() {
  const [profiles, setProfiles] = useState<OllamaNodeProfile[]>([]);
  const [selectedProfileId, setSelectedProfileId] = useState("");
  const [profileName, setProfileName] = useState("");
  const [showCredentials, setShowCredentials] = useState(true);

  const [endpoint, setEndpoint] = useState("");
  const [agentToken, setAgentToken] = useState("");
  const [models, setModels] = useState<string[]>([]);
  const [orchestration, setOrchestration] = useState<OllamaOrchestrationInfo | undefined>(
    undefined,
  );
  const [model, setModel] = useState("");

  const [projects, setProjects] = useState<WslProject[]>([]);
  const [projectsRootReady, setProjectsRootReady] = useState(false);
  const [selectedProject, setSelectedProject] = useState("");
  const [projectFiles, setProjectFiles] = useState<string[]>([]);
  const [selectedFiles, setSelectedFiles] = useState<string[]>([]);
  const [fileQuery, setFileQuery] = useState("");
  const [fileLineRanges, setFileLineRanges] = useState<Record<string, string>>({});
  const [loadingFiles, setLoadingFiles] = useState(false);
  const [chatMode, setChatMode] = useState<OllamaChatMode>("chat");
  const [taskCategory, setTaskCategory] = useState<OllamaTaskCategory | "">("");
  const [stackProfile, setStackProfile] = useState<OllamaStackProfile | "">("");
  const [telemetrySummary, setTelemetrySummary] = useState<OllamaTelemetrySummary | null>(null);

  const [prompt, setPrompt] = useState("");
  const [response, setResponse] = useState("");
  const [responseMeta, setResponseMeta] = useState<OllamaMetaInfo | null>(null);
  const [error, setError] = useState("");
  const [checking, setChecking] = useState(false);
  const [sending, setSending] = useState(false);
  const [connected, setConnected] = useState(false);

  const connectWithCredentials = useCallback(
    async (rawEndpoint: string, rawToken: string) => {
      setChecking(true);
      setError("");
      setConnected(false);
      setModels([]);
      setOrchestration(undefined);
      setModel("");

      try {
        const baseUrl = normalizeOllamaAgentUrl(rawEndpoint);
        setEndpoint(baseUrl);
        const [catalog, wslProjects, summary] = await Promise.all([
          fetchOllamaCatalog(baseUrl, rawToken),
          fetchWslProjects(baseUrl, rawToken).catch(() => ({
            root_configured: false,
            projects: [],
          })),
          fetchTelemetrySummary(baseUrl, rawToken),
        ]);

        setModels(catalog.models);
        setOrchestration(catalog.orchestration);
        setModel(catalog.models[0] || "");
        setProjectsRootReady(wslProjects.root_configured);
        setProjects(wslProjects.projects);
        setTelemetrySummary(summary);
        setConnected(true);
        setShowCredentials(false);

        if (catalog.models.length === 0) {
          setError("Agente disponible, pero ningún modelo permitido está instalado.");
        }
      } catch (cause) {
        setShowCredentials(true);
        setError(cause instanceof Error ? cause.message : "No se pudo consultar el agente.");
      } finally {
        setChecking(false);
      }
    },
    [],
  );

  useEffect(() => {
    const storedProfiles = loadOllamaProfiles();
    setProfiles(storedProfiles);
    const activeId = getActiveOllamaProfileId();
    const active =
      storedProfiles.find((item) => item.id === activeId) || storedProfiles[0];
    if (active) {
      setSelectedProfileId(active.id);
      setProfileName(active.name);
      setEndpoint(active.endpoint);
      setAgentToken(active.token);
      void connectWithCredentials(active.endpoint, active.token);
    }
  }, [connectWithCredentials]);

  const handleSelectProfile = (nextId: string) => {
    setSelectedProfileId(nextId);
    setActiveOllamaProfileId(nextId);
    setError("");
    if (!nextId) {
      setProfileName("");
      setEndpoint("");
      setAgentToken("");
      setConnected(false);
      setModels([]);
      setProjects([]);
      setSelectedProject("");
      setShowCredentials(true);
      return;
    }

    const found = profiles.find((item) => item.id === nextId);
    if (found) {
      setProfileName(found.name);
      setEndpoint(found.endpoint);
      setAgentToken(found.token);
      void connectWithCredentials(found.endpoint, found.token);
    }
  };

  const handleSaveProfile = () => {
    setError("");
    try {
      const { profiles: nextProfiles, saved } = upsertOllamaProfile({
        id: selectedProfileId || undefined,
        name: profileName,
        endpoint,
        token: agentToken,
      });
      setProfiles(nextProfiles);
      setSelectedProfileId(saved.id);
      setProfileName(saved.name);
      setEndpoint(saved.endpoint);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "No se pudo guardar el perfil.");
    }
  };

  const handleDeleteProfile = () => {
    if (!selectedProfileId) return;
    const nextProfiles = deleteOllamaProfile(selectedProfileId);
    setProfiles(nextProfiles);
    const nextActive = nextProfiles[0];
    if (nextActive) {
      setSelectedProfileId(nextActive.id);
      setProfileName(nextActive.name);
      setEndpoint(nextActive.endpoint);
      setAgentToken(nextActive.token);
    } else {
      setSelectedProfileId("");
      setProfileName("");
      setEndpoint("");
      setAgentToken("");
      setConnected(false);
      setShowCredentials(true);
    }
  };

  const handleSelectProject = async (projectName: string) => {
    setSelectedProject(projectName);
    setSelectedFiles([]);
    setProjectFiles([]);
    setFileQuery("");
    if (!projectName) {
      setChatMode("chat");
      return;
    }

    setLoadingFiles(true);
    setError("");
    try {
      const files = await fetchWslProjectFiles(endpoint, agentToken, projectName);
      setProjectFiles(files);
    } catch (cause) {
      setError(
        cause instanceof Error
          ? cause.message
          : "No se pudieron listar los archivos del proyecto.",
      );
    } finally {
      setLoadingFiles(false);
    }
  };

  const toggleSelectedFile = (relPath: string) => {
    setSelectedFiles((current) => {
      if (current.includes(relPath)) {
        return current.filter((item) => item !== relPath);
      }
      if (current.length >= MAX_SELECTED_FILES) {
        return current;
      }
      return [...current, relPath];
    });
  };

  const filteredFiles = useMemo(() => {
    const query = fileQuery.trim().toLowerCase();
    if (!query) return projectFiles.slice(0, 60);
    return projectFiles
      .filter((item) => item.toLowerCase().includes(query))
      .slice(0, 60);
  }, [fileQuery, projectFiles]);

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError("");
    setResponse("");
    setResponseMeta(null);
    setSending(true);

    try {
      const filesWithRanges =
        selectedFiles.length > 0
          ? selectedFiles.map((filePath) => {
              const range = validateLineRange(fileLineRanges[filePath] || "");
              return range ? `${filePath}${range}` : filePath;
            })
          : undefined;

      await streamOllamaPrompt(
        endpoint,
        agentToken,
        model,
        prompt,
        (token) => {
          setResponse((current) => current + token);
        },
        {
          project: selectedProject || undefined,
          files: filesWithRanges,
          mode: chatMode,
          taskCategory: taskCategory || undefined,
          stack: stackProfile || undefined,
          onMeta: (meta) => setResponseMeta(meta),
        },
      );
      const updatedSummary = await fetchTelemetrySummary(endpoint, agentToken);
      if (updatedSummary) {
        setTelemetrySummary(updatedSummary);
      }
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "La inferencia no se completó.");
    } finally {
      setSending(false);
    }
  };

  const modelLabel = (id: string): string => {
    if (id === "auto:orchestrate") return "Auto · Orquestador (Nube + fallback Qwen3)";
    if (id.startsWith("litellm:")) return `LiteLLM · ${id.slice(8)}`;
    if (id.startsWith("groq:")) return `Groq · ${id.slice(5)}`;
    if (id.startsWith("nvidia:")) return `NVIDIA NIM · ${id.slice(7)}`;
    return `Ollama Local · ${id}`;
  };

  return (
    <section className="bg-cardbg border border-bordercolor rounded-xl p-5 shadow-lg">
      <div className="flex flex-wrap items-center justify-between gap-3 mb-4 border-b border-bordercolor pb-3">
        <div className="flex items-center gap-2 text-accent font-semibold text-lg">
          <Bot className="w-5 h-5" />
          <h2>Orquestador IA & Proyectos WSL</h2>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => setShowCredentials((current) => !current)}
            className="text-xs px-2.5 py-1 rounded bg-darkbg border border-bordercolor text-gray-300 hover:text-white flex items-center gap-1"
          >
            {showCredentials ? (
              <>
                <ChevronUp className="w-3.5 h-3.5" /> Ocultar conexión
              </>
            ) : (
              <>
                <ChevronDown className="w-3.5 h-3.5" /> Conexión
              </>
            )}
          </button>
          <span
            className={`text-xs px-2.5 py-1 rounded font-mono ${
              connected
                ? "bg-emerald-950/80 border border-emerald-800 text-emerald-300"
                : "bg-gray-800 text-gray-400"
            }`}
          >
            {connected ? "AGENTE CONECTADO" : "SIN VERIFICAR"}
          </span>
          {telemetrySummary && telemetrySummary.lowest_quota_remaining_pct !== null && (
            <span
              className={`text-xs px-2.5 py-1 rounded font-mono border ${
                telemetrySummary.quota_alert_active
                  ? "bg-amber-950/80 border-amber-600 text-amber-300"
                  : "bg-darkbg border-bordercolor text-gray-300"
              }`}
              title="Cuota mínima restante reportada en los últimos 7 días"
            >
              CUOTA {telemetrySummary.lowest_quota_remaining_pct.toFixed(0)}%
              {telemetrySummary.quota_alert_active ? " (<=20%)" : ""}
            </span>
          )}
        </div>
      </div>

      {/* Selector de Perfiles guardados en localStorage */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-3 mb-4 items-end">
        <label className="block lg:col-span-5 text-xs text-gray-300">
          Perfil guardado en este navegador
          <select
            value={selectedProfileId}
            onChange={(event) => handleSelectProfile(event.target.value)}
            disabled={checking || sending}
            className="mt-1 w-full bg-darkbg border border-bordercolor rounded-lg px-3 py-2 text-sm text-white"
          >
            <option value="">+ Nuevo perfil / manual</option>
            {profiles.map((item) => (
              <option key={item.id} value={item.id}>
                {item.name} ({new URL(item.endpoint).hostname})
              </option>
            ))}
          </select>
        </label>

        <div className="lg:col-span-7 flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => void connectWithCredentials(endpoint, agentToken)}
            disabled={checking || sending || !endpoint.trim() || !agentToken.trim()}
            className="px-3.5 py-2 rounded-lg bg-darkbg border border-bordercolor hover:border-gray-600 text-gray-200 transition flex items-center gap-2 text-sm disabled:opacity-50"
          >
            {checking ? (
              <LoaderCircle className="w-4 h-4 animate-spin" />
            ) : (
              <RefreshCw className="w-4 h-4" />
            )}
            {checking ? "Conectando..." : "Conectar"}
          </button>

          {showCredentials && (
            <>
              <button
                type="button"
                onClick={handleSaveProfile}
                disabled={checking || sending || !endpoint.trim() || !agentToken.trim()}
                className="px-3 py-2 rounded-lg bg-blue-950/70 border border-blue-800 hover:bg-blue-900/70 text-blue-200 transition flex items-center gap-1.5 text-sm disabled:opacity-50"
              >
                <BookmarkPlus className="w-4 h-4" />
                {selectedProfileId ? "Actualizar perfil" : "Guardar perfil"}
              </button>
              {selectedProfileId && (
                <button
                  type="button"
                  onClick={handleDeleteProfile}
                  disabled={checking || sending}
                  className="px-3 py-2 rounded-lg bg-red-950/60 border border-red-800/80 hover:bg-red-900/60 text-red-200 transition flex items-center gap-1.5 text-sm disabled:opacity-50"
                  title="Eliminar perfil guardado"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              )}
            </>
          )}
        </div>
      </div>

      {showCredentials && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-3 mb-4 p-3 rounded-lg bg-darkbg/50 border border-bordercolor/80">
          <label className="block text-xs text-gray-300">
            Nombre del nodo
            <input
              type="text"
              value={profileName}
              onChange={(event) => setProfileName(event.target.value)}
              placeholder="Ej. Laptop Windows"
              className="mt-1 w-full bg-darkbg border border-bordercolor rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-accent"
            />
          </label>
          <label className="block text-xs text-gray-300">
            URL HTTPS de Tailscale Serve
            <input
              type="url"
              value={endpoint}
              onChange={(event) => {
                setEndpoint(event.target.value);
                setConnected(false);
                setModels([]);
              }}
              placeholder="https://nodo.<tailnet>.ts.net"
              autoComplete="url"
              className="mt-1 w-full bg-darkbg border border-bordercolor rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-accent"
            />
          </label>
          <label className="block text-xs text-gray-300">
            Token privado del agente
            <span className="relative block mt-1">
              <KeyRound className="absolute left-3 top-2.5 w-4 h-4 text-gray-500" />
              <input
                type="password"
                value={agentToken}
                onChange={(event) => {
                  setAgentToken(event.target.value);
                  setConnected(false);
                  setModels([]);
                }}
                placeholder="Token configurado en el nodo"
                autoComplete="off"
                className="w-full bg-darkbg border border-bordercolor rounded-lg pl-9 pr-3 py-2 text-sm text-white focus:outline-none focus:border-accent"
              />
            </span>
          </label>
        </div>
      )}

      {/* Selector de Modelo / Orquestación y Proyecto WSL */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-3 mb-4">
        <label className="block text-xs text-gray-300">
          Modelo / Orquestación
          <select
            value={model}
            onChange={(event) => setModel(event.target.value)}
            disabled={models.length === 0 || sending}
            className="mt-1 w-full bg-darkbg border border-bordercolor rounded-lg px-3 py-2 text-sm text-white disabled:opacity-50"
          >
            {models.length === 0 && <option value="">Conecta para cargar modelos</option>}
            {orchestration ? (
              <>
                {orchestration.auto && (
                  <optgroup label="Orquestación inteligente">
                    <option value="auto:orchestrate">
                      {modelLabel("auto:orchestrate")}
                    </option>
                  </optgroup>
                )}
                {orchestration.providers.litellm &&
                  orchestration.providers.litellm.length > 0 && (
                    <optgroup label="LiteLLM Proxy (:4000) · Multi-proveedor">
                      {orchestration.providers.litellm.map((id) => (
                        <option key={id} value={id}>
                          {modelLabel(id)}
                        </option>
                      ))}
                    </optgroup>
                  )}
                {orchestration.providers.groq.length > 0 && (
                  <optgroup label="Nube rápida · Groq LPU">
                    {orchestration.providers.groq.map((id) => (
                      <option key={id} value={id}>
                        {modelLabel(id)}
                      </option>
                    ))}
                  </optgroup>
                )}
                {orchestration.providers.nvidia.length > 0 && (
                  <optgroup label="Nube razonamiento / 1M ctx · NVIDIA NIM">
                    {orchestration.providers.nvidia.map((id) => (
                      <option key={id} value={id}>
                        {modelLabel(id)}
                      </option>
                    ))}
                  </optgroup>
                )}
                {orchestration.providers.ollama.length > 0 && (
                  <optgroup label="Local privado · Ollama">
                    {orchestration.providers.ollama.map((id) => (
                      <option key={id} value={id}>
                        {modelLabel(id)}
                      </option>
                    ))}
                  </optgroup>
                )}
              </>
            ) : (
              models.map((availableModel) => (
                <option key={availableModel} value={availableModel}>
                  {modelLabel(availableModel)}
                </option>
              ))
            )}
          </select>
        </label>

        <label className="block text-xs text-gray-300">
          Proyecto en WSL (/home/merolhack/fl)
          <div className="relative mt-1">
            <FolderGit2 className="absolute left-3 top-2.5 w-4 h-4 text-neoncyan pointer-events-none" />
            <select
              value={selectedProject}
              onChange={(event) => void handleSelectProject(event.target.value)}
              disabled={!connected || sending || !projectsRootReady}
              className="w-full bg-darkbg border border-bordercolor rounded-lg pl-9 pr-3 py-2 text-sm text-white disabled:opacity-50"
            >
              <option value="">
                {projectsRootReady
                  ? "Ninguno (consulta general sin archivos)"
                  : "Conecta para listar /home/merolhack/fl"}
              </option>
              {projects.map((proj) => (
                <option key={proj.name} value={proj.name}>
                  {proj.name}
                  {proj.branch ? ` (${proj.branch})` : ""}
                </option>
              ))}
            </select>
          </div>
        </label>
      </div>

      {/* Controles de ahorro: categoría de tarea y perfil de stack */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 mb-4">
        <label className="block text-xs text-gray-300">
          Categoría de tarea (enrutamiento)
          <select
            value={taskCategory}
            onChange={(event) =>
              setTaskCategory(event.target.value as OllamaTaskCategory | "")
            }
            disabled={!connected || sending}
            className="mt-1 w-full bg-darkbg border border-bordercolor rounded-lg px-3 py-2 text-sm text-white disabled:opacity-50"
          >
            <option value="">Automática según contexto</option>
            <option value="edicion_codigo">edicion_codigo</option>
            <option value="boilerplate">boilerplate</option>
            <option value="arquitectura">arquitectura</option>
            <option value="auditoria">auditoria</option>
            <option value="documentacion_wiki">documentacion_wiki</option>
            <option value="navegacion">navegacion</option>
            <option value="vision">vision</option>
            <option value="secretos_offline">secretos_offline (solo local)</option>
          </select>
        </label>

        <label className="block text-xs text-gray-300">
          Perfil de stack (contexto mínimo)
          <select
            value={stackProfile}
            onChange={(event) =>
              setStackProfile(event.target.value as OllamaStackProfile | "")
            }
            disabled={!connected || sending}
            className="mt-1 w-full bg-darkbg border border-bordercolor rounded-lg px-3 py-2 text-sm text-white disabled:opacity-50"
          >
            <option value="">Sin perfil específico</option>
            <option value="python">python</option>
            <option value="nodejs">nodejs</option>
            <option value="wordpress">wordpress</option>
            <option value="otro">otro</option>
          </select>
        </label>
      </div>

      {/* Contexto de archivos del proyecto seleccionado (solo lectura) */}
      {selectedProject && (
        <div className="mb-4 p-3 rounded-lg bg-darkbg/60 border border-bordercolor">
          <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
            <div className="flex items-center gap-2 text-xs text-gray-200 font-medium">
              <FileCode2 className="w-4 h-4 text-accent" />
              <span>
                Contexto de <code className="text-neoncyan">{selectedProject}</code> (
                {selectedFiles.length}/{MAX_SELECTED_FILES} archivos)
              </span>
            </div>

            <div className="flex items-center gap-2 text-xs">
              <button
                type="button"
                onClick={() => setChatMode("chat")}
                className={`px-2.5 py-1 rounded border ${
                  chatMode === "chat"
                    ? "bg-blue-600/30 border-blue-500 text-blue-200"
                    : "bg-darkbg border-bordercolor text-gray-400"
                }`}
              >
                Análisis
              </button>
              <button
                type="button"
                onClick={() => setChatMode("propose_diff")}
                className={`px-2.5 py-1 rounded border ${
                  chatMode === "propose_diff"
                    ? "bg-emerald-600/30 border-emerald-500 text-emerald-200"
                    : "bg-darkbg border-bordercolor text-gray-400"
                }`}
              >
                Proponer Diff (solo lectura)
              </button>
            </div>
          </div>

          <input
            type="text"
            value={fileQuery}
            onChange={(event) => setFileQuery(event.target.value)}
            placeholder="Filtrar archivos (ej. index.php, page.tsx, README.md)..."
            className="w-full mb-2 bg-darkbg border border-bordercolor rounded px-2.5 py-1.5 text-xs text-white focus:outline-none focus:border-accent"
          />

          {loadingFiles ? (
            <p className="text-xs text-gray-400 flex items-center gap-1.5 py-2">
              <LoaderCircle className="w-3.5 h-3.5 animate-spin" /> Listando archivos seguros...
            </p>
          ) : (
            <div className="max-h-36 overflow-y-auto grid grid-cols-1 sm:grid-cols-2 gap-1 text-xs">
              {filteredFiles.map((filePath) => {
                const checked = selectedFiles.includes(filePath);
                const disabled = !checked && selectedFiles.length >= MAX_SELECTED_FILES;
                return (
                  <label
                    key={filePath}
                    className={`flex items-center gap-2 px-2 py-1 rounded cursor-pointer truncate ${
                      checked
                        ? "bg-blue-950/60 text-blue-200"
                        : "hover:bg-black/30 text-gray-300"
                    } ${disabled ? "opacity-40 cursor-not-allowed" : ""}`}
                  >
                    <input
                      type="checkbox"
                      checked={checked}
                      disabled={disabled}
                      onChange={() => toggleSelectedFile(filePath)}
                      className="accent-blue-500 shrink-0"
                    />
                    <span className="truncate font-mono">{filePath}</span>
                  </label>
                );
              })}
            </div>
          )}

          {selectedFiles.length > 0 && (
            <div className="mt-2 pt-2 border-t border-bordercolor/60 space-y-1.5">
              <p className="text-[11px] text-gray-400">
                Rango opcional por archivo (ej. <code className="text-neoncyan">#L10-L45</code>) para ahorrar tokens:
              </p>
              {selectedFiles.map((filePath) => (
                <div key={filePath} className="flex items-center gap-2 text-xs">
                  <span className="font-mono text-gray-300 truncate flex-1">{filePath}</span>
                  <input
                    type="text"
                    value={fileLineRanges[filePath] || ""}
                    onChange={(event) =>
                      setFileLineRanges((prev) => ({
                        ...prev,
                        [filePath]: event.target.value,
                      }))
                    }
                    placeholder="#L1-L80"
                    aria-label={`Rango de líneas para ${filePath}`}
                    className="w-28 bg-darkbg border border-bordercolor rounded px-2 py-1 text-xs font-mono text-white focus:outline-none focus:border-accent"
                  />
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      <form onSubmit={handleSubmit}>
        <label htmlFor="ollama-prompt" className="block text-xs text-gray-300 mb-1">
          Instrucción
        </label>
        <textarea
          id="ollama-prompt"
          value={prompt}
          onChange={(event) => setPrompt(event.target.value)}
          maxLength={4000}
          rows={4}
          placeholder={
            selectedProject
              ? `Describe qué quieres analizar o cambiar en ${selectedProject} (solo propuesta, sin escritura directa)...`
              : "Escribe una pregunta para el modelo. Si incluyes secretos, el Gatekeeper enruta solo a Ollama local."
          }
          disabled={sending}
          className="w-full resize-y bg-darkbg border border-bordercolor rounded-lg px-3 py-2 text-sm text-white placeholder:text-gray-600 focus:outline-none focus:border-accent disabled:opacity-50"
        />
        <div className="mt-2 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
          <p className="text-[11px] text-gray-500 flex items-center gap-1">
            <ShieldCheck className="w-3.5 h-3.5 text-emerald-400 shrink-0" />
            Perfiles guardados localmente en este navegador; lectura de proyectos en WSL con bloqueo de secretos.
          </p>
          <button
            type="submit"
            disabled={!connected || !model || !prompt.trim() || sending}
            className="px-4 py-2 rounded-lg bg-accent hover:bg-blue-600 text-white font-semibold transition flex items-center justify-center gap-2 text-sm disabled:opacity-50"
          >
            {sending ? (
              <LoaderCircle className="w-4 h-4 animate-spin" />
            ) : (
              <Send className="w-4 h-4" />
            )}
            {sending ? "Generando..." : "Enviar instrucción"}
          </button>
        </div>
      </form>

      {error && (
        <div
          role="alert"
          className="mt-4 rounded-lg border border-amber-800 bg-amber-950/40 px-3 py-2 text-sm text-amber-200"
        >
          {error}
        </div>
      )}

      {(response || responseMeta) && (
        <div className="mt-4 rounded-lg border border-bordercolor bg-darkbg p-4">
          <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
            <h3 className="text-xs font-semibold uppercase tracking-wide text-gray-400">
              Respuesta del modelo
            </h3>
            {responseMeta && (
              <span className="text-[11px] px-2 py-0.5 rounded bg-blue-950/70 border border-blue-800/80 text-blue-200 font-mono flex items-center gap-1">
                <Sparkles className="w-3 h-3" />
                {responseMeta.model}
                {responseMeta.fallback_from
                  ? ` (fallback desde ${responseMeta.fallback_from})`
                  : ""}
              </span>
            )}
          </div>
          {responseMeta?.reason && (
            <p className="text-[11px] text-amber-300/90 mb-2">{responseMeta.reason}</p>
          )}
          <pre
            aria-live="polite"
            className="whitespace-pre-wrap break-words font-sans text-sm leading-6 text-gray-100"
          >
            {response}
          </pre>
        </div>
      )}
    </section>
  );
}
