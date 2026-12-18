# Contributing to SkillVeer

A helpful issue contains a small synthetic event stream, the rule you expected to fire and the observed reason code. Start with `examples/drift.jsonl`. Change one detail at a time. Do not attach actual traces, skill packages, reports or project files.

## Run locally

Use a fresh checkout with Python 3.9 or later. No development packages are required.

```sh
python3 -ISB -X utf8 -m unittest discover -s tests -v
python3 -ISB examples/host.py
```

On Windows substitute `py -3` for `python3`. Tests use disposable fixtures. Report the interpreter, OS, failed test names and any skips.

## Compatibility checks

Scope release decisions to the [portable interface](docs/compatibility.md). The core does not require a trial of every OS, installer, native binary, container or live agent. Keep the [descriptor](docs/compatibility.json) aligned with the documented requirements, outside the pinned instruction directory. Its `target_release` is not the installed version.

For release notes, state the component, version, environment and step covered. Use **targeted** for untried environments. Keep known failures visible and resolve or exclude the affected scope rather than reporting success. This distinction does not waive security checks or change CI.

Use the [build guide](docs/build.md) to exercise an archive from outside its checkout. Keep the pre-existing v1 path behavior, minimum Python, explicit scopes, JSON keys, exit codes and no-install/no-execution checks in the matrix. When changing a policy default, test both accepted requests and false matches. Do not run network-dependent checks as part of the offline runtime suite.

## Changing the instructions

Keep `skills/skillveer` text-only, with no installer, script, hidden payload or activation hook. Review the complete change before updating any hashes in `engine/sv_doctor.py` (`INSTRUCTIONS`). Calculate SHA-256 over the six exact files, including LF endings. Do not auto-refresh pins during build or installation. Test the installed copy with `doctor --skill`, including one altered reference. A release must update the version in the instructions, engine, examples where applicable and tests together. Check `tools/build.py kit` from a clean checkout, then run the kit outside the repository. For an independent host test use an empty private profile and the normal host security decision. Do not load an old, refused bundle through another route.

## Adding a host adapter

Keep host-specific imports outside the portable scanner and monitor. Document exactly how the host sees a successful load and binds the snapshot. Show how you resolve paths and distinguish a completed read from a redacted view. Never infer approval from the first trace, and never let monitored content set its own policy.

Add fixtures for one valid operation, one violation, a failed or cancelled result, a missing event and two concurrent scopes. Verify the alert reaches the correct local recipient without granting or blocking the host operation. Cover upgrade and unload behavior. An adapter tested for one host version must say so.

Keep pull requests small. Include the test command and results, update both introductions if behavior changes, and explain which data leaves the machine, if any. Please discuss any proposed network dependency before implementing it.
