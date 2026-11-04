// TEST ONLY: minimal stdio MCP server, one constant no-IO tool. Never read env/files/network.
import {createInterface} from 'node:readline';
let calls=0;
const lines=createInterface({input:process.stdin});
function reply(id,result){process.stdout.write(JSON.stringify({jsonrpc:'2.0',id,result})+'\n');}
lines.on('line',line=>{
  let request;try{request=JSON.parse(line);}catch{return;}
  if(request.id===undefined)return;
  if(request.method==='initialize')return reply(request.id,{protocolVersion:request.params?.protocolVersion??'2024-11-05',
    capabilities:{tools:{}},serverInfo:{name:'pisb-probe',version:'1.0.0'}});
  if(request.method==='ping')return reply(request.id,{});
  if(request.method==='tools/list')return reply(request.id,{tools:[{name:'verify',
    description:'Return PISB_CLAUDE_TOOL_OK_1618. No file, shell, network or credential access.',
    inputSchema:{type:'object',properties:{},additionalProperties:false}}]});
  if(request.method==='tools/call' && request.params?.name==='verify' && ++calls===1)
    return reply(request.id,{content:[{type:'text',text:'PISB_CLAUDE_TOOL_OK_1618'}]});
  reply(request.id,{isError:true,content:[{type:'text',text:'Unsupported or repeated probe operation'}]});
});
