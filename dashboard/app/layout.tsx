import type { Metadata, Viewport } from "next";
import { Inter, Playfair_Display } from "next/font/google";
import { cookies } from "next/headers";
import { SESSION_COOKIE_NAME, verifySession } from "@/lib/session";
import { readState } from "@/lib/state";
import { Providers } from "./providers";
import { TopPanel } from "@/components/TopPanel";
import "./globals.css";

const inter = Inter({
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
  variable: "--font-sans",
  display: "swap",
});

const playfair = Playfair_Display({
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
  variable: "--font-display",
  display: "swap",
});

// Layout reads KV to set data-mode at the html level — must run at request time.
export const dynamic = "force-dynamic";

export const metadata: Metadata = {
  title: "CapTrader",
  description: "Read-only mirror of the CapTrader trading bot.",
  manifest: "/manifest.json",
};

export const viewport: Viewport = {
  themeColor: [
    { media: "(prefers-color-scheme: light)", color: "#fbf7eb" },
    { media: "(prefers-color-scheme: dark)", color: "#030712" },
  ],
  width: "device-width",
  initialScale: 1,
};

export default async function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  const state = await readState().catch(() => null);
  const mode = state?.mode ?? "paper";
  const sessionToken = (await cookies()).get(SESSION_COOKIE_NAME)?.value;
  const isAuthenticated = sessionToken
    ? (await verifySession(sessionToken)) !== null
    : false;

  return (
    <html
      lang="en"
      data-mode={mode}
      suppressHydrationWarning
      className={`${inter.variable} ${playfair.variable}`}
    >
      <body className="font-sans antialiased">
        <Providers>
          <TopPanel mode={mode} isAuthenticated={isAuthenticated} />
          <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6 lg:px-8">{children}</main>
        </Providers>
      </body>
    </html>
  );
}
