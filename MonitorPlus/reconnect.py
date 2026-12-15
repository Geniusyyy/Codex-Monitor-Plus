"""Bound SSH read stalls without select(), which cannot poll Windows pipes."""
import os
import queue
import threading
import time


def acquire_lock(path):
    handle = open(path, 'a+b')
    try:
        if os.name == 'nt':
            import msvcrt
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        handle.close()
        raise
    return handle


def heartbeat_lines(process, timeout=25):
    messages = queue.Queue()

    def read():
        try:
            for line in process.stdout:
                messages.put(line)
        finally:
            messages.put(None)

    reader = threading.Thread(target=read, daemon=True)
    reader.start()
    try:
        while True:
            try:
                line = messages.get(timeout=timeout)
            except queue.Empty:
                raise TimeoutError('No complete remote stats update') from None
            if line is None:
                return
            yield line
    finally:
        if process.poll() is None:
            process.kill()
        process.wait()
        reader.join(timeout=1)


def reconnect(run, connect, current, delay=5, max_misses=12):
    misses = 0
    while current():
        try:
            run()
        except Exception as exc:
            print('Remote stats:', type(exc).__name__, flush=True)
        time.sleep(delay)
        try:
            connect().close()
        except Exception:
            misses += 1
            if misses >= max_misses:
                return
        else:
            misses = 0
