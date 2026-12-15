import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'MonitorPlus'))
import context_token_injector as injector
from reconnect import acquire_lock, heartbeat_lines, reconnect


class SyncTest(unittest.TestCase):
    def test_one_bridge_per_port(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'lock'
            with acquire_lock(path):
                with self.assertRaises(OSError):
                    acquire_lock(path)
            acquire_lock(path).close()

    def test_stalled_stream(self):
        code = "import time;print('null', flush=True);time.sleep(30)"
        with subprocess.Popen([sys.executable, '-c', code], stdout=subprocess.PIPE) as proc:
            self.assertEqual(proc.stdout.readline().strip(), b'null')
            with self.assertRaises(TimeoutError):
                list(heartbeat_lines(proc, timeout=.1))
            self.assertIsNotNone(proc.poll())

    def test_resume_after_ssh_and_renderer_failure(self):
        run = Mock(side_effect=[TimeoutError(), None])
        probe = Mock(side_effect=[OSError(), Mock()])
        reconnect(run, probe, Mock(side_effect=[True, True, False]), delay=0)
        self.assertEqual(run.call_count, 2)

    @unittest.skipUnless(shutil.which('node'), 'requires Node.js')
    def test_temporary_thread_id(self):
        script = injector.INJECTION_SCRIPT
        helper = script[script.index('function rowThreadId'):script.index('function normalizeThreadId')]
        client = Mock()
        injector.runtime_state(client)
        state = client.evaluate.call_args.args[0]
        js = helper + """
const attrs={'data-app-action-sidebar-thread-id':'local:client-new-thread:tmp'};
const row={getAttribute:k=>attrs[k],querySelector:()=>null};
const document={querySelector:()=>row}, location={href:''};
const state=()=>""" + state.strip().rstrip(';') + """;
if(rowThreadId(row)!==attrs['data-app-action-sidebar-thread-id'])process.exit(1);
attrs['data-sidebar-archive-thread-id']='real';
if(rowThreadId(row)!=='real'||state().activeThreadId!=='real')process.exit(2);
"""
        subprocess.run(['node'],input=js,text=True,check=True)
