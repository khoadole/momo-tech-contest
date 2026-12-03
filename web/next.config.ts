import type { NextConfig } from "next";

const ENGINE = process.env.ENGINE_URL ?? "http://127.0.0.1:8200";
// Cloudflare: a static export in out/, served by the Worker in worker.js, which forwards /api/* to the engine
const STATIC_EXPORT = process.env.STATIC_EXPORT === "1";

const nextConfig: NextConfig = {
  // both need a server (partial prerendering): off for the static export, which has none
  cacheComponents: !STATIC_EXPORT,
  partialPrefetching: !STATIC_EXPORT,
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
  // the Python engine serves /api/*; the browser only ever talks to this origin
  ...(STATIC_EXPORT
    ? { output: "export" as const, images: { unoptimized: true } }
    : { rewrites: async () => [{ source: "/api/:path*", destination: `${ENGINE}/api/:path*` }] }),
  // The rewrite proxy drops a response after 30 s by default. A turn that reads Shopee and Lazada live can take longer
  // (real retest 01/12: two answers cut at 30 s, after the progress line only). The engine also sends a progress line
  // every few seconds while it waits.
  experimental: { proxyTimeout: 120_000 },
};

export default nextConfig;
