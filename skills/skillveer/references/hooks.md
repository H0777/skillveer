# Hook observations

## Live project alerts in 0.4.0

With explicit owner setup, Claude Code reports PreToolUse, PostToolUse and PostToolUseFailure. Gemini CLI reports BeforeTool and AfterTool. Both can report session start. These are project-wide notices, independent of the offline importer below. Review host trust, project scope and callback visibility separately. A missing callback gives no evidence. Reads use name hints only. All shell requests, writes and unknown tools require review. The optional alerts-only profile omits ordinary read notices and response notices. No commands or arguments are included in notices. Do not infer a skill identity, permission or verified outcome. Never install hooks as part of a package review.

## Local Codex alerts

With separate owner setup, Codex calls the external engine for project tool requests. Its fixed profile flags patches, terminals and unrecognized tools. A response notice cannot establish success. These callbacks do not identify a skill or prove that a version was loaded. Do not associate them with a particular skill or convert them into a trusted trace. Keep host approval separate. A configured file or a session-start notice alone cannot prove tool coverage.

## Offline observations

`adapt` checks a **sanitized projection** from a trusted, owner-controlled producer. It is not a live hook handler. It does not install hooks, query agents, run tools, grant permissions or block requests. Do not pipe raw hook payloads or transcripts into it. Only synthetic traces have been tested, not live host versions.

## What the producer must observe

Claude Code documents a tool-use ID; Gemini CLI's documented tool-hook input does not promise the same field. Neither schema establishes the SkillVeer package identity or which skill caused a request.[1][2]

1. Observe a successful skill load. Bind the actual location and immutable snapshot digest using the [event contract](events.md). Never copy identity from the policy or approve a version from observations. Assign a fresh `run` per activation, including reloads. A session ID is not a skill activation.
2. Route each observed request to its actual run, assign a unique `call` within that run and correlate its result independently of order. Do not guess from the last tool name or path. Preserve interleaving and record unsuccessful attempts too.
3. Verify the tool is the named built-in, not a same-named extension. Resolve the effective target against the actual project, accounting for rewrites, aliases, links, mounts and case. Supply the observed project-relative path on **both** sides. Never strip prefixes, copy a prior path over a changed target or rewrite a name to fit the policy.
4. Determine success or failure privately from the actual result. A callback alone does not establish success. If attribution, target or outcome is uncertain, report incomplete coverage. Never invent a missing observation. Close each run on unload; pending requests remain missing results.

## Exact JSON Lines schema

Use one host per stream. Each UTF-8 line is one object with **exactly** the listed fields. No duplicate keys or extra metadata. Keep traces private; exclude arguments, offsets, contents, commands, responses, error text, credentials and transcript paths.

| Record | Required keys and values |
| --- | --- |
| Load | `event: "load"`, `run`, `location`, `sha256`. Both identity fields are 64 lowercase hexadecimal characters each. |
| Before | `run`, `call`, `hook` |
| After | `run`, `call`, `hook`, `outcome` (at the top level) |
| End | `event: "end"`, `run` |

`run`, `call` and `tool_name` each match `[A-Za-z0-9_.:-]{1,80}` in full. Only load and end pass through unchanged. Normalized `request` and `result` records are not accepted here; use `watch` for those.

`hook` contains exactly `hook_event_name`, `tool_name` and `tool_input`. The names below are case-sensitive. The host references describe the original events and file tools; the wrapper, filters and outcome rules are SkillVeer's.[1][2][3]

| `--host` | Before | After and permitted `outcome` | Tool → normalized request |
| --- | --- | --- | --- |
| `claude` | `PreToolUse` | `PostToolUse`: `ok` only; `PostToolUseFailure`: failure only | `Read` → `read_file`, `Write` → `write_file`, `Edit` → `patch` |
| `gemini` | `BeforeTool` | `AfterTool`: `ok` or failure | `read_file` → `read_file`, `write_file` → `write_file`, `replace` → `patch` |

- A failure is one of `error`, `blocked`, `cancelled`, `timed_out`, `undelivered`. Use it only for an observed post event with that outcome. Do not synthesize a failure hook for a missing callback.
- For listed tools, `tool_input` is exactly `{"file_path":"src/main.py"}` with the actual resolved path substituted. Use the [portable path syntax](events.md#paths-and-revisions): printable NFC, case-sensitive, forward slashes, at most 1,024 characters and 255 per component. No leading `~`, absolute paths, dot segments or globs. Literal v2 route names such as `[slug]` are passed unchanged for the monitor to check under the selected policy.
- Every other tool, including shell tools, requires `tool_input: {}`. It becomes `other_tool` with no path and alerts under a bound agreement. Never recast a shell command as a file operation. Pairing still checks the **original** tool name, run, call and path.
- Neither `revision` nor `complete` is accepted or inferred. A successful read does not prove full-file delivery or satisfy `read_before_write`. Use `watch` with independently verified evidence when that proof is required.

## Replay and verify

Synthetic `examples/gemini.jsonl`:

```jsonl
{"event":"load","run":"sample","location":"1111111111111111111111111111111111111111111111111111111111111111","sha256":"2222222222222222222222222222222222222222222222222222222222222222"}
{"run":"sample","call":"a","hook":{"hook_event_name":"BeforeTool","tool_name":"read_file","tool_input":{"file_path":"src/main.py"}}}
{"run":"sample","call":"a","outcome":"ok","hook":{"hook_event_name":"AfterTool","tool_name":"read_file","tool_input":{"file_path":"src/main.py"}}}
{"event":"end","run":"sample"}
```

From a neutral directory, substitute the absolute path to the trusted checkout for `<repo>`:

```sh
python3 -ISB "<repo>/engine/skillveer.py" adapt --host gemini --events "<repo>/examples/gemini.jsonl" --policy "<repo>/examples/review.json" --json
python3 -ISB "<repo>/engine/skillveer.py" adapt --host claude --events "<repo>/examples/claude.jsonl" --policy "<repo>/examples/review.json" --json
```

Check the final summary and exit status. Gemini has one match, no alerts or gaps (exit `0`). Claude has one match, one `read_only` alert and no gaps (exit `1`); the write's `error` result does not erase its request. Use `request_line` to correlate results.

The [monitor limits](events.md) apply: 8 KiB per line including newline, 16 MiB and 65,536 lines per stream. The importer caps all runs, even unbound ones, at 128 active runs and 128 pending calls per run. A malformed or mismatched observation stops the stream with `invalid_stream`. Missing evidence or an unbound identity also means a gap (exit `3`), not a clean run.

## Sources

[1] <https://code.claude.com/docs/en/hooks> — Claude Code: Hooks reference

[2] <https://geminicli.com/docs/hooks/reference/> — Gemini CLI: Hooks reference

[3] <https://geminicli.com/docs/tools/file-system/> — Gemini CLI: File system tools reference
