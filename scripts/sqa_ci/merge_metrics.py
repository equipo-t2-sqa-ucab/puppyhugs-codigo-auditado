#!/usr/bin/env python3
"""Agrega artefactos de la misma corrida CI para futura ingesta Sheets/Looker.

Los archivos permanecen en GitHub Actions hasta configurar un publicador autorizado.
"""
import csv
import json
import sys
from pathlib import Path


def main():
    root = Path(sys.argv[1])
    dest = Path(sys.argv[2])
    dest.mkdir(parents=True, exist_ok=True)
    rows = []
    cases = []
    for path in sorted(root.rglob("metrics.csv")):
        with path.open(newline="", encoding="utf-8") as f:
            rows.extend(csv.DictReader(f))
    for path in sorted(root.rglob("cases.jsonl")):
        cases.extend(x for x in path.read_text(encoding="utf-8").splitlines() if x.strip())
    if rows:
        with (dest / "metrics_ci.csv").open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
    else:
        (dest / "metrics_ci.csv").write_text("", encoding="utf-8")
    (dest / "cases_ci.jsonl").write_text("\n".join(cases) + ("\n" if cases else ""), encoding="utf-8")
    (dest / "manifest.json").write_text(json.dumps({"stages_found": len(rows), "cases_found": len(cases)}, indent=2), encoding="utf-8")
    print(f"Reportes consolidados: {len(rows)} etapas, {len(cases)} casos")


if __name__ == "__main__":
    main()
