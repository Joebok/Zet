"""Run Zet against an isolated copy of the small local test library."""
from __future__ import annotations

import argparse
import asyncio
import atexit
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import webbrowser
from urllib.error import URLError
from urllib.request import urlopen

import uvicorn
from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SEED = PROJECT_ROOT / "tests" / "library"
RESULTS_ROOT = Path(os.environ.get("ZET_TEST_RESULTS_ROOT") or
                    Path(tempfile.gettempdir()) / "Zet-test-results" / PROJECT_ROOT.name).expanduser().resolve()
RUN_ROOT = RESULTS_ROOT / "narrative-e2e"


def scenario_slug(value: str) -> str:
    safe = "".join(char.lower() if char.isalnum() else "-" for char in value).strip("-")
    return "-".join(part for part in safe.split("-") if part)[:70] or "failed"


def live_preflight(root: Path) -> list[str]:
    blockers = []
    model = os.environ.get("ZET_LIVE_TEST_NARRATIVE_MODEL", "").strip()
    checkpoint = os.environ.get("ZET_LIVE_TEST_CHECKPOINT", "").strip()
    comfy = os.environ.get("ZET_LIVE_TEST_COMFYUI_URL", "http://127.0.0.1:8188").rstrip("/")
    if not model:
        blockers.append("Set ZET_LIVE_TEST_NARRATIVE_MODEL to an installed Ollama model.")
    if not checkpoint:
        blockers.append("Set ZET_LIVE_TEST_CHECKPOINT to an installed ComfyUI checkpoint.")
    proxy_root = PROJECT_ROOT.parent / "AI_Proxy"
    proxy_python = proxy_root / ".venv" / "Scripts" / "python.exe" if os.name == "nt" else proxy_root / ".venv" / "bin" / "python"
    if not proxy_python.is_file():
        blockers.append(f"AI Proxy interpreter not found: {proxy_python}")
    else:
        try:
            result = subprocess.run([str(proxy_python), "-c", "import sys, file_proxy; assert sys.version_info.major == 3"],
                                    capture_output=True, text=True, timeout=5, check=False)
            if result.returncode:
                blockers.append("AI Proxy Python 3 cannot import its File Proxy runtime.")
        except (OSError, subprocess.TimeoutExpired):
            blockers.append("AI Proxy Python 3 failed its runtime preflight.")
    try:
        with urlopen(comfy + "/system_stats", timeout=3):
            pass
        with urlopen(comfy + "/models/checkpoints", timeout=3) as response:
            checkpoints = json.loads(response.read().decode("utf-8"))
        if checkpoint and checkpoint not in checkpoints:
            blockers.append(f"ComfyUI checkpoint is unavailable: {checkpoint}")
    except (OSError, URLError, ValueError, TimeoutError):
        blockers.append(f"ComfyUI is not ready at {comfy}.")
    if model:
        try:
            with urlopen("http://127.0.0.1:11434/api/tags", timeout=3) as response:
                models = json.loads(response.read().decode("utf-8")).get("models", [])
            if model not in {str(item.get("name") or "") for item in models}:
                blockers.append(f"Ollama model is unavailable: {model}")
        except (OSError, URLError, ValueError, TimeoutError):
            blockers.append("Ollama is not ready at http://127.0.0.1:11434.")
    try:
        result = subprocess.run([sys.executable, "-c", "import sys, AI_Manager.ollama_proxy_worker, AI_Manager.local_image_proxy_worker; assert sys.version_info.major == 3"],
                                cwd=PROJECT_ROOT, capture_output=True, text=True, timeout=5, check=False)
        if result.returncode:
            blockers.append("The verified Zet Python 3 interpreter cannot load the registered live workers.")
    except (OSError, subprocess.TimeoutExpired):
        blockers.append("The verified Zet Python 3 interpreter failed its worker preflight.")
    return blockers


