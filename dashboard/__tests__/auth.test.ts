import { beforeAll, describe, expect, it, vi } from "vitest";

// Inline KV mock — we don't exercise the real Redis client here; we exercise
// sign/verify with the JTI side-effect mocked through the lib/kv adapter.
vi.mock("@/lib/kv", async () => {
  const actual = await vi.importActual<typeof import("@/lib/kv")>("@/lib/kv");
  const store = new Map<string, string>();
  return {
    ...actual,
    kv: {
      get: vi.fn(async (key: string) => store.get(key) ?? null),
      set: vi.fn(async (key: string, value: string) => {
        store.set(key, value);
        return "OK";
      }),
      del: vi.fn(async (key: string) => (store.delete(key) ? 1 : 0)),
    },
  };
});

let auth: typeof import("@/lib/auth");

beforeAll(async () => {
  process.env.JWT_SECRET = "unit-test-secret";
  auth = await import("@/lib/auth");
});

describe("magic token", () => {
  it("round-trips email + jti and verifies on first use", async () => {
    const token = await auth.signMagicToken("op@example.com");
    const payload = await auth.verifyMagicToken(token);
    expect(payload?.email).toBe("op@example.com");
    expect(payload?.jti).toMatch(/[a-f0-9-]{36}/);
  });

  it("rejects a tampered token", async () => {
    const token = await auth.signMagicToken("op@example.com");
    const tampered = token.slice(0, -2) + "AA";
    expect(await auth.verifyMagicToken(tampered)).toBeNull();
  });

  it("consumeJti returns true the first time, false on replay", async () => {
    const token = await auth.signMagicToken("op@example.com");
    const payload = await auth.verifyMagicToken(token);
    expect(await auth.consumeJti(payload!.jti)).toBe(true);
    expect(await auth.consumeJti(payload!.jti)).toBe(false);
  });
});

describe("session token", () => {
  it("round-trips email", async () => {
    const session = await auth.signSession("op@example.com");
    const verified = await auth.verifySession(session);
    expect(verified?.email).toBe("op@example.com");
  });

  it("rejects a tampered session token", async () => {
    const session = await auth.signSession("op@example.com");
    const tampered = session.slice(0, -2) + "AA";
    expect(await auth.verifySession(tampered)).toBeNull();
  });
});
