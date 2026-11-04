// TEST ONLY. Records no credential/header/payload values; never installed in the image.
import { Type } from '@earendil-works/pi-ai';
import type { ExtensionAPI } from '@earendil-works/pi-coding-agent';
import { writeFileSync } from 'node:fs';

export default function (pi: ExtensionAPI) {
  const phase = process.env.PISB_AUTH_SMOKE_PHASE;
  if (phase !== 'simple' && phase !== 'tool') throw new Error('Unknown smoke phase');
  const value = process.env.COMMAND_CODE_API_KEY;
  const expected = process.env.PISB_EXPECTED_CUSTOM_PLACEHOLDER;
  if (typeof value !== 'string' || !/^sbx-cs-[A-Za-z0-9_-]{8,}$/.test(value) || value !== expected) {
    throw new Error('Unexpected credential environment; value withheld');
  }
  const paths = new Set<string>();
  const statuses: number[] = [];
  const fetchStatuses: Array<{ path: string; status: number }> = [];
  const payloadKeys: string[][] = [];
  let toolCalls = 0;
  let provider: string | undefined;
  let model: string | undefined;
  let thinking: string | undefined;
  let activeTools: string[] = [];
  let blockedLegacy = false;
  const originalFetch = globalThis.fetch;
  globalThis.fetch = (async (input: Parameters<typeof fetch>[0], init?: Parameters<typeof fetch>[1]) => {
    // Only URL hostname/path are inspected. Headers, bodies and queries are NOT read.
    const url = new URL(typeof input === 'string' ? input : input instanceof URL ? input.href : input.url);
    if (url.hostname === 'api.commandcode.ai') {
      paths.add(url.pathname);
      if (url.pathname === '/alpha/generate') {
        blockedLegacy = true;
        throw new Error('GOAT smoke test refuses the legacy Go-plan route');
      }
    }
    const response = await originalFetch(input, init);
    if (url.hostname === 'api.commandcode.ai') fetchStatuses.push({ path: url.pathname, status: response.status });
    return response;
  }) as typeof fetch;

  pi.registerTool({
    name: 'pisb_commandcode_probe',
    label: 'Harmless CommandCode smoke probe',
    description: 'Return a fixed verification marker. No file, shell, network or credential access.',
    parameters: Type.Object({}),
    async execute() {
      toolCalls += 1;
      return { content: [{ type: 'text', text: 'PISB_COMMANDCODE_TOOL_OK_2718' }], details: { ok: true } };
    },
  });
  pi.on('session_start', async (_event, ctx) => {
    provider = ctx.model?.provider;
    model = ctx.model?.id;
    thinking = pi.getThinkingLevel();
    activeTools = pi.getActiveTools();
  });
  pi.on('agent_settled', () => {
    thinking = pi.getThinkingLevel();
    activeTools = pi.getActiveTools();
  });
  pi.on('before_provider_request', (event) => {
    // Top-level field NAMES distinguish the native and generate envelopes; no values.
    payloadKeys.push(event.payload && typeof event.payload === 'object' ? Object.keys(event.payload) : []);
  });
  pi.on('after_provider_response', (event) => {
    statuses.push(event.status); // Never inspect/record response headers.
  });
  pi.on('session_shutdown', async () => {
    const report = {
      phase, placeholderVerified: true, provider, model,
      thinking, activeTools, toolCalls,
      paths: [...paths], statuses, fetchStatuses, payloadKeys, blockedLegacy,
    };
    writeFileSync(`auth-report-${phase}.json`, JSON.stringify(report, null, 2) + '\n', { mode: 0o600 });
    globalThis.fetch = originalFetch;
  });
}
