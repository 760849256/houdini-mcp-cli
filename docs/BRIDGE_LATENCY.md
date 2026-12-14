# Bridge 0.3 latency measurements

This report compares the earlier 0.3 changes against `77015fb`.
For 0.3.0a3 versus 0.4.0, see the [Houdini 21 and 22 comparison](V04_PERFORMANCE.md).

Measured on Windows with Houdini 21.0.440 and Python 3.11.7 in the GUI host.
Baseline is `77015fb`. The update combines task completion notifications, serialized
SQLite connection reuse with full synchronous commits, and the scene and routing fixes.
The GUI benchmark pins the MCP adapter by instance ID. It does not exercise the
single-discovery optimization for explicit port routes.

## Method

Each run starts its own Houdini process with private preferences and a private
registry. The timer covers the stdio MCP request, loopback HTTP, queueing, host
work and response. It excludes model time, setup and three warmups per scenario.

- `context` requests HIP name, network and identity token.
- `inspect_20` requests node summaries for 20 known transforms.
- `edit_20` changes one parameter on each of those transforms in one verified batch.

Other nodes in the network are nulls. These tests do not model large geometry cooks,
viewport captures or production file I/O. Compare versions within each row.
The first and third pairs ran baseline first. The second pair ran the updated
version first and tested the larger network after the smaller one.

## Results

All times are milliseconds. The p50 change uses unrounded values. The p95 column
uses the order statistic reported by `tools/benchmark_workflows.py`.

| Pair | Nodes | Operation | Samples per version | Old p50 | New p50 | p50 change | Old p95 | New p95 |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | 200 | context | 40 | 17.0 | 23.4 | 37.6% | 151.9 | 38.7 |
| 1 | 200 | inspect_20 | 40 | 107.6 | 60.0 | -44.2% | 293.9 | 150.6 |
| 1 | 200 | edit_20 | 40 | 134.2 | 64.6 | -51.9% | 299.7 | 109.3 |
| 2 | 200 | context | 40 | 22.3 | 20.4 | -8.6% | 49.9 | 42.3 |
| 2 | 200 | inspect_20 | 40 | 112.8 | 62.9 | -44.3% | 213.2 | 187.7 |
| 2 | 200 | edit_20 | 40 | 111.3 | 63.2 | -43.2% | 201.5 | 136.7 |
| 2 | 2000 | context | 40 | 15.6 | 18.9 | 21.4% | 26.8 | 49.7 |
| 2 | 2000 | inspect_20 | 40 | 60.3 | 41.2 | -31.7% | 90.3 | 187.0 |
| 2 | 2000 | edit_20 | 40 | 84.8 | 40.1 | -52.8% | 112.4 | 61.8 |
| 3 | 2000 | context | 100 | 25.2 | 22.0 | -12.7% | 78.5 | 76.3 |
| 3 | 2000 | inspect_20 | 100 | 96.5 | 59.2 | -38.6% | 175.7 | 101.1 |
| 3 | 2000 | edit_20 | 100 | 89.9 | 56.2 | -37.5% | 121.4 | 92.0 |

Inspection and verified edits had lower median latency in all four comparisons.
Context medians moved in both directions. In the second pair, inspection p95
on the larger scene rose from 90.3 to 187.0 ms. The 100-sample repeat showed
the opposite direction, so high-percentile inspection latency needs further
measurement. Each pair also passed the isolated restart, busy recovery and
multi-instance checks. Both test processes shut down cleanly in every run.

## Engineering priorities recorded for 0.3

These recommendations describe the earlier implementation. See the
[0.4 transport and dispatch notes](TASKS.md#transport-and-dispatch-in-04)
for the resulting changes.

1. **Measure main-thread wakeup delay.** The GUI checks one job per 20 ms timer
   tick. Try a queued Qt signal on the transition from empty to nonempty, with
   a short per-tick time budget and the current modal/shutdown checks. Keep the
   timer as a fallback and measure UI responsiveness under concurrent clients.
2. **Reduce extra connections and status checks.** Test HTTP connection reuse
   scoped by instance and generation, with separate capacity for cancellation
   and status. Keep identity checks and the rule against automatic write replay.
   The current liveness result is already cached for one second.
3. **Reduce polling on longer jobs.** After the initial wait (up to 200 ms),
   the client polls with delays from 30 to 200 ms. A bounded status wait
   could reuse the completion notification and save round trips. Reserve
   capacity for health and cancellations before expanding server-side waits.

The [Blender MCP client](https://github.com/ahujasid/mcp-for-blender/blob/main/src/blender_mcp/server.py#L411-L429)
reuses a persistent socket. Its [add-on](https://github.com/ahujasid/mcp-for-blender/blob/main/addon.py#L1521-L1557)
drains the command queue on the main thread and requests another callback after
50 ms. These are source comparisons only. All timings above are from Bridge.

## Reproduction

Run the same harness against each source tree. Supply the Houdini executable,
source root and a unique report file for each invocation.

```powershell
python -B tools/benchmark_workflows.py --houdini $exe --bridge-root $root --samples 40 --sizes 200 --output $report1
python -B tools/benchmark_workflows.py --houdini $exe --bridge-root $root --samples 40 --sizes 200 2000 --output $report2
python -B tools/benchmark_workflows.py --houdini $exe --bridge-root $root --samples 100 --sizes 2000 --output $report3
```
