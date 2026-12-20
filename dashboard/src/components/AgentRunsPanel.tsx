"use client";

import React, { useCallback, useEffect, useState } from "react";
import {
  Bot,
  ExternalLink,
  GitBranch,
  LoaderCircle,
  PlayCircle,
  RefreshCw,
  Square,
  Send,
} from "lucide-react";
import { AgentRunsResponse } from "../lib/api";
import {
  cancelDshJob,
  DshJobsResponse,
  fetchDshJobs,
  getActiveOllamaProfileId,
  launchDshJob,
  loadOllamaProfiles,
} from "../lib/ollama";

const DSH_URL_STORAGE_KEY = "xeon_dsh_tailscale_url";

export default function AgentRunsPanel({
  data,
  error,
}: {
  data: AgentRunsResponse | null;
  error?: string | null;
}) {
  const [dshUrl, setDshUrl] = useState<string>("");
  const [editing, setEditing] = useState<boolean>(false);

  const [agentEndpoint, setAgentEndpoint] = useState<string>("");
  const [agentToken, setAgentToken] = useState<string>("");
  const [jobsState, setJobsState] = useState<DshJobsResponse | null>(null);
  const [jobRepo, setJobRepo] = useState<string>("");
  const [jobBrief, setJobBrief] = useState<string>("");
  const [jobMaxTasks, setJobMaxTasks] = useState<number>(3);
  const [jobBusy, setJobBusy] = useState<boolean>(false);
  const [jobError, setJobError] = useState<string>("");
  const [showJobForm, setShowJobForm] = useState<boolean>(false);

  const runs = data?.runs || [];

  const refreshJobs = useCallback(async (ep: string, tk: string) => {
    if (!ep.trim() || !tk.trim()) return;
    setJobError("");
    try {
      const result = await fetchDshJobs(ep, tk);
      setJobsState(result);
      setJobRepo((prev) =>
        prev && result.allowed_repos.includes(prev)
          ? prev
          : result.allowed_repos[0] || "",
      );
    } catch (cause) {
      setJobError(
        cause instanceof Error ? cause.message : "No se pudieron consultar jobs dsh.",
      );
    }
  }, []);

  useEffect(() => {
    if (typeof window !== "undefined") {
      setDshUrl(localStorage.getItem(DSH_URL_STORAGE_KEY) || "");
      const profiles = loadOllamaProfiles();
      const activeId = getActiveOllamaProfileId();
      const active = profiles.find((p) => p.id === activeId) || profiles[0];
      if (active) {
        setAgentEndpoint(active.endpoint);
        setAgentToken(active.token);
        void refreshJobs(active.endpoint, active.token);
      }
    }
  }, [refreshJobs]);

  const handleLaunchJob = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!agentEndpoint.trim() || !agentToken.trim() || !jobRepo || !jobBrief.trim()) return;
    setJobBusy(true);
    setJobError("");
    try {
      await launchDshJob(agentEndpoint, agentToken, {
        repo: jobRepo,
        brief: jobBrief.trim(),
        max_tasks: jobMaxTasks,
      });
      setJobBrief("");
      await refreshJobs(agentEndpoint, agentToken);
    } catch (cause) {
      setJobError(cause instanceof Error ? cause.message : "No se pudo lanzar el job dsh.");
    } finally {
      setJobBusy(false);
    }
  };

  const handleCancelJob = async (jobId: string) => {
    if (!agentEndpoint.trim() || !agentToken.trim()) return;
    setJobBusy(true);
    setJobError("");
    try {
      await cancelDshJob(agentEndpoint, agentToken, jobId);
      await refreshJobs(agentEndpoint, agentToken);
    } catch (cause) {
      setJobError(
        cause instanceof Error ? cause.message : "No se pudo cancelar el job dsh.",
      );
    } finally {
      setJobBusy(false);
    }
  };

  const saveUrl = (e: React.FormEvent) => {
    e.preventDefault();
    const cleaned = dshUrl.trim().replace(/\/+$/, "");
    if (typeof window !== "undefined") {
      if (cleaned) {
        localStorage.setItem(DSH_URL_STORAGE_KEY, cleaned);
      } else {
        localStorage.removeItem(DSH_URL_STORAGE_KEY);
      }
    }
    setDshUrl(cleaned);
    setEditing(false);
  };

  return (
    <div className="bg-cardbg border border-bordercolor rounded-xl p-5 shadow-lg">
      <div className="flex flex-wrap items-center justify-between gap-2 mb-4 border-b border-bordercolor pb-3">
        <div className="flex items-center gap-2 text-purple-300 font-semibold text-lg">
          <Bot className="w-5 h-5" />
          <h2>Agentes Remotos (dsh Headless &amp; Web via Tailscale)</h2>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => setShowJobForm((v) => !v)}
            className="text-[11px] px-2.5 py-1 rounded border border-purple-700/80 bg-purple-950/50 text-purple-200 hover:bg-purple-900/60 transition"
          >
            {showJobForm ? "Ocultar jobs dsh" : "Lanzar job dsh"}
          </button>
          {dshUrl && (
            <a
              href={dshUrl}
              target="_blank"
              rel="noreferrer"
              className="text-xs px-2.5 py-1 rounded-lg bg-purple-950/70 border border-purple-700 text-purple-200 hover:bg-purple-900/70 flex items-center gap-1 transition"
            >
              <PlayCircle className="w-3.5 h-3.5" /> Abrir dsh
              <ExternalLink className="w-3 h-3" />
            </a>
          )}
          <button
            type="button"
            onClick={() => setEditing(!editing)}
            className="text-[11px] px-2 py-1 rounded border border-bordercolor bg-darkbg text-gray-300 hover:text-white transition"
          >
            {editing ? "Cancelar" : dshUrl ? "Editar URL dsh" : "Vincular Tailscale dsh"}
          </button>
        </div>
      </div>

      {editing && (
        <form onSubmit={saveUrl} className="mb-4 flex flex-col sm:flex-row gap-2">
          <input
            type="url"
            value={dshUrl}
            onChange={(e) => setDshUrl(e.target.value)}
            placeholder="https://tu-equipo.tailnet.ts.net:8443 (sin ?token=)"
            className="flex-1 bg-darkbg border border-bordercolor rounded-lg px-3 py-1.5 text-xs text-white focus:outline-none focus:border-purple-500"
          />
          <button
            type="submit"
            className="px-3 py-1.5 rounded-lg bg-purple-700 hover:bg-purple-600 text-white text-xs font-medium transition"
          >
            Guardar
          </button>
        </form>
      )}

      {showJobForm && (
        <div className="mb-4 p-3 rounded-lg bg-darkbg/60 border border-purple-900/60 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="text-xs font-semibold text-purple-200">
              Cola secuencial dsh (máx. 1 worker · sin git push)
            </span>
            <button
              type="button"
              onClick={() => void refreshJobs(agentEndpoint, agentToken)}
              disabled={!agentEndpoint.trim() || !agentToken.trim() || jobBusy}
              className="text-[11px] px-2 py-1 rounded bg-darkbg border border-bordercolor text-gray-300 hover:text-white flex items-center gap-1 disabled:opacity-50"
            >
              <RefreshCw className="w-3 h-3" /> Actualizar jobs
            </button>
          </div>

          {!agentToken && (
            <p className="text-[11px] text-amber-300/90">
              Conecta un perfil en <span className="font-mono">Orquestador IA</span>{" "}
              (ej. <span className="font-mono">http://127.0.0.1:8765</span> en local) para
              habilitar el disparo y cancelación de jobs.
            </p>
          )}

          {jobError && (
            <div className="text-xs text-amber-300 bg-amber-950/40 border border-amber-800/60 rounded px-2.5 py-1.5">
              {jobError}
            </div>
          )}

          <form onSubmit={handleLaunchJob} className="space-y-2">
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
              <select
                value={jobRepo}
                onChange={(e) => setJobRepo(e.target.value)}
                disabled={!jobsState || jobsState.allowed_repos.length === 0 || jobBusy}
                className="sm:col-span-2 bg-darkbg border border-bordercolor rounded px-2.5 py-1.5 text-xs text-white disabled:opacity-50"
              >
                {!jobsState || jobsState.allowed_repos.length === 0 ? (
                  <option value="">Sin repos en DSH_ALLOWED_REPOS</option>
                ) : (
                  jobsState.allowed_repos.map((r) => (
                    <option key={r} value={r}>
                      {r}
                    </option>
                  ))
                )}
              </select>
              <input
                type="number"
                min={1}
                max={5}
                value={jobMaxTasks}
                onChange={(e) =>
                  setJobMaxTasks(Math.max(1, Math.min(5, Number(e.target.value) || 1)))
                }
                aria-label="Máximo de tareas"
                className="bg-darkbg border border-bordercolor rounded px-2.5 py-1.5 text-xs text-white"
              />
            </div>
            <textarea
              value={jobBrief}
              onChange={(e) => setJobBrief(e.target.value)}
              maxLength={2000}
              rows={2}
              placeholder="Brief breve para orchestrate-feature.py (sin secretos)..."
              disabled={jobBusy}
              className="w-full bg-darkbg border border-bordercolor rounded px-2.5 py-1.5 text-xs text-white placeholder:text-gray-600 focus:outline-none focus:border-purple-500"
            />
            <div className="flex flex-wrap items-center justify-end gap-2">
              {jobsState?.active_job_id && (
                <button
                  type="button"
                  onClick={() => void handleCancelJob(jobsState.active_job_id!)}
                  disabled={jobBusy}
                  className="px-3 py-1.5 rounded bg-red-900/70 hover:bg-red-800/80 border border-red-700 text-red-100 text-xs flex items-center gap-1 disabled:opacity-50"
                >
                  <Square className="w-3 h-3" /> Cancelar activo ({jobsState.active_job_id})
                </button>
              )}
              <button
                type="submit"
                disabled={
                  jobBusy ||
                  !agentEndpoint.trim() ||
                  !agentToken.trim() ||
                  !jobRepo ||
                  !jobBrief.trim() ||
                  Boolean(jobsState?.active_job_id)
                }
                className="px-3 py-1.5 rounded bg-purple-700 hover:bg-purple-600 text-white text-xs font-medium flex items-center gap-1 disabled:opacity-50"
              >
                {jobBusy ? (
                  <LoaderCircle className="w-3.5 h-3.5 animate-spin" />
                ) : (
                  <Send className="w-3.5 h-3.5" />
                )}
                Lanzar job
              </button>
            </div>
          </form>

          {jobsState && jobsState.jobs.length > 0 && (
            <div className="pt-2 border-t border-bordercolor/50 space-y-1 text-[11px] font-mono text-gray-300">
              {jobsState.jobs.slice(0, 5).map((j) => (
                <div key={j.job_id} className="flex items-center justify-between gap-2">
                  <span className="truncate">
                    {j.job_id} · {j.repo} ({j.max_tasks} tareas)
                  </span>
                  <span className="px-1.5 py-0.5 rounded bg-darkbg border border-bordercolor text-[10px]">
                    {j.status.toUpperCase()}
                    {j.elapsed_s != null ? ` ${j.elapsed_s.toFixed(1)}s` : ""}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {error && (
        <div className="mb-3 text-xs text-amber-300 bg-amber-950/40 border border-amber-800/60 rounded-lg px-3 py-2">
          {error}
        </div>
      )}

      {runs.length === 0 ? (
        <p className="text-xs text-gray-500 font-mono">
          Sin ejecuciones headless sincronizadas. Usa{" "}
          <span className="text-gray-300">scripts/sync_dsh_runs.py</span> para enviar resúmenes
          desde <span className="text-gray-300">~/.dsh/orchestrator-reports/</span>.
        </p>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs font-mono">
            <thead className="text-gray-400 border-b border-bordercolor">
              <tr>
                <th className="py-2 pr-3">Run ID</th>
                <th className="py-2 px-2">Repo</th>
                <th className="py-2 px-2">Estado</th>
                <th className="py-2 px-2 text-right">Duración</th>
                <th className="py-2 pl-2">Archivos</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-bordercolor/50 text-gray-200">
              {runs.map((run) => (
                <tr key={run.run_id}>
                  <td className="py-2 pr-3 text-white">{run.run_id}</td>
                  <td className="py-2 px-2 text-gray-300">
                    <span className="inline-flex items-center gap-1">
                      <GitBranch className="w-3 h-3 text-gray-500" />
                      {run.repo}
                    </span>
                  </td>
                  <td className="py-2 px-2">
                    <span
                      className={`px-2 py-0.5 rounded text-[10px] ${
                        run.status === "ok"
                          ? "bg-emerald-950 text-emerald-300 border border-emerald-800"
                          : "bg-amber-950 text-amber-300 border border-amber-800"
                      }`}
                    >
                      {run.status.toUpperCase()}
                    </span>
                  </td>
                  <td className="py-2 px-2 text-right text-gray-300">
                    {run.elapsed_s != null ? `${run.elapsed_s.toFixed(1)}s` : "—"}
                  </td>
                  <td className="py-2 pl-2 text-gray-400 truncate max-w-xs">
                    {run.changed_files && run.changed_files.length > 0
                      ? run.changed_files.join(", ")
                      : "—"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
