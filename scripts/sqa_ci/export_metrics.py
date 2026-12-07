#!/usr/bin/env python3
"""Normalizador DETERMINISTA JUnit XML -> CSV/JSONL (sin IA y sin secretos).

Debe ejecutarse con `if: always()` para registrar también errores sin reporte JUnit.
No se infiere cobertura de CS ni seguridad global a partir del número de pruebas.
"""
import argparse
import csv
import glob
import json
import os
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

FIELDS = [
    "timestamp_utc", "repository", "sut_sha", "sqa_suite_sha", "workflow_run_id",
    "run_attempt", "run_url", "stage", "status", "exit_code", "total",
    "passed", "failed", "error", "skipped", "xfail", "xml_reports",
]


def load_cases(pattern):
    paths = sorted(glob.glob(pattern, recursive=True))
    cases = []
    parse_errors = []
    for path in paths:
        try:
            root = ET.parse(path).getroot()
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
                        detail_text = (detail.get("type", "") + " " + detail.get("message", "")).lower()
                        result = "XFAIL" if "xfail" in detail_text else "SKIPPED"
                cases.append({
                    "case_id": node.get("name", ""),
                    "class_name": node.get("classname", ""),
                    "duration_seconds": node.get("time", "0"),
                    "status": result,
                })
        except (OSError, ET.ParseError) as exc:
            parse_errors.append({"file": path, "error": type(exc).__name__})
    return paths, cases, parse_errors


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", required=True)
    parser.add_argument("--glob", required=True, dest="pattern")
    parser.add_argument("--exit-code", default="")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    paths, cases, errors = load_cases(args.pattern)
    counts = {state: sum(1 for x in cases if x["status"] == state)
              for state in ("PASSED", "FAILED", "ERROR", "SKIPPED", "XFAIL")}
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
    metadata = {
        "timestamp_utc": stamp,
        "repository": repository,
        "sut_sha": os.getenv("GITHUB_SHA", "LOCAL"),
        "sqa_suite_sha": os.getenv("SQA_TESTS_SHA", "NO_APLICA"),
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
    (out / "diagnostics.json").write_text(json.dumps({"parse_errors": errors, "xml_files": paths}, indent=2), encoding="utf-8")
    (out / "summary.md").write_text(
        f"### SQA / {args.stage}\n\n"
        f"| Estado | Ejecutadas | Aprobadas | Fallidas | Errores | Omitidas | XFAIL |\n"
        f"|---|---:|---:|---:|---:|---:|---:|\n"
        f"| {status} | {len(cases)} | {counts['PASSED']} | {counts['FAILED']} | {counts['ERROR']} | {counts['SKIPPED']} | {counts['XFAIL']} |\n\n"
        f"SUT SHA: `{metadata['sut_sha']}` · Suite SHA: `{metadata['sqa_suite_sha']}`.\n\n",
        encoding="utf-8",
    )
    print(json.dumps(summary, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
