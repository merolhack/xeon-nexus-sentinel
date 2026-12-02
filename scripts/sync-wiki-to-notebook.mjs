#!/usr/bin/env node
/**
 * Sincroniza la LLM Wiki (wiki/, raw/, AGENTS.md, SPEC.md, index.md, log.md)
 * con el Gemini Notebook oficial de Xeon-Nexus-Sentinel:
 * https://notebook.google.com/notebook/1bd607be-628c-4228-a1f5-5b4f5dd59093
 * mediante @arlinamid/notebooklm-mcp (JSON-RPC 2.0 over stdio).
 *
 * Uso:
 *   node scripts/sync-wiki-to-notebook.mjs
 *   node scripts/sync-wiki-to-notebook.mjs --if-changed
 *   node scripts/sync-wiki-to-notebook.mjs --verify-only
 *   node scripts/sync-wiki-to-notebook.mjs --verify-only --debug
 *   node scripts/sync-wiki-to-notebook.mjs --setup-auth --debug
 *   node scripts/sync-wiki-to-notebook.mjs --ask="¿Cómo se calcula el límite de hilos en RandomX?"
 *   node scripts/sync-wiki-to-notebook.mjs --ask-only --ask="¿Qué arquitectura remota recomienda?"
 *   node scripts/sync-wiki-to-notebook.mjs --add-wiki-file=wiki/systems/remote-admin-android-cloud-relay.md
 *   node scripts/sync-wiki-to-notebook.mjs --replace-wiki-file=wiki/systems/remote-admin-android-cloud-relay.md
 */

import crypto from 'crypto';
import fs from 'fs';
import os from 'os';
import path from 'path';
import { spawn, spawnSync } from 'child_process';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT_DIR = path.resolve(__dirname, '..');
const WIKI_DIR = path.join(ROOT_DIR, 'wiki');
const RAW_DIR = path.join(ROOT_DIR, 'raw');
const STATE_FILE = path.join(ROOT_DIR, '.git', 'xeon-wiki-sync-state.json');

const NOTEBOOK_UUID = '1bd607be-628c-4228-a1f5-5b4f5dd59093';
const NOTEBOOK_ID = 'xeon-nexus-sentinel';
const MASTER_SOURCE_TITLE = 'XEON-NEXUS-SENTINEL-LLM-WIKI-MASTER.md';
const REMOTE_ADMIN_SOURCE_TITLE = 'XEON-NEXUS-SENTINEL-remote-admin-android-cloud-relay.md';
const MCP_REQUEST_TIMEOUT_MS = 10_000;
const MCP_LIST_SOURCES_TIMEOUT_MS = 30_000;
const MCP_SETUP_AUTH_TIMEOUT_MS = 120_000;
const MCP_SOURCE_MUTATION_TIMEOUT_MS = 120_000;
const MCP_QUESTION_TIMEOUT_MS = 120_000;

const args = process.argv.slice(2);
const ifChangedOnly = args.includes('--if-changed');
const dryRun = args.includes('--dry-run');
const verifyOnly = args.includes('--verify-only');
const setupAuthOnly = args.includes('--setup-auth');
const askOnly = args.includes('--ask-only');
const addWikiFileArg = args.find((a) => a.startsWith('--add-wiki-file='));
const addWikiFilePath = addWikiFileArg ? addWikiFileArg.slice('--add-wiki-file='.length) : null;
const addWikiFileOnly = Boolean(addWikiFileArg);
const replaceWikiFileArg = args.find((a) => a.startsWith('--replace-wiki-file='));
const replaceWikiFilePath = replaceWikiFileArg ? replaceWikiFileArg.slice('--replace-wiki-file='.length) : null;
const replaceWikiFileOnly = Boolean(replaceWikiFileArg);
const wikiFileActionOnly = addWikiFileOnly || replaceWikiFileOnly;
const debugMode = args.includes('--debug');
const askArg = args.find((a) => a.startsWith('--ask='));
const askQuestionText = askArg ? askArg.slice('--ask='.length) : null;
const DEBUG_LOG_DIR =
  process.platform === 'win32'
    ? path.join(process.env.LOCALAPPDATA || path.join(os.homedir(), 'AppData', 'Local'), 'notebooklm-mcp', 'Data', 'logs')
    : path.join(process.env.XDG_STATE_HOME || path.join(os.homedir(), '.local', 'state'), 'notebooklm-mcp', 'logs');
