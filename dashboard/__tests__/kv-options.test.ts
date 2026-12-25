import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

// Mock node-redis at module boundary so kv.set's SET-options translation is
// observable without hitting a real Redis. Bug B1: `if (opts?.ex)` (truthy)
// silently drops ex:0 and yields a permanent key — `!== undefined` fixes it.

type SetOpts = { EX?: number; NX?: true };
const setMock = vi.fn(async (_key: string, _value: string, _opts: SetOpts) => "OK");

vi.mock("redis", () => ({
  createClient: () => ({
    isOpen: true,
    on: () => undefined,
    connect: async () => undefined,
    set: setMock,
    get: vi.fn(),
    del: vi.fn(),
  }),
}));

beforeEach(() => {
  process.env.REDIS_URL = "redis://mocked";
  setMock.mockClear();
  vi.resetModules();
});

afterEach(() => {
  vi.resetModules();
});

describe("kv.set SET-options translation", () => {
  it("passes EX=0 through (would be dropped by a truthy check)", async () => {
    const { kv } = await import("@/lib/kv");
    await kv.set("k", "v", { ex: 0 });
    expect(setMock).toHaveBeenCalledWith("k", "v", { EX: 0 });
  });

  it("omits EX when ex is undefined", async () => {
    const { kv } = await import("@/lib/kv");
    await kv.set("k", "v");
    expect(setMock).toHaveBeenCalledWith("k", "v", {});
  });

  it("passes NX=true alongside EX", async () => {
    const { kv } = await import("@/lib/kv");
    await kv.set("k", "v", { ex: 60, nx: true });
    expect(setMock).toHaveBeenCalledWith("k", "v", { EX: 60, NX: true });
  });
});
