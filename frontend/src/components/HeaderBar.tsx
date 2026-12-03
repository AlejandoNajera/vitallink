import type { DataMode, SyntheticScenarioId } from "../types/telemetry";
import { SYNTHETIC_SCENARIOS } from "../utils/syntheticData";

interface HeaderBarProps {
  deviceId: string;
  availableDevices: string[];
  mode: DataMode;
  pollIntervalMs: number;
  syntheticScenario: SyntheticScenarioId;
  isConnected: boolean;
  onDeviceChange: (deviceId: string) => void;
  onModeChange: (mode: DataMode) => void;
  onPollIntervalChange: (ms: number) => void;
  onScenarioChange: (scenario: SyntheticScenarioId) => void;
}

export function HeaderBar({
  deviceId,
  availableDevices,
  mode,
  pollIntervalMs,
  syntheticScenario,
  isConnected,
  onDeviceChange,
  onModeChange,
  onPollIntervalChange,
  onScenarioChange,
}: HeaderBarProps) {
  return (
    <header className="header-bar">
      <div className="brand-group">
        <h1 className="brand-title">
          <span
            className={`status-dot ${isConnected ? "" : "offline"}`}
            aria-hidden="true"
          />
          VitalLink Monitor Clínico
        </h1>
        <p className="brand-subtitle">
          Telemetría biométrica en altura (ESP32-WROOM · MAX30102 · AHT20+BMP280)
        </p>
      </div>

      <div className="controls-group">
        <div className="control-field">
          <span>Fuente de datos</span>
          <div className="mode-toggle" role="group" aria-label="Modo de telemetría">
            <button
              type="button"
              className={mode === "live" ? "active" : ""}
              onClick={() => onModeChange("live")}
            >
              En vivo
            </button>
            <button
              type="button"
              className={mode === "synthetic" ? "active" : ""}
              onClick={() => onModeChange("synthetic")}
            >
              Sintético
            </button>
          </div>
        </div>

        {mode === "live" ? (
          <>
            <label className="control-field">
              <span>Dispositivo</span>
              <select
                aria-label="Selector de dispositivo"
                value={deviceId}
                onChange={(e) => onDeviceChange(e.target.value)}
              >
                {availableDevices.map((id) => (
                  <option key={id} value={id}>
                    {id}
                  </option>
                ))}
              </select>
            </label>

            <label className="control-field">
              <span>Polling</span>
              <select
                aria-label="Intervalo de actualización"
                value={pollIntervalMs}
                onChange={(e) => onPollIntervalChange(Number(e.target.value))}
              >
                <option value={3000}>3 s</option>
                <option value={5000}>5 s</option>
                <option value={15000}>15 s</option>
              </select>
            </label>
          </>
        ) : (
          <label className="control-field">
            <span>Escenario sintético</span>
            <select
              aria-label="Escenario sintético"
              value={syntheticScenario}
              onChange={(e) =>
                onScenarioChange(e.target.value as SyntheticScenarioId)
              }
            >
              {Object.values(SYNTHETIC_SCENARIOS).map((item) => (
                <option key={item.id} value={item.id}>
                  {item.label}
                </option>
              ))}
            </select>
          </label>
        )}
      </div>
    </header>
  );
}
