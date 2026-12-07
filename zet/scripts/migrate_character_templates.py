"""One-time current-master migration; report is read-only to the target library."""
import argparse
import json
from pathlib import Path

from zet.services.character_template_migration_service import apply, digest, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("report", "apply", "resume", "restore"))
    parser.add_argument("--library-root", required=True)
    parser.add_argument("--evidence", required=True)
    parser.add_argument("--migration", choices=("grouped-roles", "head-edit-description"), default="grouped-roles")
    parser.add_argument("--approved-manifest-sha256")
    parser.add_argument("--runtime-state")
    parser.add_argument("--queue-root")
    parser.add_argument("--compatible-runtime", action="store_true")
    parser.add_argument("--writers-quiesced", action="store_true")
    args = parser.parse_args()
    if args.action == "report":
        result = report(args.library_root, args.evidence, args.migration)
        print(json.dumps({"root": result["root"], "files": len(result["files"]),
                          "blocked": [r for r in result["files"] if r["status"] == "blocked"],
                          "manifest_sha256": digest((Path(args.evidence) / "manifest.json").read_bytes())}, indent=2))
    else:
        print(json.dumps(apply(args.evidence, root=args.library_root,
                              approved_hash=args.approved_manifest_sha256,
                              runtime_state=args.runtime_state, queue_root=args.queue_root,
                              compatible_runtime=args.compatible_runtime,
                              writers_quiesced=args.writers_quiesced,
                              restore=args.action == "restore"), indent=2))


if __name__ == "__main__":
    main()
