import { describe, expect, it } from "vitest";
import { signHmac, verifyHmac } from "@/lib/hmac";

const TEST_SECRET = "test-secret";

// Golden vector — must match tests/test_push_state.py::test_golden_vector_matches_known_hmac.
// Verified: echo -n '{"a":1,"b":2}' | openssl dgst -sha256 -hmac test-secret
const GOLDEN_BODY = '{"a":1,"b":2}';
const GOLDEN_DIGEST =
  "b21e0b5a5b0497b13fd05cb02fc84962ec48c6bfe1c7929f060fbdc860163488";

describe("HMAC parity with Python sender", () => {
  it("signHmac reproduces the Python golden vector", () => {
    expect(signHmac(GOLDEN_BODY, TEST_SECRET)).toBe(GOLDEN_DIGEST);
  });

  it("verifyHmac accepts a correct signature", () => {
    expect(verifyHmac(GOLDEN_BODY, GOLDEN_DIGEST, TEST_SECRET)).toBe(true);
  });

  it("verifyHmac rejects a wrong signature", () => {
    const tampered = GOLDEN_DIGEST.slice(0, -1) + "0";
    expect(verifyHmac(GOLDEN_BODY, tampered, TEST_SECRET)).toBe(false);
  });

  it("verifyHmac rejects a wrong secret", () => {
    expect(verifyHmac(GOLDEN_BODY, GOLDEN_DIGEST, "other-secret")).toBe(false);
  });

  it("verifyHmac rejects a non-hex signature of correct length", () => {
    const garbage = "z".repeat(64);
    expect(verifyHmac(GOLDEN_BODY, garbage, TEST_SECRET)).toBe(false);
  });

  it("verifyHmac rejects a signature of the wrong length", () => {
    expect(verifyHmac(GOLDEN_BODY, "abcd", TEST_SECRET)).toBe(false);
  });
});
