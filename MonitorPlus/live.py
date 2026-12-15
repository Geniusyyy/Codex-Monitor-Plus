import os
from pathlib import Path
import context_token_injector as m


def monitor_port():
    return int(os.getenv('MONITOR_PORT') or Path(__file__).with_name('.monitor-port').read_text())


def connect():
    target = m.select_target(m.devtools_targets(monitor_port()))
    return m.CDPClient(target['webSocketDebuggerUrl'])