def start_private_proxy(root: Path, config: Path, comfy_url: str):
    proxy_root = PROJECT_ROOT.parent / "AI_Proxy"
    proxy_python = proxy_root / ".venv" / "Scripts" / "python.exe" if os.name == "nt" else proxy_root / ".venv" / "bin" / "python"
    registry = root / "registry"
    registry.mkdir(parents=True, exist_ok=True)
    registry_data = {"subscriber_id": "zet", "workers": {
        name: {"backend": provider, "command": [str(proxy_python), "-m", "file_proxy.ai_worker", "--provider", provider],
               "working_directory": str(proxy_root), "timeout_seconds": 7600}
        for name, provider in (("ai_ollama", "ollama"), ("ai_codex", "codex"), ("ai_comfyui", "comfyui"))}}
    (registry / "zet.json").write_text(json.dumps(registry_data, indent=2), encoding="utf-8")
    runtime = {"runtime_dir": str(root / "AI_Proxy_Runtime"),
               "managed_comfyui": {"enabled": False, "upstream": comfy_url},
               "queue_wait_seconds": 600, "generation_settlement_seconds": 1200}
    runtime_path = root / "runtime-config.json"
    runtime_path.write_text(json.dumps(runtime, indent=2), encoding="utf-8")
    validation = subprocess.run(
        [str(proxy_python), "-m", "file_proxy.cli", "--root", str(root / "Queue"),
         "--registry-dir", str(registry), "--runtime-config", str(runtime_path),
         "validate-subscriber", "zet"],
        cwd=proxy_root, capture_output=True, text=True, timeout=10, check=False,
    )
    if validation.returncode:
        raise RuntimeError(f"Private AI Proxy configuration is invalid: {validation.stderr.strip() or validation.stdout.strip()}")
    log = (root / "ai-proxy.log").open("ab")
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
    try:
        return subprocess.Popen([str(proxy_python), "-m", "file_proxy.cli", "--root", str(root / "Queue"),
                                 "--registry-dir", str(registry), "--runtime-config", str(runtime_path),
                                 "run", "--external-comfyui"], cwd=proxy_root, stdout=log,
                                stderr=subprocess.STDOUT, creationflags=flags)
    finally:
        log.close()


