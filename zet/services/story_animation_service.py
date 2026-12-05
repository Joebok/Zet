"""Narrative animation authoring, source snapshots and timeline resolution."""
from __future__ import annotations
import base64
import copy
import hashlib
import json
import math
import re
from pathlib import Path
from uuid import uuid4

from PIL import Image, ImageChops

from zet.services.atomic_file_service import write_bytes_atomic, write_json_atomic
from zet.services.scene_text_render_service import render
from zet.services.narrative_scene_text_service import finished_path
from zet.services.scene_text_style_service import effective_style
from zet.models.story_animation import ResolvedAnimation
from zet.services.story_animation_lyrics import validate_lyrics
from zet.services.story_animation_timing import SYNC_AUDIO_TAIL_MS, sync_enabled, materialize, fallback as duration_fallback, convert, total_duration


EASINGS = {"linear", "ease-in-out", "step"}
TRANSITIONS = {"cut", "dissolve", "fade-through-black", "fade-through-white"}


def normalize_durations(spec):
    """Clamp numeric timing values without accepting malformed instruction shapes."""
    result=copy.deepcopy(spec)
    if not isinstance(result, dict) or not isinstance(result.get("shots"), list): return result
    for shot in result["shots"]:
        if not isinstance(shot, dict): continue
        duration=shot.get("duration_ms")
        if isinstance(duration, bool) or not isinstance(duration,(int,float)) or not math.isfinite(duration): continue
        duration=max(1,min(9007199254740991,round(duration)))
        shot["duration_ms"]=duration
        tracks=[shot.get("camera")]
        if isinstance(shot.get("text"),dict): tracks.extend(shot["text"].values())
        for keys in tracks:
            if not isinstance(keys,list): continue
            normalized=[]
            for key in keys:
                if not isinstance(key,dict): normalized.append(key); continue
                t=key.get("time_ms")
                if isinstance(t,bool) or not isinstance(t,(int,float)) or not math.isfinite(t): normalized.append(key); continue
                key["time_ms"]=max(0,min(duration,round(t)))
                if normalized and isinstance(normalized[-1],dict) and normalized[-1].get("time_ms")==key["time_ms"]: normalized[-1]=key
                else: normalized.append(key)
            keys[:]=normalized
    return result


