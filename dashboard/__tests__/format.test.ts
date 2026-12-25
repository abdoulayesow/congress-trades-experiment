import { describe, expect, it } from "vitest";
import {
  formatCurrency,
  formatRelative,
  formatSignedCurrency,
  pickSparklineChar,
  renderSparkline,
} from "@/lib/format";

describe("formatRelative", () => {
  const now = Date.parse("2026-06-05T18:00:00Z");

  it("returns seconds for very recent", () => {
    expect(formatRelative("2026-06-05T17:59:55Z", now)).toBe("5s ago");
  });

  it("returns minutes for within an hour", () => {
    expect(formatRelative("2026-06-05T17:30:00Z", now)).toBe("30m ago");
  });

  it("returns hours for within a day", () => {
    expect(formatRelative("2026-06-05T08:00:00Z", now)).toBe("10h ago");
  });

  it("returns days for within a week", () => {
    expect(formatRelative("2026-06-02T18:00:00Z", now)).toBe("3d ago");
  });

  it("handles null gracefully", () => {
    expect(formatRelative(null)).toBe("—");
  });
});

describe("formatCurrency / formatSignedCurrency", () => {
  it("formats as USD", () => {
    expect(formatCurrency(117_340.85)).toBe("$117,340.85");
  });

  it("adds explicit + sign for positive", () => {
    expect(formatSignedCurrency(2_107)).toBe("+$2,107.00");
  });

  it("adds explicit - sign for negative", () => {
    expect(formatSignedCurrency(-50.5)).toBe("-$50.50");
  });
});

describe("pickSparklineChar / renderSparkline", () => {
  it("picks lowest block for min value", () => {
    expect(pickSparklineChar(0, 0, 10)).toBe("▁");
  });

  it("picks highest block for max value", () => {
    expect(pickSparklineChar(10, 0, 10)).toBe("█");
  });

  it("returns mid block when min === max (flat curve)", () => {
    expect(pickSparklineChar(5, 5, 5)).toBe("▄");
  });

  it("renderSparkline produces one char per value", () => {
    const sparkline = renderSparkline([1, 2, 3, 4, 5]);
    expect(sparkline).toHaveLength(5);
  });

  it("renderSparkline empty input returns empty string", () => {
    expect(renderSparkline([])).toBe("");
  });
});
