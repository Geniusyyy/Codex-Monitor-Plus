#!/bin/bash
set -eu
cd "$(dirname "$0")/MonitorPlus"
echo "启动器已运行" > ./startup.log
status_message() { printf "%s\n" "$*" | tee -a ./startup.log; }
status_message "MonitorPlus 已启动，正在检查 ChatGPT。"
source ./port_utils.sh
app="$(codex_monitor_find_app)"
pid="$(codex_monitor_app_pid || true)"
if [[ -n "$pid" ]]; then
  status_message '为避免打断任务，请等任务完成后按 ⌘Q 完全退出 ChatGPT。本窗口会等待，然后自动启动带监控的应用。按 Control+C 可以取消。'
  while kill -0 "$pid" 2>/dev/null; do sleep 0.3; done
  if codex_monitor_app_running; then
    echo 'ChatGPT 已被其他程序重开。请先完全退出，再双击启动器。'
    exit 1
  fi
fi
port="$(codex_monitor_find_free_port "$((49152 + RANDOM % 15000))")"
printf "%s\n" "$port" > .monitor-port
status_message "正在启动 Codex Monitor，使用本机调试端口 ${port}。保持此窗口打开，退出 ChatGPT 后监控结束。"
open "$app" --args "--remote-debugging-address=127.0.0.1" "--remote-debugging-port=$port" "--remote-allow-origins=http://127.0.0.1:$port"
if ! codex_monitor_wait_for_devtools "$port" 45; then
  status_message '应用没有提供监控所需的本地调试接口。未关闭或重启任何窗口。'
  exit 1
fi
status_message "监控已连接到本机调试接口，按 Control+C 停止刷新。完全退出 ChatGPT 可关闭调试端口。"
python3 ./context_token_injector.py --port "$port" --once
status_message '面板已加载，每 2 秒更新。'
python3 bridge.py &
bridge_pid=$!
trap 'kill "$bridge_pid" 2>/dev/null || true' EXIT
python3 ./context_token_injector.py --port "$port" --interval 2 --quiet
