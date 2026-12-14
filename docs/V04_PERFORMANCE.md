# Bridge 0.4 GUI latency

Measured on Windows on 2026-12-14 with Houdini 21.0.440 and 22.0.459.
The baseline is the working 0.3.0a3 tree immediately before the refactor.
It already includes the [previous fixes](BRIDGE_LATENCY.md), including task
notifications and SQLite connection reuse. The 0.4.0 build uses automatic
transport negotiation, queued Qt wakeups and coalesced receipts for eligible
synchronous inspections. These measurements cover the changes together.

## At a glance

| Primary workload | Median latency reduction across the four host and scene combinations |
| --- | ---: |
| Read context | 63.3%–92.4% |
| Inspect 20 nodes | 42.4%–69.9% |
| Set and verify 20 parameters | 24.7%–66.4% |

All 12 primary medians fell. Three Houdini 21 P95 values increased.
The [repeat run](#houdini-21-repeat) also showed higher P95 for inspection
in the 2,000-node scene. These figures compare two Bridge versions.

## Method

Each version runs in a fresh GUI host with private preferences and registry.
The client uses stdio MCP pinned to the host instance. Elapsed time runs from
the tool request through the final result, including transport, queueing,
execution and response handling. It excludes startup, scene construction,
three warmups per scenario and model time. Synthetic scenes contain 20
transform SOPs plus nulls. Calls run sequentially, first at 200 nodes, then
at 2,000. Scene size and time since startup therefore vary together.

- Context requests HIP name, network and context token from the snapshot path.
- Inspect requests 20 nodes by absolute path in one `houdini_inspect` call.
- Edit sets 20 `tx` values in one `houdini_edit` call and requires verified readback.

All pairs show 0.3.0a3 → 0.4.0 in milliseconds. P50 is the median.
P95 uses sorted index `floor(0.95 * samples)` starting at zero, as implemented
by the benchmark. Reductions use the unrounded table inputs. Queue and host
times come from task receipts where available. Percentiles cannot be added
to decompose a specific request.

## Primary run

60 measured calls per scenario and revision. Houdini 21 ran the baseline
first. Houdini 22 ran 0.4 first. The 0.4 hosts recorded 405 and 402 stream
requests respectively, including setup and probes. Both baselines used HTTP.

| Houdini | Nodes | Call | P50 ms | P50 reduction | P95 ms | Queue P50 ms | Host P50 ms |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 21 | 200 | context | 26.98 → 2.94 | 89.1% | 90.32 → 18.19 | — | — |
| 21 | 200 | inspect × 20 | 60.18 → 20.82 | 65.4% | 118.71 → 182.16 | 17.36 → 2.00 | 6.42 → 4.86 |
| 21 | 200 | edit × 20 | 59.82 → 26.24 | 56.1% | 101.20 → 81.39 | 14.82 → 6.30 | 16.56 → 10.27 |
| 21 | 2000 | context | 15.70 → 5.75 | 63.3% | 30.90 → 22.88 | — | — |
| 21 | 2000 | inspect × 20 | 39.69 → 22.88 | 42.4% | 44.22 → 46.37 | 10.27 → 2.50 | 0.95 → 5.45 |
| 21 | 2000 | edit × 20 | 43.74 → 32.94 | 24.7% | 52.95 → 108.06 | 11.26 → 6.51 | 7.84 → 12.28 |
| 22 | 200 | context | 22.78 → 1.72 | 92.4% | 116.99 → 17.07 | — | — |
| 22 | 200 | inspect × 20 | 68.34 → 20.58 | 69.9% | 174.24 → 78.27 | 17.05 → 1.19 | 12.37 → 5.05 |
| 22 | 200 | edit × 20 | 67.06 → 22.52 | 66.4% | 131.81 → 66.46 | 11.51 → 3.42 | 20.14 → 10.91 |
| 22 | 2000 | context | 15.81 → 1.47 | 90.7% | 30.61 → 16.02 | — | — |
| 22 | 2000 | inspect × 20 | 39.90 → 13.89 | 65.2% | 43.42 → 29.71 | 11.52 → 0.52 | 0.92 → 0.94 |
| 22 | 2000 | edit × 20 | 40.27 → 24.11 | 40.1% | 60.52 → 46.77 | 10.22 → 3.81 | 7.84 → 10.20 |

## Houdini 21 repeat

120 measured calls per scenario and revision, with 0.4 first. The 0.4 host
recorded 771 stream requests. Both runs are shown because some slower calls
in the first run took longer with 0.4.

| Houdini | Nodes | Call | P50 ms | P50 reduction | P95 ms | Queue P50 ms | Host P50 ms |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 21 | 200 | context | 26.60 → 3.46 | 87.0% | 66.38 → 47.46 | — | — |
| 21 | 200 | inspect × 20 | 55.81 → 20.74 | 62.8% | 99.77 → 86.31 | 14.76 → 2.00 | 4.57 → 4.64 |
| 21 | 200 | edit × 20 | 43.23 → 31.54 | 27.0% | 59.80 → 75.83 | 10.01 → 7.02 | 7.76 → 10.38 |
| 21 | 2000 | context | 15.43 → 5.12 | 66.8% | 28.14 → 21.05 | — | — |
| 21 | 2000 | inspect × 20 | 21.07 → 15.94 | 24.4% | 41.30 → 49.01 | 9.36 → 1.50 | 1.03 → 3.37 |
| 21 | 2000 | edit × 20 | 41.31 → 22.93 | 44.5% | 56.86 → 30.18 | 11.02 → 7.85 | 8.24 → 7.55 |

## Interpretation

Median latency decreased across all scenarios. Queue medians also fell for
all inspected and edited batches. The largest relative improvement was in
context, where a live connection can avoid repeated discovery and setup.

Houdini 21 showed variable P95. In the first run, inspection at both sizes
and editing at 2,000 nodes regressed. The repeat showed regressions for
editing at 200 nodes and inspection at 2,000. In that last case the repeat
queue P95 fell from 18.54 to 10.52 ms while host execution P95 rose from
1.52 to 12.41 ms. These separate distributions do not establish a cause.
All six Houdini 22 P95 values improved in the primary run.

The measurements describe a warm, local client and simple GUI scenes.
They do not establish speedups for production HIP files, long cooks,
rendering, model inference, cold starts or sustained concurrent loads.

## Reproduction

Use Python outside Houdini with a clean environment and the 0.4 benchmark
harness. Supply the Houdini executable and each extracted source root.
Choose distinct output files. Swap the order for the repeat and use
`--samples 120`. Leave `BLIB_HOU_TRANSPORT` unset.

```powershell
python -B tools/benchmark_workflows.py --houdini $houdini --bridge-root $before --samples 60 --sizes 200 2000 --output before.json
python -B tools/benchmark_workflows.py --houdini $houdini --bridge-root $after --samples 60 --sizes 200 2000 --output after.json
```

The local benchmark archives have SHA-256 digests
`1cce9c6d3f880e06f7bc15af8fcee6e8e579838f31cfb0577e5f1ae3048f78d2` (before)
and `7683007c48ff3fae0451a356ff2516fc9a25c4b3ae4bc8b2d6049776ba362a8f` (after).
The final distribution also includes the shelf reload fix, test and documentation
updates made after the timings. The timed RPC path is unchanged.
