"""Create, verify, or restore one selective Zet library snapshot."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
import sys

from zet.services.library_backup_restore import restore
from zet.services.library_backup_service import capture, destination_lock, validate_backup


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    take = sub.add_parser("capture")
    take.add_argument("--source", type=Path, required=True)
    take.add_argument("--destination", type=Path, required=True)
    check = sub.add_parser("verify")
    check.add_argument("--backup", type=Path, required=True)
    put_back = sub.add_parser("restore")
    put_back.add_argument("--backup", type=Path, required=True)
    put_back.add_argument("--destination", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "capture":
            result = capture(args.source, args.destination)
            print(f"Captured {len(result['files'])} files")
        elif args.command == "verify":
            with destination_lock(args.backup):
                result = validate_backup(args.backup)
            print(f"Verified {len(result['files'])} files")
        else:
            restore(args.backup, args.destination)
            print(f"Restored library to {args.destination}")
        return 0
    except (OSError, ValueError, KeyError, TypeError, sqlite3.Error) as exc:
        message = f"{datetime.now(timezone.utc).isoformat()} Library backup failed: {exc}"
        log_root = args.destination if args.command == "capture" else args.backup
        try:
            log_root.mkdir(parents=True, exist_ok=True)
            log_path = log_root / "backup-errors.log"
            previous = log_path.read_text(encoding="utf-8") if log_path.is_file() else ""
            log_path.write_text((previous + message + "\n")[-65536:], encoding="utf-8")
        except OSError as log_error:
            print(f"Could not write backup log: {log_error}", file=sys.stderr)
        print(message, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
