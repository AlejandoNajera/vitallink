import type { AlertOut } from "../types/telemetry";

interface CriticalAlertBannerProps {
  alert: AlertOut | null;
}

export function CriticalAlertBanner({ alert }: CriticalAlertBannerProps) {
  if (!alert) {
    return null;
  }

  return (
    <section
      className="critical-banner"
      role="alert"
      aria-live="assertive"
      data-testid="critical-alert-banner"
    >
      <h2 className="critical-banner-title">
        <span className={`badge badge-${alert.severity}`}>{alert.severity}</span>
        Alerta de Hipoxia Silenciosa — {alert.device_id}
      </h2>
      <p className="critical-banner-meta">
        SpO2 observada: <strong>{alert.spo2_observed.toFixed(1)}%</strong> (umbral
        adaptativo: &lt; {alert.spo2_threshold.toFixed(1)}% a{" "}
        {Math.round(alert.estimated_altitude_m)} m s. n. m.) · Latencia:{" "}
        <strong>{alert.detection_latency_s.toFixed(1)} s</strong> · WhatsApp/Twilio:{" "}
        <strong>{alert.notification_status}</strong>
      </p>
    </section>
  );
}
