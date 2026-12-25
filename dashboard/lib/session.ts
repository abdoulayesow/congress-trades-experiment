import { jwtVerify } from "jose";

// Edge-runtime safe: jose works in Edge; no kv / node-redis imports here.
// Middleware imports SESSION_COOKIE_NAME + verifySession from this module so
// the Edge bundle never pulls in node-redis (TCP, Node-only).

export const SESSION_COOKIE_NAME = "captrader_session";

export interface SessionPayload {
  email: string;
}

let _secretBytes: Uint8Array | null = null;
export function sessionSecret(): Uint8Array {
  if (_secretBytes) return _secretBytes;
  const s = process.env.JWT_SECRET;
  if (!s) throw new Error("JWT_SECRET not set");
  return (_secretBytes = new TextEncoder().encode(s));
}

export async function verifySession(token: string): Promise<SessionPayload | null> {
  try {
    const { payload } = await jwtVerify(token, sessionSecret());
    if (typeof payload.email !== "string") return null;
    return { email: payload.email };
  } catch {
    return null;
  }
}
