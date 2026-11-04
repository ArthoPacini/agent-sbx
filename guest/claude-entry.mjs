// GUEST ONLY: validate public OAuth placeholder, pin first-party subscription mode.
import fs from 'node:fs';
import path from 'node:path';
import {spawnSync} from 'node:child_process';
try {
  if(process.platform!=='linux')throw new Error('Guest only');
  const id=process.env.PISB_EXPECTED_CLAUDE_ID;
  if(!id || !/^[a-f0-9]{32}$/.test(id) ||
     process.env.CLAUDE_CODE_OAUTH_TOKEN!=='sk-ant-oat01-pisb-'+id)
    throw new Error('Unknown token environment');
  const sessionDir=process.env.PISB_CLAUDE_SESSION_DIR;
  if(sessionDir){
    const resolved=path.resolve(sessionDir);
    const workspace=path.resolve(process.cwd());
    if(!(resolved===workspace || resolved.startsWith(workspace+path.sep)))
      throw new Error('Session directory must stay inside the shared project');
    fs.mkdirSync(resolved,{recursive:true,mode:0o700});fs.chmodSync(resolved,0o700);
    const config='/home/agent/.claude';
    if(fs.existsSync(config) && fs.lstatSync(config).isSymbolicLink())
      throw new Error('Claude config cannot be a symlink');
    fs.mkdirSync(config,{recursive:true,mode:0o700});
    const link=path.join(config,'projects');
    let current;try{current=fs.lstatSync(link);}catch(error){if(error.code!=='ENOENT')throw error;}
    if(current){
      if(current.isSymbolicLink()){
        if(fs.readlinkSync(link)!==resolved)throw new Error('Unexpected Claude session link');
      }else if(current.isDirectory() && fs.readdirSync(link).length===0){
        fs.rmdirSync(link);fs.symlinkSync(resolved,link,'dir');
      }else throw new Error('Claude session path is not launcher-owned');
    }else fs.symlinkSync(resolved,link,'dir');
  }
  const env={...process.env,CLAUDE_CONFIG_DIR:'/home/agent/.claude',
    DISABLE_UPDATES:'1',DISABLE_AUTOUPDATER:'1',DISABLE_TELEMETRY:'1',DISABLE_ERROR_REPORTING:'1',
    CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC:'1',CLAUDE_CODE_PROVIDER_MANAGED_BY_HOST:'1'};
  for(const key of ['ANTHROPIC_API_KEY','ANTHROPIC_AUTH_TOKEN','ANTHROPIC_OAUTH_TOKEN','ANTHROPIC_PROFILE',
    'ANTHROPIC_BASE_URL','CLAUDE_CODE_USE_BEDROCK','CLAUDE_CODE_USE_VERTEX','CLAUDE_CODE_USE_FOUNDRY',
    'CLAUDE_CODE_SIMPLE','NODE_OPTIONS','NODE_PATH','DEBUG','NODE_DEBUG','NODE_DEBUG_NATIVE'])delete env[key];
  const status=spawnSync('/usr/local/bin/claude',['auth','status'],{env,encoding:'utf8',timeout:20000});
  if(status.status!==0)throw new Error('Auth metadata unavailable');
  const data=JSON.parse(status.stdout.replace(/\x1b\[[0-?]*[ -/]*[@-~]/g,''));
  if(data.authMethod!=='oauth_token' || data.apiProvider!=='firstParty' || !data.loggedIn)
    throw new Error('Subscription route not selected');
  if(process.env.PISB_CLAUDE_SAFE_REPORT)
    fs.writeFileSync(process.env.PISB_CLAUDE_SAFE_REPORT,JSON.stringify({placeholderVerified:true,
      authMethod:'oauth_token',apiProvider:'firstParty',noInheritedApiKey:true},null,2)+'\n',{mode:0o600});
  console.error('PISB_CLAUDE_PLACEHOLDER_VERIFIED');
  const args=process.argv.slice(2);
  // Pin policy before args so a native -- end-of-options cannot turn it into prompt text.
  if(args.some(value=>value==='--settings' || value.startsWith('--settings=')))
    throw new Error('Auth policy is launcher-managed');
  const child=spawnSync('/usr/local/bin/claude',['--settings','{"forceLoginMethod":"claudeai"}',...args],
    {env,stdio:'inherit'});
  process.exitCode=child.status??1;
} catch {
  console.error('Claude subscription guard refused startup; credential/environment/error details withheld.');
  process.exitCode=1;
}
