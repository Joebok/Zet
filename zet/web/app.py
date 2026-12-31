from __future__ import annotations

import argparse
import json
import time
import threading
from datetime import datetime
from contextvars import ContextVar
from contextlib import asynccontextmanager
from dataclasses import asdict
from pathlib import Path
from typing import Any

from fastapi import BackgroundTasks, Body, FastAPI, HTTPException, Query, Request
from Scripts.Compile_Character_Template import TemplateCompileError
from fastapi.responses import FileResponse, HTMLResponse, PlainTextResponse, RedirectResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
import markdown
from starlette.background import BackgroundTask
from starlette.concurrency import run_in_threadpool

from zet.app import ZetApp
from zet.render_console.queue import RenderConsoleQueue
from zet.services.config_service import ConfigService
from zet.services.auxiliary_resource_service import AUXILIARY_RESOURCE_CATEGORIES
from zet.services.character_phase_discovery_service import CharacterPhaseDiscoveryService
from zet.services.local_render_backend_service import LocalRenderBackendService
from zet.services.image_service_runtime import image_services
from zet.services.local_image_review_service import LocalImageReviewService
from zet.services.image_catalog_service import ImageCatalogReferenceConflict
from zet.services.manual_render_metrics_service import ManualRenderMetricsService
from zet.services.manual_render_submission_service import ManualRenderSubmissionService
from zet.services.entity_library_service import ImageReplacementConflict
from zet.services.image_deletion_service import ImageDeletionConfirmation
from zet.services.performance_instrumentation import PerformanceInstrumentation
from zet.services.ollama_model_service import OllamaModelService
from zet.services.pipeline_control_service import AutomationSettings
from zet.services.local_asset_store_service import LocalAssetStoreService
from zet.services.pipeline_retirement import require_active_pipeline
from zet.services.local_character_overview_service import LocalCharacterOverviewService
from zet.web.character_asset_container_router import create_character_asset_container_router
from zet.web.fitting_room_router import create_fitting_room_router
from zet.web.costume_pose_router import create_costume_pose_router
from zet.web.image_multipart import parse_image_multipart
from zet.web.ad_hoc_image_generation_router import create_ad_hoc_image_generation_router
from zet.web.minor_character_router import create_minor_character_router
from zet.web.narrative_router import create_narrative_router
from zet.web.todo_router import create_todo_router
from zet.web.worker_router import create_worker_router
from zet.services.source_editor_service import SourceEditorService
from zet.web.pipeline_controls_router import create_pipeline_controls_router
from zet.web.pipeline_inspection_router import create_pipeline_inspection_router
PACKAGE_ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = PACKAGE_ROOT.parents[1]

from zet.services.prompt_review_service import LocalRenderUnavailable

def _app(config_path: str | Path) -> ZetApp:
    return ZetApp.from_config(config_path)


def _render_console_queue(config_path: str | Path) -> RenderConsoleQueue:
    return RenderConsoleQueue(ConfigService.load(config_path))


