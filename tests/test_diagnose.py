import tempfile
import unittest
from pathlib import Path
from MonitorPlus.diagnose import candidates


class DiscoveryTest(unittest.TestCase):
    def test_store_package_and_cli(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'Codex.exe').touch()
            self.assertEqual(list(candidates([root])), [])
            app = root / 'app'
            (app / 'resources').mkdir(parents=True)
            (app / 'resources/app.asar').touch()
            desktop = app / 'ChatGPT.exe'
            desktop.touch()
            self.assertEqual(list(candidates([root, app])), [desktop])
