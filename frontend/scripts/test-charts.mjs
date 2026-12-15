import { build } from "esbuild";
const test = `
import assert from 'node:assert/strict';
import {demoAssets,fixtureHistory,fixtureCandles} from './src/data';
import {premiumGeometry,monotonePath} from './src/chart-geometry';
const paths=new Set();
for(const asset of demoAssets){
  if(!asset.latest.eligible){assert.equal(fixtureHistory(asset,'24H').length,0);continue;}
  for(const range of ['1H','24H','7D','30D']){
    const history=fixtureHistory(asset,range), candles=fixtureCandles(asset,range);
    assert.equal(history.length,240);assert.equal(candles.length,40);
    assert.equal(history.at(-1).value,Number(asset.latest.premium_pct));
    assert.equal(candles.at(-1).close,history.at(-1).value);
    assert.deepEqual(history,fixtureHistory(asset,range));
    candles.forEach((c,i)=>{
      const values=history.slice(i*6,i*6+6).map(p=>p.value);
      assert.equal(c.high,Math.max(c.open,...values));assert.equal(c.low,Math.min(c.open,...values));
    });
    const g=premiumGeometry(history,220);assert.ok(g);
    assert.ok(!/NaN|Infinity/.test(g.line));
    assert.ok(g.xy.every(([x,y])=>x>=g.left&&x<=g.right&&y>=g.top&&y<=g.bottom));
    paths.add(g.line);
  }
}
assert.equal(paths.size,16,'Every asset/range must have its own observation geometry');
assert.equal(premiumGeometry([],220),null);
assert.equal(premiumGeometry([{time:1,value:0}],220),null);
const flat=premiumGeometry([{time:1,value:1},{time:2,value:1}],220);assert.ok(!/NaN/.test(flat.line));
assert.equal(monotonePath([]),'');
console.log('Chart math passed: 16 distinct series, consistent OHLC/endpoints, bounded geometry, empty/flat series');
`;
const result = await build({
  stdin: { contents: test, resolveDir: process.cwd(), loader: "ts" },
  bundle: true,
  platform: "node",
  format: "esm",
  write: false,
});
await import(
  "data:text/javascript;base64," +
    Buffer.from(result.outputFiles[0].text).toString("base64")
);
