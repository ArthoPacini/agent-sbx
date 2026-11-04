// Run in candidate Docker image via stdin, --network none, NO mounts or real credentials.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import http from 'node:http';
import {spawn} from 'node:child_process';
const directory=fs.mkdtempSync(path.join(os.tmpdir(),'pisb-claude-public-'));
const token='sk-ant-oat01-pisb-public-placeholder-not-a-token';
const paths=new Set();let modelRequests=0,oauthHeader=true,noApiKey=true;
const server=http.createServer((request,response)=>{
  paths.add(request.url.split('?')[0]);
  if(request.url.startsWith('/v1/messages')){
    modelRequests++;
    oauthHeader&&=request.headers.authorization==='Bearer '+token;
    noApiKey&&=!request.headers['x-api-key'];
  }
  response.writeHead(400,{'Content-Type':'application/json'});
  response.end(JSON.stringify({type:'error',error:{type:'invalid_request_error',message:'PISB_CONTROLLED_CLAUDE_MOCK_ONLY'}}));
});
await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
const env={PATH:'/usr/local/share/npm-global/bin:/usr/local/bin:/usr/bin:/bin',HOME:directory,TMPDIR:directory,
  CLAUDE_CONFIG_DIR:directory+'/.claude',CLAUDE_CODE_OAUTH_TOKEN:token,
  ANTHROPIC_BASE_URL:`http://127.0.0.1:${server.address().port}`,
  DISABLE_UPDATES:'1',DISABLE_AUTOUPDATER:'1',DISABLE_TELEMETRY:'1',DISABLE_ERROR_REPORTING:'1',
  CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC:'1',CI:'1'};
const child=spawn('/usr/local/bin/claude',['-p','PUBLIC LOCAL MOCK ONLY','--model','sonnet','--effort','low',
  '--tools','','--no-session-persistence','--output-format','json','--max-turns','1',
  '--setting-sources','','--strict-mcp-config','--mcp-config','{"mcpServers":{}}'],{
  cwd:directory,env,stdio:['ignore','pipe','pipe']});
let output='';child.stdout.on('data',data=>{output+=data});child.stderr.on('data',data=>{output+=data});
const timer=setTimeout(()=>child.kill('SIGTERM'),35000);
const exitCode=await new Promise(resolve=>child.on('close',resolve));
clearTimeout(timer);server.close();fs.rmSync(directory,{recursive:true,force:true});
if(!modelRequests)console.error('FAKE-ONLY diagnostic:',output);
assert(modelRequests>0,'Native CLI never contacted the local model mock');
assert(oauthHeader,'Unexpected OAuth header; values withheld');assert(noApiKey,'API-key header unexpectedly present');
assert(output.includes('PISB_CONTROLLED_CLAUDE_MOCK_ONLY'),'Controlled mock error not observed');
console.log(JSON.stringify({result:'PASS',version:'2.1.317',modelRequests,paths:[...paths],
  oauthBearerHeaderVerified:true,xApiKeyAbsent:true,realInferenceCalls:0,realCredentialData:false,
  network:'disabled',hostMounts:0,controlledMockExitCode:exitCode},null,2));
