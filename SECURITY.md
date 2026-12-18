# Security review and privacy

SkillVeer checks agent skill packages for risk indicators and reports tool requests that differ from the owner's agreement. It does not enforce access, monitor network traffic or certify the device as safe.

## Investigating an alert

1. Check the skill version and coverage first. A `GAP` means the evidence is incomplete. If a package changed, compare it with the last reviewed copy before deciding whether to approve the new one.
2. Compare the request with the allowed tools, paths and required steps. In `watch --json`, link a `result` to the original request using `request_line`. A `blocked` result does not erase an alert. A missing result does not establish whether the action happened.
3. Check the host's own records privately before drawing conclusions. If a scan points to credentials and networking in the same file, investigate the code without executing it. The match alone does not establish a transfer.

## Trust boundaries

SkillVeer trusts the owner of the policy, the interpreter, the event producer and the copy of the monitor being run. Never let the target skill control these inputs. Keep the host's permission prompts and isolation in place.

The [example policy](examples/review.json) covers the entire `src/` subtree. A request for `.env` at the project root is outside that scope, but `src/.env` is inside it. The monitor checks logical paths, not file contents. Keep secrets outside approved roots and restrict access in the host.

Use a stable, unpacked local copy. Do not run untrusted packages as part of inspection. Static matches may be detection patterns or documentation; a clean result does not establish safety. File checks do not guarantee an atomic snapshot, particularly on Windows. A changed or incomplete scan needs review.

## Reporting a problem

Do not publish any real report, trace, file path, policy, secret or personal data. Even filtered metadata can identify a project. The monitor never needs full arguments, tool responses or file contents. Neither portable script submits reports to an external service.

For sensitive issues, use GitHub private vulnerability reporting if available on the repository. Otherwise open a minimal issue asking for a private channel, without technical details or sensitive material. For an ordinary bug, provide a small synthetic reproduction and your platform and version.
