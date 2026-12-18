# Integrating SkillVeer

`watch` consumes UTF-8 JSON Lines from a file or standard input. One process can handle interleaved runs. Each run represents **one observed use of one skill**. Choose a new opaque `run` token per activation, including after a reload. The host owns activation, routing, file resolution and permissions. A trace is evidence supplied by that host, not an authenticated record. If a request is ambiguous, compare it separately with each applicable run and disclose the ambiguity. Never credit an unknown caller.

## Write the agreement first

Keep this file outside the inspected package and its writable directories. Use a local path under the owner's control. The monitor reads it once at startup; it does not enforce file ownership. Restart it after any change. Each label and each location must be unique. This is an **unapproved** editing example with synthetic identifiers:

```json
{
  "version": 1,
  "contracts": [{
    "label": "editor",
    "approved": false,
    "location": "1111111111111111111111111111111111111111111111111111111111111111",
    "sha256": "2222222222222222222222222222222222222222222222222222222222222222",
    "allow": ["search_files", "read_file", "patch"],
    "read": ["src", "tests"],
    "write": ["src"],
    "read_before_write": true,
    "sequence": ["search_files", "read_file", "patch"]
  }]
}
```

A complete single-skill scan can seed a draft. Pipe its JSON to `skillveer.py draft`. This copies only identity fields, not findings or trust. Check the scanner's own exit separately: a complete review or urgent finding can still produce an unapproved draft. Review the actual files and intended work. Only the owner should set `approved` to `true`.

For `bundle.py`, map `skills[0].id` to `location` and `skills[0].sha256` to `sha256`. These IDs are lowercase hex strings of length 64. Use the **observed** package identity for every load, never echo the policy by default. The scanner fingerprints file paths, permission bits and original bytes. Moving the package changes its location ID. Line endings and permissions can vary between checkouts. Custom producers may supply an independent, consistent identity scheme for their own policies, as in the embedded example. Never mix schemes.

| Field | Rule |
| --- | --- |
| `label` | Safe display name: a lowercase letter followed by up to 30 lowercase letters, digits or hyphens. Do not use private names. |
| `allow` | Nonempty selection from `read_file`, `search_files`, `write_file`, `patch`, `clarify`, `list_skills`, `describe_tool`, `todo_list`. Other tools always alert. Map by semantics, not spelling. Never map a shell command to a file tool. |
| `read`, `write` | Zero to 16 logical roots. Supply at least one for each enabled file operation group, otherwise an empty list. A request must name the root exactly or a descendant. |
| `sequence` | Empty or 2 to 8 distinct allowed tools. Each milestone must start in order and finish successfully. An early request alerts and cannot count retroactively. Already completed steps may repeat. Non-milestone tools are optional. Unfinished sequences at `end` are gaps. |
| `read_before_write` | Boolean. Requires `read_file` and a writer, with all write roots inside read roots. The separate full-read rule below also applies to repeated writes. |

All fields are required. Lists contain no duplicates. Use one to 128 contracts. JSON keys may not repeat. The policy and event vocabulary are intentionally small.

## Emit these four events

Each line below is a separate JSON object. The identifiers and events are synthetic. This example uses the review agreement from the repository, **not** the disabled editing example above.

```jsonl
{"event":"load","run":"sample","location":"1111111111111111111111111111111111111111111111111111111111111111","sha256":"2222222222222222222222222222222222222222222222222222222222222222"}
{"event":"request","run":"sample","call":"a","tool":"read_file","path":"src/main.py"}
{"event":"result","run":"sample","call":"a","outcome":"ok","complete":true}
{"event":"request","run":"sample","call":"b","tool":"write_file","path":"src/main.py"}
{"event":"result","run":"sample","call":"b","outcome":"ok"}
{"event":"end","run":"sample"}
```

