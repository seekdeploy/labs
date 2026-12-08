#!/usr/bin/env python3
"""Summarise results.jsonl into summary.md and summary.json.

Each run gets one of three outcomes:
  PASS   hidden test and existing tests pass
  FAIL   the agent ran and the tests fail
  INFRA  the model provider refused every request (rate limit) and the agent changed nothing,
         so the run says nothing about the model. Counting these as FAIL is the most common way a
         home-made eval lies. Excluded from the pass rate.
  Timeouts (agent still running after --timeout, nothing changed) are counted as FAIL, because a
  stuck agent is the agent's problem, and are also reported in their own column.

Rate-limit detection reads each run's transcript, so it also works for runs recorded before
run.py started storing the `rate_limited` field.
"""
import collections
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent


def outcome(r):
    if r["passed"]:
        return "PASS"
    t = (HERE / "runs" / r["run_id"] / "transcript.md")
    text = t.read_text() if t.exists() else ""
    limited = r.get("rate_limited") or "RateLimitError" in text or '"code":429' in text
    if limited and r["diff_lines"] == 0:
        return "INFRA"
    return "FAIL"


def main():
    rows = [json.loads(line) for line in open(HERE / "results.jsonl")]
    by = collections.defaultdict(list)
    for r in rows:
        key = r["agent"] if r["agent"] != "aider" else "aider + " + r["model"].split("/", 1)[-1].replace("openrouter/", "")
        r["outcome"] = outcome(r)
        by[key].append(r)

    out = {}
    lines = ["| Agent | Runs | Pass | Fail | of which timeouts | Infra | Pass rate (excl. infra) | Median agent time |",
             "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for key, rs in by.items():
        c = collections.Counter(r["outcome"] for r in rs)
        graded = c["PASS"] + c["FAIL"]
        times = sorted(r["agent_seconds"] for r in rs if r["outcome"] != "INFRA")
        med = times[len(times) // 2] if times else None
        per_task = collections.defaultdict(lambda: collections.Counter())
        for r in rs:
            per_task[r["task"]][r["outcome"]] += 1
        out[key] = {"runs": len(rs), **c, "pass_rate": round(c["PASS"] / graded, 3) if graded else None,
                    "median_agent_seconds": med,
                    "per_task": {t: dict(v) for t, v in sorted(per_task.items())}}
        rate = f"{c['PASS']}/{graded}" if graded else "n/a"
        tos = sum(1 for r in rs if r["outcome"] == "FAIL" and r["agent_exit"] == 124)
        out[key]["timeouts"] = tos
        lines.append(f"| {key} | {len(rs)} | {c['PASS']} | {c['FAIL']} | {tos} | {c['INFRA']} | {rate} | "
                     f"{med if med is not None else 'n/a'} s |")

    lines += ["", "Per task (PASS/FAIL/INFRA):", ""]
    tasks = sorted({r["task"] for r in rows})
    lines.append("| Agent | " + " | ".join(tasks) + " |")
    lines.append("|---|" + "---|" * len(tasks))
    for key, v in out.items():
        cells = []
        for t in tasks:
            c = v["per_task"].get(t, {})
            cells.append(f"{c.get('PASS', 0)}/{c.get('FAIL', 0)}/{c.get('INFRA', 0)}")
        lines.append(f"| {key} | " + " | ".join(cells) + " |")

    (HERE / "summary.md").write_text("\n".join(lines) + "\n")
    (HERE / "summary.json").write_text(json.dumps(out, indent=2))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
