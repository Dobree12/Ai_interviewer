"""
Run backend and frontend in one command.
"""

import os
import signal
import subprocess
import sys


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
    frontend = subprocess.Popen(frontend_cmd, cwd=os.path.join(os.getcwd(), "frontend"))
    return backend, frontend


def main() -> int:
    try:
        backend, frontend = _start_processes()
    except FileNotFoundError as exc:
        print(f"Failed to start: {exc}")
        return 1

    try:
        backend.wait()
        frontend.wait()
    except KeyboardInterrupt:
        for proc in (backend, frontend):
            if proc.poll() is None:
                proc.send_signal(signal.SIGINT)
        return 0

    return backend.returncode or frontend.returncode or 0


if __name__ == "__main__":
    raise SystemExit(main())