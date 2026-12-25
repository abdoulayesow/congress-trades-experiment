import { NextResponse } from "next/server";
import { verifyHmac } from "@/lib/hmac";
import { kv, STATE_KEY, STATE_TTL_SECONDS } from "@/lib/kv";
import { CapTraderStateSchema, SCHEMA_VERSION } from "@/lib/state";

const SIGNATURE_HEADER = "x-captrader-signature";
const MAX_BODY_BYTES = 262_144; // 256 KB — well above any realistic state payload (~5–20 KB).

/**
 * Bot push ingest. Validates HMAC signature against PUSH_SECRET, validates schema,
 * writes to KV. The signature is computed over the RAW REQUEST BODY (UTF-8 bytes),
 * matching Python's json.dumps(..., separators=(",", ":"), sort_keys=True).encode().
 */
export async function POST(request: Request): Promise<NextResponse> {
  const secret = process.env.PUSH_SECRET;
  if (!secret) {
    return NextResponse.json({ error: "PUSH_SECRET not configured" }, { status: 500 });
  }

  const signature = request.headers.get(SIGNATURE_HEADER);
  if (!signature) {
    return NextResponse.json({ error: "missing signature" }, { status: 401 });
  }

  // Reject oversize bodies before reading them into memory — protects the
  // serverless function from OOM on a malicious or runaway push.
  const declaredLength = Number(request.headers.get("content-length") ?? "");
  if (Number.isFinite(declaredLength) && declaredLength > MAX_BODY_BYTES) {
    return NextResponse.json({ error: "body too large" }, { status: 413 });
  }

  const rawBody = await request.text();
  // Second guard — Content-Length can be missing or spoofed. Measured in
  // UTF-8 bytes to match MAX_BODY_BYTES semantics (JS string .length is UTF-16).
  if (Buffer.byteLength(rawBody, "utf8") > MAX_BODY_BYTES) {
    return NextResponse.json({ error: "body too large" }, { status: 413 });
  }
  if (!verifyHmac(rawBody, signature, secret)) {
    return NextResponse.json({ error: "invalid signature" }, { status: 401 });
  }

  let parsedJson: unknown;
  try {
    parsedJson = JSON.parse(rawBody);
  } catch {
    return NextResponse.json({ error: "invalid json" }, { status: 400 });
  }

  // Schema-version gate: reject mismatched payloads loudly.
  if (
    typeof parsedJson !== "object" ||
    parsedJson === null ||
    (parsedJson as { schema_version?: unknown }).schema_version !== SCHEMA_VERSION
  ) {
    return NextResponse.json(
      { error: `schema_version mismatch (expected ${SCHEMA_VERSION})` },
      { status: 400 },
    );
  }

  const validated = CapTraderStateSchema.safeParse(parsedJson);
  if (!validated.success) {
    return NextResponse.json(
      { error: "schema validation failed", details: validated.error.flatten() },
      { status: 400 },
    );
  }

  await kv.set(STATE_KEY, validated.data, { ex: STATE_TTL_SECONDS });
  return NextResponse.json({ ok: true });
}
