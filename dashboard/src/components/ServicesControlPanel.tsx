"use client";

import React, { useCallback, useEffect, useState } from "react";
import { LoaderCircle, Play, RefreshCw, RotateCw, ShieldAlert, Square, Wrench } from "lucide-react";
import {
  fetchLocalServices,
  getActiveOllamaProfileId,
  loadOllamaProfiles,
  LocalServiceInfo,
  runLocalServiceAction,
} from "../lib/ollama";

export default function ServicesControlPanel() {
  const [endpoint, setEndpoint] = useState("");
  const [token, setToken] = useState("");
  const [services, setServices] = useState<LocalServiceInfo[]>([]);
  const [loading, setLoading] = useState(false);
  const [busyKey, setBusyKey] = useState<string | null>(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const refresh = useCallback(async (ep: string, tk: string) => {
    if (!ep.trim() || !tk.trim()) return;
    setLoading(true);
    setError("");
    try {
      const list = await fetchLocalServices(ep, tk);
      setServices(list);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "No se pudieron listar servicios.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (typeof window === "undefined") return;
    const profiles = loadOllamaProfiles();
    const activeId = getActiveOllamaProfileId();
    const active = profiles.find((p) => p.id === activeId) || profiles[0];
    if (active) {
      setEndpoint(active.endpoint);
      setToken(active.token);
      void refresh(active.endpoint, active.token);
    }
  }, [refresh]);

  const handleAction = async (name: string, action: string) => {
    if (!endpoint.trim() || !token.trim()) return;
    const key = `${name}:${action}`;
    setBusyKey(key);
    setError("");
    setNotice("");
    try {
      const res = await runLocalServiceAction(endpoint, token, name, action);
      setNotice(
        res.detail
          ? `${name} (${action}): ${res.detail}`
          : `${name} → ${action}: ${res.status.toUpperCase()}`,
      );
      await refresh(endpoint, token);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Acción no completada.");
    } finally {
      setBusyKey(null);
    }
  };

  const stateBadge = (state: string) => {
    const up = state === "running" || state === "ready";
    return up
      ? "bg-emerald-950/80 border-emerald-800 text-emerald-300"
      : "bg-gray-900 border-gray-700 text-gray-300";
  };

  return (
    <section className="bg-cardbg border border-bordercolor rounded-xl p-5 shadow-lg">
      <div className="flex flex-wrap items-center justify-between gap-2 mb-4 border-b border-bordercolor pb-3">
        <div className="flex items-center gap-2 text-cyan-300 font-semibold text-lg">
          <Wrench className="w-5 h-5" />
          <h2>Control de Servicios Locales (Allowlist Cerrada)</h2>
        </div>
        <button
          type="button"
          onClick={() => void refresh(endpoint, token)}
          disabled={!endpoint.trim() || !token.trim() || loading}
          className="text-xs px-2.5 py-1 rounded-lg bg-darkbg border border-bordercolor text-gray-300 hover:text-white flex items-center gap-1.5 disabled:opacity-50"
        >
          {loading ? (
            <LoaderCircle className="w-3.5 h-3.5 animate-spin" />
          ) : (
            <RefreshCw className="w-3.5 h-3.5" />
          )}
          Actualizar
        </button>
      </div>

      {!token && (
        <p className="text-xs text-gray-400 flex items-center gap-1.5">
          <ShieldAlert className="w-4 h-4 text-amber-400 shrink-0" />
          Conecta un perfil en <span className="font-mono text-gray-200">Orquestador IA</span>{" "}
          (ej. <span className="font-mono text-gray-200">http://127.0.0.1:8765</span> en local)
          para consultar y controlar servicios seguros.
        </p>
      )}

      {error && (
        <div className="mb-3 text-xs text-amber-300 bg-amber-950/40 border border-amber-800/60 rounded-lg px-3 py-2">
          {error}
        </div>
      )}

      {notice && (
        <div className="mb-3 text-xs text-emerald-300 bg-emerald-950/40 border border-emerald-800/60 rounded-lg px-3 py-2 font-mono">
          {notice}
        </div>
      )}

      {services.length > 0 && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
          {services.map((svc) => (
            <div
              key={svc.name}
              className="bg-darkbg/60 border border-bordercolor rounded-lg p-3 flex flex-col justify-between gap-2.5"
            >
              <div className="flex items-center justify-between gap-2">
                <div>
                  <div className="text-xs font-mono font-semibold text-white">{svc.name}</div>
                  <div className="text-[10px] text-gray-500 uppercase">{svc.kind}</div>
                </div>
                <span className={`text-[10px] px-2 py-0.5 rounded border font-mono ${stateBadge(svc.state)}`}>
                  {svc.state.toUpperCase()}
                </span>
              </div>

              <div className="flex flex-wrap gap-1.5">
                {svc.actions.map((action) => {
                  const key = `${svc.name}:${action}`;
                  const busy = busyKey === key;
                  return (
                    <button
                      key={action}
                      type="button"
                      disabled={busyKey !== null}
                      onClick={() => void handleAction(svc.name, action)}
                      className="text-[11px] px-2 py-1 rounded border border-bordercolor bg-black/40 hover:bg-gray-800 text-gray-200 flex items-center gap-1 disabled:opacity-50"
                    >
                      {busy ? (
                        <LoaderCircle className="w-3 h-3 animate-spin" />
                      ) : action === "start" ? (
                        <Play className="w-3 h-3 text-emerald-400" />
                      ) : action === "stop" ? (
                        <Square className="w-3 h-3 text-red-400" />
                      ) : (
                        <RotateCw className="w-3 h-3 text-cyan-400" />
                      )}
                      {action}
                    </button>
                  );
                })}
              </div>
            </div>
          ))}
        </div>
      )}
    </section>
  );
}
