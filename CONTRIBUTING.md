# Contributing

Thanks for helping improve Blib Houdini Bridge. This project is intentionally
small and bridge-only: keep changes scoped to the local Houdini control layer,
CLI, MCP adapter, release tools, and tests in this repository.

## Development Setup

Install from the repository root:

```powershell
python -m pip install -e .
```

Run the unit test gate:

```powershell
python -B -m unittest discover -s tests
```

Check a fresh candidate before opening a pull request. Choose unused output
paths outside the source tree. The [release guide](docs/BRIDGE_ONLY_RELEASE.md)
also covers compatibility and isolated GUI checks.

```powershell
python -B tools/build_bridge_candidate.py --output ../bridge-check.zip --extract-to ../bridge-check
python -B ../bridge-check/tools/validate_bridge_release.py --public --strict
```

## Live Houdini Smoke

For changes that affect the shelf, CLI, MCP adapter, command protocol, or
workflow proof artifacts, also run a live Houdini smoke:

```powershell
python tools\write_houdini_package.py --output Blib_Houdini_Bridge.local.json
python tools\acceptance_smoke.py
python tools\acceptance_smoke.py --include-write
python scripts\cli\blib_hou.py edit-mode status
```

After a write smoke, confirm edit mode is back to read mode.

## Safety Rules

- Keep custom Python behind the host's editable mode. Submitted Python runs
  with Houdini process privileges. Keep direct shell, package installation,
  HIP save/load and unrestricted file commands off the public RPC surface.
- Preserve HTTP compatibility and never replay a write after a lost reply.
- Keep high-risk graph edits behind review, validation, run, and verification.
- Do not print, commit, or paste bridge session tokens.
- Do not commit production HIP paths, client names, private file paths, or local
  workflow evidence.
- Keep `bridge/` independent from the larger Blib Tools package.

## Pull Request Checklist

- Unit tests pass.
- Public strict release validation passes.
- New commands have protocol metadata, tests, and safety documentation.
- User-facing docs are updated when CLI, MCP, install, or release behavior
  changes.
- The release candidate excludes local caches, credentials and workflow artifacts.
