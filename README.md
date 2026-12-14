# Blib Houdini Bridge

Inspect, edit and preview a running Houdini scene from a local MCP client or the CLI.
Version **0.4.0** reuses a local TCP connection and wakes Houdini’s main thread
when work arrives. The MCP client still uses stdio.

[中文快速开始](#中文快速开始) · [MCP setup](docs/HOUDINI_MCP.md#mcp-config) · [Troubleshooting](docs/CONNECTION_RECOVERY.md) · [Compatibility](docs/COMPATIBILITY.md)

## Quick start

| Installation | How to open Bridge |
| --- | --- |
| Full Blib Tools | Open **Blib AI → Bridge**. The package already includes Bridge. |
| Standalone Bridge | Run the two commands below from the Bridge root, restart Houdini and open **Blib Bridge → Bridge**. |

```powershell
python -m pip install -e .
python tools/install_houdini_package.py
```

1. Choose access in the Bridge panel. **Editable mode is on by default** and allows Python with Houdini’s process privileges. Enable **只读** for inspection and previews only.
2. Open **更多 → AI 接入** to check Codex registration or copy the configuration for another MCP client. Reload the client and run **更多 → 测试连接**.
3. Copy the prompt beside the port into your AI conversation. Call `houdini_context` and confirm the HIP, selection and permissions before editing.

### Multiple Houdini windows

One MCP configuration can serve multiple windows. Each process selects a free port.
To change it, edit the digits after `127.0.0.1:` and press Enter or click **应用端口**.
Copy the new prompt from the intended window and refresh context.
[Instance matching](docs/HOUDINI_MCP.md#multiple-houdini-instances)

## Daily tools

| Goal | MCP tool |
| --- | --- |
| Confirm the scene, selection and permissions | `houdini_context` |
| Read nodes, parameters and errors | `houdini_inspect` |
| Apply a batch of changes and verify it | `houdini_edit` |
| Run custom Python in editable mode | `houdini_execute` |
| Preview a viewport, camera, pane or network | `houdini_look` |
| Check, list or cancel jobs | `houdini_job` |

If a write loses its reply, query the original `job_id` before making further changes.
See [task recovery](docs/TASKS.md) and the [advanced profile](docs/HOUDINI_MCP.md#exposed-tools).

## Upgrading to 0.4

Keep the current tool names, ports and client configuration. Restart Houdini
and reload the MCP client after updating both ends. When either peer runs
0.3.0a3, the pair uses HTTP. For troubleshooting, set `BLIB_HOU_TRANSPORT=http`
in the MCP server environment before launch. Remove it and restart the adapter
to restore automatic negotiation.

In isolated Houdini 21 and 22 GUI tests, median latency fell in all 12 primary
comparisons. Some Houdini 21 P95 values increased. The [performance report](docs/V04_PERFORMANCE.md)
includes repeated runs, test conditions and limits.

## 中文快速开始

- **完整工具集**已包含 Bridge，打开 **Blib AI → Bridge** 即可。
- **独立安装**请在 Bridge 根目录执行上方两条命令，重启 Houdini 后打开 **Blib Bridge → Bridge**。
- 默认允许编辑和运行 Python。只需查询、预览时，先开启 **只读**。在 **更多 → AI 接入** 检查配置，重新加载客户端并运行 **更多 → 测试连接**。
- 多窗口共用一份 MCP 配置。复制目标窗口端口旁的连接信息，让 AI 调用 `houdini_context` 核对 HIP 和权限。写入后若丢失回复，用原 `job_id` 查询 `houdini_job`，避免重复执行。
- 升级 0.4 后重启 Houdini 并重新加载 MCP 客户端。原有端口和工具名保持不变，与 0.3.0a3 混用时自动走 HTTP。

[Installation and release](docs/BRIDGE_ONLY_RELEASE.md) · [Security](SECURITY.md) · [License](LICENSE)
