# Blib Houdini Bridge release

Use this guide from the standalone **Bridge 0.4.0 source root**. The full
Blib Tools package already includes Bridge on **Blib AI → Bridge**. Its
installation package omits development tests and benchmark tools.

## Release boundary

The standalone release includes the Houdini service, its standalone shelf,
the `blib-hou` CLI and the `blib-hou-mcp` stdio adapter. Use
`tools/validate_bridge_release.py` for the required file list. The source
distribution includes both shelf definitions, the persistent transport in
`scripts/python/blib_hou_bridge/stream.py`, the HTTP compatibility path,
tests and acceptance tools.

Keep the [MCP guide](HOUDINI_MCP.md), [recovery guide](CONNECTION_RECOVERY.md),
[task guarantees](TASKS.md), [compatibility matrix](COMPATIBILITY.md),
[0.4 measurements](V04_PERFORMANCE.md) and [earlier baseline](BRIDGE_LATENCY.md)
together. Exclude unrelated production tools, HDA libraries, local credentials,
personal workflow artifacts, caches, backups and local skill mirrors.

## Install From Source

Clone or unpack the standalone release. From its root, install the Python
entry points and check the destination for the Houdini package.

```powershell
python -m pip install -e .
python tools/install_houdini_package.py --dry-run
```

If the destination is correct, run `python tools/install_houdini_package.py`.
Use `--packages-dir` to choose another Houdini version's packages directory.
For manual installation, generate a local package with the following command.

```powershell
python tools\write_houdini_package.py --output Blib_Houdini_Bridge.local.json
```

Copy the generated file to the intended Houdini packages directory as
`Blib_Houdini_Bridge.json`. The checked-in template needs an absolute
`BLIB_HOUDINI_BRIDGE` path on the receiving machine.

Restart Houdini and open **Blib Bridge → Bridge**. Bridge starts editable,
including Python. Enable **只读** for inspection and previews.

## CLI Smoke

With Houdini running and the Bridge shelf server started:

```powershell
blib-hou doctor
blib-hou status
blib-hou manifest
blib-hou scene-snapshot --path /obj
```

If several instances are live, use `blib-hou instances` and place
`--instance INSTANCE_ID` before each command. See [instance selection](CONNECTION_RECOVERY.md).

## MCP Smoke

For routine checks, run `blib-hou-mcp --connection` or read
`houdini://connection/current`. Use `--status` for the full diagnostic checks below.

Print a client config snippet:

```powershell
blib-hou-mcp --print-config
```

Check adapter readiness:

```powershell
blib-hou-mcp --status
```

Expected healthy state:

- `readiness.status` is `ready` or `degraded`.
- `safety.tool_policy_contract_ok` is `true`.
- `safety.token_exposed` is `false`.
- `scene_routing.available` is `true` when the current scene can be read.
- `success_gate.can_report_success_now` stays `false` until workflow proof
  evidence exists.

## Safety Contract

The bridge binds to `127.0.0.1`, requires a per-session token, and separates
read commands from edit commands. Edit commands require explicit Houdini-side
edit mode.

MCP direct edit tools expose only low-risk bridge commands and still require
bridge edit mode. High-risk graph edits must go through:

```text
review_plan -> validate_plan -> run_plan -> verify_plan
```

MCP status and resources are guidance and evidence only. They never grant write
permission.

## Release Gates

Run all tests in the source tree. Build into fresh paths outside that tree,
then validate the extracted copy. Keep the ZIP hash and its manifest.

```powershell
python -B -m unittest discover -s tests
python -B tools/build_bridge_candidate.py --output ../bridge-check.zip --extract-to ../bridge-check
Push-Location ../bridge-check
try {
    python tools/validate_bridge_release.py --public --strict
} finally {
    Pop-Location
}
```

Check that `pyproject.toml`, the Bridge protocol, the adapter and the candidate
manifest agree on the version. Review the manifest for private files.
`tools/clean_release_artifacts.py` removes caches and local workflow evidence
from a release tree. Preserve necessary evidence before using it.

