import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import monitor


class LauncherTest(unittest.TestCase):
    def test_empty_unicode_home(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp) / '模拟 用户'
            home.mkdir()
            result = subprocess.check_output(
                [sys.executable, str(monitor.ROOT.parent / 'monitor.py'), '--once'],
                env=dict(os.environ, CODEX_HOME=str(home)), text=True)
            self.assertIn('No usage records', result)

    def test_desktop_arguments(self):
        with tempfile.TemporaryDirectory() as tmp:
            app = Path(tmp) / 'Codex Desktop.exe'
            app.touch()
            with patch('monitor.subprocess.Popen') as spawn:
                port = monitor.launch(app)
            args = spawn.call_args.args[0]
            self.assertEqual(args[0], str(app.resolve()))
            self.assertIn('--remote-debugging-address=127.0.0.1', args)
            self.assertIn(f'--remote-debugging-port={port}', args)

    def test_wrong_target(self):
        with self.assertRaises(monitor.injector.CDPError):
            monitor.injector.select_target([dict(type='page', title='Codex',
                url='https://example.com', webSocketDebuggerUrl='ws://localhost/')])

    def test_supervisor_replaces_failed_worker(self):
        from unittest.mock import MagicMock
        panel, failed, replacement = MagicMock(), MagicMock(), MagicMock()
        panel.__enter__.return_value = panel
        panel.poll.side_effect = [None, None, 0]
        panel.wait.side_effect = [subprocess.TimeoutExpired('panel', 5), 0, 0]
        failed.poll.return_value = 1
        replacement.poll.return_value = None
        with patch('reconnect.acquire_lock'), patch('monitor.subprocess.Popen',
                side_effect=[panel, failed, replacement]) as spawn:
            self.assertEqual(monitor.supervise(['panel'], {'MONITOR_PORT': '12345'}), 0)
            self.assertEqual(spawn.call_count, 3)
            replacement.terminate.assert_called_once()