def _finite(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number.")


def validate_spec(spec: dict) -> dict:
    if not isinstance(spec, dict) or spec.get("version") not in (2, 3, 4, 5):
        raise ValueError("Animation specification version 2, 3, 4 or 5 is required.")
    if set(spec) - ({"version", "name", "aspect_ratio", "shots", "transitions"} | ({"audio"} if spec["version"] >= 3 else set()) | ({"lyrics"} if spec["version"] >= 4 else set()) | ({"timing"} if spec["version"] >= 5 else set())):
        raise ValueError("Animation instructions contain unsupported fields.")
    if not isinstance(spec.get("name"), str) or not spec["name"].strip():
        raise ValueError("Animation name is required.")
    if "lyrics" in spec: validate_lyrics(spec["lyrics"])
    if "timing" in spec:
        timing = spec["timing"]
        if not isinstance(timing, dict) or timing.get("mode") not in ("duration", "transition_sync"):
            raise ValueError("Invalid timing mode.")
        expected = {"mode", "end_ms"} if sync_enabled(spec) else {"mode"}
        if set(timing) != expected or (sync_enabled(spec) and (type(timing["end_ms"]) is not int or not 1 <= timing["end_ms"] <= 9007199254740991)):
            raise ValueError("Invalid timing endpoint.")
    audio = spec.get("audio")
    if "audio" in spec:
        if not isinstance(audio, dict) or set(audio) != {"asset_id", "offset_ms", "volume"}:
            raise ValueError("Invalid soundtrack instructions.")
        if not isinstance(audio["asset_id"], str) or not re.fullmatch(r"[0-9a-f]{64}", audio["asset_id"]):
            raise ValueError("Invalid soundtrack asset ID.")
        if type(audio["offset_ms"]) is not int or audio["offset_ms"] != 0:
            raise ValueError("Soundtrack offset must be zero.")
        _finite(audio["volume"], "Soundtrack volume")
        if not 0 <= audio["volume"] <= 1: raise ValueError("Volume must be between zero and one.")
    ratio = spec.get("aspect_ratio", "16:9")
    if not isinstance(ratio, str) or not re.fullmatch(r"\d+(?:\.\d+)?:\d+(?:\.\d+)?", ratio):
        raise ValueError("Aspect ratio must use width:height form.")
    a, b = (float(part) for part in ratio.split(":"))
    if min(a, b) <= 0 or a / b > 8 or b / a > 8:
        raise ValueError("Aspect ratio is outside the supported range.")
    shots = spec.get("shots")
    if not isinstance(shots, list) or len(shots) > 256:
        raise ValueError("Shots must be a list of at most 256 entries.")
    transitions = spec.get("transitions")
    if not isinstance(transitions, list) or len(transitions) != (len(shots)+1 if shots else 0):
        raise ValueError("Animation needs one transition at each scene boundary.")
    for index, transition in enumerate(transitions):
        if not isinstance(transition, dict) or (set(transition) - ({"type", "duration_ms"} | ({"lyric_line_id", "lyric_end_line_id"} if spec["version"] >= 5 and 0 < index < len(transitions)-1 else set())) or not {"type", "duration_ms"} <= set(transition)) or transition["type"] not in TRANSITIONS:
            raise ValueError("Unsupported transition.")
        anchors = [transition[key] for key in ("lyric_line_id", "lyric_end_line_id") if key in transition]
        if len(anchors) > 1 or any(not isinstance(anchor, str) or len(anchor) > 100 for anchor in anchors):
            raise ValueError("Invalid lyric anchor.")
        duration = transition["duration_ms"]
        if isinstance(duration, bool) or not isinstance(duration, int) or duration < 0:
            raise ValueError("Transition duration must be a nonnegative integer.")
        if transition["type"] != "cut" and duration < 1:
            raise ValueError("Dissolves and fades need a positive duration.")
        if index in (0, len(transitions)-1) and transition["type"] == "dissolve":
            raise ValueError("Opening and closing transitions cannot dissolve.")
    ids = set()
    for shot in shots:
        if not isinstance(shot, dict) or not isinstance(shot.get("id"), str) or not shot["id"] or shot["id"] in ids:
            raise ValueError("Every shot needs a unique ID.")
        if set(shot) - {"id", "source_id", "duration_ms", "camera", "camera_mode", "text"}:
            raise ValueError("Shot contains unsupported instruction fields.")
        if shot.get("camera_mode", "center") not in {"center", "target"}:
            raise ValueError("Unsupported camera mode.")
        ids.add(shot["id"])
        if not isinstance(shot.get("source_id"), str) or not shot["source_id"]:
            raise ValueError("Every shot needs a pinned source ID.")
        duration = shot.get("duration_ms")
        if isinstance(duration, bool) or not isinstance(duration, int) or duration < 1:
            raise ValueError("Shot duration must be a positive integer in milliseconds.")
        for track, default_easing in (("camera", "linear"),):
            keys = shot.get(track, [])
            if not isinstance(keys, list): raise ValueError("Camera keyframes must be a list.")
            previous = -1
            for key in keys:
                if not isinstance(key, dict): raise ValueError("Invalid camera keyframe.")
                t = key.get("time_ms")
                if isinstance(t, bool) or not isinstance(t, int) or t < 0 or t > duration or t <= previous: raise ValueError("Camera keyframe times must increase within the shot.")
                previous = t
                for field in ("x", "y", "zoom"): _finite(key.get(field), f"Camera {field}")
                if not (0 <= key["x"] <= 1 and 0 <= key["y"] <= 1 and key["zoom"] >= 1): raise ValueError("Camera center must be normalized and zoom must be at least 1.")
                if key.get("easing", default_easing) not in EASINGS - {"step"}: raise ValueError("Unsupported camera easing.")
        text_tracks = shot.get("text", {})
        if not isinstance(text_tracks, dict): raise ValueError("Text tracks must be keyed by entry ID.")
        for keys in text_tracks.values():
            if not isinstance(keys, list): raise ValueError("Text keyframes must be a list.")
            previous = -1
            for key in keys:
                t = key.get("time_ms"); opacity = key.get("opacity")
                if isinstance(t, bool) or not isinstance(t, int) or t < 0 or t > duration or t <= previous: raise ValueError("Text keyframe times must increase within the shot.")
                previous = t; _finite(opacity, "Text opacity")
                if not 0 <= opacity <= 1 or key.get("easing", "linear") not in EASINGS: raise ValueError("Text opacity/easing is invalid.")
    for index, shot in enumerate([] if sync_enabled(spec) else shots[:-1]):
        tr = transitions[index+1]
        overlap = tr["duration_ms"] if tr["type"] != "cut" else 0
        if overlap > shot["duration_ms"] or overlap > shots[index+1]["duration_ms"]:
            raise ValueError("Transition overlap cannot exceed either adjoining shot.")
    for index in ([] if sync_enabled(spec) else range(1, len(shots)-1)):
        before, after = transitions[index], transitions[index+1]
        if (before["duration_ms"] if before["type"] != "cut" else 0) + (after["duration_ms"] if after["type"] != "cut" else 0) > shots[index]["duration_ms"]:
            raise ValueError("Transitions cannot overlap three shots at once.")
    return spec


def _state(keys, t, fields, defaults):
    if not keys: return defaults
    if t <= keys[0]["time_ms"]: return {k: keys[0][k] for k in fields}
    if t >= keys[-1]["time_ms"]: return {k: keys[-1][k] for k in fields}
    for left, right in zip(keys, keys[1:]):
        if left["time_ms"] <= t <= right["time_ms"]:
            u=(t-left["time_ms"])/(right["time_ms"]-left["time_ms"])
            easing=left.get("easing", "linear")
            if easing == "ease-in-out": u=u*u*(3-2*u)
            if easing == "step": u=0
            return {k: left[k]+(right[k]-left[k])*u for k in fields}
    return defaults


def resolve_animation(spec: dict, pinned_assets: dict[str, dict]) -> ResolvedAnimation:
    validate_spec(spec)
    spec, errors = materialize(spec)
    if errors: raise ValueError("Transition sync: " + "; ".join(e["message"] for e in errors))
    transitions=spec["transitions"]; cursor=transitions[0]["duration_ms"] if transitions else 0; resolved=[]
    for index, shot in enumerate(spec["shots"]):
        if shot["source_id"] not in pinned_assets: raise ValueError(f"Pinned source {shot['source_id']} is missing.")
        transition=transitions[index+1]; overlap=transition["duration_ms"] if index < len(spec["shots"])-1 and transition["type"] != "cut" else 0
        resolved.append({**shot, "start_ms":cursor, "end_ms":cursor+shot["duration_ms"], "transition":transition})
        cursor += shot["duration_ms"]-overlap
        if index < len(spec["shots"])-1 and transition["type"] == "cut": cursor += transition["duration_ms"]
    if transitions: cursor += transitions[-1]["duration_ms"]
    return ResolvedAnimation(spec["name"], *(float(x) for x in spec.get("aspect_ratio","16:9").split(":")), cursor, tuple(resolved), pinned_assets, tuple(transitions), spec.get("lyrics"))


class StoryAnimationService:
    def __init__(self, author): self.author=author; self.repository=author.repository
    def folder(self, story, animation):
        self.repository.read(story)
        path=(self.repository.folder(story)/"animations"/animation).resolve()
        if not path.is_relative_to(self.repository.folder(story).resolve()): raise ValueError("Invalid animation ID.")
        return path
    def list(self, story):
        root=self.repository.folder(story)/"animations"
        return [self.read(story,p.name,include_assets=False) for p in sorted(root.iterdir()) if p.is_dir()] if root.is_dir() else []
    def create(self, story, data):
        name=str(data.get("name") or "Animation").strip()
        if not name: raise ValueError("Animation name is required.")
        animation=uuid4().hex; folder=self.folder(story,animation); folder.mkdir(parents=True)
        spec={"version":2,"name":name,"aspect_ratio":data.get("aspect_ratio","16:9"),"shots":[],"transitions":[]}
        validate_spec(spec); write_json_atomic(folder/"spec.json",{"revision":0,"spec":spec,"assets":{},"interviews":[]})
        return self.read(story,animation)
    def read(self, story, animation, include_assets=True):
        folder=self.folder(story,animation); data=json.loads((folder/"spec.json").read_text(encoding="utf-8"))
        if include_assets:
            fallback=effective_style(self.repository.library_root,self.repository.read(story))
            def presentation_style(value):
                if value.get("text_style"): return value["text_style"]
                try:
                    scene, target, candidate = value["source_id"].split(":")
                    final=self.repository.read(story,scene,target)["candidates"][candidate]["scene_text_final"]
                    if final.get("entries") != value.get("text_entries"): return fallback
                    style=final["style"]
                    for entry in final["entries"]:
                        layer, errors=render((value["width"],value["height"]),[entry],final["placements"],style)
                        with Image.open(folder/value["text_layers"][entry["id"]]) as pinned:
                            difference=ImageChops.difference(layer.convert("RGBA"),pinned.convert("RGBA"))
                            if errors or any(channel.getbbox() for channel in difference.split()): return fallback
                    return style
                except (KeyError, ValueError, OSError): return fallback
            data["assets"]={key:{**value,"text_style":presentation_style(value),"artwork_data_url":self._url(folder/value["artwork"]),"text_data_urls":{k:self._url(folder/v) for k,v in value.get("text_layers",{}).items()}} for key,value in data["assets"].items()}
        effective, errors = materialize(data["spec"])
        return {**data, "id": animation, "timing_errors": errors,
                "duration_ms": total_duration(duration_fallback(data["spec"]) if errors else effective)}
    @staticmethod
    def _url(path):
        raw=Path(path).read_bytes(); return "data:image/png;base64,"+base64.b64encode(raw).decode()
    def set_timing_mode(self, story, animation, data):
        spec = normalize_durations(data.get("spec"))
        validate_spec(spec)
        return self.save(story, animation, {**data, "spec": convert(spec, data.get("mode"))})

    def save(self, story, animation, data):
        with self.repository.lock():
            folder=self.folder(story,animation); current=json.loads((folder/"spec.json").read_text(encoding="utf-8"))
            if data.get("revision")!=current["revision"]: raise ValueError("Animation changed; reload before saving.")
            spec=normalize_durations(data.get("spec")); validate_spec(spec)
            if any(shot["source_id"] not in current["assets"] for shot in spec["shots"]): raise ValueError("A shot references a source not pinned to this animation.")
            if spec.get("audio", {}).get("asset_id") and spec["audio"]["asset_id"] not in current.get("audio_assets", {}):
                raise ValueError("Soundtrack is not pinned to this animation.")
            effective, errors = materialize(spec)
            if errors and not sync_enabled(current["spec"]):
                raise ValueError("Cannot enable transition sync: " + errors[0]["message"])
            spec = duration_fallback(spec) if errors else effective
            current.update(spec=spec,revision=current["revision"]+1)
            write_json_atomic(folder/"spec.json",current); return self.read(story,animation)
    def html(self, story, animation):
        return self._compiled_html(story, animation)

    def scene_preview(self, story, animation, shot_id, data):
        """Compile a draft shot against its pinned snapshot without saving."""
        from zet.services.story_animation_html_compiler import compile_html
        with self.repository.lock():
            doc = self.read(story, animation, include_assets=False)
            if data.get("revision") != doc["revision"]:
                raise ValueError("Animation changed; reload before previewing.")
            saved = next((s for s in doc["spec"]["shots"] if s["id"] == shot_id), None)
            shot = data.get("shot")
            endpoints = data.get("mode") == "endpoints"
            if not isinstance(shot, dict) or shot.get("id") != shot_id or shot.get("source_id") not in doc["assets"] or (saved is not None and shot.get("source_id") != saved["source_id"]) or (saved is None and not endpoints):
                raise ValueError("Scene does not belong to this animation's pinned source.")
            spec = normalize_durations({"version": 2, "name": doc["spec"]["name"],
                "aspect_ratio": doc["spec"].get("aspect_ratio", "16:9"), "shots": [shot],
                "transitions": [{"type": "cut", "duration_ms": 0}, {"type": "cut", "duration_ms": 0}]})
            validate_spec(spec)
            source = shot["source_id"]
            asset = doc["assets"][source]
            folder = self.folder(story, animation)
            pinned = {**asset, "artwork_data_url": self._url(folder / asset["artwork"]),
                "text_data_urls": {} if endpoints else {key: self._url(folder / value) for key, value in asset.get("text_layers", {}).items()}}
            return compile_html(resolve_animation(spec, {source: pinned}), scene_preview=not endpoints, endpoint_preview=endpoints)

    def _compiled_html(self, story, animation, video_export=False):
        from zet.services.story_animation_audio_service import StoryAnimationAudioService
        from zet.services.story_animation_html_compiler import compile_html
        with self.repository.lock():
            doc = self.read(story, animation)
            if doc["spec"].get("lyrics", {}).get("enabled"):
                validate_lyrics(doc["spec"]["lyrics"], complete=True)
            resolved = resolve_animation(doc["spec"], doc["assets"])
            audio_url = StoryAnimationAudioService(self).data_url(story, animation, doc)
        return compile_html(resolved, audio_url, doc["spec"].get("audio", {}).get("volume", 1), video_export=video_export,
                            audio_tail_ms=SYNC_AUDIO_TAIL_MS if sync_enabled(doc["spec"]) and audio_url else 0)

    def video_html(self, story, animation):
        return self._compiled_html(story, animation, video_export=True)

    def sources(self, story):
        result=[]
        for scene_id in self.repository.read(story)["scene_ids"]:
            scene=self.repository.read(story,scene_id)
            for target_id in scene["target_ids"]:
                target=self.repository.read(story,scene_id,target_id)
                if target["kind"]!="assembly": continue
                for candidate_id,item in target["candidates"].items():
                    if not item.get("locked"): continue
                    try: image=finished_path(self.repository,story,scene_id,target_id,candidate_id)
                    except (FileNotFoundError,KeyError): continue
                    result.append({"id":f"{scene_id}:{target_id}:{candidate_id}","scene_id":scene_id,"target_id":target_id,"candidate_id":candidate_id,"title":scene["title"],"image":str(image),"render_mode":item.get("render_mode","draft"),"lettered":bool(item.get("scene_text_final")),"text_entries":item.get("scene_text_final",{}).get("entries",[])})
        return result
    def _snapshot(self, story, animation, source_id):
        source=next((x for x in self.sources(story) if x["id"]==source_id),None)
        if not source: raise ValueError("Choose an available locked final assembly.")
        folder=self.folder(story,animation); original=self.repository.folder(story,source["scene_id"],source["target_id"])/self.repository.read(story,source["scene_id"],source["target_id"])["candidates"][source["candidate_id"]]["image"]
        target=self.repository.read(story,source["scene_id"],source["target_id"]); candidate=target["candidates"][source["candidate_id"]]
        final=candidate.get("scene_text_final",{})
        identity=json.dumps(final,sort_keys=True,ensure_ascii=False,separators=(",",":"))
        asset_id=hashlib.sha256((source["id"]+hashlib.sha256(original.read_bytes()).hexdigest()+identity).encode()).hexdigest()
        art_name=asset_id+".png"; write_bytes_atomic(folder/art_name,original.read_bytes())
        layers={}; entries=[]
        if final:
            entries=final.get("entries",[]); placements=final.get("placements",{}); style=final.get("style",{})
            with Image.open(original) as img: size=img.size; base=img.convert("RGBA")
            for entry in entries:
                overlay,errors=render(size,[entry],placements,style)
                if errors: raise ValueError("Confirmed text cannot be reconstructed: "+"; ".join(x["message"] for x in errors))
                from io import BytesIO
                output=BytesIO(); overlay.save(output,"PNG")
                filename=asset_id+"-"+entry["id"]+".png"; write_bytes_atomic(folder/filename,output.getvalue()); layers[entry["id"]]=filename; base.alpha_composite(overlay)
            with Image.open(finished_path(self.repository,story,source["scene_id"],source["target_id"],source["candidate_id"])) as expected:
                actual=base.convert("RGBA")
                if expected.size!=actual.size or ImageChops.difference(expected.convert("RGBA"),actual).getbbox(): raise ValueError("Confirmed lettering layers do not reproduce the locked finished image; independent fades are unavailable.")
        asset={"id":asset_id,"source_id":source["id"],"title":source["title"],"render_mode":source.get("render_mode","draft"),"artwork":art_name,"text_layers":layers,"text_entries":entries,"text_style":final.get("style",{}),"width":Image.open(original).width,"height":Image.open(original).height,"sha256":hashlib.sha256(original.read_bytes()).hexdigest(),"lettering_separable":bool(final)}
        return asset
    def bind(self, story, animation, data):
        with self.repository.lock():
            folder=self.folder(story,animation)
            doc=json.loads((folder/"spec.json").read_text(encoding="utf-8"))
            draft = None
            if "spec" in data:
                if data.get("revision") != doc["revision"]:
                    raise ValueError("Animation changed; reload before adding a scene.")
                draft = normalize_durations(data["spec"])
                validate_spec(draft)
                if any(s["source_id"] not in doc["assets"] for s in draft["shots"]):
                    raise ValueError("A shot references a source not pinned to this animation.")
                index = data.get("insert_index")
                if type(index) is not int or not 0 <= index <= len(draft["shots"]):
                    raise ValueError("Choose an existing scene position.")
            asset=self._snapshot(story,animation,data.get("source_id"))
            doc["assets"][asset["id"]]=asset
            doc["revision"]+=1
            write_json_atomic(folder/"spec.json",doc)
            result = {**self.read(story,animation), "bound_asset_id":asset["id"]}
            if draft is not None:
                draft["shots"].insert(index, {"id":str(uuid4()),"source_id":asset["id"],
                    "duration_ms":8000,"camera":[{"time_ms":0,"x":.5,"y":.5,"zoom":1}],"text":{}})
                if len(draft["shots"]) == 1:
                    draft["transitions"] = [{"type":"cut","duration_ms":0},{"type":"cut","duration_ms":0}]
                else:
                    draft["transitions"].insert(index,{"type":"cut","duration_ms":0})
                _, errors = materialize(draft)
                result.update(spec=draft,timing_errors=errors)
            return result
    def refresh(self, story, animation, shot_id, data):
        folder=self.folder(story,animation)
        spec=normalize_durations(data.get("spec")); validate_spec(spec)
        with self.repository.lock():
            current=json.loads((folder/"spec.json").read_text(encoding="utf-8"))
            if data.get("revision") != current["revision"]: raise ValueError("Animation changed; reload before saving.")
            if any(s["source_id"] not in current["assets"] for s in spec["shots"]): raise ValueError("A shot references a source not pinned to this animation.")
            shot=next((s for s in spec["shots"] if s["id"]==shot_id),None)
            if shot is None: raise ValueError("Scene not found in animation.")
            if spec.get("audio", {}).get("asset_id") and spec["audio"]["asset_id"] not in current.get("audio_assets", {}):
                raise ValueError("Soundtrack is not pinned to this animation.")
            old=current["assets"][shot["source_id"]]
            scene_id,target_id,_=old["source_id"].split(":")
            target=self.repository.read(story,scene_id,target_id)
            choice=next((cid for cid in target["slots"] if cid and target["candidates"][cid].get("locked")),None)
            if not choice: raise ValueError("No locked image is available for this scene assembly.")
            asset=self._snapshot(story,animation,f"{scene_id}:{target_id}:{choice}")
            old_entries=old.get("text_entries",[]); new_entries=asset.get("text_entries",[]); tracks=shot.get("text",{}); matched={}; used=set()
            for entry in new_entries:
                if entry["id"] in tracks: matched[entry["id"]]=tracks[entry["id"]]; used.add(entry["id"])
            for entry in new_entries:
                if entry["id"] in matched: continue
                options=[e for e in old_entries if e["id"] not in used and e.get("text")==entry.get("text") and e["id"] in tracks]
                if len(options)==1 and sum(e.get("text")==entry.get("text") for e in new_entries)==1:
                    matched[entry["id"]]=tracks[options[0]["id"]]; used.add(options[0]["id"])
            shot["source_id"]=asset["id"]; shot["text"]=matched
            current["assets"][asset["id"]]=asset; current.update(spec=spec,revision=current["revision"]+1)
            write_json_atomic(folder/"spec.json",current)
        return self.read(story,animation)

    def replace(self, story, animation, shot_id, data):
        source_id=data.get("source_id")
        if not isinstance(source_id,str) or not source_id: raise ValueError("Choose an available locked scene.")
        asset=self._snapshot(story,animation,source_id)
        folder=self.folder(story,animation); spec=normalize_durations(data.get("spec")); validate_spec(spec)
        with self.repository.lock():
            current=json.loads((folder/"spec.json").read_text(encoding="utf-8"))
            if data.get("revision")!=current["revision"]: raise ValueError("Animation changed; reload before saving.")
            if any(s["source_id"] not in current["assets"] for s in spec["shots"]): raise ValueError("A shot references a source not pinned to this animation.")
            if spec.get("audio",{}).get("asset_id") and spec["audio"]["asset_id"] not in current.get("audio_assets",{}): raise ValueError("Soundtrack is not pinned to this animation.")
            shot=next((s for s in spec["shots"] if s.get("id")==shot_id),None)
            if shot is None: raise ValueError("Scene not found in animation.")
            duration=shot["duration_ms"]
            end=duration-min(300,duration//2)
            fade_in=min(300,max(0,end)); fade_out=min(300,duration-end)
            points=[[0,0],[0,0],[fade_in,1],[end,1]]
            if fade_out>0: points.append([end+fade_out,0])
            defaults=[]
            for time_ms,opacity in points:
                key={"time_ms":time_ms,"opacity":opacity}
                if defaults and defaults[-1]["time_ms"]==time_ms: defaults[-1]=key
                else: defaults.append(key)
            shot.update(source_id=asset["id"],camera_mode="center",camera=[{"time_ms":0,"x":.5,"y":.5,"zoom":1}],text={entry["id"]:[dict(key) for key in defaults] for entry in asset.get("text_entries",[])})
            current["assets"][asset["id"]]=asset
            current.update(spec=spec,revision=current["revision"]+1)
            write_json_atomic(folder/"spec.json",current)
        return self.read(story,animation)
