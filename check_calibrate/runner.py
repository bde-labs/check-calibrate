import os
import selectors
import shutil
import signal
import subprocess
import tempfile
import time
from pathlib import Path
from typing import List

from .manifest import Control, Manifest
from .report import Result

MAX_OUTPUT_BYTES = 1024 * 1024


def run(target: Path, manifest: Manifest) -> List[Result]:
    results = []
    for control in manifest.controls:
        results.append(run_control(target, control, manifest.timeout_seconds))
    return results


def run_control(target: Path, control: Control, timeout: int) -> Result:
    with tempfile.TemporaryDirectory(prefix='check-calibrate-') as temporary:
        copy = Path(temporary) / 'target'
        shutil.copytree(target, copy, symlinks=True)
        for path in control.delete:
            destination = copy / path
            if not os.path.lexists(destination):
                continue
            if destination.is_dir() and not destination.is_symlink():
                shutil.rmtree(destination)
            else:
                destination.unlink()
        if control.overlay is not None:
            # Remove symlinks at overlay destinations before copying through them.
            for root, dirs, files in os.walk(control.overlay):
                relative = Path(root).relative_to(control.overlay)
                for name in dirs + files:
                    dest = copy / relative / name
                    if dest.is_symlink():
                        dest.unlink()
            shutil.copytree(control.overlay, copy, dirs_exist_ok=True)
        env = {key: os.environ[key] for key in ('PATH', 'HOME', 'LANG', 'LC_ALL', 'TMPDIR') if key in os.environ}
        env['PYTHONDONTWRITEBYTECODE'] = '1'
        process = subprocess.Popen(['bash', 'check'], cwd=copy, start_new_session=True,
                                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env)
        captured = bytearray()
        deadline = time.monotonic() + timeout
        with selectors.DefaultSelector() as selector:
            output = process.stdout
            assert output is not None
            os.set_blocking(output.fileno(), False)
            selector.register(output, selectors.EVENT_READ)

            def drain() -> bool:
                try:
                    data = os.read(output.fileno(), 65536)
                except BlockingIOError:
                    return True
                if not data:
                    selector.unregister(output)
                    return False
                captured.extend(data)
                if len(captured) > MAX_OUTPUT_BYTES:
                    del captured[:-MAX_OUTPUT_BYTES]
                return True

            try:
                while True:
                    status = process.poll()
                    if status is not None:
                        outcome = 'pass' if status == 0 else 'fail'
                        break
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        outcome = 'timeout'
                        break
                    for _key, _mask in selector.select(min(remaining, 0.1)):
                        drain()
            finally:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                process.wait()
            # Drain only immediately available data. A detached child can keep
            # the pipe open, or write forever, after the check has stopped.
            for _ in range(16):
                if not selector.select(0):
                    break
                if not drain():
                    break
            output.close()
        return Result(control.name, control.expect, outcome, captured.decode('utf-8', errors='replace'))
