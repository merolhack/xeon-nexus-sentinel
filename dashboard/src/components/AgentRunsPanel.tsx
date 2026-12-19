"use client";

import React, { useEffect, useState } from "react";
import { Bot, ExternalLink, GitBranch, PlayCircle } from "lucide-react";
import { AgentRunsResponse } from "../lib/api";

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
  const runs = data?.runs || [];

  useEffect(() => {
    if (typeof window !== "undefined") {
      setDshUrl(localStorage.getItem(DSH_URL_STORAGE_KEY) || "");
    }
  }, []);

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
        <div className="flex items-center gap-2">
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
            placeholder="https://tu-equipo.tailnet.ts.net (sin ?token=)"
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
