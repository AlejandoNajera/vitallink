export interface AltitudeThresholds {
  altitudeBand: "low" | "moderate" | "high" | "very_high";
  label: string;
  spo2Warning: number;
  spo2Critical: number;
}

/**
 * Umbrales dinámicos de SpO2 por altitud — alineados 1:1 con
 * backend/app/services/altitude_algorithm.py.
 */
export function getDynamicThresholds(altitudeM: number): AltitudeThresholds {
  if (altitudeM < 1500) {
    return {
      altitudeBand: "low",
      label: "Baja (< 1500 m)",
      spo2Warning: 94.0,
      spo2Critical: 90.0,
    };
  }
  if (altitudeM < 3000) {
    return {
      altitudeBand: "moderate",
      label: "Moderada (1500–2999 m)",
      spo2Warning: 90.0,
      spo2Critical: 86.0,
    };
  }
  if (altitudeM < 3900) {
    return {
      altitudeBand: "high",
      label: "Alta (3000–3899 m)",
      spo2Warning: 86.0,
      spo2Critical: 82.0,
    };
  }
  return {
    altitudeBand: "very_high",
    label: "Muy Alta (≥ 3900 m)",
    spo2Warning: 81.0,
    spo2Critical: 77.0,
  };
}

export function classifySpo2Status(
  spo2: number,
  thresholds: AltitudeThresholds
): "normal" | "warning" | "critical" {
  if (spo2 < thresholds.spo2Critical) {
    return "critical";
  }
  if (spo2 < thresholds.spo2Warning) {
    return "warning";
  }
  return "normal";
}
