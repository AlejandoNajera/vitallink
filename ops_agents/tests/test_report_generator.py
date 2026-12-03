from datetime import datetime, timezone
from pathlib import Path

from ops_agents.cli import main as cli_main
from ops_agents.dependency_auditor import run_dependency_audit
from ops_agents.log_analyzer import analyze_log_file, generate_synthetic_log
from ops_agents.report_generator import write_audit_report


def test_write_audit_report_follows_weekly_workflow_sections(tmp_path: Path) -> None:
    log_path = generate_synthetic_log(tmp_path / "synthetic.jsonl")
    log_report = analyze_log_file(log_path)
    dep_report = run_dependency_audit(Path(__file__).resolve().parents[2], offline=True)

    fixed_dt = datetime(2026, 12, 2, 18, 0, 0, tzinfo=timezone.utc)
    report_path = write_audit_report(
        output_dir=tmp_path / "reports",
        log_report=log_report,
        dep_report=dep_report,
        generated_at=fixed_dt,
    )

    assert report_path.name == "auditoria_2026-12-02.md"
    content = report_path.read_text(encoding="utf-8")
    assert "## 1. Resumen Ejecutivo" in content
    assert "## 2. Análisis de Logs de Telemetría Sintética" in content
    assert "## 3. Auditoría de Dependencias Desactualizadas" in content
    assert "## 4. Cumplimiento de Reglas (`vitallink-core`) y Seguridad" in content
    assert "## 5. Acciones Recomendadas" in content
    assert "esp32-vl-4300m" in content
    assert "[x] Sin librerías `BME280`" in content


def test_cli_end_to_end_generates_report(tmp_path: Path) -> None:
    out_dir = tmp_path / "reports"
    exit_code = cli_main(
        [
            "run",
            "--repo-root",
            str(Path(__file__).resolve().parents[2]),
            "--generate-synthetic",
            "--offline",
            "--output-dir",
            str(out_dir),
        ]
    )
    assert exit_code == 0
    generated = list(out_dir.glob("auditoria_*.md"))
    assert len(generated) == 1