Follow the [isolated GUI checks](CONNECTION_RECOVERY.md#reproduce-isolated-acceptance)
for connection recovery, cancellation and multiple windows. For a transport
change, repeat the [benchmark](V04_PERFORMANCE.md#reproduction) with the same
workload on both source roots.

For a live smoke, use a disposable test scene. The last command writes to that scene.

```powershell
blib-hou doctor
blib-hou-mcp --status
python tools/acceptance_smoke.py
python tools/acceptance_smoke.py --include-write
```

Use `docs/HOUDINI_MCP.md` for MCP client behavior details.

## Recipient Acceptance

A receiver can accept the bridge-only package when these checks are true:

- Houdini loads only the `Blib Bridge` shelf from this package, without the main
  Blib Tools shelves.
- `blib-hou doctor` resolves the selected live instance and passes RPC health.
- Repeated MCP calls increase the 0.4 host's stream counter with automatic
  negotiation. The same tools also work when the client forces HTTP.
- `blib-hou scene-snapshot --path /obj` returns scene context without enabling
  edit mode.
- A write workflow uses `review_plan -> validate_plan -> run_plan -> verify_plan`
  and writes `summary.md`, `evidence_checklist.json`, `proof_report.json`, and
  `evidence_manifest.json` before success is claimed.
- `blib-hou-mcp --status` reports the adapter safety policy, hides the bridge
  token, and keeps `success_gate.can_report_success_now=false` until workflow
  proof evidence exists.
- `python tools/acceptance_smoke.py` passes read-only CLI/MCP checks, and
  `python tools/acceptance_smoke.py --include-write` passes the controlled
  workflow evidence check after edit mode is intentionally enabled.
- Offline, stale-session, token, validation, verification, and evidence failures
  report actionable next actions instead of silent success.

## Failure Diagnostics

Use this table during recipient acceptance. A failure is acceptable only when it
points to a concrete next action.

| Symptom | Likely cause | Next action |
| --- | --- | --- |
| `session file missing` from `blib-hou doctor` | Houdini is not running, or the Bridge shelf server has not been started. | Start Houdini, open the `Blib Bridge` shelf, click `Bridge`, then rerun `blib-hou doctor`. |
| RPC health fails after a valid session file | The saved session is stale, or the Houdini-side server stopped. | Click `Bridge` in Houdini to restart the server, then rerun `blib-hou doctor`. |
| `token or authorization failure` | The CLI/MCP client is using an old session token. | Recheck the selected instance and restart the adapter. Keep tokens private. |
| `edit mode` blocks a write | Bridge is intentionally read-only. | Review and validate the plan first, then open the `Bridge` panel and enable editing only for the intended write. |
| `workflow_review_blocked` or validation is not ready | The command list has missing paths, schema errors, or requires edit mode. | Read `review.json` and `validation.json`, fix `plan.json`, then rerun workflow review. |
| `verification failed` | The post-run scene state does not match the reviewed plan. | Read `proof_report.json`, failed `verification.json` checks, and `rollback_plan.json` if present; draft a repair or rollback plan but do not auto-execute it. |
| `evidence incomplete` | Required proof artifacts are missing. | Run `blib-hou workflow report <dir>` and collect the missing artifacts named in `evidence_checklist.json`. |
| `adapter/status` is `unsafe` | MCP tool exposure no longer matches the bridge safety contract. | Do not connect a client; run unit tests and inspect `safety.tool_policy_issues`. |

After any `--include-write` acceptance run, confirm `blib-hou edit-mode status`
reports read mode before handing the scene back to artists.

## Compatibility

See [docs/COMPATIBILITY.md](COMPATIBILITY.md) for tested combinations.
Restart Houdini and reload the MCP adapter after updating. If the install
directory changes, regenerate the standalone package and update client paths.

## Endurance and rollback

Use the extracted directory for validation (`python tools/validate_bridge_release.py --public --strict`)
and the isolated fault and endurance harnesses (`tools/acceptance_faults.py` and `tools/soak_bridge.py`).
Keep the ZIP hash, the endurance report and its companion integration report together. The endurance
report is marked `passed` after the mixed workload, recovery checks and fixture shutdown complete.
For a rollback, restore the previously tested package path and start a fresh Houdini session.
Finish or record any pending task IDs before changing versions; never replay an uncertain write.
