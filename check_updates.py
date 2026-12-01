"""Shows your current app version and the latest one on GitHub, and tells you
how to update. Run it alone or use update_windows.bat."""
from __future__ import annotations

import json
import urllib.request

from app import __version__

REPO = "T3ND41/AnimeAudioPackManager"
BRANCH = "feature/full-application"


def get_remote_version() -> str | None:
    """Read the version line of app/__init__.py on GitHub."""
    url = f"https://raw.githubusercontent.com/{REPO}/{BRANCH}/app/__init__.py"
    try:
        with urllib.request.urlopen(url, timeout=10) as resp:
            text = resp.read().decode("utf-8")
        for line in text.splitlines():
            if line.startswith("__version__"):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    except Exception:
        return None
    return None


def main() -> int:
    print(f"Installed version : {__version__}")
    remote = get_remote_version()
    if remote is None:
        print("Could not reach GitHub to check for updates "
              "(offline or blocked). You are on the installed version above.")
        return 0
    print(f"Latest on GitHub   : {remote}")
    if remote == __version__:
        print("You are up to date.")
    else:
        print(f"An update is available ({__version__} -> {remote}).")
        print("Run update_windows.bat (git clone) or re-download the ZIP.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())