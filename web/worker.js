// Cloudflare Worker: serves the static export (out/) and forwards /api/* to the Python engine at ENGINE_URL
// (a Worker variable set in the dashboard, e.g. https://api.example.com). Streaming replies pass through as they come.
export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname.startsWith("/api/")) {
      if (!env.ENGINE_URL) return new Response("ENGINE_URL is not set on this Worker", { status: 503 });
      const target = new URL(url.pathname + url.search, env.ENGINE_URL);
      return fetch(new Request(target, request));
    }
    return env.ASSETS.fetch(request);
  },
};
