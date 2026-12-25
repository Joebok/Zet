"""Deploy merged origin/main using the terminal environment and local controller."""
from __future__ import annotations

import argparse
import json
import socket
import sqlite3
from pathlib import Path
import sys
import time
import traceback
from types import SimpleNamespace
from urllib.request import urlopen
from uuid import uuid4

from zet.services.config_service import ConfigService, ConfigServiceError
from zet.services.deployment_service import DeploymentService
from zet.services.process_service import ProcessService
from zet.services.runtime_state_service import workflow_root
from zet.services.runtime_identity_service import RuntimeIdentityService
from zet.services.task_service import TaskService


UPDATE_OPERATION_TIMEOUT_SECONDS = 2700


def active_runtime(runtime_root):
    root = Path(runtime_root).resolve()
    active_path = root / "state" / "active-release.json"
    if not active_path.is_file():
        raise ValueError("No promoted release exists. Use the dashboard for the first production deployment.")
    active = json.loads(active_path.read_text(encoding="utf-8"))
    release = Path(active["release"]).resolve()
    if release.parent != root / "releases" or release.name != active["revision"]:
        raise ValueError("Active release does not match its revision inside Runtime.Root/releases.")
    config_path = release / "config.runtime.toml"
    config = ConfigService.load(config_path)
    if config.runtime_role != "production" or Path(config.runtime_root).resolve() != root:
        raise ValueError("Active config does not identify this production runtime.")
    host, port = active.get("host", "0.0.0.0"), active.get("port", 8081)
    if not isinstance(host, str) or type(port) is not int or not 1 <= port <= 65535:
        raise ValueError("Active runtime host/port is invalid.")
    identity = RuntimeIdentityService(release)
    if identity.revision != active["revision"]:
        raise ValueError("Active checkout revision differs from the promoted release record.")
    # Assemble deployment dependencies only; do not construct ZetApp or start creative services.
    task = TaskService(config.github_repository, config.github_timeout_seconds, state_root=workflow_root(config))
    context = SimpleNamespace(config=config, config_path=config_path, task_service=task,
                              runtime_identity_service=identity,
                              process_service=ProcessService(release, config_path=config_path))
    return DeploymentService(context), (host, port)


def emit_controller_output(path, offset, pending="", *, final=False):
    if not path.is_file():
        if final and pending:
            print(f"Update output: {pending}", flush=True)
            pending = ""
        return offset, pending
    with path.open("rb") as log:
        log.seek(offset)
        contents = log.read()
    if not contents:
        if final and pending:
            print(f"Update output: {pending}", flush=True)
            pending = ""
        return offset, pending
    offset += len(contents)
    text = pending + contents.decode("utf-8", errors="replace")
    lines = text.splitlines(keepends=True)
    pending = ""
    if lines and not lines[-1].endswith(("\n", "\r")) and not final:
        pending = lines.pop()
    for line in lines:
        print(f"Update output: {line.rstrip()}", flush=True)
    return offset, pending


def wait_for_update(service, operation, *, stage_only=False, timeout=UPDATE_OPERATION_TIMEOUT_SECONDS):
    path = service.root / "state" / f"deployment-{operation['id']}-status.json"
    controller_log = service.root / "state" / f"deployment-{operation['id']}.log"
    print(f"Operation {operation['id']}\nStatus: {path}\nOutput: {controller_log}", flush=True)
    deadline = time.monotonic() + timeout
    last_state = None
    last_validation = None
    last_step = None
    output_offset = 0
    pending_output = ""
    while time.monotonic() < deadline:
        # Read final status after observing exit, avoiding a stale in-flight
        # snapshot if the controller finishes between these two operations.
        exited = service.controller_process.poll() is not None
        status = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else operation
        output_offset, pending_output = emit_controller_output(
            controller_log, output_offset, pending_output, final=exited)
        if status.get("id") != operation["id"]:
            raise ValueError("Deployment status belongs to a different operation.")
        state = status.get("state")
        if state != last_state:
            print(f"Update: {state}", flush=True)
            last_state = state
        validation = status.get("validation")
        if validation and validation != last_validation:
            print(f"Validation: {validation}", flush=True)
            last_validation = validation
        step = status.get("step")
        if step and step != last_step:
            print(f"Step: {step}", flush=True)
            last_step = step
        # The controller briefly reports failed before attempting rollback. Wait
        # for its exit so the terminal reports the completed recovery outcome.
        if exited and (state == "succeeded" or (stage_only and state == "staged")):
            print(f"{'Validated' if stage_only else 'Released'} {status.get('target_revision', '')}", flush=True)
            return 0
        if exited and state in {"failed", "rolled-back", "recovery-required"}:
            print(status.get("error") or f"Update ended with {state}.", file=sys.stderr, flush=True)
            if status.get("recovery_error"):
                print(status["recovery_error"], file=sys.stderr, flush=True)
            return 1
        if exited:
            raise ValueError(f"Deployment controller exited with code {service.controller_process.returncode} "
                             f"before completing the update. Inspect {path} and {controller_log}.")
        time.sleep(1)
    raise TimeoutError(f"Stopped waiting; deployment may still be running. Inspect {path} before retrying.")


def require_available_bind(host, port):
    """Check the production bind address without relying on a TCP probe."""
    family = socket.AF_INET6 if ":" in host else socket.AF_INET
    try:
        with socket.socket(family, socket.SOCK_STREAM) as probe:
            if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
                probe.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            else:
                probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            probe.bind((host, port))
    except OSError as exc:
        raise ValueError(f"Cannot bind the production address {host}:{port}: {exc}") from exc


