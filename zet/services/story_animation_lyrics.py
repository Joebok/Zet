"""Validation of the animation's independent lyric timing track."""
import re


def validate_lyrics(track, complete=False):
    if not isinstance(track, dict) or set(track) != {"enabled", "audio_asset_id", "verses"}:
        raise ValueError("Invalid lyric track.")
    if type(track["enabled"]) is not bool or not isinstance(track["audio_asset_id"], str) or not re.fullmatch(r"[0-9a-f]{64}", track["audio_asset_id"]):
        raise ValueError("Invalid lyric soundtrack identity.")
    verses = track["verses"]
    if not isinstance(verses, list) or len(verses) > 256:
        raise ValueError("Lyrics support up to 256 verses.")
    previous = -1
    ids = set()
    total = 0
    for vi, verse in enumerate(verses):
        if not isinstance(verse, dict) or set(verse) != {"lines", "end_ms"} or not isinstance(verse["lines"], list) or not 1 <= len(verse["lines"]) <= 256:
            raise ValueError(f"Invalid lyric verse {vi+1}.")
        for li, line in enumerate(verse["lines"]):
            label = f"Verse {vi+1}, line {li+1}"
            if not isinstance(line, dict) or set(line) != {"id", "text", "start_ms"}:
                raise ValueError(f"{label}: invalid line.")
            if not isinstance(line["id"], str) or not 1 <= len(line["id"]) <= 100 or line["id"] in ids:
                raise ValueError(f"{label}: invalid or duplicate ID.")
            ids.add(line["id"])
            if not isinstance(line["text"], str) or not line["text"].strip() or len(line["text"]) > 2000:
                raise ValueError(f"{label}: supply 1-2000 characters.")
            total += len(line["text"])
            value = line["start_ms"]
            if value is None and not complete:
                continue
            if type(value) is not int or not 0 <= value <= 9007199254740991 or value <= previous:
                raise ValueError(f"{label}: mark a time after the preceding mark.")
            previous = value
        value = verse["end_ms"]
        if value is None and not complete:
            continue
        if type(value) is not int or not 0 <= value <= 9007199254740991 or value <= previous:
            raise ValueError(f"Verse {vi+1}: mark End verse after its last line.")
        previous = value
    if total > 100000 or (complete and not verses):
        raise ValueError("Supply lyrics up to 100,000 characters.")
    return track
