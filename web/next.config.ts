import type { NextConfig } from "next";

const ENGINE = process.env.ENGINE_URL ?? "http://127.0.0.1:8200";

const nextConfig: NextConfig = {
  cacheComponents: true,
  partialPrefetching: true,
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
  // the Python engine serves /api/*; the browser only ever talks to this origin
  rewrites: async () => [{ source: "/api/:path*", destination: `${ENGINE}/api/:path*` }],
};

export default nextConfig;
