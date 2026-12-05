import type { NextConfig } from "next";

// The web app is the only public address. It passes /api and /files on to the backend,
// so phones, the tunnel and the Colab worker all use one URL.
const API = process.env.API_ORIGIN || "http://127.0.0.1:8000";

const nextConfig: NextConfig = {
  cacheComponents: true,
  partialPrefetching: true,
  // phones reach the dev server through the tunnel
  allowedDevOrigins: ["*.trycloudflare.com", "*.ngrok-free.dev", "*.ngrok-free.app", "*.ngrok.app"],
  experimental: {
    // the /api pass-through keeps only the first 10 MB of an upload by default, and a longer one then hangs.
    // A 3D scan from the TrueSize Scan app is up to 100 MB (api/app/scan.py), a photo up to 25 MB.
    proxyClientMaxBodySize: "110mb",
  },
  async rewrites() {
    return [
      { source: "/api/:path*", destination: `${API}/api/:path*` },
      { source: "/files/:path*", destination: `${API}/files/:path*` },
    ];
  },
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
