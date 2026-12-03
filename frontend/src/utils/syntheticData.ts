import type {
  AlertOut,
  DeviceLatestOut,
  SyntheticScenarioId,
  TelemetryReadingOut,
} from "../types/telemetry";

export interface SyntheticDataset {
  id: SyntheticScenarioId;
  label: string;
  device: DeviceLatestOut;
  history: TelemetryReadingOut[];
  alerts: AlertOut[];
}

const BASE_ISO = "2026-12-02T17:30:00Z";

function shiftSeconds(iso: string, deltaSeconds: number): string {
  return new Date(new Date(iso).getTime() + deltaSeconds * 1000).toISOString();
}

function buildSeries(
  deviceId: string,
  pressureHpa: number,
  altitudeM: number,
  tempC: number,
  humidityPct: number,
  batteryPct: number,
  spo2Values: number[],
  hrValues: number[]
): TelemetryReadingOut[] {
  return spo2Values.map((spo2, idx) => ({
    id: 100 + idx,
    device_id: deviceId,
    spo2,
    heart_rate: hrValues[idx] ?? 80,
    pressure_hpa: pressureHpa,
    temperature_c: tempC,
    humidity_pct: humidityPct,
    estimated_altitude_m: altitudeM,
    battery_pct: Math.max(0, Number((batteryPct - idx * 0.2).toFixed(1))),
    timestamp: shiftSeconds(BASE_ISO, idx * 15),
  }));
}

export const SYNTHETIC_SCENARIOS: Record<SyntheticScenarioId, SyntheticDataset> = {
  "150m_normal": (() => {
    const history = buildSeries(
      "esp32-vl-001",
      995.0,
      152.0,
      23.4,
      68.0,
      92.0,
      [98.0, 97.8, 98.1, 97.6, 97.9, 98.2],
      [72, 74, 73, 75, 74, 72]
    );
    const latest = history[history.length - 1];
    return {
      id: "150m_normal",
      label: "150 m — Aclimatación normal",
      history,
      alerts: [],
      device: {
        device_id: "esp32-vl-001",
        name: "Nodo Prueba 150m",
        firmware_version: "0.1.0",
        is_active: true,
        last_seen_at: latest.timestamp,
        latest_reading: latest,
        open_alerts_count: 0,
      },
    };
  })(),

  "2500m_normal": (() => {
    const history = buildSeries(
      "esp32-vl-2500m",
      747.0,
      2501.0,
      16.2,
      54.0,
      89.0,
      [94.2, 93.8, 93.5, 94.0, 93.7, 93.9],
      [79, 81, 80, 82, 80, 79]
    );
    const latest = history[history.length - 1];
    return {
      id: "2500m_normal",
      label: "2500 m — Aclimatación normal",
      history,
      alerts: [],
      device: {
        device_id: "esp32-vl-2500m",
        name: "Nodo Prueba 2500m",
        firmware_version: "0.1.0",
        is_active: true,
        last_seen_at: latest.timestamp,
        latest_reading: latest,
        open_alerts_count: 0,
      },
    };
  })(),

  "3400m_normal": (() => {
    const history = buildSeries(
      "esp32-vl-3400m",
      666.0,
      3402.0,
      11.8,
      49.0,
      88.0,
      [91.0, 90.6, 90.2, 90.8, 90.4, 90.5],
      [81, 83, 82, 84, 82, 82]
    );
    const latest = history[history.length - 1];
    return {
      id: "3400m_normal",
      label: "3400 m — Aclimatación normal",
      history,
      alerts: [],
      device: {
        device_id: "esp32-vl-3400m",
        name: "Nodo Prueba 3400m",
        firmware_version: "0.1.0",
        is_active: true,
        last_seen_at: latest.timestamp,
        latest_reading: latest,
        open_alerts_count: 0,
      },
    };
  })(),

  "4300m_hypoxia": (() => {
    const history = buildSeries(
      "esp32-vl-4300m",
      593.0,
      4302.0,
      5.4,
      44.0,
      79.0,
      [85.2, 84.5, 80.1, 78.2, 76.4, 75.5],
      [83, 84, 85, 86, 86, 85]
    );
    const latest = history[history.length - 1];
    const criticalAlert: AlertOut = {
      id: 901,
      device_id: "esp32-vl-4300m",
      reading_id: latest.id,
      alert_type: "SILENT_HYPOXIA",
      severity: "CRITICAL",
      status: "OPEN",
      spo2_observed: 75.5,
      spo2_threshold: 77.0,
      estimated_altitude_m: 4302.0,
      detection_latency_s: 30.0,
      message:
        "[VitalLink CRITICAL] Posible hipoxia silenciosa en esp32-vl-4300m: SpO2=75.5% (< 77.0%), FC=85 bpm, altitud=4302 m (BMP280=593.0 hPa), latencia=30.0s.",
      notification_channel: "twilio_whatsapp_mock",
      notification_status: "MOCKED",
      notification_sid: "MOCK_SM_SYNTHETIC01",
      triggered_at: latest.timestamp,
    };
    return {
      id: "4300m_hypoxia",
      label: "4300 m — Hipoxia silenciosa crítica",
      history,
      alerts: [criticalAlert],
      device: {
        device_id: "esp32-vl-4300m",
        name: "Nodo Prueba 4300m",
        firmware_version: "0.1.0",
        is_active: true,
        last_seen_at: latest.timestamp,
        latest_reading: latest,
        open_alerts_count: 1,
      },
    };
  })(),
};
