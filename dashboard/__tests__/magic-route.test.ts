import { beforeEach, describe, expect, it, vi } from "vitest";

// B2: a Redis or Resend failure inside /api/auth/magic must NOT bubble as 500
// — that would leak which emails are on the allowlist via response timing /
// status. The route should always return 200 (silentOk).

const setMock = vi.fn(async () => "OK");
const sendMock = vi.fn(async () => undefined);

vi.mock("@/lib/kv", async () => {
  const actual = await vi.importActual<typeof import("@/lib/kv")>("@/lib/kv");
  return {
    ...actual,
    kv: {
      get: vi.fn(),
      set: setMock,
      del: vi.fn(),
    },
  };
});

vi.mock("@/lib/email", () => ({
  sendMagicLink: sendMock,
}));

beforeEach(() => {
  process.env.JWT_SECRET = "unit-test-secret";
  process.env.ALLOWED_EMAILS = "op@example.com";
  process.env.NEXT_PUBLIC_APP_URL = "https://example.test";
  setMock.mockReset();
  setMock.mockResolvedValue("OK");
  sendMock.mockReset();
  sendMock.mockResolvedValue(undefined);
});

async function postEmail(email: string): Promise<Response> {
  const { POST } = await import("@/app/api/auth/magic/route");
  return POST(
    new Request("http://t/api/auth/magic", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email }),
    }),
  );
}

describe("/api/auth/magic anti-enumeration", () => {
  it("returns 200 when KV throws (no 5xx leak)", async () => {
    setMock.mockRejectedValueOnce(new Error("redis down"));
    const res = await postEmail("op@example.com");
    expect(res.status).toBe(200);
  });

  it("returns 200 when Resend send throws", async () => {
    sendMock.mockRejectedValueOnce(new Error("resend down"));
    const res = await postEmail("op@example.com");
    expect(res.status).toBe(200);
  });

  it("returns 200 for non-allowlisted email without calling Resend", async () => {
    const res = await postEmail("stranger@example.com");
    expect(res.status).toBe(200);
    expect(sendMock).not.toHaveBeenCalled();
  });
});