def prepare(mode: str, fixture_root: Path | None = None) -> Path:
    root = (fixture_root or RUN_ROOT / mode).resolve()
    if fixture_root and (root == RESULTS_ROOT or not root.is_relative_to(RESULTS_ROOT)):
        raise RuntimeError(f"Refusing to prepare unexpected test path: {root}")
    if root.exists():
        shutil.rmtree(root)
    library = root / "Library"
    queue = root / "Queue"
    library.mkdir(parents=True)
    shutil.copytree(SEED / "Test", library / "Test")
    shutil.copytree(PROJECT_ROOT / "Shared_Library" / "Characters" / "_Shared",
                    root / "Shared_Library" / "Characters" / "_Shared")
    (root / "Config").mkdir()
    for name in ("Prompt_Section_Metadata.json", "Local_Render_Presets.json"):
        shutil.copy2(PROJECT_ROOT / "Config" / name, root / "Config" / name)
    universe = library / "Test"
    for folder in ("Assets", "PipelineCandidates", "_state", "images", "Stories"):
        (universe / folder).mkdir(parents=True, exist_ok=True)
    queue.mkdir()
    config = root / "config.toml"
    base = library.as_posix()
    queue_path = queue.as_posix()
    live_model = os.environ.get("ZET_LIVE_TEST_NARRATIVE_MODEL", "general:latest") if mode == "live" else "general:latest"
    comfy_url = os.environ.get("ZET_LIVE_TEST_COMFYUI_URL", "http://127.0.0.1:8188") if mode == "live" else "http://127.0.0.1:8188"
    checkpoint = os.environ.get("ZET_LIVE_TEST_CHECKPOINT", "test-placeholder") if mode == "live" else "test-placeholder"
    config.write_text(
        "[BaseFolders]\n"
        f'BaseLibraryPath = "{base}"\n'
        'BaseCharacterPath = "Characters"\n'
        'BaseAssetPath = "Assets"\n'
        'BasePipelinePath = "PipelineCandidates"\n'
        f'BaseAIQueuePath = "{queue_path}"\n\n'
        "[Storage]\n"
        f'Root = {json.dumps(str(((root / "Storage") if fixture_root else (Path(tempfile.gettempdir()) / f"Zet-E2E-{os.getpid()}-{mode}")).as_posix()))}\n'
        'Indexes = "Indexes"\nQueueState = "QueueState"\n'
        'MigrationState = "MigrationState"\nWorkflowState = "WorkflowState"\n\n'
        "[AIHarvest]\nAutoEnabled = false\n\n"
        '[Runtime]\nRole = "development"\n'
        f'Root = {json.dumps((root / "Runtime").as_posix())}\n\n'
        f'[AIModels]\nNarrativeScene = {json.dumps(live_model)}\nCodexDefault = "gpt-6-luna"\n\n'
        f'[ComfyUI]\nServerURL = {json.dumps(comfy_url)}\nCheckpoint = {json.dumps(checkpoint)}\n'
        "[Render]\nBackend = \"manual_chatgpt\"\n",
        encoding="utf-8",
    )
    shutil.copy2(library / "Test" / "responses" / "render-1344x768.png", root / "render-1344x768.png")
    shutil.copy2(library / "Test" / "responses" / "render-1216x832.png", root / "render-1216x832.png")
    with Image.open(root / "render-1344x768.png") as prepared:
        prepared.resize((1184, 896)).save(root / "render-1184x896.png")
        prepared.resize((2720, 1536)).save(root / "render-2720x1536.png")
        prepared.resize((832, 1248)).save(root / "render-832x1248.png")
        prepared.resize((1024, 1024)).save(root / "render-1024x1024.png")
    return config


