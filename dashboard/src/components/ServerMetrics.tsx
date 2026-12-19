"use client";

import React from "react";
import { Cpu, HardDrive, Thermometer, Activity } from "lucide-react";
import { TelemetryData } from "../lib/api";

function formatAge(seconds?: number | null): string {
  if (seconds == null || seconds < 0) return "sin muestras";
  if (seconds < 60) return `hace ${seconds}s`;
  if (seconds < 3600) return `hace ${Math.floor(seconds / 60)}m`;
  if (seconds < 86400) return `hace ${Math.floor(seconds / 3600)}h`;
  return `hace ${Math.floor(seconds / 86400)}d`;
}

export default function ServerMetrics({ data }: { data: TelemetryData | null }) {
  const cpuPercent = data?.cpu.percent ?? 0;
  const cores = data?.cpu.cores_count ?? 0;
  const memUsed = data?.memory.used_mb ?? 0;
  const memTotal = data?.memory.total_mb ?? 0;
  const memPercent = data?.memory.percent ?? 0;
  const temps = data?.temperatures ?? [];
  const isOnline = data?.online === true;
  const hasNode = Boolean(data?.node_name);

  return (
    <div className="bg-cardbg border border-bordercolor rounded-xl p-5 shadow-lg">
      <div className="flex flex-wrap items-center justify-between gap-2 mb-4 border-b border-bordercolor pb-3">
        <div className="flex items-center gap-2 text-neoncyan font-semibold text-lg">
          <Activity className="w-5 h-5" />
          <h2>Nodo Servidor: HP ProLiant (Xeon)</h2>
        </div>
        <div className="flex items-center gap-2">
          <span
            className={`text-[10px] px-2 py-0.5 rounded font-mono font-semibold ${
              isOnline
                ? "bg-emerald-950/80 border border-emerald-800 text-emerald-300"
                : "bg-gray-800 border border-gray-700 text-gray-400"
            }`}
          >
            {isOnline ? "ONLINE" : `OFFLINE · ${formatAge(data?.age_seconds)}`}
          </span>
          <span className="text-xs px-2.5 py-1 rounded bg-blue-950/70 border border-blue-800 text-blue-300 font-mono">
            {hasNode ? data?.node_name : "Sin datos"}
          </span>
        </div>
      </div>

      {!hasNode && (
        <p className="text-xs text-gray-400 mb-3">
          El servidor AlmaLinux 9 está apagado o aún no ha enviado telemetría al relay.
        </p>
      )}

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {/* CPU Metric */}
        <div className="bg-darkbg/60 border border-bordercolor/80 rounded-lg p-4">
          <div className="flex items-center justify-between mb-2 text-gray-400 text-xs">
            <span className="flex items-center gap-1.5 font-medium">
              <Cpu className="w-4 h-4 text-accent" /> Carga Total CPU
            </span>
            <span>{cores > 0 ? `${cores} núcleos lógicos` : "—"}</span>
          </div>
          <div className="flex items-baseline justify-between mb-2">
            <span className="text-2xl font-bold font-mono text-white">
              {hasNode ? `${cpuPercent}%` : "—"}
            </span>
            <span className="text-xs text-gray-400">AlmaLinux 9</span>
          </div>
          <div className="w-full bg-gray-800 rounded-full h-2 overflow-hidden">
            <div
              className={`h-2 rounded-full transition-all duration-500 ${
                cpuPercent > 85 ? "bg-red-500" : cpuPercent > 60 ? "bg-neonorange" : "bg-neongreen"
              }`}
              style={{ width: `${Math.min(cpuPercent, 100)}%` }}
            ></div>
          </div>
        </div>

        {/* RAM Metric */}
        <div className="bg-darkbg/60 border border-bordercolor/80 rounded-lg p-4">
          <div className="flex items-center justify-between mb-2 text-gray-400 text-xs">
            <span className="flex items-center gap-1.5 font-medium">
              <HardDrive className="w-4 h-4 text-neoncyan" /> Memoria RAM (NUMA)
            </span>
            <span>{hasNode ? `${memPercent}%` : "—"}</span>
          </div>
          <div className="flex items-baseline justify-between mb-2">
            <span className="text-2xl font-bold font-mono text-white">
              {memTotal > 0 ? `${(memUsed / 1024).toFixed(1)} GB` : hasNode ? `${memPercent}%` : "—"}
            </span>
            <span className="text-xs text-gray-400">
              {memTotal > 0 ? `de ${(memTotal / 1024).toFixed(1)} GB` : data?.hydrated ? "última media 1h" : "—"}
            </span>
          </div>
          <div className="w-full bg-gray-800 rounded-full h-2 overflow-hidden">
            <div
              className="h-2 rounded-full bg-neoncyan transition-all duration-500"
              style={{ width: `${Math.min(memPercent, 100)}%` }}
            ></div>
          </div>
        </div>

        {/* Temperature Metric */}
        <div className="bg-darkbg/60 border border-bordercolor/80 rounded-lg p-4">
          <div className="flex items-center justify-between mb-2 text-gray-400 text-xs">
            <span className="flex items-center gap-1.5 font-medium">
              <Thermometer className="w-4 h-4 text-neonorange" /> Sensores Térmicos
            </span>
            <span>iLO 100i / Core</span>
          </div>
          <div className="space-y-1.5">
            {temps.length === 0 && <span className="text-xs text-gray-500">Sin lecturas térmicas</span>}
            {temps.slice(0, 2).map((t, idx) => (
              <div key={idx} className="flex items-center justify-between text-sm">
                <span className="text-gray-400 text-xs truncate max-w-[140px]">{t.label}</span>
                <span
                  className={`font-mono font-semibold ${
                    t.celsius > 75 ? "text-red-400" : t.celsius > 60 ? "text-neonorange" : "text-emerald-400"
                  }`}
                >
                  {t.celsius} °C
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
