import type { AlertOut } from "../types/telemetry";

interface AlertsPanelProps {
  alerts: AlertOut[];
}

export function AlertsPanel({ alerts }: AlertsPanelProps) {
  return (
    <section className="panel" aria-label="Panel de alertas recientes">
      <div className="panel-header">
        <h2 className="panel-title">Alertas Recientes</h2>
        <span className="panel-subtitle">
          {alerts.length} {alerts.length === 1 ? "evento" : "eventos"}
        </span>
      </div>

      {alerts.length === 0 ? (
        <p className="empty-state" data-testid="alerts-empty">
          Sin alertas activas ni recientes para este dispositivo.
        </p>
      ) : (
        <ul className="alerts-list" data-testid="alerts-list">
          {alerts.map((alert) => (
            <li
              key={alert.id}
              className={`alert-item severity-${alert.severity}`}
              data-testid={`alert-item-${alert.id}`}
            >
              <div className="alert-item-top">
                <span className={`badge badge-${alert.severity}`}>
                  {alert.severity}
                </span>
                <span className={`badge badge-${alert.notification_status}`}>
                  WhatsApp/Twilio: {alert.notification_status}
                </span>
              </div>
              <p className="alert-message">{alert.message}</p>
              <div className="alert-meta">
                <span>
                  SpO2: {alert.spo2_observed.toFixed(1)}% (umbral &lt;{" "}
                  {alert.spo2_threshold.toFixed(1)}%)
                </span>
                <span>Altitud: {Math.round(alert.estimated_altitude_m)} m</span>
                <span>Latencia: {alert.detection_latency_s.toFixed(1)} s</span>
                <span>Canal: {alert.notification_channel}</span>
                <time dateTime={alert.triggered_at}>{alert.triggered_at}</time>
              </div>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