def build_app(config: Path, index_root: Path, resume_fixtures: bool = False):
    os.environ["ZET_CONFIG_PATH"] = str(config.resolve())
    os.chdir(config.parent)
    sys.path.insert(0, str(PROJECT_ROOT))

    # Keep Zet's rebuildable SQLite index outside both Git and the authored seed.
    from zet.services.ollama_model_service import OllamaModelService
    from zet.services import local_prompt_improvement_service

    def seed_catalog():
        from zet.services.atomic_file_service import write_json_atomic
        models = [{"id": value, "name": value, "provider": "ollama", "capabilities": ["text", "vision", "structured_json"]}
                  for value in ("general:latest", "image-analysis:latest", "image-analysis-alt:latest")]
        models.append({"id": "codex:gpt-6-luna", "name": "gpt-6-luna", "provider": "codex", "capabilities": ["text", "vision", "structured_json"]})
        models.append({"id": "text-only:latest", "name": "text-only:latest", "provider": "ollama", "capabilities": ["text"]})
        models.append({"id": "qwen_image_2.1_int8_convrot.safetensors", "name": "qwen_image_2.1_int8_convrot.safetensors",
                       "provider": "comfyui", "capabilities": ["image_generation"]})
        write_json_atomic(config.parent / "Queue/File_Proxy/Control/model_catalog.json", {
            "version": 1, "models": models, "refreshed_at": "2026-10-16T00:00:00Z", "errors": {},
            "comfyui_node_types": ["UNETLoader", "CLIPLoader", "VAELoader", "LoadImage", "TextEncodeQwenImage21",
                                    "EmptyLatentImage", "KSampler", "VAEDecode", "PreviewImage", "QwenImage21Cache"]})

    context_path = config.parent / "test-context.json"
    if resume_fixtures:
        if not config.is_file() or not context_path.is_file():
            raise RuntimeError("Fixture resume requires the original config.toml and test-context.json.")
        catalog_fixture = json.loads((config.parent / "Queue/File_Proxy/Control/model_catalog.json").read_text(encoding="utf-8"))
        persisted_ids = json.loads(context_path.read_text(encoding="utf-8"))
    else:
        seed_catalog()
        catalog_fixture = json.loads((config.parent / "Queue/File_Proxy/Control/model_catalog.json").read_text(encoding="utf-8"))
        persisted_ids = None

    OllamaModelService.refresh_model_catalog = lambda self: {"models": [], "vision_models": []}

    def prepared_observations(self, run_id, view, costume, job_id, hashes, missing):
        self._save_ai(self._run(run_id, costume), view, job_id, {
            "status": "COMPLETE", "text": "Prepared one-candidate review against the saved reference.",
            "input_hashes": hashes, "missing_candidates": missing,
        })
        with local_prompt_improvement_service._ACTIVE_LOCK:
            local_prompt_improvement_service._ACTIVE_JOBS.discard(job_id)

    local_prompt_improvement_service.LocalPromptImprovementService._analyze = prepared_observations

    from zet.app import ZetApp
    from zet.web.app import create_app

    zet_app = ZetApp.from_config(config, validate_catalog=False, universe_id="Test")
    prerequisite_image = config.parent / "Library" / "Test" / "images" / "traveler-reference.png"
    if resume_fixtures:
        ids = persisted_ids
    else:
        for pipeline in ("body-reference", "head-image-edit"):
            seed_character_container(zet_app, pipeline, "", prerequisite_image)
        author = zet_app.narrative_scene_service
        asset = zet_app.entity_library_service.import_asset(
            "Traveler reference", "image/png", (config.parent / "Library" / "Test" / "images" / "traveler-reference.png").read_bytes(),
            origin="import", origin_key="test-traveler-reference",
        )
        ids = seed_narrative(author, asset["asset_id"])
    asset_id = ids.get("asset") if resume_fixtures else asset["asset_id"]
    application = create_app(config, validate_catalog_on_create=False)
    application.state.ai_catalog_fixture = catalog_fixture
    application.state.test_ids = {
        **ids,
        "asset": asset_id, "library": str(config.parent / "Library"),
        "queue": str(config.parent / "Queue"),
        "local_asset_state": str(config.parent / "Library" / "_state" / "LocalAssets"),
    }
    if not resume_fixtures:
        context_path.write_text(json.dumps(application.state.test_ids, indent=2), encoding="utf-8")
    return application


def seed_character_container(app, pipeline: str, costume: str, image_path: Path) -> dict:
    from uuid import uuid4
    from zet.services.character_asset_container_service import CharacterAssetContainerService

    service = CharacterAssetContainerService(app)
    detail = service.detail("Traveler", "Adult", pipeline, costume)
    candidate_id = uuid4().hex
    board = detail["boards"]["FRONT"]
    board["slots"][0] = candidate_id
    board["candidates"][candidate_id] = {
        "candidate_id": candidate_id, "slot": 1, "status": "COMPLETE",
        "render_mode": "draft", "image_path": str(image_path.resolve()),
        "prompt": f"Prepared {pipeline} FRONT fixture.", "locked": False,
    }
    board["revision"] += 1
    detail = service.save("Traveler", "Adult", pipeline, costume, detail,
                          expected_revision=detail["revision"])
    detail = service.board_action("Traveler", "Adult", pipeline, costume, "FRONT", candidate_id,
                                  "select", expected_revision=detail["revision"])
    return service.board_action("Traveler", "Adult", pipeline, costume, "FRONT", candidate_id,
                                "lock", expected_revision=detail["revision"])


