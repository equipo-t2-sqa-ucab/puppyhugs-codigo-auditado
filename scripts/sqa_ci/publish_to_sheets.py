#!/usr/bin/env python3
"""Publica métricas CI consolidadas en la hoja SQA (solo push).

Sin bibliotecas externas. La URL y el token se leen exclusivamente desde
secrets configurados como variables de entorno de GitHub Actions.
"""
from __future__ import annotations

import csv
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

FILE = Path("reportes-consolidados/metrics_ci.csv")
MANIFEST = Path("reportes-consolidados/manifest.json")
REPOSITORY = "equipo-t2-sqa-ucab/puppyhugs-codigo-auditado"
STAGES = {"java-unitarias", "seguridad-estatica", "seguridad-http"}
REQUIRED = {
    "timestamp_utc", "repository", "sut_head_sha", "event_name", "workflow_run_id",
    "run_url", "stage", "status", "total", "passed", "failed", "error",
}


def make_payload(environ: dict[str, str], metrics_file: Path = FILE,
                 manifest_file: Path = MANIFEST) -> dict:
    if environ.get("GITHUB_EVENT_NAME") != "push":
        raise ValueError("Solo se publica la ejecución originada por push")
    if environ.get("GITHUB_REPOSITORY") != REPOSITORY:
        raise ValueError("Repositorio no autorizado")
    run_id = environ.get("GITHUB_RUN_ID", "")
    sha = environ.get("GITHUB_SHA", "")
    if not re.fullmatch(r"\d{6,20}", run_id) or not re.fullmatch(r"[0-9a-f]{40}", sha, re.I):
        raise ValueError("run_id o SHA inválido")

    if manifest_file.exists():
        manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
        if manifest.get("missing_stages"):
            raise ValueError("Faltan reportes de etapas: " + ",".join(manifest["missing_stages"]))

    with metrics_file.open(newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        if not REQUIRED.issubset(reader.fieldnames or []):
            raise ValueError("Formato de metrics_ci.csv incompatible")
        raw = list(reader)
    if len(raw) != 3 or {r["stage"] for r in raw} != STAGES:
        raise ValueError("Se esperaban tres etapas distintas en metrics_ci.csv")

    rows = []
    for r in raw:
        if (r["repository"] != REPOSITORY or r["event_name"] != "push"
                or r["workflow_run_id"] != run_id or r["sut_head_sha"] != sha):
            raise ValueError("Metadatos de corrida incoherentes")
        counters = {k: int(r[k]) for k in ("total", "passed", "failed", "error")}
        if any(v < 0 for v in counters.values()):
            raise ValueError("Conteos negativos")
        rows.append({
            "stage": r["stage"], "timestamp_utc": r["timestamp_utc"],
            "status": r["status"], **counters,
        })
    return {
        "schema": "sqa-ci-1", "token": environ["SQA_INGEST_TOKEN"],
        "repository": REPOSITORY, "event_name": "push",
        "run_id": run_id, "run_attempt": environ.get("GITHUB_RUN_ATTEMPT", "1"),
        "head_sha": sha,
        "run_url": f"https://github.com/{REPOSITORY}/actions/runs/{run_id}",
        "rows": rows,
    }


def send_payload(url: str, payload: dict) -> dict:
    if not re.fullmatch(r"https://script\.google\.com/macros/s/[a-zA-Z0-9_-]+/exec", url):
        raise ValueError("La URL debe ser una implementación /exec de Google Apps Script")
    encoded = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=encoded,
        headers={"Content-Type": "application/json; charset=utf-8", "Accept": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=40) as response:
        result = json.loads(response.read(10000).decode("utf-8"))
    if not result.get("ok"):
        raise RuntimeError("Receptor rechazó publicación: " + str(result.get("error", "error")))
    return result


def main() -> int:
    url = os.getenv("SQA_SHEETS_WEBAPP_URL", "")
    token = os.getenv("SQA_INGEST_TOKEN", "")
    if not url or len(token) < 32:
        print("::warning::Faltan SQA_SHEETS_WEBAPP_URL/SQA_INGEST_TOKEN; ingesta omitida")
        return 0
    try:
        payload = make_payload(dict(os.environ))
        result = send_payload(url, payload)
        print(f"Google Sheets actualizado: {result['stages']} etapas, "
              f"{result.get('appended', 0)} nuevas, {result.get('updated', 0)} actualizadas. "
              f"run_id={result.get('run_id')}")
        return 0
    except (ValueError, KeyError, OSError, urllib.error.URLError, RuntimeError, json.JSONDecodeError) as exc:
        print("::error::No se pudieron publicar métricas en Google Sheets: " + str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
