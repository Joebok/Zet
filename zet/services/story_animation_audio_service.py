"""Pinned single-track animation audio, independent of HTTP transport."""
import base64
import hashlib
import io
import json
import wave
from pathlib import Path

from zet.services.atomic_file_service import write_bytes_atomic, write_json_atomic

MAX_AUDIO_BYTES = 50 * 1024 * 1024


class StoryAnimationAudioService:
    def __init__(self, animation):
        self.animation = animation

    def update(self, story, animation_id, revision, raw=None, filename=""):
        with self.animation.repository.lock():
            folder = self.animation.folder(story, animation_id)
            doc = json.loads((folder / "spec.json").read_text(encoding="utf-8"))
            if revision != doc["revision"]:
                raise ValueError("Animation changed; reload before saving.")
            if raw is None:
                doc["spec"].pop("audio", None)
            else:
                if not raw or len(raw) > MAX_AUDIO_BYTES:
                    raise ValueError("Choose an MP3 or WAV file up to 50 MiB.")
                if raw[:4] == b"RIFF" and raw[8:12] == b"WAVE":
                    try:
                        with wave.open(io.BytesIO(raw)) as audio:
                            if not audio.getnframes(): raise ValueError("Empty WAV file.")
                    except (wave.Error, EOFError) as exc:
                        raise ValueError("Invalid PCM WAV file.") from exc
                    mime, suffix = "audio/wav", ".wav"
                elif raw[:3] == b"ID3" or (len(raw) > 2 and raw[0] == 255 and raw[1] & 0xe0 == 0xe0):
                    mime, suffix = "audio/mpeg", ".mp3"
                else:
                    raise ValueError("Choose an MP3 or PCM WAV file.")
                asset_id = hashlib.sha256(raw).hexdigest()
                stored = "audio-" + asset_id + suffix
                write_bytes_atomic(folder / stored, raw)
                doc.setdefault("audio_assets", {})[asset_id] = {"file": stored, "mime": mime,
                    "name": Path(filename.replace("\\", "/")).name[:200], "size": len(raw)}
                doc["spec"].update(version=max(3, doc["spec"]["version"]), audio={"asset_id": asset_id, "offset_ms": 0, "volume": 1.0})
            doc["revision"] += 1
            write_json_atomic(folder / "spec.json", doc)
        return self.animation.read(story, animation_id)

    def data_url(self, story, animation_id, doc):
        result = self.file(story, animation_id, doc)
        if result is None: return None
        path, mime = result
        return "data:" + mime + ";base64," + base64.b64encode(path.read_bytes()).decode("ascii")

    def file(self, story, animation_id, doc):
        audio = doc["spec"].get("audio")
        if not audio: return None
        asset = doc.get("audio_assets", {}).get(audio["asset_id"])
        if not asset: raise ValueError("Pinned soundtrack is missing.")
        folder = self.animation.folder(story, animation_id)
        path = (folder / asset["file"]).resolve()
        if not path.is_relative_to(folder): raise ValueError("Invalid soundtrack path.")
        return path, asset["mime"]
