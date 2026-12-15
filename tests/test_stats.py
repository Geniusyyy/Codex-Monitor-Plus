import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1] / "MonitorPlus"


class StatsTest(unittest.TestCase):
    def test_remote_and_local(self):
        tid = "11111111-1111-1111-1111-111111111111"
        usage = dict(input_tokens=1000, cached_input_tokens=500,
                     output_tokens=100, total_tokens=1100)
        info = dict(last_token_usage=usage, total_token_usage=usage,
                    model_context_window=10000)
        rows = [
            dict(type="session_meta", payload=dict(id=tid)),
            dict(type="turn_context", payload=dict(model="gpt-6.3-astra", turn_id="turn")),
            dict(type="compacted", timestamp="1", payload=dict(message="PRIVATE")),
            dict(type="event_msg", timestamp="2", payload=dict(type="token_count", info=info))
        ]
        with tempfile.TemporaryDirectory() as home:
            sessions = Path(home) / ".codex/sessions"
            sessions.mkdir(parents=True)
            for i in range(2):
                (sessions / f"rollout-{i}.jsonl").write_text(
                    "".join(json.dumps(row)+"\n" for row in rows))
            (sessions / "rollout-2.jsonl").write_text(
                json.dumps(rows[0])+"\n"+json.dumps(dict(type="compacted",timestamp="3")))
            table = subprocess.check_output(
                [sys.executable, str(ROOT.parent / 'monitor.py'), '--once'],
                env=dict(os.environ, CODEX_HOME=str(sessions.parent)), text=True)
            self.assertIn('1000/10000', table)
            self.assertIn('$0.0082', table)
            self.assertNotIn('PRIVATE', table)
            for prefix in ("", (ROOT / "pricing.py").read_text()):
                code = prefix + (ROOT / "session_stats.py").read_text().replace("time.sleep(2)", "break")
                result = subprocess.check_output([sys.executable,"-c",code],
                    env=dict(os.environ,HOME=home,USERPROFILE=home,CODEX_HOME=str(sessions.parent)), cwd=ROOT, text=True)
                self.assertNotIn("PRIVATE",result)
                item, = json.loads(result)
                self.assertEqual(item["compactions"],2)
                self.assertAlmostEqual(item["cost"]["usd"],0.0082)
