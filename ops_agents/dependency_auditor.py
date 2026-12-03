from __future__ import annotations

from dataclasses import dataclass, field
import json
from pathlib import Path
import shutil
import subprocess
import sys
from typing import Any


@dataclass
class OutdatedPackage:
    name: str
    current: str
    latest: str


@dataclass
class EcosystemAudit:
    ecosystem: str
    status: str  # "OK" | "OUTDATED" | "VULNERABLE" | "OFFLINE_OR_UNAVAILABLE"
    outdated: list[OutdatedPackage] = field(default_factory=list)
    vulnerabilities: dict[str, int] = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)


@dataclass
class ComplianceCheck:
    no_bme280_in_firmware: bool
    gitignore_protects_secrets: bool
    firmware_pinned_libs: list[str]
    issues: list[str] = field(default_factory=list)


@dataclass
class DependencyAuditReport:
    backend: EcosystemAudit
    frontend: EcosystemAudit
    compliance: ComplianceCheck


def _run_safe_command(
    args: list[str],
    cwd: Path,
    timeout_s: int = 25,
) -> tuple[int | None, str, str]:
    try:
        completed = subprocess.run(
            args,
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=timeout_s,
            shell=False,
            check=False,
        )
        return completed.returncode, completed.stdout, completed.stderr
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError) as exc:
        return None, "", str(exc)


def audit_backend_python(repo_root: Path, offline: bool = False) -> EcosystemAudit:
    backend_dir = repo_root / "backend"
    req_file = backend_dir / "requirements.txt"
    audit = EcosystemAudit(ecosystem="backend (Python)", status="OK")

    if not req_file.exists():
        audit.status = "OFFLINE_OR_UNAVAILABLE"
        audit.notes.append("No se encontró backend/requirements.txt.")
        return audit

    if offline:
        audit.status = "OFFLINE_OR_UNAVAILABLE"
        audit.notes.append("Modo offline activo: se omitió consulta de red a PyPI.")
        return audit

    venv_pip_win = backend_dir / ".venv" / "Scripts" / "pip.exe"
    venv_pip_posix = backend_dir / ".venv" / "bin" / "pip"
    if venv_pip_win.exists():
        cmd = [str(venv_pip_win), "list", "--outdated", "--format=json"]
    elif venv_pip_posix.exists():
        cmd = [str(venv_pip_posix), "list", "--outdated", "--format=json"]
    else:
        cmd = [sys.executable, "-m", "pip", "list", "--outdated", "--format=json"]

    code, stdout, stderr = _run_safe_command(cmd, cwd=backend_dir)
    if code is None or code != 0:
        audit.status = "OFFLINE_OR_UNAVAILABLE"
        audit.notes.append(
            f"No se pudo consultar PyPI ({stderr.strip() or 'sin conectividad'})."
        )
        return audit

    try:
        parsed = json.loads(stdout or "[]")
        for item in parsed:
            audit.outdated.append(
                OutdatedPackage(
                    name=str(item.get("name", "")),
                    current=str(item.get("version", "")),
                    latest=str(item.get("latest_version", "")),
                )
            )
    except json.JSONDecodeError:
        audit.status = "OFFLINE_OR_UNAVAILABLE"
        audit.notes.append("Respuesta JSON inesperada desde pip.")
        return audit

    audit.status = "OUTDATED" if audit.outdated else "OK"
    return audit


