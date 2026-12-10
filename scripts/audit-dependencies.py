"""Audit fully pinned dependency sets; report findings and scanner failures separately.

Run in an isolated CI venv with pip-audit installed. No Django initialization,
hosted database, secrets, or package installation from the legacy lock.
"""
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / "dependency-audit"
OUT.mkdir(parents=True, exist_ok=True)
summary = {}
for label, filename in (("legacy", "requirements.txt"),
                        ("candidate", "requirements-modernization.lock")):
    target = OUT / f"python-{label}-audit.json"
    result = subprocess.run([
        sys.executable, "-m", "pip_audit", "--no-deps", "--disable-pip",
        "--format", "json", "--output", str(target), "-r", str(ROOT / filename)
    ], check=False)
    try:
        report = json.loads(target.read_text())
        dependencies = report["dependencies"]
        vulns = [{"package": d["name"], "version": d["version"],
                  "id": v["id"], "fix_versions": v.get("fix_versions", []),
                  "aliases": v.get("aliases", [])}
                 for d in dependencies for v in d.get("vulns", [])]
        skipped = [d for d in dependencies if "skip_reason" in d]
        valid = result.returncode in (0, 1) and not skipped and (
            (result.returncode == 0) == (not vulns))
        summary[label] = {"exit": result.returncode, "complete": valid,
                          "findings": len(vulns), "vulnerabilities": vulns,
                          "skipped": skipped}
    except (OSError, ValueError, KeyError, TypeError):
        summary[label] = {"exit": result.returncode, "complete": False,
                          "error": "No valid scanner report"}
    # Keep full evidence in artifacts rather than repeating advisory descriptions
    # and aliases in CI stdout. Report raw scanner entries, not unique CVEs.
    from collections import Counter
    counts = Counter(v["package"] for v in summary[label].get("vulnerabilities", []))
    print(label + ": " + json.dumps({
        "complete": summary[label]["complete"],
        "findings": summary[label].get("findings"),
        "packages": dict(counts)
    }, ensure_ascii=True))
(OUT / "python-audit-summary.json").write_text(json.dumps(summary, indent=2) + "\n")
# Fail closed on incomplete scans and candidate findings. The legacy report
# is an explicit retirement risk, not a reason to block candidate testing.
if not all(s["complete"] for s in summary.values()) or summary["candidate"].get("findings", 1):
    sys.exit(1)
