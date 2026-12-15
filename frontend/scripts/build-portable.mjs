import { build } from "esbuild";
import { readFile, writeFile, mkdir } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import path from "node:path";
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
await build({
  absWorkingDir: root,
  entryPoints: ["src/portable.tsx"],
  bundle: true,
  minify: true,
  outdir: "portable",
  format: "esm",
  target: "es2022",
  jsx: "automatic",
  define: { "process.env.NODE_ENV": '"production"' },
  alias: { "next/navigation": path.join(root, "src/portable-navigation.ts") },
  loader: { ".woff2": "dataurl" },
});
const js = (
  await readFile(path.join(root, "portable/portable.js"), "utf8")
).replaceAll("</script", "<\\/script");
const css = await readFile(path.join(root, "portable/portable.css"), "utf8");
await mkdir(path.join(root, "portable"), { recursive: true });
await writeFile(
  path.join(root, "portable/index.html"),
  `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="#0a080c"><title>Stracker — Portable demo</title><style>${css}</style></head><body><div id="root"></div><script type="module">${js}</script></body></html>`,
);
console.log("Portable demo built separately from the Next.js production app.");
