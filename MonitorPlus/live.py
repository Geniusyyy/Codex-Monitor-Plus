import os
import context_token_injector as m
from pathlib import Path
def connect():
    return m.CDPClient(m.select_target(m.devtools_targets(int(os.getenv('MONITOR_PORT') or Path(__file__).with_name('.monitor-port').read_text())))['webSocketDebuggerUrl'])
