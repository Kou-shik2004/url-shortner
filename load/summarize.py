#!/usr/bin/env python3
"""Prints a table of one k6 run (per rate: latency, failures, drops, verdict) and the peak CPU of each
container while that rate ran. Usage: load/summarize.py load/results/<run>   (without the -suffix)"""
import csv, json, sys

run = sys.argv[1]
metrics = json.load(open(f"{run}-summary.json"))["metrics"]
rates = sorted({int(k.split("_")[-1].rstrip("}")) for k in metrics if k.startswith("http_req_duration{scenario:")})
prefix = next(k.split("scenario:")[1].rsplit("_", 1)[0] for k in metrics if k.startswith("http_req_duration{scenario:"))
print(f"{'rate/s':>7} {'p95 ms':>8} {'p99 ms':>8} {'max ms':>8} {'failed':>7} {'dropped':>8}  verdict")
for rate in rates:
    tag = f"{{scenario:{prefix}_{rate}}}"
    duration = metrics[f"http_req_duration{tag}"]
    ok = all(t["ok"] for t in duration["thresholds"].values())
    failed = metrics[f"http_req_failed{tag}"]["values"]["rate"] * 100
    dropped = metrics.get(f"dropped_iterations{tag}", {}).get("values", {}).get("count", 0)
    ok = ok and failed < 0.1 and dropped == 0
    v = duration["values"]
    print(f"{rate:>7} {v['p(95)']:>8.1f} {v['p(99)']:>8.1f} {v['max']:>8.0f} {failed:>6.2f}% {dropped:>8}  {'pass' if ok else 'FAIL'}")
