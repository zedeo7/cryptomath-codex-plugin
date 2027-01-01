// CryptoMath — DSH host plugin. Registers the CryptoMath tool suite under the `cryptomath_` prefix.
// Tools reuse the dependency-free Python implementation shipped in ./server; no third-party packages are imported.
import { spawn } from 'node:child_process';
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const specs = JSON.parse(readFileSync(path.join(here, 'tools.json'), 'utf8'));
const guideText = readFileSync(path.join(here, 'docs', 'GUIDE.md'), 'utf8');
const MAX_OUTPUT_BYTES = 8 * 1024 * 1024;

const output = {
  schema: {
    type: 'object',
    additionalProperties: false,
    required: ['text'],
    properties: { text: { type: 'string' } },
  },
  render(_args, value) {
    return [{ type: 'text', text: value && typeof value.text === 'string' ? value.text : '' }];
  },
};

function runBridge(python, bridgePath, toolName, args, signal, timeoutMs) {
  return new Promise((resolve, reject) => {
    let settled = false;
    let stdout = '';
    let stderr = '';
    let stdoutBytes = 0;
    let timedOut = false;
    const child = spawn(python, [bridgePath, toolName], {
      cwd: here,
      stdio: ['pipe', 'pipe', 'pipe'],
      windowsHide: true,
      env: { ...process.env, PYTHONIOENCODING: 'utf-8', PYTHONUTF8: '1' },
    });
    const finish = (fn, value) => {
      if (settled) return;
      settled = true;
      clearTimeout(timer);
      if (signal) signal.removeEventListener('abort', onAbort);
      fn(value);
    };
    const fail = (message) => finish(reject, new Error(message));
    const onAbort = () => {
      try { child.kill(); } catch { /* already exited */ }
      fail('CryptoMath tool call was cancelled.');
    };
    if (signal && signal.aborted) { onAbort(); return; }
    if (signal) signal.addEventListener('abort', onAbort, { once: true });
    const timer = setTimeout(() => {
      timedOut = true;
      try { child.kill(); } catch { /* already exited */ }
    }, timeoutMs);
    child.on('error', (error) => {
      if (error && error.code === 'ENOENT') {
        fail(`Python executable '${python}' was not found. Install Python 3.9+ and put it on PATH, or set CRYPTOMATH_PYTHON / config.python.`);
      } else {
        fail(`Could not start the CryptoMath Python bridge: ${error && error.message ? error.message : String(error)}`);
      }
    });
    child.stdout.on('data', (chunk) => {
      stdoutBytes += chunk.length;
      if (stdoutBytes > MAX_OUTPUT_BYTES) {
        try { child.kill(); } catch { /* already exited */ }
        fail('CryptoMath output exceeded the 8 MiB safety limit.');
        return;
      }
      stdout += chunk.toString('utf8');
    });
    child.stderr.on('data', (chunk) => {
      if (stderr.length < 64 * 1024) stderr += chunk.toString('utf8');
    });
    child.on('close', (code, termSignal) => {
      if (settled) return;
      if (timedOut) {
        fail(`CryptoMath tool '${toolName}' timed out after ${Math.round(timeoutMs / 1000)} s.`);
        return;
      }
      const trimmed = stdout.trim();
      let parsed = null;
      try { parsed = JSON.parse(trimmed); } catch {
        const lines = trimmed.split(/\r?\n/).filter(Boolean);
        try { parsed = JSON.parse(lines[lines.length - 1] || ''); } catch { /* handled below */ }
      }
      if (!parsed || typeof parsed !== 'object' || typeof parsed.ok !== 'boolean') {
        const tail = (stderr.trim() || trimmed).slice(-2000);
        fail(`CryptoMath bridge returned no usable result (exit ${code}${termSignal ? ', ' + termSignal : ''}). ${tail}`);
        return;
      }
      if (!parsed.ok) { fail(String(parsed.text || 'CryptoMath tool failed')); return; }
      finish(resolve, { text: String(parsed.text || '') });
    });
    child.stdin.on('error', () => { /* child exited before reading; close handler reports it */ });
    child.stdin.end(JSON.stringify({ tool: toolName, args }));
  });
}

export const inject = ['tools'];

export function apply(ctx, config = {}) {
  const python = config.python || process.env.CRYPTOMATH_PYTHON || 'python';
  const bridgePath = path.join(here, 'server', 'bridge.py');
  const baseTimeoutMs = Number.isFinite(config.toolTimeoutMs) && config.toolTimeoutMs > 0 ? config.toolTimeoutMs : 60000;
  const leanTimeoutMs = Number.isFinite(config.leanTimeoutMs) && config.leanTimeoutMs > 0 ? config.leanTimeoutMs : 150000;

  ctx.effect(() => ctx.tools.register({
    name: 'cryptomath_guide',
    description: 'Load the CryptoMath research workflow: when to use each cryptomath_* tool, how to turn a cryptography question into precise mathematical claims, how to decompose hard problems, evidence labels, and Lean verification rules. Call this first when starting a mathematical cryptography task or when unsure which CryptoMath tool fits.',
    parameters: { type: 'object', properties: {}, additionalProperties: false },
    output,
    async execute() { return { text: guideText }; },
  }));

  for (const spec of specs) {
    const isLean = spec.name === 'lean_check';
    const timeoutMs = isLean ? leanTimeoutMs : baseTimeoutMs;
    ctx.effect(() => ctx.tools.register({
      name: 'cryptomath_' + spec.name,
      description: spec.description,
      parameters: spec.inputSchema,
      output,
      timeoutMs,
      async execute(args, exec) {
        const value = await runBridge(python, bridgePath, spec.name, args ?? {}, exec && exec.signal, timeoutMs);
        return value;
      },
    }));
  }
}
