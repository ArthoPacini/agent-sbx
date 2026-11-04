// GUEST ONLY. Fabricated credential facade; never load or copy host auth.
import fs from 'node:fs';
import path from 'node:path';
import {pathToFileURL} from 'node:url';

export function maskedPair(account) {
  if (typeof account !== 'string' || !/^pisb-codex-account-[a-f0-9]{32}$/.test(account))
    throw new Error('Codex account placeholder invalid; value withheld');
  const encode=value=>Buffer.from(JSON.stringify(value)).toString('base64').replace(/=+$/,'');
  const bearer=encode({alg:'none',typ:'JWT'})+'.'+encode({pisb_placeholder:true,
    'https://api.openai.com/auth':{chatgpt_account_id:account}})+'.PISB_NOT_A_VALID_SIGNATURE';
  return {bearer,account};
}

export function bootstrap(env, agentDir, required=false) {
  const bearer=env.PISB_CODEX_BEARER, account=env.PISB_CODEX_ACCOUNT;
  if ((!bearer || !account) && !required) return false;
  const expected=maskedPair(account);
  if (bearer!==expected.bearer || (env.PISB_EXPECTED_CODEX_ID &&
      account!=='pisb-codex-account-'+env.PISB_EXPECTED_CODEX_ID))
    throw new Error('Codex placeholder pair mismatch; values withheld');
  fs.mkdirSync(agentDir,{recursive:true,mode:0o700});
  const auth=path.join(agentDir,'auth.json');
  if (fs.existsSync(auth) && fs.lstatSync(auth).isSymbolicLink())
    throw new Error('Guest auth facade cannot follow a symlink');
  const records=fs.existsSync(auth)?JSON.parse(fs.readFileSync(auth,'utf8')):{};
  records['openai-codex']={type:'oauth',access:expected.bearer,accountId:expected.account,
    refresh:'PISB_HOST_MANAGED_NO_GUEST_REFRESH',expires:4102444800000};
  fs.writeFileSync(auth,JSON.stringify(records,null,2)+'\n',{mode:0o600});
  fs.chmodSync(auth,0o600);
  return true;
}

if (process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href) {
  try {
    if (process.platform!=='linux') throw new Error('Guest bootstrap is Linux-only');
    const verified=bootstrap(process.env,'/home/agent/.pi/agent',process.env.PISB_CODEX_REQUIRED==='1');
    if (verified) console.error('PISB_CODEX_MASK_VERIFIED');
  } catch {
    console.error('Codex guest facade refused: missing/mismatched non-secret placeholders; no values shown.');
    process.exitCode=1;
  }
}
