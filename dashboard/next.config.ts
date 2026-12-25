import type { NextConfig } from "next";

// Defense-in-depth headers applied to every route. HSTS is added by Vercel.
//   frame-ancestors 'none'  → cannot be embedded in an iframe (clickjacking)
//   Referrer-Policy         → don't leak magic-link tokens via cross-origin
//   X-Content-Type-Options  → no MIME sniffing on /api/state JSON
const SECURITY_HEADERS = [
  { key: "Content-Security-Policy", value: "frame-ancestors 'none'" },
  { key: "Referrer-Policy", value: "no-referrer" },
  { key: "X-Content-Type-Options", value: "nosniff" },
];

const nextConfig: NextConfig = {
  reactStrictMode: true,
  poweredByHeader: false,
  async headers() {
    return [{ source: "/:path*", headers: SECURITY_HEADERS }];
  },
};

export default nextConfig;
