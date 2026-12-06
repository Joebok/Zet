"""Manage persistent Zet dev sessions."""
import argparse
import json
from pathlib import Path
import sys

from zet.services.dev_environment_service import (
    activate, launch_session, stage_character_container, stage_narrative_target,
    stage_job, stage_workflow, stage_universe, reset_session, stop_session,
)
from zet.services.config_service import ConfigService


class CopyProgress:
    def __init__(self):
        self.files = 0
        self.bytes = 0
        self.next_report = 64 * 1024 * 1024

    def __call__(self, item):
        self.files += 1
        self.bytes += int(item.get("size", 0))
        if self.files == 1 or self.files % 25 == 0 or self.bytes >= self.next_report:
            print(f"Copied {self.files} files ({self.bytes / (1024 * 1024):.1f} MiB)", file=sys.stderr)
            while self.bytes >= self.next_report:
                self.next_report += 64 * 1024 * 1024

    def finish(self):
        print(f"Copy complete: {self.files} files ({self.bytes / (1024 * 1024):.1f} MiB)", file=sys.stderr)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    stage = commands.add_parser("stage-universe", help="Copy a descriptor-backed universe into an isolated dev session")
    stage.add_argument("--source-config", type=Path, required=True)
    stage.add_argument("--universe", required=True)
    stage.add_argument("--session-id")
    stage.add_argument("--exclude-deleted", action="store_true",
                       help="Omit archived deletions when only active workflows are needed")
    job = commands.add_parser("stage-job", help="Copy a universe and one pending source queue job as held evidence")
    job.add_argument("--source-config", type=Path, required=True)
    job.add_argument("--universe", required=True)
    job.add_argument("--job-id", required=True)
    job.add_argument("--session-id")
    job.add_argument("--session", type=Path, help="Append this pending job to an existing held session")
    workflow = commands.add_parser("stage-workflow", help="Copy one saved continuation as held evidence")
    workflow.add_argument("--source-config", type=Path, required=True)
    workflow.add_argument("--universe", required=True)
    workflow.add_argument("--workflow-id", required=True)
    workflow.add_argument("--session-id")
    workflow.add_argument("--session", type=Path, help="Append this continuation to an existing held session")
    narrative = commands.add_parser("stage-narrative-target", help="Copy one Narrative target and referenced files")
    narrative.add_argument("--source-config", type=Path, required=True)
    narrative.add_argument("--universe", required=True)
    narrative.add_argument("--story", required=True)
    narrative.add_argument("--scene", required=True)
    narrative.add_argument("--target", required=True)
    narrative.add_argument("--session-id")
    container = commands.add_parser("stage-character-container", help="Copy one character Asset Container and referenced files")
    container.add_argument("--source-config", type=Path, required=True)
    container.add_argument("--universe", required=True)
    container.add_argument("--character", required=True)
    container.add_argument("--phase", required=True)
    container.add_argument("--pipeline", required=True)
    container.add_argument("--costume", default="")
    container.add_argument("--session-id")
    reset = commands.add_parser("reset", help="Remove one marked dev session and its runtime")
    reset.add_argument("session", type=Path)
    stop = commands.add_parser("stop", help="Stop only the recorded Zet and AI_Proxy processes for a dev session")
    stop.add_argument("session", type=Path)
    inspect = commands.add_parser("inspect", help="Show the recorded state and copy totals for a dev session")
    inspect.add_argument("session", type=Path)
    launch = commands.add_parser("launch", help="Run a worktree with an isolated dev session and private AI_Proxy queue")
    launch.add_argument("session", type=Path)
    launch.add_argument("--worktree", type=Path, required=True)
    run = commands.add_parser("activate", help="Release a staged job or continuation for normal dev processing")
    run.add_argument("--config", type=Path, required=True)
    run.add_argument("--job-id", default="")
    run.add_argument("--workflow-id", default="")
    args = parser.parse_args(argv)
    try:
        if args.command == "stage-universe":
            progress = CopyProgress()
            session = stage_universe(args.source_config, args.universe, session_id=args.session_id,
                                     on_copy=progress, exclude_deleted=args.exclude_deleted)
            progress.finish()
            print(json.dumps({"session": str(session),
                              "config": str(session / "config.toml"),
                              "status": "ready"}, indent=2))
        elif args.command == "stage-job":
            progress = CopyProgress()
            session = stage_job(args.source_config, args.universe, args.job_id,
                                session_id=args.session_id, session_path=args.session,
                                on_copy=progress)
            progress.finish()
            print(json.dumps({"session": str(session), "config": str(session / "config.toml"),
                              "job_id": args.job_id, "status": "ready", "held": True}, indent=2))
        elif args.command == "stage-workflow":
            progress = CopyProgress()
            session = stage_workflow(args.source_config, args.universe, args.workflow_id,
                                     session_id=args.session_id, session_path=args.session,
                                     on_copy=progress)
            progress.finish()
            manifest = json.loads((session / "session.json").read_text(encoding="utf-8"))
            print(json.dumps({"session": str(session), "config": str(session / "config.toml"),
                              "workflow_id": args.workflow_id, "status": manifest.get("status"),
                              "held": True,
                              "pending_request_ids": manifest.get("workflow_evidence", {}).get(args.workflow_id, {}).get("pending_request_ids", []),
                              "replayed_request_ids": manifest.get("workflow_evidence", {}).get(args.workflow_id, {}).get("replay_request_ids", []),
                              "missing_dependencies": manifest.get("workflow_evidence", {}).get(args.workflow_id, {}).get("missing_dependencies", [])}, indent=2))
        elif args.command == "stage-narrative-target":
            progress = CopyProgress()
            session = stage_narrative_target(args.source_config, args.universe, args.story,
                                             args.scene, args.target, session_id=args.session_id,
                                             on_copy=progress)
            progress.finish()
            print(json.dumps({"session": str(session), "config": str(session / "config.toml"),
                              "status": "ready"}, indent=2))
        elif args.command == "stage-character-container":
            progress = CopyProgress()
            session = stage_character_container(args.source_config, args.universe, args.character,
                                                args.phase, args.pipeline, args.costume,
                                                session_id=args.session_id, on_copy=progress)
            progress.finish()
            print(json.dumps({"session": str(session), "config": str(session / "config.toml"),
                              "status": "ready"}, indent=2))
        elif args.command == "reset":
            reset_session(args.session)
        elif args.command == "stop":
            stop_session(args.session)
        elif args.command == "inspect":
            session = args.session.expanduser().resolve(strict=True)
            marker = session / "session.json"
            if not marker.is_file():
                raise ValueError("Inspect requires a marked dev session.")
            manifest = json.loads(marker.read_text(encoding="utf-8"))
            copied = manifest.get("files", [])
            config = ConfigService.load(session / "config.toml")
            from zet.services.dev_environment_service import (
                active_job_ids, active_work_ids, held_job_ids, held_work_ids,
            )
            print(json.dumps({"session": str(session), "status": manifest.get("status"),
                              "universe_id": manifest.get("universe_id"),
                              "selector": manifest.get("selector"),
                              "file_count": len(copied),
                              "copied_bytes": sum(int(item.get("size", 0)) for item in copied),
                              "missing_dependencies": manifest.get("missing_dependencies", []),
                              "excluded_entries": manifest.get("excluded_entries", []),
                              "held_job_ids": sorted(held_job_ids(config)),
                              "activated_job_ids": sorted(active_job_ids(config)),
                              "held_workflow_ids": sorted(held_work_ids(config)),
                              "activated_workflow_ids": sorted(active_work_ids(config)),
                              "prepared_at": manifest.get("prepared_at"),
                              "cancelled_state_count": manifest.get("cancelled_state_count", 0),
                              "prepared_owner_count": manifest.get("prepared_owner_count", 0),
                              "worktree": manifest.get("worktree", ""),
                              "worktree_revision": manifest.get("worktree_revision", ""),
                              "worktree_dirty": manifest.get("worktree_dirty", False),
                              "proxy_project": manifest.get("proxy_project", ""),
                              "proxy_revision": manifest.get("proxy_revision", ""),
                              "proxy_dirty": manifest.get("proxy_dirty", False),
                              "url": f"http://127.0.0.1:{manifest['port']}" if manifest.get("port") else "",
                              "zet_pid": manifest.get("zet_pid"), "proxy_pid": manifest.get("proxy_pid")}, indent=2))
        elif args.command == "launch":
            print(json.dumps(launch_session(args.session, args.worktree), indent=2))
        else:
            config = ConfigService.load(args.config)
            print(activate(config, job_id=args.job_id, workflow_id=args.workflow_id))
        return 0
    except (OSError, ValueError, RuntimeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())