def deploy_stopped(service, address, *, stage_only=False, skip_tests=False):
    """Stage and start a compatible release when the old release cannot boot."""
    from contextlib import closing
    from zet.scripts.deploy_release import atomic_json, healthy, progress, release_python, run, stage, start_harvester, start_release
    from zet.services.template_publication_core import BUSY, change_lock, guard

    host, port = address
    state = service.root / "state"
    context = service.app
    config = context.config

    def require_offline():
        require_available_bind(host, port)
        process = context.process_service
        if any(process._matches(info, spec) for info in process.list_processes() for spec in process.specs()):
            raise ValueError("Stop the managed dashboard and harvester before using --offline.")

    service.templates.require_enabled()
    with change_lock(state):
        require_offline()
        if service.templates.record().get("state") in BUSY:
            raise ValueError("Finish or retry the active template publication before updating.")
        operation = service.status()["operation"]
        if operation.get("state") in {"pending", "staging", "validating", "restarting"}:
            raise ValueError("Another update is active or interrupted. Inspect its status before using --offline.")
        source = context.config_path.parent
        library = Path(config.base_library_path).resolve()
        container = Path(config.library_container_path or library).resolve()
        request = {"id": uuid4().hex, "runtime_root": str(service.root), "source_root": str(source),
                   "workflow_state_root": str(service.store.root), "config_path": str(context.config_path),
                   "mutable_state_root": config.runtime_state_path or str(source / "Config"),
                   "template_receipt": service.templates.deployment_receipt(),
                   "library_root": str(library), "library_container": str(container),
                   "previous_release": str(source), "skip_tests": skip_tests}
        def report(status, **details):
            print(f"Update: {status}", flush=True)
            if details.get("validation"):
                print(f"Validation: {details['validation']}", flush=True)

        release, revision = stage(request, report)
        progress("Checking staged reader against configured library catalog versions (read-only)")
        supported = int(run([str(release_python(release)), "-B", "-c",
                             "from zet.repositories.entity_library_repository import EntityLibraryRepository; "
                             "print(EntityLibraryRepository.SCHEMA_VERSION)"], cwd=release, label="Read supported catalog schema version"))
        roots = [container, *(path for path in container.iterdir()
                              if path.is_dir() and (path / "universe.json").is_file())]
        for root in {*roots, library}:
            catalog = root / "catalog.sqlite3"
            if catalog.is_file():
                progress(f"Checking catalog compatibility: {catalog}")
                with closing(sqlite3.connect(catalog.as_uri() + "?mode=ro", uri=True)) as db:
                    version = db.execute("PRAGMA user_version").fetchone()[0]
                if version > supported:
                    raise ValueError(f"The staged release cannot open catalog v{version}: {catalog}")
        if stage_only:
            print(f"Validated {revision}", flush=True)
            return 0
        require_offline()
        guard(source, release, request["template_receipt"], request["config_path"])
        print("Update: starting offline release", flush=True)
        started = start_release(release, host, port, state)
        try:
            healthy(f"http://127.0.0.1:{port}", revision, None, timeout=60,
                    log_path=state / "production.log")
            atomic_json(state / "active-release.json",
                        {"release": str(release), "revision": revision, "host": host, "port": port})
        except Exception:
            if started.poll() is None:
                started.terminate()
                started.wait(timeout=15)
            raise
        start_harvester(release)
        print(f"Released {revision}", flush=True)
        return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime-root", type=Path, help="Defaults to Runtime.Root in the project config.toml.")
    parser.add_argument("--stage-only", action="store_true", help="Validate without stopping or promoting production.")
    parser.add_argument("--offline", action="store_true", help="Stage and start with production stopped.")
    parser.add_argument("--skip-tests", action="store_true",
                        help="Skip the E2E suite and stop every process listening on TCP port 8765.")
    args = parser.parse_args(argv)
    try:
        root = args.runtime_root
        if root is None:
            root = ConfigService.load(Path(__file__).resolve().parents[2] / "config.toml").runtime_root
            if not root:
                raise ValueError("Runtime.Root is not configured; pass --runtime-root.")
        print(f"Update: checking active production runtime at {root}", flush=True)
        service, address = active_runtime(root)
        if args.offline:
            from zet.scripts.deploy_release import update_log
            with update_log(service.root / "state" / f"offline-update-{uuid4().hex}.log"):
                try:
                    return deploy_stopped(service, address, stage_only=args.stage_only, skip_tests=args.skip_tests)
                except Exception:
                    traceback.print_exc()
                    raise
        print(f"Update: checking production health and boot identity on port {address[1]}", flush=True)
        with urlopen(f"http://127.0.0.1:{address[1]}/api/health", timeout=5) as response:
            health = json.load(response)
        if not health.get("boot_id"):
            raise ValueError("The running dashboard did not report its boot identity.")
        print("Validating merged origin/main" if args.stage_only else "Updating production from merged origin/main", flush=True)
        operation = service.start(health["boot_id"], stage_only=args.stage_only,
                                  skip_tests=args.skip_tests, runtime_address=address)
        return wait_for_update(service, operation, stage_only=args.stage_only)
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, ConfigServiceError) as exc:
        print(f"Update failed: {exc}", file=sys.stderr, flush=True)
        return 1
    except KeyboardInterrupt:
        print("Stopped waiting. An already launched deployment continues; inspect its status before retrying.", file=sys.stderr, flush=True)
        return 130


if __name__ == "__main__":
    sys.exit(main())
