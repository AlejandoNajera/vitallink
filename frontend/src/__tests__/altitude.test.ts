import { describe, expect, it } from "vitest";
import { classifySpo2Status, getDynamicThresholds } from "../utils/altitude";

describe("getDynamicThresholds", () => {
  it("matches backend adaptive thresholds across 150m, 2500m, 3400m and 4300m", () => {
    expect(getDynamicThresholds(150)).toMatchObject({
      altitudeBand: "low",
      spo2Warning: 94.0,
      spo2Critical: 90.0,
    });
    expect(getDynamicThresholds(2500)).toMatchObject({
      altitudeBand: "moderate",
      spo2Warning: 90.0,
      spo2Critical: 86.0,
    });
    expect(getDynamicThresholds(3400)).toMatchObject({
      altitudeBand: "high",
      spo2Warning: 86.0,
      spo2Critical: 82.0,
    });
    expect(getDynamicThresholds(4300)).toMatchObject({
      altitudeBand: "very_high",
      spo2Warning: 81.0,
      spo2Critical: 77.0,
    });
  });

  it("classifies normal, warning and critical SpO2 at 4300m without false positives", () => {
    const t4300 = getDynamicThresholds(4300);
    expect(classifySpo2Status(85.0, t4300)).toBe("normal");
    expect(classifySpo2Status(79.5, t4300)).toBe("warning");
    expect(classifySpo2Status(75.5, t4300)).toBe("critical");
  });
});
