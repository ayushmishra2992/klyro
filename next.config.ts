import type { NextConfig } from "next";

const isDev = process.env.NODE_ENV !== "production";

/** Origin of the API, if the browser calls it directly (not via the /api proxy). */
function apiOrigin(): string {
  try {
    return new URL(process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000").origin;
  } catch {
    return "";
  }
}

/**
 * Content Security Policy. Next.js inlines small bootstrap scripts and styles,
 * so 'unsafe-inline' is required without nonces; everything else is limited
 * to this origin and the API. Shipped as Report-Only first; set
 * CSP_ENFORCE=true at build time to enforce once no violations are reported.
 */
const csp = [
  "default-src 'self'",
  `script-src 'self' 'unsafe-inline'${isDev ? " 'unsafe-eval'" : ""}`,
  "style-src 'self' 'unsafe-inline'",
  "img-src 'self' data: blob:",
  "font-src 'self' data:",
  `connect-src 'self' ${apiOrigin()}${isDev ? " ws: wss:" : ""}`.trim(),
  "media-src 'self' blob:",
  "object-src 'none'",
  "base-uri 'self'",
  "form-action 'self'",
  "frame-ancestors 'none'",
].join("; ");

const securityHeaders = [
  {
    key: process.env.CSP_ENFORCE === "true" ? "Content-Security-Policy" : "Content-Security-Policy-Report-Only",
    value: csp,
  },
  { key: "X-Content-Type-Options", value: "nosniff" },
  { key: "X-Frame-Options", value: "DENY" },
  { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
  // The interview needs the camera (self-view) and microphone on this origin only.
  { key: "Permissions-Policy", value: "camera=(self), microphone=(self), geolocation=()" },
  { key: "Cross-Origin-Opener-Policy", value: "same-origin" },
  ...(isDev ? [] : [{ key: "Strict-Transport-Security", value: "max-age=31536000; includeSubDomains" }]),
];

/**
 * Same-origin API proxy (decision M8-A). When API_PROXY_TARGET is set
 * (e.g. https://klyro-api.up.railway.app), the browser calls /api/* on this
 * origin and the request is forwarded to the backend, so session cookies are
 * first-party. This MUST stay a plain rewrite: on Vercel, rewrites to an
 * external origin are handled by the CDN, whereas a route handler or
 * proxy.ts would run as a Function with a 4.5 MB request-body limit.
 */
const apiProxyTarget = process.env.API_PROXY_TARGET?.replace(/\/+$/, "");

const nextConfig: NextConfig = {
  poweredByHeader: false,
  // Self-contained server for the Docker image; Vercel builds don't need it.
  output: process.env.NEXT_OUTPUT === "standalone" ? "standalone" : undefined,
  async headers() {
    return [
      { source: "/:path*", headers: securityHeaders },
      // Never cache proxied API responses at the CDN (Vercel caches external
      // rewrites by default for projects created after 6 April 2026).
      { source: "/api/:path*", headers: [{ key: "x-vercel-enable-rewrite-caching", value: "0" }] },
    ];
  },
  async rewrites() {
    return apiProxyTarget ? [{ source: "/api/:path*", destination: `${apiProxyTarget}/api/:path*` }] : [];
  },
};

export default nextConfig;
