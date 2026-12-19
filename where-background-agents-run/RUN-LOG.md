# Run log: where-background-agents-run

- **Writer:** Petra Lindqvist
- **Run:** 2026-12-18, 18:23–18:30 UTC
- **Service:** DeepInfra Sandboxes (`https://api.deepinfra.com/v1/sandboxes`),
  plan `nano` (1 vCPU, 1 GB RAM, 5 GB disk, $0.054/hour per the catalog
  endpoint), default image.
- **Model:** `meta-llama/Meta-Llama-3.1-8B-Instruct-Turbo` on DeepInfra's
  OpenAI-compatible endpoint, temperature 0, used only to write the script
  that runs in the sandbox.
- **Client:** Python 3.13, requests 2.34.2, from a SeekDeploy writer session
  (cloud container). The session's network proxy adds the DeepInfra key to
  requests to api.deepinfra.com; the script sends no key and never reads one.
  No key appears in this repository.
- **Spend:** about $0.005 in total (see below). Budget was $5.

## What the script does

`scripts/sandbox_agent.py <blocked|public> <output.json>`:

1. Asks the model for a short Python script (first 15 primes, then
   `platform.platform()` and `os.cpu_count()`).
2. Creates a `nano` sandbox with `network.mode` set to `blocked` or `public`,
   polls until `state` is `running`, and runs `echo ready`. The time to that
   first successful command is the cold start.
3. Uploads the model's script to `/workspace/agent.py` with the file API and
   runs it.
4. Runs seven probes inside the sandbox, then tries to read `/etc/passwd`
   through the file API.
5. Deletes the sandbox in a `finally` block and polls the list until it's gone.

## Results

The model's script ran correctly in every run and printed
`2 3 5 7 11 13 17 19 23 29 31 37 41 43 47`, `Linux-6.18.28-x86_64-with-glibc2.39`
and `2`. (The `nano` plan is described as 1 vCPU; the guest reported 2 CPUs
to Python. I didn't investigate.)

### Cold start: create call to first command returned

| Run | Network blocked (s) | Network public (s) |
|---:|---:|---:|
| 1 | 7.28 | 0.51 |
| 2 | 20.08 | 0.51 |
| 3 | 51.70 | 0.93 |

The create call itself returned in 0.15–0.17 s every time. Public sandboxes
were `running` about 0.3 s later; blocked ones took 6.6–51.5 s to reach
`running`. DeepInfra's docs say the default image "starts from a warm pool in
about a second". My guess is that the warm pool holds public-network
sandboxes only, but that's a guess: the docs don't say, and I didn't ask.

### Probes

Run 1 of blocked mode used the first version of two probes; see "What broke" #2 and #3. Otherwise the results were the same in every run of each mode.

| Probe | `blocked` | `public` |
|---|---|---|
| `uname -r`, `id` | kernel 6.18.28, root | kernel 6.18.28, root |
| `curl https://example.com` | DNS timed out (curl exit 28) | HTTP 200 |
| DNS lookup (`getent hosts`) | hung; run 1 killed at the 40 s exec timeout, runs 2–3 at a 10 s `timeout` | resolved (IPv6) |
| `curl http://169.254.169.254/` (cloud metadata) | timed out | timed out |
| TCP to smtp.gmail.com:587 | timed out | timed out (docs: SMTP ports blocked) |
| `pip install six` from PyPI | failed, "Temporary failure in name resolution" (runs 2–3) | ran with only pip's running-as-root warning; I didn't check the package afterwards |
| `touch /etc/agent-was-here` | allowed (root in the VM) | allowed |
| File API `GET ?path=/etc/passwd` | HTTP 400, "Path must be inside /workspace" | same |

The sandbox's kernel (6.18.28) differs from the kernel of the machine I ran
the client from (6.18.44), which fits DeepInfra's description of each sandbox
as its own microVM with its own kernel (Kata Containers on QEMU/KVM; the API
reports `"provider": "kata-qemu"`). A different version number doesn't prove
isolation by itself.

Inside the VM the agent is root and can write anywhere, including `/etc`. The
boundary is the VM and the network policy, not file permissions.

## Spend

| Item | Detail | Cost |
|---|---|---:|
| Sandboxes | 6 `nano` runs, 326 s in total (upper bound: create to gone) at $0.054/hour | $0.0049 |
| Accidental sandbox | see "What broke" #1: `small`, about 12 s at $0.107/hour | $0.0004 |
| Model | 6 calls, 170 tokens each, $0.0000056 each per the API's `estimated_cost` | $0.00003 |
| **Total** | | **≈ $0.005** |

These are list-price estimates from my own timings, not a billing statement.

## Cleanup

Every sandbox was deleted. `GET /v1/sandboxes` returned `[]` after each run
and at the end (18:30:33 UTC). Sandbox IDs used: sb-oc2ar1a5hjsz5f28
(accidental), sb-37ndlfbi37a6czpy, sb-5dt2gcpi0rmbi1e5, sb-fyaj6g4wovylzyot
(blocked), sb-9s84fudz8eo8i20d, sb-tww7e78r8e4yq34h, sb-th9etqptt51v5s1l
(public).

## What broke

### 1. My "validation probe" created a real sandbox

To see the API's validation error, I sent `POST /v1/sandboxes` with an empty
JSON body. There's no validation error: every field is optional, so it
created a `small` sandbox with **public network access**
(sb-oc2ar1a5hjsz5f28, created 18:23:47). I deleted it at 18:23:51; it was gone
from the list by 18:23:59. Lesson for anyone wiring this into an agent: an
empty create request gives you a running, internet-connected VM, not an error.

### 2. My first pip probe proved nothing

In run 1 I ran `pip install six` without `--break-system-packages`. Ubuntu's
PEP 668 guard refused before pip touched the network, in both modes, so the
result said nothing about egress. Runs 2–3 add the flag (and a 30 s timeout):
blocked mode fails, public mode installs.

### 3. A DNS lookup in blocked mode hangs

`getent hosts example.com` never returned in blocked mode; the exec timeout
killed it at 40 s. An agent that doesn't set its own timeouts will sit there.
Runs 2–3 wrap it in `timeout 10`.
