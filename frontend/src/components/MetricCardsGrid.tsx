import type { TelemetryReadingOut } from "../types/telemetry";
import { classifySpo2Status, getDynamicThresholds } from "../utils/altitude";

interface MetricCardsGridProps {
  reading: TelemetryReadingOut | null;
}

export function MetricCardsGrid({ reading }: MetricCardsGridProps) {
  if (!reading) {
    return (
      <section className="panel" aria-label="Métricas de telemetría">
        <p className="empty-state">
          Sin lecturas disponibles para este dispositivo. Cambia a modo{" "}
          <strong>Sintético</strong> o envía telemetría a{" "}
          <code>POST /api/v1/telemetry</code>.
        </p>
      </section>
    );
  }

  const thresholds = getDynamicThresholds(reading.estimated_altitude_m);
  const spo2Status = classifySpo2Status(reading.spo2, thresholds);

  return (
    <section className="metrics-grid" aria-label="Métricas en tiempo real">
      <article
        className={`metric-card status-${spo2Status}`}
        data-testid="card-spo2"
      >
        <span className="metric-label">SpO2 (MAX30102)</span>
        <span className={`metric-value spo2-${spo2Status}`}>
          {reading.spo2.toFixed(1)}%
        </span>
        <span className="metric-sub">
          Umbral adaptativo: &lt; {thresholds.spo2Warning.toFixed(0)}% (crítico &lt;{" "}
          {thresholds.spo2Critical.toFixed(0)}%)
        </span>
      </article>

      <article className="metric-card" data-testid="card-hr">
        <span className="metric-label">Frecuencia Cardíaca</span>
        <span className="metric-value">{reading.heart_rate} bpm</span>
        <span className="metric-sub">Sensor óptico MAX30102</span>
      </article>

      <article className="metric-card" data-testid="card-altitude">
        <span className="metric-label">Altitud Estimada</span>
        <span className="metric-value">
          {Math.round(reading.estimated_altitude_m)} m
        </span>
        <span className="metric-sub">Banda: {thresholds.label}</span>
      </article>

      <article className="metric-card" data-testid="card-pressure">
        <span className="metric-label">Presión Barométrica</span>
        <span className="metric-value">{reading.pressure_hpa.toFixed(1)} hPa</span>
        <span className="metric-sub">Sensor BMP280</span>
      </article>

      <article className="metric-card" data-testid="card-environment">
        <span className="metric-label">Ambiente (AHT20)</span>
        <span className="metric-value">{reading.temperature_c.toFixed(1)} °C</span>
        <span className="metric-sub">
          Humedad relativa: {reading.humidity_pct.toFixed(0)}%
        </span>
      </article>

      <article className="metric-card" data-testid="card-battery">
        <span className="metric-label">Batería LiPo 2000mAh</span>
        <span className="metric-value">{reading.battery_pct.toFixed(0)}%</span>
        <span className="metric-sub">Gestión TP4056</span>
      </article>
    </section>
  );
}