const DEBUG_LOG_FILE = path.join(DEBUG_LOG_DIR, 'sync-wiki-to-notebook-debug.log');

function sanitizeLogText(value) {
  return String(value)
    .replace(/https?:\/\/[^\s"'<>]+/gi, (candidate) => {
      try {
        const url = new URL(candidate);
        return `${url.origin}${url.pathname}`;
      } catch {
        return '[URL]';
      }
    })
    .replace(/\bBearer\s+[^\s,;]+/gi, 'Bearer [REDACTED]')
    .replace(/\b[A-Za-z0-9_-]{20,}(?:\.[A-Za-z0-9_-]{20,}){2}\b/g, '[REDACTED]')
    .replace(/\b(?:ghp_|github_pat_|sk-|gsk_|nvapi-|AIza)[A-Za-z0-9_-]{20,}\b/g, '[REDACTED]')
    .replace(/((?:cookie|set-cookie)\s*[:=])\s*[^\r\n]*/gi, '$1 [REDACTED]')
    .replace(
      /((?:authorization|password|token|secret|api[_-]?key)\s*[:=]\s*)[^\s,;]+/gi,
      '$1[REDACTED]'
    )
    .replace(/\b[A-Za-z0-9_-]{48,}\b/g, '[REDACTED]')
    .slice(0, 1000);
}

function debugLog(event, details = {}) {
  if (!debugMode) return;

  const safeDetails = Object.fromEntries(
    Object.entries(details).map(([key, value]) => [
      key,
      typeof value === 'string' ? sanitizeLogText(value) : value,
    ])
  );
  const line = JSON.stringify({
    timestamp: new Date().toISOString(),
    pid: process.pid,
    event,
    ...safeDetails,
  });

  console.error(`[notebooklm-debug] ${line}`);
  try {
    fs.mkdirSync(DEBUG_LOG_DIR, { recursive: true });
    fs.appendFileSync(DEBUG_LOG_FILE, `${line}\n`, 'utf8');
  } catch (error) {
    console.error(
      `[notebooklm-debug] No se pudo escribir el log persistente (${error.code || error.name}).`
    );
  }
}

function collectWikiFiles() {
  const ordered = [];
  const rootFiles = ['AGENTS.md', 'SPEC.md', 'index.md'];
  for (const rf of rootFiles) {
    const full = path.join(ROOT_DIR, rf);
    if (fs.existsSync(full)) ordered.push({ rel: rf, full });
  }

  const scanDir = (dirPath, relPrefix) => {
    if (!fs.existsSync(dirPath)) return;
    const entries = fs.readdirSync(dirPath, { withFileTypes: true });
    for (const entry of entries) {
      const full = path.join(dirPath, entry.name);
      if (entry.isDirectory()) {
        scanDir(full, `${relPrefix}/${entry.name}`);
      } else if (entry.name.endsWith('.md')) {
        if (entry.name === 'master-wiki-bundle.md') continue;
        ordered.push({ rel: `${relPrefix}/${entry.name}`, full });
      }
    }
  };

  scanDir(WIKI_DIR, 'wiki');
  scanDir(RAW_DIR, 'raw');

  return ordered;
}

