"""Read-only Windows desktop discovery. Never execute a discovered app."""
import os
from pathlib import Path
import subprocess
import sys

def store_roots():
    shell = Path(os.environ.get('SystemRoot', r'C:\Windows')) / 'System32/WindowsPowerShell/v1.0/powershell.exe'
    script = """[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
$ErrorActionPreference='Stop'
Get-AppxPackage | Where-Object { $_.Name -match 'OpenAI|ChatGPT|Codex' } | ForEach-Object { $_.InstallLocation }
"""
    result = subprocess.run([str(shell), '-NoProfile', '-NonInteractive', '-Command', script],
                            capture_output=True, encoding='utf-8', timeout=15, check=True)
    return [Path(line.strip()) for line in result.stdout.splitlines() if line.strip()]


def candidates(roots):
    seen = set()
    for root in roots:
        for folder in (root, root / 'app'):
            if not (folder / 'resources/app.asar').is_file():
                continue
            for name in ('ChatGPT.exe', 'Codex.exe'):
                exe = folder / name
                if exe.is_file() and exe not in seen:
                    seen.add(exe)
                    yield exe


def doctor():
    logs = Path(os.getenv('CODEX_HOME') or Path.home()/'.codex') / 'sessions'
    print('Python:', sys.version.split()[0])
    print('Session files:', sum(1 for _ in logs.rglob('rollout-*.jsonl')))
    if sys.platform != 'win32':
        print('Desktop discovery is Windows-only. Use --once to check local usage.')
        return
    roots = []
    try:
        roots.extend(store_roots())
    except (OSError, subprocess.SubprocessError, UnicodeError):
        print('Microsoft Store scan unavailable. Check installed apps manually.')
    for variable in ('LOCALAPPDATA', 'ProgramFiles', 'ProgramFiles(x86)'):
        if os.getenv(variable):
            base = Path(os.environ[variable])
            for prefix in (base, base / 'Programs'):
                roots.extend(prefix / name for name in ('ChatGPT', 'Codex'))
    found = list(candidates(roots))
    if not found:
        print('No Electron desktop candidate found in checked folders. CLI users: run .\\MonitorPlus.cmd --once')
        print('For WSL sessions run sh MonitorPlus.sh --once inside WSL.')
    for exe in found:
        print('Candidate only. Verify the app and quit it before testing in PowerShell:')
        print(".\\MonitorPlus.cmd --app '" + str(exe).replace("'", "''") + "'")
