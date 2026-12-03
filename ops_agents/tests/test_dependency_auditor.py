import json
from pathlib import Path
from unittest.mock import patch

from ops_agents.dependency_auditor import (
    audit_backend_python,
    audit_frontend_node,
    check_vitallink_compliance,
    run_dependency_audit,
)


def _create_fake_repo(root: Path, include_bme280: bool = False) -> None:
    (root / ".gitignore").write_text(
        ".env\n*.log\nfirmware/include/secrets.h\n", encoding="utf-8"
    )
    (root / "backend").mkdir()
    (root / "backend" / "requirements.txt").write_text("fastapi>=0.115.0\n", encoding="utf-8")
    (root / "frontend").mkdir()
    (root / "frontend" / "package.json").write_text('{"name":"test"}\n', encoding="utf-8")
    (root / "firmware").mkdir()
    lib_line = (
        "    adafruit/Adafruit BME280 Library@2.2.4\n"
        if include_bme280
        else "    adafruit/Adafruit BMP280 Library@2.6.8\n"
    )
    (root / "firmware" / "platformio.ini").write_text(
        "[env:esp32dev]\nlib_deps =\n"
        "    adafruit/Adafruit AHTX0@2.0.5\n"
        + lib_line,
        encoding="utf-8",
    )


def test_offline_dependency_audit_handles_no_network_cleanly(tmp_path: Path) -> None:
    _create_fake_repo(tmp_path, include_bme280=False)
    report = run_dependency_audit(tmp_path, offline=True)

    assert report.backend.status == "OFFLINE_OR_UNAVAILABLE"
    assert report.frontend.status == "OFFLINE_OR_UNAVAILABLE"
    assert report.compliance.no_bme280_in_firmware is True
    assert report.compliance.gitignore_protects_secrets is True
    assert len(report.compliance.firmware_pinned_libs) == 2


def test_mocked_outdated_and_vulnerable_dependencies(tmp_path: Path) -> None:
    _create_fake_repo(tmp_path, include_bme280=False)

    pip_json = json.dumps(
        [{"name": "fastapi", "version": "0.115.0", "latest_version": "0.165.0"}]
    )
    with patch(
        "ops_agents.dependency_auditor._run_safe_command",
        return_value=(0, pip_json, ""),
    ):
        backend = audit_backend_python(tmp_path, offline=False)
        assert backend.status == "OUTDATED"
        assert len(backend.outdated) == 1
        assert backend.outdated[0].name == "fastapi"

    npm_outdated = json.dumps({"vite": {"current": "6.1.0", "latest": "6.4.6"}})
    npm_audit = json.dumps(
        {"metadata": {"vulnerabilities": {"low": 0, "moderate": 1, "high": 0, "critical": 2}}}
    )
    with (
        patch("ops_agents.dependency_auditor.shutil.which", return_value="npm"),
        patch(
            "ops_agents.dependency_auditor._run_safe_command",
            side_effect=[(1, npm_outdated, ""), (1, npm_audit, "")],
        ),
    ):
        frontend = audit_frontend_node(tmp_path, offline=False)
        assert frontend.status == "VULNERABLE"
        assert len(frontend.outdated) == 1
        assert frontend.vulnerabilities == {"moderate": 1, "critical": 2}


def test_compliance_flags_forbidden_bme280(tmp_path: Path) -> None:
    _create_fake_repo(tmp_path, include_bme280=True)
    compliance = check_vitallink_compliance(tmp_path)
    assert compliance.no_bme280_in_firmware is False
    assert any("BME280" in issue for issue in compliance.issues)
