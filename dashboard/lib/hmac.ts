import { createHmac, timingSafeEqual } from "node:crypto";

// Must agree byte-for-byte with scripts/push_state.py::canonicalize +
// sign_payload (HMAC-SHA256 hex over canonical JSON).
//
// Canonical JSON: keys sorted, no whitespace between separators.
//     Python:    json.dumps(state, separators=(",", ":"), sort_keys=True).encode("utf-8")

const HEX_LENGTH = 64;

export function verifyHmac(rawBody: string, signature: string, secret: string): boolean {
  if (signature.length !== HEX_LENGTH) return false;
  const expected = createHmac("sha256", secret).update(rawBody, "utf8").digest("hex");
  const a = Buffer.from(expected, "utf8");
  const b = Buffer.from(signature, "utf8");
  if (a.length !== b.length) return false;
  return timingSafeEqual(a, b);
}

export function signHmac(rawBody: string, secret: string): string {
  return createHmac("sha256", secret).update(rawBody, "utf8").digest("hex");
}
