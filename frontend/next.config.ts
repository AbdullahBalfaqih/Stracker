import type { NextConfig } from "next";
import { fileURLToPath } from "node:url";
const backend = (
  process.env.API_INTERNAL_URL || "http://127.0.0.1:8000"
).replace(/\/$/, "");
const config: NextConfig = {
  output: "standalone",
  outputFileTracingRoot: fileURLToPath(new URL(".", import.meta.url)),
  poweredByHeader: false,
  devIndicators: false,
  allowedDevOrigins: ["*.e2b.app", "localhost", "127.0.0.1"],
  async rewrites() {
    return [
      "/v1/:path*",
      "/health/:path*",
      "/docs/:path*",
      "/openapi.json",
    ].map((source) => ({ source, destination: `${backend}${source}` }));
  },
};
export default config;
