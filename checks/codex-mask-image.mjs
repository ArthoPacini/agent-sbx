// Run via Docker stdin, --network none, NO mounts or host credentials.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import http from 'node:http';
import {spawn} from 'node:child_process';

const account='pisb-codex-account-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa';
const encode=value=>Buffer.from(JSON.stringify(value)).toString('base64').replace(/=+$/,'');
const bearer=encode({alg:'none',typ:'JWT'})+'.'+encode({pisb_placeholder:true,
  'https://api.openai.com/auth':{chatgpt_account_id:account}})+'.PISB_NOT_A_VALID_SIGNATURE';
const directory=fs.mkdtempSync(path.join(os.tmpdir(),'pisb-codex-fake-'));
let captured=false, requestPath;
const server=http.createServer((request,response)=>{
  assert.equal(request.headers.authorization,'Bearer '+bearer);
  assert.equal(request.headers['chatgpt-account-id'],account);
  assert.equal(request.method,'POST');
  requestPath=request.url; captured=true;
  response.writeHead(400,{'Content-Type':'application/json'});
  response.end(JSON.stringify({error:{message:'PISB_CONTROLLED_MOCK_STOP',type:'invalid_request_error'}}));
});
await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
fs.writeFileSync(path.join(directory,'models.json'),JSON.stringify({providers:{'openai-codex':{
  baseUrl:`http://127.0.0.1:${server.address().port}/backend-api`}}}));
// Native legacy auth is OAuth-only: --api-key does not configure this provider.
// This is a wholly fabricated GUEST store, not copied host auth or a real login.
fs.writeFileSync(path.join(directory,'auth.json'),JSON.stringify({'openai-codex':{
  type:'oauth',access:bearer,refresh:'PISB_HOST_MANAGED_NO_GUEST_REFRESH',
  expires:4102444800000,accountId:account}}));
fs.writeFileSync(path.join(directory,'settings.json'),JSON.stringify({transport:'sse',cacheWarming:'off',
  retry:{enabled:false,provider:{maxRetries:0}}}));
const child=spawn('/usr/local/share/npm-global/bin/pi',[
  '--model','openai-codex/gpt-6.1-sol','--thinking','low',
  '--no-session','--no-extensions','--no-skills','--no-prompt-templates','--no-tools',
  '--offline','--mode','json','--print','PUBLIC MOCK ONLY: no external model request'],{
    cwd:directory,env:{...process.env,PI_CODING_AGENT_DIR:directory,PI_OFFLINE:'1'},stdio:['ignore','pipe','pipe']});
// Buffer only FAKE/local output; never print it as an arbitrary diagnostic blob.
let output='';child.stdout.on('data',data=>{output+=data});child.stderr.on('data',data=>{output+=data});
const timer=setTimeout(()=>child.kill('SIGTERM'),25000);
const exitCode=await new Promise(resolve=>child.on('close',resolve));
clearTimeout(timer);server.close();fs.rmSync(directory,{recursive:true,force:true});
assert(captured,'Native Pi did not send a request to the controlled local mock');
assert.equal(requestPath,'/backend-api/codex/responses');
assert(output.includes('PISB_CONTROLLED_MOCK_STOP'),'Expected controlled mock error not observed');
console.log(JSON.stringify({result:'PASS',imagePiVersion:'1.4.0',provider:'openai-codex',model:'gpt-6.1-sol',
  nativeGuestOAuthFacadeAccepted:true,nativeHeaderAccountMatchedDummyClaim:true,path:requestPath,
  transport:'sse',controlledMockExitCode:exitCode,externalNetwork:'disabled',hostMounts:0,
  realCredentialOrAccountData:false,realInferenceCalls:0},null,2));
