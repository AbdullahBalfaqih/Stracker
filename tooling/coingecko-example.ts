/** Official SDK + official Solana Kit. Credentials remain server-side. */
import Coingecko from '@coingecko/coingecko-typescript';
import { createSolanaRpc } from '@solana/kit';

export function createClients() {
  const key = process.env.COINGECKO_API_KEY;
  if (!key) throw new Error('Set COINGECKO_API_KEY in .env; never put it in browser code.');
  const demo = process.env.COINGECKO_PLAN === 'demo';
  return {
    coingecko: new Coingecko({ environment: demo ? 'demo' : 'pro',
      ...(demo ? {demoAPIKey:key} : {proAPIKey:key}) }),
    solana: createSolanaRpc(process.env.SOLANA_RPC_URL || 'https://api.mainnet-beta.solana.com'),
  };
}
// Explicit execution makes one ordinary read. No transaction construction or signing.
if (process.argv.includes('--live')) {
  const { coingecko } = createClients();
  const result = await coingecko.simple.price.get({ids:'solana', vs_currencies:'usd'});
  console.log(JSON.stringify(result, null, 2));
} else {
  console.log('Official SDK imports OK. Use --live with your own .env key for a price request.');
}
