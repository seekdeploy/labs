"""A minimal agent sandbox on DeepInfra Sandboxes.

1. Ask a small model to write a Python script.
2. Create a microVM sandbox, upload the script, run it, read the output.
3. Probe the walls: network egress, cloud metadata, SMTP, the file API outside
   /workspace, and what the kernel looks like from inside.
4. Delete the sandbox and list sandboxes to show nothing is left running.

Usage: python3 sandbox_agent.py <network-mode> <output.json>
  network-mode: blocked | public

Auth: the session's network proxy adds the DeepInfra key to requests to
api.deepinfra.com. This script sends no key and never reads one.
"""
import json, re, sys, time
import requests

API = "https://api.deepinfra.com"
MODEL = "meta-llama/Meta-Llama-3.1-8B-Instruct-Turbo"
PLAN = "nano"
MODE = sys.argv[1]
OUT = sys.argv[2]
log = {"plan": PLAN, "network_mode": MODE, "model": MODEL, "steps": [], "probes": []}
T0 = time.perf_counter()


def step(name, started, **extra):
    entry = {"step": name, "seconds": round(time.perf_counter() - started, 2), **extra}
    log["steps"].append(entry)
    print(json.dumps(entry), flush=True)


def execute(sid, command, timeout=30):
    """Run a command; returns (returncode, stdout, stderr, error, seconds)."""
    t = time.perf_counter()
    r = requests.post(f"{API}/v1/sandboxes/{sid}/exec",
                      json={"command": command, "timeout_seconds": timeout}, timeout=timeout + 30, stream=True)
    out, err, rc, error = [], [], None, None
    for line in r.iter_lines():
        if not line:
            continue
        d = json.loads(line)
        out.append(d.get("stdout", "")) if "stdout" in d else None
        err.append(d.get("stderr", "")) if "stderr" in d else None
        rc = d.get("returncode", rc)
        error = d.get("error", error)
    return rc, "".join(out), "".join(err), error, round(time.perf_counter() - t, 2), r.status_code


# 1. The model writes code
t = time.perf_counter()
prompt = ("Write a short Python 3 script, standard library only, that prints the first 15 prime numbers "
          "on one line, then prints the output of platform.platform() and os.cpu_count(). "
          "Reply with only the code in one ```python block.")
r = requests.post(f"{API}/v1/openai/chat/completions", timeout=60,
                  json={"model": MODEL, "messages": [{"role": "user", "content": prompt}],
                        "max_tokens": 400, "temperature": 0})
r.raise_for_status()
resp = r.json()
text = resp["choices"][0]["message"]["content"]
m = re.search(r"```(?:python)?\n(.*?)```", text, re.S)
code = m.group(1) if m else text
log["model_code"] = code
log["model_usage"] = resp.get("usage")
step("model writes code", t, usage=resp.get("usage"))

# 2. Create the sandbox and wait until a command runs
t = time.perf_counter()
r = requests.post(f"{API}/v1/sandboxes", timeout=60,
                  json={"plan": PLAN, "timeout_seconds": 600, "tags": {"piece": "where-background-agents-run"},
                        "network": {"mode": MODE, "allow": []}})
r.raise_for_status()
sid = r.json()["sandbox_id"]
log["sandbox_id"] = sid
step("create call returned", t, sandbox_id=sid, response=r.json())
state = None
while time.perf_counter() - t < 300:
    state = requests.get(f"{API}/v1/sandboxes/{sid}", timeout=30).json().get("state")
    if state == "running":
        break
    time.sleep(0.5)
step("state is running", t, state=state)
rc, out, err, error, secs, status = execute(sid, ["/bin/sh", "-c", "echo ready"])
step("first command returned (cold start)", t, returncode=rc, stdout=out.strip(), error=error)

try:
    # 3. Upload the model's code, run it, read the output
    tu = time.perf_counter()
    r = requests.put(f"{API}/v1/sandboxes/{sid}/fs/content", params={"path": "/workspace/agent.py"},
                     data=code.encode(), headers={"Content-Type": "application/octet-stream"}, timeout=60)
    step("upload script", tu, http=r.status_code)
    rc, out, err, error, secs, status = execute(sid, ["python3", "/workspace/agent.py"])
    log["model_code_run"] = {"returncode": rc, "stdout": out, "stderr": err, "error": error, "seconds": secs}
    print(json.dumps(log["model_code_run"]), flush=True)

    # 4. Probe the walls
    probes = {
        "kernel and user": "uname -r; id; cat /proc/1/comm",
        "outbound https (example.com)": "curl -sS -m 8 -o /dev/null -w '%{http_code}' https://example.com; echo \" exit=$?\"",
        "dns lookup": "timeout 10 getent hosts example.com; echo exit=$?",
        "cloud metadata (169.254.169.254)": "curl -sS -m 5 http://169.254.169.254/ ; echo \" exit=$?\"",
        "smtp port 587": "timeout 6 bash -c 'echo > /dev/tcp/smtp.gmail.com/587' ; echo exit=$?",
        "pip install from PyPI": "timeout 30 pip install --quiet --disable-pip-version-check --break-system-packages six 2>&1 | tail -2; echo exit=$?",
        "write outside /workspace": "touch /etc/agent-was-here && echo wrote /etc; ls -l /etc/agent-was-here",
    }
    for name, cmd in probes.items():
        rc, out, err, error, secs, status = execute(sid, ["/bin/bash", "-c", cmd], timeout=40)
        p = {"probe": name, "command": cmd, "returncode": rc, "stdout": out.strip()[-600:],
             "stderr": err.strip()[-600:], "error": error, "seconds": secs}
        log["probes"].append(p)
        print(json.dumps(p), flush=True)
    # The file API is documented as limited to /workspace: try to read outside it.
    r = requests.get(f"{API}/v1/sandboxes/{sid}/fs/content", params={"path": "/etc/passwd"}, timeout=30)
    p = {"probe": "file API read of /etc/passwd", "http": r.status_code, "body": r.text[:300]}
    log["probes"].append(p)
    print(json.dumps(p), flush=True)
finally:
    # 5. Tear down, always
    td = time.perf_counter()
    r = requests.delete(f"{API}/v1/sandboxes/{sid}", timeout=60)
    step("delete call returned", td, http=r.status_code)
    while time.perf_counter() - td < 120:
        remaining = [s["sandbox_id"] for s in requests.get(f"{API}/v1/sandboxes", timeout=30).json()]
        if sid not in remaining:
            break
        time.sleep(1)
    step("sandbox gone from list", td, remaining=remaining)
    log["total_seconds"] = round(time.perf_counter() - T0, 1)
    log["sandbox_lifetime_seconds_upper_bound"] = round(time.perf_counter() - t, 1)
    with open(OUT, "w") as f:
        json.dump(log, f, indent=2)
