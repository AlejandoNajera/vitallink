import type { TelemetryReadingOut } from "../types/telemetry";
import { getDynamicThresholds } from "../utils/altitude";

interface VitalsTrendChartProps {
  history: TelemetryReadingOut[];
}

export function VitalsTrendChart({ history }: VitalsTrendChartProps) {
  if (history.length === 0) {
    return (
      <section className="panel" aria-label="Tendencia temporal">
        <div className="panel-header">
          <h2 className="panel-title">Tendencia de SpO2 y Frecuencia Cardíaca</h2>
        </div>
        <p className="empty-state">Esperando lecturas para graficar tendencia...</p>
      </section>
    );
  }

  const latest = history[history.length - 1];
  const thresholds = getDynamicThresholds(latest.estimated_altitude_m);

  const width = 620;
  const height = 240;
  const padLeft = 46;
  const padRight = 46;
  const padTop = 20;
  const padBottom = 28;
  const plotW = width - padLeft - padRight;
  const plotH = height - padTop - padBottom;

  const spo2Min = 65;
  const spo2Max = 100;
  const hrMin = 40;
  const hrMax = 150;

  const xForIndex = (idx: number) => {
    if (history.length === 1) {
      return padLeft + plotW / 2;
    }
    return padLeft + (idx / (history.length - 1)) * plotW;
  };

  const yForSpo2 = (spo2: number) => {
    const clamped = Math.max(spo2Min, Math.min(spo2Max, spo2));
    return padTop + ((spo2Max - clamped) / (spo2Max - spo2Min)) * plotH;
  };

  const yForHr = (hr: number) => {
    const clamped = Math.max(hrMin, Math.min(hrMax, hr));
    return padTop + ((hrMax - clamped) / (hrMax - hrMin)) * plotH;
  };

  const spo2Points = history
    .map((item, idx) => `${xForIndex(idx).toFixed(1)},${yForSpo2(item.spo2).toFixed(1)}`)
    .join(" ");

  const hrPoints = history
    .map(
      (item, idx) =>
        `${xForIndex(idx).toFixed(1)},${yForHr(item.heart_rate).toFixed(1)}`
    )
    .join(" ");

  const warnY = yForSpo2(thresholds.spo2Warning);
  const critY = yForSpo2(thresholds.spo2Critical);

  return (
    <section className="panel" aria-label="Tendencia temporal de signos vitales">
      <div className="panel-header">
        <h2 className="panel-title">Tendencia de SpO2 y Frecuencia Cardíaca</h2>
        <span className="panel-subtitle" data-testid="chart-threshold-label">
          Umbral adaptativo ({Math.round(latest.estimated_altitude_m)} m): Warning{" "}
          {thresholds.spo2Warning.toFixed(0)}% · Crítico{" "}
          {thresholds.spo2Critical.toFixed(0)}%
        </span>
      </div>

      <svg
        viewBox={`0 0 ${width} ${height}`}
        width="100%"
        role="img"
        aria-label={`Gráfica de tendencia SpO2 y FC con umbral adaptativo ${thresholds.spo2Warning}%`}
      >
        {[70, 80, 90, 100].map((tick) => {
          const y = yForSpo2(tick);
          return (
            <g key={tick}>
              <line
                x1={padLeft}
                x2={width - padRight}
                y1={y}
                y2={y}
                stroke="#1e293b"
                strokeWidth={1}
              />
              <text
                x={padLeft - 8}
                y={y + 4}
                textAnchor="end"
                fontSize={10}
                fill="#94a3b8"
              >
                {tick}%
              </text>
            </g>
          );
        })}

        {/* Línea umbral adaptativo WARNING */}
        <line
          x1={padLeft}
          x2={width - padRight}
          y1={warnY}
          y2={warnY}
          stroke="#f59e0b"
          strokeWidth={1.5}
          strokeDasharray="6 4"
        />
        <text
          x={width - padRight + 6}
          y={warnY + 3}
          fontSize={10}
          fill="#f59e0b"
        >
          W:{thresholds.spo2Warning.toFixed(0)}%
        </text>

        {/* Línea umbral adaptativo CRITICAL */}
        <line
          x1={padLeft}
          x2={width - padRight}
          y1={critY}
          y2={critY}
          stroke="#ef4444"
          strokeWidth={1.5}
          strokeDasharray="4 3"
        />
        <text
          x={width - padRight + 6}
          y={critY + 3}
          fontSize={10}
          fill="#ef4444"
        >
          C:{thresholds.spo2Critical.toFixed(0)}%
        </text>

        {/* Serie FC (BPM) */}
        <polyline
          fill="none"
          stroke="#10b981"
          strokeWidth={2}
          points={hrPoints}
        />

        {/* Serie SpO2 (%) */}
        <polyline
          fill="none"
          stroke="#22d3ee"
          strokeWidth={2.5}
          points={spo2Points}
        />

        {history.map((item, idx) => (
          <circle
            key={`${item.id}-${idx}`}
            cx={xForIndex(idx)}
            cy={yForSpo2(item.spo2)}
            r={3.5}
            fill="#22d3ee"
          />
        ))}
      </svg>

      <div className="chart-legend">
        <span className="legend-item">
          <span className="legend-swatch" style={{ background: "#22d3ee" }} />
          SpO2 (%)
        </span>
        <span className="legend-item">
          <span className="legend-swatch" style={{ background: "#10b981" }} />
          FC (BPM)
        </span>
        <span className="legend-item">
          <span className="legend-swatch" style={{ background: "#f59e0b" }} />
          Umbral Warning ({thresholds.spo2Warning.toFixed(0)}%)
        </span>
        <span className="legend-item">
          <span className="legend-swatch" style={{ background: "#ef4444" }} />
          Umbral Crítico ({thresholds.spo2Critical.toFixed(0)}%)
        </span>
      </div>
    </section>
  );
}
