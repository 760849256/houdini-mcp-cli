# Compatibility

## Bridge 0.4.0 on Windows

Validated on 2026-12-14 with isolated GUI hosts. The source and extracted
release suites each passed 292 tests. The [GUI performance report](V04_PERFORMANCE.md)
separates median and P95 results for both hosts.

| Houdini | Host Python | Checks passed |
| --- | --- | --- |
| 21.0.440 | 3.11.7 | Connection, task recovery, multi-window isolation and network capture restoration |
| 22.0.459 | 3.13.10 | Connection, task recovery, multi-window isolation and network capture restoration |

The GUI checks include busy recovery, service restart, cancellation, lost
replies, read-only enforcement and verified edits. They use isolated scenes.
Long production sessions, sleep/wake and visual quality still need separate checks.

## Client and host versions

| MCP adapter | Houdini Bridge | Local transport |
| --- | --- | --- |
| 0.4.0 | 0.4.0 | HTTP health probe followed by an authenticated TCP upgrade when available |
| 0.4.0 | 0.3.0a3 | HTTP |
| 0.3.0a3 | 0.4.0 | HTTP |

Both mixed-version directions passed context, edit, job lookup, inspect and
Python execution over real stdio and HTTP with a simulated scene. These checks
cover 0.3.0a3 specifically. Older services may lack the task or instance
capabilities required for guarded operations.

The client-facing protocol remains MCP over stdio. Existing ports and tool
profiles remain available. See [upgrade and fallback](CONNECTION_RECOVERY.md#verify-the-04-connection)
and [task guarantees](TASKS.md).

## Unvalidated environments

- macOS and Linux
- Houdini earlier than 21.0
- Public PyPI installation

## Earlier validation

The initial live smoke used Houdini 21.0.440 on Windows, the bundled Python 3.12
client runtime and MCP protocol `2025-06-18`. It covered localhost binding,
token handling, CLI doctor, adapter status and a controlled write.

### 0.3.0a1 connection candidate (2026-11-17)

Isolated GUI acceptance passed on Windows with Houdini 21.0.440 and 22.0.459,
using tools/acceptance_connection.py. It covers real stdio/HTTP/main-thread calls,
service restart, main-thread busy recovery and two actual Houdini processes.
These are short integration checks; production scenes, long cooks, screenshot
quality and an eight-hour soak remain separate acceptance work. See
[connection recovery](CONNECTION_RECOVERY.md) for limits, including the retained
initial Houdini 22 handshake failure and subsequent passing rechecks.

### 0.3.0a3 task and performance candidate

Windows GUI task acceptance has passed on Houdini 21.0.440 / Python 3.11.7 and
22.0.459 / Python 3.13.10. Source regressions: 255 passing checks.
It covers stdio cancellation, reply loss, queued expiry, same-ID deduplication,
MCP restart, service restart, modal deferral, target identity and repeated-write readback.
Hidden-window screen-region captures may be black; these are reported as unusable,
and are not accepted as visual evidence. Endurance, sleep/wake and actual working-day
observation are separate release gates. See [task contracts](TASKS.md).
