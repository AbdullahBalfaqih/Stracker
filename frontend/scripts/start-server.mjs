import { cp } from "node:fs/promises";
import { fileURLToPath, pathToFileURL } from "node:url";
import path from "node:path";
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
await cp(
  path.join(root, ".next/static"),
  path.join(root, ".next/standalone/.next/static"),
  { recursive: true, force: true },
);
process.env.HOSTNAME = process.env.NEXT_BIND_HOST || "0.0.0.0";
process.env.PORT ||= "3000";
await import(pathToFileURL(path.join(root, ".next/standalone/server.js")).href);
