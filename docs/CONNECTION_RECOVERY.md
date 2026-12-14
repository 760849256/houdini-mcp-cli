# Connection and task recovery

## Check the target first

1. Open **Blib AI → Bridge** in Blib Tools or **Blib Bridge → Bridge** in the standalone package. Use **更多 → 测试连接** to check the adapter and live host.
2. Copy the prompt next to the port in the intended window. Call `houdini_context` with that numeric `port` and check the HIP, selection and access flags.
3. For routed calls, keep the same `port` and pass the returned `session_id` as `target_instance`. A fixed MCP configuration can instead bind to one instance. See [multiple windows](HOUDINI_MCP.md#multiple-houdini-instances).

The registry uses one descriptor per process under `instances/` in the runtime
directory. The default on Windows is `%TEMP%\blib_hou_bridge`. To override it,
set the same `BLIB_HOU_RUNTIME_DIR` for the host and client. The compatibility
file `session.json` can point to a different window. Prefer explicit instance
selection. Keep session files private.

## Choose the next action

| Symptom | What to do |
| --- | --- |
| No live instance or several candidates | Run `blib-hou instances`. Start Bridge in the intended window or select its instance ID. |
| Port changed or service restarted | Copy the current prompt and read fresh context. Previous context tokens and preview recapture requests expire. |
| `host_busy` or `busy_or_unresponsive` | Check for a modal dialog or a running cook. The listener can reply while the GUI heartbeat is delayed. Check the job before restarting. |
| Pending write, timeout or lost reply | Query `houdini_job` with the original `job_id`. Do not submit the edit again with a new ID. |
| Original port offline | Use `action="status"` with the original `port`, `target_instance` and `job_id` to look up the local receipt. |
| Port now belongs to another process | Omit the route. Query with the original `session_id` and `job_id` for historical evidence. |
| `partial` or `outcome_unknown` | Inspect affected nodes and recorded effects before deciding what remains to be done. |
| Editing blocked | Check the current access flags. Restore editable mode only in the intended Houdini window. |

Queued tasks support cancellation and expiry. Running Python can cooperate via
`bridge_checkpoint()`. Service restart cancels lost queued payloads and marks
interrupted running jobs `outcome_unknown`. The host never replays them.
See [receipt guarantees and synchronous read limits](TASKS.md#submit-and-query).

## Verify the 0.4 connection

Restart Houdini and reload the MCP adapter after an upgrade. The initial health
check advertises `socket_v1` on 0.4 hosts. With both ends on 0.4, repeated
calls from the same adapter normally increase `health.result.transport.stream_requests`
in the connection snapshot. This counter belongs to the host and includes probes.
An idle stream can close and reopen on the next call.

Mixed 0.3.0a3 and 0.4 peers use HTTP. To isolate a connection issue, set
`BLIB_HOU_TRANSPORT=http` in the client environment and restart the adapter.
Remove it and restart again to restore automatic negotiation. HTTP fallback is
available before submission. An interrupted write is never resent automatically.

## Read-only diagnostics

```powershell
blib-hou instances
blib-hou --instance INSTANCE_ID connection
blib-hou --instance INSTANCE_ID doctor
blib-hou --instance INSTANCE_ID diagnostics
blib-hou-mcp --instances
blib-hou-mcp --instance INSTANCE_ID --connection
blib-hou-mcp --instance INSTANCE_ID --diagnostics
```

Replace `INSTANCE_ID` with the selected ID. `--session` selects a specific legacy
descriptor. Lightweight MCP resources are `houdini://instances`,
`houdini://connection/current` and `houdini://diagnostics/current`.
The older `houdini://adapter/status` and `--status` may inspect scene or workflow state.
The Bridge panel can export diagnostics. Persistent diagnostic logs omit
credentials, Python source, payloads and free-form error messages.

## Evidence and limits

[Version 0.4 acceptance](COMPATIBILITY.md) covers restart, main-thread delays,
task recovery and isolation across two Houdini processes. The [GUI measurements](V04_PERFORMANCE.md)
exclude model time. Long production sessions and sleep/wake remain separate checks.

During the 0.3.0a1 rollout the first Houdini 22 liveness probe timed out.
Bounded probe retries were added and subsequent checks passed. Only liveness
probes are retried during preflight.

## Reproduce isolated acceptance

```powershell
python tools/acceptance_connection.py --houdini PATH_TO_HOUDINI_EXE --samples 100 --output REPORT_JSON
python tools/acceptance_tasks.py --houdini PATH_TO_HOUDINI_EXE --samples 10 --output TASK_REPORT_JSON
python tools/acceptance_connection.py --hython PATH_TO_HYTHON_EXE --samples 100 --output HYTHON_REPORT_JSON
```

The GUI launch uses SideFX's documented [waitforui startup argument](https://www.sidefx.com/docs/houdini/ref/commandline.html). Do not pass an existing production session to this fixture harness.
