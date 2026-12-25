import { NextResponse } from "next/server";
import { z } from "zod";
import { appUrl, signMagicToken } from "@/lib/auth";
import { sendMagicLink } from "@/lib/email";
import { kv, rateLimitKey, MAGIC_RATE_LIMIT_SECONDS } from "@/lib/kv";

const BodySchema = z.object({ email: z.string().email() });

function allowlist(): Set<string> {
  return new Set(
    (process.env.ALLOWED_EMAILS ?? "")
      .split(",")
      .map((s) => s.trim().toLowerCase())
      .filter(Boolean),
  );
}

const silentOk = () => NextResponse.json({ ok: true });

/**
 * Magic-link request. Always returns 200 to prevent email enumeration:
 * - invalid body shape → 200, no email sent
 * - non-allowlisted email → 200, no email sent
 * - rate-limited (≤60s since last) → 200, no email sent
 * - allowlisted + within rate limit → 200, magic link emailed
 * - KV or Resend failure → 200, error logged (any non-200 leaks existence)
 */
export async function POST(request: Request): Promise<NextResponse> {
  let parsed: { email: string };
  try {
    parsed = BodySchema.parse(await request.json());
  } catch {
    return silentOk();
  }

  const email = parsed.email.toLowerCase();
  if (!allowlist().has(email)) {
    return silentOk();
  }

  try {
    // Atomic rate-limit: NX-set fails if key exists. 60s window.
    const acquired = await kv.set(rateLimitKey(email), "1", {
      ex: MAGIC_RATE_LIMIT_SECONDS,
      nx: true,
    });
    if (!acquired) {
      return silentOk();
    }

    const token = await signMagicToken(email);
    const url = `${appUrl()}/api/auth/verify?token=${encodeURIComponent(token)}`;
    await sendMagicLink(email, url);
  } catch (err) {
    // Never bubble a 5xx — that would reveal "this email is on the allowlist".
    console.error("magic-link flow failed:", err);
  }

  return silentOk();
}
