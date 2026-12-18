"""Foreground launcher for the private, single-user preview."""

import argparse
import os
import signal
import socket
import subprocess
import sys
import time
from urllib.error import URLError
from urllib.request import urlopen

from .football.data import ROOT


def stop(*_):
    raise SystemExit(0)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=3000)
    args = parser.parse_args()
    if not (ROOT / "web/.next/BUILD_ID").is_file():
        raise SystemExit("Build the web app first")
    for address in [("127.0.0.1", 8765), (args.host, args.port)]:
        with socket.socket() as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            sock.bind(address)
    env = dict(
        os.environ,
        NEXT_TELEMETRY_DISABLED="1",
        OMP_NUM_THREADS="1",
        OPENBLAS_NUM_THREADS="1",
    )
    if not env.get("DATABASE_URL"):
        subprocess.run(
            [sys.executable, "-m", "alembic", "upgrade", "head"],
            cwd=ROOT,
            check=True,
            env=env,
        )
    children = []
    signal.signal(signal.SIGTERM, stop)
    try:
        children.append(
            subprocess.Popen(
                [
                    sys.executable,
                    "-m",
                    "uvicorn",
                    "lab.api.app:app",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    "8765",
                ],
                cwd=ROOT,
                env=env,
            )
        )
        for _ in range(100):
            if children[0].poll() is not None:
                raise RuntimeError("API failed to start")
            try:
                with urlopen("http://127.0.0.1:8765/v1/shortlist", timeout=2) as r:
                    if r.status == 200:
                        break
            except (URLError, TimeoutError):
                time.sleep(0.3)
        else:
            raise TimeoutError("API unavailable")
        children.append(
            subprocess.Popen(
                [
                    "node",
                    "node_modules/next/dist/bin/next",
                    "start",
                    "--hostname",
                    args.host,
                    "--port",
                    str(args.port),
                ],
                cwd=ROOT / "web",
                env={
                    k: v
                    for k, v in env.items()
                    if k
                    not in {
                        "THE_ODDS_API_KEY",
                        "API_FOOTBALL_KEY",
                        "DATABASE_URL",
                        "POSTGRES_PASSWORD",
                    }
                },
            )
        )
        while all(p.poll() is None for p in children):
            time.sleep(1)
        raise RuntimeError("A service exited")
    finally:
        for p in children:
            if p.poll() is None:
                p.terminate()
        for p in children:
            p.wait(timeout=20)


if __name__ == "__main__":
    main()
