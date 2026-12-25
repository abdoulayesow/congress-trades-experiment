import { SignJWT, jwtVerify } from "jose";
import type { NextResponse } from "next/server";
import { jtiKey, kv } from "@/lib/kv";
import { SESSION_COOKIE_NAME, sessionSecret, verifySession } from "@/lib/session";

const MAGIC_TOKEN_TTL_SECONDS = 5 * 60;
const SESSION_TTL_SECONDS = 7 * 24 * 60 * 60;

export { SESSION_COOKIE_NAME, verifySession };
export const SESSION_TTL = SESSION_TTL_SECONDS;

export interface MagicTokenPayload {
  email: string;
  jti: string;
}

export function appUrl(): string {
  return process.env.NEXT_PUBLIC_APP_URL ?? "http://localhost:3000";
}

export function setSessionCookie(
  response: NextResponse,
  value: string,
  maxAge: number,
): void {
  response.cookies.set({
    name: SESSION_COOKIE_NAME,
    value,
    httpOnly: true,
    secure: process.env.NODE_ENV === "production",
    sameSite: "lax",
    maxAge,
    path: "/",
  });
}

export async function signMagicToken(email: string): Promise<string> {
  const jti = crypto.randomUUID();
  const token = await new SignJWT({ email })
    .setProtectedHeader({ alg: "HS256" })
    .setSubject(email)
    .setJti(jti)
    .setIssuedAt()
    .setExpirationTime(`${MAGIC_TOKEN_TTL_SECONDS}s`)
    .sign(sessionSecret());
  await kv.set(jtiKey(jti), email, { ex: MAGIC_TOKEN_TTL_SECONDS });
  return token;
}

export async function verifyMagicToken(token: string): Promise<MagicTokenPayload | null> {
  try {
    const { payload } = await jwtVerify(token, sessionSecret());
    if (typeof payload.email !== "string" || typeof payload.jti !== "string") return null;
    return { email: payload.email, jti: payload.jti };
  } catch {
    return null;
  }
}

/** Single-use: delete the JTI key. Returns true iff the JTI existed (i.e. not replayed). */
export async function consumeJti(jti: string): Promise<boolean> {
  return (await kv.del(jtiKey(jti))) === 1;
}

export async function signSession(email: string): Promise<string> {
  return new SignJWT({ email })
    .setProtectedHeader({ alg: "HS256" })
    .setSubject(email)
    .setIssuedAt()
    .setExpirationTime(`${SESSION_TTL_SECONDS}s`)
    .sign(sessionSecret());
}
