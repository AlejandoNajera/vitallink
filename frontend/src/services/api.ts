import type { AlertOut, DeviceLatestOut } from "../types/telemetry";

export function getApiBaseUrl(): string {
  const configured = import.meta.env.VITE_API_BASE_URL?.trim();
  return (configured || "http://localhost:8000").replace(/\/+$/, "");
}

export function getDefaultPollIntervalMs(): number {
  const raw = Number(import.meta.env.VITE_POLL_INTERVAL_MS);
  return Number.isFinite(raw) && raw >= 1000 ? raw : 5000;
}

export function getDefaultDeviceId(): string {
  return import.meta.env.VITE_DEFAULT_DEVICE_ID?.trim() || "esp32-vl-001";
}

export async function fetchDeviceLatest(
  deviceId: string,
  signal?: AbortSignal
): Promise<DeviceLatestOut> {
  const baseUrl = getApiBaseUrl();
  const res = await fetch(
    `${baseUrl}/api/v1/devices/${encodeURIComponent(deviceId)}/latest`,
    { signal }
  );
  if (!res.ok) {
    throw new Error(`HTTP ${res.status} al consultar dispositivo ${deviceId}`);
  }
  return (await res.json()) as DeviceLatestOut;
}

export async function fetchAlerts(
  deviceId: string,
  limit = 20,
  signal?: AbortSignal
): Promise<AlertOut[]> {
  const baseUrl = getApiBaseUrl();
  const params = new URLSearchParams({
    device_id: deviceId,
    limit: String(limit),
  });
  const res = await fetch(`${baseUrl}/api/v1/alerts?${params.toString()}`, {
    signal,
  });
  if (!res.ok) {
    throw new Error(`HTTP ${res.status} al consultar alertas`);
  }
  return (await res.json()) as AlertOut[];
}
