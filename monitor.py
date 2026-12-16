"""Cross-platform launcher. No third-party Python dependencies."""
import argparse
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent / 'MonitorPlus'
sys.path.insert(0, str(ROOT))
import context_token_injector as injector


def money(value):
    return '-' if value is None else f'${value:,.4f}'


def display(rows, limit):
    lines = ['Session       Model            Context           Total      Compacts   Cache   Turn USD   Session USD   Saved USD']
    for x in sorted(rows, key=lambda r: r['updated_at'], reverse=True)[:limit]:
        c = x['cost']
        hit = x['session_cached_input_tokens'] / max(1, x['session_input_tokens'])
        context = f"{x['latest_context_tokens']}/{x['context_window'] or '?'}"
        lines.append(f"{x['thread_id'][:12]:12}  {c['model'] or '?':16} {context:17} "
                     f"{x['session_total_tokens']:10} {x['compactions']:7} {hit:9.1%} "
                     f"{money(c['turn']):>10} {money(c['usd']):>12} {money(c['saved']):>12}"
                     + (' *' if c['partial'] else ''))
    if not rows:
        lines.append('No usage records yet. Check CODEX_HOME or complete a Codex request.')
    return '\n'.join(lines + ['Standard API estimates. * partial estimate, - price unavailable.'])


def terminal(args):
    cmd = [sys.executable, '-u', str(ROOT / 'session_stats.py')]
    if args.once:
        cmd.append('--once')
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as worker:
        try:
            for line in worker.stdout:
                rows = json.loads(line)
                if rows is not None:
                    if sys.stdout.isatty() and not args.once:
                        print('\033[2J\033[H', end='')
                    print(display(rows, args.limit), flush=True)
            return worker.wait()
        finally:
            if worker.poll() is None:
                worker.terminate()


def launch(app):
    exe = Path(app).expanduser().resolve(strict=True)
    if not exe.is_file():
        raise ValueError('Pass the desktop executable file, not a directory.')
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    subprocess.Popen([str(exe), '--remote-debugging-address=127.0.0.1',
                      f'--remote-debugging-port={port}',
                      f'--remote-allow-origins=http://127.0.0.1:{port}'])
    return port


def desktop(port):
    if not 1 <= port <= 65535:
        raise ValueError('Port must be between 1 and 65535.')
    deadline = time.monotonic() + 40
    while True:
        try:
            injector.select_target(injector.devtools_targets(port))
            break
        except injector.CDPError:
            if time.monotonic() >= deadline:
                raise ValueError('No compatible Codex window. Quit the desktop app first or use --terminal.')
            time.sleep(.5)
    env = dict(os.environ, MONITOR_PORT=str(port), PYTHONUTF8='1')
    cmd = [sys.executable, str(ROOT / 'context_token_injector.py'), '--port', str(port)]
    subprocess.run(cmd + ['--once'], env=env, check=True)
    return supervise(cmd + ['--interval', '2', '--quiet'], env)


def supervise(cmd, env):
    """The foreground injector owns the lifetime of the sync worker."""
    from reconnect import acquire_lock
    port = env['MONITOR_PORT']
    with acquire_lock(ROOT / f'.supervisor-{port}.lock'), subprocess.Popen(cmd, env=env) as panel:
        bridge = None
        try:
            while panel.poll() is None:
                if bridge is None or bridge.poll() is not None:
                    if bridge is not None:
                        print(f'Sync exited ({bridge.returncode}), restarting.', flush=True)
                    bridge = subprocess.Popen([sys.executable, str(ROOT / 'bridge.py')], env=env)
                try:
                    return panel.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    continue
            return panel.returncode
        finally:
            for proc in (bridge, panel):
                if proc is not None:
                    if proc.poll() is None:
                        proc.terminate()
                    proc.wait()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--doctor', action='store_true', help='Check logs and Windows desktop candidates')
    mode.add_argument('--app', help='Path to a trusted Electron Codex desktop executable')
    mode.add_argument('--port', type=int, help='Attach to an existing local Codex DevTools port')
    mode.add_argument('--terminal', action='store_true', help='Local session table (default)')
    parser.add_argument('--once', action='store_true', help='Print one terminal snapshot')
    parser.add_argument('--limit', type=int, default=10, help='Number of recent sessions')
    args = parser.parse_args()
    if args.doctor:
        from diagnose import doctor
        return doctor()
    if args.limit < 1:
        parser.error('--limit must be positive')
    if args.app or args.port is not None:
        if args.once:
            parser.error('--once is for terminal mode')
        return desktop(launch(args.app) if args.app else args.port)
    return terminal(args)


if __name__ == '__main__':
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        pass
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        sys.exit(str(exc))