def seed_narrative(author, asset_id: str) -> dict[str, str]:
    seed = json.loads((SEED / "Test" / "seed.json").read_text(encoding="utf-8"))
    story = author.create_story(seed["story"])
    scene = author.create_scene(story["id"], seed["scene"])
    element = author.save_element(story["id"], scene["id"], {
        "name": "Traveler", "kind": "subject", "asset_id": asset_id,
        "appearance": "Adult traveler in a blue coat and brown boots", "reference_role": "appearance",
    })
    backdrop = author.create_target(story["id"], scene["id"], {
        "title": "Forest backdrop", "kind": "backdrop", "narrative": "A quiet forest path.",
    })
    subscene = author.create_target(story["id"], scene["id"], {
        "title": "Traveler at the gate", "kind": "subscene", "narrative": "The traveler arrives.",
        "element_ids": [element["id"]],
    })
    assembly = author.create_target(story["id"], scene["id"], {
        "title": "Final assembly", "kind": "assembly", "narrative": "The traveler arrives at the gate.",
        "assembly_mode": "finish_composite",
    })
    return {"story": story["id"], "scene": scene["id"], "backdrop": backdrop["id"],
            "subscene": subscene["id"], "assembly": assembly["id"], "element": element["id"]}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("fast", "live"), default="fast")
    parser.add_argument("--open-library", action="store_true")
    parser.add_argument("--port", type=int)
    parser.add_argument("--fixture-root", type=Path)
    parser.add_argument("--resume-fixtures", action="store_true")
    args = parser.parse_args()
    mode = "inspection" if args.open_library else args.mode
    if args.resume_fixtures and not args.fixture_root:
        parser.error("--resume-fixtures requires --fixture-root")
    if args.fixture_root and not args.fixture_root.resolve().is_relative_to(RESULTS_ROOT):
        parser.error("--fixture-root must be inside the selected E2E results root")
    if args.resume_fixtures:
        config = args.fixture_root.resolve() / "config.toml"
        index_root = args.fixture_root.resolve() / "Storage" / "Indexes"
    else:
        config = prepare(mode, args.fixture_root)
        index_root = (args.fixture_root.resolve() / "Storage" / "Indexes" if args.fixture_root
                      else Path(tempfile.gettempdir()) / f"Zet-E2E-{os.getpid()}-{mode}" / "Indexes")
    storage_root = index_root.parent.resolve()
    if args.fixture_root:
        if storage_root != (args.fixture_root.resolve() / "Storage"):
            raise RuntimeError(f"Refusing to use unexpected fixture storage: {storage_root}")
    else:
        if storage_root.parent != Path(tempfile.gettempdir()).resolve():
            raise RuntimeError(f"Refusing to clean unexpected isolated storage: {storage_root}")
        atexit.register(shutil.rmtree, storage_root, ignore_errors=True)
    app = build_app(config, index_root, resume_fixtures=args.resume_fixtures)
    scenario_number = 0
    live_blockers = []
    proxy_process = None
    if mode == "live":
        if os.environ.get("ZET_LIVE_TEST_ENABLED") != "1":
            live_blockers = ["Live execution was not explicitly enabled with ZET_LIVE_TEST_ENABLED=1."]
        else:
            live_blockers = live_preflight(config.parent)
            if not live_blockers:
                try:
                    proxy_process = start_private_proxy(config.parent, config,
                        os.environ.get("ZET_LIVE_TEST_COMFYUI_URL", "http://127.0.0.1:8188"))
                    def stop_private_proxy():
                        if proxy_process and proxy_process.poll() is None:
                            proxy_process.terminate()
                            try:
                                proxy_process.wait(timeout=5)
                            except subprocess.TimeoutExpired:
                                proxy_process.kill()
                    atexit.register(stop_private_proxy)
                    if proxy_process.poll() is not None:
                        live_blockers.append(f"The private AI Proxy process stopped during startup; see {RUN_ROOT / 'live' / 'ai-proxy.log'}.")
                except (OSError, subprocess.SubprocessError) as exc:
                    live_blockers.append(f"Could not start the private AI Proxy: {exc}")
    app.state.live_blockers = live_blockers

    @app.get("/__test/context")
    def test_context():
        return {
            "ids": app.state.test_ids,
            "library": str(config.parent / "Library"),
            "runtime_library": str(app.state.zet_app.config.base_library_path),
            "runtime_universe": str(app.state.zet_app.universe_id),
            "queue": str(config.parent / "Queue"),
        }

    @app.get("/__test/live-preflight")
    def live_test_preflight():
        return {"ready": not app.state.live_blockers, "blockers": app.state.live_blockers}

    @app.post("/__test/ai-submit")
    def submit_ai_fixture(data: dict):
        from fastapi import HTTPException
        universe = data.get("universe", "Test")
        if universe == "TestOther":
            other = config.parent / "Library/TestOther"
            if not other.exists():
                shutil.copytree(SEED / "Test", other)
                marker = json.loads((other / "universe.json").read_text(encoding="utf-8"))
                marker.update(universe_id="TestOther", name="Other test universe")
                (other / "universe.json").write_text(json.dumps(marker), encoding="utf-8")
        runtime = app.state.ai_job_coordinator.resolve_app(universe)
        try:
            job_id = runtime.ai_proxy_service.ai_proxy_path_service.jobs.submit_text(
                data.get("model", "general:latest"), "Return JSON", "Prepared unified queue check",
                {"type": "object", "properties": {"summary": {"type": "string"}}, "required": ["summary"]},
                images=[runtime.entity_library_asset(app.state.test_ids["asset"])["image_path"]] if data.get("vision") and universe == "Test" else [],
                task_type="unified_queue_check", role="asset_workflow")
            return {"ask_id": job_id}
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc

    @app.post("/__test/seed-published-body-views")
    def seed_published_body_views():
        runtime = app.state.zet_app
        image = Path(runtime.config.base_library_path) / "images" / "traveler-reference.png"
        from uuid import uuid4
        from zet.services.character_asset_container_service import CharacterAssetContainerService
        service = CharacterAssetContainerService(runtime)
        detail = service.detail("Traveler", "Adult", "body-reference", "")
        for view in list(detail["boards"]):
            detail = service.detail("Traveler", "Adult", "body-reference", "")
            board = detail["boards"][view]
            selected = board.get("selected_id")
            if selected and board["candidates"].get(selected, {}).get("locked"):
                continue
            candidate_id = uuid4().hex
            board["slots"][0] = candidate_id
            board["candidates"][candidate_id] = {
                "candidate_id": candidate_id, "slot": 1, "status": "COMPLETE",
                "render_mode": "draft", "image_path": str(image.resolve()),
                "prompt": f"Prepared body reference {view} fixture.", "locked": False,
            }
            board["revision"] += 1
            detail = service.save("Traveler", "Adult", "body-reference", "", detail,
                                  expected_revision=detail["revision"])
            detail = service.board_action("Traveler", "Adult", "body-reference", "", view, candidate_id,
                                          "select", expected_revision=detail["revision"])
            detail = service.board_action("Traveler", "Adult", "body-reference", "", view, candidate_id,
                                          "lock", expected_revision=detail["revision"])
        return {"container": detail}

    @app.post("/__test/seed-cross-phase-head-source")
    def seed_cross_phase_head_source():
        runtime = app.state.zet_app
        from shutil import copy2
        from zet.services.character_asset_container_service import CharacterAssetContainerService
        source = runtime.path_service.character_template_path("Traveler", "Adult")
        destination = runtime.path_service.character_template_path("Traveler", "E2E_Young")
        destination.parent.mkdir(parents=True, exist_ok=True)
        copy2(source, destination)
        with destination.open("a", encoding="utf-8", newline="") as template:
            template.write("\n## Head Edit Phase Changes\n\n"
                "<!-- ZET:BEGIN HEAD_EDIT_PHASE_CHANGES -->\n"
                "Present Traveler as a younger adult while preserving the same recognizable identity.\n"
                "<!-- ZET:END HEAD_EDIT_PHASE_CHANGES -->\n")
        service = CharacterAssetContainerService(runtime)
        detail = service.detail("Traveler", "E2E_Young", "head-image-edit", "")
        return {"phase": "E2E_Young", "container": detail}

    @app.post("/__test/reset")
    def reset_test_scenario():
        nonlocal scenario_number
        runtime = app.state.zet_app
        app.state.ai_job_coordinator.stop()
        previous = app.state.test_ids
        author = runtime.narrative_scene_service
        protected = author.protected_images(previous["story"])
        author.delete(previous["story"], confirmed=[item["id"] for item in protected])
        test_root = (Path(previous["library"]) / "Test").resolve()
        if not test_root.is_relative_to(RUN_ROOT.resolve()):
            raise RuntimeError(f"Refusing to reset unexpected test library: {test_root}")
        for relative in ("_state/LocalAssets/Traveler/Adult",
                         "_state/CharacterAssetContainers/Traveler/Adult",
                         "_state/CharacterAssetContainers/Traveler/E2E_Young",
                         "PipelineCandidates/Character-Pipeline/Traveler/Adult"):
            target = (test_root / relative).resolve()
            if not target.is_relative_to(test_root):
                raise RuntimeError(f"Refusing to remove unexpected test data: {target}")
            shutil.rmtree(target, ignore_errors=True)
        shutil.rmtree((test_root / "Characters" / "Traveler" / "E2E_Young").resolve(), ignore_errors=True)
        shutil.rmtree(Path(previous["queue"]) / "File_Proxy", ignore_errors=True)
        from zet.services.atomic_file_service import write_json_atomic
        catalog = app.state.ai_catalog_fixture
        write_json_atomic(Path(previous["queue"]) / "File_Proxy/Control/model_catalog.json", catalog)
        scenario_number += 1
        ids = seed_narrative(runtime.narrative_scene_service, previous["asset"])
        app.state.test_ids = {**previous, **ids}
        (config.parent / "test-context.json").write_text(json.dumps(app.state.test_ids, indent=2), encoding="utf-8")
        for pipeline in ("body-reference", "head-image-edit"):
            seed_character_container(runtime, pipeline, "", test_root / "images" / "traveler-reference.png")
        app.state.ai_job_coordinator.start()
        return {"reset": True, "scenario": scenario_number}

    @app.post("/__test/retain-failure")
    def retain_failed_scenario(data: dict):
        source = (config.parent / "Library" / "Test").resolve()
        failure_root = (RUN_ROOT / "failures" / f"scenario-{scenario_number}-{scenario_slug(str(data.get('title') or 'failed'))}").resolve()
        if not source.is_relative_to(RUN_ROOT.resolve()) or not failure_root.is_relative_to(RUN_ROOT.resolve()):
            raise RuntimeError("Refusing to retain test files outside the selected test results directory.")
        shutil.rmtree(failure_root, ignore_errors=True)
        failure_root.mkdir(parents=True, exist_ok=True)
        shutil.copytree(source, failure_root / "Library")
        shutil.copytree(config.parent / "Queue", failure_root / "Queue", dirs_exist_ok=True)
        shutil.copy2(config, failure_root / "config.toml")
        return {"retained": str(failure_root)}

    port = args.port or (8766 if mode in {"live", "inspection"} else 8765)
    if not 1024 <= port <= 65535:
        parser.error("--port must be between 1024 and 65535")
    if args.open_library:
        threading.Timer(1.0, webbrowser.open, args=(f"http://127.0.0.1:{port}/narrative",)).start()
    if os.name == "nt" and mode == "fast":
        # Fast fixtures use prepared responses, with no asyncio subprocesses.
        # Selector sockets avoid Proactor shutdown errors when Chromium closes
        # requests during navigation or context teardown.
        loop = asyncio.SelectorEventLoop()
        try:
            server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
            loop.run_until_complete(server.serve())
        finally:
            loop.close()
    else:
        uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