def audit_frontend_node(repo_root: Path, offline: bool = False) -> EcosystemAudit:
    frontend_dir = repo_root / "frontend"
    pkg_file = frontend_dir / "package.json"
    audit = EcosystemAudit(ecosystem="frontend (Node.js)", status="OK")

    if not pkg_file.exists():
        audit.status = "OFFLINE_OR_UNAVAILABLE"
        audit.notes.append("No se encontró frontend/package.json.")
        return audit

    if offline:
        audit.status = "OFFLINE_OR_UNAVAILABLE"
        audit.notes.append("Modo offline activo: se omitió consulta de red a npm.")
        return audit

    npm_bin = shutil.which("npm")
    if not npm_bin:
        audit.status = "OFFLINE_OR_UNAVAILABLE"
        audit.notes.append("npm no disponible en PATH.")
        return audit

    # 1. npm outdated --json (retorna exit code 1 cuando hay paquetes desactualizados)
    out_code, out_stdout, out_stderr = _run_safe_command(
        [npm_bin, "outdated", "--json"], cwd=frontend_dir
    )
    if out_code is None:
        audit.status = "OFFLINE_OR_UNAVAILABLE"
        audit.notes.append(f"npm outdated falló: {out_stderr.strip()}")
        return audit

    if out_stdout.strip():
        try:
            parsed_outdated: dict[str, Any] = json.loads(out_stdout)
            if "error" not in parsed_outdated:
                for pkg_name, info in parsed_outdated.items():
                    if isinstance(info, dict):
                        audit.outdated.append(
                            OutdatedPackage(
                                name=pkg_name,
                                current=str(info.get("current", "?")),
                                latest=str(info.get("latest", "?")),
                            )
                        )
        except json.JSONDecodeError:
            audit.notes.append("No se pudo parsear la salida de npm outdated.")

    # 2. npm audit --json
    aud_code, aud_stdout, aud_stderr = _run_safe_command(
        [npm_bin, "audit", "--json"], cwd=frontend_dir
    )
    if aud_code is not None and aud_stdout.strip():
        try:
            parsed_audit = json.loads(aud_stdout)
            vulns = parsed_audit.get("metadata", {}).get("vulnerabilities", {})
            if isinstance(vulns, dict):
                for level in ("low", "moderate", "high", "critical"):
                    count = int(vulns.get(level, 0))
                    if count > 0:
                        audit.vulnerabilities[level] = count
        except json.JSONDecodeError:
            audit.notes.append("No se pudo parsear la salida de npm audit.")
    elif aud_code is None:
        audit.notes.append(f"npm audit no disponible: {aud_stderr.strip()}")

    if audit.vulnerabilities:
        audit.status = "VULNERABLE"
    elif audit.outdated:
        audit.status = "OUTDATED"
    else:
        audit.status = "OK"

    return audit


def check_vitallink_compliance(repo_root: Path) -> ComplianceCheck:
    issues: list[str] = []
    firmware_dir = repo_root / "firmware"
    platformio_ini = firmware_dir / "platformio.ini"
    pinned_libs: list[str] = []
    no_bme280 = True

    if platformio_ini.exists():
        content = platformio_ini.read_text(encoding="utf-8")
        in_lib_deps = False
        for line in content.splitlines():
            stripped = line.strip()
            if stripped.startswith("lib_deps"):
                in_lib_deps = True
                continue
            if in_lib_deps:
                if not stripped or stripped.startswith("[") or "=" in stripped:
                    if "=" in stripped and not stripped.startswith(("http", "git")):
                        in_lib_deps = False
                        continue
                if stripped and not stripped.startswith((";", "#")):
                    pinned_libs.append(stripped)

    # Verificar prohibición de librerías BME280 en todo firmware/ (ignorando comentarios)
    if firmware_dir.exists():
        for path in firmware_dir.rglob("*"):
            if ".pio" in path.parts or not path.is_file():
                continue
            if path.suffix.lower() in {".ini", ".h", ".hpp", ".c", ".cpp"}:
                text = path.read_text(encoding="utf-8", errors="ignore")
                for line in text.splitlines():
                    code_part = line.split("//", 1)[0].split(";", 1)[0].split("# ", 1)[0]
                    if "Adafruit_BME280" in code_part or "BME280" in code_part:
                        no_bme280 = False
                        issues.append(
                            f"Referencia prohibida a BME280 detectada en {path.relative_to(repo_root)}."
                        )
                        break

    # Verificar .gitignore obligatorio
    gitignore_path = repo_root / ".gitignore"
    required_patterns = [".env", "*.log", "firmware/include/secrets.h"]
    gitignore_ok = False
    if gitignore_path.exists():
        gi_text = gitignore_path.read_text(encoding="utf-8")
        missing = [pat for pat in required_patterns if pat not in gi_text]
        gitignore_ok = len(missing) == 0
        if missing:
            issues.append(f"Patrones faltantes en .gitignore: {', '.join(missing)}")
    else:
        issues.append("No se encontró .gitignore en la raíz del repositorio.")

    return ComplianceCheck(
        no_bme280_in_firmware=no_bme280,
        gitignore_protects_secrets=gitignore_ok,
        firmware_pinned_libs=pinned_libs,
        issues=issues,
    )


def run_dependency_audit(repo_root: Path, offline: bool = False) -> DependencyAuditReport:
    return DependencyAuditReport(
        backend=audit_backend_python(repo_root, offline=offline),
        frontend=audit_frontend_node(repo_root, offline=offline),
        compliance=check_vitallink_compliance(repo_root),
    )
