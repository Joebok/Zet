"""Background MP4 export with one safely replaceable file per animation."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import threading
import time
import uuid
from pathlib import Path

from zet.services.atomic_file_service import replace_with_retry, write_json_atomic
from zet.services.story_animation_video_runtime import AnimationVideoRuntime
from zet.services.story_animation_timing import SYNC_AUDIO_TAIL_MS, sync_enabled
from zet.services.workflow_storage import file_lock


class StoryAnimationVideoService:
    _admission = threading.RLock()
    _active = None

    WIDTH = 1920
    HEIGHT = 1080
    FPS = 30

    def __init__(self, animation):
        self.animation = animation
        self._guard = threading.Lock()
        self._threads = {}
        self._cancel = {}
        self._workers = {}

    def _paths(self, story, animation_id):
        folder = self.animation.folder(story, animation_id)
        return folder, folder / "video.mp4", folder / "video-export.json"

    def status(self, story, animation_id):
        folder, video, state_path = self._paths(story, animation_id)
        state = json.loads(state_path.read_text(encoding="utf-8")) if state_path.exists() else {"version": 1, "attempt": None, "completed": None}
        journal_path = folder / "video-export-publication.json"
        if journal_path.is_file() and video.is_file():
            try:
                journal = json.loads(journal_path.read_text(encoding="utf-8"))
                ffprobe = shutil.which("ffprobe.exe" if os.name == "nt" else "ffprobe")
                if ffprobe:
                    probe = subprocess.run([ffprobe, "-v", "error", "-show_entries", "format_tags=comment", "-of", "json", str(video)], capture_output=True, text=True, timeout=15, check=True)
                    tag = json.loads(probe.stdout).get("format", {}).get("tags", {}).get("comment")
                    if tag == f"zet-export-{journal['attempt_id']}":
                        state["completed"] = {key: journal[key] for key in ("token", "filename", "size", "revision")}
                        state["completed"]["available"] = True
                        if state.get("attempt", {}).get("id") == journal["attempt_id"]:
                            state["attempt"].update(status="complete", progress=100, frame=state["attempt"]["total_frames"])
                        write_json_atomic(state_path, state)
                        journal_path.unlink(missing_ok=True)
            except (OSError, ValueError, KeyError, subprocess.SubprocessError):
                pass
        attempt = state.get("attempt") or {}
        with self._guard:
            worker = self._threads.get(attempt.get("id"))
        if attempt.get("status") in {"preparing", "rendering", "finalizing", "cancelling"} and (worker is None or (not worker.is_alive() and attempt.get("status") != "complete")):
            self._update(story, animation_id, attempt["id"], "interrupted", error="Export stopped before it finished. Start a new export.")
            state = json.loads(state_path.read_text(encoding="utf-8"))
        if video.is_file() and state.get("completed"):
            state["completed"]["available"] = True
            title = self.animation.repository.read(story).get("title", "")
            name = re.sub(r'[<>:"/\\|?*\x00-\x1f\x7f]', "_", title).strip(" .")[:180].rstrip(" .") or "story-animation"
            if name.split(".")[0].upper() in {"CON", "PRN", "AUX", "NUL", *(f"{prefix}{n}" for prefix in ("COM", "LPT") for n in range(1, 10))}:
                name = "_" + name
            state["completed"]["filename"] = name + ".mp4"
        else:
            state["completed"] = None
        if hasattr(self, "schedules"):
            state["schedule"] = self.schedules.status(story, animation_id)
        return state

    def start(self, story, animation_id, revision, expected_token=None, request_id=None):
        cls = type(self)
        with cls._admission:
            identity = (self, story, animation_id, request_id)
            if cls._active is not None:
                if request_id and cls._active == identity:
                    return self.status(story, animation_id)["attempt"]
                raise ValueError("An MP4 export is already active. Wait for it or cancel it first.")
            cls._active = identity
            try:
                result = self._start(story, animation_id, revision, expected_token, request_id)
            except Exception:
                cls._active = None
                raise
            schedules = getattr(self, "schedules", None)
            if schedules:
                try:
                    schedules.consume(story, animation_id)
                except OSError:
                    # Admission is durable. A scheduled request is reconciled by its ID.
                    import logging
                    logging.getLogger(__name__).exception("Unable to consume admitted video schedule")
            return result

    def _start(self, story, animation_id, revision, expected_token=None, request_id=None):
        tools = AnimationVideoRuntime().check()
        folder, video, state_path = self._paths(story, animation_id)
        if type(revision) is not int: raise ValueError("Save the animation before exporting.")
        request_id = request_id or uuid.uuid4().hex
        if not isinstance(request_id, str) or len(request_id) > 100: raise ValueError("Invalid export request ID.")
        with file_lock(folder / "video-export.lock"), self.animation.repository.lock():
            state = json.loads(state_path.read_text(encoding="utf-8")) if state_path.exists() else {"version": 1, "attempt": None, "completed": None}
            current = state.get("completed") or {}
            if current.get("token") != expected_token: raise ValueError("The stored video changed. Reload before confirming replacement.")
            if state.get("attempt") and state["attempt"].get("status") in {"preparing", "rendering", "finalizing", "cancelling"}:
                if state["attempt"].get("request_id") == request_id: return state["attempt"]
                raise ValueError("A video export is already running for this animation.")
            doc = self.animation.read(story, animation_id)
            if doc["revision"] != revision: raise ValueError("Animation changed; save and reload before exporting.")
            if not doc["spec"].get("shots"): raise ValueError("Add at least one scene before exporting.")
            attempt_id = uuid.uuid4().hex
            work = folder / "video-export-work" / attempt_id
            work.mkdir(parents=True, exist_ok=False)
            try:
                html_path = work / "player.html"
                html_path.write_bytes(self.animation._compiled_html(story, animation_id, video_export=True))
                audio_path = None
                audio = doc["spec"].get("audio")
                if audio:
                    from zet.services.story_animation_audio_service import StoryAnimationAudioService
                    source, _ = StoryAnimationAudioService(self.animation).file(story, animation_id, doc)
                    audio_path = work / ("soundtrack" + source.suffix)
                    shutil.copyfile(source, audio_path)
                payload = {"htmlPath": str(html_path),
                           "volume": audio.get("volume", 1) if audio else 1,
                           "audioPath": str(audio_path) if audio_path else None,
                           "attemptId": attempt_id}
                (work / "input.json").write_text(json.dumps(payload), encoding="utf-8")
            except Exception:
                shutil.rmtree(work, ignore_errors=True)
                raise
            # The worker reconciles this estimate after decoding soundtrack metadata.
            duration_ms = doc["duration_ms"] + (SYNC_AUDIO_TAIL_MS if audio and sync_enabled(doc["spec"]) else 0)
            attempt = {"id": attempt_id, "request_id": request_id, "status": "preparing", "frame": 0, "total_frames": (duration_ms * self.FPS + 999) // 1000,
                       "revision": revision, "error": None}
            state.update(attempt=attempt, version=1)
            write_json_atomic(state_path, state)
        cancel = threading.Event()
        worker = threading.Thread(target=self._run, args=(tools, story, animation_id, attempt, current.get("token"), cancel), name=f"zet-animation-video-{attempt_id[:8]}", daemon=True)
        with self._guard:
            self._threads[attempt_id] = worker
            self._cancel[attempt_id] = cancel
        worker.start()
        return attempt

    def cancel(self, story, animation_id, attempt_id):
        state = self.status(story, animation_id)
        attempt = state.get("attempt")
        if not attempt or attempt.get("id") != attempt_id: raise ValueError("This video export is no longer active.")
        event = self._cancel.get(attempt_id)
        if event: event.set()
        child = self._workers.get(attempt_id)
        if child and child.poll() is None:
            if os.name == "nt":
                subprocess.run(["taskkill", "/PID", str(child.pid), "/T", "/F"], capture_output=True, timeout=10)
            else:
                child.terminate()
        return {**attempt, "status": "cancelling"}

    def _run(self, tools, story, animation_id, attempt, expected_token, cancel):
        folder, video, state_path = self._paths(story, animation_id)
        work = folder / "video-export-work" / attempt["id"]
        work.mkdir(parents=True, exist_ok=True)
        output = work / "output.mp4"
        try:
            input_path = work / "input.json"
            self._update(story, animation_id, attempt["id"], "rendering")
            child = subprocess.Popen([tools["node"], str(tools["worker"]), str(input_path), str(output), tools["ffmpeg"], tools["ffprobe"]],
                                     cwd=str(tools["project_root"]), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0))
            self._workers[attempt["id"]] = child
            errors = []
            def drain_errors():
                for chunk in iter(lambda: child.stderr.read(4096), ""):
                    errors.append(chunk)
                    if len(errors) > 8:
                        del errors[0]
            reader = threading.Thread(target=drain_errors, daemon=True)
            reader.start()
            for line in child.stdout:
                try:
                    progress = json.loads(line)
                    self._update(story, animation_id, attempt["id"], "rendering",
                                 progress.get("frame", progress.get("frames", 0)),
                                 total_frames=progress.get("total", progress.get("frames")),
                                 phase=progress.get("phase"),
                                 timings={key: progress[key] for key in ("capture_seconds", "drain_seconds") if key in progress})
                except (ValueError, TypeError): pass
                if cancel.is_set(): child.terminate(); break
            code = child.wait()
            reader.join()
            error = "".join(errors)
            if cancel.is_set(): raise InterruptedError("Export cancelled.")
            if code: raise RuntimeError(error[-2000:] or "Video encoding failed.")
            validation_started = time.monotonic()
            self._update(story, animation_id, attempt["id"], "rendering", phase="validation")
            subprocess.run([tools["ffmpeg"], "-v", "error", "-i", str(output), "-f", "null", "-"], capture_output=True, text=True, check=True)
            probe = subprocess.run([tools["ffprobe"], "-v", "error", "-show_entries", "format_tags=comment:stream=codec_name,width,height,r_frame_rate", "-of", "json", str(output)], capture_output=True, text=True, check=True)
            stream = json.loads(probe.stdout)["streams"][0]
            metadata = json.loads(probe.stdout)
            if (stream.get("codec_name"), stream.get("width"), stream.get("height"), stream.get("r_frame_rate")) != ("h264", 1920, 1080, "30/1"):
                raise RuntimeError("Encoded video does not match the 1920 by 1080, 30 fps preset.")
            if metadata.get("format", {}).get("tags", {}).get("comment") != f"zet-export-{attempt['id']}":
                raise RuntimeError("Encoded video is missing its export identity.")
            self._update(story, animation_id, attempt["id"], "rendering", timings={"validation_seconds": time.monotonic() - validation_started})
            token = attempt["id"]
            with file_lock(folder / "video-export.lock"):
                state = json.loads(state_path.read_text(encoding="utf-8"))
                if cancel.is_set() or state.get("attempt", {}).get("id") != attempt["id"] or (state.get("completed") or {}).get("token") != expected_token:
                    raise InterruptedError("Export no longer owns the publication slot.")
                self._update(story, animation_id, attempt["id"], "finalizing")
                write_json_atomic(folder / "video-export-publication.json", {"attempt_id": attempt["id"], "token": token, "filename": f"{animation_id}.mp4", "size": output.stat().st_size, "revision": attempt["revision"]})
                replace_with_retry(output, video)
                state = json.loads(state_path.read_text(encoding="utf-8"))
                state["completed"] = {"token": token, "filename": f"{animation_id}.mp4", "size": video.stat().st_size, "available": True, "revision": attempt["revision"]}
                state["attempt"].update(status="complete", progress=100, frame=state["attempt"]["total_frames"])
                write_json_atomic(state_path, state)
                (folder / "video-export-publication.json").unlink(missing_ok=True)
        except InterruptedError:
            self._update(story, animation_id, attempt["id"], "cancelled")
        except Exception as exc:
            self._update(story, animation_id, attempt["id"], "failed", error=str(exc)[:1000])
        finally:
            with type(self)._admission:
                type(self)._active = None
            self._workers.pop(attempt["id"], None)
            shutil.rmtree(work, ignore_errors=True)
            with self._guard:
                self._threads.pop(attempt["id"], None)
                self._cancel.pop(attempt["id"], None)

    def _update(self, story, animation_id, attempt_id, status, frame=None, total_frames=None, error=None, phase=None, timings=None):
        folder, _, state_path = self._paths(story, animation_id)
        with file_lock(folder / "video-export.lock"):
            if not state_path.exists(): return
            state = json.loads(state_path.read_text(encoding="utf-8"))
            attempt = state.get("attempt")
            if not attempt or attempt.get("id") != attempt_id: return
            attempt["status"] = status
            if frame is not None: attempt["frame"] = frame
            if total_frames is not None: attempt["total_frames"] = total_frames
            if timings: attempt.setdefault("timings", {}).update(timings)
            if phase: attempt["phase"] = phase
            if error: attempt["error"] = error
            write_json_atomic(state_path, state)
