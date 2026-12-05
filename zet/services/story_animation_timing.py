"""Lyric anchors resolved into the existing duration timeline."""
import copy


SYNC_AUDIO_TAIL_MS = 500


def sync_enabled(spec):
    return spec.get("timing", {}).get("mode") == "transition_sync"


def phrase_marks(spec):
    marks = []
    for verse in spec.get("lyrics", {}).get("verses", []):
        marks.extend({**line, "anchor_field": "lyric_line_id"}
                     for line in verse["lines"] if type(line["start_ms"]) is int)
        if type(verse["end_ms"]) is int:
            marks.append({"id": verse["lines"][-1]["id"], "start_ms": verse["end_ms"],
                          "anchor_field": "lyric_end_line_id"})
    return marks


def overlap(tr):
    return tr["duration_ms"] if tr["type"] != "cut" else 0


def minimum_duration(spec, i):
    n = len(spec["shots"])
    before = overlap(spec["transitions"][i]) if i else 0
    after = overlap(spec["transitions"][i+1]) if i < n-1 else 0
    return max(1, before + after)


def retime(shot, duration):
    old = shot["duration_ms"]
    for keys in [shot.get("camera", []), *shot.get("text", {}).values()]:
        result = []
        for key in keys:
            key = {**key, "time_ms": min(duration, round(key["time_ms"] * duration / old))}
            if result and result[-1]["time_ms"] == key["time_ms"]:
                result[-1] = key
            else:
                result.append(key)
        keys[:] = result
    shot["duration_ms"] = duration


def fallback(spec):
    result = copy.deepcopy(spec)
    for i, shot in enumerate(result["shots"]):
        retime(shot, max(shot["duration_ms"], minimum_duration(result, i)))
    return result


def total_duration(spec):
    tr = spec["transitions"]
    return sum(s["duration_ms"] for s in spec["shots"]) + sum(
        t["duration_ms"] if i in (0, len(tr)-1) or t["type"] == "cut" else -t["duration_ms"]
        for i, t in enumerate(tr))


def materialize(spec):
    result = copy.deepcopy(spec)
    if not sync_enabled(result):
        return result, []
    marks = {(line["anchor_field"], line["id"]): line["start_ms"] for line in phrase_marks(result)}
    errors, events, used = [], [], set()
    previous = -1
    for i, tr in enumerate(result["transitions"][1:-1], 1):
        field = "lyric_end_line_id" if "lyric_end_line_id" in tr else "lyric_line_id"
        key = (field, tr.get(field))
        time = marks.get(key)
        message = None
        if time is None: message = "Choose a marked lyric marker."
        elif key in used: message = "This marker is already used by another transition."
        elif time <= previous: message = "Choose a marker after the preceding transition."
        if message: errors.append({"boundary": i, "message": message})
        used.add(key)
        if time is not None: previous = time
        events.append(time)
    if errors: return result, errors
    starts = [result["transitions"][0]["duration_ms"]] if result["shots"] else []
    for i, time in enumerate(events, 1):
        starts.append(time - overlap(result["transitions"][i]))
    for i, shot in enumerate(result["shots"]):
        end = (events[i] - (result["transitions"][i+1]["duration_ms"]
                           if result["transitions"][i+1]["type"] == "cut" else 0)
               if i < len(events) else result["timing"]["end_ms"] - result["transitions"][-1]["duration_ms"])
        duration = end - starts[i]
        if duration < minimum_duration(result, i):
            errors.append({"boundary": min(i+1, max(1, len(events))),
                           "message": "Not enough time for this scene and its transitions within the animation endpoint."})
        else: retime(shot, duration)
    return result, errors


def convert(spec, mode):
    result = copy.deepcopy(spec)
    if mode not in ("duration", "transition_sync"): raise ValueError("Unsupported timing mode.")
    if mode == "duration":
        candidate, errors = materialize(result)
        result = fallback(result) if errors else candidate
        result["timing"] = {"mode": "duration"}
        result["version"] = 5
        for tr in result["transitions"]:
            tr.pop("lyric_line_id", None)
            tr.pop("lyric_end_line_id", None)
        return result
    if sync_enabled(result): return result
    n = len(result["shots"])
    if n < 2: raise ValueError("Add at least two scenes before enabling transition sync.")
    marks = sorted(phrase_marks(result), key=lambda line: line["start_ms"])
    if len(marks) < n-1: raise ValueError(f"Need {n-1} lyric markers for {n} scenes; found {len(marks)}.")
    end = total_duration(result)
    cursor = result["transitions"][0]["duration_ms"]
    targets = []
    for i, shot in enumerate(result["shots"][:-1]):
        tr = result["transitions"][i+1]
        finish = cursor + shot["duration_ms"] + (tr["duration_ms"] if tr["type"] == "cut" else 0)
        targets.append(finish)
        cursor = finish - overlap(tr)
    # Ordered minimum-cost matching with a moving prefix minimum.
    states = []
    for i, target in enumerate(targets):
        tr = result["transitions"][i+1]
        hold = tr["duration_ms"] if tr["type"] == "cut" else 0
        current, best, p = [], None, 0
        for j, line in enumerate(marks):
            time = line["start_ms"]
            if i == 0:
                choice = (0, ()) if time-hold-result["transitions"][0]["duration_ms"] >= minimum_duration(result, 0) else None
            else:
                gap = minimum_duration(result, i) - overlap(result["transitions"][i]) + hold
                while p < j and marks[p]["start_ms"] <= time-gap:
                    if states[p] is not None and (best is None or states[p] < best): best = states[p]
                    p += 1
                choice = best
            if i == n-2 and end-result["transitions"][-1]["duration_ms"]-(time-overlap(tr)) < minimum_duration(result, n-1): choice = None
            current.append((choice[0]+abs(time-target), choice[1]+(j,)) if choice else None)
        states = current
    choices = [s for s in states if s is not None]
    if not choices: raise ValueError("Lyric marks cannot fit the scene transitions within the current animation length.")
    for tr, j in zip(result["transitions"][1:-1], min(choices)[1]):
        tr.pop("lyric_line_id", None)
        tr.pop("lyric_end_line_id", None)
        tr[marks[j]["anchor_field"]] = marks[j]["id"]
    result.update(version=5, timing={"mode": "transition_sync", "end_ms": end})
    result, errors = materialize(result)
    if errors: raise ValueError(errors[0]["message"])
    return result
