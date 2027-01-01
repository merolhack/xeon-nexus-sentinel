import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const OLLAMA_TS = path.resolve(__dirname, "../src/lib/ollama.ts");

test("dashboard/src/lib/ollama.ts preserves orchestration and contract exports", () => {
  const src = fs.readFileSync(OLLAMA_TS, "utf8");
  for (const symbol of [
    "export interface OllamaOrchestrationInfo",
    "export interface OllamaModelsCatalog",
    "export interface OllamaNodeProfile",
    "export interface OllamaTelemetrySummary",
    "export type OllamaStreamEvent",
    "litellm",
  ]) {
    assert.ok(src.includes(symbol), `Expected ollama.ts to include: ${symbol}`);
  }
});

test("dashboard/src/lib/ollama.ts exposes DSH job and local service control helpers", () => {
  const src = fs.readFileSync(OLLAMA_TS, "utf8");
  for (const helper of ["launchDshJob", "cancelDshJob", "runLocalServiceAction"]) {
    assert.ok(src.includes(helper), `Expected ollama.ts to expose ${helper}`);
  }
});
