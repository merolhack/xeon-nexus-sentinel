"use client";

import React, { FormEvent, useState } from "react";
import { Bot, KeyRound, LoaderCircle, RefreshCw, Send, ShieldCheck } from "lucide-react";
import { fetchOllamaModels, normalizeOllamaAgentUrl, streamOllamaPrompt } from "../lib/ollama";

export default function OllamaConsole() {
  const [endpoint, setEndpoint] = useState("");
  const [agentToken, setAgentToken] = useState("");
  const [models, setModels] = useState<string[]>([]);
  const [model, setModel] = useState("");
  const [prompt, setPrompt] = useState("");
  const [response, setResponse] = useState("");
  const [error, setError] = useState("");
  const [checking, setChecking] = useState(false);
  const [sending, setSending] = useState(false);
  const [connected, setConnected] = useState(false);

  const handleCheckConnection = async () => {
    setChecking(true);
    setError("");
    setConnected(false);
    setModels([]);
    setModel("");

    try {
      const baseUrl = normalizeOllamaAgentUrl(endpoint);
      setEndpoint(baseUrl);
      const availableModels = await fetchOllamaModels(baseUrl, agentToken);
      setModels(availableModels);
      setModel(availableModels[0] || "");
      setConnected(true);
      if (availableModels.length === 0) {
        setError("Agente disponible, pero ningún modelo permitido está instalado.");
      }
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "No se pudo consultar el agente.");
    } finally {
      setChecking(false);
    }
  };

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError("");
    setResponse("");
    setSending(true);

    try {
      await streamOllamaPrompt(endpoint, agentToken, model, prompt, (token) => {
        setResponse((current) => current + token);
      });
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "La inferencia no se completó.");
    } finally {
      setSending(false);
    }
  };

  return (
    <section className="bg-cardbg border border-bordercolor rounded-xl p-5 shadow-lg">
      <div className="flex items-center justify-between gap-3 mb-4 border-b border-bordercolor pb-3">
        <div className="flex items-center gap-2 text-accent font-semibold text-lg">
          <Bot className="w-5 h-5" />
          <h2>Enviar instrucción a Ollama</h2>
        </div>
        <span
          className={`text-xs px-2.5 py-1 rounded font-mono ${
            connected
              ? "bg-emerald-950/80 border border-emerald-800 text-emerald-300"
              : "bg-gray-800 text-gray-400"
          }`}
        >
          {connected ? "AGENTE CONECTADO" : "SIN VERIFICAR"}
        </span>
      </div>

      <p className="text-sm text-gray-400 mb-4">
        Envía texto al modelo local por un agente privado en Tailscale. No ejecuta
        comandos ni herramientas en el equipo.
      </p>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-3 mb-4">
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
            placeholder="https://windows.<tailnet>.ts.net"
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
              placeholder="Token configurado en el nodo Ollama"
              autoComplete="off"
              className="w-full bg-darkbg border border-bordercolor rounded-lg pl-9 pr-3 py-2 text-sm text-white focus:outline-none focus:border-accent"
            />
          </span>
        </label>
      </div>

      <div className="flex flex-col sm:flex-row sm:items-end gap-3 mb-4">
        <label className="block flex-1 text-xs text-gray-300">
          Modelo permitido
          <select
            value={model}
            onChange={(event) => setModel(event.target.value)}
            disabled={models.length === 0 || sending}
            className="mt-1 w-full bg-darkbg border border-bordercolor rounded-lg px-3 py-2 text-sm text-white disabled:opacity-50"
          >
            {models.length === 0 && <option value="">Conecta para cargar modelos</option>}
            {models.map((availableModel) => (
              <option key={availableModel} value={availableModel}>
                {availableModel}
              </option>
            ))}
          </select>
        </label>
        <button
          type="button"
          onClick={handleCheckConnection}
          disabled={checking || sending || !endpoint.trim() || !agentToken.trim()}
          className="px-4 py-2 rounded-lg bg-darkbg border border-bordercolor hover:border-gray-600 text-gray-200 transition flex items-center justify-center gap-2 text-sm disabled:opacity-50"
        >
          {checking ? (
            <LoaderCircle className="w-4 h-4 animate-spin" />
          ) : (
            <RefreshCw className="w-4 h-4" />
          )}
          {checking ? "Conectando..." : "Conectar"}
        </button>
      </div>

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
          placeholder="Escribe una pregunta para el modelo. No incluyas contraseñas ni claves."
          disabled={sending}
          className="w-full resize-y bg-darkbg border border-bordercolor rounded-lg px-3 py-2 text-sm text-white placeholder:text-gray-600 focus:outline-none focus:border-accent disabled:opacity-50"
        />
        <div className="mt-2 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
          <p className="text-[11px] text-gray-500 flex items-center gap-1">
            <ShieldCheck className="w-3.5 h-3.5 text-emerald-400" />
            El token solo permanece en memoria mientras esta página está abierta.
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
            {sending ? "Generando..." : "Enviar a Ollama"}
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

      {response && (
        <div className="mt-4 rounded-lg border border-bordercolor bg-darkbg p-4">
          <h3 className="text-xs font-semibold uppercase tracking-wide text-gray-400 mb-2">
            Respuesta del modelo
          </h3>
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
