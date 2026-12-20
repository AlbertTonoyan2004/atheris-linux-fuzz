"""Reproducible, sequential benchmark. Fresh corpus per run."""
import argparse
import csv
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent
p = argparse.ArgumentParser()
p.add_argument("--output", type=Path, default=ROOT / "runs")
p.add_argument("--runs", type=int, default=10000)
p.add_argument("--seeds", nargs="+", type=int, default=[11, 23, 47])
args = p.parse_args()
out = args.output.resolve()
out.mkdir(parents=True, exist_ok=True)
if any(out.iterdir()):
    raise SystemExit("Choose an empty --output directory.")
env = {"python": sys.version, "platform": platform.platform(),
       "processor": platform.processor(), "cpu_count": os.cpu_count(),
       "packages": {x: importlib.metadata.version(x) for x in ("atheris", "coverage", "idna", "radon")},
       "runs": args.runs, "seeds": args.seeds, "max_len": 64,
       "os_release": Path("/etc/os-release").read_text() if Path("/etc/os-release").exists() else ""}
(out / "environment.json").write_text(json.dumps(env, indent=2))
fields = ["target", "method", "phase", "seed", "returncode", "timed_out",
          "calls", "worker_seconds", "wall_seconds", "exec_per_second",
          "covered_lines", "num_statements", "line_pct", "covered_branches",
          "num_branches", "branch_pct", "exception", "finding_calls", "finding_seconds"]
rows = []
for target in ("record", "idna", "bug"):
    for phase in (("coverage", "speed") if target != "bug" else ("finding",)):
        for method in ("atheris", "random"):
            for seed in args.seeds:
                run = out / f"{target}-{phase}-{method}-{seed}"
                run.mkdir()
                corpus = run / "corpus"
                shutil.copytree(ROOT / "corpus" / ("record" if target == "bug" else target), corpus)
                datafile = run / ".coverage"
                envvars = {**os.environ, "COVERAGE_FILE": str(datafile), "PYTHONHASHSEED": "0"}
                target_path = "*/targets.py" if target != "idna" else "*/idna/core.py"
                # Coverage of parser is narrowed to targets.py; IDNA to idna/core.py.
                prefix = [sys.executable]
                if phase == "coverage":
                    prefix += ["-m", "coverage", "run", "--branch", f"--include={target_path}"]
                cmd = prefix + [str(ROOT / "worker.py"), method, target, str(corpus), str(run),
                                "--seed", str(seed), "--runs", str(args.runs)]
                start = time.perf_counter()
                with (run / "stdout.log").open("w") as log:
                    try:
                        proc = subprocess.run(cmd, cwd=ROOT, env=envvars, stdout=log,
                                              stderr=subprocess.STDOUT, timeout=120)
                        rc, timeout = proc.returncode, False
                    except subprocess.TimeoutExpired:
                        rc, timeout = -1, True
                wall = time.perf_counter() - start
                summary = json.loads((run / "summary.json").read_text()) if (run / "summary.json").exists() else {}
                finding = json.loads((run / "finding.json").read_text()) if (run / "finding.json").exists() else {}
                row = dict(target=target, method=method, phase=phase, seed=seed, returncode=rc,
                           timed_out=timeout, calls=summary.get("calls", ""),
                           worker_seconds=summary.get("seconds", ""), wall_seconds=wall,
                           exec_per_second=summary.get("calls", 0) / summary["seconds"] if summary.get("seconds") else "",
                           exception=finding.get("exception", ""), finding_calls=finding.get("calls", ""),
                           finding_seconds=finding.get("seconds", ""))
                if phase == "coverage" and datafile.exists():
                    subprocess.run([sys.executable, "-m", "coverage", "json", "-o", str(run / "coverage.json")],
                                   cwd=ROOT, env=envvars, check=True, stdout=subprocess.DEVNULL)
                    cov = json.loads((run / "coverage.json").read_text())["totals"]
                    row.update(covered_lines=cov["covered_lines"], num_statements=cov["num_statements"],
                               line_pct=100*cov["covered_lines"]/cov["num_statements"],
                               covered_branches=cov["covered_branches"], num_branches=cov["num_branches"],
                               branch_pct=100*cov["covered_branches"]/cov["num_branches"] if cov["num_branches"] else "")
                rows.append(row)
                print(run.name, rc, row.get("calls"), row.get("line_pct"), row.get("exception"), flush=True)
                with (out / "metrics.csv").open("w", newline="") as stream:
                    writer = csv.DictWriter(stream, fieldnames=fields)
                    writer.writeheader()
                    writer.writerows(rows)