function buildMasterWikiBundle() {
  const files = collectWikiFiles();
  const chunks = [];

  for (const file of files) {
    const body = fs.readFileSync(file.full, 'utf8').replace(/\r\n/g, '\n').replace(/[ \t]+$/gm, '').trim();
    chunks.push(`\n\n================================================================================\n# FILE: ${file.rel}\n================================================================================\n\n${body}`);
  }

  const logPath = path.join(ROOT_DIR, 'log.md');
  if (fs.existsSync(logPath)) {
    const logLines = fs.readFileSync(logPath, 'utf8').split(/\r?\n/).slice(-150).join('\n');
    chunks.push(`\n\n================================================================================\n# FILE: log.md (HISTORIAL Y BITÁCORA RECIENTE)\n================================================================================\n\n${logLines}`);
  }

  const rawBody = chunks.join('\n');
  const sha256 = crypto.createHash('sha256').update(rawBody, 'utf8').digest('hex');

  const header = [
    `# ${MASTER_SOURCE_TITLE} — Compendio Maestro de Conocimiento Xeon-Nexus-Sentinel`,
    `- **Notebook URL:** https://notebook.google.com/notebook/${NOTEBOOK_UUID}`,
    `- **Arquitectura:** Google OKF v0.2 + Karpathy 3-Layer LLM Wiki (\`raw/\`, \`wiki/\`, \`SPEC.md\`)`,
    `- **Archivos Compilados:** ${files.length + 1}`,
    `- **SHA-256:** \`${sha256}\``,
    `- **Fecha de Compilación:** ${new Date().toISOString()}`,
  ].join('\n');

  return {
    content: `${header}\n${rawBody}\n`,
    sha256,
    fileCount: files.length + 1,
  };
}

function hasGitWikiChanges(currentSha256) {
  try {
    if (fs.existsSync(STATE_FILE)) {
      const saved = JSON.parse(fs.readFileSync(STATE_FILE, 'utf8'));
      if (saved.sha256 === currentSha256) {
        return false;
      }
    }
  } catch {
    // Ignorar si el archivo de estado está corrupto
  }
  return true;
}

class McpStdioClient {
  constructor() {
    this.proc = null;
    this.buffer = '';
    this.stderrBuffer = '';
    this.droppingStderrLine = false;
    this.pending = new Map();
    this.nextId = 1;
  }

  logStderrLine(line) {
    if (!line) return;
    debugLog('mcp.stderr', {
      byteLength: Buffer.byteLength(line, 'utf8'),
      message: line,
    });
  }

  appendStderr(chunk) {
    let text = chunk.toString('utf8');
    if (this.droppingStderrLine) {
      const newlineIndex = text.indexOf('\n');
      if (newlineIndex === -1) return;
      text = text.slice(newlineIndex + 1);
      this.droppingStderrLine = false;
    }

    this.stderrBuffer += text;
    let newlineIndex;
    while ((newlineIndex = this.stderrBuffer.indexOf('\n')) !== -1) {
      const line = this.stderrBuffer.slice(0, newlineIndex).replace(/\r$/, '');
      if (Buffer.byteLength(line, 'utf8') <= 8192) {
        this.logStderrLine(line);
      } else {
        debugLog('mcp.stderr.line-dropped', {
          byteLength: Buffer.byteLength(line, 'utf8'),
          reason: 'line-too-long',
        });
      }
      this.stderrBuffer = this.stderrBuffer.slice(newlineIndex + 1);
    }

    const byteLength = Buffer.byteLength(this.stderrBuffer, 'utf8');
    if (byteLength > 8192) {
      debugLog('mcp.stderr.line-dropped', {
        byteLength,
        reason: 'unterminated-line-too-long',
      });
      this.stderrBuffer = '';
      this.droppingStderrLine = true;
    }
  }

  flushStderr() {
    if (!this.droppingStderrLine) this.logStderrLine(this.stderrBuffer);
    this.stderrBuffer = '';
    this.droppingStderrLine = false;
  }

  resolveNotebookLmEntrypoint() {
  const override = (process.env.NOTEBOOKLM_MCP_ENTRY || '').trim();
  if (override && fs.existsSync(override)) {
    return override;
  }

  const npxCacheRoot =
    process.platform === 'win32'
      ? path.join(
          process.env.LOCALAPPDATA || path.join(os.homedir(), 'AppData', 'Local'),
          'npm-cache',
          '_npx'
        )
      : path.join(os.homedir(), '.npm', '_npx');

  try {
    if (!fs.existsSync(npxCacheRoot)) return null;
    let bestPath = null;
    let bestMtime = -1;
    for (const dirName of fs.readdirSync(npxCacheRoot)) {
      const candidate = path.join(
        npxCacheRoot,
        dirName,
        'node_modules',
        '@arlinamid',
        'notebooklm-mcp',
        'dist',
        'index.js'
      );
      try {
        if (!fs.existsSync(candidate)) continue;
        const mtime = fs.statSync(candidate).mtimeMs;
        if (mtime > bestMtime) {
          bestMtime = mtime;
          bestPath = candidate;
        }
      } catch {
        // Ignorar entradas ilegibles en caché
      }
    }
    return bestPath;
  } catch {
    return null;
  }
}

