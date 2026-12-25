import { beforeEach, describe, expect, it, vi } from "vitest";

// B6: oversize-body guard on /api/state. The endpoint already gates on HMAC
// before reading bytes, but a 256 KB cap protects the serverless function
// from OOM on a malicious push that ships a multi-MB body.

vi.mock("@/lib/kv", async () => {
  const actual = await vi.importActual<typeof import("@/lib/kv")>("@/lib/kv");
  return {
    ...actual,
    kv: { get: vi.fn(), set: vi.fn(), del: vi.fn() },
  };
});

beforeEach(() => {
  process.env.PUSH_SECRET = "unit-test-secret";
});

async function postWithLength(length: number): Promise<Response> {
  const { POST } = await import("@/app/api/state/route");
  return POST(
    new Request("http://t/api/state", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "Content-Length": String(length),
        "x-captrader-signature": "deadbeef".repeat(8),
      },
      body: "x".repeat(Math.min(length, 1024)),
    }),
  );
}

describe("/api/state body size guard", () => {
  it("rejects bodies with declared Content-Length over 256 KB", async () => {
    const res = await postWithLength(300_000);
    expect(res.status).toBe(413);
  });

  it("does not reject realistic payload sizes (~5 KB)", async () => {
    // Reasonable size — should pass the length gate (will then fail HMAC, 401).
    const res = await postWithLength(5_000);
    expect(res.status).not.toBe(413);
  });
});
