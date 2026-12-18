![SkillVeer: a read follows the agreement, a write branches off and triggers an alert](docs/trace.svg)

[العربية](README.ar.md) · [Agent skill](skills/skillveer/SKILL.md) · [Event format](skills/skillveer/references/events.md) · [Tests](.github/workflows/verify.yml) · [MIT](LICENSE)

# Security review for agent skills

You approved a code review limited to `src/`. The agent asks to read `.env` at the project root. **SkillVeer flags the request as `outside_scope`** without printing the path or reading the file.

SkillVeer compares the tool requests your host reports with the rules you approved for that version of the skill. It alerts on unexpected tools, writes, paths and skipped steps. **It does not block execution.** You can stream events or replay a trace.

Before use, you can also [scan the skill package](skills/skillveer/references/review.md) locally for risky instructions without running its scripts.

## See the difference between a request and a result

Use Python 3.9 or newer. [Download the ZIP](https://github.com/H0777/skillveer/archive/refs/heads/main.zip) and open the extracted folder, or clone with Git. No extra packages or API keys required.

```sh
git clone https://github.com/H0777/skillveer.git
cd skillveer
python3 -ISB examples/host.py
```

On Windows, run `py -3 -ISB examples/host.py` from the same directory. The example creates a temporary workspace, loads a synthetic skill and reads one file. Watch lines 4 and 5:

```text
01  LOAD  review  observed
02  MATCH  review  read_file  within_agreement
03  RESULT  review  read_file  ok
04  ALERT  review  write_file  read_only
05  RESULT  review  write_file  ok
06  END  review  closed
SUMMARY  matches=1 alerts=1 gaps=0
Write verified in temporary workspace.
```

The [example host](examples/host.py) receives the alert **before** it writes. It then verifies the change and removes the temporary workspace. SkillVeer itself never performs the requested write.

## What a security finding means

| Evidence | What to check |
| --- | --- |
| A package mentions a credential store, tells the agent to override instructions, or contains a download-and-run command. | Inspect the flagged line in context. It might be a warning in the documentation. A static finding does not show that the command ran or that data left the machine. |
| A request violates your rules (`ALERT`). | Compare it with the approved task. Check the separate `RESULT` to see what the host reported. A successful write can still violate a read-only agreement. |
| The loaded package fingerprint changed (`GAP`). | Review the new copy before approving it. The previous agreement no longer covers this version. |

Keep reports private. A scan without findings is not a safety guarantee. See [security boundaries and reporting](SECURITY.md).

## Try it on your own terms

| I want to… | Start here |
| --- | --- |
| Review an unpacked skill before use | [Scan guide](skills/skillveer/references/review.md). Inspect a stationary local copy without executing its scripts. |
| Catch a change in behavior | [Review policy](examples/review.json) and [example trace](examples/drift.jsonl). Change the allowed tools, roots or order. |
| Connect my agent | [Event contract](skills/skillveer/references/events.md). Emit `load`, `request`, `result` and `end` events. |
| Use the skill in a compatible host | Review and copy the entire [skillveer directory](skills/skillveer) into a supported skills directory. Keep its scripts, references and license together. |

### Replay without touching a project

```sh
python3 -ISB skills/skillveer/scripts/skillveer.py watch --policy examples/review.json --events examples/drift.jsonl
```

The replay intentionally exits `1` for the write alert. Replace `drift.jsonl` with `match.jsonl` for an exit of `0`. Add `--json` for structured output, or omit `--events` to stream JSON Lines on stdin. The example IDs are synthetic.

To try the opening example, make a copy of [match.jsonl](examples/match.jsonl), change only the request path from `src/main.py` to `.env`, and pass the copy to `--events`. You should see `ALERT  review  read_file  outside_scope`. No real `.env` file is needed. The [sample policy](examples/review.json) allows reads anywhere under `src/`, so `src/.env` would match. Choose narrow roots that exclude sensitive files.

### Inspect a package and draft a policy

```sh
python3 -ISB skills/skillveer/scripts/bundle.py --root "/absolute/path/to/one-skill" --json
```

Review any findings and check `complete` first. Pass the complete single-skill report on stdin to `python3 -ISB skills/skillveer/scripts/skillveer.py draft`. The draft copies the location and package fingerprints. It starts with `approved: false`. Edit it outside the inspected package. Only approve a version after you review its files and intended behavior.

A missing policy, changed fingerprint or unfinished trace produces a coverage gap. `watch` returns `0` for matching requests, `1` for alerts, `2` for a usage error and `3` for gaps, even if alerts were also present. Always check the final summary.

## What works where

The [verification workflow](https://github.com/H0777/skillveer/actions/workflows/verify.yml) runs the portable scanner, monitor and demo on Linux, macOS and Windows with Python 3.13. Platform-specific filesystem tests can skip when a feature is unavailable. The monitor compares logical paths, so the language of the project does not matter. The host must resolve real paths, identify the loaded version and supply reliable results.

**Automatic capture is separate.** Copying `SKILL.md` does not install an interceptor. A separate experimental Hermes adapter targets one specific host build and is not included here. The portable CLI does not require Hermes. It sees only the events you send, cannot prove which skill caused them, and does not replace host permissions or a sandbox.

## Contribute

[Run the tests or propose an adapter](CONTRIBUTING.md). Small, synthetic traces that demonstrate missed alerts or false positives are especially useful. Never post a real scan, policy, transcript or credential. See [privacy and reporting](SECURITY.md).