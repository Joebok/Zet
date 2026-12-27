"""Create, verify, or restore one selective Zet library snapshot."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
import sys

from zet.services.library_backup_restore import restore
from zet.services.library_backup_service import capture, destination_lock, validate_backup, progress_manifest, digest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    take = sub.add_parser("capture")
    take.add_argument("--source", type=Path, required=True)
    take.add_argument("--destination", type=Path, required=True)
    check = sub.add_parser("verify")
    check.add_argument("--backup", type=Path, required=True)
    check.add_argument("--checkpoint", action="store_true")
    put_back = sub.add_parser("restore")
    put_back.add_argument("--backup", type=Path, required=True)
    put_back.add_argument("--destination", type=Path, required=True)
    put_back.add_argument("--files-only", action="store_true")
    put_back.add_argument("--checkpoint", action="store_true")
    args = parser.parse_args()
    try:
        if args.command == "capture":
            result = capture(args.source, args.destination)
            counts = result["counts"]
            print(f"Captured {len(result['files'])} files "
                  f"({counts['copied']} copied, {counts['reused']} reused, "
                  f"{counts['retained']} retained from an earlier capture)")
            if result.get("issues"):
                print(f"Backup completed with {len(result['issues'])} issues. "
                      "See backup-errors.log for operation and saved-byte status.", file=sys.stderr)
                return 2
        elif args.command == "verify":
            with destination_lock(args.backup):
                result = progress_manifest(args.backup) if args.checkpoint else validate_backup(args.backup)
                if args.checkpoint:
                    for item in result["files"]:
                        blob = args.backup / "blobs" / item["sha256"]
                        if not blob.is_file() or digest(blob) != (item["sha256"], item["size"]):
                            raise ValueError(f"Checkpoint blob failed verification for {item['path']}")
            print(f"Verified {len(result['files'])} files")
        else:
            if args.checkpoint and not args.files_only:
                parser.error("--checkpoint requires --files-only")
            skipped = restore(args.backup, args.destination, files_only=args.files_only,
                              checkpoint=args.checkpoint)
            print(f"Restored library to {args.destination}")
            if skipped:
                print(f"Skipped {skipped} unavailable checkpoint files", file=sys.stderr)
                return 2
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
