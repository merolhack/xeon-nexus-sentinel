"use client";

import React, { useEffect, useState } from "react";
import { Network, ArrowDown, ArrowUp, Database } from "lucide-react";
import {
  fetchContainerMetrics,
  fetchContainerHistory,
  DeviceMetrics,
  ContainerHistoryRow,
} from "../lib/api";

const toMB = (bytes: number) => (bytes / (1024 * 1024)).toFixed(2);
const STALE_AFTER_MS = 5 * 60 * 1000;
const HISTORY_DAYS = 7;

export default function TrafficPanel() {
  const [data, setData] = useState<Record<string, DeviceMetrics>>({});
  const [history, setHistory] = useState<ContainerHistoryRow[]>([]);
  const [historyEnabled, setHistoryEnabled] = useState<boolean | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const load = () =>
      fetchContainerMetrics()
        .then((d) => {
          setData(d);
          setError(null);
        })
        .catch((e) => setError(e instanceof Error ? e.message : "Error"));
    load();
    const id = setInterval(load, 10000);
    return () => clearInterval(id);
  }, []);

  useEffect(() => {
    const loadHistory = () =>
      fetchContainerHistory(HISTORY_DAYS)
        .then((res) => {
          setHistoryEnabled(res.enabled);
          setHistory(res.history || []);
        })
        .catch(() => setHistoryEnabled(false));
    loadHistory();
    const id = setInterval(loadHistory, 5 * 60 * 1000);
    return () => clearInterval(id);
  }, []);

  const devices = Object.entries(data);

  return (
    <div className="bg-cardbg border border-bordercolor rounded-xl p-5 shadow-lg">
      <div className="flex items-center gap-2 text-accent font-semibold text-lg mb-4 border-b border-bordercolor pb-3">
        <Network className="w-5 h-5" />
        <h2>Ingresos Pasivos: Tráfico de Contenedores</h2>
      </div>

      {error && <p className="text-xs text-red-400 mb-3">{error}</p>}
      {devices.length === 0 && !error && (
        <p className="text-sm text-gray-400">Sin datos aún. Verifica que telemetry-watcher esté en ejecución.</p>
      )}

      <div className="space-y-4">
        {devices.map(([device, info]) => {
          const age = info.received_at ? Date.now() - new Date(info.received_at).getTime() : Infinity;
          const stale = age > STALE_AFTER_MS;
          return (
            <div key={device} className="rounded-lg border border-bordercolor/80 bg-darkbg/60 p-4">
              <div className="flex items-center justify-between">
                <h3 className="font-semibold text-white font-mono">{device}</h3>
                <span className={`text-[10px] px-2 py-0.5 rounded font-mono ${stale ? "bg-red-950 text-red-300" : "bg-emerald-950 text-emerald-300"}`}>
                  {stale ? "SIN SEÑAL" : "EN LÍNEA"}
                </span>
              </div>
              <div className="mt-3 grid grid-cols-1 sm:grid-cols-2 gap-3 text-sm">
                {Object.entries(info.containers || {}).map(([name, c]) => (
                  <div key={name} className="rounded bg-black/40 p-3 text-gray-100">
                    <div className="font-medium flex items-center gap-2">
                      <span className={`w-2 h-2 rounded-full ${c.status === "running" ? "bg-emerald-400" : "bg-red-500"}`} />
                      {name} <span className="text-xs text-gray-400">({c.status})</span>
                    </div>
                    <div className="text-xs text-gray-300 mt-1 flex items-center gap-1">
                      <ArrowDown className="w-3 h-3" /> Hoy RX: {toMB(c.rx_today ?? 0)} MB · total {toMB(c.rx_bytes)} MB
                    </div>
                    <div className="text-xs text-gray-300 flex items-center gap-1">
                      <ArrowUp className="w-3 h-3" /> Hoy TX: {toMB(c.tx_today ?? 0)} MB · total {toMB(c.tx_bytes)} MB
                    </div>
                  </div>
                ))}
              </div>
            </div>
          );
        })}
      </div>

      {/* Histórico diario (Supabase) */}
      <div className="mt-5 pt-4 border-t border-bordercolor/70">
        <div className="flex items-center gap-2 text-xs font-semibold text-gray-300 mb-2">
          <Database className="w-3.5 h-3.5 text-emerald-400" />
          <span>Histórico diario ({HISTORY_DAYS} días · Supabase)</span>
        </div>

        {historyEnabled === false && (
          <p className="text-xs text-gray-500">
            Persistencia en Supabase pendiente de configurar (<code className="font-mono">SUPABASE_URL</code> / <code className="font-mono">SUPABASE_SECRET_KEY</code> en Render).
          </p>
        )}

        {historyEnabled === true && history.length === 0 && (
          <p className="text-xs text-gray-500">Conectado a Supabase; esperando el primer cierre de muestra.</p>
        )}

        {history.length > 0 && (
          <div className="overflow-x-auto">
            <table className="w-full text-xs font-mono text-left text-gray-300">
              <thead className="text-[10px] uppercase text-gray-500 border-b border-bordercolor/60">
                <tr>
                  <th className="py-1.5 pr-3">Día</th>
                  <th className="py-1.5 pr-3">Dispositivo</th>
                  <th className="py-1.5 pr-3">Contenedor</th>
                  <th className="py-1.5 pr-3 text-right">RX hoy (MB)</th>
                  <th className="py-1.5 text-right">TX hoy (MB)</th>
                </tr>
              </thead>
              <tbody>
                {history.slice(0, 20).map((row) => (
                  <tr
                    key={`${row.day}-${row.device}-${row.container}`}
                    className="border-b border-bordercolor/30"
                  >
                    <td className="py-1.5 pr-3 text-gray-400">{row.day}</td>
                    <td className="py-1.5 pr-3">{row.device}</td>
                    <td className="py-1.5 pr-3">{row.container}</td>
                    <td className="py-1.5 pr-3 text-right">{toMB(row.rx_bytes_today)}</td>
                    <td className="py-1.5 text-right">{toMB(row.tx_bytes_today)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
