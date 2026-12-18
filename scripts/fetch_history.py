"""Acquire a small, public domain sample. Never overwrite originals."""

import hashlib
import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path

folder = Path("data/historical")
folder.mkdir(parents=True, exist_ok=True)
for year in range(2020, 2025):
    for league in ["en.1", "de.1"]:
        season = f"{year}-{(year + 1) % 100}"
        name = f"{season}-{league}"
        url = f"https://raw.githubusercontent.com/openfootball/football.json/master/{season}/{league}.json"
        target = folder / f"{name}.json"
        if target.exists():
            continue
        data = subprocess.check_output(["curl", "-fsSL", "--max-time", "35", url])
        games = json.loads(data)["matches"]
        print(name, len(games), games[0], flush=True)
        with target.open("xb") as f:
            f.write(data)
        with (folder / f"{name}.meta").open("x") as f:
            json.dump(
                {
                    "url": url,
                    "sha256": hashlib.sha256(data).hexdigest(),
                    "accessed_at": datetime.now(UTC).isoformat(),
                    "license": "Public domain, OpenFootball football.json README",
                    "season": season,
                    "league": league,
                },
                f,
                indent=2,
            )
