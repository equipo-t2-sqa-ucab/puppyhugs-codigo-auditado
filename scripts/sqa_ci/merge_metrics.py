#!/usr/bin/env python3
"""Consolida únicamente las rutas fijas publicadas por GitHub Actions.

No acepta directorios suministrados por CLI ni sigue enlaces simbólicos.
"""
import csv
import json
from pathlib import Path

INPUT_DIR = Path("input")
OUTPUT_DIR = Path("reportes-consolidados")
STAGE_DIRS = ("unitarias", "estatica", "http")
MAX_INPUT_BYTES = 10_000_000


def safe_file(directory: Path, filename: str):
    """Devuelve el archivo admitido o None cuando no existe."""
    candidate = directory / filename
    if not candidate.exists():
        return None
    if candidate.is_symlink() or not candidate.is_file():
        raise ValueError(f"Ruta de evidencia no segura: {filename}")
    if not candidate.resolve().is_relative_to(INPUT_DIR.resolve()):
        raise ValueError(f"Archivo de evidencia fuera de input/: {filename}")
    if candidate.stat().st_size > MAX_INPUT_BYTES:
        raise ValueError(f"Reporte supera límite de tamaño: {filename}")
    return candidate


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    rows, cases, missing = [], [], []
    for name in STAGE_DIRS:
        directory = INPUT_DIR / name
        metrics_file = safe_file(directory, "metrics.csv")
        cases_file = safe_file(directory, "cases.jsonl")
        if metrics_file is None:
            missing.append(name)
        else:
            with metrics_file.open(newline="", encoding="utf-8") as stream:
                rows.extend(csv.DictReader(stream))
        if cases_file is not None:
            for line in cases_file.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    cases.append(json.dumps(json.loads(line), ensure_ascii=False))

    result = OUTPUT_DIR / "metrics_ci.csv"
    if rows:
        with result.open("w", newline="", encoding="utf-8") as stream:
            fieldnames = list(rows[0])
            writer = csv.DictWriter(stream, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)
    else:
        result.write_text("", encoding="utf-8")

    (OUTPUT_DIR / "cases_ci.jsonl").write_text(
        "\n".join(cases) + ("\n" if cases else ""), encoding="utf-8",
    )
    (OUTPUT_DIR / "manifest.json").write_text(
        json.dumps({
            "schema_version": "1.1",
            "expected_stages": len(STAGE_DIRS),
            "stages_found": len(rows),
            "missing_stages": missing,
            "cases_found": len(cases),
        }, indent=2),
        encoding="utf-8",
    )
    print(f"Reportes consolidados: {len(rows)} etapas, {len(cases)} casos")


if __name__ == "__main__":
    main()
