# SkillVeer 0.4.0 · Run, build and verify

Use the source at tag `v0.4.0` for this release. The build registers no hooks. Only an explicit [host install command](live.md) creates project configuration. Never package a local trace, policy, credential, environment or scanner report. Start with a reviewed, complete source tree and use a new output directory each time.

## Wheel

Run `python3 -ISB tools/build.py wheel --out out/wheel` in a trusted source checkout. This builds a deterministic, dependency-free Python 3 wheel including the six instruction files. Test in a fresh virtual environment with `python -m pip install --no-index --no-deps out/wheel/skillveer-0.4.0-py3-none-any.whl`, then run `skillveer demo`. Remove managed hooks before uninstalling the wheel. Release installation links include the wheel digest.

## First-use kit

```sh
python3 -ISB tools/build.py kit --out out/kit
python3 -ISB tools/smoke.py out/kit/skillveer.pyz
```

The kit builder checks the instruction pins first. It creates a new folder, not an installation. Keep the engine outside the skill folder. Read [the starter guide](start.md) and [the host matrix](install.md). To package the instructions alone, include only the six regular files under `skills/skillveer` with their relative names and the `skillveer` parent. Never package a local project installation, generated lockfile, or installer metadata.

## Pick one distribution

| Distribution | Run from a terminal | Requirement |
| --- | --- | --- |
| Source | `python3 -ISB engine/skillveer.py doctor` | Python 3.9+, standard library only. Keep the six scripts together. |
| Starter kit | `python3 -ISB out/kit/skillveer.pyz doctor` | Python 3.9+. Includes instructions as a separate directory. |
| Portable archive | `python3 -ISB out/portable/skillveer.pyz doctor` | Python 3.9+, no package installation. A `.pyz` is not a native executable. |
| Native test build | `./out/native/skillveer doctor` | Matching OS and architecture; Python is bundled. On Windows use `out\native\skillveer.exe`. |
| Container | See below | Docker with a compatible Linux image. Bind only review copies, read-only. |

Use `py -3` instead of `python3` on Windows. Add `--lang ar` or `--lang es` to a report command for translated summaries. Do not use elevation, bypass OS protections or open an untrusted build. If a native build is rejected, use the Python source instead. Source and archive need no network, account, or build dependencies to run.

## Portable archive and offline verification

Run these commands at the repository root. The archive contains only the CLI, its four helpers and the MIT license. Samples and documents remain in the source ZIP. `tools/smoke.py` uses disposable fixtures, checks all six commands and validates the expected alert as well as the matching case.

```sh
python3 -ISB -X utf8 -m unittest discover -s tests -v
python3 -ISB examples/shared_review.py
python3 -ISB tools/build.py portable --out out/portable
python3 -ISB tools/smoke.py out/portable/skillveer.pyz
python3 -ISB out/portable/skillveer.pyz doctor --lang ar
```

## Optional native build

Build on each target separately in a fresh CPython 3.14 virtual environment. The build requires the pinned wheels in [freeze-requirements.txt](../tools/freeze-requirements.txt); these are not dependencies of the source CLI. The install step connects to PyPI unless you provide `--no-index --find-links` with a trusted local wheelhouse. Review the pins before installing. There is no automatic installer or upload.

```sh
python3.14 -IB -m venv .venv
.venv/bin/python -IB -m pip --isolated install --only-binary=:all: --require-hashes -r tools/freeze-requirements.txt
.venv/bin/python -IB -m pip --isolated check
.venv/bin/python -IB tools/build.py native --out out/native
python3 -ISB tools/smoke.py out/native/skillveer
```

On Windows, create the environment with `py -3.14 -IB -m venv .venv`; replace `.venv/bin/python` with `.venv\Scripts\python.exe` and use `py -3 -ISB tools/smoke.py out\native\skillveer.exe`. The native program unpacks its runtime in a temporary folder; run unprivileged. Keep the runtime and bootloader license files with the executable. Before public distribution review bundled libraries and notices on each target, then sign and verify the actual artifact. No notarization or publisher signature is asserted by this build script.

## Optional Linux container

Use a Linux builder that supports `COPY --chmod` (Dockerfile syntax 1.2 or newer).[30] The recipe creates the examples directory separately, then sets the ten files inside the image to `0644` so user `65532:65532` can read them even when a private extraction creates `0600` files. Do not change permissions on your local source. The container job restricts its own disposable checkout before building and running both checks below. It does not change the runtime user.

The recipe uses a digest-pinned base and an allowlist. Obtaining the base may require network access. No package installs are run. This example uses only synthetic inputs and no host mounts.

```sh
docker build --network=none -t skillveer-check .
docker run --rm --network=none --read-only --cap-drop=ALL --security-opt=no-new-privileges skillveer-check doctor --json
docker run --rm --network=none --read-only --cap-drop=ALL --security-opt=no-new-privileges skillveer-check watch --policy examples/review.json --events examples/match.jsonl
```

A container sees its own runtime and paths, **not** the host's installed agents. Never mount the Docker socket, your entire home directory or live credentials. Re-review a moved bundle; its scanner location is not portable.

## Test targets, not certification

The [workflow](../.github/workflows/verify.yml) targets Python 3.13 and 3.14 on Linux x64, macOS ARM64 and Windows x64, plus Python 3.9 on Ubuntu 24.04, and Python 3.14 on Linux ARM64, Windows ARM64 and macOS Intel. Python 3.9 is a compatibility floor, not the recommended build runtime. A separate job exercises Docker. Native builds are opt-in via manual workflow dispatch. No release assets are published by this workflow. Check the exact commit, job statuses and number of skipped tests before reporting support. A mobile project can be reviewed on a development computer; this is not an Android or iOS app.

Reference: [runner labels](https://docs.github.com/en/actions/reference/runners/github-hosted-runners), [Python archives](https://docs.python.org/3/library/zipapp.html), [PyInstaller operation](https://pyinstaller.org/en/stable/operating-mode.html) and [license](https://pyinstaller.org/en/stable/license.html).

## Sources

[30] https://docs.docker.com/reference/dockerfile — Dockerfile reference: COPY modes and ownership
