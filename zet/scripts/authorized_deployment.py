"""Run an explicitly authorized deployment manager outside coding worker mode."""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import subprocess
import sys


MANAGERS = {
    "production": "zet.scripts.update_release",
    "test": "zet.scripts.manage_test_release",
}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", choices=MANAGERS)
    parser.add_argument("arguments", nargs=argparse.REMAINDER)
    args = parser.parse_args(argv)
    env = os.environ.copy()
    env.pop("ZET_WORKER_MODE", None)
    command = [sys.executable, "-B", "-u", "-m", MANAGERS[args.target], *args.arguments]
    try:
        return subprocess.run(command, cwd=Path(__file__).resolve().parents[2], env=env).returncode
    except OSError as exc:
        print(f"Could not start the authorized {args.target} deployment manager: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("Stopped waiting for the deployment manager; inspect deployment status before retrying.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
