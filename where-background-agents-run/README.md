# Where background agents run

The build behind ["Where background agents run"](https://seekanddeploy.io/news/where-background-agents-run).

A minimal agent sandbox on DeepInfra Sandboxes: a small model writes a Python
script, the script runs in a fresh microVM, and the run records the cold
start, the output, and what the sandbox lets the agent do (network egress,
cloud metadata, SMTP, writing outside the work directory, reading files
through the API). Then the sandbox is deleted and the list checked empty.

## Run it

Needs Python 3 with `requests`, and a DeepInfra API key with the
`compute:sandbox` scope sent as `Authorization: Bearer` to
`api.deepinfra.com`. The original run used a network proxy that adds the key,
so the script sends none; add the header in `requests` calls if you run it
directly. **It costs money**: about a tenth of a cent per run at the `nano`
price ($0.054/hour, per second).

```bash
python3 scripts/sandbox_agent.py blocked output/run-blocked-1.json
python3 scripts/sandbox_agent.py public  output/run-public-1.json
```

The script deletes its sandbox in a `finally` block. Check
`GET /v1/sandboxes` afterwards anyway.

## Files

- `scripts/sandbox_agent.py`: the whole build.
- `output/run-*.json`: three runs per network mode, with timings, the model's
  code, its output and every probe.
- `RUN-LOG.md`: results, spend, cleanup and what broke.
