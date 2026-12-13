#!/usr/bin/env python3
"""Normalizador determinista JUnit XML -> CSV/JSONL, con rutas de CI fijas.

No recibe patrones ni destinos de archivos desde argumentos externos.
Esto elimina el paso de rutas arbitrarias de CLI a glob/parse/open.
"""
import argparse
import csv
import json
import os
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

# Las únicas fuentes y destinos permitidos están definidos por el propio pipeline.
STAGE_PATHS = {
    "java-unitarias": (
        Path("puppyhugs-backend/target/surefire-reports"), "TEST-*.xml",
        Path("reports/unitarias"),
    ),
    "seguridad-estatica": (
        Path("reports/estatica"), "pytest.xml",
        Path("reports/estatica"),
    ),
    "seguridad-http": (
        Path("reports/http"), "pytest.xml",
        Path("reports/http"),
    ),
}
MAX_REPORT_BYTES = 5_000_000
FIELDS = [
    "timestamp_utc", "repository", "sut_sha", "sut_head_sha", "sqa_suite_sha",
    "event_name", "workflow_run_id", "run_attempt", "run_url", "stage", "status",
    "exit_code", "total", "passed", "failed", "error", "skipped", "xfail",
    "xml_reports",
]


def load_cases(stage):
    directory, filename_pattern, _ = STAGE_PATHS[stage]
    cases, errors, paths = [], [], []
    if not directory.is_dir():
        return paths, cases, errors

    allowed_root = directory.resolve()
    for candidate in sorted(directory.glob(filename_pattern)):
        # No seguir enlaces ni admitir archivos fuera del directorio esperado.
        if candidate.is_symlink() or not candidate.is_file():
            errors.append({"file": candidate.name, "error": "NO_ES_ARCHIVO_SEGURO"})
            continue
        if not candidate.resolve().is_relative_to(allowed_root):
            errors.append({"file": candidate.name, "error": "FUERA_DIRECTORIO_PERMITIDO"})
            continue
        if candidate.stat().st_size > MAX_REPORT_BYTES:
            errors.append({"file": candidate.name, "error": "REPORTE_DEMASIADO_GRANDE"})
            continue
        paths.append(str(candidate))
        try:
            root = ET.parse(candidate).getroot()
            for node in root.iter("testcase"):
                result = "PASSED"
                detail = node.find("failure")
                if detail is not None:
                    result = "FAILED"
                elif node.find("error") is not None:
                    result = "ERROR"
                else:
                    detail = node.find("skipped")
                    if detail is not None:
                        detail_text = (
                            detail.get("type", "") + " " + detail.get("message", "")
                        ).lower()
                        result = "XFAIL" if "xfail" in detail_text else "SKIPPED"
                cases.append({
                    "case_id": node.get("name", ""),
                    "class_name": node.get("classname", ""),
                    "duration_seconds": node.get("time", "0"),
                    "status": result,
                })
        except (OSError, ET.ParseError) as exc:
            errors.append({"file": candidate.name, "error": type(exc).__name__})
    return paths, cases, errors


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", choices=sorted(STAGE_PATHS), required=True)
    parser.add_argument("--exit-code", default="")
    args = parser.parse_args()

    _, _, out = STAGE_PATHS[args.stage]
    out.mkdir(parents=True, exist_ok=True)
    paths, cases, errors = load_cases(args.stage)
    counts = {
        state: sum(1 for case in cases if case["status"] == state)
        for state in ("PASSED", "FAILED", "ERROR", "SKIPPED", "XFAIL")
    }
    if errors:
        status = "REPORTE_INVALIDO"
    elif not paths or not cases:
        status = "SIN_REPORTE"
    elif counts["FAILED"] or counts["ERROR"]:
        status = "INCUMPLIMIENTO_DE_PRUEBAS"
    elif args.exit_code not in ("", "0"):
        status = "EJECUCION_NO_COMPLETADA"
    else:
        status = "PRUEBAS_COMPLETADAS"

    repository = os.getenv("GITHUB_REPOSITORY", "LOCAL")
    run_id = os.getenv("GITHUB_RUN_ID", "LOCAL")
    base = f"https://github.com/{repository}/actions/runs/{run_id}" if run_id != "LOCAL" else ""
    stamp = datetime.now(timezone.utc).isoformat()
    run_sha = os.getenv("GITHUB_SHA", "LOCAL")
    metadata = {
        "timestamp_utc": stamp,
        "repository": repository,
        "sut_sha": run_sha,
        "sut_head_sha": os.getenv("SUT_HEAD_SHA", run_sha),
        "sqa_suite_sha": os.getenv("SQA_TESTS_SHA", "NO_APLICA"),
        "event_name": os.getenv("GITHUB_EVENT_NAME", "LOCAL"),
        "workflow_run_id": run_id,
        "run_attempt": os.getenv("GITHUB_RUN_ATTEMPT", "1"),
        "run_url": base,
        "stage": args.stage,
    }
    summary = {
        **metadata, "status": status, "exit_code": args.exit_code,
        "total": len(cases), "passed": counts["PASSED"],
        "failed": counts["FAILED"], "error": counts["ERROR"],
        "skipped": counts["SKIPPED"], "xfail": counts["XFAIL"],
        "xml_reports": len(paths),
    }
    with (out / "metrics.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerow(summary)
    with (out / "cases.jsonl").open("w", encoding="utf-8") as stream:
        for item in cases:
            stream.write(json.dumps({**metadata, **item}, ensure_ascii=False) + "\n")
    (out / "diagnostics.json").write_text(
        json.dumps({"parse_errors": errors, "xml_files": paths}, indent=2),
        encoding="utf-8",
    )
    (out / "summary.md").write_text(
        f"### SQA / {args.stage}\n\n"
        "| Estado | Ejecutadas | Aprobadas | Fallidas | Errores | Omitidas | XFAIL |\n"
        "|---|---:|---:|---:|---:|---:|---:|\n"
        f"| {status} | {len(cases)} | {counts['PASSED']} | {counts['FAILED']} "
        f"| {counts['ERROR']} | {counts['SKIPPED']} | {counts['XFAIL']} |\n\n"
        f"SUT SHA: `{metadata['sut_sha']}` · Head SHA: `{metadata['sut_head_sha']}`"
        f" · Suite SHA: `{metadata['sqa_suite_sha']}`.\n\n",
        encoding="utf-8",
    )
    print(json.dumps(summary, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
