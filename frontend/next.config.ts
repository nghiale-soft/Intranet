import type { NextConfig } from "next";

const basePath = process.env.NEXT_PUBLIC_BASE_PATH || "";

const config: NextConfig = {
  basePath: basePath || undefined,
  agentRules: false,
  output: "standalone",
  async rewrites() {
    const backend = process.env.BACKEND_URL ?? "http://127.0.0.1:5500";
    return [{ source: "/api/v1/:path*", destination: `${backend}/api/v1/:path*` }];
  },
};

export default config;
