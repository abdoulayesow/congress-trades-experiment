import { createClient, type RedisClientType } from "redis";

// Vercel-provisioned Redis (TCP). We expose a thin @vercel/kv-shaped API
// (get / set / del with JSON auto-serialization and { ex, nx } options) so the
// rest of the dashboard code stays storage-provider-agnostic.

export const STATE_KEY = "captrader:state";
export const STATE_TTL_SECONDS = 60 * 60 * 24 * 30; // 30 days

export const rateLimitKey = (email: string): string => `rl:magic:${email.toLowerCase()}`;
export const jtiKey = (jti: string): string => `jti:${jti}`;

export const MAGIC_RATE_LIMIT_SECONDS = 60;

let _client: RedisClientType | null = null;
let _connecting: Promise<RedisClientType> | null = null;

async function client(): Promise<RedisClientType> {
  if (_client?.isOpen) return _client;
  if (_connecting) return _connecting;

  const url = process.env.REDIS_URL;
  if (!url) throw new Error("REDIS_URL not set");

  _connecting = (async () => {
    const c = createClient({ url }) as RedisClientType;
    c.on("error", (e) => console.error("redis error:", e));
    await c.connect();
    _client = c;
    return c;
  })();

  try {
    return await _connecting;
  } finally {
    _connecting = null;
  }
}

interface SetOptions {
  ex?: number;
  nx?: boolean;
}

export const kv = {
  async get<T = unknown>(key: string): Promise<T | null> {
    const c = await client();
    const raw = await c.get(key);
    if (raw === null) return null;
    try {
      return JSON.parse(raw) as T;
    } catch {
      return raw as T;
    }
  },

  async set(key: string, value: unknown, opts?: SetOptions): Promise<string | null> {
    const c = await client();
    const serialized = typeof value === "string" ? value : JSON.stringify(value);
    const setOpts: Parameters<typeof c.set>[2] = {};
    // Truthy check would drop ex:0 silently — that yields a permanent key.
    if (opts?.ex !== undefined) setOpts.EX = opts.ex;
    if (opts?.nx) setOpts.NX = true;
    const result = await c.set(key, serialized, setOpts);
    return result;
  },

  async del(key: string): Promise<number> {
    const c = await client();
    return c.del(key);
  },
};
