#!/usr/bin/env python3
"""Build a before/after comparison table from scanner output.

Reads, for each variant found in the reports directory:
  trivy-<variant>.json         Trivy image scan (vulnerabilities and secrets)
  trivy-config-<variant>.json  Trivy config scan of the Dockerfile (misconfigurations)
  grype-<variant>.json         Grype image scan (vulnerabilities)
  size-<variant>.txt           image size in bytes (optional)

Writes a Markdown table to stdout. Usage:
  python scripts/compare.py reports > reports/comparison.md
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

SEVERITIES = ["CRITICAL", "HIGH", "MEDIUM", "LOW"]
ORDER = ["vulnerable", "hardened", "dhi"]


def _load(path: Path) -> dict | None:
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8") or "{}")


def trivy_vulns(report: dict) -> dict[str, int]:
    """Count unique (CVE, package) findings per severity, plus how many have a fix."""
    seen: dict[tuple[str, str], tuple[str, bool]] = {}
    for result in report.get("Results") or []:
        for vuln in result.get("Vulnerabilities") or []:
            key = (vuln.get("VulnerabilityID", ""), vuln.get("PkgName", ""))
            seen[key] = (vuln.get("Severity", "UNKNOWN").upper(), bool(vuln.get("FixedVersion")))
    counts = {sev: 0 for sev in SEVERITIES}
    counts["fixable"] = 0
    for severity, fixable in seen.values():
        if severity in counts:
            counts[severity] += 1
        counts["fixable"] += fixable
    return counts


def trivy_secrets(report: dict) -> int:
    return sum(len(r.get("Secrets") or []) for r in report.get("Results") or [])


def trivy_misconfigs(report: dict) -> int:
    return sum(
        1
        for r in report.get("Results") or []
        for m in r.get("Misconfigurations") or []
        if m.get("Status", "FAIL") == "FAIL"
    )


def grype_vulns(report: dict) -> dict[str, int]:
    seen: dict[tuple[str, str], str] = {}
    for match in report.get("matches") or []:
        vuln = match.get("vulnerability", {})
        key = (vuln.get("id", ""), match.get("artifact", {}).get("name", ""))
        seen[key] = vuln.get("severity", "Unknown").upper()
    return {sev: sum(1 for s in seen.values() if s == sev) for sev in SEVERITIES}


def _size(path: Path) -> str:
    if not path.is_file():
        return "n/a"
    return f"{int(path.read_text().strip()) / 1_000_000:.0f} MB"


def build_table(reports: Path) -> str:
    variants = [v for v in ORDER if (reports / f"trivy-{v}.json").is_file()]
    if not variants:
        raise SystemExit(f"no trivy-<variant>.json files found in {reports}")

    header = ["Metric"] + variants
    rows: list[list[str]] = []

    trivy = {v: _load(reports / f"trivy-{v}.json") or {} for v in variants}
    config = {v: _load(reports / f"trivy-config-{v}.json") for v in variants}
    grype = {v: _load(reports / f"grype-{v}.json") for v in variants}

    tv = {v: trivy_vulns(trivy[v]) for v in variants}
    for sev in SEVERITIES:
        rows.append([f"CVEs {sev.lower()} (Trivy)"] + [str(tv[v][sev]) for v in variants])
    rows.append(["CVEs with a fix available (Trivy)"] + [str(tv[v]["fixable"]) for v in variants])

    if any(grype.values()):
        for sev in ("CRITICAL", "HIGH"):
            rows.append(
                [f"CVEs {sev.lower()} (Grype)"]
                + [str(grype_vulns(grype[v])[sev]) if grype[v] else "n/a" for v in variants]
            )

    rows.append(["Secrets found in image"] + [str(trivy_secrets(trivy[v])) for v in variants])
    rows.append(
        ["Dockerfile misconfigurations"]
        + [str(trivy_misconfigs(config[v])) if config[v] else "n/a" for v in variants]
    )
    rows.append(["Image size"] + [_size(reports / f"size-{v}.txt") for v in variants])

    lines = [
        "| " + " | ".join(header) + " |",
        "| " + " | ".join("---" for _ in header) + " |",
    ]
    lines += ["| " + " | ".join(r) + " |" for r in rows]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    sys.stdout.write(build_table(Path(sys.argv[1] if len(sys.argv) > 1 else "reports")))
