"use client";

import React from "react";
import { Activity, AlertTriangle, Database, Gauge } from "lucide-react";
import { AiUsageSummaryResponse } from "../lib/api";

function fmtTokens(n: number): string {
  if (n >= 1_000_000) return `${(n / 1_000_000).toFixed(2)}M`;
  if (n >= 1_000) return `${(n / 1_000).toFixed(1)}k`;
  return String(n);
}

export default function AiUsagePanel({
  data,
  error,
}: {
  data: AiUsageSummaryResponse | null;
  error?: string | null;
}) {
  const totals = data?.totals;
  const aliases = data?.by_alias || [];
  const has429 = (totals?.count_429 || 0) > 0;

  return (
    <div className="bg-cardbg border border-bordercolor rounded-xl p-5 shadow-lg">
      <div className="flex flex-wrap items-center justify-between gap-2 mb-4 border-b border-bordercolor pb-3">
        <div className="flex items-center gap-2 text-neoncyan font-semibold text-lg">
          <Activity className="w-5 h-5" />
          <h2>Observabilidad LiteLLM (Ollama / NIM / Groq / Cohere)</h2>
        </div>
        <span className="text-[11px] px-2 py-0.5 rounded font-mono bg-darkbg border border-bordercolor text-gray-400 flex items-center gap-1">
          <Database className="w-3 h-3" />
          {data?.source === "supabase" ? "Supabase 24h" : data ? `Relay (${data.source})` : "Sin datos"}
        </span>
      </div>

      {error && (
        <div className="mb-3 text-xs text-amber-300 bg-amber-950/40 border border-amber-800/60 rounded-lg px-3 py-2">
          {error}
        </div>
      )}

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 mb-4">
        <div className="bg-darkbg/60 border border-bordercolor/80 rounded-lg p-3">
          <div className="text-gray-400 text-xs mb-1">Peticiones (24h)</div>
          <div className="text-xl font-bold font-mono text-white">{totals?.requests ?? 0}</div>
          <div className="text-[11px] text-gray-500">
            OK: {totals?.ok_count ?? 0} · Err: {totals?.error_count ?? 0}
          </div>
        </div>
        <div className="bg-darkbg/60 border border-bordercolor/80 rounded-lg p-3">
          <div className="text-gray-400 text-xs mb-1">Prompt Cache Hit</div>
          <div className="text-xl font-bold font-mono text-emerald-300">
            {(totals?.cache_hit_pct ?? 0).toFixed(1)}%
          </div>
          <div className="text-[11px] text-gray-500">
            {fmtTokens(totals?.cached_tokens ?? 0)} / {fmtTokens(totals?.prompt_tokens ?? 0)}
          </div>
        </div>
        <div className="bg-darkbg/60 border border-bordercolor/80 rounded-lg p-3">
          <div className="text-gray-400 text-xs flex items-center gap-1 mb-1">
            {has429 && <AlertTriangle className="w-3.5 h-3.5 text-amber-400" />}
            HTTP 429 (Cuota)
          </div>
          <div
            className={`text-xl font-bold font-mono ${
              has429 ? "text-amber-300" : "text-white"
            }`}
          >
            {totals?.count_429 ?? 0}
          </div>
          <div className="text-[11px] text-gray-500">
            {has429 ? "Contención detectada" : "Sin limitación"}
          </div>
        </div>
        <div className="bg-darkbg/60 border border-bordercolor/80 rounded-lg p-3">
          <div className="text-gray-400 text-xs flex items-center gap-1 mb-1">
            <Gauge className="w-3.5 h-3.5" /> Tokens Salida
          </div>
          <div className="text-xl font-bold font-mono text-white">
            {fmtTokens(totals?.completion_tokens ?? 0)}
          </div>
          <div className="text-[11px] text-gray-500">Completions 24h</div>
        </div>
      </div>

      {aliases.length === 0 ? (
        <p className="text-xs text-gray-500 font-mono">
          Sin agregados registrados todavía. Ejecuta{" "}
          <span className="text-gray-300">scripts/ai_usage_collector.py</span> para enviar
          cubetas desde <span className="text-gray-300">llm_calls.jsonl</span> al Cloud Relay.
        </p>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs font-mono">
            <thead className="text-gray-400 border-b border-bordercolor">
              <tr>
                <th className="py-2 pr-3">Alias</th>
                <th className="py-2 px-2 text-right">Reqs</th>
                <th className="py-2 px-2 text-right">429</th>
                <th className="py-2 px-2 text-right">Caché</th>
                <th className="py-2 px-2 text-right">In / Out</th>
                <th className="py-2 pl-2 text-right">P50 / P95</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-bordercolor/50 text-gray-200">
              {aliases.map((row) => (
                <tr key={row.alias}>
                  <td className="py-2 pr-3 text-white">{row.alias}</td>
                  <td className="py-2 px-2 text-right">{row.requests}</td>
                  <td
                    className={`py-2 px-2 text-right ${
                      row.count_429 > 0 ? "text-amber-300 font-semibold" : "text-gray-400"
                    }`}
                  >
                    {row.count_429}
                  </td>
                  <td className="py-2 px-2 text-right text-emerald-300">
                    {row.cache_hit_pct.toFixed(1)}%
                  </td>
                  <td className="py-2 px-2 text-right text-gray-300">
                    {fmtTokens(row.prompt_tokens)} / {fmtTokens(row.completion_tokens)}
                  </td>
                  <td className="py-2 pl-2 text-right text-gray-400">
                    {row.p50_latency_ms} / {row.p95_latency_ms} ms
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
