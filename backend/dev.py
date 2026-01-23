"""
Run backend and frontend in one command.
"""

import os
import signal
import subprocess
import sys
import time


def _start_processes():
    backend_cmd = [
        sys.executable,
        "-m",
        "uvicorn",
        "backend.app:app",
        "--reload",
    ]
    frontend_cmd = ["npm", "run", "dev"]

    backend = subprocess.Popen(backend_cmd)
    frontend = subprocess.Popen(
        frontend_cmd,
        cwd=os.path.join(os.getcwd(), "frontend"),
    )
    return backend, frontend


def _wait_for_exit(backend, frontend) -> int:
    while True:
        backend_code = backend.poll()
        frontend_code = frontend.poll()
        if backend_code is not None or frontend_code is not None:
            return backend_code if backend_code is not None else frontend_code
        time.sleep(0.5)


def main() -> int:
    try:
        backend, frontend = _start_processes()
    except FileNotFoundError as exc:
        print(f"Failed to start: {exc}")
        return 1

    try:
        exit_code = _wait_for_exit(backend, frontend)
    except KeyboardInterrupt:
        for proc in (backend, frontend):
            if proc.poll() is None:
                proc.send_signal(signal.SIGINT)
        return 0

    return exit_code or 0


if __name__ == "__main__":
    raise SystemExit(main())
