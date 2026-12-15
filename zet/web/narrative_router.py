"""HTTP presentation for the independent narrative workflow."""
from fastapi import APIRouter, Body, HTTPException, Query, Request
from fastapi.responses import FileResponse, Response
from fastapi.responses import JSONResponse

from zet.services.image_production_service import RenderAlreadyStarted
from zet.services.narrative_scene_service import ProtectedNarrativeImages
from zet.services.narrative_revision_service import NarrativeRevisionConflict
from zet.services.protected_effect_preview import ProtectedEffectsChanged
from zet.web.captured_image_response import captured_image_response
from zet.web.image_preview import preview_response


def create_narrative_router(app_provider):
    router = APIRouter(prefix="/api/narrative", tags=["narrative"])

    def call(method, *args, **kwargs):
        try:
            return method(*args, **kwargs)
        except RenderAlreadyStarted as exc:
            raise HTTPException(409, detail=str(exc)) from exc
        except ProtectedNarrativeImages as exc:
            raise HTTPException(409, detail={"message": str(exc), "protected_images": exc.images}) from exc
        except ProtectedEffectsChanged as exc:
            raise HTTPException(409, detail={"message": str(exc), "preview": exc.preview}) from exc
        except NarrativeRevisionConflict as exc:
            raise HTTPException(409, detail={"message": str(exc), "conflicts": exc.conflicts,
                                             "recovery_id": exc.recovery_id}) from exc
        except KeyError as exc:
            raise HTTPException(404, detail=str(exc).strip("'")) from exc
        except (ValueError, FileNotFoundError) as exc:
            raise HTTPException(400, detail=str(exc)) from exc

    def author():
        return app_provider().narrative_scene_service

    @router.get("/stories/{story}/study-updates")
    def story_study_updates(story: str):
        return call(app_provider().narrative_continuity_service.study_updates, story)

    @router.put("/stories/{story}/study-updates")
    def story_apply_study_updates(story: str, data: dict = Body(...)):
        return call(app_provider().narrative_continuity_service.apply_study_updates, story, data)

    @router.get("/stories/{story}/continuity")
    def continuity_workspace(story: str):
        return call(app_provider().narrative_continuity_service.workspace, story)

    @router.put("/stories/{story}/continuity")
    def continuity_save(story: str, data: dict = Body(...)):
        return call(app_provider().narrative_continuity_service.save, story, data)

    @router.post("/stories/{story}/continuity/preview")
    def continuity_preview(story: str, data: dict = Body(...)):
        return call(app_provider().narrative_continuity_service.snapshot, story, data.get("purpose", ""),
                    scene_id=data.get("scene_id", ""), target_id=data.get("target_id", ""),
                    participant_ids=data.get("participant_ids"))

    @router.post("/stories/{story}/continuity/{scene}/review")
    def continuity_review(story: str, scene: str, data: dict = Body(...)):
        return call(app_provider().narrative_continuity_service.review_scene, story, scene, data.get("revision"))

    def generation():
        return app_provider().narrative_generation_service

    def candidates():
        return app_provider().narrative_candidate_import_service

    def storyboards():
        return app_provider().narrative_storyboard_import_service

    def wizard():
        return app_provider().narrative_story_wizard_service

    def revisions():
        return app_provider().narrative_revision_service

    @router.post("/stories/{story}/revisions")
    def revision_create(story: str, data: dict = Body(...)):
        return call(revisions().create, story, data)

    @router.get("/stories/{story}/revisions")
    def revision_list(story: str):
        return call(revisions().list, story)

    @router.post("/stories/{story}/revisions/{revision}/generate")
    def revision_generate(story: str, revision: str, data: dict = Body(...)):
        return call(revisions().generate, story, revision, data)

    @router.post("/stories/{story}/revisions/{revision}/retry")
    def revision_retry(story: str, revision: str, data: dict = Body(...)):
        return call(revisions().retry, story, revision, data)

    @router.post("/stories/{story}/revisions/{revision}/cancel")
    def revision_cancel(story: str, revision: str, data: dict = Body(...)):
        return call(revisions().cancel, story, revision, data)

    @router.put("/stories/{story}/revisions/{revision}/proposal")
    def revision_proposal(story: str, revision: str, data: dict = Body(...)):
        return call(revisions().propose, story, revision, data)

    @router.post("/stories/{story}/revisions/{revision}/preview")
    def revision_preview(story: str, revision: str, data: dict = Body(...)):
        return call(revisions().preview, story, revision, data)

    @router.get("/stories/{story}/revisions/{revision}")
    def revision_status(story: str, revision: str):
        return call(revisions().status, story, revision)

    @router.post("/stories/{story}/revisions/{revision}/apply")
    def revision_apply(story: str, revision: str, data: dict = Body(...)):
        return call(revisions().apply, story, revision, data)

    @router.post("/stories/{story}/revisions/{revision}/keep-applied")
    def revision_keep(story: str, revision: str):
        return call(revisions().keep_applied, story, revision)

    @router.get("/story-wizards")
    def wizard_list():
        return call(wizard().list)

    @router.get("/story-wizards/sources")
    def wizard_sources():
        return call(wizard().sources)

    @router.post("/story-wizards")
    def wizard_create(data: dict = Body(...)):
        return call(wizard().create, data)

    @router.get("/story-wizards/{session_id}")
    def wizard_detail(session_id: str):
        return call(wizard().detail, session_id)

    @router.patch("/story-wizards/{session_id}")
    def wizard_manage(session_id: str, data: dict = Body(...)):
        return call(wizard().manage, session_id, data)

    @router.get("/story-wizards/{session_id}/study-updates")
    def wizard_study_updates(session_id: str):
        return call(wizard().study_updates, session_id)

    @router.put("/story-wizards/{session_id}/study-updates")
    def wizard_apply_study_updates(session_id: str, data: dict = Body(...)):
        return call(wizard().apply_study_updates, session_id, data)

    @router.post("/story-wizards/{session_id}/scenes")
    def wizard_scene_action(session_id: str, data: dict = Body(...)):
        return call(wizard().manage_scene, session_id, data)

    @router.get("/story-wizards/{session_id}/progress")
    def wizard_progress(session_id: str):
        return call(wizard().progress, session_id)

    @router.put("/story-wizards/{session_id}")
    def wizard_save(session_id: str, data: dict = Body(...)):
        return call(wizard().save, session_id, data)

    @router.post("/story-wizards/{session_id}/generate")
    def wizard_generate(session_id: str, data: dict = Body(...)):
        return call(wizard().generate, session_id, data)

    @router.post("/story-wizards/{session_id}/resolve")
    def wizard_resolve(session_id: str, data: dict = Body(...)):
        return call(wizard().resolve, session_id, data)

    @router.post("/story-wizards/{session_id}/answer")
    def wizard_answer(session_id: str, data: dict = Body(...)):
        return call(wizard().answer, session_id, data)

    @router.post("/story-wizards/{session_id}/preview")
    def wizard_preview(session_id: str, data: dict = Body(...)):
        return call(wizard().preview, session_id, data.get("revision"))

    @router.get("/story-wizards/{session_id}/publication")
    def wizard_publication_status(session_id: str):
        return call(wizard().publication_status, session_id)

    @router.post("/story-wizards/{session_id}/publication/preview")
    def wizard_publication_preview(session_id: str, data: dict = Body(...)):
        return call(wizard().preview, session_id, data.get("revision"))

    @router.put("/story-wizards/{session_id}/publication/review")
    def wizard_publication_review(session_id: str, data: dict = Body(...)):
        return call(wizard().publication_review, session_id, data)

    @router.post("/story-wizards/{session_id}/publication/apply")
    def wizard_publication_apply(session_id: str, data: dict = Body(...)):
        return call(wizard().publish, session_id, data)

    @router.post("/story-wizards/{session_id}/publication/keep-partial")
    def wizard_publication_keep_partial(session_id: str, data: dict = Body(...)):
        return call(wizard().keep_partial, session_id, data)

    @router.get("/story-wizards/{session_id}/context")
    def wizard_context(session_id: str):
        return call(wizard().context_preview, session_id)

    @router.get("/story-wizards/{session_id}/export")
    def wizard_export(session_id: str, revision: int):
        try:
            content = wizard().export(session_id, revision)
        except KeyError as exc:
            raise HTTPException(404, detail=str(exc).strip("'")) from exc
        except ValueError as exc:
            raise HTTPException(400, detail=str(exc)) from exc
        return Response(content, media_type="application/json",
                        headers={"Content-Disposition": f'attachment; filename="storyboard-{session_id[:8]}.json"'})

    @router.post("/storyboards/preview")
    def storyboard_preview(data: dict = Body(...)):
        return call(storyboards().preview, data.get("content", ""))

    @router.put("/stories/{story}/scenes/{scene}/elements/{element}/study")
    def element_study(story: str, scene: str, element: str, data: dict = Body(...)):
        app = app_provider()
        return call(app.narrative_scene_service.set_element_study, story, scene, element, data)

    @router.post("/storyboards/import")
    def storyboard_import(data: dict = Body(...)):
        return call(storyboards().import_storyboard, data.get("content", ""), data.get("digest", ""))

    @router.get("/candidate-sources")
    def candidate_sources():
        return call(candidates().list_sources)

    @router.get("/candidates")
    def candidate_list(source_key: str):
        return call(candidates().list_candidates, source_key)

    @router.post("/candidates/{source_key}/{candidate_id}/import")
    def candidate_import(source_key: str, candidate_id: str, data: dict = Body(...)):
        return call(candidates().import_candidate, source_key, candidate_id, data.get("story_id", ""))

    @router.post("/candidates/{source_key}/{candidate_id}/passed")
    def candidate_passed(source_key: str, candidate_id: str, data: dict = Body(...)):
        return call(candidates().set_passed, source_key, candidate_id, bool(data.get("passed")))

    @router.post("/candidates/{source_key}/{candidate_id}/review")
    def candidate_review(source_key: str, candidate_id: str, data: dict = Body(...)):
        return call(candidates().review, source_key, candidate_id, data.get("story_id", ""), data.get("scene_id", ""), bool(data.get("acknowledge")))

    def references():
        return app_provider().narrative_reference_service

    @router.get("/sources")
    def source_options(kind: str = Query("backdrop"), story_id: str = Query("")):
        return call(references().sources, kind, story_id)

    @router.post("/sources/preview")
    def source_preview(data: dict = Body(...)):
        return call(references().preview, data)

    @router.get("/options")
    def options():
        app = app_provider()
        from zet.services.ai_model_catalog_service import AIModelCatalogService
        from zet.services.llm_role_service import resolve_role_model
        return {"model": resolve_role_model(app.config, "narrative_prompt"), "slot_count": 8, "renderer": "Qwen Image 2.1",
                "wizard_model": resolve_role_model(app.config, "narrative_story_wizard"),
                "study_model": resolve_role_model(app.config, "narrative_study"),
                "codex_models": [item["id"] for item in AIModelCatalogService(app.config.base_ai_queue_path, config=app.config).models(providers=["codex"])]}

    @router.get("/scene-text-style")
    def text_style(story: str = ""):
        from zet.services.scene_text_style_service import effective_style, DEFAULTS, available_fonts
        app = app_provider()
        parent = author().repository.read(story) if story else {}
        return {"fonts": available_fonts(), "effective": effective_style(app.config.base_library_path, parent), "defaults": DEFAULTS,
                "overrides": parent.get("scene_text_style_override", {})}

    @router.post("/scene-text-style/preview")
    def text_style_preview(data: dict = Body(...)):
        from zet.services.scene_text_style_service import validate_style
        from zet.services.scene_text_render_service import render, tight_box
        from PIL import Image
        from pathlib import Path
        from io import BytesIO
        from base64 import b64encode
        style = call(validate_style, data.get("style", data))
        sample_text = data.get("sample_text", "The goblin laughed! <b>Bold</b> and <i>italic</i>.")
        if not isinstance(sample_text, str) or len(sample_text)>1000: raise HTTPException(400, detail="Sample text must be 1,000 characters or fewer.")
        asset = Path(__file__).resolve().parents[1] / "assets" / "scene_text_test.png"
        with Image.open(asset) as backdrop: size=backdrop.size
        entry={"id":"sample","text":sample_text,"tail":"none"}
        box=[.05,.12,.48,.65]
        try:
            box=tight_box(size,sample_text,box,style)
            box[0]=.05;box[1]=.12
        except ValueError: pass
        image, errors = call(render, size, [entry], {"sample":{"box":box}}, style)
        output=BytesIO();image.save(output,format="PNG")
        return {"overlay":"data:image/png;base64,"+b64encode(output.getvalue()).decode(), "errors":errors, "width":size[0], "height":size[1]}

    @router.get("/scene-text-style/backdrop")
    def text_style_backdrop():
        from pathlib import Path
        return FileResponse(Path(__file__).resolve().parents[1] / "assets" / "scene_text_test.png", media_type="image/png")

    @router.get("/library")
    def library(q: str = Query("")):
        return call(author().library_options, q)

    @router.get("/library/{asset_id}/image")
    def reference_image(asset_id: str, request: Request, preview: str = Query("")):
        asset = call(author().library_asset, asset_id)
        if preview:
            from pathlib import Path
            return preview_response(Path(asset["image_path"]), app_provider().config, preview, request)
        return FileResponse(asset["image_path"])

    @router.get("/stories")
    def stories():
        return call(author().stories)

    @router.get("/legacy-location")
    def legacy_location(story_slug: str, scene_slug: str = "", optional: bool = False):
        return call(author().legacy_location, story_slug, scene_slug, not optional)

    @router.post("/stories")
    def create_story(data: dict = Body(...)):
        return call(author().create_story, data)

    @router.get("/stories/{story}")
    def story_detail(story: str):
        return call(author().story, story)

    @router.patch("/stories/{story}")
    def update_story(story: str, data: dict = Body(...)):
        return call(author().update_story, story, data)

    @router.delete("/stories/{story}")
    def delete_story(story: str, data: dict = Body(default={})):
        call(author().delete, story, "", "", data.get("confirm_ids", []))
        return {"deleted": True}

    @router.post("/stories/{story}/scenes")
    def create_scene(story: str, data: dict = Body(...)):
        return call(author().create_scene, story, data)

    @router.post("/stories/{story}/scenes/copy")
    def copy_scene(story: str, data: dict = Body(...)):
        return call(author().copy_scene, story, data)

    @router.get("/stories/{story}/scenes/{scene}")
    def scene_detail(story: str, scene: str):
        return call(author().scene, story, scene)

    @router.patch("/stories/{story}/scenes/{scene}")
    def update_scene(story: str, scene: str, data: dict = Body(...)):
        return call(author().update_scene, story, scene, data)

    @router.get("/stories/{story}/scenes/{scene}/legacy-image")
    def legacy_image(story: str, scene: str):
        return FileResponse(call(author().legacy_image, story, scene)["image_path"])

    @router.delete("/stories/{story}/scenes/{scene}")
    def delete_scene(story: str, scene: str, data: dict = Body(default={})):
        call(author().delete, story, scene, "", data.get("confirm_ids", []))
        return {"deleted": True}

    @router.post("/stories/{story}/scenes/{scene}/elements")
    def create_element(story: str, scene: str, data: dict = Body(...)):
        return call(author().save_element, story, scene, data)

    @router.patch("/stories/{story}/scenes/{scene}/elements/{element}")
    def update_element(story: str, scene: str, element: str, data: dict = Body(...)):
        return call(author().save_element, story, scene, data, element)

    @router.delete("/stories/{story}/scenes/{scene}/elements/{element}")
    def delete_element(story: str, scene: str, element: str):
        call(author().delete_element, story, scene, element)
        return {"deleted": True}

    @router.get("/stories/{story}/scenes/{scene}/targets")
    def list_targets(story: str, scene: str):
        return call(author().list_targets, story, scene)

    @router.post("/stories/{story}/scenes/{scene}/targets")
    def create_target(story: str, scene: str, data: dict = Body(...)):
        return call(author().create_target, story, scene, data)

    target_path = "/stories/{story}/scenes/{scene}/targets/{target}"

    @router.post("/stories/{story}/scenes/{scene}/references")
    def import_reference(story: str, scene: str, data: dict = Body(...)):
        return call(references().create, story, scene, data)

    @router.post(target_path + "/backdrop-source")
    def backdrop_source_action(story: str, scene: str, target: str, data: dict = Body(...)):
        return call(references().backdrop_action, story, scene, target, data)

    @router.get(target_path + "/source-image")
    def pinned_source_image(story: str, scene: str, target: str):
        return FileResponse(call(references().image, story, scene, target))

    @router.get(target_path + "/crop-preview")
    def crop_preview(story: str, scene: str, target: str):
        return Response(call(references().crop, story, scene, target), media_type="image/png")

    def assembly():
        return app_provider().narrative_assembly_service

    def animation():
        return app_provider().story_animation_service

    def animation_video():
        return app_provider().story_animation_video_service

    @router.get("/stories/{story}/animations")
    def animations(story: str):
        return call(animation().list, story)

    @router.get("/stories/{story}/animation-sources")
    def animation_sources(story: str):
        return call(animation().sources, story)

    @router.post("/stories/{story}/animations")
    def create_animation(story: str, data: dict = Body(...)):
        return call(animation().create, story, data)

    @router.get("/stories/{story}/animations/{animation_id}")
    def get_animation(story: str, animation_id: str):
        return call(animation().read, story, animation_id)

    @router.put("/stories/{story}/animations/{animation_id}")
    def save_animation(story: str, animation_id: str, data: dict = Body(...)):
        return call(animation().save, story, animation_id, data)

    @router.post("/stories/{story}/animations/{animation_id}/timing-mode")
    def animation_timing_mode(story: str, animation_id: str, data: dict = Body(...)):
        return call(animation().set_timing_mode, story, animation_id, data)

    @router.post("/stories/{story}/animations/{animation_id}/sources")
    def bind_animation_source(story: str, animation_id: str, data: dict = Body(...)):
        return call(animation().bind, story, animation_id, data)

    @router.post("/stories/{story}/animations/{animation_id}/shots/{shot_id}/refresh")
    def refresh_animation_source(story: str, animation_id: str, shot_id: str, data: dict = Body(...)):
        return call(animation().refresh, story, animation_id, shot_id, data)

    @router.post("/stories/{story}/animations/{animation_id}/shots/{shot_id}/replace")
    def replace_animation_source(story: str, animation_id: str, shot_id: str, data: dict = Body(...)):
        return call(animation().replace, story, animation_id, shot_id, data)

    @router.get("/stories/{story}/animations/{animation_id}/soundtrack")
    def soundtrack_file(story: str, animation_id: str, asset_id: str | None = None):
        from zet.services.story_animation_audio_service import StoryAnimationAudioService
        result = call(StoryAnimationAudioService(animation()).file, story, animation_id, call(animation().read, story, animation_id, False), asset_id)
        if result is None: raise HTTPException(404, "No soundtrack attached.")
        path, mime = result
        return FileResponse(path, media_type=mime, headers={"Cache-Control": "no-store"})

    @router.post("/stories/{story}/animations/{animation_id}/soundtrack")
    async def upload_soundtrack(story: str, animation_id: str, request: Request, revision: int, filename: str = "soundtrack"):
        from starlette.concurrency import run_in_threadpool
        from zet.services.story_animation_audio_service import StoryAnimationAudioService, MAX_AUDIO_BYTES
        raw = bytearray()
        async for chunk in request.stream():
            raw.extend(chunk)
            if len(raw) > MAX_AUDIO_BYTES: raise HTTPException(413, "Soundtrack exceeds 50 MiB.")
        return await run_in_threadpool(call, StoryAnimationAudioService(animation()).update, story, animation_id, revision, bytes(raw), filename)

    @router.delete("/stories/{story}/animations/{animation_id}/soundtrack")
    def detach_soundtrack(story: str, animation_id: str, revision: int):
        from zet.services.story_animation_audio_service import StoryAnimationAudioService
        return call(StoryAnimationAudioService(animation()).update, story, animation_id, revision)

    @router.post("/stories/{story}/animations/{animation_id}/shots/{shot_id}/preview")
    def animation_scene_preview(story: str, animation_id: str, shot_id: str, data: dict = Body(...)):
        return Response(call(animation().scene_preview, story, animation_id, shot_id, data),
                        media_type="text/html; charset=utf-8")

    @router.get("/stories/{story}/animations/{animation_id}/html")
    def animation_html(story: str, animation_id: str, preview: bool = Query(False)):
        return Response(call(animation().html, story, animation_id), media_type="text/html; charset=utf-8",
                        headers={} if preview else {"Content-Disposition": 'attachment; filename="story-animation.html"'})

    @router.get("/stories/{story}/animations/{animation_id}/video")
    def animation_video_status(story: str, animation_id: str):
        return call(animation_video().status, story, animation_id)

    @router.post("/stories/{story}/animations/{animation_id}/video")
    def animation_video_start(story: str, animation_id: str, data: dict = Body(...)):
        return call(animation_video().start, story, animation_id, data.get("revision"), data.get("expected_token"), data.get("request_id"))

    @router.put("/stories/{story}/animations/{animation_id}/video/schedule")
    def animation_video_schedule(story: str, animation_id: str, data: dict = Body(...)):
        return call(app_provider().story_animation_video_schedule_service.set, story, animation_id,
                    data.get("enabled"), data.get("expected_token"), data.get("enrollment_id"))

    @router.post("/stories/{story}/animations/{animation_id}/video/cancel")
    def animation_video_cancel(story: str, animation_id: str, data: dict = Body(...)):
        return call(animation_video().cancel, story, animation_id, data.get("attempt_id"))

    @router.get("/stories/{story}/animations/{animation_id}/video/download")
    def animation_video_download(story: str, animation_id: str, token: str = Query("")):
        state = call(animation_video().status, story, animation_id)
        completed = state.get("completed")
        if not completed or not completed.get("available"):
            raise HTTPException(404, detail="No completed video export is available.")
        if token and token != completed.get("token"):
            raise HTTPException(409, detail="The stored video changed. Refresh before downloading.")
        _, video, _ = animation_video()._paths(story, animation_id)
        return FileResponse(video, media_type="video/mp4", filename=completed.get("filename", "animation.mp4"))

    @router.get(target_path + "/composite")
    def composite(story: str, scene: str, target: str, render_mode: str = Query("draft")):
        return Response(call(assembly().preview, story, scene, target, render_mode), media_type="image/png",
                        )

    @router.get(target_path + "/layers/{layer}/image")
    def layer_image(story: str, scene: str, target: str, layer: str, kind: str = Query("cutout")):
        return Response(call(assembly().layer_image, story, scene, target, layer, kind), media_type="image/png")

    @router.get(target_path + "/candidates/{candidate}/composite")
    def candidate_composite(story: str, scene: str, target: str, candidate: str):
        return FileResponse(call(assembly().candidate_composite, story, scene, target, candidate))

    @router.get(target_path)
    def target_detail(story: str, scene: str, target: str):
        return call(generation().detail, story, scene, target)

    @router.get(target_path + "/progress")
    def target_progress(story: str, scene: str, target: str):
        return call(generation().progress, story, scene, target)

    @router.post(target_path + "/luna-review")
    def target_luna_review(story: str, scene: str, target: str):
        return call(generation().luna_review, story, scene, target)

    @router.patch(target_path)
    def update_target(story: str, scene: str, target: str, data: dict = Body(...)):
        call(author().update_target, story, scene, target, data)
        return call(author().target, story, scene, target)

    @router.delete(target_path)
    def delete_target(story: str, scene: str, target: str, data: dict = Body(default={})):
        call(author().delete, story, scene, target, data.get("confirm_ids", []))
        return {"deleted": True}

    @router.post(target_path + "/jobs")
    def start_job(story: str, scene: str, target: str, data: dict = Body(...)):
        return call(generation().start, story, scene, target, data)

    @router.post(target_path + "/interview-review")
    def apply_interview_review(story: str, scene: str, target: str, data: dict = Body(...)):
        return call(author().apply_interview, story, scene, target, data)

    @router.post(target_path + "/delete-draft-images")
    def delete_draft_images(story: str, scene: str, target: str, data: dict = Body(default={})):
        return call(generation().delete_draft_images, story, scene, target, data)

    @router.post(target_path + "/delete-draft-images/preview")
    def preview_draft_delete(story: str, scene: str, target: str):
        return call(generation().preview_draft_delete, story, scene, target)

    @router.post(target_path + "/delete-non-selected")
    def delete_non_selected(story: str, scene: str, target: str, data: dict = Body(default={})):
        return call(generation().delete_non_selected, story, scene, target, data)

    @router.post(target_path + "/delete-non-selected/preview")
    def preview_delete_non_selected(story: str, scene: str, target: str):
        return call(generation().preview_delete_non_selected, story, scene, target)

    @router.post(target_path + "/candidates/{candidate}")
    def candidate_action(story: str, scene: str, target: str, candidate: str, data: dict = Body(...)):
        return call(generation().candidate_action, story, scene, target, candidate, data)

    @router.post(target_path + "/candidates/{candidate}/inventory")
    def publish_candidate(story: str, scene: str, target: str, candidate: str, data: dict = Body(...)):
        return call(author().save_subscene_image_to_inventory, story, scene, target, candidate, data)

    @router.get(target_path + "/candidates/{candidate}/image")
    def candidate_image(story: str, scene: str, target: str, candidate: str, download: bool = Query(False)):
        path = call(generation().image, story, scene, target, candidate)
        return FileResponse(path, filename=path.name if download else None)

    @router.get(target_path + "/candidates/{candidate}/inputs/{index}")
    def candidate_input(story: str, scene: str, target: str, candidate: str, index: int):
        return captured_image_response(call(generation().candidate_input, story, scene, target, candidate, index))

    @router.get(target_path + "/scene-text")
    def text_state(story: str, scene: str, target: str, candidate: str = ""):
        return call(app_provider().narrative_scene_text_service.state, story, scene, target, candidate or None)

    @router.post(target_path + "/scene-text/{operation}")
    def text_action(story: str, scene: str, target: str, operation: str, data: dict = Body(...), candidate: str = ""):
        service = app_provider().narrative_scene_text_service
        if operation == "save": return call(service.save, story, scene, target, data, candidate or None)
        if operation == "preview": return call(service.preview, story, scene, target, data, candidate or None)
        if operation == "shrink": return call(service.shrink, story, scene, target, data, candidate or None)
        if operation == "confirm" and candidate: return call(service.confirm, story, scene, target, candidate, data)
        raise HTTPException(400, detail="Unknown scene text action.")

    @router.get(target_path + "/candidates/{candidate}/finished-image")
    def finished_image(story: str, scene: str, target: str, candidate: str, request: Request,
                       preview: str = Query("")):
        from zet.services.narrative_scene_text_service import finished_path
        path = call(finished_path, author().repository, story, scene, target, candidate)
        if preview:
            return preview_response(path, app_provider().config, preview, request)
        return FileResponse(path)

    return router
