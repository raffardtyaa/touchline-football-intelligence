"""Create a credential-free archive of this research release from committed files."""

import subprocess
from pathlib import Path
from zipfile import ZipFile

from lab.football.data import ROOT


def package():
    folder = ROOT / ".local"
    folder.mkdir(exist_ok=True)
    tmp = folder / "release.tmp"
    args = [
        "git",
        "archive",
        "--format=zip",
        "--prefix=touchline/",
        "-o",
        str(tmp),
        "HEAD",
        "--",
        "README.md",
        ".env.example",
        ".gitignore",
        "alembic.ini",
        "compose.yaml",
        "migrations",
        "docs",
        "tests",
        "web",
        "research",
        "data/raw",
        "data/observations",
        "data/historical",
        "lab",
        "scripts",
        "uv.lock",
        "pyproject.toml",
    ]
    subprocess.run(args, cwd=ROOT, check=True)
    with ZipFile(tmp) as z:
        for name in z.namelist():
            p = Path(name)
            if (
                ".local" in p.parts
                or "node_modules" in p.parts
                or ".venv" in p.parts
                or ".next" in p.parts
                or p.name.endswith((".env", ".pem", ".sqlite", ".har"))
                or p.name.startswith(".env")
                and p.name != ".env.example"
            ):
                raise ValueError(f"Unexpected archive entry {name}")
        if z.testzip() is not None:
            raise ValueError("Integrity check failed")
        for path in [
            "README.md",
            "research/PROGRESS.md",
            "lab/football/backtest.py",
            "web/package-lock.json",
            "research/experiments/results-v1.0/summary.json",
        ]:
            if not z.read("touchline/" + path):
                raise ValueError(path)
        print("Validated", len([i for i in z.infolist() if not i.is_dir()]), "files")
    tmp.replace(folder / "touchline.zip")


if __name__ == "__main__":
    package()
