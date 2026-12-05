"""Pinned single-track animation audio, independent of HTTP transport."""
import base64
import hashlib
import io
import json
import re
import wave
from pathlib import Path

from zet.services.atomic_file_service import write_bytes_atomic, write_json_atomic

MAX_AUDIO_BYTES = 50 * 1024 * 1024


def _validate_flac(raw):
    """Bounded native FLAC admission, not full frame decoding (RFC 9639)."""
    offset, first = 4, True
    while True:
        if offset + 4 > len(raw):
            raise ValueError("Truncated FLAC metadata.")
        header = raw[offset]
        kind = header & 0x7f
        size = int.from_bytes(raw[offset + 1:offset + 4], "big")
        offset += 4
        if offset + size > len(raw) or kind == 127:
            raise ValueError("Invalid FLAC metadata block.")
        if first:
            if kind != 0 or size != 34:
                raise ValueError("FLAC must start with a 34-byte STREAMINFO block.")
            info = raw[offset:offset + size]
            minimum, maximum = int.from_bytes(info[:2], "big"), int.from_bytes(info[2:4], "big")
            packed = int.from_bytes(info[10:18], "big")
            rate, depth = packed >> 44, ((packed >> 36) & 31) + 1
            min_frame, max_frame = int.from_bytes(info[4:7], "big"), int.from_bytes(info[7:10], "big")
            if not 16 <= minimum <= maximum or not rate or not 4 <= depth <= 32 or (min_frame and max_frame and min_frame > max_frame):
                raise ValueError("Invalid FLAC STREAMINFO values.")
        elif kind == 0:
            raise ValueError("Duplicate FLAC STREAMINFO block.")
        offset += size
        first = False
        if header & 0x80:
            break
    if len(raw) - offset < 6 or raw[offset] != 0xff or raw[offset + 1] & 0xfe != 0xf8:
        raise ValueError("FLAC contains no audio frame header.")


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
                    raise ValueError("Choose FLAC (recommended), MP3 or PCM WAV up to 50 MiB.")
                if raw[:4] == b"fLaC":
                    _validate_flac(raw)
                    mime, suffix = "audio/flac", ".flac"
                elif raw[:4] == b"RIFF" and raw[8:12] == b"WAVE":
                    try:
                        with wave.open(io.BytesIO(raw)) as audio:
                            if not audio.getnframes(): raise ValueError("Empty WAV file.")
                    except (wave.Error, EOFError) as exc:
                        raise ValueError("Invalid PCM WAV file.") from exc
                    mime, suffix = "audio/wav", ".wav"
                elif raw[:3] == b"ID3" or (len(raw) > 2 and raw[0] == 255 and raw[1] & 0xe0 == 0xe0):
                    mime, suffix = "audio/mpeg", ".mp3"
                else:
                    raise ValueError("Choose FLAC (recommended), MP3 or PCM WAV.")
                asset_id = hashlib.sha256(raw).hexdigest()
                stored = "audio-" + asset_id + suffix
                write_bytes_atomic(folder / stored, raw)
                doc.setdefault("audio_assets", {})[asset_id] = {"file": stored, "mime": mime,
                    "name": Path(filename.replace("\\", "/")).name[:200], "size": len(raw)}
                doc["spec"].update(version=max(3, doc["spec"]["version"]), audio={"asset_id": asset_id, "offset_ms": 0, "volume": 1.0})
            doc["revision"] += 1
            write_json_atomic(folder / "spec.json", doc)
            warning = self._remove_unused(folder, doc)
            result = self.animation.read(story, animation_id)
            if warning:
                result["audio_cleanup_warning"] = warning
            return result

    def _remove_unused(self, folder, doc):
        """Only explicit audio mutations retire animation-owned copies, after commit."""
        active = doc["spec"].get("audio", {}).get("asset_id")
        assets = doc.get("audio_assets", {})
        removed, failed = [], []
        for asset_id, asset in list(assets.items()):
            if asset_id == active:
                continue
            filename = asset.get("file", "")
            path = folder / filename
            if (not re.fullmatch(r"[a-f0-9]{64}", asset_id)
                    or not re.fullmatch(r"audio-" + asset_id + r"\.(flac|mp3|wav)", filename)
                    or path.is_symlink() or path.resolve().parent != folder.resolve()):
                failed.append(asset.get("name") or filename)
                continue
            try:
                path.unlink(missing_ok=True)
            except OSError:
                failed.append(asset.get("name") or filename)
            else:
                removed.append(asset_id)
        for asset_id in removed:
            del assets[asset_id]
        if removed:
            write_json_atomic(folder / "spec.json", doc)
        if failed:
            return "Soundtrack updated, but obsolete audio could not be removed: " + ", ".join(failed) + ". Cleanup will retry on the next upload or removal."
        return None

    def data_url(self, story, animation_id, doc):
        result = self.file(story, animation_id, doc)
        if result is None: return None
        path, mime = result
        return "data:" + mime + ";base64," + base64.b64encode(path.read_bytes()).decode("ascii")

    def file(self, story, animation_id, doc, asset_id=None):
        audio = doc["spec"].get("audio")
        if asset_id is not None and (not audio or asset_id != audio["asset_id"]):
            raise ValueError("Soundtrack changed; reopen the audio editor.")
        if not audio: return None
        asset = doc.get("audio_assets", {}).get(audio["asset_id"])
        if not asset: raise ValueError("Pinned soundtrack is missing.")
        folder = self.animation.folder(story, animation_id)
        path = (folder / asset["file"]).resolve()
        if not path.is_relative_to(folder): raise ValueError("Invalid soundtrack path.")
        return path, asset["mime"]
