export interface TelemetryReadingOut {
  id: number;
  device_id: string;
  spo2: number;
  heart_rate: number;
  pressure_hpa: number;
  temperature_c: number;
  humidity_pct: number;
  estimated_altitude_m: number;
  battery_pct: number;
  timestamp: string;
}

export interface DeviceLatestOut {
  device_id: string;
  name: string | null;
  firmware_version: string | null;
  is_active: boolean;
  last_seen_at: string | null;
  latest_reading: TelemetryReadingOut | null;
  open_alerts_count: number;
}

export interface AlertOut {
  id: number;
  device_id: string;
  reading_id: number;
  alert_type: string;
  severity: "WARNING" | "CRITICAL" | string;
  status: "OPEN" | "ACKNOWLEDGED" | "RESOLVED" | string;
  spo2_observed: number;
  spo2_threshold: number;
  estimated_altitude_m: number;
  detection_latency_s: number;
  message: string;
  notification_channel: string;
  notification_status: string;
  notification_sid: string | null;
  triggered_at: string;
}

export type DataMode = "live" | "synthetic";

export type SyntheticScenarioId =
  | "150m_normal"
  | "2500m_normal"
  | "3400m_normal"
  | "4300m_hypoxia";
