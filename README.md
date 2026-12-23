# Codex Monitor Plus

在 Windows、Linux 和 macOS 的终端或兼容桌面端查看当前对话的 Token 用量、上下文占用和压缩次数。可选连接一台 SSH 主机，在同一个面板中查看远端会话统计。

## 使用效果

<img src="assets/monitor.png" width="520" alt="Codex Monitor Plus 中文面板，显示上下文、每轮和会话用量、压缩次数、缓存命中率与费用估算">

图中选用 **K**。例如，139.3K 表示约 139,300 个 Token。面板下方的美元金额是 API 费用估算。

| 桌面面板操作 | 使用方法 |
| --- | --- |
| 放大或缩小 | 拖动矩形边框右下角，调整宽度和高度。内容超出时可滚动查看。 |
| 移动位置 | 按住顶部标题栏的空白区域拖动。 |
| 切换单位 | 点击 **原值** 查看完整数字，**K** 表示千，**M** 表示百万。例如 1,500,000 = 1,500K = 1.5M。 |
| 折叠或展开 | 点击右上角的 **−** 收起面板，点 **+** 展开。 |

保持启动终端打开。桌面模式每 5 秒检查一次同步进程，异常退出后会自动重启，恢复 SSH 统计和费用显示。关闭启动器后守护也会结束。

基于 Kevin Ke 的 [Codex Monitor](https://github.com/KevinKE93/Codex-Monitor) 二次开发，保留原项目的面板、侧栏提示和本地逐回复统计。新增跨日志压缩计数、SSH 会话汇总和按模型估算的 API 费用。非 OpenAI 官方插件。

## Windows 和 Linux 快速开始

下载源码并解压，安装 Python 3.10+。无需 pip 依赖。默认启动终端表格，按最近更新时间显示本机 10 条会话，每约 2 秒检查一次变化。用 Ctrl+C 退出。

| 系统 | 持续监控 | 仅显示一次 |
| --- | --- | --- |
| Windows PowerShell | `.\MonitorPlus.cmd` | `.\MonitorPlus.cmd --once` |
| Linux / macOS | `sh MonitorPlus.sh` | `sh MonitorPlus.sh --once` |

可追加 `--limit 20`。终端版读取当前用户的 `CODEX_HOME/sessions`，默认位于 `~/.codex/sessions`。在 WSL 或 SSH 中运行 Codex CLI 时，请在同一个环境运行终端版。终端版按更新时间排序，不能感知桌面选中的对话。

### Windows 试用与排查

解压后在项目目录打开 PowerShell，依次运行

```powershell
.\MonitorPlus.cmd --once
.\MonitorPlus.cmd --doctor
```

第一条显示本机会话统计。第二条只读检查日志数量、Microsoft Store 安装包和常用安装目录，不会启动应用。仅检测到 CLI 时可以直接运行 `.\MonitorPlus.cmd`。没有记录时，在运行 Codex 的同一环境完成一次对话后重试。

若检测到候选程序，请确认来源和路径，保存工作并退出桌面端后再使用输出的命令。检测到 Electron 文件不保证支持调试接口。未检测到也不代表未安装。无需修改 WindowsApps 权限。分享检测输出前请遮盖个人目录名。

### 桌面内嵌模式（Windows / Linux 实验性）

需要允许本机 DevTools 的兼容 Electron 客户端。先完全退出桌面应用，再用实际可执行文件路径替换以下示例。不要传入 Codex CLI 或浏览器路径。

```powershell
.\MonitorPlus.cmd --app "C:\Apps\Codex\Codex.exe"
```

```bash
sh MonitorPlus.sh --app /opt/Codex/codex
```

已有本地调试端口时可改用 `--port 9222`，替换成实际端口号。若应用禁用调试、没有兼容的桌面端或窗口结构不匹配，请使用终端模式。自动化测试覆盖终端和启动参数，不代表每个客户端版本均通过界面实测。

桌面模式可设置 `MONITOR_SSH_HOST` 为可信 SSH 别名（PowerShell 示例 `$env:MONITOR_SSH_HOST="devbox"`），需要本机 OpenSSH 和远端 Python 3.10+。

## macOS 桌面启动

需要 macOS、Python 3.10+ 和支持本机 DevTools 的桌面客户端。在项目根目录运行

```bash
bash MonitorPlus.command
```

如果应用已打开，保存工作后按 ⌘Q 完全退出。启动器会重新打开应用。保持终端运行。按 Control+C 停止刷新，完全退出桌面应用可关闭调试端口。

默认只读本机会话。如需远端数据，先配置一个可信的 SSH 别名，确认无需交互即可登录，且远端有 Python 3.10+。将示例中的 devbox 换成该别名。

```bash
MONITOR_SSH_HOST=devbox bash MonitorPlus.command
```

## 统计口径

- 每约 2 秒刷新。上下文与桌面端 `/status` 一致，取最近一次请求的 `last_token_usage.total_tokens`（含输出），最多显示至窗口上限。会话累计用量和费用按原始记录计算。缓存命中率为会话缓存输入占全部输入的比例。
- 跨文件按会话 ID 和压缩事件时间去重。日志被清理时可能少计。远端仅支持会话汇总。
- 按累计用量的增量区分模型，未缓存输入、缓存输入、输出分别计价。推理量已包含在输出中。缓存节省与同量普通输入相比。
- 价格快照见 [pricing.py](MonitorPlus/pricing.py)，参考 [OpenAI API 定价](https://developers.openai.com/api/docs/pricing/)。默认标准文本费率，未计工具、缓存写入和长上下文溢价。缺少模型价格显示破折号，部分历史缺失会标记估算。金额不代表订阅扣费。

## 隐私与限制

本机通过回环调试端口临时加载面板，其他本机进程也可能访问该端口。请仅在可信设备上使用。客户端界面变化可能使插件失效。

SSH 模式通过标准输入在远端运行统计脚本，扫描 ~/.codex/sessions，返回会话标识、时间、模型和统计数据。聊天正文留在远端。无需 API 密钥。仅连接可信主机。

## 测试

```bash
python3 -m unittest discover -s tests
```

[MIT License](LICENSE) · 原项目版权归 Kevin Ke 所有。
