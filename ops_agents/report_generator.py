from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from ops_agents.dependency_auditor import DependencyAuditReport, EcosystemAudit
from ops_agents.log_analyzer import LogAnalysisReport


def _determine_overall_status(
    log_report: LogAnalysisReport,
    dep_report: DependencyAuditReport,
) -> str:
    if (
        log_report.security_findings
        or log_report.latencies_over_60s > 0
        or not dep_report.compliance.no_bme280_in_firmware
        or not dep_report.compliance.gitignore_protects_secrets
    ):
        return "FAIL"

    if (
        log_report.total_false_positives > 0
        or dep_report.backend.status in {"OUTDATED", "VULNERABLE"}
        or dep_report.frontend.status in {"OUTDATED", "VULNERABLE"}
    ):
        return "WARN"

    return "PASS"


def _render_ecosystem_section(audit: EcosystemAudit) -> list[str]:
    lines = [f"### {audit.ecosystem} — Estado: `{audit.status}`"]
    if audit.notes:
        for note in audit.notes:
            lines.append(f"- {note}")

    if audit.vulnerabilities:
        summary = ", ".join(
            f"{lvl}: **{cnt}**" for lvl, cnt in audit.vulnerabilities.items()
        )
        lines.append(f"- **Vulnerabilidades reportadas**: {summary}")

    if audit.outdated:
        lines.append("")
        lines.append("| Paquete | Versión Actual | Última Versión |")
        lines.append("| :--- | :--- | :--- |")
        for pkg in audit.outdated[:20]:
            lines.append(f"| `{pkg.name}` | `{pkg.current}` | `{pkg.latest}` |")
    elif not audit.notes:
        lines.append("- Todas las dependencias verificadas se encuentran al día.")

    lines.append("")
    return lines


def render_audit_markdown(
    log_report: LogAnalysisReport,
    dep_report: DependencyAuditReport,
    generated_at: datetime | None = None,
) -> str:
    now = generated_at or datetime.now(timezone.utc)
    date_str = now.strftime("%Y-%m-%d")
    iso_now = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    overall = _determine_overall_status(log_report, dep_report)

    avg_lat_str = (
        f"`{log_report.avg_alert_latency_s:.2f} s`"
        if log_report.avg_alert_latency_s is not None
        else "`N/A`"
    )

    lines: list[str] = [
        f"# Reporte de Auditoría Semanal — VitalLink ({date_str})",
        "",
        "## 1. Resumen Ejecutivo",
        "",
        f"- **Fecha de ejecución (UTC)**: `{iso_now}`",
        f"- **Estado global**: `{overall}`",
        f"- **Dispositivos sintéticos analizados**: `{len(log_report.devices)}` ({log_report.total_events} eventos)",
        f"- **Latencia promedio de alerta Twilio (mock)**: {avg_lat_str} (objetivo `< 60 s`, sobre umbral: `{log_report.latencies_over_60s}`)",
        f"- **Falsos positivos detectados**: `{log_report.total_false_positives}`",
        f"- **Picos anómalos MAX30102 filtrados**: `{log_report.total_max30102_spikes}`",
        f"- **Auditoría de dependencias**: Backend=`{dep_report.backend.status}`, Frontend=`{dep_report.frontend.status}`",
        "",
        "## 2. Análisis de Logs de Telemetría Sintética",
        "",
        f"Fuente analizada: `{log_report.source_path}`",
        "",
        "| Dispositivo | Muestras | Pérdida de paquetes (%) | Desconexiones | Picos MAX30102 | Falsos Positivos | Latencia Prom. Alerta (s) |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]

    for dev in log_report.devices:
        lat_cell = (
            f"{dev.avg_alert_latency_s:.2f}"
            if dev.avg_alert_latency_s is not None
            else "N/A"
        )
        lines.append(
            f"| `{dev.device_id}` | {dev.total_samples} | {dev.packet_loss_pct:.1f}% | "
            f"{dev.disconnection_events} | {dev.max30102_spikes} | "
            f"{dev.false_positives} | {lat_cell} |"
        )

    lines.extend(["", "## 3. Auditoría de Dependencias Desactualizadas", ""])
    lines.extend(_render_ecosystem_section(dep_report.backend))
    lines.extend(_render_ecosystem_section(dep_report.frontend))

    lines.append("### firmware (`firmware/platformio.ini`)")
    if dep_report.compliance.firmware_pinned_libs:
        for lib in dep_report.compliance.firmware_pinned_libs:
            lines.append(f"- `{lib}`")
    else:
        lines.append("- No se encontraron dependencias en `firmware/platformio.ini`.")

    lines.extend(["", "## 4. Cumplimiento de Reglas (`vitallink-core`) y Seguridad", ""])
    bme_mark = "x" if dep_report.compliance.no_bme280_in_firmware else " "
    gi_mark = "x" if dep_report.compliance.gitignore_protects_secrets else " "
    sec_mark = "x" if not log_report.security_findings else " "
    lines.append(
        f"- [{bme_mark}] Sin librerías `BME280` en `firmware/` (módulo oficial `AHT20+BMP280`)."
    )
    lines.append(
        f"- [{gi_mark}] `.gitignore` protege `.env`, `*.log` y `firmware/include/secrets.h`."
    )
    lines.append(
        f"- [{sec_mark}] Sin secretos ni datos reales de pacientes detectados en logs sintéticos."
    )

    for finding in [*dep_report.compliance.issues, *log_report.security_findings]:
        lines.append(f"- **HALLAZGO CRÍTICO**: {finding}")

    lines.extend(["", "## 5. Acciones Recomendadas", ""])
    recommendations: list[str] = []
    if log_report.latencies_over_60s > 0:
        recommendations.append(
            "Investigar latencias de alerta >= 60 s en la ventana de persistencia del algoritmo adaptativo."
        )
    if log_report.total_false_positives > 0:
        recommendations.append(
            "Revisar umbrales dinámicos por altitud e histéresis para eliminar falsos positivos."
        )
    if any(d.packet_loss_pct > 5.0 for d in log_report.devices):
        recommendations.append(
            "Revisar estabilidad Wi-Fi y drenaje del buffer circular offline en nodos con > 5% de pérdida."
        )
    if dep_report.frontend.vulnerabilities:
        recommendations.append(
            "Evaluar actualización controlada de dependencias en `frontend/` (`npm audit`) en rama `fix/`."
        )
    if dep_report.backend.outdated or dep_report.frontend.outdated:
        recommendations.append(
            "Planificar actualización de paquetes desactualizados validando `pytest` y Playwright E2E."
        )
    if not recommendations:
        recommendations.append(
            "Sin incidencias críticas: mantener ejecuciones semanales automatizadas en GitHub Actions."
        )

    for rec in recommendations:
        lines.append(f"- {rec}")

    lines.append("")
    return "\n".join(lines)


def write_audit_report(
    output_dir: Path,
    log_report: LogAnalysisReport,
    dep_report: DependencyAuditReport,
    generated_at: datetime | None = None,
) -> Path:
    now = generated_at or datetime.now(timezone.utc)
    output_dir.mkdir(parents=True, exist_ok=True)
    report_path = output_dir / f"auditoria_{now.strftime('%Y-%m-%d')}.md"
    markdown = render_audit_markdown(
        log_report=log_report,
        dep_report=dep_report,
        generated_at=now,
    )
    report_path.write_text(markdown, encoding="utf-8")
    return report_path