def _read_json_file(path: Path) -> dict[str, Any]:
    """Read a JSON object file, returning an empty object on failure."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        data = {}
    if not isinstance(data, dict):
        data = {}
    return data


def _render_console_asset_for_task(zet_app: ZetApp, task):
    """Look up the asset associated with a render-console task."""
    if task.asset_id is None:
        return None
    try:
        return zet_app.asset(task.character, task.phase, int(task.asset_id)).get()
    except Exception:
        return None


def _render_console_reference_files(zet_app: ZetApp, task) -> list[dict]:
    """Return the current asset references for a render task when available."""
    manifest_references = task.manifest.get("reference_files") or []
    if task.manifest.get("image_inputs") and manifest_references:
        return manifest_references
    asset = _render_console_asset_for_task(zet_app, task)
    if asset is not None and asset.reference_files:
        return asset.reference_files
    return task.manifest.get("reference_files") or []


def _format_value(value: Any) -> str:
    return "None" if value is None else str(value)


def _format_timestamp_with_age(value: Any) -> str:
    return _format_value(value)


def _review_image_ready(zet_app: ZetApp, asset) -> bool:
    if asset.pipeline_stage == "RENDER_REVIEW":
        try:
            return zet_app.path_service.candidate_image_path(asset).exists()
        except Exception:
            return False
    return False


def _is_render_review_asset(asset) -> bool:
    return asset.pipeline_stage == "RENDER_REVIEW" and asset.actor == "HUMAN_AGENT"


def _header_preview_payload(zet_app: ZetApp, character: str, phase: str) -> dict[str, Any] | None:
    """Return the published Edit front-left portrait."""
    try:
        sources = zet_app.local_asset_sources(character, phase, "head-image-edit")
    except Exception:
        return None
    source = next((item for item in sources if item["view"] == "FRONT_LEFT_3_4"), None)
    if source is None:
        return None
    return {"asset_id": source["inventory_asset_id"], "image_path": source["image_path"],
            "updated_at": source["updated_at"]}


def _asset_payload(zet_app: ZetApp, asset) -> dict[str, Any]:
    """Serialize an asset for dashboard tables and detail panels."""
    data = asdict(asset)
    data["costume_or_expression"] = asset.scene_appearance or asset.expression or asset.costume
    character_template = zet_app.path_service.character_template_path(asset.character, asset.phase)
    data["character_template_source"] = {
        "source_kind": "character_image_template",
        "source_label": "Character Image Template",
        "source_path": str(character_template),
        "editable": True,
    }
    governing_source = data["character_template_source"]
    if asset.pipeline == "Costume-Dressing":
        costume_path = zet_app.path_service.resolve_path(asset.costume_path) if asset.costume_path else zet_app.path_service.costume_template_path(
            asset.character,
            asset.phase,
            asset.costume or "Costume",
        )
        governing_source = {
            "source_kind": "costume_template",
            "source_label": asset.costume or "Costume Template",
            "source_path": str(costume_path),
            "editable": True,
        }
    elif asset.pipeline == "Scene-Appearance" and asset.scene_appearance_definition_path:
        governing_source = {
            "source_kind": "scene_appearance_definition",
            "source_label": asset.scene_appearance or "Scene Appearance",
            "source_path": str(zet_app.path_service.resolve_path(asset.scene_appearance_definition_path)),
            "editable": True,
        }
    elif asset.pipeline == "Expression" and asset.expression_definition_path:
        governing_source = {
            "source_kind": "expression_definition",
            "source_label": asset.expression or "Expression Definition",
            "source_path": str(zet_app.path_service.resolve_path(asset.expression_definition_path)),
            "editable": True,
        }
    data["governing_template_source"] = governing_source
    data["head_view"] = _format_value(asset.head_view)
    data["costume"] = _format_value(asset.costume)
    data["expression"] = _format_value(asset.expression)
    data["ai_state"] = _format_value(asset.ai_state)
    data["final_image_output"] = _format_value(asset.final_image_output)
    if asset.costume_path:
        data["costume_path"] = str(zet_app.path_service.resolve_path(asset.costume_path))
    if asset.expression_definition_path:
        data["expression_definition_path"] = str(zet_app.path_service.resolve_path(asset.expression_definition_path))
    if asset.scene_appearance_definition_path:
        data["scene_appearance_definition_path"] = str(zet_app.path_service.resolve_path(asset.scene_appearance_definition_path))
    data["updated_at_display"] = _format_timestamp_with_age(asset.updated_at)
    render_comment = zet_app.render_review_comment(asset.character, asset.phase, asset.asset_id)
    data["render_review_comment"] = render_comment
    data["has_render_review_comment"] = bool(render_comment)
    data["review_image_ready"] = _review_image_ready(zet_app, asset)
    try:
        ai_proxy_status = zet_app.ai_proxy_service.asset_job_status(asset.asset_id)
    except Exception:
        ai_proxy_status = {"pending": False, "count": 0, "jobs": []}
    data["ai_proxy_status"] = ai_proxy_status
    data["actor_display"] = f"{asset.actor} → AI PROXY" if ai_proxy_status["pending"] else asset.actor
    try:
        locked_image_path = zet_app.path_service.locked_image_path(asset)
        data["locked_image_path"] = str(locked_image_path)
        data["locked_image_exists"] = locked_image_path.exists()
    except Exception:
        data["locked_image_path"] = None
        data["locked_image_exists"] = False
    if asset.pipeline_stage == "ADD_REF" and asset.error_code:
        data["pipeline_stage_display"] = f"ADD_REF ({asset.error_code})"
    elif data["review_image_ready"]:
        data["pipeline_stage_display"] = f"CAMERA {asset.pipeline_stage}"
    else:
        data["pipeline_stage_display"] = asset.pipeline_stage
    if ai_proxy_status["pending"]:
        data["pipeline_stage_display"] += " (AI PROXY PENDING)"
    return data


def _identity_key_payload(zet_app: ZetApp, identity_key) -> dict[str, Any]:
    """Serialize an identity key for dashboard views."""
    data = asdict(identity_key)
    for key in ("image_path", "source_image_path", "analysis_path"):
        if data.get(key):
            data[key] = str(zet_app.path_service.resolve_path(data[key]))
    return data


def _identity_key_preview_payload(preview) -> dict[str, Any]:
    """Serialize an identity key preview crop."""
    return asdict(preview)


def _costume_payload(zet_app: ZetApp, character: str, phase: str, costume) -> dict[str, Any]:
    """Serialize a costume template for dashboard views."""
    data = asdict(costume)
    locked_preview = None
    try:
        for row in zet_app.list_turnaround_rows(character, phase):
            if row.source_pipeline == "Costume-Dressing" and row.costume == costume.name and row.locked_image_exists:
                locked_preview = row
                break
    except Exception:
        locked_preview = None
    data["locked_preview_path"] = locked_preview.locked_image_path if locked_preview else None
    data["locked_preview_exists"] = bool(locked_preview)
    sources = sorted(zet_app.local_asset_sources(character, phase, "costume-dressing"),
                     key=lambda row: (row.get("base_costume") or "", row.get("outerwear") or ""))
    front = None
    for row in sources:
        if row.get("view") != "FRONT":
            continue
        matches = (row.get("outerwear") == costume.slug if costume.costume_type == "outerwear" else
                   row.get("base_costume") == costume.slug and not row.get("outerwear"))
        if matches:
            front = row
            break
    data["front_preview"] = ({"costume": front.get("base_costume", ""), "outerwear": front.get("outerwear", "")}
                             if front else None)
    data["source"] = {
        "source_kind": "costume_template",
        "source_label": costume.name,
        "source_path": costume.path,
        "editable": True,
    }
    return data


def _scene_appearance_payload(zet_app: ZetApp, character: str, phase: str, appearance) -> dict[str, Any]:
    """Serialize one Scene Appearance definition and its locked turnaround preview."""
    data = asdict(appearance)
    locked_preview = None
    try:
        locked_preview = next(
            (
                row for row in zet_app.list_turnaround_rows(character, phase)
                if row.source_pipeline == "Scene-Appearance"
                and row.scene_appearance_id == appearance.appearance_id
                and row.locked_image_exists
            ),
            None,
        )
    except Exception:
        locked_preview = None
    data["locked_preview_path"] = locked_preview.locked_image_path if locked_preview else None
    data["locked_preview_exists"] = bool(locked_preview)
    data["source"] = {
        "source_kind": "scene_appearance_definition",
        "source_label": appearance.name,
        "source_path": appearance.path,
        "editable": True,
    }
    return data


def _expression_definition_payload(expression) -> dict[str, Any]:
    """Serialize an expression definition for dashboard views."""
    data = asdict(expression)
    data["source"] = {
        "source_kind": "expression_definition",
        "source_label": expression.label,
        "source_path": expression.path,
        "editable": True,
    }
    return data


def _story_record_payload(record) -> dict[str, Any]:
    """Serialize one story record for dashboard views."""
    return asdict(record)


def _story_document_payload(document) -> dict[str, Any]:
    """Serialize one story document for dashboard editing."""
    return {
        "story": _story_record_payload(document.record),
        "text": document.text,
        "validation_errors": list(document.validation_errors),
    }


def _scene_record_payload(record) -> dict[str, Any]:
    """Serialize one scene record for dashboard views."""
    return asdict(record)


def _scene_document_payload(zet_app: ZetApp, document) -> dict[str, Any]:
    """Serialize one scene document for dashboard editing."""
    review = zet_app.scene_image_review_status(document.story.slug, document.record.slug)
    return {
        "story": _story_record_payload(document.story),
        "scene": _scene_record_payload(document.record),
        "text": document.text,
        "validation_errors": list(document.validation_errors),
        "image_path": review.locked_image_path,
        "image_exists": review.locked_exists,
        "candidate_pending": review.candidate_exists,
        "image_review_key": review.review_key,
    }


def _scene_builder_document_payload(zet_app: ZetApp, document) -> dict[str, Any]:
    """Serialize one Scene Builder document for dashboard editing."""
    review = zet_app.scene_image_review_status(document.story.slug, document.scene.slug)
    render_targets = [asdict(review)]
    for definition in document.data.get("subscenes") or []:
        target_id = str(definition.get("id") or "")
        if target_id:
            render_targets.append(asdict(zet_app.scene_image_review_status(document.story.slug, document.scene.slug, target_id)))
    return {
        "story": _story_record_payload(document.story),
        "scene": _scene_record_payload(document.scene),
        "data": _jsonable(document.data),
        "json_path": document.json_path,
        "md_path": document.md_path,
        "png_path": document.png_path,
        "json_exists": document.json_exists,
        "png_exists": document.png_exists,
        "candidate_pending": review.candidate_exists,
        "image_review_key": review.review_key,
        "render_targets": render_targets,
        "validation_warnings": list(document.validation_warnings),
        "blocked": document.blocked,
        "error": document.error,
        "readiness": zet_app.scene_readiness(document.data) if document.data else {"status": "draft", "blockers": [], "advisories": []},
    }


def _image_reference_payload(row) -> dict[str, Any]:
    """Serialize one copyable scene image reference row."""
    return asdict(row)


def _zine_record_payload(record) -> dict[str, Any]:
    """Serialize one saved zine."""
    return asdict(record)


def _zine_document_payload(document) -> dict[str, Any]:
    """Serialize one saved zine and its metadata."""
    return {
        "zine": _zine_record_payload(document.record),
        "metadata": _jsonable(document.metadata),
    }


def _story_render_task_payload(task) -> dict[str, Any]:
    """Serialize one staged story render task."""
    return {
        "story_slug": task.story_slug,
        "scene_slug": task.scene_slug,
        "ask_id": task.ask_id,
        "ask_path": task.ask_path,
        "pipeline_path": task.pipeline_path,
        "final_prompt_path": task.final_prompt_path,
        "expected_output": task.expected_output,
        "reference_files": _jsonable(task.reference_files),
        "render_target_id": task.render_target_id,
        "warning": task.warning,
    }


def _onboarding_status_payload(status) -> dict[str, Any]:
    """Serialize a character onboarding status for dashboard views."""
    return asdict(status)


def _onboarding_options_payload(options) -> dict[str, Any]:
    """Serialize character onboarding dropdown options."""
    return asdict(options)


def _render_console_local_prompt_payload(zet_app: ZetApp, task) -> dict[str, Any]:
    if task.asset_id is not None:
        try:
            context = zet_app.prompt_review_service.get_context(task.character, task.phase, task.asset_id)
        except Exception:
            context = None
        if context is not None:
            return {
                "supports_local_test_render": bool(context.condense_status.get("enabled")),
                "condensed_prompt_text": context.condensed_prompt_text or "",
                "latest_local_test_render": str(context.latest_local_test_render) if context.latest_local_test_render else None,
                "local_api_call_exists": _render_console_local_api_call_path(context.condensed_prompt_path.parent).exists()
                if context.condensed_prompt_path
                else False,
                "local_render_status": _render_console_local_render_status(zet_app, task),
                "condense_status": _jsonable(context.condense_status),
            }

    workspace = _render_console_task_workspace(task)
    prompt_path = workspace / "Final_Image_Prompt.md"
    local_prompt_path = _render_console_scene_local_prompt_path(workspace)
    condensed_path = workspace / "Condensed_Image_Prompt.md"
    latest_render = _latest_render_console_local_test_render(workspace)
    configured_backend = str(zet_app.config.local_render_backend).strip().lower()
    configured_profile = (zet_app.config.comfyui_profile if configured_backend == "comfyui"
                          else zet_app.config.local_render_preset)
    ir_path = workspace / "Scene_Local_Render_IR.json"
    if not ir_path.is_file():
        ir_path = workspace / "Scene_Render_IR.json"
    qwen_profile = "comfyui-qwen-image-2-1-scene"
    default_profile = qwen_profile if ir_path.is_file() else configured_profile
    qwen_prompt = ""
    qwen_error = ""
    qwen_warnings = []
    try:
        if not ir_path.is_file():
            raise FileNotFoundError("Scene render IR is missing. Recompile the scene in Scene Builder.")
        from zet.services.pipeline_compiler_support import with_universe_art_style
        qwen_ir = with_universe_art_style(
            json.loads(ir_path.read_text(encoding="utf-8")), zet_app.config.base_library_path
        )
        qwen_prompt = compile_qwen_scene_prompt(qwen_ir)
        qwen_warnings = analyze_qwen_scene_prompt(qwen_ir)
    except (OSError, ValueError, KeyError) as exc:
        qwen_error = str(exc)
    qwen_enabled = bool(qwen_prompt) and not qwen_error
    configured_enabled = local_prompt_path.exists() and (configured_backend != "comfyui" or ir_path.is_file())
    enabled = qwen_enabled if default_profile == qwen_profile else configured_enabled
    condensed_current = condensed_path.exists() and prompt_path.exists() and condensed_path.stat().st_mtime >= prompt_path.stat().st_mtime
    return {
        "supports_local_test_render": enabled,
        "qwen_supports_local_test_render": qwen_enabled,
        "configured_supports_local_test_render": configured_enabled,
        "default_local_profile": default_profile,
        "configured_local_profile": configured_profile,
        "configured_local_backend": configured_backend,
        "qwen_prompt": qwen_prompt,
        "qwen_error": qwen_error,
        "qwen_warnings": qwen_warnings,
        "condensed_prompt_text": local_prompt_path.read_text(encoding="utf-8") if local_prompt_path.exists() else "",
        "latest_local_test_render": str(latest_render) if latest_render else None,
        "local_api_call_exists": _render_console_local_api_call_path(workspace).exists(),
        "local_render_status": _render_console_local_render_status(zet_app, task),
        "condense_status": {
            "enabled": enabled,
            "state": "READY" if enabled else "DISABLED",
            "condensed_exists": local_prompt_path.exists(),
            "condensed_current": condensed_current,
            "condensed_prompt_path": str(local_prompt_path) if local_prompt_path.exists() else None,
        },
    }


def _render_console_task_payload(zet_app: ZetApp, task) -> dict[str, Any]:
    """Add canonical story/scene names to a queued render task."""
    payload = task.to_dict()
    story_slug = str(task.manifest.get("story_slug") or "")
    scene_slug = str(task.manifest.get("scene_slug") or "")
    if not story_slug or not scene_slug:
        return payload

    story_title = story_slug
    scene_title = scene_slug
    render_target_id = str(task.manifest.get("render_target_id") or "main")
    render_target_label = "Background" if render_target_id == "background" else ""
    try:
        story = next((item for item in zet_app.list_stories() if item.slug == story_slug), None)
        if story is not None:
            story_title = story.title
        scene = next((item for item in zet_app.list_scenes(story_slug) if item.slug == scene_slug), None)
        if scene is not None:
            scene_title = scene.title
        if render_target_id != "main":
            builder = zet_app.load_scene_builder(story_slug, scene_slug)
            definition = next(
                (item for item in builder.data.get("subscenes", []) if str(item.get("id") or "") == render_target_id),
                None,
            )
            render_target_label = str((definition or {}).get("name") or render_target_id)
    except Exception:
        # Queue inspection must remain available even when a referenced scene is
        # incomplete or was removed after the task was staged.
        pass

    payload.update({
        "story_title": story_title,
        "scene_title": scene_title,
        "render_target_label": render_target_label,
        "display_label": f"{story_title} / {scene_title}",
        "display_subtext": (
            f"Background subscene: {render_target_label}"
            if render_target_id == "background"
            else (f"Subscene: {render_target_label}" if render_target_id != "main" else "")
        ),
    })
    return payload


def _render_console_detail_payload(zet_app: ZetApp, queue: RenderConsoleQueue, task) -> dict[str, Any]:
    if task.manifest.get("story_slug"):
        raise HTTPException(410, "Scene Builder work is retired; legacy queue records remain preserved.")
    """Return render-task prompt review data for assets and story scenes."""
    prompt = queue.read_prompt(task)
    source_map_path = None
    source_map: dict[str, Any] = {}
    if task.asset_id is not None:
        try:
            context = zet_app.prompt_review_service.get_context(task.character, task.phase, task.asset_id)
            source_map_path = context.source_map_path
            source_map = context.source_map
        except Exception:
            pass
    manifest = task.manifest
    prompt_analysis: dict[str, Any] = {}
    story_slug = str(manifest.get("story_slug") or "")
    scene_slug = str(manifest.get("scene_slug") or "")
    if story_slug and scene_slug:
        try:
            pipeline_value = str(manifest.get("pipeline_path") or "")
            if pipeline_value:
                pipeline_path = Path(pipeline_value)
                source_map_path = pipeline_path / "Prompt_Source_Map.json"
                source_map = zet_app.story_service.scene_prompt_source_map(pipeline_path, prompt)
            prompt_analysis = zet_app.scene_prompt_analysis_status(
                story_slug,
                scene_slug,
                str(manifest.get("render_target_id") or "main"),
                current_prompt_text=prompt,
            )
        except Exception:
            pass
    return {
        "task": _render_console_task_payload(zet_app, task),
        "manifest": _jsonable(manifest),
        "reference_files": _jsonable(_render_console_reference_files(zet_app, task)),
        "prompt_path": str(task.ask_path / task.prompt_file),
        "prompt": prompt,
        "source_map_path": str(source_map_path) if source_map_path else None,
        "source_map": _jsonable(source_map),
        "prompt_analysis": _jsonable(prompt_analysis),
        "local_prompt": _render_console_local_prompt_payload(zet_app, task),
    }


def _local_image_review_payload(zet_app: ZetApp, task) -> dict[str, Any]:
    service = LocalImageReviewService(zet_app)
    local_prompt = _render_console_local_prompt_payload(zet_app, task)
    configured_support = bool(local_prompt.get("supports_local_test_render"))
    if task.asset_id is None:
        configured_support = bool(local_prompt.get(
            "qwen_supports_local_test_render" if local_prompt.get("configured_local_profile")
            == "comfyui-qwen-image-2-1-scene" else "configured_supports_local_test_render"
        ))
    return {
        "task": task.to_dict(),
        "manifest": _jsonable(task.manifest),
        "workspace": str(service.workspace(task)),
        "images": service.list_images(task),
        "supports_local_test_render": configured_support,
        "local_render_status": local_prompt.get("local_render_status") or {"state": ""},
    }


def _render_console_local_render_status(zet_app: ZetApp, task) -> dict[str, Any]:
    source_ask_id = task.manifest.get("ask_id")
    items = []
    for state, entries in zet_app.queue_snapshot().items():
        for entry in entries:
            if entry.get("task_type") == "local_test_render" and entry.get("source_ask_id") == source_ask_id:
                item = dict(entry)
                item["state"] = state.upper()
                items.append(item)
    return {"state": items[0]["state"], "latest_queue_item": items[0], "queue_items": items} if items else {"state": ""}


def _render_console_task_workspace(task) -> Path:
    pipeline_path = str(task.manifest.get("pipeline_path") or "").strip()
    if pipeline_path:
        return Path(pipeline_path)
    return task.ask_path


def _render_console_scene_local_prompt_path(workspace: Path) -> Path:
    forge_path = workspace / "Local_Render_Forge_Couple_Prompt.md"
    if forge_path.exists():
        return forge_path
    return workspace / "Local_Render_Prompt.md"


def _latest_render_console_local_test_render(workspace: Path) -> Path | None:
    render_dir = workspace / "Local_Test_Renders"
    if not render_dir.exists():
        return None
    images = sorted(render_dir.glob("test_*.png"), key=lambda path: path.stat().st_mtime, reverse=True)
    return images[0] if images else None


def _render_console_local_api_call_path(workspace: Path) -> Path:
    comfyui_path = workspace / "ComfyUI_Workflow_API.json"
    if comfyui_path.exists():
        return comfyui_path
    return workspace / "Local_Test_Renders" / "Stable_Matrix_API_Call.json"


def _render_review_task_payload(zet_app: ZetApp, asset) -> dict[str, Any]:
    payload = _asset_payload(zet_app, asset)
    payload["review_kind"] = "asset"
    payload["review_key"] = f"asset:{asset.character}:{asset.phase}:{asset.asset_id}"
    payload["title"] = f"{asset.pipeline} #{asset.asset_id}"
    try:
        candidate_image_path = zet_app.path_service.candidate_image_path(asset)
        locked_image_path = zet_app.path_service.locked_image_path(asset)
        payload["candidate_image_path"] = str(candidate_image_path)
        payload["candidate_image_exists"] = candidate_image_path.exists()
        payload["locked_image_path"] = str(locked_image_path)
        payload["locked_image_exists"] = locked_image_path.exists()
    except Exception:
        payload["candidate_image_path"] = None
        payload["candidate_image_exists"] = False
        payload["locked_image_path"] = None
        payload["locked_image_exists"] = False
    return payload


def _render_review_context_payload(zet_app: ZetApp, character: str, phase: str, asset_id: int) -> dict[str, Any]:
    detail = _asset_detail_payload(zet_app, character, phase, asset_id)
    asset = detail["asset"]
    return {
        "review_kind": "asset",
        "review_key": f"asset:{character}:{phase}:{asset_id}",
        "asset": asset,
        "is_reviewable": _is_render_review_asset(zet_app.asset(character, phase, asset_id).get()),
        "paths": detail["paths"],
        "exists": detail["exists"],
        "stage_text": detail["stage_text"],
        "history_text": detail["history_text"],
        "candidate_image_path": detail["paths"]["candidate_image_path"],
        "locked_image_path": detail["paths"]["locked_image_path"],
        "render_review_comment": zet_app.render_review_comment(character, phase, asset_id),
    }


def _scene_render_review_task_payload(status) -> dict[str, Any]:
    return asdict(status)


def _scene_render_review_context_payload(zet_app: ZetApp, story_slug: str, scene_slug: str, render_target_id: str = "main") -> dict[str, Any]:
    status = zet_app.scene_image_review_status(story_slug, scene_slug, render_target_id)
    return {
        **asdict(status),
        "is_reviewable": status.candidate_exists,
        "render_review_comment": status.comment,
        "stage_text": "",
        "history_text": "",
    }


def _ai_controls_payload(zet_app: ZetApp) -> dict[str, Any]:
    return {
        "harvested_answer_count": zet_app.harvested_answer_count(),
        "processes": [status.to_dict() for status in zet_app.process_statuses()],
    }


def _recent_harvests_payload(zet_app: ZetApp, limit: int = 20) -> dict[str, Any]:
    return {"recent_harvests": _jsonable(zet_app.recent_ai_harvests(limit))}


def _indexed_page_payload(page, *, items: list | None = None) -> dict[str, Any]:
    return {
        "items": page.items if items is None else items,
        "total": page.total,
        "next_cursor": page.next_cursor,
        "generation": page.generation,
        "freshness": page.freshness,
    }


def _automation_settings_from_payload(payload: dict[str, Any], defaults: AutomationSettings | None = None) -> AutomationSettings:
    """Build automation settings, preserving current values for omitted fields."""
    for key in ("draft_target_pixels", "final_target_pixels"):
        if key in payload and type(payload[key]) is not int:
            raise ValueError(f"{key} must be an integer.")
    defaults = defaults or AutomationSettings(
        local_render_preset="body-reference-preview",
        local_render_positive_prompt_globals="",
        local_render_negative_prompt_globals="",
        local_render_use_forge_couple=True,
        local_render_checkpoint="",
        ai_harvest_auto_enabled=False,
        ai_harvest_interval_seconds=0,
        render_backend="",
    )
    stable_profile = str(
        payload.get("stable_matrix_profile", payload.get("local_render_preset", defaults.stable_matrix_profile or defaults.local_render_preset))
    )
    stable_positive = str(
        payload.get(
            "stable_matrix_positive_prompt_globals",
            payload.get(
                "local_render_positive_prompt_globals",
                defaults.stable_matrix_positive_prompt_globals or defaults.local_render_positive_prompt_globals,
            ),
        )
    )
    stable_negative = str(
        payload.get(
            "stable_matrix_negative_prompt_globals",
            payload.get(
                "local_render_negative_prompt_globals",
                defaults.stable_matrix_negative_prompt_globals or defaults.local_render_negative_prompt_globals,
            ),
        )
    )
    stable_forge = bool(
        payload.get(
            "stable_matrix_use_forge_couple",
            payload.get(
                "local_render_use_forge_couple",
                defaults.stable_matrix_use_forge_couple
                if defaults.stable_matrix_use_forge_couple is not None
                else defaults.local_render_use_forge_couple,
            ),
        )
    )
    stable_checkpoint = str(
        payload.get(
            "stable_matrix_checkpoint",
            payload.get("local_render_checkpoint", defaults.stable_matrix_checkpoint or defaults.local_render_checkpoint),
        )
    )
    return AutomationSettings(
        ai_proxy_http_base_url=str(payload.get("ai_proxy_http_base_url", defaults.ai_proxy_http_base_url)).strip().rstrip("/"),
        local_render_preset=stable_profile,
        local_render_positive_prompt_globals=stable_positive,
        local_render_negative_prompt_globals=stable_negative,
        local_render_use_forge_couple=stable_forge,
        local_render_checkpoint=stable_checkpoint,
        ai_harvest_auto_enabled=bool(payload.get("ai_harvest_auto_enabled", defaults.ai_harvest_auto_enabled)),
        ai_harvest_interval_seconds=int(payload.get("ai_harvest_interval_seconds", defaults.ai_harvest_interval_seconds)),
        downtime_morning=payload.get("downtime_morning", defaults.downtime_morning),
        downtime_bedtime=payload.get("downtime_bedtime", defaults.downtime_bedtime),
        downtime_final_render_runtime_minutes=payload.get("downtime_final_render_runtime_minutes", defaults.downtime_final_render_runtime_minutes),
        downtime_draft_render_runtime_minutes=payload.get("downtime_draft_render_runtime_minutes", defaults.downtime_draft_render_runtime_minutes),
        downtime_waking_max_minutes=payload.get("downtime_waking_max_minutes", defaults.downtime_waking_max_minutes),
        downtime_enabled=payload.get("downtime_enabled", defaults.downtime_enabled),
        downtime_quality=payload.get("downtime_quality", defaults.downtime_quality),
        ai_harvest_downtime_idle_minutes=payload.get("ai_harvest_downtime_idle_minutes", defaults.ai_harvest_downtime_idle_minutes),
        render_backend=str(payload.get("render_backend", defaults.render_backend)),
        draft_target_pixels=int(payload.get("draft_target_pixels", defaults.draft_target_pixels)),
        final_target_pixels=int(payload.get("final_target_pixels", defaults.final_target_pixels)),
        local_render_backend=str(payload.get("local_render_backend", defaults.local_render_backend)),
        stable_matrix_profile=stable_profile,
        stable_matrix_positive_prompt_globals=stable_positive,
        stable_matrix_negative_prompt_globals=stable_negative,
        stable_matrix_use_forge_couple=stable_forge,
        stable_matrix_checkpoint=stable_checkpoint,
        comfyui_profile=str(payload.get("comfyui_profile", defaults.comfyui_profile)),
        comfyui_server_url=str(payload.get("comfyui_server_url", defaults.comfyui_server_url)),
        comfyui_checkpoint=str(payload.get("comfyui_checkpoint", defaults.comfyui_checkpoint)),
        comfyui_positive_prompt_globals=str(
            payload.get("comfyui_positive_prompt_globals", defaults.comfyui_positive_prompt_globals)
        ),
        comfyui_negative_prompt_globals=str(
            payload.get("comfyui_negative_prompt_globals", defaults.comfyui_negative_prompt_globals)
        ),
        comfyui_poll_seconds=float(payload.get("comfyui_poll_seconds", defaults.comfyui_poll_seconds)),
        comfyui_timeout_seconds=float(payload.get("comfyui_timeout_seconds", defaults.comfyui_timeout_seconds)),
        ai_asset_workflow_model=str(
            payload.get("ai_asset_workflow_model", defaults.ai_asset_workflow_model)
        ),
        codex_default_model=str(payload.get("codex_default_model", defaults.codex_default_model)),
        ai_narrative_scene_model=str(payload.get("ai_narrative_scene_model", defaults.ai_narrative_scene_model)),
        llm_role_models=payload.get("llm_role_models", defaults.llm_role_models),
        prompt_condense_model=str(payload.get("prompt_condense_model", defaults.prompt_condense_model)),
        ai_prompt_analysis_model=str(payload.get("ai_prompt_analysis_model", defaults.ai_prompt_analysis_model)),
        ai_prompt_analysis_auto_queue_on_render=bool(
            payload.get("ai_prompt_analysis_auto_queue_on_render", defaults.ai_prompt_analysis_auto_queue_on_render)
        ),
        ai_image_description_model=str(payload.get("ai_image_description_model", defaults.ai_image_description_model)),
        ai_image_prompt_generation_model=str(payload.get("ai_image_prompt_generation_model", defaults.ai_image_prompt_generation_model)),
        ai_costume_wizard_model=str(payload.get("ai_costume_wizard_model", defaults.ai_costume_wizard_model)),
        ai_quick_character_wizard_model=str(payload.get("ai_quick_character_wizard_model", defaults.ai_quick_character_wizard_model)),
        ai_scene_builder_model=str(payload.get("ai_scene_builder_model", defaults.ai_scene_builder_model)),
        local_body_reference_review_model=str(
            payload.get("local_body_reference_review_model", defaults.local_body_reference_review_model)
        ),
        ai_prompt_analysis_instructions_file=str(
            payload.get("ai_prompt_analysis_instructions_file", defaults.ai_prompt_analysis_instructions_file)
        ),
        zine_print_scale=float(payload.get("zine_print_scale", defaults.zine_print_scale)),
        zine_page_margin=int(payload.get("zine_page_margin", defaults.zine_page_margin)),
        zine_width=int(payload.get("zine_width", defaults.zine_width)),
        turnaround_width=int(payload.get("turnaround_width", defaults.turnaround_width)),
    )


def _pipeline_controls_payload(zet_app: ZetApp, character: str, phase: str) -> dict[str, Any]:
    if not character or not phase:
        service = zet_app.pipeline_control_service
        return {
            "config_path": str(service.config_path),
            "pipelines_path": "",
            "automation": _jsonable(service.automation_settings()),
            "render_profiles": service.render_profiles(),
            "managed_llm_roles": service.managed_llm_roles(),
            "pipeline_rows": [],
            "project_config_rows": service.project_config_rows(),
            "pipeline_names": [],
        }
    snapshot = zet_app.pipeline_control_snapshot(character, phase)
    pipeline_names = sorted({row.pipeline for row in snapshot.pipeline_rows})
    return {
        "config_path": str(snapshot.config_path),
        "pipelines_path": str(snapshot.pipelines_path),
        "pipelines_message": snapshot.pipelines_message,
        "automation": _jsonable(snapshot.automation),
        "render_profiles": snapshot.render_profiles,
        "managed_llm_roles": snapshot.managed_llm_roles,
        "pipeline_rows": _jsonable(snapshot.pipeline_rows),
        "project_config_rows": _jsonable(snapshot.project_config_rows),
        "pipeline_names": pipeline_names,
    }


def _turnaround_row_payload(row) -> dict[str, Any]:
    """Serialize a turnaround dashboard row for the browser."""
    return _jsonable(row)


def _jsonable(value: Any) -> Any:
    if hasattr(value, "__dataclass_fields__"):
        return _jsonable(asdict(value))
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, dict):
        return {str(key): _jsonable(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_jsonable(item) for item in value]
    if isinstance(value, tuple):
        return [_jsonable(item) for item in value]
    return value


def _asset_detail_payload(zet_app: ZetApp, character: str, phase: str, asset_id: int) -> dict[str, Any]:
    asset_ref = zet_app.asset(character, phase, asset_id)
    asset = asset_ref.get()
    pipeline_path = asset_ref.pipeline_path()
    candidate_image_path = asset_ref.candidate_image_path()
    locked_image_path = asset_ref.locked_image_path()
    stage_path = pipeline_path / "_stage.txt"
    history_path = pipeline_path / "_history.log"
    return {
        "asset": _asset_payload(zet_app, asset),
        "paths": {
            "character_path": str(zet_app.path_service.character_path(character, phase)),
            "character_asset_path": str(zet_app.path_service.character_asset_path(character, phase)),
            "pipeline_path": str(pipeline_path),
            "candidate_image_path": str(candidate_image_path),
            "locked_image_path": str(locked_image_path),
        },
        "exists": {
            "candidate_image": candidate_image_path.exists(),
            "locked_image": locked_image_path.exists(),
            "stage": stage_path.exists(),
            "history": history_path.exists(),
        },
        "stage_text": stage_path.read_text(encoding="utf-8") if stage_path.exists() else "",
        "history_text": history_path.read_text(encoding="utf-8") if history_path.exists() else "",
    }


def _action_response(zet_app: ZetApp, character: str, phase: str, asset_id: int, message: str) -> dict[str, Any]:
    return {
        "message": message,
        "detail": _asset_detail_payload(zet_app, character, phase, asset_id),
        "assets": [_asset_payload(zet_app, asset) for asset in zet_app.list_assets(character, phase)],
    }


def _create_available_app(
    config_path: str | Path = "config.toml",
    performance: PerformanceInstrumentation | None = None,
    *,
    validate_catalog_on_create: bool = True,
) -> FastAPI:
    config_path = Path(config_path)
    config = ConfigService.load(config_path)

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        def refresh_ollama_catalog() -> None:
            try:
                application.state.ollama_model_service.refresh_model_catalog()
            except Exception:
                # Ollama may not be running when Zet starts; the last saved catalog remains usable.
                pass

        application.state.ollama_catalog_refresh_thread = threading.Thread(
            target=refresh_ollama_catalog,
            name="ollama-model-catalog-refresh",
            daemon=True,
        )
        try:
            application.state.ollama_catalog_refresh_thread.start()
            application.state.image_generation_service.start()
            if config.github_repository and config.runtime_role != "development":
                import os
                app.state.zet_app.task_service.store.put(
                    "settings",
                    config.github_repository,
                    {"reserve_percent": config.codex_usage_reserve_percent,
                     "trusted_users": list(config.codex_trusted_users)},
                )
                application.state.worker_bridge_service.publish(os.environ.get("ZET_WEB_PORT", "8081"), app.state.boot_id)
            for zet_app in application.state.universe_apps.values():
                zet_app.image_catalog_service.repository.load()
                zet_app.library_index_reconciler.start()
                _schedule_recovery(zet_app)
            application.state.ai_job_coordinator.start()
            if (getattr(config, "runtime_role", "local") != "development"
                    and not getattr(config, "dev_hold_copied_jobs", False)):
                application.state.video_downtime.start()
            yield
        finally:
            application.state.video_downtime.stop()
            application.state.ai_job_coordinator.stop()
            application.state.image_generation_service.stop()
            if config.github_repository and config.runtime_role != "development":
                application.state.worker_bridge_service.close()
            for zet_app in application.state.universe_apps.values():
                zet_app.library_index_reconciler.stop()

    app = FastAPI(title="Zet Web", lifespan=lifespan)
    from uuid import uuid4
    app.state.boot_id = uuid4().hex
    app.state.config_path = str(config_path)
    app.state.zet_app = ZetApp.from_config(config_path, validate_catalog=validate_catalog_on_create)
    app.state.ollama_model_service = OllamaModelService(
        cache_path=config.state_file(config_path.resolve().parent, "ollama-models-cache.json"),
        proxy_path_service=app.state.zet_app.ai_proxy_service.ai_proxy_path_service,
    )
    app.state.worker_bridge_service = app.state.zet_app.worker_bridge_service
    app.state.startup_universe_id = app.state.zet_app.universe_id
    app.state.universe_apps = {app.state.zet_app.universe_id: app.state.zet_app}
    app.state.image_generation_service, app.state.image_prompt_generation_service = image_services(app.state.zet_app)
    app.state.universe_lock = threading.RLock()
    app.state.recovery_lock = threading.Lock()
    app.state.recovery_statuses = {}
    app.state.recovery_threads = {}
    current_universe = ContextVar(f"zet_universe_{id(app)}", default=None)
    def _schedule_recovery(zet_app: ZetApp) -> None:
        universe_id = zet_app.universe_id
        with app.state.recovery_lock:
            existing = app.state.recovery_threads.get(universe_id)
            if existing is not None and existing.is_alive():
                return
            app.state.recovery_statuses[universe_id] = {
                "status": "running",
                "message": "Restoring saved image review jobs…",
            }

            def recover() -> None:
                try:
                    from zet.services.storage_recovery_service import StorageRecoveryService
                    zet_app._storage_recovery = StorageRecoveryService(zet_app)
                    zet_app._storage_recovery.recover()
                except Exception as exc:
                    with app.state.recovery_lock:
                        app.state.recovery_statuses[universe_id] = {
                            "status": "error", "message": str(exc),
                        }
                else:
                    with app.state.recovery_lock:
                        app.state.recovery_statuses[universe_id] = {
                            "status": "complete", "message": "",
                        }

            thread = threading.Thread(
                target=recover,
                name=f"zet-startup-recovery-{universe_id}",
                daemon=True,
            )
            app.state.recovery_threads[universe_id] = thread
            thread.start()

    def _recovery_status(universe_id: str | None = None) -> dict[str, str]:
        selected_id = universe_id or app.state.zet_app.universe_id
        with app.state.recovery_lock:
            return dict(app.state.recovery_statuses.get(
                selected_id, {"status": "complete", "message": ""}
            ))

    if performance is not None:
        @app.middleware("http")
        async def performance_middleware(request: Request, call_next):
            started = time.perf_counter()
            try:
                return await call_next(request)
            finally:
                performance.record_duration("endpoint_duration", time.perf_counter() - started)

    def _app(_config_path: str | Path) -> ZetApp:
        universe_id = current_universe.get()
        if universe_id is None:
            return app.state.zet_app
        existing = app.state.universe_apps.get(universe_id)
        if existing is not None:
            return existing
        with app.state.universe_lock:
            existing = app.state.universe_apps.get(universe_id)
            if existing is None:
                existing = ZetApp.from_config(app.state.config_path, universe_id=universe_id)
                existing.library_index_reconciler.start()
                _schedule_recovery(existing)
                app.state.universe_apps[universe_id] = existing
            return existing

    def resolve_job_app(universe_id):
        token = current_universe.set(universe_id)
        try:
            return _app(app.state.config_path)
        finally:
            current_universe.reset(token)

    from zet.services.ai_job_coordinator import AIJobCoordinator
    app.state.ai_job_coordinator = AIJobCoordinator(app.state.zet_app, resolve_job_app)
    from zet.services.story_animation_video_schedule_service import VideoDowntimeDispatcher
    app.state.video_downtime = VideoDowntimeDispatcher(app.state.zet_app, resolve_job_app)
    @app.get("/api/recent-renders/events")
    async def recent_render_events():
        import asyncio
        from zet.services.recent_render_service import RecentRenderStore

        owner = await run_in_threadpool(_app, app.state.config_path)
        store = await run_in_threadpool(RecentRenderStore, owner)
        loop = asyncio.get_running_loop()
        pending = asyncio.Queue(maxsize=1)

        def enqueue(snapshot):
            if pending.full():
                pending.get_nowait()
            pending.put_nowait(snapshot)

        def publish(snapshot):
            if not loop.is_closed():
                loop.call_soon_threadsafe(enqueue, snapshot)

        async def stream():
            revision = -1
            with store.subscribe(publish):
                snapshot = await run_in_threadpool(store.snapshot)
                while True:
                    if snapshot["revision"] > revision:
                        revision = snapshot["revision"]
                        yield f"data: {json.dumps(snapshot)}\n\n"
                    try:
                        snapshot = await asyncio.wait_for(pending.get(), timeout=30)
                    except TimeoutError:
                        yield ": keep-alive\n\n"

        return StreamingResponse(stream(), media_type="text/event-stream", headers={"Cache-Control": "no-store"})

    @app.middleware("http")
    async def bind_universe(request: Request, call_next):
        from fastapi.responses import JSONResponse
        from zet.web.inventory_context import inventory_request_universe, requires_inventory_universe

        inventory_request = requires_inventory_universe(request.url.path)
        universe_id = request.headers.get("x-zet-universe") or request.query_params.get("universe_id")
        if inventory_request:
            try:
                universe_id = inventory_request_universe(request.headers, request.query_params)
            except ValueError as exc:
                return JSONResponse({"detail": str(exc)}, status_code=400)
        if universe_id:
            try:
                descriptor = await run_in_threadpool(app.state.zet_app.universe_service.get_universe, universe_id)
                universe_id = descriptor["universe_id"]
            except Exception as exc:
                if inventory_request:
                    return JSONResponse({"detail": str(exc)}, status_code=400)
                return PlainTextResponse(str(exc), status_code=400)
        token = current_universe.set(universe_id)
        try:
            return await call_next(request)
        finally:
            current_universe.reset(token)

    def _reload_app(universe_id: str | None = None) -> ZetApp:
        selected = universe_id or current_universe.get() or app.state.zet_app.universe_id
        with app.state.universe_lock:
            previous_apps = dict(app.state.universe_apps)
            previous_apps.setdefault(app.state.zet_app.universe_id, app.state.zet_app)
            for previous in previous_apps.values():
                previous.library_index_reconciler.stop()
            required = set(previous_apps) | {selected, app.state.startup_universe_id}
            replacements = {}
            for universe_id in required:
                previous = previous_apps.get(universe_id)
                replacement = ZetApp.from_config(app.state.config_path, universe_id=universe_id,
                                                 recover_general_chat=False)
                chat_service = getattr(previous, "general_chat_service", None)
                if chat_service is not None:
                    chat_service.app = replacement
                    replacement.general_chat_service = chat_service
                generation = getattr(previous, "_image_generation_service", None)
                if generation is not None and Path(previous.config.base_library_path) == Path(replacement.config.base_library_path):
                    generation.rebind_app(replacement)
                    replacement._image_generation_service = generation
                    replacement.quick_character_wizard_service.generation_service = generation
                replacement.library_index_reconciler.start()
                replacements[universe_id] = replacement
            app.state.universe_apps = replacements
            app.state.zet_app = replacements[app.state.startup_universe_id]
            app.state.worker_bridge_service = app.state.zet_app.worker_bridge_service
            return replacements[selected]

    @app.get("/api/universes")
    def universes(show_nsfw: bool = True, requested_universe_id: str = "") -> dict[str, Any]:
        service = app.state.zet_app.universe_service
        items = [{key: value for key, value in item.items() if key not in {"root", "legacy"}}
                 for item in service.list_universes(refresh=True)]
        selected = current_universe.get() or service.selection()
        hidden = service.hidden_universe_ids(show_nsfw)
        return {"universes": items,
                "visible_universes": [item for item in items if item["universe_id"] not in hidden],
                "selected_universe_id": selected,
                "available_universe_id": service.visible_selection(requested_universe_id or selected, show_nsfw)}

    def public_universe(universe: dict[str, Any]) -> dict[str, Any]:
        return {**{key: value for key, value in universe.items() if key not in {"root", "legacy"}}, "storage_path": str(universe["root"])}

    def universe_role_models(universe_id: str) -> list[dict]:
        from zet.services.llm_role_service import role_models
        base = ConfigService.load(app.state.config_path)
        bound = app.state.zet_app.universe_service.bind_config(base, universe_id)
        controls = role_models(bound, scope="universe")
        from zet.services.llm_skill_service import SKILL_ROOT
        from zet.services.llm_role_service import ROLE_BY_KEY, skill_modules
        for item in controls:
            role = ROLE_BY_KEY[item["key"]]
            item["templates"] = [{"label": name, "path": str(SKILL_ROOT / name), "display_path": name}
                                 for name in skill_modules(role)]
        return controls

    @app.post("/api/universes")
    def create_universe(data: dict = Body(...)) -> dict[str, Any]:
        try:
            service = app.state.zet_app.universe_service
            return {"universe": public_universe(service.initialize(
                str(data.get("name") or ""), str(data.get("canonical_art_style") or ""),
                str(data.get("environmental_art_style") or ""), nsfw=data.get("nsfw", False)
            ))}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/universes/{universe_id}")
    def universe_detail(universe_id: str) -> dict[str, Any]:
        try:
            universe = app.state.zet_app.universe_service.get_universe(universe_id)
            return {"universe": public_universe(universe), "managed_llm_roles": universe_role_models(universe_id)}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.patch("/api/universes/{universe_id}")
    def update_universe(universe_id: str, data: dict = Body(...)) -> dict[str, Any]:
        try:
            if not any(key in data for key in ("canonical_art_style", "environmental_art_style", "scene_text_style", "nsfw", "llm_role_models")):
                raise ValueError("A universe setting is required.")
            if "llm_role_models" in data and not isinstance(data["llm_role_models"], dict):
                raise ValueError("Universe LLM role settings must be a role-to-model object.")
            service = app.state.zet_app.universe_service
            before = service.get_universe(universe_id)["nsfw"]
            if "nsfw" in data:
                service.validate_nsfw(data["nsfw"])
            updated = app.state.zet_app.universe_service.update_settings(
                universe_id, canonical_art_style=data.get("canonical_art_style"),
                environmental_art_style=data.get("environmental_art_style"), scene_text_style=data.get("scene_text_style"),
                nsfw=data.get("nsfw"), llm_role_models=data.get("llm_role_models"),
                config=ConfigService.load(app.state.config_path)
            )
            if before != updated["nsfw"] or "llm_role_models" in data:
                _reload_app(universe_id)
            return {"universe": public_universe(updated), "managed_llm_roles": universe_role_models(universe_id)}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/universes/{universe_id}/style-suggestion")
    def suggest_universe_style(universe_id: str, data: dict = Body(...)) -> dict[str, Any]:
        from zet.services.universe_style_suggestion_service import suggest_universe_styles

        try:
            universe = app.state.zet_app.universe_service.get_universe(universe_id)
            return suggest_universe_styles(
                resolve_job_app(universe["universe_id"]), focus=data.get("focus"),
                canonical=data.get("canonical"), environmental=data.get("environmental"),
                model=data.get("model", ""),
            )
        except (ValueError, RuntimeError, OSError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/universes/select")
    def select_universe(data: dict = Body(...)) -> dict[str, Any]:
        try:
            selected = app.state.zet_app.universe_service.select(str(data.get("universe_id") or ""))
            _app(app.state.config_path)
            return {"selected_universe_id": selected["universe_id"], "name": selected["name"]}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    app.include_router(
        create_pipeline_controls_router(
            lambda: _app(app.state.config_path),
            _reload_app,
            _pipeline_controls_payload,
            _automation_settings_from_payload,
            _jsonable,
        )
    )
    app.include_router(create_pipeline_inspection_router(lambda: _app(app.state.config_path)))
    def _image_generation_service():
        selected = _app(app.state.config_path)
        with app.state.universe_lock:
            generation = image_services(selected)[0]
            if selected is app.state.zet_app:
                app.state.image_generation_service = generation
            return generation

    def _image_prompt_generation_service():
        selected = _app(app.state.config_path)
        with app.state.universe_lock:
            return image_services(selected)[1]

    app.include_router(create_character_asset_container_router(lambda: _app(app.state.config_path), _image_generation_service))
    app.include_router(create_fitting_room_router(lambda: _app(app.state.config_path)))
    app.include_router(create_costume_pose_router(lambda: _app(app.state.config_path)))
    app.include_router(create_ad_hoc_image_generation_router(_image_generation_service))

    from zet.web.image_edit_router import create_image_edit_router
    app.include_router(create_image_edit_router(lambda: _app(app.state.config_path)))

    app.include_router(create_minor_character_router(lambda: _app(app.state.config_path).minor_character_service))
    app.include_router(create_narrative_router(lambda: _app(app.state.config_path)))
    app.include_router(create_todo_router(lambda: _app(app.state.config_path)))
    app.include_router(create_worker_router(lambda: app.state.worker_bridge_service))
    from zet.web.narrative_study_router import create_narrative_study_router
    app.include_router(create_narrative_study_router(lambda: _app(app.state.config_path)))
    from zet.web.downtime_render_router import create_downtime_render_router
    app.include_router(create_downtime_render_router(
        lambda: _app(app.state.config_path), resolve_job_app, app.state.ai_job_coordinator))
    from zet.web.general_chat_router import create_general_chat_router
    app.include_router(create_general_chat_router(lambda: _app(app.state.config_path)))
    @app.get("/narrative", response_class=HTMLResponse)
    def narrative_page(request: Request):
        from fastapi.responses import RedirectResponse
        query = str(request.url.query)
        return RedirectResponse("/?page=narrative&workspace=story" + ("&" + query if query else ""), status_code=307)

    @app.get("/api/health")
    def health() -> dict[str, Any]:
        """Report that the Zet HTTP application has completed startup and can serve requests."""
        return {
            "ready": True,
            "boot_id": app.state.boot_id,
            "revision": app.state.zet_app.runtime_identity_service.revision,
            "instance": config.runtime_role + ":" + str(config_path.resolve()),
            "catalog_reconciliation": app.state.zet_app.library_index_reconciler.status(),
            "recovery": _recovery_status(current_universe.get()),
        }

    app.mount("/static", StaticFiles(directory=PACKAGE_ROOT / "static"), name="zet_web_static")
    app.mount("/img", StaticFiles(directory=PROJECT_ROOT / "img"), name="zet_img")

    @app.get("/", response_class=HTMLResponse)
    def index() -> str:
        page = (PACKAGE_ROOT / "templates" / "index.html").read_text(encoding="utf-8")
        runtime = app.state.zet_app.runtime_identity_service
        if runtime.revision and runtime.revision_at:
            committed_at = datetime.fromisoformat(runtime.revision_at)
            local_time = committed_at.astimezone()
            version = (
                f'<time class="runtime-version" datetime="{runtime.revision_at}" '
                f'title="Commit {runtime.revision} · {runtime.revision_at}">'
                f'Updated {local_time:%Y-%m-%d}<br>'
                f'{local_time:%H:%M} · {runtime.revision[:8]}</time>'
            )
            page = page.replace("<!-- ZET_RUNTIME_VERSION -->", version)
        else:
            page = page.replace("<!-- ZET_RUNTIME_VERSION -->", "")
        return page.replace("<!-- NARRATIVE_WORKSPACE -->", (PACKAGE_ROOT / "templates" / "narrative.html").read_text(encoding="utf-8"))

    @app.get("/local-body-reference")
    def local_body_reference_page() -> RedirectResponse:
        return RedirectResponse("/?page=local-body-reference", status_code=307)

    @app.get("/local-head-image-edit")
    def local_head_image_edit_page() -> RedirectResponse:
        return RedirectResponse("/?page=local-head-image-edit", status_code=307)

    @app.get("/local-character-assembly")
    def local_character_assembly_page() -> RedirectResponse:
        return RedirectResponse("/?page=local-character-assembly", status_code=307)

    @app.get("/local-costume-dressing")
    def local_costume_dressing_page() -> RedirectResponse:
        return RedirectResponse("/?page=local-costume-dressing", status_code=307)

    @app.get("/local-character-overview")
    def local_character_overview_page(request: Request) -> RedirectResponse:
        params = dict(request.query_params)
        params["page"] = "onboarding"
        from urllib.parse import urlencode
        return RedirectResponse("/?" + urlencode(params), status_code=307)

    @app.get("/api/local/character-overview")
    def local_character_overview(character: str = Query(...), phase: str = Query(...),
                                 universe_id: str = Query("")) -> dict[str, Any]:
        try:
            return LocalCharacterOverviewService(_app(app.state.config_path), PROJECT_ROOT).overview(character, phase, universe_id)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/local/character-overview/fill-downtime")
    def local_character_overview_fill_downtime(data: dict = Body(...)) -> dict[str, Any]:
        try:
            service = LocalCharacterOverviewService(_app(app.state.config_path), PROJECT_ROOT)
            result = service.enable_downtime(data.get("character", ""), data.get("phase", ""),
                data.get("pipeline", ""), data.get("costume", ""), data.get("universe_id", ""), outerwear=data.get("outerwear", ""))
            count = len(result["enabled_views"])
            result["message"] = (f"Enabled downtime filling for {count} "
                                  f"view{'s' if count != 1 else ''}." if count else
                                  "All views in this container already have locked images.")
            return result
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/local/character-overview/rename")
    def local_character_overview_rename(data: dict = Body(...)) -> dict[str, Any]:
        try:
            return _app(app.state.config_path).rename_character_or_phase(
                data.get("character", ""), data.get("phase", ""),
                data.get("new_name", ""), data.get("scope", ""))
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/local/character-overview/thumbnail/{pipeline}")
    def local_character_overview_image(pipeline: str, character: str = Query(...), phase: str = Query(...),
                                       view: str = Query(...), costume: str = Query(""),
                                       outerwear: str = Query(""), universe_id: str = Query(""), v: str = Query("")) -> FileResponse:
        try:
            service = LocalCharacterOverviewService(_app(app.state.config_path), PROJECT_ROOT)
            path = service.thumbnail(character, phase, pipeline, view, costume, universe_id, v, outerwear=outerwear)
            return FileResponse(path, media_type="image/png")
        except Exception as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.get("/api/local/character-overview/image/{pipeline}")
    def local_character_overview_full_image(pipeline: str, character: str = Query(...), phase: str = Query(...),
                                            view: str = Query(...), costume: str = Query(""),
                                            universe_id: str = Query(""), outerwear: str = Query("")) -> FileResponse:
        try:
            service = LocalCharacterOverviewService(_app(app.state.config_path), PROJECT_ROOT)
            path = service.image(character, phase, pipeline, view, costume, universe_id, outerwear=outerwear)
            return FileResponse(path)
        except Exception as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc







    @app.get("/api/context")
    def context() -> dict[str, Any]:
        zet_app = _app(app.state.config_path)
        discovery = CharacterPhaseDiscoveryService(zet_app.config.base_character_path)
        characters = discovery.list_characters()
        phases_by_character = {
            character: discovery.list_phases(character)
            for character in characters
        }
        default_character = characters[0] if characters else None
        default_phase = next(iter(phases_by_character.get(default_character, [])), None)
        onboarding_statuses = {
            character: {
                phase: _onboarding_status_payload(zet_app.character_onboarding_status(character, phase))
                for phase in phases_by_character.get(character, [])
            }
            for character in characters
        }
        header_previews = {
            character: {
                phase: _header_preview_payload(zet_app, character, phase)
                for phase in phases_by_character.get(character, [])
            }
            for character in characters
        }
        return {
            "characters": characters,
            "phases_by_character": phases_by_character,
            "onboarding_statuses": onboarding_statuses,
            "header_previews": header_previews,
            "recovery": _recovery_status(current_universe.get()),
            "onboarding_options": _onboarding_options_payload(zet_app.character_onboarding_options()),
            "auxiliary_resource_categories": AUXILIARY_RESOURCE_CATEGORIES,
            "default_character": default_character,
            "default_phase": default_phase,
        }

    @app.delete("/api/character-phase")
    def character_phase_delete(character: str = Query(...), phase: str = Query(...), data: dict = Body(default={})) -> dict[str, Any]:
        """Move a character phase and its related files into library deleted storage."""
        zet_app = _app(app.state.config_path)
        try:
            destination = zet_app.delete_character_phase(character, phase, confirm_ids=data.get("confirm_ids"), expected_versions=data.get("expected_versions"))
            return {"destination": destination, "message": f"Moved {character} / {phase} and its related assets to deleted storage."}
        except ImageDeletionConfirmation as exc:
            raise HTTPException(status_code=409, detail=exc.detail()) from exc
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.delete("/api/character")
    def character_delete(character: str = Query(...), data: dict = Body(default={})) -> dict[str, Any]:
        zet_app = _app(app.state.config_path)
        try:
            destination = zet_app.delete_character(character, confirm_ids=data.get("confirm_ids"), expected_versions=data.get("expected_versions"), expected_phases=data.get("expected_phases"))
            return {"destination": destination, "message": f"Moved {character} and all its phases to deleted storage."}
        except ImageDeletionConfirmation as exc:
            raise HTTPException(status_code=409, detail=exc.detail()) from exc
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/workspace-summary")
    def workspace_summary(
        character: str = Query(""),
        phase: str = Query(""),
        story_slug: str = Query(""),
    ) -> dict[str, Any]:
        """Return overview data for the active dashboard workspaces."""
        zet_app = _app(app.state.config_path)
        try:
            return {"story": asdict(zet_app.story_workspace_summary(story_slug))}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    def species_catalog():
        return _app(app.state.config_path).character_onboarding_service.species

    @app.get("/api/species")
    def get_species():
        from zet.services.view_conditioning_service import VIEW_ORDER
        try:
            catalog, _, _ = species_catalog().load()
            return {**catalog, "views": VIEW_ORDER}
        except (OSError, ValueError) as exc:
            raise HTTPException(400, str(exc)) from exc

    @app.put("/api/species")
    def save_species(data: dict = Body(...)):
        from zet.services.species_service import SpeciesConflict, SpeciesError
        try:
            return species_catalog().save(data.get("revision"), data.get("id"),
                                          data.get("entry"), create=data.get("create"))
        except SpeciesConflict as exc:
            raise HTTPException(409, str(exc)) from exc
        except SpeciesError as exc:
            raise HTTPException(400, {"field": exc.field, "message": str(exc)}) from exc

    def wizard_call(method, *args):
        try:
            wizard = _app(app.state.config_path).character_wizard_service
            return getattr(wizard, method)(*args)
        except (ValueError, TemplateCompileError) as exc:
            raise HTTPException(400, str(exc)) from exc

    @app.get("/api/character-wizard")
    def character_wizard_options(mode: str, character: str = "", phase: str = ""):
        return wizard_call("options", mode, character, phase)

    @app.post("/api/character-wizard")
    async def character_wizard_create(request: Request):
        try:
            fields = parse_image_multipart(request.headers.get("content-type", ""), await request.body())
            if any(isinstance(value, dict) and key not in {"image1", "image2", "image3"}
                   for key, value in fields.items()):
                raise ValueError("Use reference image slots 1 through 3.")
            images = [(index, fields[f"image{index}"]) for index in range(1, 4)
                      if isinstance(fields.get(f"image{index}"), dict)]
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc
        return wizard_call("create", fields, images)

    @app.get("/api/character-wizard/{sid}")
    def character_wizard_detail(sid: str):
        return wizard_call("detail", sid)

    @app.get("/api/character-wizard/{sid}/progress")
    def character_wizard_progress(sid: str):
        return wizard_call("progress", sid)

    @app.get("/api/character-wizard/{sid}/images/{slot}")
    def character_wizard_image(sid: str, slot: int):
        return FileResponse(wizard_call("image", sid, slot))

    @app.post("/api/character-wizard/{sid}/{action}")
    def character_wizard_action(sid: str, action: str, data: dict = Body(...)):
        return wizard_call("act", sid, action, data)

    @app.get("/api/onboarding/prefill")
    def onboarding_prefill(character: str = Query(""), source_phase: str = Query("")) -> dict[str, Any]:
        """Return metadata defaults for a new character or phase draft."""
        zet_app = _app(app.state.config_path)
        try:
            return {"prefill": zet_app.character_onboarding_prefill(character, source_phase)}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/onboarding/manual-character")
    def manual_character_options() -> dict[str, Any]:
        try:
            return _app(app.state.config_path).manual_character_options()
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/onboarding/manual-character")
    def manual_character_create(payload: dict[str, Any] = Body(...)) -> dict[str, Any]:
        try:
            status = _app(app.state.config_path).create_manual_character(payload)
            return {"status": _onboarding_status_payload(status), "message": "Character created."}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/onboarding/draft")
    def onboarding_draft(payload: dict[str, Any] = Body(...)) -> dict[str, Any]:
        """Create or update a draft character phase template."""
        zet_app = _app(app.state.config_path)
        try:
            draft = zet_app.save_character_onboarding_draft(payload)
            return {
                "draft": {
                    "character": draft.character,
                    "phase": draft.phase,
                    "template_path": draft.template_path,
                    "status": _onboarding_status_payload(draft.status),
                },
                "message": "Draft Character.md saved.",
            }
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/onboarding/template")
    async def onboarding_template_upload(
        request: Request,
        character: str = Query(...),
        phase: str = Query(...),
        create_only: bool = Query(False),
    ) -> dict[str, Any]:
        """Upload, validate, and initialize a character image template."""
        zet_app = _app(app.state.config_path)
        try:
            contents = (await request.body()).decode("utf-8")
            status = zet_app.upload_character_template(character, phase, contents, create_only=create_only)
            message = "Template validated and foundation assets initialized." if status.complete else "Template saved; validation still has issues."
            return {"status": _onboarding_status_payload(status), "message": message}
        except UnicodeDecodeError as exc:
            raise HTTPException(status_code=400, detail="Character template must be UTF-8 markdown.") from exc
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/assets")
    def assets(character: str = Query(...), phase: str = Query(...)) -> dict[str, Any]:
        zet_app = _app(app.state.config_path)
        try:
            items = zet_app.list_assets(character, phase)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return {"assets": [_asset_payload(zet_app, asset) for asset in items]}

    @app.post("/api/assets/advance-all")
    def advance_all_assets(
        payload: dict[str, Any] = Body(...),
        character: str = Query(...),
        phase: str = Query(...),
    ) -> dict[str, Any]:
        """Advance the requested non-locked assets through their current worker stage."""
        zet_app = _app(app.state.config_path)
        try:
            asset_ids = [int(value) for value in payload.get("asset_ids", [])]
            results = zet_app.advance_assets(character, phase, asset_ids)
            advanced = len([item for item in results if item.get("status") == "ADVANCED"])
            waiting = len([item for item in results if item.get("status") == "WAITING"])
            errors = len([item for item in results if item.get("status") == "ERROR"])
            skipped = len([item for item in results if item.get("status") == "SKIPPED"])
            return {
                "results": results,
                "assets": [_asset_payload(zet_app, asset) for asset in zet_app.list_assets(character, phase)],
                "message": f"Advanced {advanced} asset(s); waiting for action {waiting}; skipped {skipped}; errors {errors}.",
            }
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/assets/{asset_id}")
    def asset_detail(asset_id: int, character: str = Query(...), phase: str = Query(...)) -> dict[str, Any]:
        zet_app = _app(app.state.config_path)
        try:
            return _asset_detail_payload(zet_app, character, phase, asset_id)
        except Exception as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.get("/api/stories")
    def stories() -> dict[str, Any]:
        """List all stories in the shared stories library."""
        zet_app = _app(app.state.config_path)
        try:
            return {
                "stories": [_story_record_payload(item) for item in zet_app.list_stories()],
            }
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc










    @app.get("/api/stories/{story_slug}/scenes")
    def story_scenes(story_slug: str) -> dict[str, Any]:
        """List scenes for one story folder."""
        zet_app = _app(app.state.config_path)
        try:
            return {"scenes": [_scene_record_payload(item) for item in zet_app.list_scenes(story_slug)]}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/zines")
    def zine_list() -> dict[str, Any]:
        zet_app = _app(app.state.config_path)
        try:
            return {"zines": [_zine_record_payload(item) for item in zet_app.list_zines()]}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/zines")
    def zine_create(payload: dict[str, Any] = Body(...)) -> dict[str, Any]:
        zet_app = _app(app.state.config_path)
        try:
            document = zet_app.create_zine(payload)
            return {
                "document": _zine_document_payload(document),
                "zines": [_zine_record_payload(item) for item in zet_app.list_zines()],
                "message": f"Created zine {document.record.name}.",
            }
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/zines/story-scenes/{story_slug}")
    def zine_story_scenes(story_slug: str) -> dict[str, Any]:
        zet_app = _app(app.state.config_path)
        try:
            return {"scenes": [asdict(item) for item in zet_app.zine_story_scene_sources(story_slug)]}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/zines/{slug}")
    def zine_detail(slug: str) -> dict[str, Any]:
        zet_app = _app(app.state.config_path)
        try:
            return {"document": _zine_document_payload(zet_app.load_zine(slug))}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.put("/api/zines/{slug}")
    def zine_update(slug: str, payload: dict[str, Any] = Body(...)) -> dict[str, Any]:
        zet_app = _app(app.state.config_path)
        try:
            document = zet_app.update_zine(slug, payload)
            return {
                "document": _zine_document_payload(document),
                "zines": [_zine_record_payload(item) for item in zet_app.list_zines()],
                "message": f"Saved zine {document.record.name}.",
            }
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/zines/{slug}/regenerate")
    def zine_regenerate(slug: str) -> dict[str, Any]:
        zet_app = _app(app.state.config_path)
        try:
            document = zet_app.regenerate_zine(slug)
            return {
                "document": _zine_document_payload(document),
                "message": f"Regenerated zine {document.record.name}.",
            }
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.delete("/api/zines/{slug}")
    def zine_delete(slug: str) -> dict[str, Any]:
        zet_app = _app(app.state.config_path)
        try:
            zet_app.delete_zine(slug)
            return {
                "zines": [_zine_record_payload(item) for item in zet_app.list_zines()],
                "message": f"Deleted zine {slug}.",
            }
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc





































    @app.get("/api/scene-image-picker")
    def scene_image_picker(
        character: str = Query(""),
        text_filter: str = Query(""),
        include_base: bool = Query(False),
        source_type: str = Query(""),
        semantic_category: str = Query(""),
        phase: str = Query(""),
        costume: str = Query(""),
        pipeline: str = Query(""),
        story_slug: str = Query(""),
        scene_slug: str = Query(""),
        status: str = Query(""),
    ) -> dict[str, Any]:
        """List copyable auxiliary and locked-asset image references for scene editing."""
        zet_app = _app(app.state.config_path)
        try:
            return {
                "rows": [_image_reference_payload(item) for item in zet_app.scene_image_reference_rows(
                    character,
                    text_filter,
                    include_base,
                    source_type=source_type,
                    semantic_category=semantic_category,
                    phase=phase,
                    costume=costume,
                    pipeline=pipeline,
                    story_slug=story_slug,
                    scene_slug=scene_slug,
                    status=status,
                )]
            }
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc


    @app.get("/api/image-catalog")
    def image_catalog(
        q: str = Query(""),
        source_type: str = Query(""),
        semantic_category: str = Query(""),
        collection: str = Query(""),
        keyword: str = Query(""),
        character: str = Query(""),
        phase: str = Query(""),
        costume: str = Query(""),
        pipeline: str = Query(""),
        story_slug: str = Query(""),
        scene_slug: str = Query(""),
        subscene_id: str = Query(""),
        status: str = Query(""),
        include_base: bool = Query(True),
        cursor: str = Query(""),
        limit: int = Query(50, ge=1, le=200),
    ) -> dict[str, Any]:
        """Search the unified logical image inventory."""
        zet_app = _app(app.state.config_path)
        try:
            page = zet_app.indexed_list(
                "inventory", q=q or None, source_type=source_type or None,
                semantic_category=semantic_category or None, collection=collection or None,
                keyword=keyword or None, character=character or None, phase=phase or None,
                costume=costume or None, pipeline=pipeline or None,
                story_slug=story_slug or None, scene_slug=scene_slug or None,
                subscene_id=subscene_id or None, status=status or None,
                include_base=include_base,
                cursor=cursor or None, limit=limit,
            )
            return _indexed_page_payload(page)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/entity-library/assets")
    def entity_library_assets(
        q: str = Query(""), entity_id: str = Query(""), entity_type: str = Query(""),
        variant_id: str = Query(""), set_id: str = Query(""), facet_namespace: str = Query(""),
        facet_value: str = Query(""), origin: str = Query(""), status: str = Query(""),
        include_obsolete: bool = Query(False), replacement_only: bool = Query(False),
        offset: int = Query(0, ge=0), limit: int = Query(10, ge=1, le=10),
    ) -> dict[str, Any]:
        try:
            service = _app(app.state.config_path).entity_library_service
            filters = {"q": q, "entity_id": entity_id, "entity_type": entity_type, "variant_id": variant_id,
                       "set_id": set_id, "facet_namespace": facet_namespace, "facet_value": facet_value,
                       "origin": origin, "status": status, "hide_obsolete": not include_obsolete, "replacement_only": replacement_only}
            return service.list_asset_page(offset=offset, limit=limit,
                                           **{key: value for key, value in filters.items() if value})
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/entity-library/picker")
    def entity_library_picker(
        q: str = Query(""), entity_id: str = Query(""), entity_type: str = Query(""),
        variant_id: str = Query(""), set_id: str = Query(""), facet_namespace: str = Query(""),
        facet_value: str = Query(""), origin: str = Query(""),
    ) -> dict[str, Any]:
        try:
            service = _app(app.state.config_path).entity_library_service
            filters = {"q": q, "entity_id": entity_id, "entity_type": entity_type, "variant_id": variant_id,
                       "set_id": set_id, "facet_namespace": facet_namespace, "facet_value": facet_value, "origin": origin}
            filters = {key: value for key, value in filters.items() if value}
            return {"assets": service.search_picker(**filters)}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/entity-library/assets")
    async def entity_library_import(
        request: Request, label: str = Query(...), entity_ids: str = Query(""), set_ids: str = Query(""),
    ) -> dict[str, Any]:
        try:
            body = await request.body()
            zet_app = await run_in_threadpool(_app, app.state.config_path)
            asset = await run_in_threadpool(zet_app.entity_library_import,
                label, request.headers.get("content-type", ""), body,
                entity_ids=[value for value in entity_ids.split(",") if value],
                set_ids=[value for value in set_ids.split(",") if value],
            )
            return {"asset": asset, "message": f"Added {label} to the image library."}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/entity-library/assets/generated")
    async def entity_library_import_generated(
        request: Request, label: str = Query(...), entity_id: str = Query(...),
        reference_role: str = Query("primary_subject"), provenance: str = Query(""),
    ) -> dict[str, Any]:
        try:
            body = await request.body()
            zet_app = await run_in_threadpool(_app, app.state.config_path)
            result = await run_in_threadpool(zet_app.entity_library_import_generated_image,
                label, request.headers.get("content-type", ""), body,
                entity_id=entity_id, reference_role=reference_role, provenance=provenance,
            )
            asset = result["asset"]
            message = "This generated image is already in the library." if result["duplicate"] else f"Added {label} to the image library with its entity and provenance."
            return {**result, "message": message}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/entity-library/assets/{asset_id}")
    def entity_library_asset(asset_id: str) -> dict[str, Any]:
        try:
            return {"asset": _app(app.state.config_path).entity_library_asset(asset_id)}
        except Exception as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.post("/api/entity-library/assets/{asset_id}/generate-prompt")
    def entity_library_generate_prompt(asset_id: str) -> dict[str, Any]:
        try:
            return _image_prompt_generation_service().start(asset_id)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/entity-library/assets/{asset_id}/generate-identity")
    def entity_library_generate_identity(asset_id: str) -> dict[str, Any]:
        try:
            return _image_prompt_generation_service().start_identity(asset_id)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/entity-library/prompt-generation/{job_id}")
    def entity_library_prompt_generation_status(job_id: str) -> dict[str, Any]:
        try:
            return _image_prompt_generation_service().status(job_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc).strip("'")) from exc

    @app.patch("/api/entity-library/assets/{asset_id}")
    def entity_library_asset_update(asset_id: str, data: dict = Body(...)) -> dict[str, Any]:
        try:
            return _app(app.state.config_path).entity_library_update_asset(asset_id, data)
        except ImageDeletionConfirmation as exc:
            raise HTTPException(status_code=409, detail=exc.detail()) from exc
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.delete("/api/entity-library/assets/{asset_id}")
    def entity_library_asset_archive(asset_id: str, data: dict = Body(default={})) -> dict[str, Any]:
        try:
            zet_app = _app(app.state.config_path)
            return {"asset": zet_app._indexed_write(lambda: zet_app.entity_library_service.delete_asset(asset_id, confirm_ids=data.get("confirm_ids"), expected_versions=data.get("expected_versions")))}
        except ImageDeletionConfirmation as exc:
            raise HTTPException(status_code=409, detail=exc.detail()) from exc
        except Exception as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @app.put("/api/entity-library/assets/{asset_id}/image")
    async def entity_library_asset_replace(asset_id: str, request: Request, expected_version: str = Query(""),
                                           operation_id: str = Query(""), source: str = Query("upload")) -> dict[str, Any]:
        try:
            body = await request.body()
            zet_app = await run_in_threadpool(_app, app.state.config_path)
            asset = await run_in_threadpool(zet_app.entity_library_replace_asset, asset_id,
                                            request.headers.get("content-type", ""), body, expected_version=expected_version,
                                            operation_id=operation_id, source=source)
            return {"asset": asset, "message": "Image replaced. Name and reference keys retained."}
        except ImageReplacementConflict as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/entity-library/entities")
    def entity_library_entities(entity_type: str = Query("")) -> dict[str, Any]:
        try:
            return {"entities": _app(app.state.config_path).entity_library_service.list_entities(entity_type)}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/entity-library/entities")
    def entity_library_entity_create(data: dict = Body(...)) -> dict[str, Any]:
        try:
            return {"entity": _app(app.state.config_path).entity_library_create_entity(data)}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.put("/api/entity-library/entities/{entity_id}")
    def entity_library_entity_update(entity_id: str, data: dict = Body(...)) -> dict[str, Any]:
        try:
            return {"entity": _app(app.state.config_path).entity_library_update_entity(entity_id, data)}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.delete("/api/entity-library/entities/{entity_id}")
    def entity_library_entity_delete(entity_id: str) -> dict[str, Any]:
        try:
            return {"result": _app(app.state.config_path).entity_library_delete_entity(entity_id)}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/entity-library/entities/{entity_id}/variants")
    def entity_library_variant_create(entity_id: str, data: dict = Body(...)) -> dict[str, Any]:
        try:
            zet_app = _app(app.state.config_path)
            return {"variant": zet_app._indexed_write(lambda: zet_app.entity_library_service.create_variant(entity_id, data))}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/entity-library/variants")
    def entity_library_variants(entity_id: str = Query("")) -> dict[str, Any]:
        try:
            return {"variants": _app(app.state.config_path).entity_library_service.list_variants(entity_id)}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.put("/api/entity-library/variants/{variant_id}")
    def entity_library_variant_update(variant_id: str, data: dict = Body(...)) -> dict[str, Any]:
        try:
            return {"variant": _app(app.state.config_path).entity_library_update_variant(variant_id, data)}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.delete("/api/entity-library/variants/{variant_id}")
    def entity_library_variant_delete(variant_id: str) -> dict[str, Any]:
        try:
            return {"result": _app(app.state.config_path).entity_library_delete_variant(variant_id)}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/entity-library/relations")
    def entity_library_relation_create(data: dict = Body(...)) -> dict[str, Any]:
        try:
            zet_app = _app(app.state.config_path)
            return {"relation": zet_app._indexed_write(lambda: zet_app.entity_library_service.create_relation(data))}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/entity-library/relations")
    def entity_library_relations(entity_id: str = Query(...)) -> dict[str, Any]:
        try:
            return {"relations": _app(app.state.config_path).entity_library_service.list_relations(entity_id)}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.delete("/api/entity-library/relations")
    def entity_library_relation_delete(source_entity_id: str = Query(...), target_entity_id: str = Query(...), relation_type: str = Query(...)) -> dict[str, Any]:
        try:
            zet_app = _app(app.state.config_path)
            result = zet_app._indexed_write(lambda: zet_app.entity_library_service.delete_relation(source_entity_id, target_entity_id, relation_type))
            return {"result": result}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/entity-library/sets")
    def entity_library_sets() -> dict[str, Any]:
        try:
            return {"sets": _app(app.state.config_path).entity_library_service.list_sets()}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/entity-library/sets")
    def entity_library_set_create(data: dict = Body(...)) -> dict[str, Any]:
        try:
            return {"set": _app(app.state.config_path).entity_library_create_set(data)}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.put("/api/entity-library/sets/{set_id}")
    def entity_library_set_update(set_id: str, data: dict = Body(...)) -> dict[str, Any]:
        try:
            zet_app = _app(app.state.config_path)
            return {"set": zet_app._indexed_write(lambda: zet_app.entity_library_service.update_set(set_id, data))}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.delete("/api/entity-library/sets/{set_id}")
    def entity_library_set_delete(set_id: str) -> dict[str, Any]:
        try:
            zet_app = _app(app.state.config_path)
            return {"result": zet_app._indexed_write(lambda: zet_app.entity_library_service.delete_set(set_id))}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/entity-library/sets/{set_id}/assets/{asset_id}")
    def entity_library_set_asset_add(set_id: str, asset_id: str, role: str = Query("member"), sort_order: int = Query(0)) -> dict[str, Any]:
        try:
            zet_app = _app(app.state.config_path)
            return {"set": zet_app._indexed_write(lambda: zet_app.entity_library_service.add_set_asset(set_id, asset_id, role, sort_order))}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.delete("/api/entity-library/sets/{set_id}/assets/{asset_id}")
    def entity_library_set_asset_remove(set_id: str, asset_id: str) -> dict[str, Any]:
        try:
            zet_app = _app(app.state.config_path)
            result = zet_app._indexed_write(lambda: zet_app.entity_library_service.remove_set_asset(set_id, asset_id))
            return {"set": result}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/entity-library/descriptors")
    def entity_library_descriptor_save(data: dict = Body(...)) -> dict[str, Any]:
        try:
            return {"descriptor": _app(app.state.config_path).entity_library_save_descriptor(data)}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/entity-library/facets")
    def entity_library_facets() -> dict[str, Any]:
        try:
            return {"facets": _app(app.state.config_path).entity_library_service.list_facets()}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/entity-library/facets")
    def entity_library_facet_create(data: dict = Body(...)) -> dict[str, Any]:
        try:
            return {"facet": _app(app.state.config_path).entity_library_create_facet(data)}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.put("/api/entity-library/facets/{facet_id}")
    def entity_library_facet_update(facet_id: str, data: dict = Body(...)) -> dict[str, Any]:
        try:
            return {"facet": _app(app.state.config_path).entity_library_update_facet(facet_id, data)}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.delete("/api/entity-library/facets/{facet_id}")
    def entity_library_facet_delete(facet_id: str) -> dict[str, Any]:
        try:
            return {"result": _app(app.state.config_path).entity_library_delete_facet(facet_id)}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/entity-library/merges/{kind}/preview")
    def entity_library_merge_preview(kind: str, data: dict = Body(...)) -> dict[str, Any]:
        try:
            result = _app(app.state.config_path).entity_library_service.preview_merge(kind, data.get("source_id", ""), data.get("target_id", ""))
            return {"preview": result}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/entity-library/merges/{kind}")
    def entity_library_merge(kind: str, data: dict = Body(...)) -> dict[str, Any]:
        try:
            result = _app(app.state.config_path).entity_library_merge(kind, data.get("source_id", ""), data.get("target_id", ""), data.get("token", ""), data.get("resolutions") or {})
            return {"result": result}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.put("/api/entity-library/assets/{asset_id}/facets")
    def entity_library_facets_save(asset_id: str, data: dict = Body(...)) -> dict[str, Any]:
        try:
            zet_app = _app(app.state.config_path)
            facets = zet_app._indexed_write(lambda: zet_app.entity_library_service.save_facets(asset_id, data.get("facets") or []))
            return {"facets": facets}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/entity-library/logical-references")
    def entity_library_logical_references() -> dict[str, Any]:
        try:
            return {"references": _app(app.state.config_path).entity_library_service.list_logical_references()}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/entity-library/logical-references")
    def entity_library_logical_reference_create(data: dict = Body(...)) -> dict[str, Any]:
        try:
            return {"reference": _app(app.state.config_path).entity_library_save_logical_reference(data)}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.put("/api/entity-library/logical-references/{reference_key}")
    def entity_library_logical_reference_update(reference_key: str, data: dict = Body(...)) -> dict[str, Any]:
        try:
            return {"reference": _app(app.state.config_path).entity_library_save_logical_reference(data, reference_key)}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/entity-library/usages")
    def entity_library_usages(asset_id: str = Query("")) -> dict[str, Any]:
        try:
            service = _app(app.state.config_path).entity_library_service
            if asset_id:
                return {"usages": service.usage_for_asset(asset_id)}
            return {"report": service.image_usages.summary()}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/entity-library/usages/check")
    def entity_library_usages_check() -> dict[str, Any]:
        try:
            return {"report": _app(app.state.config_path).entity_library_service.image_usages.audit()}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/entity-library/usages/rebuild")
    def entity_library_usages_rebuild() -> dict[str, Any]:
        try:
            return {"report": _app(app.state.config_path).entity_library_service.image_usages.audit(rebuild=True)}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/image-catalog/organization")
    def image_catalog_organization() -> dict[str, Any]:
        try:
            return _app(app.state.config_path).image_catalog_organization()
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/image-catalog/imports")
    async def image_catalog_import(
        request: Request,
        label: str = Query(...),
        semantic_category: str = Query(...),
        reference_set_id: str = Query(""),
    ) -> dict[str, Any]:
        try:
            body = await request.body()
            zet_app = await run_in_threadpool(_app, app.state.config_path)
            item = await run_in_threadpool(zet_app.import_image_catalog_item,
                label,
                semantic_category,
                reference_set_id,
                body,
                request.headers.get("content-type", ""),
            )
            return {"item": _jsonable(item), "message": f"Imported {item.managed_label}."}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/image-catalog/reference-sets")
    def image_catalog_reference_sets() -> dict[str, Any]:
        try:
            return {"reference_sets": _app(app.state.config_path).image_catalog_service.list_reference_sets()}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/image-catalog/reference-sets")
    def image_catalog_reference_set_create(data: dict = Body(...)) -> dict[str, Any]:
        try:
            value = _app(app.state.config_path).image_catalog_service.save_reference_set(data)
            return {"reference_set": value, "message": "Reference set created."}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.put("/api/image-catalog/reference-sets/{reference_set_id}")
    def image_catalog_reference_set_update(reference_set_id: str, data: dict = Body(...)) -> dict[str, Any]:
        try:
            value = _app(app.state.config_path).image_catalog_service.save_reference_set(data, reference_set_id)
            return {"reference_set": value, "message": "Reference set updated."}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.delete("/api/image-catalog/reference-sets/{reference_set_id}")
    def image_catalog_reference_set_delete(reference_set_id: str) -> dict[str, Any]:
        try:
            service = _app(app.state.config_path).image_catalog_service
            service.delete_reference_set(reference_set_id)
            return {"reference_sets": service.list_reference_sets(), "message": "Reference set deleted."}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/image-catalog/organization/{kind}")
    def image_catalog_organization_create(kind: str, data: dict = Body(...)) -> dict[str, Any]:
        try:
            return _app(app.state.config_path).image_catalog_service.save_vocabulary(kind, data.get("label"))
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.put("/api/image-catalog/organization/{kind}/{entry_id}")
    def image_catalog_organization_update(kind: str, entry_id: str, data: dict = Body(...)) -> dict[str, Any]:
        try:
            return _app(app.state.config_path).image_catalog_service.save_vocabulary(kind, data.get("label"), entry_id)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.delete("/api/image-catalog/organization/{kind}/{entry_id}")
    def image_catalog_organization_delete(kind: str, entry_id: str, merge_into: str = Query("")) -> dict[str, Any]:
        try:
            return _app(app.state.config_path).image_catalog_service.delete_vocabulary(kind, entry_id, merge_into)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.patch("/api/image-catalog/bulk")
    def image_catalog_bulk_update(data: dict = Body(...)) -> dict[str, Any]:
        zet_app = _app(app.state.config_path)
        try:
            items = zet_app.bulk_update_image_catalog(data.get("catalog_ids") or [], data.get("changes") or {})
            return {"items": [_jsonable(item) for item in items]}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/image-catalog/{catalog_id}")
    def image_catalog_detail(catalog_id: str) -> dict[str, Any]:
        try:
            return {"item": _jsonable(_app(app.state.config_path).image_catalog_item(catalog_id))}
        except Exception as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.patch("/api/image-catalog/{catalog_id}")
    def image_catalog_update(catalog_id: str, data: dict = Body(...)) -> dict[str, Any]:
        try:
            item = _app(app.state.config_path).update_image_catalog_item(catalog_id, data)
            return {"item": _jsonable(item), "message": "Image metadata saved."}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.put("/api/image-catalog/{catalog_id}/content")
    async def image_catalog_replace_content(catalog_id: str, request: Request) -> dict[str, Any]:
        try:
            body = await request.body()
            zet_app = await run_in_threadpool(_app, app.state.config_path)
            item = await run_in_threadpool(zet_app.replace_image_catalog_content,
                catalog_id,
                body,
                request.headers.get("content-type", ""),
            )
            return {"item": _jsonable(item), "message": "Image content replaced."}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.delete("/api/image-catalog/{catalog_id}")
    def image_catalog_delete(catalog_id: str, force: bool = Query(False)) -> dict[str, Any]:
        try:
            result = _app(app.state.config_path).delete_image_catalog_item(catalog_id, force)
            return {"deleted": result, "message": "Imported image moved to catalog trash."}
        except ImageCatalogReferenceConflict as exc:
            raise HTTPException(status_code=409, detail={"message": str(exc), "references": exc.references}) from exc
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/image-catalog/{catalog_id}/ai-description")
    def image_catalog_queue_description(catalog_id: str) -> dict[str, Any]:
        try:
            item = _app(app.state.config_path).image_catalog_service.queue_description(catalog_id)
            return {"item": _jsonable(item), "message": "Image description job queued."}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/image-catalog/{catalog_id}/ai-description/harvest")
    def image_catalog_harvest_description(catalog_id: str) -> dict[str, Any]:
        try:
            item = _app(app.state.config_path).harvest_image_catalog_description(catalog_id)
            message = "AI image description harvested." if item.description_status == "ai_review_required" else "AI image description is still pending."
            return {"item": _jsonable(item), "message": message}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/image-catalog/{catalog_id}/ai-description/approve")
    def image_catalog_approve_description(catalog_id: str, data: dict = Body(...)) -> dict[str, Any]:
        try:
            item = _app(app.state.config_path).image_catalog_service.approve_draft(
                catalog_id,
                str(data.get("identity_text") or ""),
                str(data.get("costume_text") or ""),
                bool(data.get("costume_not_applicable")),
            )
            return {"item": _jsonable(item), "message": "Image description approved."}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/image-catalog/{catalog_id}/ai-description/reject")
    def image_catalog_reject_description(catalog_id: str) -> dict[str, Any]:
        try:
            item = _app(app.state.config_path).image_catalog_service.reject_draft(catalog_id)
            return {"item": _jsonable(item), "message": "AI draft rejected."}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/identity-keys")
    def identity_keys(character: str = Query(...), phase: str = Query(...)) -> dict[str, Any]:
        """List saved identity keys."""
        zet_app = _app(app.state.config_path)
        try:
            return {
                "identity_keys": [
                    _identity_key_payload(zet_app, item)
                    for item in zet_app.list_identity_keys(character, phase)
                ]
            }
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/local-asset-sources")
    def local_asset_sources(character: str = Query(...), phase: str = Query(...)) -> dict[str, Any]:
        """List verified local pipeline locks for derived character workflows."""
        try:
            return {"sources": _app(app.state.config_path).local_asset_sources(character, phase)}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/identity-keys/{identity_key_id}")
    def identity_key_detail(identity_key_id: str, character: str = Query(...), phase: str = Query(...)) -> dict[str, Any]:
        """Return one saved identity key."""
        zet_app = _app(app.state.config_path)
        try:
            return {
                "identity_key": _identity_key_payload(
                    zet_app,
                    zet_app.identity_key(character, phase, identity_key_id),
                )
            }
        except Exception as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.get("/api/identity-keys/{identity_key_id}/editor")
    def identity_key_editor(identity_key_id: str, character: str = Query(...), phase: str = Query(...)) -> dict[str, Any]:
        """Restore authoritative saved source and crop geometry for the editor."""
        zet_app = _app(app.state.config_path)
        try:
            data = zet_app.identity_key_editor(character, phase, identity_key_id)
            return {**data, "identity_key": _identity_key_payload(zet_app, data["identity_key"])}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/identity-keys/preview")
    def identity_key_preview(payload: dict[str, Any] = Body(...), character: str = Query(...), phase: str = Query(...)) -> dict[str, Any]:
        """Generate a preview crop for an identity key."""
        zet_app = _app(app.state.config_path)
        try:
            preview = zet_app.preview_identity_key(
                character,
                phase,
                int(payload.get("source_asset_id") or 0) if not payload.get("source_local_key") else None,
                str(payload.get("label") or ""),
                float(payload.get("crop_percent") or 0),
                str(payload.get("identity_key_id") or "") or None,
                str(payload.get("source_local_key") or "") or None,
                crop_box=payload.get("crop_box"),
                expected_source_sha256=payload.get("expected_source_sha256"),
                expected_source_size=payload.get("expected_source_size"),
                expected_updated_at=payload.get("expected_updated_at"),
            )
            return {"preview": _identity_key_preview_payload(preview)}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/identity-keys")
    def identity_key_save(payload: dict[str, Any] = Body(...), character: str = Query(...), phase: str = Query(...)) -> dict[str, Any]:
        """Save a new or existing identity key."""
        zet_app = _app(app.state.config_path)
        try:
            identity_key = zet_app.save_identity_key(
                character,
                phase,
                int(payload.get("source_asset_id") or 0) if not payload.get("source_local_key") else None,
                str(payload.get("label") or ""),
                float(payload.get("crop_percent") or 0),
                str(payload.get("identity_key_id") or "") or None,
                str(payload.get("source_local_key") or "") or None,
                crop_box=payload.get("crop_box"),
                expected_source_sha256=payload.get("expected_source_sha256"),
                expected_source_size=payload.get("expected_source_size"),
                expected_updated_at=payload.get("expected_updated_at"),
            )
            return {
                "identity_key": _identity_key_payload(zet_app, identity_key),
                "identity_keys": [
                    _identity_key_payload(zet_app, item)
                    for item in zet_app.list_identity_keys(character, phase)
                ],
                "message": "Identity Key saved.",
            }
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.put("/api/identity-keys/{identity_key_id}/lock")
    def identity_key_lock(
        identity_key_id: str, locked: bool = Body(..., embed=True),
        character: str = Query(...), phase: str = Query(...),
    ) -> dict[str, Any]:
        """Publish or unlock a saved Identity Key."""
        zet_app = _app(app.state.config_path)
        try:
            item = zet_app.set_identity_key_locked(character, phase, identity_key_id, locked)
            return {"identity_key": _identity_key_payload(zet_app, item)}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.delete("/api/identity-keys/{identity_key_id}")
    def identity_key_delete(identity_key_id: str, character: str = Query(...), phase: str = Query(...)) -> dict[str, Any]:
        """Delete an identity key."""
        zet_app = _app(app.state.config_path)
        try:
            zet_app.delete_identity_key(character, phase, identity_key_id)
            return {
                "identity_keys": [
                    _identity_key_payload(zet_app, item)
                    for item in zet_app.list_identity_keys(character, phase)
                ],
                "message": "Identity Key deleted.",
            }
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/costumes")
    def costumes(character: str = Query(...), phase: str = Query(...),
                 choices_only: bool = Query(False)) -> dict[str, Any]:
        """List costume templates, with an optional projection for pickers."""
        zet_app = _app(app.state.config_path)
        try:
            costumes = zet_app.list_costumes(character, phase, include_asset_counts=not choices_only)
            if choices_only:
                return {"costumes": [
                    {"name": item.name, "slug": item.slug, "costume_type": item.costume_type}
                    for item in costumes
                ]}
            return {"costumes": [_costume_payload(zet_app, character, phase, item) for item in costumes]}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/costumes/closet")
    def costume_closet(character: str = Query(...), phase: str = Query(...)) -> dict[str, Any]:
        try:
            return {"costumes": _app(app.state.config_path).list_costume_closet(character, phase)}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/costumes/closet")
    def costume_closet_copy(payload: dict[str, Any] = Body(...), character: str = Query(...), phase: str = Query(...)) -> dict[str, Any]:
        try:
            zet_app = _app(app.state.config_path)
            result = zet_app.copy_costume_from_closet(character, phase, str(payload.get("source_id") or ""), str(payload.get("name") or ""), str(payload.get("revision") or ""))
            return {"costume": _costume_payload(zet_app, character, phase, result.costume),
                    "costumes": [_costume_payload(zet_app, character, phase, item) for item in zet_app.list_costumes(character, phase)],
                    "message": f"Copied {result.costume.name} from the Closet."}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/costume-wizard")
    def costume_wizard_sessions(character: str = Query(...), phase: str = Query(...)) -> dict[str, Any]:
        """List resumable costume wizard drafts for a character phase."""
        zet_app = _app(app.state.config_path)
        return {"sessions": zet_app.costume_wizard_service.list_sessions(character, phase),
                "model": zet_app.costume_wizard_service.default_model()}

    @app.post("/api/costume-wizard")
    async def costume_wizard_create(request: Request, character: str = Query(...), phase: str = Query(...)) -> dict[str, Any]:
        """Create an isolated wizard session from up to three image references."""
        try:
            body = await request.body()
            content_type = request.headers.get("content-type", "")
            form = await run_in_threadpool(parse_image_multipart, content_type, body)
            zet_app = await run_in_threadpool(_app, app.state.config_path)
            images = []
            for index in range(1, 4):
                upload = form.get(f"image_{index}")
                caption = str(form.get(f"caption_{index}") or "").strip()
                if upload is None or not upload.get("filename"):
                    continue
                images.append({"filename": upload["filename"], "caption": caption, "contents": upload["contents"]})
            result = await run_in_threadpool(zet_app.costume_wizard_service.create_session,
                character, phase, str(form.get("name") or ""), str(form.get("extra_info") or ""), images,
                str(form.get("include_equipment", "true")).lower() not in {"false", "no", "0"},
                str(form.get("model") or ""), str(form.get("costume_type") or "costume"))
            return {"session": result}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/costume-wizard/{session_id}")
    def costume_wizard_status(session_id: str) -> dict[str, Any]:
        try:
            return {"session": _app(app.state.config_path).costume_wizard_service.get_session(session_id)}
        except Exception as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.put("/api/costume-wizard/{session_id}/model")
    def costume_wizard_model(session_id: str, payload: dict[str, Any] = Body(...)) -> dict[str, Any]:
        try:
            service = _app(app.state.config_path).costume_wizard_service
            return {"session": service.set_model(session_id, str(payload.get("revision_id") or ""),
                str(payload.get("expected_model") or ""), str(payload.get("model") or ""))}
        except Exception as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @app.get("/api/costume-wizard/{session_id}/images/{index}")
    def costume_wizard_image(session_id: str, index: int) -> FileResponse:
        try:
            return FileResponse(_app(app.state.config_path).costume_wizard_service.image_path(session_id, index))
        except Exception as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.get("/api/costume-wizard/{session_id}/progress")
    def costume_wizard_progress(session_id: str) -> dict[str, Any]:
        try:
            return _app(app.state.config_path).costume_wizard_service.section_progress(session_id)
        except Exception as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.put("/api/costume-wizard/{session_id}/sections")
    def costume_wizard_sections(session_id: str, payload: dict[str, Any] = Body(...)) -> dict[str, Any]:
        try:
            edits = payload.get("edits")
            if not isinstance(edits, dict):
                raise ValueError("Provide section edits.")
            service = _app(app.state.config_path).costume_wizard_service
            return {"session": service.edit_sections(session_id, str(payload.get("revision_id") or ""), edits)}
        except Exception as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @app.post("/api/costume-wizard/{session_id}/sections/{section}/{action}")
    def costume_wizard_section_action(session_id: str, section: str, action: str,
                                      payload: dict[str, Any] = Body(...)) -> dict[str, Any]:
        try:
            service = _app(app.state.config_path).costume_wizard_service
            return {"session": service.run_section(session_id, str(payload.get("revision_id") or ""),
                                                    section, action, str(payload.get("direction") or ""))}
        except Exception as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @app.post("/api/costume-wizard/{session_id}/generate")
    def costume_wizard_generate(session_id: str) -> dict[str, Any]:
        try:
            return {"session": _app(app.state.config_path).costume_wizard_service.generate_draft(session_id)}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/costume-wizard/{session_id}/answers")
    def costume_wizard_answers(session_id: str, payload: dict[str, Any] = Body(...)) -> dict[str, Any]:
        try:
            return {"session": _app(app.state.config_path).costume_wizard_service.generate_draft(
                session_id, payload.get("answers") or [])}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.put("/api/costume-wizard/{session_id}/draft")
    def costume_wizard_update_draft(session_id: str, payload: dict[str, Any] = Body(...)) -> dict[str, Any]:
        try:
            session = _app(app.state.config_path).costume_wizard_service.update_draft(
                session_id, str(payload.get("revision_id") or ""), str(payload.get("markdown") or ""))
            return {"session": session}
        except Exception as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @app.post("/api/costume-wizard/{session_id}/render")
    def costume_wizard_render(session_id: str, payload: dict[str, Any] = Body(...)) -> dict[str, Any]:
        try:
            return {"session": _app(app.state.config_path).costume_wizard_service.render_test(
                session_id, str(payload.get("revision_id") or ""), str(payload.get("test_base") or ""))}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/costume-wizard/{session_id}/test-image")
    def costume_wizard_test_image(session_id: str) -> FileResponse:
        try:
            return FileResponse(_app(app.state.config_path).costume_wizard_service.test_image_path(session_id))
        except Exception as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.get("/api/costume-wizard/{session_id}/test-images/{render_id}")
    def costume_wizard_test_image_history(session_id: str, render_id: str) -> FileResponse:
        try:
            return FileResponse(_app(app.state.config_path).costume_wizard_service.test_image_path(session_id, render_id))
        except Exception as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.post("/api/costume-wizard/{session_id}/refine")
    def costume_wizard_refine(session_id: str, payload: dict[str, Any] = Body(...)) -> dict[str, Any]:
        try:
            return {"session": _app(app.state.config_path).costume_wizard_service.refine(
                session_id, str(payload.get("revision_id") or ""), str(payload.get("instructions") or ""))}
        except Exception as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @app.post("/api/costume-wizard/{session_id}/accept")
    def costume_wizard_accept(session_id: str, payload: dict[str, Any] = Body(...)) -> dict[str, Any]:
        zet_app = _app(app.state.config_path)
        try:
            session = zet_app.costume_wizard_service.get_session(session_id)
            result = zet_app.costume_wizard_service.accept(session_id, str(payload.get("revision_id") or ""))
            costumes = zet_app.list_costumes(session["character"], session["phase"])
            return {"costume": _costume_payload(zet_app, session["character"], session["phase"], result.costume),
                    "costumes": [_costume_payload(zet_app, session["character"], session["phase"], item) for item in costumes],
                    "message": f"Accepted costume {result.costume.name}."}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/costume-wizard/{session_id}/abandon")
    def costume_wizard_abandon(session_id: str) -> dict[str, Any]:
        try:
            return {"session": _app(app.state.config_path).costume_wizard_service.abandon(session_id)}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/costumes")
    async def costume_create(
        request: Request,
        character: str = Query(...),
        phase: str = Query(...),
        costume_name: str = Query(...),
    ) -> dict[str, Any]:
        """Create a costume template for local Costume-Dressing."""
        zet_app = _app(app.state.config_path)
        try:
            contents = (await request.body()).decode("utf-8")
            result = zet_app.create_costume(character, phase, costume_name, contents)
            return {
                "costume": _costume_payload(zet_app, character, phase, result.costume),
                "costumes": [_costume_payload(zet_app, character, phase, item) for item in zet_app.list_costumes(character, phase)],
                "assets": [],
                "message": f"Saved {result.costume.name} for local Costume-Dressing.",
            }
        except UnicodeDecodeError as exc:
            raise HTTPException(status_code=400, detail="Costume template must be UTF-8 markdown.") from exc
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.put("/api/costumes/{costume_slug}")
    def costume_update(
        costume_slug: str,
        character: str = Query(...),
        phase: str = Query(...),
        payload: dict[str, Any] = Body(...),
    ) -> dict[str, Any]:
        """Rename a costume template and its local Costume-Dressing provenance."""
        zet_app = _app(app.state.config_path)
        try:
            result = zet_app.update_costume(character, phase, costume_slug, str(payload.get("name") or ""))
            return {
                "costume": _costume_payload(zet_app, character, phase, result.costume),
                "costumes": [_costume_payload(zet_app, character, phase, item) for item in zet_app.list_costumes(character, phase)],
                "assets": [],
                "message": f"Updated costume {result.costume.name} and local Costume-Dressing provenance.",
            }
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.delete("/api/costumes/{costume_slug}")
    def costume_delete(
        costume_slug: str,
        character: str = Query(...),
        phase: str = Query(...),
        data: dict = Body(default={}),
    ) -> dict[str, Any]:
        """Move a costume and its related files into library deleted storage."""
        zet_app = _app(app.state.config_path)
        try:
            destination = zet_app.delete_costume(character, phase, costume_slug, disposition=data.get("disposition", "delete"), confirm_ids=data.get("confirm_ids"), expected_versions=data.get("expected_versions"))
            return {
                "costumes": [_costume_payload(zet_app, character, phase, item) for item in zet_app.list_costumes(character, phase)],
                "destination": destination,
                "message": f"Moved costume {costume_slug} and its related assets to deleted storage.",
            }
        except ImageDeletionConfirmation as exc:
            raise HTTPException(status_code=409, detail=exc.detail()) from exc
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/expressions")
    def expressions(character: str = Query(...), phase: str = Query(...)) -> dict[str, Any]:
        """List expression assets, definitions, and Identity Key choices."""
        zet_app = _app(app.state.config_path)
        try:
            return {
                "expression_assets": [
                    _asset_payload(zet_app, asset)
                    for asset in zet_app.list_expression_assets(character, phase)
                ],
                "expression_definitions": [
                    _expression_definition_payload(item)
                    for item in zet_app.list_expression_definitions(character, phase)
                ],
                "identity_keys": [
                    _identity_key_payload(zet_app, item)
                    for item in zet_app.list_identity_keys(character, phase)
                ],
            }
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/expressions")
    async def expression_create(
        request: Request,
        character: str = Query(...),
        phase: str = Query(...),
        label: str = Query(...),
        identity_key_id: str = Query(...),
    ) -> dict[str, Any]:
        """Create an expression definition and its Expression asset."""
        raise HTTPException(status_code=410, detail="Expressions are retired. Use scene workflows for expression instructions.")
        zet_app = _app(app.state.config_path)
        try:
            contents = (await request.body()).decode("utf-8")
            result = zet_app.create_expression(character, phase, label, identity_key_id, contents)
            return {
                "expression": _expression_definition_payload(result.expression),
                "asset": _asset_payload(zet_app, result.asset),
                "expression_assets": [
                    _asset_payload(zet_app, asset)
                    for asset in zet_app.list_expression_assets(character, phase)
                ],
                "expression_definitions": [
                    _expression_definition_payload(item)
                    for item in zet_app.list_expression_definitions(character, phase)
                ],
                "identity_keys": [
                    _identity_key_payload(zet_app, item)
                    for item in zet_app.list_identity_keys(character, phase)
                ],
                "assets": [_asset_payload(zet_app, asset) for asset in zet_app.list_assets(character, phase)],
                "message": f"Created Expression asset for {result.expression.label}.",
            }
        except UnicodeDecodeError as exc:
            raise HTTPException(status_code=400, detail="Expression definition must be UTF-8 markdown.") from exc
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.put("/api/expressions/{asset_id}")
    def expression_update(
        asset_id: int,
        character: str = Query(...),
        phase: str = Query(...),
        payload: dict[str, Any] = Body(...),
    ) -> dict[str, Any]:
        """Update an expression definition and optional regeneration state."""
        raise HTTPException(status_code=410, detail="Expressions are retired. Use scene workflows for expression instructions.")
        zet_app = _app(app.state.config_path)
        try:
            result = zet_app.update_expression(
                character,
                phase,
                asset_id,
                str(payload.get("label") or ""),
                str(payload.get("identity_key_id") or ""),
                bool(payload.get("regenerate")),
            )
            return {
                "expression": _expression_definition_payload(result.expression),
                "asset": _asset_payload(zet_app, result.asset),
                "expression_assets": [
                    _asset_payload(zet_app, asset)
                    for asset in zet_app.list_expression_assets(character, phase)
                ],
                "expression_definitions": [
                    _expression_definition_payload(item)
                    for item in zet_app.list_expression_definitions(character, phase)
                ],
                "identity_keys": [
                    _identity_key_payload(zet_app, item)
                    for item in zet_app.list_identity_keys(character, phase)
                ],
                "assets": [_asset_payload(zet_app, asset) for asset in zet_app.list_assets(character, phase)],
                "message": f"Updated Expression asset for {result.expression.label}.",
            }
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/file")
    def local_file(request: Request, path: str = Query(...), download: bool = Query(False),
                   preview: str = Query("")):
        """Serve a local file inline or as a browser download."""
        zet_app = _app(app.state.config_path)
        try:
            requested = zet_app.path_service.resolve_served_path(path)
        except (OSError, ValueError):
            raise HTTPException(status_code=404, detail=f"File not found: {path}") from None
        if not requested.is_file():
            raise HTTPException(status_code=404, detail=f"File not found: {path}")
        if preview and not download:
            from zet.web.image_preview import preview_response
            return preview_response(requested, zet_app.config, preview, request)
        if download:
            return FileResponse(requested, filename=requested.name)
        return FileResponse(requested)


    @app.get("/api/scene-appearances")
    def scene_appearances(character: str = Query(...), phase: str = Query(...)) -> dict[str, Any]:
        """List Scene Appearance definitions."""
        zet_app = _app(app.state.config_path)
        try:
            return {
                "scene_appearances": [
                    _scene_appearance_payload(zet_app, character, phase, item)
                    for item in zet_app.list_scene_appearances(character, phase)
                ]
            }
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/scene-appearances")
    def scene_appearance_create(
        payload: dict[str, Any] = Body(...),
        character: str = Query(...),
        phase: str = Query(...),
    ) -> dict[str, Any]:
        """Create a Scene Appearance definition and eight view assets."""
        raise HTTPException(status_code=410, detail="Scene Appearances are retired. Use scene workflows for appearance instructions.")
        zet_app = _app(app.state.config_path)
        try:
            result = zet_app.create_scene_appearance(
                character,
                phase,
                str(payload.get("appearance_id") or ""),
                str(payload.get("name") or ""),
                str(payload.get("costume") or ""),
                str(payload.get("instructions") or ""),
                list(payload.get("supporting_references") or []),
            )
            return {
                "scene_appearance": _scene_appearance_payload(zet_app, character, phase, result.appearance),
                "scene_appearances": [
                    _scene_appearance_payload(zet_app, character, phase, item)
                    for item in zet_app.list_scene_appearances(character, phase)
                ],
                "assets": [_asset_payload(zet_app, asset) for asset in zet_app.list_assets(character, phase)],
                "message": f"Created {len(result.assets)} Scene-Appearance assets for {result.appearance.name}.",
            }
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.put("/api/scene-appearances/{appearance_id}")
    def scene_appearance_update(
        appearance_id: str,
        payload: dict[str, Any] = Body(...),
        character: str = Query(...),
        phase: str = Query(...),
    ) -> dict[str, Any]:
        """Update a Scene Appearance definition and invalidate changed render inputs."""
        raise HTTPException(status_code=410, detail="Scene Appearances are retired. Use scene workflows for appearance instructions.")
        zet_app = _app(app.state.config_path)
        try:
            result = zet_app.update_scene_appearance(
                character,
                phase,
                appearance_id,
                str(payload.get("name") or ""),
                str(payload.get("costume") or ""),
                str(payload.get("instructions") or ""),
                list(payload.get("supporting_references") or []),
            )
            return {
                "scene_appearance": _scene_appearance_payload(zet_app, character, phase, result.appearance),
                "scene_appearances": [
                    _scene_appearance_payload(zet_app, character, phase, item)
                    for item in zet_app.list_scene_appearances(character, phase)
                ],
                "assets": [_asset_payload(zet_app, asset) for asset in zet_app.list_assets(character, phase)],
                "render_changed": result.render_changed,
                "message": (
                    f"Updated {result.appearance.name}; render inputs changed and eight assets returned to ADD_REF."
                    if result.render_changed else f"Updated {result.appearance.name}."
                ),
            }
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc





    @app.get("/api/local/assets")
    def list_locked_local_assets(character: str = Query(...), phase: str = Query(...), render_mode: str = Query("draft")) -> dict[str, Any]:
        try:
            library_root = Path(_app(app.state.config_path).config.base_library_path)
            service = LocalAssetStoreService(library_root)
            return {"character": character, "phase": phase, "assets": service.locked_assets(character, phase, render_mode=render_mode)}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/local/assets/{asset_key}/image")
    def locked_local_asset_image(asset_key: str, character: str = Query(...), phase: str = Query(...), render_mode: str = Query("draft")) -> FileResponse:
        try:
            library_root = Path(_app(app.state.config_path).config.base_library_path)
            records = LocalAssetStoreService(library_root).locked_assets(character, phase, render_mode=render_mode)
            record = next(item for item in records if item["key"] == asset_key)
            return FileResponse(record["locked_image_path"])
        except Exception as exc:
            raise HTTPException(status_code=404, detail="Locked local asset image not found.") from exc

    @app.get("/api/prompt-analysis/tasks")
    def prompt_analysis_tasks(story_slug: str = Query(""), scene_slug: str = Query("")) -> dict[str, Any]:
        raise HTTPException(410, "Scene Builder prompt analysis is retired. Use Narrative interview and synthesis.")

    @app.get("/api/help/template-manuals")
    def template_manuals() -> dict[str, Any]:
        zet_app = _app(app.state.config_path)
        manuals = []
        for item in zet_app.template_manual_service.list():
            manuals.append({
                **item,
                "html": markdown.markdown(item["markdown"], extensions=["extra", "sane_lists"]),
                "download_url": f"/api/help/template-manuals/{item['id']}/download",
            })
        return {"manuals": manuals}

    @app.get("/api/help/template-manuals/{manual_id}/download")
    def template_manual_download(manual_id: str) -> FileResponse:
        zet_app = _app(app.state.config_path)
        try:
            item = zet_app.template_manual_service.get(manual_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail="Template manual not found.") from exc
        return FileResponse(item["path"], filename=item["filename"], media_type="text/markdown")




















    @app.post("/api/edit-source/load")
    def edit_source_load(source: dict[str, Any] = Body(...)) -> dict[str, Any]:
        try:
            zet_app = _app(app.state.config_path)
            if source.get("editable") is False:
                raise HTTPException(status_code=400, detail="This source is not editable.")
            return SourceEditorService(zet_app, PROJECT_ROOT).load(source)
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except HTTPException:
            raise
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/edit-source/analyze")
    @app.post("/api/edit-source/diff")
    def edit_source_inspect(request: Request, payload: dict[str, Any] = Body(...)) -> dict[str, Any]:
        try:
            zet_app = _app(app.state.config_path)
            return SourceEditorService(zet_app, PROJECT_ROOT).inspect(payload, diff=request.url.path.endswith("/diff"))
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/edit-source/save")
    def edit_source_save(payload: dict[str, Any] = Body(...)) -> dict[str, Any]:
        try:
            zet_app = _app(app.state.config_path)
            return SourceEditorService(zet_app, PROJECT_ROOT).save(payload)
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except HTTPException:
            raise
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/render-review/tasks")
    def render_review_tasks(
        character: str = Query(""),
        phase: str = Query(""),
        story_slug: str = Query(""),
        scene_slug: str = Query(""),
        cursor: str = Query(""),
        limit: int = Query(50, ge=1, le=200),
    ) -> dict[str, Any]:
        zet_app = _app(app.state.config_path)
        try:
            kind = "image_review_scene"
            page = zet_app.indexed_list(
                kind, story_slug=story_slug or None, scene_slug=scene_slug or None,
                cursor=cursor or None, limit=limit,
            )
            tasks = page.items
            tasks = [
                asdict(zet_app.scene_image_review_status(
                    item["story_slug"], item["scene_slug"], item["render_target_id"]
                )) if item.get("review_kind") == "scene" else item
                for item in tasks
            ]
            return _indexed_page_payload(page, items=tasks)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/production-work-summary")
    def production_work_summary(
        workspace: str = Query("story"),
        character: str = Query(""),
        phase: str = Query(""),
        story_slug: str = Query(""),
        scene_slug: str = Query(""),
    ) -> dict[str, Any]:
        if workspace not in {"character", "story"}:
            raise HTTPException(status_code=400, detail=f"Unsupported workspace: {workspace}")
        try:
            return _jsonable(
                _app(app.state.config_path).indexed_production_work_summary(
                    workspace,
                    character,
                    phase,
                    story_slug,
                    scene_slug,
                )
            )
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc





    @app.get("/api/render-review/{asset_id}")
    def render_review_detail(asset_id: int, character: str = Query(...), phase: str = Query(...)) -> dict[str, Any]:
        zet_app = _app(app.state.config_path)
        try:
            return _render_review_context_payload(zet_app, character, phase, asset_id)
        except Exception as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.post("/api/render-review/{asset_id}/promote-to-locked")
    def render_review_promote_to_locked(
        asset_id: int,
        character: str = Query(...),
        phase: str = Query(...),
        replace_existing: bool = Query(False),
    ) -> dict[str, Any]:
        zet_app = _app(app.state.config_path)
        try:
            asset_ref = zet_app.asset(character, phase, asset_id)
            asset = asset_ref.get()
            require_active_pipeline(asset.pipeline)
            locked_image_path = zet_app.path_service.locked_image_path(asset)
            if locked_image_path.exists() and not replace_existing:
                raise HTTPException(
                    status_code=409,
                    detail="A locked image already exists. Confirm replacement before promoting.",
                )
            updated = asset_ref.promote_to_locked(replace_existing=replace_existing)
            return {
                "message": f"Render approved. Asset {updated.asset_id} moved to LOCKED.",
                "asset": _asset_payload(zet_app, updated),
                "tasks": [
                    _render_review_task_payload(zet_app, asset)
                    for asset in zet_app.list_assets(character, phase)
                    if _is_render_review_asset(asset)
                ],
            }
        except HTTPException:
            raise
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/render-review/{asset_id}/discard-candidate")
    def render_review_discard_candidate(asset_id: int, character: str = Query(...), phase: str = Query(...)) -> dict[str, Any]:
        zet_app = _app(app.state.config_path)
        try:
            updated = zet_app.asset(character, phase, asset_id).discard_candidate()
            return {
                "message": f"Candidate discarded. Asset {updated.asset_id} moved to LOCKED.",
                "asset": _asset_payload(zet_app, updated),
                "tasks": [
                    _render_review_task_payload(zet_app, asset)
                    for asset in zet_app.list_assets(character, phase)
                    if _is_render_review_asset(asset)
                ],
            }
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc






    @app.post("/api/render-review/{asset_id}/fail-to-render")
    def render_review_fail_to_render(asset_id: int, character: str = Query(...), phase: str = Query(...)) -> dict[str, Any]:
        zet_app = _app(app.state.config_path)
        try:
            updated = zet_app.fail_render_review_to_render(character, phase, asset_id)
            return {
                "message": f"Render rejected. Asset {updated.asset_id} moved back to RENDER.",
                "asset": _asset_payload(zet_app, updated),
                "tasks": [
                    _render_review_task_payload(zet_app, asset)
                    for asset in zet_app.list_assets(character, phase)
                    if _is_render_review_asset(asset)
                ],
            }
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/render-review/{asset_id}/fail-to-regenerate")
    def render_review_fail_to_regenerate(asset_id: int, character: str = Query(...), phase: str = Query(...)) -> dict[str, Any]:
        zet_app = _app(app.state.config_path)
        try:
            updated = zet_app.asset(character, phase, asset_id).regenerate()
            return {
                "message": f"Render rejected. Asset {updated.asset_id} reset to {updated.pipeline_stage}.",
                "asset": _asset_payload(zet_app, updated),
                "tasks": [
                    _render_review_task_payload(zet_app, asset)
                    for asset in zet_app.list_assets(character, phase)
                    if _is_render_review_asset(asset)
                ],
            }
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/render-review/{asset_id}/comment")
    async def render_review_save_comment(asset_id: int, request: Request, character: str = Query(...), phase: str = Query(...)) -> dict[str, Any]:
        """Save the render-review comment for an asset."""
        zet_app = _app(app.state.config_path)
        try:
            payload = await request.json()
            comment = zet_app.save_render_review_comment(character, phase, asset_id, str(payload.get("comment") or ""))
            response = _render_review_context_payload(zet_app, character, phase, asset_id)
            response["message"] = "Image review comment saved." if comment else "Image review comment cleared."
            response["assets"] = [_asset_payload(zet_app, asset) for asset in zet_app.list_assets(character, phase)]
            return response
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/turnarounds")
    def turnaround_rows(character: str = Query(...), phase: str = Query(...)) -> dict[str, Any]:
        """List turnaround sheet rows for the selected character phase."""
        zet_app = _app(app.state.config_path)
        try:
            return {"rows": [_turnaround_row_payload(row) for row in zet_app.list_turnaround_rows(character, phase)]}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/phase-comparison")
    def phase_comparison(
        character: str = Query(...),
        left_phase: str = Query(...),
        right_phase: str = Query(...),
        pipeline: str = Query(""),
        selected_index: int = Query(0),
        selected_slot_key: str = Query(""),
        left_costume: str = Query(""),
        right_costume: str = Query(""),
    ) -> dict[str, Any]:
        """Return read-only locked asset comparison rows for two phases."""
        zet_app = _app(app.state.config_path)
        try:
            result = zet_app.phase_comparison(
                character,
                left_phase,
                right_phase,
                pipeline,
                selected_index,
                selected_slot_key,
                left_costume,
                right_costume,
            )
            return _jsonable(result)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/compare/side")
    def compare_side(character: str = Query(""), phase: str = Query(""), target: str = Query("")) -> dict[str, Any]:
        """Return one universe-scoped Compare selector and its locked views."""
        try:
            return _app(app.state.config_path).compare_side(character, phase, target)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/turnarounds/{turnaround_id}")
    def turnaround_detail(turnaround_id: str, character: str = Query(...), phase: str = Query(...)) -> dict[str, Any]:
        """Return detail for one turnaround sheet row."""
        zet_app = _app(app.state.config_path)
        try:
            return {"row": _turnaround_row_payload(zet_app.turnaround_row(character, phase, turnaround_id))}
        except Exception as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.post("/api/turnarounds/{turnaround_id}/generate")
    def turnaround_generate(
        turnaround_id: str,
        payload: dict[str, Any] | None = Body(None),
        character: str = Query(...),
        phase: str = Query(...),
    ) -> dict[str, Any]:
        """Generate a candidate turnaround sheet for review."""
        zet_app = _app(app.state.config_path)
        try:
            row = zet_app.generate_turnaround(
                character,
                phase,
                turnaround_id,
                float(payload.get("detection_tolerance")) if isinstance(payload, dict) and payload.get("detection_tolerance") is not None else None,
            )
            return {
                "message": f"Generated turnaround candidate for {row.label}.",
                "row": _turnaround_row_payload(row),
                "rows": [_turnaround_row_payload(item) for item in zet_app.list_turnaround_rows(character, phase)],
            }
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/turnarounds/{turnaround_id}/promote")
    def turnaround_promote(
        turnaround_id: str,
        character: str = Query(...),
        phase: str = Query(...),
        replace_existing: bool = Query(False),
    ) -> dict[str, Any]:
        """Promote a turnaround candidate to the locked reference image."""
        zet_app = _app(app.state.config_path)
        try:
            row = zet_app.promote_turnaround_to_locked(character, phase, turnaround_id, replace_existing)
            return {
                "message": f"Turnaround locked for {row.label}.",
                "row": _turnaround_row_payload(row),
                "rows": [_turnaround_row_payload(item) for item in zet_app.list_turnaround_rows(character, phase)],
            }
        except Exception as exc:
            if "Confirm replacement" in str(exc):
                raise HTTPException(status_code=409, detail=str(exc)) from exc
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/turnarounds/{turnaround_id}/partials")
    def turnaround_save_partial(
        turnaround_id: str,
        payload: dict[str, Any] = Body(...),
        character: str = Query(...),
        phase: str = Query(...),
    ) -> dict[str, Any]:
        """Create or update an auxiliary partial turnaround sheet."""
        zet_app = _app(app.state.config_path)
        try:
            row = zet_app.save_partial_turnaround(
                character,
                phase,
                turnaround_id,
                str(payload.get("label") or ""),
                float(payload.get("crop_percent") or 0),
                float(payload.get("detection_tolerance")) if payload.get("detection_tolerance") is not None else None,
            )
            return {
                "message": "Partial turnaround saved.",
                "row": _turnaround_row_payload(row),
                "rows": [_turnaround_row_payload(item) for item in zet_app.list_turnaround_rows(character, phase)],
            }
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.put("/api/turnarounds/partials/{partial_turnaround_id}")
    def turnaround_update_partial(
        partial_turnaround_id: str,
        payload: dict[str, Any] = Body(...),
        character: str = Query(...),
        phase: str = Query(...),
    ) -> dict[str, Any]:
        """Update and regenerate an existing auxiliary partial turnaround sheet."""
        zet_app = _app(app.state.config_path)
        try:
            row = zet_app.update_partial_turnaround(
                character,
                phase,
                partial_turnaround_id,
                str(payload.get("label") or ""),
                float(payload.get("crop_percent") or 0),
                float(payload.get("detection_tolerance")) if payload.get("detection_tolerance") is not None else None,
            )
            return {
                "message": "Partial turnaround updated.",
                "row": _turnaround_row_payload(row),
                "rows": [_turnaround_row_payload(item) for item in zet_app.list_turnaround_rows(character, phase)],
            }
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.delete("/api/turnarounds/partials/{partial_turnaround_id}")
    def turnaround_delete_partial(partial_turnaround_id: str, character: str = Query(...), phase: str = Query(...)) -> dict[str, Any]:
        """Delete an auxiliary partial turnaround sheet."""
        zet_app = _app(app.state.config_path)
        try:
            row = zet_app.delete_partial_turnaround(character, phase, partial_turnaround_id)
            return {
                "message": "Partial turnaround deleted.",
                "row": _turnaround_row_payload(row),
                "rows": [_turnaround_row_payload(item) for item in zet_app.list_turnaround_rows(character, phase)],
            }
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/ai-controls")
    def ai_controls() -> dict[str, Any]:
        zet_app = _app(app.state.config_path)
        try:
            return _ai_controls_payload(zet_app)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/ai-controls/harvest")
    def ai_controls_harvest() -> dict[str, Any]:
        zet_app = _app(app.state.config_path)
        try:
            results = app.state.ai_job_coordinator.sweep(retry_failed=True)
            payload = _ai_controls_payload(zet_app)
            failed_count = sum(1 for result in results if "FAIL" in result.get("status", ""))
            if not results:
                payload["message"] = "No AI answer folders found."
            elif failed_count:
                payload["message"] = (
                    f"Harvested {len(results)} AI answer folder(s); "
                    f"{failed_count} failed and remain available for retry."
                )
            else:
                payload["message"] = f"Harvested {len(results)} AI answer folder(s)."
            payload["harvest_results"] = _jsonable(results)
            return payload
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/ai-controls/archive-harvested")
    def ai_controls_archive_harvested() -> dict[str, Any]:
        """Archive harvested AI answer folders."""
        zet_app = _app(app.state.config_path)
        try:
            result = zet_app.archive_harvested_answers()
            payload = _ai_controls_payload(zet_app)
            payload["message"] = (
                f"Archived {result['moved_count']} harvested answer folder(s); "
                f"skipped {result['skipped_count']} unharvested folder(s)."
            )
            payload["archive_result"] = result
            return payload
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/ai-controls/processes/{process_id}/{action}")
    def ai_controls_process_action(process_id: str, action: str) -> dict[str, Any]:
        zet_app = _app(app.state.config_path)
        try:
            if action == "start":
                zet_app.start_process(process_id)
                message = f"Started {process_id}."
            elif action == "stop":
                count = zet_app.stop_process(process_id)
                message = f"Stopped {count} process(es) for {process_id}."
            elif action == "restart":
                count = zet_app.restart_process(process_id)
                message = f"Restarted {process_id}; stopped {count} old process(es)."
            else:
                raise ValueError(f"Unsupported process action: {action}")
            payload = _ai_controls_payload(zet_app)
            payload["message"] = message
            return payload
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/config/processes")
    def config_processes() -> dict[str, Any]:
        """Return only managed process state for the lightweight Config page."""
        return {"processes": [status.to_dict() for status in _app(app.state.config_path).process_statuses()]}

    @app.post("/api/config/processes/{process_id}/{action}")
    def config_process_action(process_id: str, action: str) -> dict[str, Any]:
        """Manage a process without refreshing queue and harvest summaries."""
        zet_app = _app(app.state.config_path)
        try:
            if action == "start":
                zet_app.start_process(process_id)
                message = f"Started {process_id}."
            elif action == "stop":
                count = zet_app.stop_process(process_id)
                message = f"Stopped {count} process(es) for {process_id}."
            elif action == "restart":
                count = zet_app.restart_process(process_id)
                message = f"Restarted {process_id}; stopped {count} old process(es)."
            else:
                raise ValueError(f"Unsupported process action: {action}")
            return {
                "processes": [status.to_dict() for status in zet_app.process_statuses()],
                "message": message,
            }
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/ai-controls/recent-harvests")
    def ai_controls_recent_harvests(
        limit: int = Query(50, ge=1, le=200), cursor: str = Query(""), show_nsfw: bool = True
    ) -> dict[str, Any]:
        zet_app = _app(app.state.config_path)
        from zet.services.ai_queue_query_service import AIQueueQueryService
        return AIQueueQueryService(zet_app.ai_proxy_service.ai_proxy_path_service).query(
            history=True, cursor=cursor, limit=limit,
            hidden_universe_ids=zet_app.universe_service.hidden_universe_ids(show_nsfw))

    @app.get("/api/ai/jobs")
    def ai_jobs(universe_filter: str = "", provider: str = "", workflow: str = "", status: str = "",
                cursor: str = "", limit: int = Query(50, ge=1, le=200), show_nsfw: bool = True):
        from zet.services.ai_queue_query_service import AIQueueQueryService
        zet_app = _app(app.state.config_path)
        return AIQueueQueryService(zet_app.ai_proxy_service.ai_proxy_path_service).query(
            universe=universe_filter, provider=provider, workflow=workflow, status=status, cursor=cursor, limit=limit,
            hidden_universe_ids=zet_app.universe_service.hidden_universe_ids(show_nsfw))

    @app.delete("/api/ai/jobs/{job_id}")
    def delete_failed_ai_job(job_id: str):
        try:
            return _app(app.state.config_path).delete_failed_ai_job(job_id)
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        except (OSError, TimeoutError) as exc:
            raise HTTPException(status_code=409, detail=f"Cleanup incomplete; retry Delete job. {exc}") from exc

    @app.post("/api/library-index/history-backfill")
    def library_index_history_backfill(
        batch_size: int = Query(200, ge=1, le=200),
    ) -> dict[str, Any]:
        """Explicitly resume the bounded one-time harvested-history import."""
        try:
            return _app(app.state.config_path).backfill_ai_harvest_history(batch_size)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/processes/restart-zet")
    def restart_zet() -> dict[str, Any]:
        try:
            harvester_stopped, dashboard_stopped = _app(app.state.config_path).restart_zet()
            return {
                "message": "Restarting Zet.",
                "previous_boot": app.state.boot_id,
                "expected_revision": app.state.zet_app.runtime_identity_service.revision,
                "auto_harvest_stopped": harvester_stopped,
                "dashboard_stopped": dashboard_stopped,
            }
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/deployment")
    def deployment_status():
        return _app(app.state.config_path).deployment_service.status()

    @app.post("/api/deployment/update", status_code=202)
    def deployment_update():
        try:
            return _app(app.state.config_path).deployment_service.start(app.state.boot_id)
        except ValueError as exc:
            raise HTTPException(getattr(exc, "status_code", 400), str(exc)) from exc

    @app.get("/api/deployment/templates")
    def deployment_template_preview():
        try:
            return _app(app.state.config_path).deployment_service.templates.preview()
        except ValueError as exc:
            raise HTTPException(getattr(exc, "status_code", 400), str(exc)) from exc

    @app.post("/api/deployment/templates", status_code=202)
    def deployment_template_publish(payload: dict[str, Any] = Body(...)):
        try:
            return _app(app.state.config_path).deployment_service.templates.start(payload)
        except ValueError as exc:
            raise HTTPException(getattr(exc, "status_code", 400), str(exc)) from exc

    @app.post("/api/deployment/templates/{identifier}/refresh")
    def deployment_template_refresh(identifier: str):
        try:
            return _app(app.state.config_path).deployment_service.templates.refresh(identifier)
        except ValueError as exc:
            raise HTTPException(getattr(exc, "status_code", 400), str(exc)) from exc

    @app.post("/api/deployment/templates/{identifier}/retry", status_code=202)
    def deployment_template_retry(identifier: str):
        try:
            return _app(app.state.config_path).deployment_service.templates.retry(identifier)
        except ValueError as exc:
            raise HTTPException(getattr(exc, "status_code", 400), str(exc)) from exc

    @app.post("/api/deployment/stage", status_code=202)
    def deployment_stage():
        try:
            return _app(app.state.config_path).deployment_service.start(app.state.boot_id, stage_only=True)
        except ValueError as exc:
            raise HTTPException(getattr(exc, "status_code", 400), str(exc)) from exc

    @app.get("/api/local-image/checkpoints")
    def local_image_checkpoints(
        preset: str = Query("comfyui-qwen-image-2-1-scene"),
        backend: str = Query("comfyui"),
    ) -> dict[str, Any]:
        try:
            zet_app = _app(app.state.config_path)
            profiles_path = zet_app.config.state_file(Path(app.state.config_path).resolve().parent, "Local_Render_Presets.json")
            service = LocalRenderBackendService(profiles_path, zet_app.config.base_ai_queue_path, config=zet_app.config)
            server_url = zet_app.config.comfyui_server_url if backend == "comfyui" else ""
            return {
                "checkpoints": service.list_checkpoints(preset, backend=backend, server_url=server_url),
                "default_model": service.preset(preset).get("diffusion_model", ""),
            }
        except Exception as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc

    @app.get("/api/ai/models")
    def ai_models():
        from zet.services.ai_model_catalog_service import AIModelCatalogService
        config = _app(app.state.config_path).config
        return AIModelCatalogService(config.base_ai_queue_path, config=config).catalog()

    @app.post("/api/ai/models")
    def refresh_ai_models():
        from zet.services.ai_model_catalog_service import AIModelCatalogService
        config = _app(app.state.config_path).config
        return AIModelCatalogService(config.base_ai_queue_path, config=config).catalog(refresh=True)

    @app.get("/api/ai-controls/ollama-models")
    def ai_controls_ollama_models() -> dict[str, Any]:
        try:
            service = app.state.ollama_model_service
            catalog = service.cached_models()
            return catalog if catalog is not None else service.refresh_model_catalog()
        except Exception as exc:
            raise HTTPException(status_code=503, detail=f"Unable to load Ollama models: {exc}") from exc

    @app.post("/api/ai-controls/ollama-models/refresh")
    def refresh_ai_controls_ollama_models() -> dict[str, Any]:
        try:
            return app.state.ollama_model_service.refresh_model_catalog()
        except Exception as exc:
            raise HTTPException(status_code=503, detail=f"Unable to refresh Ollama models: {exc}") from exc

    @app.get("/api/render-console/tasks")
    def render_console_tasks(
        character: str = Query(""),
        phase: str = Query(""),
        story_slug: str = Query(""),
        scene_slug: str = Query(""),
    ) -> dict[str, Any]:
        """List manual render tasks for the selected workspace context."""
        zet_app = _app(app.state.config_path)
        queue = _render_console_queue(app.state.config_path)
        service = ManualRenderSubmissionService(queue)
        try:
            return {
                "tasks": [
                    _render_console_task_payload(zet_app, task)
                    for task in service.list_tasks(character, phase, story_slug, scene_slug)
                ]
            }
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/render-console/refinement-metrics")
    def render_console_refinement_metrics() -> dict[str, Any]:
        """Summarize explicit refinement telemetry from manual ChatGPT renders."""
        try:
            return ManualRenderMetricsService(ConfigService.load(app.state.config_path)).summary()
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/render-console/publications")
    def render_console_publications() -> dict[str, Any]:
        """Inspect durable manual-render publication intents and staging bundles."""
        try:
            return {"publications": _app(app.state.config_path).inspect_manual_render_publications()}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/render-console/publications/{ask_id}/recover")
    def render_console_recover_publication(ask_id: str) -> dict[str, Any]:
        """Explicitly recover one complete manual-render publication."""
        zet_app = _app(app.state.config_path)
        try:
            answer_path = zet_app.recover_manual_render_publication(ask_id)
            return {
                "ask_id": ask_id,
                "ready_path": str(answer_path),
                "publications": zet_app.inspect_manual_render_publications(),
                "message": f"Recovered manual render publication {ask_id}.",
            }
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/render-console/tasks/{ask_id}")
    def render_console_task_detail(ask_id: str, character: str = Query(""), phase: str = Query("")) -> dict[str, Any]:
        """Return one manual render task for the selected character phase."""
        queue = _render_console_queue(app.state.config_path)
        task = ManualRenderSubmissionService(queue).get_task(ask_id, character, phase)
        if task is None:
            raise HTTPException(status_code=404, detail=f"Manual render task not found: {ask_id}")
        zet_app = _app(app.state.config_path)
        return _render_console_detail_payload(zet_app, queue, task)

    @app.get("/api/local-image-review/tasks/{ask_id}")
    def local_image_review_task(ask_id: str, character: str = Query(""), phase: str = Query("")) -> dict[str, Any]:
        queue = _render_console_queue(app.state.config_path)
        task = ManualRenderSubmissionService(queue).get_task(ask_id, character, phase)
        if task is None:
            raise HTTPException(status_code=404, detail=f"Manual render task not found: {ask_id}")
        try:
            return _local_image_review_payload(_app(app.state.config_path), task)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/local-image-review/tasks/{ask_id}/images")
    def local_image_review_generate(
        ask_id: str,
        count: int = Query(1, ge=1, le=10),
        character: str = Query(""),
        phase: str = Query(""),
    ) -> dict[str, Any]:
        queue = _render_console_queue(app.state.config_path)
        task = ManualRenderSubmissionService(queue).get_task(ask_id, character, phase)
        if task is None:
            raise HTTPException(status_code=404, detail=f"Manual render task not found: {ask_id}")
        try:
            zet_app = _app(app.state.config_path)
            queued = LocalImageReviewService(zet_app).queue_images(task, count)
            payload = _local_image_review_payload(zet_app, task)
            payload["queued"] = queued
            payload["message"] = f"Queued {len(queued)} local image render(s) with distinct seeds."
            return payload
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/local-image-review/tasks/{ask_id}/images/all-checkpoints")
    def local_image_review_generate_all_checkpoints(
        ask_id: str,
        count: int = Query(1, ge=1, le=10),
        character: str = Query(""),
        phase: str = Query(""),
    ) -> dict[str, Any]:
        queue = _render_console_queue(app.state.config_path)
        task = ManualRenderSubmissionService(queue).get_task(ask_id, character, phase)
        if task is None:
            raise HTTPException(status_code=404, detail=f"Manual render task not found: {ask_id}")
        try:
            zet_app = _app(app.state.config_path)
            queued, checkpoint_count = LocalImageReviewService(zet_app).queue_images_for_all_checkpoints(task, count)
            payload = _local_image_review_payload(zet_app, task)
            payload["queued"] = queued
            payload["message"] = (
                f"Queued {len(queued)} local image render(s) across {checkpoint_count} checkpoint(s)."
            )
            return payload
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.delete("/api/local-image-review/tasks/{ask_id}/images")
    def local_image_review_clear(
        ask_id: str,
        character: str = Query(""),
        phase: str = Query(""),
    ) -> dict[str, Any]:
        queue = _render_console_queue(app.state.config_path)
        task = ManualRenderSubmissionService(queue).get_task(ask_id, character, phase)
        if task is None:
            raise HTTPException(status_code=404, detail=f"Manual render task not found: {ask_id}")
        try:
            zet_app = _app(app.state.config_path)
            removed = LocalImageReviewService(zet_app).clear_images(task)
            payload = _local_image_review_payload(zet_app, task)
            payload["removed_count"] = removed
            payload["message"] = f"Cleared {removed} local image(s)."
            return payload
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/render-console/tasks/{ask_id}/recompile")
    def render_console_recompile_prompt(
        ask_id: str,
        character: str = Query(""),
        phase: str = Query(""),
        invalidate_review_artifacts: bool = Query(False),
    ) -> dict[str, Any]:
        """Recompile an asset prompt and refresh the queued render prompt."""
        queue = _render_console_queue(app.state.config_path)
        service = ManualRenderSubmissionService(queue)
        task = service.get_task(ask_id, character, phase)
        if task is None:
            raise HTTPException(status_code=404, detail=f"Manual render task not found: {ask_id}")
        if task.asset_id is None:
            raise HTTPException(status_code=400, detail="Scene prompts must be edited in Scene Builder.")
        zet_app = _app(app.state.config_path)
        try:
            context = zet_app.recompile_prompt_review(
                task.character,
                task.phase,
                task.asset_id,
                invalidate_review_artifacts=invalidate_review_artifacts,
            )
            if context.prompt_text is None:
                raise ValueError(f"No Final_Image_Prompt.md found for Asset {task.asset_id}.")
            task = next(item for item in queue.list_tasks()
                        if item.asset_id == task.asset_id and item.character == task.character and item.phase == task.phase)
            payload = _render_console_detail_payload(zet_app, queue, task)
            payload["message"] = f"Prompt recompiled for Asset {task.asset_id}."
            return payload
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/render-console/tasks/{ask_id}/local-test-render")
    def render_console_local_test_render(ask_id: str, character: str = Query(""), phase: str = Query(""),
                                         payload: dict[str, Any] = Body(default={})) -> dict[str, Any]:
        """Generate a local test render for a render-console task."""
        queue = _render_console_queue(app.state.config_path)
        task = ManualRenderSubmissionService(queue).get_task(ask_id, character, phase)
        if task is None:
            raise HTTPException(status_code=404, detail=f"Manual render task not found: {ask_id}")
        try:
            zet_app = _app(app.state.config_path)
            if task.asset_id is not None:
                context = zet_app.prompt_review_service.get_context(task.character, task.phase, task.asset_id)
                if context.condensed_prompt_path is None:
                    raise FileNotFoundError(f"No condensed prompt was found for task {ask_id}.")
                ask_path = zet_app.stage_render_task_local_render_ask(task.manifest, context.condensed_prompt_path, context.condensed_prompt_path.parent)
            else:
                workspace = _render_console_task_workspace(task)
                manifest = dict(task.manifest)
                selected_profile = (str(payload["render_profile"]) if "render_profile" in payload else
                                    "comfyui-qwen-image-2-1-scene" if (workspace / "Scene_Render_IR.json").is_file()
                                    else None)
                ask_path = zet_app.stage_scene_local_render_ask(
                    manifest, workspace,
                    qwen_prompt_override=str(payload["qwen_prompt"]) if "qwen_prompt" in payload else None,
                    render_profile=selected_profile,
                )
            payload = {
                "task": task.to_dict(),
                "manifest": _jsonable(task.manifest),
                "prompt": queue.read_prompt(task),
                "local_prompt": _render_console_local_prompt_payload(zet_app, task),
            }
            payload["message"] = f"Local test render queued: {ask_path}" if ask_path else "Local test render already queued."
            return payload
        except LocalRenderUnavailable as exc:
            raise HTTPException(status_code=503, detail="Local render backend unavailable.") from exc
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/render-console/tasks/{ask_id}/local-test-render/api-params")
    def render_console_local_test_render_api_params(ask_id: str, character: str = Query(""), phase: str = Query("")) -> dict[str, Any]:
        """Return harvested local test render API parameters for a render-console task."""
        queue = _render_console_queue(app.state.config_path)
        task = ManualRenderSubmissionService(queue).get_task(ask_id, character, phase)
        if task is None:
            raise HTTPException(status_code=404, detail=f"Manual render task not found: {ask_id}")
        try:
            if task.asset_id is not None:
                zet_app = _app(app.state.config_path)
                context = zet_app.prompt_review_service.get_context(task.character, task.phase, task.asset_id)
                if context.condensed_prompt_path is None:
                    raise FileNotFoundError(f"No condensed prompt was found for task {ask_id}.")
                workspace = context.condensed_prompt_path.parent
            else:
                workspace = _render_console_task_workspace(task)
            api_call_path = _render_console_local_api_call_path(workspace)
            if not api_call_path.exists():
                raise FileNotFoundError(f"No harvested local render API artifact was found for task {ask_id}.")
            return {"path": str(api_call_path), "text": api_call_path.read_text(encoding="utf-8")}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.delete("/api/render-console/tasks/{ask_id}/local-test-render")
    def render_console_clear_local_test_render(ask_id: str, character: str = Query(""), phase: str = Query("")) -> dict[str, Any]:
        """Delete all local test renders for a render-console task."""
        queue = _render_console_queue(app.state.config_path)
        task = ManualRenderSubmissionService(queue).get_task(ask_id, character, phase)
        if task is None:
            raise HTTPException(status_code=404, detail=f"Manual render task not found: {ask_id}")
        try:
            zet_app = _app(app.state.config_path)
            removed = LocalImageReviewService(zet_app).clear_images(task)
            return {
                "task": task.to_dict(),
                "manifest": _jsonable(task.manifest),
                "prompt": queue.read_prompt(task),
                "local_prompt": _render_console_local_prompt_payload(zet_app, task),
                "message": f"Cleared {removed} local image(s).",
            }
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/render-console/tasks/{ask_id}/answer-image")
    async def render_console_answer_image(
        ask_id: str,
        request: Request,
        render_comment: str = Query("", max_length=10000),
        refinement_required: bool = Query(False),
        additional_image_generations: int = Query(0, ge=0, le=10000),
        refinement_note: str = Query("", max_length=2000),
        character: str = Query(""),
        phase: str = Query(""),
    ) -> dict[str, Any]:
        """Write a successful render answer for a task in the selected character phase."""
        queue = _render_console_queue(app.state.config_path)
        service = ManualRenderSubmissionService(queue)
        task = service.get_task(ask_id, character, phase)
        if task is None:
            raise HTTPException(status_code=404, detail=f"Manual render task not found: {ask_id}")
        image_bytes = await request.body()
        content_type = request.headers.get("content-type", "")
        try:
            answer_path = service.submit_image(
                task,
                image_bytes,
                content_type,
                render_comment,
                refinement_required,
                additional_image_generations,
                refinement_note,
            )
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        review = None
        harvest_warning = ""
        if task.manifest.get("story_slug") and task.manifest.get("scene_slug"):
            try:
                zet_app = _app(app.state.config_path)
                zet_app.asset_service.ai_answer_harvester.apply_answer_folder(answer_path)
                review = asdict(zet_app.scene_image_review_status(
                    str(task.manifest["story_slug"]),
                    str(task.manifest["scene_slug"]),
                    str(task.manifest.get("render_target_id") or "main"),
                ))
            except Exception as exc:
                harvest_warning = f"Image answer was saved and is pending harvest: {exc}"
        try:
            tasks = service.list_tasks(character, phase)
        except Exception:
            tasks = []
        return {
            "status": "ACCEPTED" if harvest_warning else "SUCCESS",
            "answer_path": str(answer_path),
            "remaining_tasks": [item.to_dict() for item in tasks],
            "scene_image_review": review,
            "harvest_warning": harvest_warning,
        }

    @app.post("/api/render-console/tasks/{ask_id}/fail")
    async def render_console_fail_task(
        ask_id: str,
        request: Request,
        character: str = Query(""),
        phase: str = Query(""),
    ) -> dict[str, Any]:
        """Write a failed render answer for a task in the selected character phase."""
        queue = _render_console_queue(app.state.config_path)
        service = ManualRenderSubmissionService(queue)
        task = service.get_task(ask_id, character, phase)
        if task is None:
            raise HTTPException(status_code=404, detail=f"Manual render task not found: {ask_id}")
        payload = await request.json()
        reason = str(payload.get("reason") or "")
        try:
            answer_path = service.submit_failure(task, reason)
            tasks = service.list_tasks(character, phase)
            return {
                "status": "ERROR",
                "answer_path": str(answer_path),
                "remaining_tasks": [item.to_dict() for item in tasks],
            }
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/assets/{asset_id}/run-current-worker")
    def run_current_worker(asset_id: int, character: str = Query(...), phase: str = Query(...)) -> dict[str, Any]:
        zet_app = _app(app.state.config_path)
        try:
            result = zet_app.asset(character, phase, asset_id).run_current_worker_chain()
            message = f"Ran {result.worker_count} worker(s). Finished at {result.asset.pipeline_stage}."
            if result.messages:
                message = f"{message} " + " | ".join(result.messages)
            return _action_response(zet_app, character, phase, result.asset.asset_id, message)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/assets/{asset_id}/run-housekeeping")
    def run_housekeeping(asset_id: int, character: str = Query(...), phase: str = Query(...)) -> dict[str, Any]:
        zet_app = _app(app.state.config_path)
        try:
            path = zet_app.asset(character, phase, asset_id).run_housekeeping()
            return _action_response(zet_app, character, phase, asset_id, f"Housekeeping complete at {path}.")
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/assets/{asset_id}/regenerate")
    def regenerate(asset_id: int, character: str = Query(...), phase: str = Query(...)) -> dict[str, Any]:
        zet_app = _app(app.state.config_path)
        try:
            result = zet_app.asset(character, phase, asset_id).regenerate_and_advance()
            message = f"Asset regenerated and advanced to {result.asset.pipeline_stage}."
            if result.messages:
                message = f"{message} " + " | ".join(result.messages)
            return _action_response(zet_app, character, phase, result.asset.asset_id, message)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/assets/{asset_id}/regenerate-and-clear-references")
    def regenerate_and_clear_references(asset_id: int, character: str = Query(...), phase: str = Query(...)) -> dict[str, Any]:
        zet_app = _app(app.state.config_path)
        try:
            updated = zet_app.asset(character, phase, asset_id).regenerate_and_clear_references()
            return _action_response(zet_app, character, phase, updated.asset_id, "Asset regenerated at MANIFEST with references cleared.")
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/assets/{asset_id}/promote-to-locked")
    def promote_to_locked(asset_id: int, character: str = Query(...), phase: str = Query(...)) -> dict[str, Any]:
        zet_app = _app(app.state.config_path)
        try:
            updated = zet_app.asset(character, phase, asset_id).promote_to_locked()
            return _action_response(zet_app, character, phase, updated.asset_id, "Asset promoted to LOCKED.")
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/assets/{asset_id}/keep-locked")
    def keep_locked(asset_id: int, character: str = Query(...), phase: str = Query(...)) -> dict[str, Any]:
        zet_app = _app(app.state.config_path)
        try:
            updated = zet_app.asset(character, phase, asset_id).keep_locked()
            return _action_response(zet_app, character, phase, updated.asset_id, "Keeping existing locked image.")
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.api_route("/api/stories", methods=["POST", "PUT", "PATCH", "DELETE"], include_in_schema=False)
    @app.api_route("/api/local-scene-batches", methods=["GET", "POST", "PUT", "PATCH", "DELETE"], include_in_schema=False)
    @app.api_route("/api/local-scene-batches/{retired_path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"], include_in_schema=False)
    @app.api_route("/api/scene-candidates", methods=["GET", "POST"], include_in_schema=False)
    @app.api_route("/api/scene-candidates/{retired_path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"], include_in_schema=False)
    @app.api_route("/api/render-review/scenes/{retired_path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"], include_in_schema=False)
    @app.api_route("/api/stories/{retired_path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"], include_in_schema=False)
    def retired_scene_route(retired_path: str = ""):
        raise HTTPException(410, "Scene Builder is retired. Use /api/narrative and the dashboard Stories workspace.")

    return app


def create_app(config_path="config.toml", performance=None, *, validate_catalog_on_create=True):
    from zet.services.storage_health_service import storage_health
    from zet.services.storage_bootstrap_service import waiting_app, install_storage_status
    config = ConfigService.load(config_path)
    health = storage_health(config)
    def factory():
        result = _create_available_app(config_path, performance, validate_catalog_on_create=validate_catalog_on_create)
        install_storage_status(result, storage_health(result.state.zet_app.config), config)
        return result
    if not health.poll()["available"]:
        return waiting_app(config, factory)
    try:
        return factory()
    except Exception as exc:
        if not health.check_error(exc):
            raise
        return waiting_app(config, factory)


if __name__ != "__main__":
    app = create_app(validate_catalog_on_create=False)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run the Zet FastAPI web dashboard.")
    parser.add_argument("--config", default="config.toml")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8081)
    parser.add_argument("--debug", action="store_true", help="Keep completed queue payloads locally for recovery.")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    import os
    os.environ["ZET_WEB_HOST"] = args.host
    os.environ["ZET_WEB_PORT"] = str(args.port)
    os.environ["ZET_CONFIG_PATH"] = str(Path(args.config).resolve())
    if args.debug:
        import os
        os.environ["ZET_AI_QUEUE_DEBUG"] = "1"
    import uvicorn

    uvicorn.run(create_app(args.config), host=args.host, port=args.port, reload=False, timeout_graceful_shutdown=30)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
