// TEST ONLY: safe metadata and one fixed, no-IO tool. Never log auth/header/body values.
import { Type } from '@earendil-works/pi-ai';
import type { ExtensionAPI } from '@earendil-works/pi-coding-agent';
import { writeFileSync } from 'node:fs';

export default function(pi: ExtensionAPI) {
  const phase=process.env.PISB_AUTH_SMOKE_PHASE;
  if (phase!=='simple' && phase!=='tool') throw new Error('Unknown smoke phase');
  const account=process.env.PISB_CODEX_ACCOUNT;
  const expectedId=process.env.PISB_EXPECTED_CODEX_ID;
  if (!expectedId || account!=='pisb-codex-account-'+expectedId) throw new Error('Mask guard failed; values withheld');
  const statuses:number[]=[], paths=new Set<string>(); let toolCalls=0;
  let provider:string|undefined,model:string|undefined,thinking:string|undefined,activeTools:string[]=[];
  const originalFetch=globalThis.fetch;
  globalThis.fetch=(async(input:Parameters<typeof fetch>[0],init?:Parameters<typeof fetch>[1])=>{
    const url=new URL(typeof input==='string'?input:input instanceof URL?input.href:input.url);
    if (url.hostname==='chatgpt.com') paths.add(url.pathname);
    return originalFetch(input,init);
  }) as typeof fetch;
  pi.registerTool({name:'pisb_codex_probe',label:'Harmless Codex probe',
    description:'Return a fixed verification marker. No file, shell, network or credential access.',
    parameters:Type.Object({}),async execute(){toolCalls++;return{
      content:[{type:'text',text:'PISB_CODEX_TOOL_OK_3141'}],details:{ok:true}};}});
  pi.on('session_start',async(_event,ctx)=>{
    provider=ctx.model?.provider;model=ctx.model?.id;thinking=pi.getThinkingLevel();activeTools=pi.getActiveTools();
  });
  pi.on('after_provider_response',event=>{statuses.push(event.status);});
  pi.on('session_shutdown',async()=>{
    writeFileSync(`auth-report-${phase}.json`,JSON.stringify({phase,placeholderVerified:true,
      provider,model,thinking,activeTools,toolCalls,paths:[...paths],statuses},null,2)+'\n',{mode:0o600});
    globalThis.fetch=originalFetch;
  });
}
