#!/usr/bin/env python3
# Install dependencies and create runtime directories.

import json
import subprocess
import sys
from pathlib import Path


def run_command(cmd: str) -> bool:
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"Command failed: {cmd}")
        print(result.stderr)
        return False
    return True


def main() -> None:
    print("Installing Advanced Face Search")
    if sys.version_info < (3, 7):
        print("Python 3.7+ is required")
        return

    # requirements = ["face-recognition", "opencv-python", "numpy", "requests", "Pillow"]
    # for dep in requirements:
    #     if not run_command(f"{sys.executable} -m pip install {dep}"):
    #         return
    if not run_command(f"{sys.executable} -m pip install -r {base_dir / 'requirements.txt'}"):
        return

    base_dir = Path(__file__).parent
    for name in ("data", "cache", "temp", "results", "test_reference", "test_database"):
        (base_dir / name).mkdir(exist_ok=True)

    config_path = base_dir / "config.json"
    if not config_path.exists():
        config = {
            "api_keys": {
                "google_search": "HIER_GOOGLE_API_KEY_EINTRAGEN",
                "google_cse_id": "HIER_CSE_ID_EINTRAGEN",
                "bing_search": "HIER_BING_API_KEY_EINTRAGEN",
                "serpapi": "HIER_SERPAPI_KEY_EINTRAGEN",
                "pixabay": "HIER_PIXABAY_KEY_EINTRAGEN",
                "unsplash": "HIER_UNSPLASH_KEY_EINTRAGEN",
            }
        }
        config_path.write_text(json.dumps(config, indent=2), encoding="utf-8")
        print("Created config.json; add API keys if needed.")

    print("Install complete")


if __name__ == "__main__":
    main()
