"""Single process: fuzz a local Python function. No network or external targets."""
import argparse
import atexit
import json
from pathlib import Path
import random
import sys
import time

p = argparse.ArgumentParser()
p.add_argument("method", choices=["atheris", "random"])
p.add_argument("target", choices=["record", "idna", "bug"])
p.add_argument("corpus", type=Path)
p.add_argument("out", type=Path)
p.add_argument("--seed", type=int, required=True)
p.add_argument("--runs", type=int, default=10000)
p.add_argument("--max-len", type=int, default=64)
args = p.parse_args()
args.out.mkdir(parents=True, exist_ok=True)
if args.method == "atheris":
    import atheris
    with atheris.instrument_imports(include=["targets", "idna_target", "idna", "idna.core"]):
        import targets
        if args.target == "idna":
            import idna
            import idna_target
else:
    import targets
    if args.target == "idna":
        import idna
        import idna_target

calls = 0
started = None
finding = None

def one_input(data):
    global calls, started, finding
    if started is None:
        started = time.perf_counter()
    calls += 1
    try:
        if args.target == "idna":
            idna_target.check_idna(data)
        else:
            targets.check_record(data, fixed=args.target != "bug")
    except Exception as exc:
        elapsed = time.perf_counter() - started
        finding = {"exception": type(exc).__name__, "calls": calls,
                   "seconds": elapsed, "message": str(exc)}
        (args.out / "finding.json").write_text(json.dumps(finding), encoding="utf-8")
        (args.out / "finding.bin").write_bytes(data)
        raise

def summary():
    elapsed = time.perf_counter() - started if started is not None else 0
    (args.out / "summary.json").write_text(json.dumps({
        "calls": calls, "seconds": elapsed, "finding": finding
    }), encoding="utf-8")

atexit.register(summary)

def mutate(rng, seeds, cap):
    if rng.random() < 0.2:
        return rng.randbytes(rng.randrange(cap + 1))
    value = bytearray(rng.choice(seeds))
    for _ in range(rng.randint(1, 4)):
        op = rng.randrange(3)
        if op == 0 and value:
            value[rng.randrange(len(value))] = rng.randrange(256)
        elif op == 1 and len(value) < cap:
            value.insert(rng.randrange(len(value) + 1), rng.randrange(256))
        elif op == 2 and value:
            del value[rng.randrange(len(value))]
    return bytes(value)

if args.method == "atheris":
    # Separate coverage guidance (Atheris) from line/branch measurement (coverage.py).
    callback = atheris.instrument_func(one_input)
    argv = [sys.argv[0], str(args.corpus), f"-seed={args.seed}",
            f"-atheris_runs={args.runs}", f"-max_len={args.max_len}",
            "-timeout=3", "-rss_limit_mb=1024",
            f"-artifact_prefix={args.out.resolve()}/", "-print_final_stats=1"]
    atheris.Setup(argv, callback)
    atheris.Fuzz()
else:
    rng = random.Random(args.seed)
    seeds = [path.read_bytes() for path in sorted(args.corpus.iterdir()) if path.is_file()]
    for i in range(args.runs):
        data = seeds[i] if i < len(seeds) else mutate(rng, seeds, args.max_len)
        one_input(data)
