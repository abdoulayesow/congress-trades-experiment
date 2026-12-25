import { NextResponse } from "next/server";
import {
  SESSION_TTL,
  appUrl,
  consumeJti,
  setSessionCookie,
  signSession,
  verifyMagicToken,
} from "@/lib/auth";

function loginRedirect(reason: string): NextResponse {
  return NextResponse.redirect(new URL(`/login?error=${reason}`, appUrl()));
}

/**
 * Verify magic-link token, consume JTI, mint session cookie, redirect to /.
 *
 * Failure modes (all redirect to /login with a reason param, no info leak):
 *  - missing token  → ?error=missing
 *  - bad signature / expired → ?error=invalid
 *  - JTI already consumed (replay) → ?error=replay
 */
export async function GET(request: Request): Promise<NextResponse> {
  const token = new URL(request.url).searchParams.get("token");
  if (!token) return loginRedirect("missing");

  const payload = await verifyMagicToken(token);
  if (!payload) return loginRedirect("invalid");

  const consumed = await consumeJti(payload.jti);
  if (!consumed) return loginRedirect("replay");

  const sessionJwt = await signSession(payload.email);
  const response = NextResponse.redirect(new URL("/", appUrl()));
  setSessionCookie(response, sessionJwt, SESSION_TTL);
  return response;
}
