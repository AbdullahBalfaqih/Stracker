import { Client } from '@modelcontextprotocol/sdk/client/index.js';
import { StreamableHTTPClientTransport } from '@modelcontextprotocol/sdk/client/streamableHttp.js';
import { mkdir, writeFile } from 'node:fs/promises';

const servers = {
  'coingecko-free': 'https://mcp.api.coingecko.com/mcp',
  'coingecko-docs': 'https://docs.coingecko.com/mcp',
  'solana-mcp': 'https://mcp.solana.com/mcp',
  'coingecko-pro': 'https://mcp.pro-api.coingecko.com/mcp',
};
async function probe(name, url) {
  const client = new Client({name: 'mcp-connectivity-check', version: '1.0.0'});
  try {
    const transport = new StreamableHTTPClientTransport(new URL(url), {
      requestInit: { signal: AbortSignal.timeout(25000) }
    });
    await client.connect(transport);
    const tools = [];
    let cursor;
    do {
      const result = await client.listTools(cursor ? {cursor} : {}, {timeout: 15000});
      tools.push(...result.tools);
      cursor = result.nextCursor;
    } while (cursor && tools.length < 500);
    return { name, url, status: 'connected', tool_count: tools.length, tools };
  } catch (error) {
    return { name, url, status: /401|unauthoriz|authentic|invalid_token|access token/i.test(error.message) ? 'authentication_required' : 'unreachable', error: error.message.slice(0,600) };
  } finally {
    await client.close().catch(()=>{});
  }
}
await mkdir('tooling/reports', {recursive:true});
const results = await Promise.all(Object.entries(servers).map(([n,u])=>probe(n,u)));
await writeFile('tooling/reports/mcp-connectivity.json', JSON.stringify({checked_at:new Date().toISOString(), results}, null, 2)+'\n');
for (const r of results) console.log(r.name, r.status, r.tool_count ?? '', r.error ?? '');
