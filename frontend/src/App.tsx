import { useCallback, useEffect, useState } from "react";
import { AlertsPanel } from "./components/AlertsPanel";
import { CriticalAlertBanner } from "./components/CriticalAlertBanner";
import { HeaderBar } from "./components/HeaderBar";
import { MetricCardsGrid } from "./components/MetricCardsGrid";
import { VitalsTrendChart } from "./components/VitalsTrendChart";
import {
  fetchAlerts,
  fetchDeviceLatest,
  getDefaultDeviceId,
  getDefaultPollIntervalMs,
} from "./services/api";
import type {
  AlertOut,
  DataMode,
  DeviceLatestOut,
  SyntheticScenarioId,
  TelemetryReadingOut,
} from "./types/telemetry";
import { SYNTHETIC_SCENARIOS } from "./utils/syntheticData";

const TEST_DEVICES = [
  "esp32-vl-001",
  "esp32-vl-2500m",
  "esp32-vl-3400m",
  "esp32-vl-4300m",
];

const MAX_HISTORY_POINTS = 24;

export default function App() {
  const defaultDevice = getDefaultDeviceId();
  const availableDevices = TEST_DEVICES.includes(defaultDevice)
    ? TEST_DEVICES
    : [defaultDevice, ...TEST_DEVICES];

  const [mode, setMode] = useState<DataMode>("live");
  const [deviceId, setDeviceId] = useState<string>(defaultDevice);
  const [pollIntervalMs, setPollIntervalMs] = useState<number>(
    getDefaultPollIntervalMs()
  );
  const [syntheticScenario, setSyntheticScenario] =
    useState<SyntheticScenarioId>("3400m_normal");

  const [liveDevice, setLiveDevice] = useState<DeviceLatestOut | null>(null);
  const [liveHistory, setLiveHistory] = useState<TelemetryReadingOut[]>([]);
  const [liveAlerts, setLiveAlerts] = useState<AlertOut[]>([]);
  const [liveConnected, setLiveConnected] = useState<boolean>(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const loadLiveTelemetry = useCallback(
    async (signal?: AbortSignal) => {
      try {
        const [latestData, alertsData] = await Promise.all([
          fetchDeviceLatest(deviceId, signal),
          fetchAlerts(deviceId, 20, signal),
        ]);
        setLiveDevice(latestData);
        setLiveAlerts(alertsData);
        setLiveConnected(true);
        setErrorMessage(null);

        if (latestData.latest_reading) {
          const reading = latestData.latest_reading;
          setLiveHistory((prev) => {
            if (prev.length > 0 && prev[prev.length - 1].id === reading.id) {
              return prev;
            }
            return [...prev, reading].slice(-MAX_HISTORY_POINTS);
          });
        }
      } catch (err) {
        if ((err as Error).name === "AbortError") {
          return;
        }
        setLiveConnected(false);
        setErrorMessage(
          `No se pudo conectar al backend para ${deviceId}. Puedes cambiar al modo Sintético para probar sin hardware.`
        );
      }
    },
    [deviceId]
  );

  useEffect(() => {
    if (mode !== "live") {
      return;
    }
    setLiveHistory([]);
    const controller = new AbortController();
    void loadLiveTelemetry(controller.signal);

    const timer = window.setInterval(() => {
      void loadLiveTelemetry();
    }, pollIntervalMs);

    return () => {
      controller.abort();
      window.clearInterval(timer);
    };
  }, [mode, deviceId, pollIntervalMs, loadLiveTelemetry]);

  const activeSynthetic = SYNTHETIC_SCENARIOS[syntheticScenario];
  const activeReading =
    mode === "live"
      ? liveDevice?.latest_reading ?? null
      : activeSynthetic.device.latest_reading;
  const activeHistory =
    mode === "live" ? liveHistory : activeSynthetic.history;
  const activeAlerts = mode === "live" ? liveAlerts : activeSynthetic.alerts;

  const criticalOpenAlert =
    activeAlerts.find(
      (alert) => alert.severity === "CRITICAL" && alert.status === "OPEN"
    ) ?? null;

  return (
    <main className="app-shell">
      <HeaderBar
        deviceId={deviceId}
        availableDevices={availableDevices}
        mode={mode}
        pollIntervalMs={pollIntervalMs}
        syntheticScenario={syntheticScenario}
        isConnected={mode === "synthetic" || liveConnected}
        onDeviceChange={setDeviceId}
        onModeChange={setMode}
        onPollIntervalChange={setPollIntervalMs}
        onScenarioChange={setSyntheticScenario}
      />

      {mode === "live" && errorMessage && (
        <div className="error-notice" role="status">
          {errorMessage}
        </div>
      )}

      <CriticalAlertBanner alert={criticalOpenAlert} />

      <MetricCardsGrid reading={activeReading} />

      <div className="content-grid">
        <VitalsTrendChart history={activeHistory} />
        <AlertsPanel alerts={activeAlerts} />
      </div>
    </main>
  );
}
