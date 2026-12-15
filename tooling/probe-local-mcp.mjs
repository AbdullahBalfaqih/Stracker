import {Client} from '@modelcontextprotocol/sdk/client/index.js';
import {StdioClientTransport} from '@modelcontextprotocol/sdk/client/stdio.js';
import {resolve} from 'node:path';
import {writeFile} from 'node:fs/promises';
const client=new Client({name:'local-mcp-smoke-check',version:'1.0.0'});
try{
 const transport=new StdioClientTransport({command:process.execPath,
 args:[resolve('node_modules/@coingecko/coingecko-mcp/index.js'),'--transport','stdio','--tools','docs','--docs-dir',resolve('resources/docs')],
 env:{...process.env,COINGECKO_ENVIRONMENT:'pro',COINGECKO_PRO_API_KEY:'local-docs-smoke-not-an-api-key'},stderr:'pipe'});
 await client.connect(transport);
 const listed=await client.listTools({}, {timeout:20000});
 const report={checked_at:new Date().toISOString(),transport:'stdio',requested_mode:'docs_only',notice:'The upstream package still advertises execute despite the docs-only flag; not enabled by default in editor configs',api_credentials_used:false,tools:listed.tools.map(t=>t.name)};
 await writeFile('tooling/reports/local-mcp-smoke.json',JSON.stringify(report,null,2)+'\n');
 console.log(JSON.stringify(report,null,2));
}finally{await client.close().catch(()=>{});}
