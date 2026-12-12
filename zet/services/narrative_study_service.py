"""Manual authoring, identity links and revision fencing for narrative studies."""
from copy import deepcopy
from datetime import datetime, timezone
import json

from zet.models.narrative_study import ESTABLISHED_FIELDS, STUDY_KINDS, NarrativeStudy
from zet.repositories.narrative_study_repository import NarrativeStudyRepository


class NarrativeStudyConflict(ValueError):
    pass


class NarrativeStudyService:
    FIELD_LIMIT = 16 * 1024
    TOTAL_LIMIT = 128 * 1024
    MAX_LINKS = 16

    def __init__(self, app):
        self.app = app
        self.universe_id = str(app.universe_id)
        self.repository = NarrativeStudyRepository(app.config.base_library_path, self.universe_id)

    @staticmethod
    def _stamp():
        return datetime.now(timezone.utc).isoformat(timespec="seconds")

    @classmethod
    def _content(cls, value):
        if not isinstance(value, dict):
            raise ValueError("Established material must be an object.")
        if set(value) - set(ESTABLISHED_FIELDS):
            raise ValueError("Study contains an unsupported established field.")
        result = {}
        for key, text in value.items():
            if not isinstance(text, str):
                raise ValueError("Study fields must be plain text.")
            if len(text.encode("utf-8")) > cls.FIELD_LIMIT:
                raise ValueError("Each study field is limited to 16 KiB.")
            result[key] = text
        return result

    @classmethod
    def _validate_size(cls, record):
        authored = {key: record.get(key, "") for key in ("title", "notes", "questions")}
        authored["established"] = record.get("established", {})
        if len(json.dumps(authored, ensure_ascii=False).encode("utf-8")) > cls.TOTAL_LIMIT:
            raise ValueError("Study prose is limited to 128 KiB total.")

    def list_studies(self, query="", kind="", offset=0, limit=50):
        if type(offset) is not int or offset < 0 or type(limit) is not int or not 1 <= limit <= 100:
            raise ValueError("Study list pagination is invalid.")
        query = str(query or "").strip().casefold()
        if kind and kind not in STUDY_KINDS:
            raise ValueError("Choose a valid study kind.")
        with self.repository.lock():
            if not self.repository.root.exists():
                return {"studies": [], "total": 0}
            rows = []
            for path in self.repository.root.glob("*/study.json"):
                record = self.repository.read(path.parent.name)
                if (not kind or record["kind"] == kind) and (not query or query in record["title"].casefold()):
                    rows.append({key: record[key] for key in ("id", "revision", "title", "kind", "updated_at")})
        rows.sort(key=lambda row: (row["title"].casefold(), row["id"]))
        return {"studies": rows[offset:offset + limit], "total": len(rows)}

    def get_study(self, study_id):
        with self.repository.lock():
            record = self.repository.read(study_id)
        return deepcopy(record)

    def context_snapshot(self, study_id, fields):
        """Read an explicit accepted-field projection for a caller-selected study."""
        if (not isinstance(fields, list) or not fields or any(not isinstance(item, str) for item in fields)
                or len(set(fields)) != len(fields) or set(fields) - set(ESTABLISHED_FIELDS)):
            raise ValueError("Choose one or more valid established study fields.")
        record = self.get_study(study_id)
        values = {field: record.get("established", {}).get(field, "") for field in fields}
        return {"kind": "narrative_study", "study_id": record["id"], "title": record["title"],
                "study_kind": record["kind"], "revision": record["revision"],
                "fields": values, "excluded_fields": [field for field in ESTABLISHED_FIELDS if field not in fields]}

    def review_fields(self, study_id, fields, record):
        try:
            current = self.context_snapshot(study_id, fields)
        except (KeyError, FileNotFoundError):
            return {"study_id": study_id, "missing": True, "fields": []}
        accepted = (record or {}).get("accepted", {})
        seen = (record or {}).get("seen", {})
        return {"study_id": study_id, "title": current["title"], "revision": current["revision"],
                "fields": [{"key": key, "accepted": accepted.get(key), "current": value}
                           for key, value in current["fields"].items()
                           if key not in accepted or seen.get(key) != value]}

    def apply_field_review(self, study_id, fields, record, revision, choices):
        current = self.context_snapshot(study_id, fields)
        if current["revision"] != revision:
            raise ValueError("The study changed again. Review the latest values.")
        record = deepcopy(record or {"accepted": {}, "seen": {}})
        accepted, seen = record["accepted"], record["seen"]
        pending = {key for key, value in current["fields"].items()
                   if key not in accepted or seen.get(key) != value}
        if not isinstance(choices, dict) or set(choices) != pending:
            raise ValueError("Choose Accept or Keep existing for each changed field.")
        for key, action in choices.items():
            if action == "accept":
                accepted[key] = current["fields"][key]
            elif action != "keep" or key not in accepted:
                raise ValueError("Confirm the baseline for fields without a saved value.")
            seen[key] = current["fields"][key]
        record["title"] = record.get("title") or current["title"]
        record["study_kind"] = record.get("study_kind") or current["study_kind"]
        return record

    @staticmethod
    def accepted_snapshot(study_id, fields, record):
        if not record or not set(fields) <= set(record["accepted"]):
            raise ValueError("Review the study baseline before using it in new requests.")
        values = {key: record["accepted"][key] for key in fields}
        return {"kind": "narrative_study", "study_id": study_id, "title": record["title"],
                "study_kind": record["study_kind"], "revision": 0, "fields": values,
                "excluded_fields": [key for key in ESTABLISHED_FIELDS if key not in fields]}

    def assistance_apply(self, study_id, data):
        allowed = {"universe_id", "study_revision", "session_revision", "attempt_id", "session_id", "choices", "operation_id"}
        if not isinstance(data, dict) or set(data) - allowed:
            raise ValueError("Study proposal apply contains unsupported fields.")
        if data.get("universe_id") != self.universe_id:
            raise ValueError("Study proposal belongs to another universe.")
        choices = data.get("choices")
        operation_id = data.get("operation_id")
        if (not isinstance(choices, list) or any(not isinstance(x, str) for x in choices)
                or len(choices) != len(set(choices)) or not isinstance(operation_id, str)
                or not operation_id.strip() or len(operation_id) > 128):
            raise ValueError("Choose valid proposal rows.")
        with self.repository.lock():
            record = self.repository.read(study_id)
            session = record.get("assistance") or {}
            receipt = session.get("apply_receipt")
            if receipt and receipt.get("operation_id") == operation_id:
                if (receipt.get("choices") != choices or receipt.get("attempt_id") != data.get("attempt_id")
                        or receipt.get("session_id") != data.get("session_id")
                        or receipt.get("session_revision") != data.get("session_revision")):
                    raise NarrativeStudyConflict("This apply operation was already used with different choices.")
                return deepcopy(record)
            if (record["revision"] != data.get("study_revision") or session.get("revision") != data.get("session_revision")
                    or record["revision"] != session.get("study_revision")
                    or session.get("attempt_id") != data.get("attempt_id")
                    or session.get("id") != data.get("session_id") or session.get("status") != "REVIEW"):
                raise NarrativeStudyConflict("Study or proposal changed. Reload before applying.")
            proposals = session.get("proposals", [])
            by_id = {item["id"]: item for item in proposals}
            if set(choices) - set(by_id):
                raise ValueError("The review contains an unknown proposal.")
            updated = deepcopy(record)
            established = updated["established"]
            dispositions = []
            for item in proposals:
                accepted = item["id"] in choices
                dispositions.append({"id": item["id"], "accepted": accepted})
                if accepted:
                    established[item["field"]] = self._text(item["value"])
            self._validate_size(updated)
            updated["revision"] += int(established != record["established"])
            updated["updated_at"] = self._stamp()
            updated["assistance"].update(status="IDLE", revision=session["revision"] + 1,
                dispositions=dispositions, proposals=[], apply_receipt={"operation_id": operation_id, "choices": choices,
                    "attempt_id": data["attempt_id"], "session_id": data["session_id"],
                    "session_revision": data["session_revision"]})
            self.repository.write(updated)
        return deepcopy(updated)

    def create_study(self, data):
        if set(data) - {"universe_id", "title", "kind", "established", "notes", "questions", "source_links", "supporting_asset_ids"}:
            raise ValueError("Study contains unsupported fields.")
        if data.get("universe_id", self.universe_id) != self.universe_id:
            raise ValueError("Study request belongs to another universe.")
        title = data.get("title")
        kind = data.get("kind", "character")
        if not isinstance(title, str) or not title.strip() or len(title.strip()) > 200:
            raise ValueError("Enter a study title of up to 200 characters.")
        if kind not in STUDY_KINDS:
            raise ValueError("Choose a valid study kind.")
        now = self._stamp()
        record = vars(NarrativeStudy(title=title.strip(), kind=kind, universe_id=self.universe_id,
                                     established=self._content(data.get("established", {})),
                                     notes=self._text(data.get("notes", "")),
                                     questions=self._text(data.get("questions", "")),
                                     created_at=now, updated_at=now))
        record["source_links"] = self._links(data.get("source_links", []), {})
        record["supporting_asset_ids"] = self._assets(data.get("supporting_asset_ids", []), {})
        self._validate_size(record)
        with self.repository.lock():
            self.repository.write(record)
        return deepcopy(record)

    @classmethod
    def _text(cls, value):
        if not isinstance(value, str):
            raise ValueError("Study fields must be plain text.")
        if len(value.encode("utf-8")) > cls.FIELD_LIMIT:
            raise ValueError("Each study field is limited to 16 KiB.")
        return value

    def _links(self, links, old):
        if not isinstance(links, list) or len(links) > self.MAX_LINKS:
            raise ValueError("A study can have up to 16 source links.")
        result, seen = [], set()
        entities = {row["entity_id"]: row for row in self.app.entity_library_service.list_entities()}
        minors = {row["character_id"]: row for row in self.app.minor_character_service.list_characters()}
        for raw in links:
            if not isinstance(raw, dict) or raw.get("kind") not in {"catalog_entity", "minor_character"}:
                raise ValueError("Choose a supported study source.")
            if (set(raw) - {"kind", "source_id", "universe_id", "label_at_link"}
                    or raw.get("universe_id", self.universe_id) != self.universe_id):
                raise ValueError("Study source link belongs to another universe or contains unsupported fields.")
            kind, sid = raw["kind"], str(raw.get("source_id") or "")
            key = (kind, sid)
            if key in seen:
                continue
            seen.add(key)
            source = entities.get(sid) if kind == "catalog_entity" else minors.get(sid)
            previous = next((item for item in old.get("source_links", [])
                             if item.get("kind") == kind and item.get("source_id") == sid), None)
            if source is None and previous is None:
                raise ValueError("New source links must select an available source in this universe.")
            label = source.get("name") if kind == "catalog_entity" and source else source.get("name") if source else previous.get("label_at_link", "Unavailable source")
            result.append({"kind": kind, "source_id": sid, "universe_id": self.universe_id,
                           "label_at_link": str(label)[:200]})
        return result

    def _assets(self, values, old):
        if not isinstance(values, list) or len(values) > self.MAX_LINKS:
            raise ValueError("A study can have up to 16 supporting images.")
        result = list(dict.fromkeys(str(value) for value in values))
        current = {row["asset_id"] for row in self.app.entity_library_service.list_assets()}
        retained = set(old.get("supporting_asset_ids", []))
        if any(not value or (value not in current and value not in retained) for value in result):
            raise ValueError("New supporting images must be selected from this universe.")
        return result

    def update_study(self, study_id, data):
        allowed = {"revision", "universe_id", "title", "kind", "established", "notes", "questions", "source_links", "supporting_asset_ids"}
        if set(data) - allowed or data.get("universe_id", self.universe_id) != self.universe_id:
            raise ValueError("Study update contains unsupported or foreign fields.")
        with self.repository.lock():
            record = self.repository.read(study_id)
            if data.get("revision") != record["revision"]:
                raise NarrativeStudyConflict("Study changed. Reload it before saving.")
            updated = deepcopy(record)
            if "title" in data:
                title = data["title"]
                if not isinstance(title, str) or not title.strip() or len(title.strip()) > 200:
                    raise ValueError("Enter a study title of up to 200 characters.")
                updated["title"] = title.strip()
            if "kind" in data:
                if data["kind"] not in STUDY_KINDS:
                    raise ValueError("Choose a valid study kind.")
                updated["kind"] = data["kind"]
            for key in ("established", "notes", "questions"):
                if key in data:
                    updated[key] = self._content(data[key]) if key == "established" else self._text(data[key])
            if "source_links" in data:
                updated["source_links"] = self._links(data["source_links"], record)
            if "supporting_asset_ids" in data:
                updated["supporting_asset_ids"] = self._assets(data["supporting_asset_ids"], record)
            self._validate_size(updated)
            comparable = {k: v for k, v in updated.items() if k not in {"revision", "updated_at"}}
            original = {k: v for k, v in record.items() if k not in {"revision", "updated_at"}}
            if comparable == original:
                return deepcopy(record)
            session = updated.get("assistance") or {}
            if (session.get("status") in {"RUNNING", "QUESTIONS", "REVIEW"}
                    and any(updated.get(key) != record.get(key) for key in
                            ("title", "kind", "established", "notes", "questions", "source_links", "supporting_asset_ids"))):
                session.update(status="STALE", revision=session.get("revision", 0) + 1)
            updated["revision"] += 1
            updated["updated_at"] = self._stamp()
            self.repository.write(updated)
        return deepcopy(updated)
