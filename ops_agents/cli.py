from __future__ import annotations

import argparse
from pathlib import Path
import tempfile

from ops_agents.dependency_auditor import run_dependency_audit
from ops_agents.log_analyzer import analyze_log_file, generate_synthetic_log
from ops_agents.report_generator import write_audit_report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="vitallink-ops",
        description="CLI de agentes operativos de VitalLink (logs sintéticos, dependencias y reportes).",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    run_parser = subparsers.add_parser(
        "run",
        help="Ejecuta análisis de logs, auditoría de dependencias y genera reports/auditoria_YYYY-MM-DD.md",
    )
    run_parser.add_argument(
        "--repo-root",
        type=Path,
        default=Path.cwd(),
        help="Ruta raíz del monorepo VitalLink (por defecto directorio actual).",
    )
    run_parser.add_argument(
        "--log-file",
        type=Path,
        default=None,
        help="Ruta al archivo JSON/JSONL de telemetría sintética.",
    )
    run_parser.add_argument(
        "--generate-synthetic",
        action="store_true",
        help="Genera un log sintético temporal para validar el flujo de auditoría.",
    )
    run_parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("reports"),
        help="Directorio de salida del reporte Markdown (por defecto reports/).",
    )
    run_parser.add_argument(
        "--offline",
        action="store_true",
        help="Omite consultas de red en la auditoría de dependencias.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "run":
        repo_root: Path = args.repo_root.resolve()
        output_dir: Path = (
            args.output_dir
            if args.output_dir.is_absolute()
            else (repo_root / args.output_dir)
        )

        temp_dir_obj: tempfile.TemporaryDirectory[str] | None = None
        try:
            if args.log_file is not None:
                log_path = args.log_file.resolve()
            elif args.generate_synthetic:
                temp_dir_obj = tempfile.TemporaryDirectory(prefix="vitallink_ops_")
                log_path = generate_synthetic_log(
                    Path(temp_dir_obj.name) / "synthetic_telemetry.jsonl"
                )
            else:
                parser.error("Debes especificar --log-file <ruta> o --generate-synthetic.")

            log_report = analyze_log_file(log_path)
            dep_report = run_dependency_audit(repo_root=repo_root, offline=args.offline)
            report_path = write_audit_report(
                output_dir=output_dir,
                log_report=log_report,
                dep_report=dep_report,
            )
            print(f"[vitallink-ops] Reporte generado: {report_path}")
            return 0
        finally:
            if temp_dir_obj is not None:
                temp_dir_obj.cleanup()

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