  async start() {
    const isWin = process.platform === 'win32';
    const cachedEntry = this.resolveNotebookLmEntrypoint();
    if (cachedEntry) {
      debugLog('mcp.spawn.start', { command: process.execPath, mode: 'direct-cached-entry' });
      this.proc = spawn(process.execPath, [cachedEntry], {
        stdio: ['pipe', 'pipe', 'pipe'],
        shell: false,
        cwd: os.tmpdir(),
      });
    } else {
      const cmd = isWin ? 'npx.cmd' : 'npx';
      debugLog('mcp.spawn.start', { command: cmd, package: '@arlinamid/notebooklm-mcp' });
      this.proc = spawn(cmd, ['-y', '-p', '@arlinamid/notebooklm-mcp', 'notebooklm-mcp'], {
        stdio: ['pipe', 'pipe', 'pipe'],
        shell: isWin,
        cwd: os.tmpdir(),
      });
    }

    this.proc.on('error', (error) => {
      debugLog('mcp.spawn.error', { errorName: error.name, message: error.message });
    });
    this.proc.on('exit', (code, signal) => {
      this.flushStderr();
      debugLog('mcp.spawn.exit', { code, signal });
    });
    this.proc.stderr.on('data', (chunk) => {
      this.appendStderr(chunk);
    });
    this.proc.stderr.on('end', () => {
      this.flushStderr();
    });
    this.proc.stdout.on('data', (chunk) => {
      this.buffer += chunk.toString('utf8');
      let idx;
      while ((idx = this.buffer.indexOf('\n')) !== -1) {
        const line = this.buffer.slice(0, idx).trim();
        this.buffer = this.buffer.slice(idx + 1);
        if (!line.startsWith('{')) continue;
        try {
          const msg = JSON.parse(line);
          if (msg.id && this.pending.has(msg.id)) {
            const { resolve, reject } = this.pending.get(msg.id);
            this.pending.delete(msg.id);
            if (msg.error) reject(new Error(msg.error.message || JSON.stringify(msg.error)));
            else resolve(msg.result);
          }
        } catch (error) {
          debugLog('mcp.stdout.invalid-json', {
            errorName: error.name,
            lineLength: line.length,
          });
        }
      }
    });

    await this.request('initialize', {
      protocolVersion: '2024-11-05',
      capabilities: {},
      clientInfo: { name: 'xeon-wiki-sync', version: '1.0.0' },
    });
    this.notify('notifications/initialized', {});
  }

