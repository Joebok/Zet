"""Story-local continuity editing and bounded, read-only context projections."""
from copy import deepcopy
import hashlib
import json

class NarrativeContinuityService:
    MAX_PARTICIPANTS = 64
    MAX_FACTS = 512
    MAX_BYTES = 256 * 1024

    def __init__(self, app):
        self.app = app
        self.scene_service = app.narrative_scene_service
        self.repository = self.scene_service.repository

    @staticmethod
    def _digest(value):
        raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
        return hashlib.sha256(raw).hexdigest()

    @staticmethod
    def _continuity(story):
        return deepcopy(story.get("continuity") or {"version": 1, "participants": [], "scenes": {}, "facts": [], "reviews": {}})

    def workspace(self, story_id):
        with self.repository.lock():
            story = self.repository.read(story_id)
            result = {"story_id": story_id, "title": story["title"], "brief": story.get("brief", ""),
                      "revision": story.get("revision", 1), "scene_ids": list(story["scene_ids"]),
                      "continuity": self._continuity(story), "scene_titles": {}}
            for scene_id in story["scene_ids"]:
                try:
                    result["scene_titles"][scene_id] = self.repository.read(story_id, scene_id)["title"]
                except KeyError:
                    result["scene_titles"][scene_id] = "Unavailable scene"
            return result

    def save(self, story_id, data):
        if not isinstance(data, dict) or set(data) != {"revision", "continuity"}:
            raise ValueError("Save the current story revision and continuity workspace.")
        with self.repository.lock():
            story = self.repository.read(story_id)
            if data["revision"] != story.get("revision", 1):
                raise ValueError("Story changed while editing continuity. Refresh and review before saving.")
            value = deepcopy(data["continuity"])
            self._validate(story, value)
            if value != self._continuity(story):
                story["continuity"] = value
                story["revision"] = story.get("revision", 1) + 1
                self.repository.write(story, story_id)
            return self.workspace(story_id)

    def _validate(self, story, value):
        if not isinstance(value, dict) or set(value) != {"version", "participants", "scenes", "facts", "reviews"} or value.get("version") != 1:
            raise ValueError("Continuity must use the supported version 1 structure.")
        participants, scenes, facts, reviews = (value[k] for k in ("participants", "scenes", "facts", "reviews"))
        if not isinstance(participants, list) or len(participants) > self.MAX_PARTICIPANTS or not isinstance(scenes, dict) or not isinstance(facts, list) or len(facts) > self.MAX_FACTS or not isinstance(reviews, dict):
            raise ValueError("Continuity exceeds its supported record bounds.")
        pids = set()
        for row in participants:
            if not isinstance(row, dict) or set(row) != {"id", "name", "study_id", "study_fields", "study_revision", "interpretation"}:
                raise ValueError("Each participant needs an ID, name, optional study and story interpretation.")
            if not all(isinstance(row[k], str) for k in ("id", "name", "study_id", "interpretation")) or not row["id"] or not row["name"].strip() or row["id"] in pids or len(row["name"]) > 200 or len(row["interpretation"].encode()) > 8192:
                raise ValueError("Participant identity or text is invalid.")
            fields = row["study_fields"]
            if not isinstance(fields, list) or len(set(fields)) != len(fields):
                raise ValueError("Choose distinct reusable study fields.")
            if row["study_id"]:
                if not fields:
                    raise ValueError("Select reusable study fields explicitly.")
                self.app.narrative_study_service.context_snapshot(row["study_id"], fields)
            elif fields or row["study_revision"]:
                raise ValueError("Study fields require a linked study.")
            pids.add(row["id"])
        scene_ids = set(story["scene_ids"])
        if set(scenes) - scene_ids:
            raise ValueError("Scene participation must reference scenes in this story.")
        for sid, record in scenes.items():
            if not isinstance(record, dict) or set(record) != {"bindings", "viewpoint"} or not isinstance(record["bindings"], dict):
                raise ValueError("Scene participation needs element bindings and a viewpoint.")
            scene = self.repository.read(story["id"], sid)
            element_ids = {item["id"] for item in scene["elements"]}
            if any(pid not in pids or eid not in element_ids for pid, eid in record["bindings"].items()):
                raise ValueError("Map participants only to elements in this scene.")
            if record["viewpoint"] and record["viewpoint"] not in record["bindings"]:
                raise ValueError("The viewpoint must be a participant bound in this scene.")
        ids = set()
        for row in facts:
            allowed = {"id", "key", "subjects", "status", "text", "anchor", "audience", "visible"}
            if not isinstance(row, dict) or set(row) != allowed or not all(isinstance(row[k], str) for k in ("id", "key", "status", "text", "anchor", "audience")):
                raise ValueError("Each continuity row must contain its complete supported fields.")
            if not row["id"] or row["id"] in ids or not row["key"].strip() or len(row["key"]) > 200 or len(row["text"].encode()) > 8192:
                raise ValueError("Continuity row identity or text is invalid.")
            if row["status"] not in {"accepted", "unresolved", "note", "constraint"} or row["anchor"] not in {"start", *scene_ids} or row["audience"] not in {"all", *pids} or type(row["visible"]) is not bool or not isinstance(row["subjects"], list) or len(set(row["subjects"])) != len(row["subjects"]) or set(row["subjects"]) - pids:
                raise ValueError("Continuity row scope is invalid.")
            ids.add(row["id"])
        for sid, digest in reviews.items():
            if sid not in scene_ids or not isinstance(digest, str):
                raise ValueError("Scene review references an unknown scene.")
        if len(json.dumps(value, ensure_ascii=False).encode()) > self.MAX_BYTES:
            raise ValueError("Continuity exceeds the 256 KiB storage limit.")

    def review_scene(self, story_id, scene_id, revision):
        with self.repository.lock():
            story = self.repository.read(story_id)
            if revision != story.get("revision", 1):
                raise ValueError("Story changed before this review was saved. Refresh the workspace.")
            if scene_id not in story["scene_ids"]:
                raise ValueError("Choose a scene in this story.")
            scene = self.repository.read(story_id, scene_id)
            basis = {"order": story["scene_ids"][:story["scene_ids"].index(scene_id) + 1], "scene": scene_id}
            basis["authoring"] = {key: scene.get(key) for key in ("title", "intent", "elements")}
            continuity = self._continuity(story)
            basis["facts"] = continuity["facts"]
            basis["participants"] = continuity["participants"]
            basis["participation"] = continuity["scenes"].get(scene_id, {})
            continuity["reviews"][scene_id] = self._digest(basis)
            story["continuity"] = continuity
            story["revision"] = story.get("revision", 1) + 1
            self.repository.write(story, story_id)
            return self.workspace(story_id)

    def snapshot(self, story_id, purpose, *, scene_id="", target_id="", participant_ids=None):
        if purpose not in {"story_discussion", "scene_planning", "target_authoring"}:
            raise ValueError("Choose a supported continuity context scope.")
        with self.repository.lock():
            story = self.repository.read(story_id)
            value = self._continuity(story)
            order = story["scene_ids"]
            if purpose != "story_discussion" and scene_id not in order:
                raise ValueError("Choose a scene in this story.")
            if target_id:
                scene = self.repository.read(story_id, scene_id)
                if target_id not in scene["target_ids"]:
                    raise ValueError("Choose a target in this scene.")
                target = self.repository.read(story_id, scene_id, target_id)
                assigned = set(target["element_ids"])
            else:
                assigned = set()
            participants = {p["id"]: p for p in value["participants"]}
            participation = value["scenes"].get(scene_id, {})
            scene_record = self.repository.read(story_id, scene_id) if scene_id else {}
            bound = {pid for pid, eid in participation.get("bindings", {}).items() if not target_id or eid in assigned}
            viewpoint = participation.get("viewpoint", "")
            if purpose == "target_authoring":
                allowed = bound
                allowed_audience = {"all", viewpoint} if viewpoint else {"all"}
            elif purpose == "scene_planning":
                allowed = set(participants)
                allowed_audience = {"all", viewpoint} if viewpoint else {"all"}
            else:
                allowed = set(participants)
                allowed_audience = {"all", *participants}
            if participant_ids is not None:
                if not isinstance(participant_ids, list) or set(participant_ids) - set(participants):
                    raise ValueError("Choose known story participants.")
                allowed &= set(participant_ids)
            def position(anchor): return -1 if anchor == "start" else order.index(anchor) if anchor in order else len(order)
            cutoff = len(order) if purpose == "story_discussion" else order.index(scene_id)
            latest = {}
            for row in value["facts"]:
                if position(row["anchor"]) > cutoff or row["status"] in {"note", "constraint"}:
                    continue
                if row["audience"] not in allowed_audience or set(row["subjects"]) - allowed:
                    continue
                key = (row["key"], tuple(sorted(row["subjects"])))
                if key not in latest or position(row["anchor"]) >= position(latest[key]["anchor"]): latest[key] = row
            content = []
            for row in latest.values():
                content.append({"key": row["key"], "status": row["status"], "text": row["text"],
                                "subjects": row["subjects"], "visible": row["visible"]})
            if purpose == "target_authoring":
                content = [row for row in content if row["status"] == "accepted" and row["visible"]]
            people = []
            if purpose != "target_authoring":
                for pid in sorted(allowed):
                    person = participants[pid]
                    item = {"id": pid, "name": person["name"], "interpretation": person["interpretation"]}
                    if person["study_id"]:
                        study = self.app.narrative_study_service.context_snapshot(person["study_id"], person["study_fields"])
                        item["study"] = study
                    people.append(item)
            review_basis = {"order": order[:cutoff+1], "scene": scene_id,
                            "authoring": {key: scene_record.get(key) for key in ("title", "intent", "elements")},
                            "facts": value["facts"], "participants": value["participants"],
                            "participation": participation}
            acknowledged = value["reviews"].get(scene_id) == self._digest(review_basis)
            payload = {"version": 1, "purpose": purpose, "story_id": story_id, "scene_id": scene_id,
                       "brief": story.get("brief", "") if purpose != "target_authoring" else "",
                       "participants": people, "facts": content,
                       "review_needed": bool(scene_id and not acknowledged)}
            if purpose != "story_discussion" and not acknowledged:
                payload["facts"] = []
            return {"context": payload, "digest": self._digest(payload), "story_revision": story.get("revision", 1)}

