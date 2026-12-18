# Contributing to SkillVeer

A helpful issue contains a small synthetic event stream, the rule you expected to fire and the observed reason code. Start with `examples/drift.jsonl`. Change one detail at a time. Do not attach actual traces, skill packages, reports or project files.

## Run locally

Use a fresh checkout with Python 3.9 or later. No development packages are required.

```sh
python3 -ISB -X utf8 -m unittest discover -s tests -v
python3 -ISB examples/host.py
```

On Windows substitute `py -3` for `python3`. Tests use disposable fixtures. Report the interpreter, OS, failed test names and any skips.

## Adding a host adapter

Keep host-specific imports outside the two portable scripts. Document exactly how the host sees a successful load and binds the snapshot. Show how you resolve paths and distinguish a completed read from a redacted view. Never infer approval from the first trace, and never let monitored content set its own policy.

Add fixtures for one valid operation, one violation, a failed or cancelled result, a missing event and two concurrent scopes. Verify the alert reaches the correct local recipient without granting or blocking the host operation. Cover upgrade and unload behavior. An adapter tested for one host version must say so.

Keep pull requests small. Include the test command and results, update both introductions if behavior changes, and explain which data leaves the machine, if any. Please discuss any proposed network dependency before implementing it.