  request(method, params, timeoutMs = MCP_REQUEST_TIMEOUT_MS) {
    const id = this.nextId++;
    const startedAt = Date.now();
    const payload = JSON.stringify({ jsonrpc: '2.0', id, method, params }) + '\n';
    debugLog('mcp.request.start', { requestId: id, method, timeoutMs });
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => {
        this.pending.delete(id);
        this.notify('notifications/cancelled', {
          requestId: id,
          reason: `Timed out after ${timeoutMs}ms`,
        });
        debugLog('mcp.request.timeout', {
          requestId: id,
          method,
          timeoutMs,
          elapsedMs: Date.now() - startedAt,
        });
        const label =
          method === 'tools/call' && params?.name ? `${method} (${params.name})` : method;
        reject(new Error(`MCP timeout (${timeoutMs}ms) en ${label}`));
      }, timeoutMs);
      this.pending.set(id, {
        resolve: (val) => {
          clearTimeout(timer);
          debugLog('mcp.request.completed', {
            requestId: id,
            method,
            elapsedMs: Date.now() - startedAt,
          });
          resolve(val);
        },
        reject: (err) => {
          clearTimeout(timer);
          debugLog('mcp.request.failed', {
            requestId: id,
            method,
            elapsedMs: Date.now() - startedAt,
            error: err.message,
          });
          reject(err);
        },
      });
      this.proc.stdin.write(payload);
    });
  }

  notify(method, params) {
    try {
      this.proc.stdin.write(JSON.stringify({ jsonrpc: '2.0', method, params }) + '\n');
      debugLog('mcp.notification.sent', { method });
    } catch (error) {
      debugLog('mcp.notification.failed', { method, error: error.message });
    }
  }

  async callTool(name, argsObj, timeoutMs = MCP_REQUEST_TIMEOUT_MS) {
    debugLog('mcp.tool.start', { tool: name });
    const res = await this.request('tools/call', { name, arguments: argsObj }, timeoutMs);
    if (res?.structuredContent) {
      debugLog('mcp.tool.completed', { tool: name, success: res.structuredContent?.success ?? null });
      return res.structuredContent;
    }
    const text = res?.content?.[0]?.text;
    if (text) {
      try {
        const result = JSON.parse(text);
        debugLog('mcp.tool.completed', { tool: name, success: result?.success ?? null });
        return result;
      } catch {
        debugLog('mcp.tool.completed', { tool: name, responseFormat: 'text' });
        return { raw: text };
      }
    }
    debugLog('mcp.tool.completed', { tool: name, responseFormat: 'structured' });
    return res;
  }

  async close() {
    if (!this.proc) return;
    const proc = this.proc;
    debugLog('mcp.close.start', { pid: proc.pid });
    for (const requestId of this.pending.keys()) {
      this.notify('notifications/cancelled', {
        requestId,
        reason: 'MCP client is shutting down',
      });
    }

    try {
      proc.stdin.end();
    } catch (error) {
      debugLog('mcp.close.stdin.error', { error: error.message });
    }

    if (proc.exitCode !== null || proc.signalCode !== null) {
      debugLog('mcp.close.already-exited', { code: proc.exitCode, signal: proc.signalCode });
      return;
    }

    const exited = await new Promise((resolve) => {
      const timer = setTimeout(() => {
        proc.removeListener('close', onClose);
        resolve(false);
      }, 1000);
      const onClose = () => {
        clearTimeout(timer);
        resolve(true);
      };
      proc.once('close', onClose);
    });

    if (!exited && proc.exitCode === null && proc.signalCode === null) {
      debugLog('mcp.close.grace-period-expired', { pid: proc.pid });
      if (process.platform === 'win32') {
        const result = spawnSync(
          'taskkill.exe',
          ['/PID', String(proc.pid), '/T', '/F'],
          { stdio: 'ignore', windowsHide: true, timeout: 2000 }
        );
        debugLog('mcp.close.tree-termination', {
          pid: proc.pid,
          exitCode: result.status,
          errorCode: result.error?.code,
        });
        if (result.error || result.status !== 0) {
          console.error(
            `[notebooklm] No se pudo confirmar el cierre del árbol MCP para PID ${proc.pid}.`
          );
        }
      } else {
        const killed = proc.kill('SIGTERM');
        debugLog('mcp.close.signal', { pid: proc.pid, sent: killed });
      }
    } else {
      debugLog('mcp.close.completed', { pid: proc.pid });
    }
  }
}

function resolveWikiSourceFile(relativePath) {
  const normalizedPath = relativePath.replace(/\\/g, '/');
  if (!normalizedPath.startsWith('wiki/') || normalizedPath.includes('..')) {
    throw new Error('--add-wiki-file y --replace-wiki-file solo aceptan rutas Markdown dentro de wiki/.');
  }

  const fullPath = path.resolve(ROOT_DIR, normalizedPath);
  const relativeToWiki = path.relative(WIKI_DIR, fullPath);
  if (
    path.isAbsolute(relativeToWiki) ||
    relativeToWiki === '..' ||
    relativeToWiki.startsWith(`..${path.sep}`) ||
    !fullPath.endsWith('.md') ||
    path.basename(fullPath) === 'master-wiki-bundle.md' ||
    !fs.existsSync(fullPath) ||
    !fs.statSync(fullPath).isFile()
  ) {
    throw new Error('--add-wiki-file y --replace-wiki-file deben señalar un archivo Markdown existente dentro de wiki/, no el bundle maestro.');
  }

  return { fullPath, relativePath: normalizedPath };
}