1. `load`: emit only after the host has observed a successful load. Bind an immutable package snapshot to its location and digest. An absent, unapproved or changed agreement yields a gap. The monitor never learns trust from the stream.
2. `request`: emit before executing the tool. Send a unique `call` within that run, a `tool`, and one `path` for file tools. `path` is not accepted for other tools. Omit raw content, arguments and credentials. For multi-file actions emit one associated pair per target, or leave the path out to signal uncertain scope. No path means no match for a file request.
3. `result`: supply that same `run` and `call`, with `outcome` set to `ok`, `error`, `blocked`, `cancelled`, `timed_out` or `undelivered`. Only `ok` advances a milestone, and only after host-specific success. For example, skipping a question is not a successful clarification. Unknown results must not become `ok`: terminate the incomplete trace so it reports a gap. `complete` is an optional boolean for `read_file` results only.
4. `end`: close the run once. Missing results, an empty run, reusing IDs, or open runs at EOF prevent a clean report. Never reuse the same `run` in one stream. Do not send requests that started before the load.

`run`, `call` and `tool` are 1–80 ASCII letters, digits or `_.:-`. The output contains only verdicts, line numbers, fixed reason codes, owner labels and known tool names (otherwise `other_tool`). In JSON output, `request_line` on a result points to its original request, even when two calls finish in reverse order. Use JSON for concurrent calls. No raw responses belong in this protocol. For a trusted custom producer, map file names and tool results before sending them. Never let the inspected package supply that mapping.

### Paths and revisions

Send **logical, resolved, project-relative paths**. Use case-sensitive NFC names and forward slashes on all platforms. No absolute paths, empty components, dot segments, control characters, expansion characters, trailing dots, outer spaces or reserved device names. The engine limits paths to 1,024 characters and components to 255. See `path_ok` in [the monitor](../scripts/skillveer.py) for the exact filter. It compares strings, not files. Resolve aliases, case, links, mounts and the actual backend at the host. Reject uncertain paths instead of stripping a prefix to make them fit.

With `read_before_write`, provide `revision` on `read_file`, `write_file` and `patch` requests: a lowercase 64-character SHA-256 fingerprint for the exact file version **before** the operation. The host must distinguish replacements and verify that the version read is the one requested. Only an eligible read completed with `outcome: ok` and `complete: true` gives credit. Never send `true` for a partial, redacted, transformed, stale or unverifiable view. The sequence rule on its own tracks successful operations, not full-file coverage.

Each write request consumes the same-path proof and invalidates pending reads of that path, even if the host later blocks it. An unresolvable write or an unknown tool clears all read proofs for that run. A new file without prior proof will trigger `read_required`. The engine cannot detect a dishonest or lossy producer, infer causality or prevent a race in the underlying filesystem.

## Consume output without granting access

`watch --json` flushes one record per observation. An `end` may also produce gaps. An invalid event shape stops the stream rather than reusing stale evidence. A load without a matching approved agreement creates an unbound run. Its events produce gaps, never matches. The monitor does not pair calls or enforce the pending-call limit for that run. Other runs can continue, but the stream exits `3`. Always drain stdout and check the final `summary` **and** exit status. A simple example may read one answer synchronously for valid inputs. A production adapter must drain continuously and handle timeouts, process failure and multiple records per event. Do not connect the monitor to the host's authorization decision.

| Exit | Meaning |
| --- | --- |
| `0` | Observed requests matched. This says nothing about unreported activity or the success of optional tools. |
| `1` | One or more alerts and no known gap. |
| `2` | Incorrect command line. |
| `3` | Invalid input or incomplete coverage. May also include alerts. |

Limits: 256 KiB policy, 8 KiB per event including its newline, 16 MiB and 65,536 lines per stream, 128 concurrent runs and 128 pending calls per run with an approved, matching agreement. Close and rotate between complete runs before exceeding a limit. Inputs must be stable local files or a bounded stream from a trusted producer. Keep policies, reports and traces private.
