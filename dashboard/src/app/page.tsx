"use client";

import React, { useEffect, useState } from "react";
import AuthGuard from "../components/AuthGuard";
import ServerMetrics from "../components/ServerMetrics";
import AiStatus from "../components/AiStatus";
import AiUsagePanel from "../components/AiUsagePanel";
import AgentRunsPanel from "../components/AgentRunsPanel";
import ServicesControlPanel from "../components/ServicesControlPanel";
import MiningStatus from "../components/MiningStatus";
import TrafficPanel from "../components/TrafficPanel";
import OllamaConsole from "../components/OllamaConsole";
import {
  fetchSnapshot,
  fetchAiSummary,
  fetchAgentRuns,
  AiUsageSummaryResponse,
  AgentRunsResponse,
  TelemetryData,
  DeviceMetrics,
  getCloudRelayBaseUrl,
  setCloudRelayBaseUrl,
} from "../lib/api";
import { clearSessionToken } from "../lib/crypto";
import { Server, Terminal, RefreshCw, LogOut, Settings, ShieldCheck, Wifi } from "lucide-react";

const SNAPSHOT_POLL_MS = 20000;

export default function DashboardPage() {
  const [telemetryByNode, setTelemetryByNode] = useState<Record<string, TelemetryData>>({});
  const [selectedNode, setSelectedNode] = useState<string>("");
  const [telemetryLatest, setTelemetryLatest] = useState<TelemetryData | null>(null);
  const [metricsByDevice, setMetricsByDevice] = useState<Record<string, DeviceMetrics>>({});
  const [aiUsage, setAiUsage] = useState<AiUsageSummaryResponse | null>(null);
  const [aiUsageError, setAiUsageError] = useState<string | null>(null);
  const [agentRuns, setAgentRuns] = useState<AgentRunsResponse | null>(null);
  const [agentRunsError, setAgentRunsError] = useState<string | null>(null);
  const [snapshotError, setSnapshotError] = useState<string | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [lastUpdated, setLastUpdated] = useState<string>("—");
  const [relayUrl, setRelayUrl] = useState<string>("");
  const [showSettings, setShowSettings] = useState<boolean>(false);

  const loadData = async (force = false) => {
    if (!force && typeof document !== "undefined" && document.hidden) return;
    try {
      setLoading(true);
      const snap = await fetchSnapshot();
      setTelemetryLatest(snap.telemetry_latest);
      setTelemetryByNode(snap.telemetry_by_node || {});
      setMetricsByDevice(snap.metrics_by_device || {});
      setSnapshotError(null);
      setLastUpdated(new Date().toLocaleTimeString());

      // P1 / P3: consultas auxiliares tolerantes a fallo si Render aún no ha desplegado
      Promise.allSettled([fetchAiSummary(24), fetchAgentRuns(20)]).then(([aiRes, runsRes]) => {
        if (aiRes.status === "fulfilled") {
          setAiUsage(aiRes.value);
          setAiUsageError(null);
        } else {
          setAiUsageError(null);
        }
        if (runsRes.status === "fulfilled") {
          setAgentRuns(runsRes.value);
          setAgentRunsError(null);
        } else {
          setAgentRunsError(null);
        }
      });
    } catch (err) {
      setSnapshotError(err instanceof Error ? err.message : "Error al obtener snapshot");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    setRelayUrl(getCloudRelayBaseUrl());
    loadData(true);
    const interval = setInterval(() => loadData(false), SNAPSHOT_POLL_MS);
    const onVisibility = () => {
      if (!document.hidden) loadData(true);
    };
    document.addEventListener("visibilitychange", onVisibility);
    return () => {
      clearInterval(interval);
      document.removeEventListener("visibilitychange", onVisibility);
    };
  }, []);

  const nodeNames = Object.keys(telemetryByNode);
  const telemetry =
    (selectedNode && telemetryByNode[selectedNode]) || telemetryLatest;

  const handleLogout = () => {
    clearSessionToken();
    window.location.href = "./login/";
  };

  const handleSaveRelay = (e: React.FormEvent) => {
    e.preventDefault();
    setCloudRelayBaseUrl(relayUrl);
    setShowSettings(false);
    loadData(true);
  };

  return (
    <AuthGuard>
      <div className="min-h-screen bg-[#080c14] text-gray-100 flex flex-col">
        {/* Header Bar */}
        <header className="border-b border-bordercolor bg-cardbg/80 backdrop-blur sticky top-0 z-20 px-4 lg:px-8 py-3.5 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2 bg-blue-600/20 text-accent rounded-lg border border-blue-500/30">
              <Server className="w-5 h-5" />
            </div>
            <div>
              <h1 className="text-base lg:text-lg font-bold tracking-tight text-white flex items-center gap-2">
                Xeon-Nexus-Sentinel
                <span className="text-[10px] px-2 py-0.5 rounded-full bg-emerald-950 border border-emerald-800 text-emerald-400 font-mono">
                  HEADLESS
                </span>
              </h1>
              <p className="text-xs text-gray-400 hidden sm:block">
                HP ProLiant ML150 G6 · AlmaLinux 9 · Ollama · XMRig
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2 sm:gap-3">
            <button
              onClick={() => loadData(true)}
              disabled={loading}
              className="p-2 rounded-lg bg-darkbg border border-bordercolor hover:border-gray-600 text-gray-300 hover:text-white transition flex items-center gap-1.5 text-xs"
              title="Refrescar métricas"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin text-accent" : ""}`} />
              <span className="hidden md:inline">{lastUpdated}</span>
            </button>

            <button
              onClick={() => setShowSettings(!showSettings)}
              className="p-2 rounded-lg bg-darkbg border border-bordercolor hover:border-gray-600 text-gray-300 hover:text-white transition"
              title="Ajustes de conexión"
            >
              <Settings className="w-4 h-4" />
            </button>

            <button
              onClick={handleLogout}
              className="px-3 py-1.5 rounded-lg bg-red-950/60 border border-red-800/80 hover:bg-red-900/60 text-red-200 transition flex items-center gap-1.5 text-xs font-medium"
            >
              <LogOut className="w-3.5 h-3.5" />
              <span className="hidden sm:inline">Cerrar Sesión</span>
            </button>
          </div>
        </header>

        {/* Modal / Panel de Ajustes de URL de Relay */}
        {showSettings && (
          <div className="bg-cardbg border-b border-bordercolor p-4 px-4 lg:px-8">
            <form onSubmit={handleSaveRelay} className="max-w-2xl flex flex-col sm:flex-row gap-2 items-center">
              <label className="text-xs text-gray-300 font-medium shrink-0">URL Cloud Relay:</label>
              <input
                type="text"
                value={relayUrl}
                onChange={(e) => setRelayUrl(e.target.value)}
                placeholder="https://tu-relay.koyeb.app"
                className="w-full bg-darkbg border border-bordercolor rounded-lg px-3 py-1.5 text-xs text-white focus:outline-none focus:border-accent"
              />
              <button
                type="submit"
                className="w-full sm:w-auto px-4 py-1.5 bg-accent hover:bg-blue-600 text-white rounded-lg text-xs font-semibold shrink-0 transition"
              >
                Guardar
              </button>
            </form>
          </div>
        )}

        {/* Main Dashboard Container */}
        <main className="flex-1 max-w-7xl w-full mx-auto p-4 lg:p-8 space-y-6">
          {nodeNames.length > 1 && (
            <div className="flex flex-wrap items-center gap-2 text-xs">
              <span className="text-gray-400">Nodo servidor:</span>
              {nodeNames.map((n) => (
                <button
                  key={n}
                  onClick={() => setSelectedNode(n)}
                  className={`px-2.5 py-1 rounded font-mono border transition ${
                    (selectedNode || telemetry?.node_name) === n
                      ? "bg-blue-950 border-blue-600 text-blue-200"
                      : "bg-cardbg border-bordercolor text-gray-400 hover:text-white"
                  }`}
                >
                  {n} {telemetryByNode[n]?.online ? "●" : "○"}
                </button>
              ))}
            </div>
          )}

          {/* Server Metrics */}
          <ServerMetrics data={telemetry} />

          {/* AI & Mining Grid */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <AiStatus data={telemetry} />
            <MiningStatus data={telemetry} />
          </div>

          <OllamaConsole />

          <AiUsagePanel data={aiUsage} error={aiUsageError} />

          <AgentRunsPanel data={agentRuns} error={agentRunsError} />

          <ServicesControlPanel />

          {/* Ingresos pasivos: tráfico de contenedores y MystNodes */}
          <TrafficPanel data={metricsByDevice} error={snapshotError} />

          {/* Network & Management Panel */}
          <div className="bg-cardbg border border-bordercolor rounded-xl p-5 shadow-lg">
            <div className="flex items-center justify-between mb-4 border-b border-bordercolor pb-3">
              <div className="flex items-center gap-2 text-neongreen font-semibold text-lg">
                <Wifi className="w-5 h-5" />
                <h2>Gestión y Red Fuera de Banda (OOB)</h2>
              </div>
              <span className="text-xs text-gray-400 font-mono">Topología Red Local</span>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div className="bg-darkbg/60 border border-bordercolor/80 rounded-lg p-4 flex flex-col justify-between">
                <div>
                  <div className="text-xs text-gray-400 mb-1 flex items-center gap-1.5 font-medium">
                    <Terminal className="w-4 h-4 text-neoncyan" /> Cockpit Web Console
                  </div>
                  <p className="text-xs text-gray-400 mt-1">
                    Terminal web e inspección de servicios systemd sin entorno gráfico.
                  </p>
                </div>
                <div className="mt-4 flex items-center justify-between">
                  <span className="text-xs font-mono text-neoncyan">Puerto 9090</span>
                  <a
                    href="https://192.168.1.150:9090"
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-xs px-2.5 py-1 rounded bg-blue-600/30 border border-blue-500/40 text-blue-300 hover:bg-blue-600/50 transition font-medium"
                  >
                    Abrir Cockpit →
                  </a>
                </div>
              </div>

              <div className="bg-darkbg/60 border border-bordercolor/80 rounded-lg p-4 flex flex-col justify-between">
                <div>
                  <div className="text-xs text-gray-400 mb-1 flex items-center gap-1.5 font-medium">
                    <ShieldCheck className="w-4 h-4 text-emerald-400" /> HP iLO 100i (BMC)
                  </div>
                  <p className="text-xs text-gray-400 mt-1">
                    Control de energía, encendido remoto e interfaz web de diagnóstico del chasis.
                  </p>
                </div>
                <div className="mt-4 flex items-center justify-between">
                  <span className="text-xs font-mono text-emerald-400">Standby 5V OK</span>
                  <span className="text-xs text-gray-400">IP Dedicada OOB</span>
                </div>
              </div>

              <div className="bg-darkbg/60 border border-bordercolor/80 rounded-lg p-4 flex flex-col justify-between">
                <div>
                  <div className="text-xs text-gray-400 mb-1 flex items-center gap-1.5 font-medium">
                    <Server className="w-4 h-4 text-neonorange" /> Sesión OpenSSH
                  </div>
                  <p className="text-xs text-gray-400 mt-1">
                    Consola nativa desde Windows Terminal con llave ED25519 en AlmaLinux.
                  </p>
                </div>
                <div className="mt-4">
                  <code className="text-[11px] block bg-black/60 p-1.5 rounded text-gray-300 font-mono truncate">
                    ssh admin@192.168.1.150
                  </code>
                </div>
              </div>
            </div>
          </div>
        </main>

        {/* Footer */}
        <footer className="border-t border-bordercolor/80 py-4 px-4 text-center text-xs text-gray-500">
          Xeon-Nexus-Sentinel · Ecosistema Híbrido IA & Criptominería · Google OKF v0.2 + Karpathy LLM Wiki
        </footer>
      </div>
    </AuthGuard>
  );
}