async function main() {
  if (args.includes('--add-wiki-file') || (addWikiFileOnly && !addWikiFilePath)) {
    throw new Error('--add-wiki-file requiere una ruta Markdown explícita, por ejemplo --add-wiki-file=wiki/systems/archivo.md.');
  }
  if (args.includes('--replace-wiki-file') || (replaceWikiFileOnly && !replaceWikiFilePath)) {
    throw new Error('--replace-wiki-file requiere una ruta Markdown explícita, por ejemplo --replace-wiki-file=wiki/systems/archivo.md.');
  }
  if (addWikiFileOnly && replaceWikiFileOnly) {
    throw new Error('Elige solo uno: --add-wiki-file o --replace-wiki-file.');
  }
  if (askOnly && !askQuestionText) {
    throw new Error('--ask-only requiere --ask="pregunta".');
  }
  if (askOnly && (dryRun || verifyOnly || setupAuthOnly || ifChangedOnly)) {
    throw new Error('--ask-only no se puede combinar con --dry-run, --verify-only, --setup-auth ni --if-changed.');
  }
  if (wikiFileActionOnly && (dryRun || verifyOnly || setupAuthOnly || ifChangedOnly || askOnly || askQuestionText)) {
    throw new Error('--add-wiki-file y --replace-wiki-file no se pueden combinar con otros modos de sincronización o consulta.');
  }
  const wikiSourceFile = wikiFileActionOnly
    ? resolveWikiSourceFile(addWikiFilePath || replaceWikiFilePath)
    : null;
  if (setupAuthOnly && (dryRun || verifyOnly || ifChangedOnly || askQuestionText)) {
    throw new Error('--setup-auth no se puede combinar con --dry-run, --verify-only, --if-changed ni --ask.');
  }

  debugLog('run.start', {
    mode: replaceWikiFileOnly ? 'replace-wiki-file' : addWikiFileOnly ? 'add-wiki-file' : askOnly ? 'ask-only' : setupAuthOnly ? 'setup-auth' : dryRun ? 'dry-run' : verifyOnly ? 'verify-only' : 'sync',
    nodeVersion: process.version,
    platform: process.platform,
    debugLogFile: DEBUG_LOG_FILE,
  });
  const bundle =
    dryRun || (!verifyOnly && !setupAuthOnly && !askOnly && !wikiFileActionOnly)
      ? buildMasterWikiBundle()
      : null;
  if (bundle) {
    console.log(`📚 Compilados ${bundle.fileCount} archivos de la LLM Wiki (${bundle.content.length} caracteres, SHA-256: ${bundle.sha256.slice(0, 12)}...)`);
    debugLog('bundle.completed', {
      fileCount: bundle.fileCount,
      characterCount: bundle.content.length,
      sha256Prefix: bundle.sha256.slice(0, 12),
    });

    fs.writeFileSync(path.join(WIKI_DIR, 'master-wiki-bundle.md'), bundle.content, 'utf8');
    debugLog('bundle.local-copy-written');
  }

  if (ifChangedOnly && !hasGitWikiChanges(bundle.sha256) && !askQuestionText) {
    console.log('✅ El hash SHA-256 coincide con el último estado sincronizado. Saltando subida.');
    debugLog('sync.skipped-unchanged');
    process.exit(0);
  }

  if (dryRun) {
    console.log('✅ Modo dry-run completado.');
    debugLog('run.completed', { result: 'dry-run' });
    process.exit(0);
  }

  const client = new McpStdioClient();
  let sessionId;
  try {
    await client.start();
    if (setupAuthOnly) {
      debugLog('auth.setup.start');
      const setupResult = await client.callTool('setup_auth', {}, MCP_SETUP_AUTH_TIMEOUT_MS);
      if (setupResult?.success !== true) {
        debugLog('auth.setup.failed', { success: setupResult?.success ?? null });
        throw new Error('setup_auth no confirmó que el flujo de autenticación se haya iniciado.');
      }
      debugLog('auth.setup.started', { success: true });
      console.log(
        '✅ Flujo de setup_auth iniciado. Completa el acceso en la ventana de Google y después ejecuta --verify-only.'
      );
    } else {
      debugLog('auth.health.start');
      const health = await client.callTool('get_health', {});
      const authenticated = Boolean(health?.data?.authenticated);
      debugLog('auth.health.result', { authenticated });
      if (!authenticated) {
        throw new Error(
          'notebooklm-mcp informa authenticated:false. Ejecuta --setup-auth desde Windows y repite --verify-only.'
        );
      }

      if (verifyOnly) {
        const sourcesRes = await client.callTool(
          'list_sources',
          { notebook_id: NOTEBOOK_ID },
          MCP_LIST_SOURCES_TIMEOUT_MS
        );
        const sources = sourcesRes?.data?.sources || [];
        const wikiSources = sources.filter(
          (source) =>
            typeof source.title === 'string' &&
            (source.title.startsWith('XEON-NEXUS-SENTINEL-') ||
             source.title === MASTER_SOURCE_TITLE ||
             source.title.includes('master-wiki-bundle') ||
             source.title === REMOTE_ADMIN_SOURCE_TITLE)
        );
        debugLog('sources.verified', {
          totalCount: sources.length,
          wikiSourceCount: wikiSources.length,
        });
        console.log(`🔎 Fuentes en Notebook: ${sources.length}; fuentes Wiki Xeon coincidentes: ${wikiSources.length}`);
        for (const source of wikiSources) {
          console.log(`- ${source.title}`);
        }
      } else if (wikiFileActionOnly) {
        const sourcesRes = await client.callTool(
          'list_sources',
          { notebook_id: NOTEBOOK_ID },
          MCP_LIST_SOURCES_TIMEOUT_MS
        );
        sessionId = sourcesRes?.data?.session_id || sessionId;
        const sources = sourcesRes?.data?.sources || [];
        const sourceTitle = `XEON-NEXUS-SENTINEL-${path.basename(wikiSourceFile.fullPath)}`;
        const existingSources = sources.filter((source) => source.title === sourceTitle);
        if (addWikiFileOnly && existingSources.length > 0) {
          throw new Error(`La fuente ${sourceTitle} ya existe; se detuvo para evitar duplicados o reemplazos no solicitados.`);
        }
        if (replaceWikiFileOnly && existingSources.length === 0) {
          throw new Error(`No existe la fuente ${sourceTitle}; se detuvo para evitar una sustitución ambigua.`);
        }

        const content = fs.readFileSync(wikiSourceFile.fullPath, 'utf8');
        debugLog('source.file.add.start', {
          relativePath: wikiSourceFile.relativePath,
          characterCount: content.length,
        });
        const addRes = await client.callTool(
          'add_source',
          {
            notebook_id: NOTEBOOK_ID,
            ...(sessionId ? { session_id: sessionId } : {}),
            type: 'text',
            title: sourceTitle,
            content,
          },
          MCP_SOURCE_MUTATION_TIMEOUT_MS
        );
        if (!addRes?.success) {
          debugLog('source.file.add.failed', { success: false });
          throw new Error(`No se pudo agregar la fuente ${sourceTitle} a Gemini Notebook.`);
        }
        if (replaceWikiFileOnly) {
          for (const oldSource of existingSources) {
            const deleteRes = await client.callTool(
              'delete_source',
              {
                notebook_id: NOTEBOOK_ID,
                ...(sessionId ? { session_id: sessionId } : {}),
                source: oldSource.id,
                confirm: true,
              },
              MCP_SOURCE_MUTATION_TIMEOUT_MS
            );
            if (!deleteRes?.success) {
              throw new Error(`Se agregó la fuente nueva, pero no se pudo retirar la versión anterior ${sourceTitle}.`);
            }
          }
        }
        debugLog('source.file.add.completed', {
          relativePath: wikiSourceFile.relativePath,
          success: true,
        });
        console.log(
          `✅ Fuente Markdown ${replaceWikiFileOnly ? 'actualizada' : 'agregada'} sin sincronizar el bundle: ${sourceTitle}`
        );
      } else if (!askOnly && (!ifChangedOnly || hasGitWikiChanges(bundle.sha256))) {
        console.log('🔍 Verificando fuentes existentes en Gemini Notebook...');
        debugLog('sources.list.start');
        const sourcesRes = await client.callTool(
          'list_sources',
          { notebook_id: NOTEBOOK_ID },
          MCP_LIST_SOURCES_TIMEOUT_MS
        );
        sessionId = sourcesRes?.data?.session_id || sessionId;
        const sources = sourcesRes?.data?.sources || [];
        const oldWikiSources = sources.filter(
          (s) =>
            typeof s.title === 'string' &&
            (s.title.startsWith('XEON-NEXUS-SENTINEL-LLM-WIKI') ||
             s.title === MASTER_SOURCE_TITLE ||
             s.title.includes('master-wiki-bundle'))
        );
        debugLog('sources.list.completed', {
          totalCount: sources.length,
          wikiSourceCount: oldWikiSources.length,
        });

        console.log(`📤 Subiendo ${MASTER_SOURCE_TITLE} a Gemini Notebook (${NOTEBOOK_UUID})...`);
        debugLog('source.add.start', { characterCount: bundle.content.length });
        const addRes = await client.callTool(
          'add_source',
          {
            notebook_id: NOTEBOOK_ID,
            ...(sessionId ? { session_id: sessionId } : {}),
            type: 'text',
            title: MASTER_SOURCE_TITLE,
            content: bundle.content,
          },
          MCP_SOURCE_MUTATION_TIMEOUT_MS
        );
        sessionId = addRes?.data?.session_id || sessionId;

        if (!addRes?.success) {
          debugLog('source.add.failed', { success: false });
          throw new Error('Fallo al subir la fuente a Gemini Notebook; revisa el log de debug sin compartir su contenido de sesión.');
        }
        debugLog('source.add.completed', { success: true });
        console.log(`✅ Fuente subida exitosamente: ${MASTER_SOURCE_TITLE}`);

        for (const oldSrc of oldWikiSources) {
          console.log(`🧹 Eliminando captura previa: ${oldSrc.title} (${oldSrc.id})...`);
          debugLog('source.delete.start');
          await client.callTool(
            'delete_source',
            {
              notebook_id: NOTEBOOK_ID,
              ...(sessionId ? { session_id: sessionId } : {}),
              source: oldSrc.id,
              confirm: true,
            },
            MCP_SOURCE_MUTATION_TIMEOUT_MS
          );
          debugLog('source.delete.completed');
        }

        fs.writeFileSync(
          STATE_FILE,
          JSON.stringify(
            {
              sha256: bundle.sha256,
              syncedAt: new Date().toISOString(),
              fileCount: bundle.fileCount,
              charCount: bundle.content.length,
            },
            null,
            2
          ),
          'utf8'
        );
        debugLog('sync.state.saved', {
          fileCount: bundle.fileCount,
          characterCount: bundle.content.length,
        });
      }

      if (askQuestionText && !verifyOnly) {
        console.log('💬 Preguntando a Gemini Notebook...');
        debugLog('question.start', { characterCount: askQuestionText.length });
        const askRes = await client.callTool(
          'ask_question',
          {
            notebook_id: NOTEBOOK_ID,
            ...(sessionId ? { session_id: sessionId } : {}),
            question: askQuestionText,
          },
          MCP_QUESTION_TIMEOUT_MS
        );
        debugLog('question.completed', { hasAnswer: Boolean(askRes?.data?.answer) });
        console.log('\n================ RESPUESTA GEMINI NOTEBOOK ================\n');
        console.log(askRes?.data?.answer || JSON.stringify(askRes, null, 2));
        console.log('\n===========================================================\n');
      }
    }
  } finally {
    await client.close();
  }
  debugLog('run.completed', {
    result: setupAuthOnly ? 'setup-auth-launched' : replaceWikiFileOnly ? 'wiki-file-replaced' : addWikiFileOnly ? 'wiki-file-added' : 'success',
  });
  process.exit(0);
}

main().catch((err) => {
  debugLog('run.failed', { errorName: err.name, message: err.message });
  console.error(`❌ Fallo en sincronización de la Wiki: ${sanitizeLogText(err.message)}`);
  process.exit(1);
});
