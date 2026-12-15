/** Read-only checks; no user data, credentials or project source sent to remote MCPs. */
import {Client} from '@modelcontextprotocol/sdk/client/index.js';
import {StreamableHTTPClientTransport} from '@modelcontextprotocol/sdk/client/streamableHttp.js';
import {writeFile} from 'node:fs/promises';
const checks=[
 {name:'free-price-read',url:'https://mcp.api.coingecko.com/mcp',tool:'execute',arguments:{code:"async function run(client) { return await client.simple.price.get({ids:'solana',vs_currencies:'usd'}); }"}},
 {name:'docs-search',url:'https://docs.coingecko.com/mcp',tool:'search_coingecko_api',arguments:{query:'RWA token metadata endpoint /rwas/{id} tokens Solana'}}
];
const reports=[];
for (const check of checks) {
 const client=new Client({name:'mcp-read-only-smoke-check',version:'1.0.0'});
 try {
  await client.connect(new StreamableHTTPClientTransport(new URL(check.url),{requestInit:{signal:AbortSignal.timeout(30000)}}));
  const result=await client.callTool({name:check.tool,arguments:check.arguments},undefined,{timeout:25000});
  reports.push({name:check.name,checked_at:new Date().toISOString(),success:!result.isError,result});
  console.log(check.name,result.isError?'tool_error':'success');
 } catch(e) {reports.push({name:check.name,success:false,error:e.message.slice(0,500)});console.log(check.name,'failed',e.message.slice(0,150));}
 finally {await client.close().catch(()=>{});}
}
await writeFile('tooling/reports/mcp-read-only-smoke.json',JSON.stringify(reports,null,2)+'\n');
