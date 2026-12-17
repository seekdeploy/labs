#!/usr/bin/env python3
"""A minimal eval harness for coding agents: same tasks, same hidden tests, any agent.

Usage:
  python3 run.py --agent null                 # does nothing: every task should FAIL
  python3 run.py --agent reference            # applies the known solution: every task should PASS
  python3 run.py --agent aider --model ollama_chat/qwen2.5-coder:3b --repeats 3
  python3 run.py --agent aider --model openrouter/nvidia/nemotron-3.5-super-vl:free --tasks t1-parentheses

For each task and repeat it copies fixture/ into a fresh git repo, gives the agent the prompt in
tasks/<task>/task.md, then adds the hidden test (which the agent never saw) and runs the whole test
suite. A run passes only if the hidden test AND the project's existing tests pass.

Every attempt is kept: one line appended to results.jsonl, plus runs/<id>/ with the diff, the
pytest output and the agent's transcript. Nothing is overwritten.
"""
import argparse
import re
import datetime as dt
import json
import os
import pathlib
import shutil
import subprocess
import tempfile
import time

HERE = pathlib.Path(__file__).resolve().parent
PYTEST = os.environ.get("EVAL_PYTEST", "/home/user/eval-venv/bin/pytest")
AIDER = os.environ.get("EVAL_AIDER", "/home/user/aider-venv/bin/aider")


def sh(cmd, cwd, timeout=None, env=None):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout, env=env)
    return p.returncode, p.stdout + p.stderr


def run_agent(agent, model, task_dir, work, timeout):
    """Run one agent on one task in `work`. Returns (exit_code, transcript_text)."""
    prompt = (task_dir / "task.md").read_text().strip()
    if agent == "null":
        return 0, "(null agent: no changes)"
    if agent == "reference":
        shutil.copytree(task_dir / "reference", work, dirs_exist_ok=True)
        return 0, "(reference solution copied)"
    if agent == "aider":
        env = dict(os.environ, OPENROUTER_API_KEY=os.environ.get("OPENROUTER_API_KEY", "proxy-injected"),
                   OLLAMA_API_BASE=os.environ.get("OLLAMA_API_BASE", "http://127.0.0.1:11434"))
        files = sorted(str(p.relative_to(work)) for p in (work / "ledger").glob("*.py"))
        cmd = [AIDER, "--model", model, "--message", prompt, "--yes-always", "--no-stream",
               "--no-check-update", "--no-analytics", "--no-gitignore", "--no-show-model-warnings", "--no-pretty",
               "--map-tokens", "0", "--no-auto-lint", "--no-auto-test", *files]
        try:
            code, out = sh(cmd, work, timeout=timeout, env=env)
        except subprocess.TimeoutExpired:
            code, out = 124, f"(timed out after {timeout}s)"
        hist = work / ".aider.chat.history.md"
        return code, (hist.read_text() if hist.exists() else "") + "\n\n--- aider stdout/stderr ---\n" + out
    raise SystemExit(f"unknown agent {agent}")


def one_run(agent, model, task, repeat, timeout):
    task_dir = HERE / "tasks" / task
    work = pathlib.Path(tempfile.mkdtemp(prefix="eval-"))
    shutil.copytree(HERE / "fixture", work, dirs_exist_ok=True)
    sh(["git", "init", "-q"], work)
    sh(["git", "-c", "user.name=eval", "-c", "user.email=eval@example.invalid", "add", "-A"], work)
    sh(["git", "-c", "user.name=eval", "-c", "user.email=eval@example.invalid", "commit", "-qm", "fixture"], work)
    base = sh(["git", "rev-parse", "HEAD"], work)[1].strip()

    t0 = time.time()
    code, transcript = run_agent(agent, model, task_dir, work, timeout)
    agent_s = round(time.time() - t0, 1)

    # Diff of what the agent changed (including its own commits), excluding aider's files.
    sh(["git", "add", "-A", "--", ".", ":!.aider*"], work)
    diff = sh(["git", "diff", "--cached", base, "--", ".", ":!.aider*"], work)[1]
    changed = sh(["git", "diff", "--cached", "--name-only", base, "--", ".", ":!.aider*"], work)[1].split()

    # The agent may have edited or added tests; the grade uses the original tests plus the hidden one.
    shutil.rmtree(work / "tests")
    shutil.copytree(HERE / "fixture" / "tests", work / "tests")
    shutil.copy(task_dir / "test_hidden.py", work / "tests" / "test_hidden.py")
    pcode, pout = sh([PYTEST, "-q", "-p", "no:cacheprovider", "tests"], work, timeout=120)

    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    label = agent if agent != "aider" else "aider_" + model.replace("/", "_").replace(":", "_")
    run_id = f"{stamp}_{label}_{task}_r{repeat}"
    out = HERE / "runs" / run_id
    out.mkdir(parents=True)
    (out / "diff.patch").write_text(diff)
    (out / "pytest.txt").write_text(pout)
    # Provider error bodies can echo an account identifier; never store it.
    transcript = re.sub(r'"user_id"\s*:\s*"[^"]*"', '"user_id":"[removed]"', transcript)
    (out / "transcript.md").write_text(transcript)
    rec = {"run_id": run_id, "finished_utc": stamp, "agent": agent, "model": model, "task": task,
           "repeat": repeat, "passed": pcode == 0, "pytest_summary": pout.strip().splitlines()[-1] if pout.strip() else "",
           "agent_exit": code,
           "rate_limited": "RateLimitError" in transcript or '"code":429' in transcript, "agent_seconds": agent_s, "files_changed": changed,
           "diff_lines": sum(1 for ln in diff.splitlines() if ln[:1] in "+-" and ln[:3] not in ("+++", "---"))}
    with open(HERE / "results.jsonl", "a") as f:
        f.write(json.dumps(rec) + "\n")
    shutil.rmtree(work, ignore_errors=True)
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--agent", required=True, choices=["null", "reference", "aider"])
    ap.add_argument("--model", default="")
    ap.add_argument("--tasks", nargs="*", help="default: all tasks")
    ap.add_argument("--repeats", type=int, default=1)
    ap.add_argument("--timeout", type=int, default=600)
    ap.add_argument("--delay", type=float, default=0, help="seconds between runs (rate limits)")
    a = ap.parse_args()
    tasks = a.tasks or sorted(p.name for p in (HERE / "tasks").iterdir() if p.is_dir())
    first = True
    for r in range(1, a.repeats + 1):
        for t in tasks:
            if not first and a.delay:
                time.sleep(a.delay)
            first = False
            rec = one_run(a.agent, a.model, t, r, a.timeout)
            print(f"{rec['finished_utc']} {a.agent} {a.model or '-'} {t} r{r}: "
                  f"{'PASS' if rec['passed'] else 'FAIL'} ({rec['pytest_summary']}) "
                  f"agent {rec['agent_seconds']}s, {rec['diff_lines']} diff lines, files {rec['files_changed']}")


if __name__ == "__main__":
    main()
