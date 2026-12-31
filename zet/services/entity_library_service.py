from __future__ import annotations

import copy
import hashlib
import json
import re
import shutil
import struct
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from zet.repositories.entity_library_repository import EntityLibraryRepository


ENTITY_TYPES = {
    "character", "person", "creature", "group", "location", "structure", "prop", "costume", "symbol"
}
VARIANT_TYPES = {"life_stage", "form", "state", "version"}
DESCRIPTOR_TYPES = {
    "human_description", "prompt_identity", "prompt_costume", "prompt_object", "prompt_background",
    "negative_guidance", "selection_notes",
}
ASSET_STATUSES = {"draft", "approved", "obsolete", "archived"}
RELATION_TYPES = {"part_of", "variant_of", "associated_with"}
ASSET_ROLES = {"primary_subject", "depicted_subject", "worn_costume", "held_prop", "location", "backdrop", "source"}
IMAGE_TYPES = {"image/png": ".png", "image/jpeg": ".jpg", "image/webp": ".webp", "image/gif": ".gif"}


class EntityLibraryServiceError(Exception):
    """Report entity-library validation or lookup failures."""


class ImageReplacementConflict(EntityLibraryServiceError):
    """The reviewed replacement no longer matches the current target."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class EntityLibraryService:
    """Manage library assets and the typed metadata that describes them."""

    def __init__(self, path_service, repository: EntityLibraryRepository):
        self.path_service = path_service
        self.repository = repository
        self.images_root = path_service.entity_library_images_path()
        self.pipeline_provider = None
        self._image_usages = None

    @property
    def image_usages(self):
        if self._image_usages is None:
            from zet.services.image_usage_service import ImageUsageService
            self._image_usages = ImageUsageService(self)
        return self._image_usages

    @staticmethod
    def _require(value: str, label: str) -> str:
        value = str(value or "").strip()
        if not value:
            raise EntityLibraryServiceError(f"{label} is required.")
        return value

    @staticmethod
    def _dimensions(data: bytes, mime_type: str) -> tuple[int | None, int | None]:
        if mime_type == "image/png" and len(data) >= 24 and data[:8] == b"\x89PNG\r\n\x1a\n":
            return struct.unpack(">II", data[16:24])
        if mime_type == "image/gif" and len(data) >= 10 and data[:3] == b"GIF":
            return struct.unpack("<HH", data[6:10])
        if mime_type == "image/jpeg" and data[:2] == b"\xff\xd8":
            index = 2
            while index + 9 < len(data):
                if data[index] != 0xFF:
                    index += 1
                    continue
                marker = data[index + 1]
                index += 2
                if marker in {0xD8, 0xD9} or 0xD0 <= marker <= 0xD7:
                    continue
                if index + 2 > len(data):
                    break
                segment_length = int.from_bytes(data[index:index + 2], "big")
                if marker in {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF} and index + 7 <= len(data):
                    return int.from_bytes(data[index + 5:index + 7], "big"), int.from_bytes(data[index + 3:index + 5], "big")
                if segment_length < 2:
                    break
                index += segment_length
        return None, None

    def _image_path(self, asset_id: str, file_name: str) -> Path:
        basename = Path(file_name).name
        return self.images_root / (f"{asset_id}{basename}" if basename.startswith(".") else basename)

    @staticmethod
    def lock_owner(*parts: str) -> str:
        return json.dumps(parts, separators=(",", ":"), ensure_ascii=False)

    def _asset_path(self, row: dict) -> Path | None:
        if not row.get("lock_owner"):
            return self._image_path(row["asset_id"], row["file_name"])
        relative = row.get("lock_path")
        if not relative:
            return None
        root = Path(self.path_service.config.base_library_path).resolve()
        path = (root / relative).resolve()
        if Path(relative).is_absolute() or not path.is_relative_to(root):
            return None
        if path.is_relative_to(root / "OrphanedImages"):
            return None
        return path

    def bind_workflow_lock(self, owner: str, candidate: str, source: Path, *, label: str,
                           prompt: str = "", origin: str = "pipeline", existing_id: str = "",
                           character: str = "", phase: str = "", costume: str = "", view: str = "", outerwear: str = "",
                           operation_id: str = "", facets: list[dict] | None = None,
                           tags: list[str] | None = None, before_commit=None) -> dict:
        from mimetypes import guess_type

        root = Path(self.path_service.config.base_library_path).resolve()
        source = source.resolve(strict=True)
        if not source.is_relative_to(root) or source.is_relative_to(root / "OrphanedImages"):
            raise EntityLibraryServiceError("The locked image is outside workflow storage.")
        data = source.read_bytes()
        mime = guess_type(source.name)[0]
        width, height = self._dimensions(data, mime) if mime in IMAGE_TYPES else (0, 0)
        if not width or not height:
            raise EntityLibraryServiceError("The locked image has an unsupported format.")
        digest = hashlib.sha256(data).hexdigest()
        stamp = _now()
        with self.repository.transaction() as connection:
            row = connection.execute("SELECT * FROM assets WHERE lock_owner=?", (owner,)).fetchone()
            if row is None and existing_id:
                row = connection.execute("SELECT * FROM assets WHERE asset_id=?", (existing_id,)).fetchone()
                if row is None or (row["lock_owner"] and row["lock_owner"] != owner) or row["checksum"] != digest:
                    raise EntityLibraryServiceError("The existing publication does not match this locked image.")
            asset_id = row["asset_id"] if row else str(uuid4())
            path = source.relative_to(root).as_posix()
            if row:
                connection.execute(
                    """UPDATE assets SET checksum=?,file_name=?,mime_type=?,width=?,height=?,
                       status='approved',prompt=?,updated_at=?,lock_owner=?,lock_candidate=?,lock_path=?
                       WHERE asset_id=?""",
                    (digest, source.name, mime, width, height, prompt, stamp, owner, candidate, path, asset_id))
            else:
                connection.execute(
                    """INSERT INTO assets(asset_id,label,checksum,file_name,mime_type,width,height,origin,
                       status,prompt,created_at,updated_at,lock_owner,lock_candidate,lock_path)
                       VALUES(?,?,?,?,?,?,?,?,'approved',?,?,?,?,?,?)""",
                    (asset_id, label, digest, source.name, mime, width, height, origin,
                     prompt, stamp, stamp, owner, candidate, path))
            if character and costume:
                self._classify_costume_image_in_transaction(
                    connection, asset_id, character=character, phase=phase, costume=costume,
                    view=view, reference_key=(f"outerwear:{character}:{phase}:{costume}:{outerwear}:{view}" if outerwear else ""), stamp=stamp)
                if outerwear:
                    self._classify_costume_image_in_transaction(connection, asset_id, character=character, phase=phase, costume=outerwear, view=view, reference_key=f"outerwear:{character}:{phase}:{costume}:{outerwear}:{view}", stamp=stamp)
            elif character:
                self._link_locked_character_in_transaction(connection, asset_id, character, phase, stamp)
            for facet in facets or []:
                namespace = str(facet.get("namespace") or "").strip()
                value = str(facet.get("value") or "").strip()
                if not namespace or not value:
                    raise EntityLibraryServiceError("Workflow lock facets need a namespace and value.")
                found = connection.execute("SELECT facet_id FROM facets WHERE namespace=? AND lower(value)=lower(?)",
                                           (namespace, value)).fetchone()
                facet_id = found["facet_id"] if found else str(uuid4())
                if not found:
                    connection.execute("INSERT INTO facets VALUES(?,?,?,?)",
                                        (facet_id, namespace, value, int(bool(facet.get("controlled", True)))))
                connection.execute("INSERT OR IGNORE INTO asset_facets(asset_id,facet_id) VALUES(?,?)",
                                   (asset_id, facet_id))
            for tag in sorted({str(value).strip() for value in tags or [] if str(value).strip()}):
                connection.execute("INSERT OR IGNORE INTO asset_tags VALUES(?,?)", (asset_id, tag))
            if before_commit:
                before_commit({"asset_id": asset_id, "image_path": str(source), "checksum": digest})
            self._record_lock_receipt(connection, operation_id, [asset_id], stamp)
        return self.get_asset(asset_id)

    @staticmethod
    def _record_lock_receipt(connection, operation_id, ids, stamp):
        if operation_id:
            connection.execute(
                "INSERT INTO catalog_publication_receipts VALUES(?,?,?)", (operation_id, json.dumps(ids), stamp))

    def unbind_workflow_locks(self, owners, *, operation_id="", before_commit=None):
        stamp = _now()
        ids = []
        with self.repository.transaction() as connection:
            for owner in owners:
                row = connection.execute("SELECT asset_id FROM assets WHERE lock_owner=?", (owner,)).fetchone()
                if row:
                    ids.append(row["asset_id"])
                    connection.execute(
                        """UPDATE assets SET status='archived',lock_path=NULL,lock_candidate=NULL,updated_at=?
                           WHERE asset_id=?""", (stamp, row["asset_id"]))
            self._deactivate_asset_references(connection, ids, stamp)
            if before_commit:
                before_commit()
            self._record_lock_receipt(connection, operation_id, ids, stamp)

    def preserve_and_unbind_workflow_locks(self, owners, *, operation_id="", archive=False, before_commit=None):
        """Move workflow-owned image bytes into Inventory storage and keep asset links."""
        from zet.services.atomic_file_service import write_bytes_atomic

        owners = list(owners)
        rows = []
        for owner in owners:
            row = self.repository.fetchone(
                "SELECT * FROM assets WHERE lock_owner=?", (owner,)
            )
            if row:
                source = self._asset_path(row)
                if source is None or not source.is_file():
                    raise EntityLibraryServiceError("A published image is unavailable.")
                data = source.read_bytes()
                if hashlib.sha256(data).hexdigest() != row["checksum"]:
                    raise EntityLibraryServiceError("A published image changed and cannot be preserved.")
                target = self._image_path(row["asset_id"], row["file_name"])
                if not target.is_file():
                    write_bytes_atomic(target, data)
                elif hashlib.sha256(target.read_bytes()).hexdigest() != row["checksum"]:
                    raise EntityLibraryServiceError("An Inventory image path already contains different bytes.")
                rows.append((row, target.relative_to(Path(self.path_service.config.base_library_path).resolve()).as_posix()))

        stamp = _now()
        with self.repository.transaction() as connection:
            ids = []
            for row, relative in rows:
                ids.append(row["asset_id"])
                connection.execute(
                    "UPDATE assets SET lock_owner=NULL,lock_candidate=NULL,lock_path=?,status=CASE WHEN ? THEN 'archived' ELSE status END,updated_at=? WHERE asset_id=?",
                    (relative, int(bool(archive)), stamp, row["asset_id"]),
                )
            if before_commit:
                before_commit()
            self._record_lock_receipt(connection, operation_id, ids, stamp)

    @staticmethod
    def _json(row: dict) -> dict:
        for key in ("width", "height", "rating"):
            if row.get(key) is None:
                continue
            row[key] = int(row[key])
        return row

    @staticmethod
    def _selected_logical_reference(references: list[dict], preferred_key: str | None, approved: bool):
        if not approved:
            return None
        if preferred_key:
            preferred = next((item for item in references
                              if item["reference_key"] == preferred_key and item["status"] == "active"), None)
            if preferred:
                return preferred
        if preferred_key == "":
            return None
        return next((item for item in references if item["status"] == "active"), None)

    def _sync_pipeline_assets(self) -> None:
        """Explicit legacy discovery; reads never call this or infer archival."""
        if not callable(self.pipeline_provider):
            return
        for item in self.pipeline_provider():
            if (getattr(item, "source_type", "") != "pipeline"
                    or not getattr(item, "available", True)
                    or getattr(item, "candidate_pending", False)
                    or getattr(item, "asset_state", "LOCKED") != "LOCKED"):
                continue
            origin_key = str(item.tag)
            # Existing publication identity, including an explicit archive, wins.
            if self.repository.fetchone(
                "SELECT asset_id FROM assets WHERE origin='pipeline' AND (origin_key=? OR substr(origin_key,1,length(?)+1)=?||':')",
                (origin_key, origin_key, origin_key),
            ):
                continue
            source = Path(item.image_path).resolve()
            if not source.is_relative_to(Path(self.path_service.config.base_library_path).resolve()) or not source.is_file():
                continue
            data = source.read_bytes()
            checksum = hashlib.sha256(data).hexdigest()
            versioned_key = f"{origin_key}:{checksum}"
            source_path = source
            mime_type = str(item.mime_type or "image/png").lower()
            extension = IMAGE_TYPES.get(mime_type, source_path.suffix.lower() or ".png")
            asset_id = str(uuid4())
            width, height = self._dimensions(data, mime_type)
            target = self._image_path(asset_id, extension)
            self.images_root.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source_path, target)
            stamp = _now()
            with self.repository.transaction() as connection:
                connection.execute(
                    "INSERT OR IGNORE INTO assets(asset_id, label, checksum, file_name, mime_type, width, height, origin, origin_key, status, notes, created_at, updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (asset_id, str(item.label), checksum, target.name, mime_type, width, height, "pipeline", versioned_key, "approved", "Locked pipeline asset", stamp, stamp),
                )
                character = str(getattr(item, "character", "") or "").strip()
                phase = str(getattr(item, "phase", "") or "").strip()
                for entity_name, entity_type, role in ((character, "character", "primary_subject"), (str(getattr(item, "costume", "") or "").strip(), "costume", "worn_costume")):
                    if not entity_name:
                        continue
                    entity = connection.execute("SELECT entity_id FROM entities WHERE lower(name)=lower(?) AND entity_type=?", (entity_name, entity_type)).fetchone()
                    if not entity:
                        entity = connection.execute("SELECT entity_id FROM entity_name_aliases WHERE lower(name)=lower(?) AND entity_type=?", (entity_name, entity_type)).fetchone()
                    entity_id = entity[0] if entity else str(uuid4())
                    if not entity:
                        connection.execute("INSERT INTO entities VALUES(?,?,?,?,?,?,?)", (entity_id, entity_name, entity_type, "", "active", stamp, stamp))
                    variant_id = None
                    if entity_type == "character" and phase:
                        variant = connection.execute("SELECT variant_id FROM variants WHERE entity_id=? AND lower(name)=lower(?) AND variant_type='life_stage'", (entity_id, phase)).fetchone()
                        if not variant:
                            variant = connection.execute("SELECT variant_id FROM variant_name_aliases WHERE entity_id=? AND lower(name)=lower(?) AND variant_type='life_stage'", (entity_id, phase)).fetchone()
                        variant_id = variant[0] if variant else str(uuid4())
                        if not variant:
                            connection.execute("INSERT INTO variants VALUES(?,?,?,?,?,?,?)", (variant_id, entity_id, phase, "life_stage", "", stamp, stamp))
                    connection.execute("INSERT OR IGNORE INTO asset_entities(asset_id,entity_id,variant_id,role) VALUES(?,?,?,?)", (asset_id, entity_id, variant_id, role))
                connection.execute(
                    "INSERT INTO provenance(provenance_id,asset_id,relation_type,details_json,created_at) VALUES(?,?,?,?,?)",
                    (str(uuid4()), asset_id, "locked_pipeline_source", json.dumps({"tag": origin_key, "label": item.label}), stamp),
                )

    @staticmethod
    def _deactivate_asset_references(connection, asset_ids: list[str], stamp: str) -> None:
        if not asset_ids:
            return
        placeholders = ",".join("?" for _ in asset_ids)
        connection.execute(
            f"UPDATE logical_references SET status='inactive',updated_at=? "
            f"WHERE status='active' AND asset_id IN ({placeholders})",
            (stamp, *asset_ids),
        )

    def list_assets(self, **filters) -> list[dict]:
        rows, _ = self._asset_rows(filters)
        return self._hydrate_asset_rows(rows)

    def list_asset_page(self, *, offset: int = 0, limit: int = 10, **filters) -> dict:
        if offset < 0 or limit < 1:
            raise ValueError("Asset page offset must be non-negative and limit must be positive.")
        rows, total = self._asset_rows(filters, limit=limit, offset=offset)
        return {"assets": self._hydrate_asset_rows(rows, include_unavailable=True),
                "total": total, "offset": offset, "limit": limit}

    def _asset_rows(self, filters: dict, *, limit: int | None = None, offset: int = 0):
        include_archived = bool(filters.get("include_archived", False))
        hide_obsolete = bool(filters.get("hide_obsolete", False))
        where, params = ["(a.lock_owner IS NULL OR a.lock_path IS NOT NULL)"], []
        status = str(filters.get("status") or "")
        if status:
            where.append("a.status=?")
            params.append(status)
        elif not include_archived:
            where.append("a.status<>'archived'")
        if hide_obsolete and status != "obsolete":
            where.append("a.status<>'obsolete'")
        if filters.get("replacement_only"):
            where.append("a.lock_owner IS NULL AND a.origin<>'pipeline' AND a.status<>'archived'")
        if filters.get("origin"):
            where.append("a.origin=?")
            params.append(filters["origin"])
        for field, expression in (
            ("entity_id", "ae.entity_id=?"), ("entity_type", "e.entity_type=?"),
            ("variant_id", "ae.variant_id=?"),
        ):
            if filters.get(field):
                where.append("EXISTS (SELECT 1 FROM asset_entities ae JOIN entities e USING(entity_id) WHERE ae.asset_id=a.asset_id AND " + expression + ")")
                params.append(filters[field])
        if filters.get("set_id"):
            where.append("EXISTS (SELECT 1 FROM reference_set_assets sa WHERE sa.asset_id=a.asset_id AND sa.set_id=?)")
            params.append(filters["set_id"])
        for field, expression in (("facet_namespace", "f.namespace=?"), ("facet_value", "f.value=?")):
            if filters.get(field):
                where.append("EXISTS (SELECT 1 FROM asset_facets af JOIN facets f USING(facet_id) WHERE af.asset_id=a.asset_id AND " + expression + ")")
                params.append(filters[field])

        # SQLite cannot resolve outer columns in a correlated subquery's ORDER BY.
        selected_reference = (
            "COALESCE((SELECT lr.reference_key FROM logical_references lr "
            "WHERE lr.asset_id=a.asset_id AND lr.status='active' "
            "AND lr.reference_key=a.preferred_reference_key),"
            "(SELECT lr.reference_key FROM logical_references lr "
            "WHERE lr.asset_id=a.asset_id AND lr.status='active' "
            "AND (a.preferred_reference_key IS NULL OR a.preferred_reference_key<>'') "
            "ORDER BY lr.reference_key LIMIT 1),'')"
        )
        haystack = " || ' ' || ".join((
            "COALESCE(a.label,'')", "COALESCE(a.file_name,'')", "COALESCE(a.origin,'')", "COALESCE(a.notes,'')",
            selected_reference,
            "COALESCE((SELECT group_concat(e.name || ' ' || COALESCE(v.name,''),' ') FROM asset_entities ae JOIN entities e USING(entity_id) LEFT JOIN variants v ON v.variant_id=ae.variant_id WHERE ae.asset_id=a.asset_id),'')",
            "COALESCE((SELECT group_concat(s.name,' ') FROM reference_set_assets sa JOIN reference_sets s USING(set_id) WHERE sa.asset_id=a.asset_id),'')",
            "COALESCE((SELECT group_concat(tag,' ') FROM asset_tags WHERE asset_id=a.asset_id),'')",
            "COALESCE((SELECT group_concat(f.namespace || ':' || f.value,' ') FROM asset_facets af JOIN facets f USING(facet_id) WHERE af.asset_id=a.asset_id),'')",
        ))
        for term in str(filters.get("q") or "").casefold().split():
            where.append("instr(CASEFOLD(" + haystack + "),?)>0")
            params.append(term)
        clause = " WHERE " + " AND ".join(where) if where else ""
        total = self.repository.fetchone("SELECT count(*) AS n FROM assets a" + clause, tuple(params))["n"]
        sql = "SELECT a.* FROM assets a" + clause + " ORDER BY a.created_at DESC,a.asset_id"
        query_params = tuple(params)
        if limit is not None:
            sql += " LIMIT ? OFFSET ?"
            query_params += (limit, offset)
        return self.repository.fetchall(sql, query_params), int(total)

    def _hydrate_asset_rows(self, rows: list[dict], *, include_unavailable: bool = False) -> list[dict]:
        if not rows:
            return []
        grouped = {key: {} for key in ("entities", "sets", "facets", "tags", "references")}
        descriptor_assets = set()
        asset_ids = [row["asset_id"] for row in rows]
        for start in range(0, len(asset_ids), 500):
            batch = asset_ids[start:start + 500]
            marks = ",".join("?" for _ in batch)
            queries = {
                "entities": (f"SELECT ae.asset_id,e.entity_id,e.name,e.entity_type,ae.role,ae.variant_id,v.name AS variant_name FROM asset_entities ae JOIN entities e USING(entity_id) LEFT JOIN variants v ON v.variant_id=ae.variant_id WHERE ae.asset_id IN ({marks}) ORDER BY e.name", batch),
                "sets": (f"SELECT sa.asset_id,s.set_id,s.name,sa.role,sa.sort_order FROM reference_set_assets sa JOIN reference_sets s USING(set_id) WHERE sa.asset_id IN ({marks}) ORDER BY sa.sort_order,s.name", batch),
                "facets": (f"SELECT af.asset_id,f.namespace,f.value FROM asset_facets af JOIN facets f USING(facet_id) WHERE af.asset_id IN ({marks}) ORDER BY f.namespace,f.value", batch),
                "tags": (f"SELECT asset_id,tag FROM asset_tags WHERE asset_id IN ({marks}) ORDER BY tag", batch),
                "references": (f"SELECT asset_id,reference_key,label,set_id,status FROM logical_references WHERE asset_id IN ({marks}) ORDER BY reference_key", batch),
                "descriptors": (f"SELECT DISTINCT a.asset_id FROM assets a JOIN descriptors d ON d.enabled=1 AND d.descriptor_type IN ('prompt_identity','prompt_object','prompt_background','human_description') LEFT JOIN asset_entities ae ON ae.asset_id=a.asset_id LEFT JOIN reference_set_assets rsa ON rsa.asset_id=a.asset_id WHERE a.asset_id IN ({marks}) AND ((d.owner_type='asset' AND d.owner_id=a.asset_id) OR (d.owner_type='entity' AND d.owner_id=ae.entity_id) OR (d.owner_type='variant' AND d.owner_id=ae.variant_id) OR (d.owner_type='set' AND d.owner_id=rsa.set_id))", batch),
            }
            for name, (sql, args) in queries.items():
                for item in self.repository.fetchall(sql, tuple(args)):
                    if name == "descriptors":
                        descriptor_assets.add(item["asset_id"])
                    elif name == "tags":
                        grouped[name].setdefault(item["asset_id"], []).append(item["tag"])
                    elif name == "references":
                        grouped[name].setdefault(item["asset_id"], []).append({key: item[key] for key in ("reference_key", "label", "set_id", "status")})
                    else:
                        grouped[name].setdefault(item["asset_id"], []).append(item)
        output = []
        for row in rows:
            asset_id = row["asset_id"]
            path = self._asset_path(row)
            available = path is not None and path.is_file()
            if not available and not include_unavailable:
                continue
            logical_refs = grouped["references"].get(asset_id, [])
            item = {**row, "image_path": str(path), "thumbnail_path": str(path),
                    "image_available": available, "replacement": self.replacement_info(row, available=available),
                    "entities": grouped["entities"].get(asset_id, []),
                    "sets": grouped["sets"].get(asset_id, []),
                    "facets": grouped["facets"].get(asset_id, []),
                    "tags": grouped["tags"].get(asset_id, []),
                    "logical_references": logical_refs,
                    "logical_reference": self._selected_logical_reference(
                        logical_refs, row.get("preferred_reference_key"), row["status"] == "approved"),
                    "descriptor_ready": asset_id in descriptor_assets}
            output.append(self._json(item))
        return output

    def image_binding(self, asset_id: str) -> dict:
        """Resolve an already chosen image without inventory scans or prompt metadata."""
        item = self.repository.fetchone("SELECT asset_id,label,file_name,lock_owner,lock_path FROM assets WHERE asset_id=?", (asset_id,))
        if item is None:
            raise EntityLibraryServiceError(f"Image asset not found: {asset_id}")
        path = self._asset_path(item)
        if path is None or not path.is_file():
            raise EntityLibraryServiceError(f"Reference image is unavailable: {asset_id}")
        return {**item, "image_path": str(path)}

    def get_asset(self, asset_id: str) -> dict:
        row = self.repository.fetchone("SELECT * FROM assets WHERE asset_id=?", (asset_id,))
        if row is None:
            raise EntityLibraryServiceError(f"Image asset not found: {asset_id}")
        path = self._asset_path(row)
        if path is None or not path.is_file():
            raise EntityLibraryServiceError(f"Image asset not found: {asset_id}")
        entities = self.repository.fetchall(
            """SELECT ae.asset_id,e.entity_id,e.name,e.entity_type,ae.role,ae.variant_id,
                      v.name AS variant_name
               FROM asset_entities ae JOIN entities e ON e.entity_id=ae.entity_id
               LEFT JOIN variants v ON v.variant_id=ae.variant_id
               WHERE ae.asset_id=? ORDER BY e.name""", (asset_id,)
        )
        sets = self.repository.fetchall(
            """SELECT sa.asset_id,s.set_id,s.name,sa.role,sa.sort_order
               FROM reference_set_assets sa JOIN reference_sets s ON s.set_id=sa.set_id
               WHERE sa.asset_id=? ORDER BY sa.sort_order,s.name""", (asset_id,)
        )
        facets = self.repository.fetchall(
            """SELECT f.namespace,f.value FROM asset_facets af JOIN facets f ON f.facet_id=af.facet_id
               WHERE af.asset_id=? ORDER BY f.namespace,f.value""", (asset_id,)
        )
        tags = [item["tag"] for item in self.repository.fetchall(
            "SELECT tag FROM asset_tags WHERE asset_id=? ORDER BY tag", (asset_id,)
        )]
        references = self.repository.fetchall(
            """SELECT reference_key,label,set_id,status FROM logical_references
               WHERE asset_id=? ORDER BY reference_key""", (asset_id,)
        )
        descriptor_ready = bool(self.repository.fetchone(
            """SELECT 1 AS found FROM descriptors d
               LEFT JOIN asset_entities ae ON ae.asset_id=?
               LEFT JOIN reference_set_assets rsa ON rsa.asset_id=?
               WHERE d.enabled=1 AND d.descriptor_type IN
                   ('prompt_identity','prompt_object','prompt_background','human_description')
                 AND ((d.owner_type='asset' AND d.owner_id=?)
                   OR (d.owner_type='entity' AND d.owner_id=ae.entity_id)
                   OR (d.owner_type='variant' AND d.owner_id=ae.variant_id)
                   OR (d.owner_type='set' AND d.owner_id=rsa.set_id)) LIMIT 1""",
            (asset_id, asset_id, asset_id),
        ))
        item = {
            **row, "image_path": str(path), "thumbnail_path": str(path), "entities": entities,
            "sets": sets, "facets": facets, "tags": tags, "replacement": self.replacement_info(row),
            "logical_reference": self._selected_logical_reference(
                references, row.get("preferred_reference_key"), row["status"] == "approved"
            ),
            "logical_references": references, "descriptor_ready": descriptor_ready,
        }
        item["descriptors"] = self.repository.fetchall(
            "SELECT * FROM descriptors WHERE owner_type='asset' AND owner_id=? ORDER BY priority,descriptor_type", (asset_id,)
        )
        item["provenance"] = self.repository.fetchall("SELECT * FROM provenance WHERE asset_id=? ORDER BY created_at", (asset_id,))
        item["usages"] = self.usage_for_asset(asset_id)
        return item

    def import_asset(self, label: str, mime_type: str, data: bytes, *, notes: str = "", prompt: str = "", negative_prompt: str = "", entity_ids: list[str] | None = None, set_ids: list[str] | None = None, origin: str = "import", origin_key: str | None = None, entity_role: str = "depicted_subject", provenance_details: dict | None = None, preserve_prompt_whitespace: bool = False) -> dict:
        label = self._require(label, "Image label")
        mime_type = str(mime_type or "").split(";")[0].strip().lower()
        if mime_type not in IMAGE_TYPES or not data:
            raise EntityLibraryServiceError("Choose a non-empty PNG, JPEG, WEBP, or GIF image.")
        checksum = hashlib.sha256(data).hexdigest()
        if origin_key:
            existing = self.repository.fetchone("SELECT asset_id FROM assets WHERE origin_key=?", (origin_key,))
            if existing:
                return self.get_asset(existing["asset_id"])
        asset_id = str(uuid4())
        stamp = _now()
        extension = IMAGE_TYPES[mime_type]
        path = self._image_path(asset_id, extension)
        self.images_root.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        width, height = self._dimensions(data, mime_type)
        try:
            with self.repository.transaction() as connection:
                connection.execute(
                    "INSERT INTO assets(asset_id,label,checksum,file_name,mime_type,width,height,origin,origin_key,status,notes,prompt,negative_prompt,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (asset_id, label, checksum, path.name, mime_type, width, height, origin, origin_key, "approved", notes.strip(), str(prompt or "") if preserve_prompt_whitespace else str(prompt or "").strip(), str(negative_prompt or "").strip(), stamp, stamp),
                )
                self._link_assets(connection, asset_id, entity_ids or [], set_ids or [], entity_role=entity_role)
                if provenance_details is not None:
                    connection.execute(
                        "INSERT INTO provenance(provenance_id,asset_id,relation_type,details_json,created_at) VALUES(?,?,?,?,?)",
                        (str(uuid4()), asset_id, "generated_from", json.dumps(provenance_details), stamp),
                    )
        except Exception:
            path.unlink(missing_ok=True)
            raise
        return self.get_asset(asset_id)

    def import_generated_image(self, label: str, mime_type: str, data: bytes, *, entity_id: str, reference_role: str, provenance: str, prompt: str = "", negative_prompt: str = "") -> dict:
        """Import a generated image with its entity, reference role, and provenance atomically."""
        entity_id = self._require(entity_id, "Entity")
        reference_role = self._require(reference_role, "Reference role")
        if reference_role not in ASSET_ROLES:
            raise EntityLibraryServiceError(f"Invalid reference role: {reference_role}")
        if not self.repository.fetchone("SELECT entity_id FROM entities WHERE entity_id=?", (entity_id,)):
            raise EntityLibraryServiceError(f"Entity not found: {entity_id}")
        mime_type = str(mime_type or "").split(";")[0].strip().lower()
        if mime_type not in IMAGE_TYPES or not data:
            raise EntityLibraryServiceError("Choose a non-empty PNG, JPEG, WEBP, or GIF image.")
        checksum = hashlib.sha256(data).hexdigest()
        origin_key = f"imagegen:{checksum}"
        existing = self.repository.fetchone("SELECT asset_id FROM assets WHERE origin='imagegen' AND checksum=?", (checksum,))
        if existing:
            return {"asset": self.get_asset(existing["asset_id"]), "duplicate": True}
        asset = self.import_asset(
            label, mime_type, data, origin="imagegen", origin_key=origin_key,
            entity_ids=[entity_id], entity_role=reference_role,
            prompt=prompt, negative_prompt=negative_prompt,
            provenance_details={"source": "local_image_generation", "details": str(provenance or "").strip()},
        )
        return {"asset": asset, "duplicate": False}

    def register_locked_pipeline_image(self, source: Path, *, label: str, pipeline: str, character: str, phase: str, checksum: str,
                                       costume: str = "", view: str = "", reference_key: str = "") -> dict:
        """Publish one local candidate through the same receipt-backed transaction as a chain."""
        operation_id = uuid4().hex
        result = self.register_locked_pipeline_images([{
            "source": source, "label": label, "pipeline": pipeline, "character": character,
            "phase": phase, "checksum": checksum, "costume": costume, "view": view,
            "reference_key": reference_key,
        }], operation_id=operation_id)[0]
        return result

    def publication_receipt(self, operation_id: str) -> dict | None:
        return self.repository.fetchone(
            "SELECT * FROM catalog_publication_receipts WHERE operation_id=?", (operation_id,)
        )

    @staticmethod
    def _local_pipeline_origin_key(pipeline: str, character: str, phase: str, checksum: str,
                                   costume: str = "", view: str = "") -> str:
        prefix = f"local:{pipeline}:{character}:{phase}:"
        if pipeline.casefold() == "costume-dressing":
            prefix += f"{costume.casefold()}:{view.upper()}:"
        return prefix + checksum

    def identity_key_publication(self, reference_key: str) -> str | None:
        row = self.repository.fetchone(
            "SELECT asset_id FROM assets WHERE origin='pipeline' AND origin_key=? AND status='approved'",
            (reference_key,),
        )
        return row["asset_id"] if row else None

    def publish_identity_key(self, key, source: Path, reference_key: str, *,
                             operation_id: str, before_commit) -> str:
        """Commit the current crop, its source evidence and its stable Inventory binding."""
        from zet.services.workflow_storage import validate_image

        source = self.path_service.resolve_served_path(source)
        library_root = Path(self.path_service.config.base_library_path).resolve()
        if not source.is_relative_to(library_root) or not source.is_file():
            raise EntityLibraryServiceError("The saved Identity Key image is unavailable in this universe.")
        data = source.read_bytes()
        validate_image(data)
        width, height = self._dimensions(data, "image/png")
        if not width or not height:
            raise EntityLibraryServiceError("The saved Identity Key must be a PNG image.")
        checksum = hashlib.sha256(data).hexdigest()
        label = f"{key.character} {key.phase} IDKEY {key.label}"
        stamp = _now()
        with self.repository.transaction() as connection:
            current = connection.execute(
                "SELECT asset_id,status FROM assets WHERE origin='pipeline' AND origin_key=?", (reference_key,)
            ).fetchone()
            if before_commit is not None and (not current or current["status"] != "approved"):
                raise EntityLibraryServiceError("The Identity Key's Inventory lock changed. Reload and try again.")
            asset_id = current["asset_id"] if current else str(uuid4())
            owner = self.lock_owner("identity", reference_key)
            connection.execute(
                """INSERT INTO assets(asset_id,label,checksum,file_name,mime_type,width,height,origin,origin_key,
                   status,notes,created_at,updated_at,lock_owner,lock_candidate,lock_path)
                   VALUES(?,?,?,?,?,?,?,'pipeline',?,'approved',?,?,?,?,?,?)
                   ON CONFLICT(asset_id) DO UPDATE SET label=excluded.label,checksum=excluded.checksum,
                   file_name=excluded.file_name,mime_type=excluded.mime_type,width=excluded.width,
                   height=excluded.height,status='approved',updated_at=excluded.updated_at,
                   lock_owner=excluded.lock_owner,lock_candidate=excluded.lock_candidate,lock_path=excluded.lock_path""",
                (asset_id, label, checksum, source.name, "image/png", width, height, reference_key,
                 "Locked Identity Key", stamp, stamp, owner, key.identity_key_id,
                 source.relative_to(library_root).as_posix()),
            )
            self._link_locked_character_in_transaction(connection, asset_id, key.character, key.phase, stamp)
            self._save_logical_reference(
                connection, key=reference_key, label=label, asset_id=asset_id, set_id=None, stamp=stamp,
            )
            source_asset = connection.execute(
                "SELECT asset_id FROM assets WHERE asset_id=?", (key.source_inventory_asset_id,)
            ).fetchone()
            if not key.source_inventory_asset_id and key.source_local_key and key.source_sha256:
                source_origin = self._local_pipeline_origin_key(
                    key.source_pipeline, key.character, key.phase, key.source_sha256,
                    key.source_costume or "", key.source_body_view or "",
                )
                source_asset = connection.execute(
                    "SELECT asset_id FROM assets WHERE origin='pipeline' AND origin_key=?", (source_origin,)
                ).fetchone()
            source_id = source_asset["asset_id"] if source_asset else None
            details = {
                "identity_key_id": key.identity_key_id, "character": key.character, "phase": key.phase,
                "source_asset_id": key.source_asset_id, "source_local_key": key.source_local_key,
                "source_inventory_asset_id": source_id or key.source_inventory_asset_id,
                "source_sha256": key.source_sha256,
                "source_render_mode": key.source_render_mode, "crop_percent": key.crop_percent,
                "crop_box": key.crop_box,
                "crop_mode": key.crop_mode, "source_image_size": key.source_image_size,
            }
            connection.execute(
                "DELETE FROM provenance WHERE asset_id=? AND relation_type='identity_key_crop'", (asset_id,)
            )
            connection.execute(
                """INSERT INTO provenance(provenance_id,asset_id,relation_type,source_asset_id,details_json,created_at)
                   VALUES(?,?,?,?,?,?)""",
                (str(uuid4()), asset_id, "identity_key_crop", source_id, json.dumps(details), stamp),
            )
            if before_commit is not None:
                before_commit()
                connection.execute(
                    "INSERT INTO catalog_publication_receipts(operation_id,asset_ids_json,created_at) VALUES(?,?,?)",
                    (operation_id, json.dumps([asset_id]), stamp),
                )
        return asset_id

    def unpublish_identity_key(self, reference_key: str) -> None:
        """Archive only the item owned by this Identity Key."""
        stamp = _now()
        with self.repository.transaction() as connection:
            row = connection.execute(
                "SELECT asset_id FROM assets WHERE origin='pipeline' AND origin_key=? AND status='approved'",
                (reference_key,),
            ).fetchone()
            if row:
                asset_id = row["asset_id"]
                connection.execute("UPDATE assets SET status='archived',lock_candidate=NULL,lock_path=NULL,updated_at=? WHERE asset_id=?", (stamp, asset_id))
                self._deactivate_asset_references(connection, [asset_id], stamp)

    def register_locked_pipeline_images(self, items: list[dict], *, operation_id: str,
                                       before_commit=None) -> list[dict]:
        """Stage image bytes, then publish all related metadata and a durable receipt atomically."""
        if not re.fullmatch(r"[a-f0-9]{32}", str(operation_id or "")):
            raise EntityLibraryServiceError("Invalid local publication operation ID.")
        receipt = self.publication_receipt(operation_id)
        if receipt:
            return [self.get_asset(asset_id) for asset_id in json.loads(receipt["asset_ids_json"])]
        from mimetypes import guess_type
        from zet.services.atomic_file_service import write_bytes_atomic, write_json_atomic
        from zet.services.workflow_storage import atomic_copy

        prepared = []
        for index, item in enumerate(items):
            source = Path(item["source"])
            data = source.read_bytes()
            checksum = str(item.get("checksum") or "")
            if not checksum or hashlib.sha256(data).hexdigest() != checksum:
                raise EntityLibraryServiceError("The selected image changed before it could be locked.")
            mime_type = guess_type(source.name)[0] or "image/png"
            if mime_type not in IMAGE_TYPES:
                raise EntityLibraryServiceError(f"Unsupported pipeline image type: {mime_type}")
            origin_key = self._local_pipeline_origin_key(
                str(item["pipeline"]), item["character"], item["phase"], checksum,
                str(item.get("costume") or ""), str(item.get("view") or ""),
            )
            existing = self.repository.fetchone("SELECT * FROM assets WHERE origin='pipeline' AND origin_key=?", (origin_key,))
            asset_id = existing["asset_id"] if existing else str(uuid4())
            extension = IMAGE_TYPES[mime_type]
            target = self._image_path(asset_id, existing["file_name"] if existing else extension)
            prepared.append({**item, "asset_id": asset_id, "origin_key": origin_key,
                             "mime_type": mime_type, "width": self._dimensions(data, mime_type)[0],
                             "height": self._dimensions(data, mime_type)[1],
                             "target_path": str(target), "file_was_present": target.is_file(),
                             "existing": existing, "_data": data, "_extension": extension})

        staging_root = self.images_root / ".publication-staging" / operation_id
        staging_root.mkdir(parents=True, exist_ok=True)
        try:
            for index, row in enumerate(prepared):
                staged = staging_root / f"{index}{row['_extension']}"
                write_bytes_atomic(staged, row.pop("_data"))
                row["staged_path"] = str(staged)
                row.pop("_extension")
            write_json_atomic(staging_root / "plan.json", {
                "operation_id": operation_id,
                "assets": [{key: row[key] for key in ("asset_id", "target_path", "file_was_present")} for row in prepared],
            })
        except Exception:
            import shutil
            shutil.rmtree(staging_root, ignore_errors=True)
            raise

        created_paths: list[Path] = []
        stamp = _now()
        try:
            with self.repository.transaction() as connection:
                receipt = connection.execute(
                    "SELECT asset_ids_json FROM catalog_publication_receipts WHERE operation_id=?", (operation_id,)
                ).fetchone()
                if receipt:
                    asset_ids = json.loads(receipt["asset_ids_json"])
                    if before_commit is not None:
                        raise EntityLibraryServiceError("A committed operation must be recovered before retrying publication.")
                else:
                    asset_ids = []
                    published = []
                    for row in prepared:
                        current = connection.execute(
                            "SELECT * FROM assets WHERE origin='pipeline' AND origin_key=?", (row["origin_key"],)
                        ).fetchone()
                        if current:
                            asset_id = current["asset_id"]
                            target = self._image_path(asset_id, current["file_name"])
                            if not target.is_file():
                                atomic_copy(Path(row["staged_path"]), target)
                                if not row["file_was_present"]:
                                    created_paths.append(target)
                            if current["status"] == "archived":
                                connection.execute("UPDATE assets SET status='approved',updated_at=? WHERE asset_id=?", (stamp, asset_id))
                                connection.execute("UPDATE logical_references SET status='active',updated_at=? WHERE asset_id=? AND status='inactive'", (stamp, asset_id))
                            if not current["prompt"] and row.get("prompt"):
                                connection.execute("UPDATE assets SET prompt=?,updated_at=? WHERE asset_id=?",
                                                   (str(row["prompt"]), stamp, asset_id))
                        else:
                            asset_id = row["asset_id"]
                            target = Path(row["target_path"])
                            atomic_copy(Path(row["staged_path"]), target)
                            created_paths.append(target)
                            connection.execute(
                                "INSERT INTO assets(asset_id,label,checksum,file_name,mime_type,width,height,origin,origin_key,status,notes,prompt,negative_prompt,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                                (asset_id, str(row.get("label") or ""), row["checksum"], target.name,
                                 row["mime_type"], row["width"], row["height"], "pipeline", row["origin_key"],
                                 "approved", "Locked local pipeline image", str(row.get("prompt") or ""), "", stamp, stamp),
                            )
                        if str(row["pipeline"]).casefold() == "costume-dressing" and row.get("costume") and row.get("view"):
                            self._classify_costume_image_in_transaction(
                                connection, asset_id, character=str(row["character"]), phase=str(row["phase"]),
                                costume=str(row["costume"]), view=str(row["view"]),
                                reference_key=str(row.get("reference_key") or ""), stamp=stamp,
                            )
                        else:
                            self._link_locked_character_in_transaction(
                                connection, asset_id, str(row["character"]), str(row["phase"]), stamp,
                            )
                        pilot = row.get("prompt_generator")
                        if isinstance(pilot, dict):
                            details = {
                                "source": "prompt_generator_pilot",
                                "rendering_mode": str(pilot.get("rendering_mode") or ""),
                                "session_id": str(pilot.get("session_id") or ""),
                                "packet_hash": str(pilot.get("packet_hash") or ""),
                                "round_id": str(pilot.get("round_id") or ""),
                                "attempt_id": str(pilot.get("attempt_id") or ""),
                                "prompt": str(pilot.get("prompt") or ""),
                                "preset": str(pilot.get("preset") or ""),
                                "seed": pilot.get("seed"),
                                "model": str(pilot.get("model") or ""),
                                "criteria": list(pilot.get("criteria") or []),
                                "references": [{key: ref.get(key) for key in
                                    ("id", "role", "prompt_role", "source_view", "label", "sha256", "render_index", "candidate_id", "view", "tag")}
                                    for ref in pilot.get("references", [])],
                            }
                            prior = connection.execute(
                                "SELECT 1 FROM provenance WHERE asset_id=? AND relation_type='generated_from' AND details_json LIKE ? LIMIT 1",
                                (asset_id, f'%"attempt_id": "{details["attempt_id"]}"%'),
                            ).fetchone()
                            if not prior:
                                connection.execute(
                                    "INSERT INTO provenance(provenance_id,asset_id,relation_type,details_json,created_at) VALUES(?,?,?,?,?)",
                                    (str(uuid4()), asset_id, "generated_from", json.dumps(details, ensure_ascii=False), stamp),
                                )
                        asset_ids.append(asset_id)
                        logical_reference = None
                        if str(row["pipeline"]).casefold() == "costume-dressing" and row.get("costume") and row.get("view"):
                            reference_key = str(row.get("reference_key") or self.logical_costume_reference_key(
                                str(row["character"]), str(row["phase"]),
                                str(row["costume"]).replace("_", " ").strip(),
                                str(row["view"]).replace("_", " ").strip(),
                            ))
                            ref = connection.execute("SELECT reference_key,label,set_id,status FROM logical_references WHERE reference_key=?", (reference_key,)).fetchone()
                            logical_reference = dict(ref) if ref else None
                        published.append({"asset_id": asset_id, "image_path": str(target),
                                          "logical_reference": logical_reference})
                    connection.execute(
                        "INSERT INTO catalog_publication_receipts(operation_id,asset_ids_json,created_at) VALUES(?,?,?)",
                        (operation_id, json.dumps(asset_ids), stamp),
                    )
                    if before_commit is not None:
                        before_commit(published)
            import shutil
            shutil.rmtree(staging_root, ignore_errors=True)
        except Exception:
            if not self.publication_receipt(operation_id):
                for path in created_paths:
                    path.unlink(missing_ok=True)
                import shutil
                shutil.rmtree(staging_root, ignore_errors=True)
            raise
        return [self.get_asset(asset_id) for asset_id in asset_ids]

    @staticmethod
    def _link_locked_character_in_transaction(connection, asset_id: str, character: str, phase: str, stamp: str) -> None:
        entity = connection.execute("SELECT entity_id FROM entities WHERE lower(name)=lower(?) AND entity_type='character'", (character,)).fetchone()
        entity_id = entity["entity_id"] if entity else str(uuid4())
        if not entity:
            connection.execute("INSERT INTO entities VALUES(?,?,?,?,?,?,?)", (entity_id, character, "character", "", "active", stamp, stamp))
        variant = connection.execute("SELECT variant_id FROM variants WHERE entity_id=? AND lower(name)=lower(?) AND variant_type='life_stage'", (entity_id, phase)).fetchone()
        variant_id = variant["variant_id"] if variant else str(uuid4())
        if not variant:
            connection.execute("INSERT INTO variants VALUES(?,?,?,?,?,?,?)", (variant_id, entity_id, phase, "life_stage", "", stamp, stamp))
        connection.execute("INSERT OR IGNORE INTO asset_entities(asset_id,entity_id,variant_id,role) VALUES(?,?,?,?)", (asset_id, entity_id, variant_id, "primary_subject"))

    def _classify_costume_image_in_transaction(self, connection, asset_id: str, *, character: str,
                                               phase: str, costume: str, view: str,
                                               reference_key: str, stamp: str) -> None:
        costume = costume.replace("_", " ").strip()
        view = view.replace("_", " ").strip()
        label = " · ".join(value for value in (character, phase, costume, view.title()) if value)
        character_row = connection.execute("SELECT entity_id FROM entities WHERE lower(name)=lower(?) AND entity_type='character'", (character,)).fetchone()
        character_id = character_row["entity_id"] if character_row else str(uuid4())
        if not character_row:
            connection.execute("INSERT INTO entities VALUES(?,?,?,?,?,?,?)", (character_id, character, "character", "", "active", stamp, stamp))
        costume_row = connection.execute("SELECT entity_id FROM entities WHERE lower(name)=lower(?) AND entity_type='costume'", (costume,)).fetchone()
        costume_id = costume_row["entity_id"] if costume_row else str(uuid4())
        if costume and not costume_row:
            connection.execute("INSERT INTO entities VALUES(?,?,?,?,?,?,?)", (costume_id, costume, "costume", "", "active", stamp, stamp))
        variant = connection.execute("SELECT variant_id FROM variants WHERE entity_id=? AND lower(name)=lower(?) AND variant_type='life_stage'", (character_id, phase)).fetchone()
        variant_id = variant["variant_id"] if variant else str(uuid4())
        if not variant:
            connection.execute("INSERT INTO variants VALUES(?,?,?,?,?,?,?)", (variant_id, character_id, phase, "life_stage", "", stamp, stamp))
        connection.execute("INSERT OR IGNORE INTO asset_entities(asset_id,entity_id,variant_id,role) VALUES(?,?,?,?)", (asset_id, character_id, variant_id, "primary_subject"))
        if costume:
            connection.execute("INSERT OR IGNORE INTO asset_entities(asset_id,entity_id,variant_id,role) VALUES(?,?,?,?)", (asset_id, costume_id, None, "worn_costume"))
        for namespace, value in (("pipeline", "costume-dressing"), ("view", view)):
            if not value:
                continue
            facet = connection.execute("SELECT facet_id FROM facets WHERE namespace=? AND lower(value)=lower(?)", (namespace, value)).fetchone()
            facet_id = facet["facet_id"] if facet else str(uuid4())
            if not facet:
                connection.execute("INSERT INTO facets VALUES(?,?,?,?)", (facet_id, namespace, value, 1))
            connection.execute("INSERT OR IGNORE INTO asset_facets(asset_id,facet_id) VALUES(?,?)", (asset_id, facet_id))
        connection.execute("UPDATE assets SET label=?,updated_at=? WHERE asset_id=?", (label, stamp, asset_id))
        key = reference_key or self.logical_costume_reference_key(character, phase, costume, view)
        existing = connection.execute("SELECT label,asset_id,status FROM logical_references WHERE reference_key=?", (key,)).fetchone()
        if not existing or existing["label"] != label or existing["asset_id"] != asset_id or existing["status"] != "active":
            self._save_logical_reference(connection, key=key, label=label, asset_id=asset_id,
                                         set_id=None, stamp=stamp, allow_reassign=True)

    @staticmethod
    def logical_costume_reference_key(character: str, phase: str, costume: str, view: str) -> str:
        def part(value: str) -> str:
            return re.sub(r"[^a-z0-9]+", "-", str(value or "").casefold()).strip("-")
        return ".".join((part(character), part(phase), "costume-dressing", part(costume), part(view)))

    def classify_costume_image(self, asset_id: str, *, character: str, phase: str, costume: str, view: str,
                               reference_key: str = "", preserve_active_reference: bool = False) -> dict:
        """Classify a locked costume image and point its stable reference at it."""
        costume = str(costume or "").replace("_", " ").strip()
        view = str(view or "").replace("_", " ").strip()
        label = " · ".join(value for value in (character, phase, costume, view.title()) if value)
        stamp = _now()
        with self.repository.transaction() as connection:
            asset = connection.execute("SELECT asset_id,label FROM assets WHERE asset_id=?", (asset_id,)).fetchone()
            if not asset:
                raise EntityLibraryServiceError(f"Image asset not found: {asset_id}")
            names = ((character, "character", "primary_subject"), (costume, "costume", "worn_costume"))
            variant_id = None
            for name, entity_type, role in names:
                if not name:
                    continue
                entity = connection.execute("SELECT entity_id FROM entities WHERE lower(name)=lower(?) AND entity_type=?", (name, entity_type)).fetchone()
                entity_id = entity["entity_id"] if entity else str(uuid4())
                if not entity:
                    connection.execute("INSERT INTO entities VALUES(?,?,?,?,?,?,?)", (entity_id, name, entity_type, "", "active", stamp, stamp))
                if entity_type == "character":
                    variant = connection.execute("SELECT variant_id FROM variants WHERE entity_id=? AND lower(name)=lower(?) AND variant_type='life_stage'", (entity_id, phase)).fetchone()
                    variant_id = variant["variant_id"] if variant else str(uuid4())
                    if not variant:
                        connection.execute("INSERT INTO variants VALUES(?,?,?,?,?,?,?)", (variant_id, entity_id, phase, "life_stage", "", stamp, stamp))
                connection.execute("INSERT OR IGNORE INTO asset_entities(asset_id,entity_id,variant_id,role) VALUES(?,?,?,?)", (asset_id, entity_id, variant_id if entity_type == "character" else None, role))
            for namespace, value in (("pipeline", "costume-dressing"), ("view", view)):
                if not value:
                    continue
                facet = connection.execute("SELECT facet_id FROM facets WHERE namespace=? AND lower(value)=lower(?)", (namespace, value)).fetchone()
                facet_id = facet["facet_id"] if facet else str(uuid4())
                if not facet:
                    connection.execute("INSERT INTO facets VALUES(?,?,?,?)", (facet_id, namespace, value, 1))
                connection.execute("INSERT OR IGNORE INTO asset_facets(asset_id,facet_id) VALUES(?,?)", (asset_id, facet_id))
            if asset["label"] != label:
                connection.execute("UPDATE assets SET label=?,updated_at=? WHERE asset_id=?", (label, stamp, asset_id))
        key = reference_key or self.logical_costume_reference_key(character, phase, costume, view)
        current_reference = self.repository.fetchone("SELECT label,asset_id,status FROM logical_references WHERE reference_key=?", (key,))
        if not current_reference:
            self.save_logical_reference({"reference_key": key, "label": label, "asset_id": asset_id})
        elif not preserve_active_reference and (
            current_reference["label"] != label
            or current_reference["asset_id"] != asset_id
            or current_reference["status"] != "active"
        ):
            self.save_logical_reference({"reference_key": key, "label": label, "asset_id": asset_id})
        return self.get_asset(asset_id)

    def backfill_costume_references(self, *, dry_run: bool = True) -> dict:
        """Classify current costume locks and migrate scene tags that name an exact slot."""
        root = Path(self.path_service.config.base_library_path)
        slots: dict[tuple[str, str, str, str], dict] = {}
        assets = scenes = 0
        for store_path in (root / "_state" / "LocalAssets").glob("*/*/local_assets.json"):
            character, phase = store_path.parent.parent.name, store_path.parent.name
            try:
                data = json.loads(store_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            for local_key, record in (data.get("assets") or {}).items():
                if (str(record.get("pipeline") or "").casefold() != "costume-dressing"
                        or not record.get("locked") or record.get("stale")):
                    continue
                costume, view = str(record.get("qualifier") or ""), str(record.get("view") or "")
                asset_id = str(record.get("entity_library_asset_id") or "")
                if not costume or not view or not asset_id:
                    continue
                slot = (character.casefold(), phase.casefold(), costume.replace("_", " ").casefold(), view.replace("_", " ").casefold())
                key = str(record.get("reference_key") or self.logical_costume_reference_key(character, phase, costume, view))
                slots[slot] = {"character": character, "phase": phase, "costume": costume, "view": view,
                               "asset_id": asset_id, "reference_key": key, "store_path": store_path,
                               "local_key": local_key, "record": record}
                if not dry_run:
                    self.classify_costume_image(asset_id, character=character, phase=phase, costume=costume,
                                                view=view, reference_key=key, preserve_active_reference=True)
                    if record.get("reference_key") != key:
                        from zet.services.atomic_file_service import write_json_atomic
                        record["reference_key"] = key
                        write_json_atomic(store_path, data)
                assets += 1

        def target_for(tag: str, asset_id: str = "") -> dict | None:
            if asset_id:
                matches = [slot for slot in slots.values() if slot["asset_id"] == asset_id]
                return matches[0] if len(matches) == 1 else None
            raw = tag.strip().removeprefix("{{").removesuffix("}}")
            parts = raw.split(":")
            if len(parts) >= 4 and parts[0] == "LOCAL":
                local_key = ":".join(parts[3:]).casefold()
                return next((slot for slot in slots.values() if slot["local_key"].casefold() == local_key
                             and slot["character"].casefold() == parts[1].casefold()
                             and slot["phase"].casefold() == parts[2].casefold()), None)
            if len(parts) == 5 and parts[0] == "ASSET":
                character, phase = parts[1], parts[2]
                descriptors = [part.strip() for part in parts[4].split("|")]
                if len(descriptors) < 3 or "costume" not in descriptors[0].casefold():
                    return None
                view_token = re.sub(r"[^a-z0-9]+", "", descriptors[1].casefold())
                matches = [slot for slot in slots.values()
                           if slot["character"].casefold() == character.casefold()
                           and slot["phase"].casefold() == phase.casefold()
                           and slot["costume"].replace("_", " ").casefold() == descriptors[2].replace("_", " ").casefold()
                           and re.sub(r"[^a-z0-9]+", "", slot["view"].casefold()) == view_token]
                return matches[0] if len(matches) == 1 else None
            return None

        changed = []
        for scene_path in (root / "Stories").glob("*/*.scene.json"):
            try:
                document = json.loads(scene_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            updated = copy.deepcopy(document)
            count = 0
            for element in updated.get("scene_elements", []):
                for reference in element.get("reference_images", []):
                    tag = str(reference.get("tag") or "")
                    target = target_for(tag, str(reference.get("asset_id") or "")) if tag or reference.get("asset_id") else None
                    if not target:
                        continue
                    if element.get("character") and str(element["character"]).casefold() != target["character"].casefold():
                        continue
                    if element.get("phase") and str(element["phase"]).casefold() != target["phase"].casefold():
                        continue
                    if element.get("costume") and str(element["costume"]).replace("_", " ").casefold() != target["costume"].replace("_", " ").casefold():
                        continue
                    reference.pop("tag", None)
                    reference.pop("asset_id", None)
                    reference["reference_key"] = target["reference_key"]
                    count += 1
            if count:
                changed.append((scene_path, updated, count))
                scenes += count
        if not dry_run:
            for path, document, _ in changed:
                backup_dir = path.parent / "_backup"
                backup_dir.mkdir(exist_ok=True)
                stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
                shutil.copy2(path, backup_dir / f"{path.stem}.{stamp}.json")
                from zet.services.atomic_file_service import write_json_atomic
                with self.image_usages.mutation(path):
                    write_json_atomic(path, document)
        return {"dry_run": dry_run, "costume_images": assets, "scene_references": scenes,
                "scenes_changed": len(changed)}

    @staticmethod
    def _link_assets(connection, asset_id: str, entity_ids: list[str], set_ids: list[str], *, entity_role: str = "depicted_subject") -> None:
        for entity_id in entity_ids:
            connection.execute("INSERT OR IGNORE INTO asset_entities(asset_id,entity_id,role) VALUES(?,?,?)", (asset_id, entity_id, entity_role))
        for order, set_id in enumerate(set_ids):
            connection.execute("INSERT OR IGNORE INTO reference_set_assets(set_id,asset_id,role,sort_order) VALUES(?,?,?,?)", (set_id, asset_id, "member", order))

    @staticmethod
    def replacement_info(row: dict, *, available: bool = True) -> dict:
        version = hashlib.sha256(json.dumps(dict(row), sort_keys=True).encode()).hexdigest()
        reason = ("Change this image's lock in its owning workflow." if row.get("lock_owner") or row["origin"] == "pipeline"
                  else "Archived images cannot be replaced." if row["status"] == "archived"
                  else "The current image is unavailable." if not available else "")
        return {"allowed": not reason, "reason": reason, "version": version}

    def replace_asset(self, asset_id: str, mime_type: str, data: bytes, *,
                      expected_version: str, operation_id: str, source: str = "upload") -> dict:
        if source not in {"upload", "clipboard"}:
            raise EntityLibraryServiceError("Choose a file or clipboard replacement.")
        return self._replace_image(asset_id, mime_type, data, expected_version=expected_version,
                                   operation_id=operation_id, source=source)

    def apply_generated_image(self, asset_id: str, expected_version: str, mime_type: str, data: bytes,
                              prompt: str, negative_prompt: str, request_id: str, result_index: int, *,
                              operation_id: str, production: dict) -> dict:
        return self._replace_image(
            asset_id, mime_type, data, expected_version=expected_version, operation_id=operation_id,
            source="image_generation", production={**production, "request_id": request_id,
                "result_index": result_index, "prompt": prompt, "negative_prompt": negative_prompt})

    def _replace_image(self, asset_id: str, mime_type: str, data: bytes, *, expected_version: str,
                       operation_id: str, source: str, production: dict | None = None) -> dict:
        from base64 import b64decode
        from io import BytesIO
        from PIL import Image
        from zet.services.atomic_file_service import write_bytes_atomic

        if (not isinstance(asset_id, str) or not isinstance(expected_version, str)
                or not re.fullmatch(r"[0-9a-f]{64}", expected_version)
                or not isinstance(operation_id, str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,128}", operation_id)):
            raise EntityLibraryServiceError("Review the replacement before confirming it.")
        mime_type = str(mime_type or "").split(";", 1)[0].strip().lower()
        if not data or len(data) > 20 * 1024 * 1024 or mime_type not in IMAGE_TYPES:
            raise EntityLibraryServiceError("Choose a PNG, JPEG, WEBP, or GIF image of 20 MiB or smaller.")
        try:
            with Image.open(BytesIO(data)) as image:
                if Image.MIME.get(image.format) != mime_type:
                    raise ValueError("The image format does not match its content type.")
                width, height = image.size
                image.verify()
        except (OSError, ValueError, SyntaxError) as exc:
            raise EntityLibraryServiceError("Choose a valid, complete replacement image.") from exc
        checksum = hashlib.sha256(data).hexdigest()
        fingerprint = hashlib.sha256(json.dumps({"asset_id": asset_id, "expected_version": expected_version,
            "checksum": checksum, "mime_type": mime_type, "source": source, "production": production},
            sort_keys=True).encode()).hexdigest()
        receipt_id = "replacement:" + operation_id
        staged = []
        try:
            with self.repository.transaction() as connection:
                row = connection.execute("SELECT * FROM assets WHERE asset_id=?", (asset_id,)).fetchone()
                if row is None:
                    raise ImageReplacementConflict("The target image was removed. Choose another image.")
                current = dict(row)
                path = self._asset_path(current)
                info = self.replacement_info(current, available=path is not None and path.is_file())
                receipt = connection.execute("SELECT details_json FROM provenance WHERE provenance_id=?", (receipt_id,)).fetchone()
                if receipt:
                    saved = json.loads(receipt["details_json"])
                    if saved.get("fingerprint") != fingerprint:
                        raise ImageReplacementConflict("This replacement was already submitted with different inputs. Review it again.")
                    if not info["allowed"] or saved["after_version"] != info["version"]:
                        raise ImageReplacementConflict("This replacement was already applied, but the image has changed since. Review the current image.")
                else:
                    if not info["allowed"]:
                        raise ImageReplacementConflict(info["reason"])
                    if expected_version != info["version"]:
                        raise ImageReplacementConflict("The target image changed. Refresh its preview and confirm again.")
                    revision = f"{asset_id}_{checksum}_{uuid4().hex}{IMAGE_TYPES[mime_type]}"
                    target = self.images_root / revision
                    staged.append(target)
                    write_bytes_atomic(target, data)
                    captured = copy.deepcopy(production)
                    if captured:
                        payload = captured.get("render_payload") or {}
                        for index, reference in enumerate(payload.get("reference_images") or []):
                            encoded = reference.get("image", "")
                            if not encoded:
                                continue
                            contents = b64decode(encoded.split(",", 1)[-1], validate=True)
                            reference_path = self.images_root / f"{target.stem}_reference_{index + 1}.image"
                            staged.append(reference_path)
                            write_bytes_atomic(reference_path, contents)
                            reference.pop("image")
                            reference["image_file"] = reference_path.relative_to(
                                Path(self.path_service.config.base_library_path)).as_posix()
                            reference["sha256"] = hashlib.sha256(contents).hexdigest()
                    prompt = production.get("inventory_prompts", production)["prompt"] if production is not None else current["prompt"]
                    negative = production.get("inventory_prompts", production)["negative_prompt"] if production is not None else current["negative_prompt"]
                    connection.execute(
                        "UPDATE assets SET checksum=?,file_name=?,mime_type=?,width=?,height=?,prompt=?,negative_prompt=?,"
                        "origin_key=CASE WHEN origin_key LIKE 'imagegen:%' THEN NULL ELSE origin_key END,updated_at=? WHERE asset_id=?",
                        (checksum, revision, mime_type, width, height, prompt, negative, _now(), asset_id))
                    after = dict(connection.execute("SELECT * FROM assets WHERE asset_id=?", (asset_id,)).fetchone())
                    details = {"operation_id": operation_id, "fingerprint": fingerprint, "source": source,
                               "previous": current, "production": captured,
                               "after_version": self.replacement_info(after)["version"],
                               "checksum": checksum, "file_name": revision}
                    connection.execute(
                        "INSERT INTO provenance(provenance_id,asset_id,relation_type,details_json,created_at) VALUES(?,?,?,?,?)",
                        (receipt_id, asset_id, "image_replacement", json.dumps(details), _now()))
        except Exception:
            # A failed or uncertain commit must never remove a referenced revision.
            try:
                committed = self.repository.fetchone("SELECT 1 FROM provenance WHERE provenance_id=?", (receipt_id,))
            except Exception:
                committed = True
            if not committed:
                for path in staged:
                    path.unlink(missing_ok=True)
            raise
        return self.get_asset(asset_id)

    def set_asset_status(self, asset_id: str, status: str, *, confirm_ids=None, expected_versions=None) -> dict:
        if self.repository.fetchone("SELECT 1 FROM assets WHERE asset_id=? AND lock_owner IS NOT NULL", (asset_id,)):
            raise EntityLibraryServiceError("Change the lock in its workflow.")
        if status not in ASSET_STATUSES:
            raise EntityLibraryServiceError("Invalid image status.")
        with self.repository.transaction() as connection:
            if status == "archived":
                from zet.services.image_deletion_service import confirm_image_deletion
                confirm_image_deletion(connection, [asset_id], confirm_ids, expected_versions)
            if status == "archived":
                connection.execute(
                    "UPDATE logical_references SET status='inactive',updated_at=? WHERE asset_id=? AND status='active'",
                    (_now(), asset_id),
                )
            cursor = connection.execute("UPDATE assets SET status=?,updated_at=? WHERE asset_id=?", (status, _now(), asset_id))
            if not cursor.rowcount:
                raise EntityLibraryServiceError(f"Image asset not found: {asset_id}")
        return self.get_asset(asset_id)

    def deactivate_archived_reference(self, reference_key: str, expected_asset_id: str,
                                     *, dry_run: bool = True) -> dict:
        """Deactivate one reference only while it still matches its expected archived image."""
        reference_key = self._require(reference_key, "Logical reference key")
        expected_asset_id = self._require(expected_asset_id, "Expected image asset ID")
        query = """SELECT lr.reference_key,lr.asset_id,lr.status AS reference_status,
                          a.status AS asset_status
                   FROM logical_references lr JOIN assets a ON a.asset_id=lr.asset_id
                   WHERE lr.reference_key=?"""
        if dry_run:
            row = self.repository.fetchone(query, (reference_key,))
            if not row or row["asset_id"] != expected_asset_id:
                raise EntityLibraryServiceError("Logical reference is missing or no longer has the expected image binding.")
            if row["reference_status"] == "inactive":
                return {**row, "action": "already_inactive", "dry_run": True}
            if row["reference_status"] != "active" or row["asset_status"] != "archived":
                raise EntityLibraryServiceError("Expected an active logical reference bound to an archived image.")
            return {**row, "action": "deactivate", "dry_run": True}

        stamp = _now()
        with self.repository.transaction() as connection:
            row = connection.execute(query, (reference_key,)).fetchone()
            if not row or row["asset_id"] != expected_asset_id:
                raise EntityLibraryServiceError("Logical reference is missing or no longer has the expected image binding.")
            if row["reference_status"] == "inactive":
                return {**dict(row), "action": "already_inactive", "dry_run": False}
            if row["reference_status"] != "active" or row["asset_status"] != "archived":
                raise EntityLibraryServiceError("Expected an active logical reference bound to an archived image.")
            connection.execute(
                "UPDATE logical_references SET status='inactive',updated_at=? "
                "WHERE reference_key=? AND asset_id=? AND status='active'",
                (stamp, reference_key, expected_asset_id),
            )
        return {**dict(row), "reference_status": "inactive", "action": "deactivated", "dry_run": False}

    @staticmethod
    def _upsert_descriptor(connection, owner_type: str, owner_id: str, descriptor_type: str,
                           text: str, stamp: str) -> dict:
        existing = connection.execute(
            "SELECT descriptor_id,priority,enabled,created_at FROM descriptors "
            "WHERE owner_type=? AND owner_id=? AND descriptor_type=?",
            (owner_type, owner_id, descriptor_type),
        ).fetchone()
        descriptor_id = existing["descriptor_id"] if existing else str(uuid4())
        priority = existing["priority"] if existing else 0
        enabled = existing["enabled"] if existing else 1
        created_at = existing["created_at"] if existing else stamp
        if existing:
            connection.execute(
                "UPDATE descriptors SET text=?,enabled=1,updated_at=? WHERE descriptor_id=?",
                (text, stamp, descriptor_id),
            )
        else:
            connection.execute(
                """INSERT INTO descriptors
                   (descriptor_id,owner_type,owner_id,descriptor_type,text,priority,enabled,created_at,updated_at)
                   VALUES(?,?,?,?,?,?,?,?,?)""",
                (descriptor_id, owner_type, owner_id, descriptor_type, text, priority, enabled, created_at, stamp),
            )
        return dict(connection.execute("SELECT * FROM descriptors WHERE descriptor_id=?", (descriptor_id,)).fetchone())

    @staticmethod
    def _save_logical_reference(connection, *, key: str, label: str, asset_id: str,
                                 set_id: str | None, stamp: str, allow_reassign: bool = False,
                                 status: str = "active") -> dict:
        if status not in {"active", "inactive"}:
            raise EntityLibraryServiceError("Invalid logical reference status.")
        target = connection.execute("SELECT status FROM assets WHERE asset_id=?", (asset_id,)).fetchone()
        if not target:
            raise EntityLibraryServiceError(f"Image asset not found: {asset_id}")
        if status == "active" and target["status"] == "archived":
            raise EntityLibraryServiceError("An archived image cannot have an active logical reference.")
        existing = connection.execute(
            "SELECT * FROM logical_references WHERE reference_key=?", (key,)
        ).fetchone()
        if existing and existing["asset_id"] not in (None, asset_id) and not allow_reassign:
            raise EntityLibraryServiceError(f"Reference key is already assigned to another image: {key}")
        resolved_set_id = set_id if set_id is not None else (existing["set_id"] if existing else None)
        connection.execute(
            """INSERT INTO logical_references(reference_key,label,asset_id,set_id,status,updated_at)
               VALUES(?,?,?,?,?,?) ON CONFLICT(reference_key) DO UPDATE SET
               label=excluded.label,asset_id=excluded.asset_id,set_id=excluded.set_id,
               status=excluded.status,updated_at=excluded.updated_at""",
            (key, label, asset_id, resolved_set_id, status, stamp),
        )
        result = dict(connection.execute(
            "SELECT * FROM logical_references WHERE reference_key=?", (key,)
        ).fetchone())
        if asset_id:
            connection.execute(
                "UPDATE assets SET preferred_reference_key=? "
                "WHERE asset_id=? AND preferred_reference_key IS NULL",
                (key, asset_id),
            )
        if existing and existing["asset_id"] and existing["asset_id"] != asset_id:
            preferred = connection.execute(
                "SELECT preferred_reference_key FROM assets WHERE asset_id=?", (existing["asset_id"],)
            ).fetchone()
            if preferred and preferred["preferred_reference_key"] == key:
                EntityLibraryService._fallback_preferred_reference(connection, existing["asset_id"], stamp)
        elif existing and existing["asset_id"] == asset_id and result["status"] != "active":
            preferred = connection.execute(
                "SELECT preferred_reference_key FROM assets WHERE asset_id=?", (asset_id,)
            ).fetchone()
            if preferred and preferred["preferred_reference_key"] == key:
                EntityLibraryService._fallback_preferred_reference(connection, asset_id, stamp)
        return result

    @staticmethod
    def _fallback_preferred_reference(connection, asset_id: str, stamp: str) -> None:
        reference = connection.execute(
            "SELECT reference_key FROM logical_references WHERE asset_id=? AND status='active' "
            "ORDER BY reference_key LIMIT 1", (asset_id,),
        ).fetchone()
        connection.execute(
            "UPDATE assets SET preferred_reference_key=?,updated_at=? WHERE asset_id=?",
            (reference["reference_key"] if reference else None, stamp, asset_id),
        )

    def update_asset(self, asset_id: str, data: dict) -> dict:
        current = self.get_asset(asset_id)
        stamp = _now()
        label = str(data.get("label", current["label"]) or "").strip()
        notes = str(data.get("notes", current["notes"]) or "").strip()
        status = str(data.get("status", current["status"]) or "").strip()
        if not label:
            raise EntityLibraryServiceError("Image label is required.")
        if status not in ASSET_STATUSES:
            raise EntityLibraryServiceError("Invalid image status.")
        reference_key = None
        if "preferred_reference_key" in data:
            reference_key = str(data.get("preferred_reference_key") or "").strip()
            if reference_key and not re.fullmatch(r"[a-z0-9][a-z0-9._-]*", reference_key):
                raise EntityLibraryServiceError(
                    "Logical reference keys use lowercase letters, numbers, dots, underscores, and hyphens."
                )
        descriptors = data.get("descriptors")
        if descriptors is not None and not isinstance(descriptors, dict):
            raise EntityLibraryServiceError("Descriptors must be an object.")
        descriptor_types = {"prompt_identity", "prompt_costume"}
        if descriptors and set(descriptors) - descriptor_types:
            raise EntityLibraryServiceError("Unsupported image descriptor type.")
        facets = data.get("facets")
        if facets is not None:
            if not isinstance(facets, list):
                raise EntityLibraryServiceError("Facets must be a list.")
            facets = [{
                "namespace": self._require(item.get("namespace"), "Facet namespace"),
                "value": self._require(item.get("value"), "Facet value"),
                "controlled": bool(item.get("controlled", True)),
            } for item in facets]
        requested_prompt = str(data.get("prompt", current.get("prompt", "")) or "").strip()
        requested_negative = str(data.get("negative_prompt", current.get("negative_prompt", "")) or "").strip()
        with self.repository.transaction() as connection:
            fresh = connection.execute("SELECT * FROM assets WHERE asset_id=?", (asset_id,)).fetchone()
            if fresh is None:
                raise EntityLibraryServiceError(f"Image asset not found: {asset_id}")
            has_usages = bool(connection.execute(
                """SELECT 1 FROM asset_usages u LEFT JOIN logical_references lr
                   ON lr.reference_key=u.reference_key WHERE u.status='current'
                   AND (u.asset_id=? OR (u.asset_id IS NULL AND lr.asset_id=?)) LIMIT 1""", (asset_id, asset_id),
            ).fetchone())
            active_references = bool(connection.execute(
                "SELECT 1 FROM logical_references WHERE asset_id=? AND status='active' LIMIT 1",
                (asset_id,),
            ).fetchone())
            if fresh["lock_owner"] and status != "approved":
                raise EntityLibraryServiceError("Unlock this image in its workflow first.")
            if fresh["status"] == "approved" and status not in {"approved", "archived"}:
                if has_usages or active_references:
                    raise EntityLibraryServiceError(
                        "Resolve current consumers and preferred references before changing this image from approved status."
                    )
            if status == "archived" and fresh["status"] != "archived":
                from zet.services.image_deletion_service import confirm_image_deletion
                confirm_image_deletion(connection, [asset_id], data.get("confirm_ids"), data.get("expected_versions"))
            if reference_key:
                collision = connection.execute(
                    "SELECT asset_id FROM logical_references WHERE reference_key=?", (reference_key,)
                ).fetchone()
                if collision and collision["asset_id"] not in (None, asset_id):
                    raise EntityLibraryServiceError(
                        f"Reference key is already assigned to another image: {reference_key}"
                    )
            connection.execute(
                """UPDATE assets SET label=?,notes=?,status=?,rating=?,prompt=?,negative_prompt=?,updated_at=?
                   WHERE asset_id=?""",
                (label, notes, status, data.get("rating", current["rating"]), requested_prompt,
                 requested_negative, stamp, asset_id),
            )
            if "entity_links" in data:
                existing_links = {(item["entity_id"], item["role"]): item for item in current["entities"]}
                connection.execute("DELETE FROM asset_entities WHERE asset_id=?", (asset_id,))
                for link in data.get("entity_links") or []:
                    if isinstance(link, str):
                        link = {"entity_id": link}
                    previous = next((value for (entity_id, _), value in existing_links.items()
                                     if entity_id == link.get("entity_id")), {})
                    role = str(link.get("role") or previous.get("role") or "depicted_subject")
                    if role not in ASSET_ROLES:
                        raise EntityLibraryServiceError(f"Invalid asset relationship role: {role}")
                    connection.execute(
                        "INSERT INTO asset_entities(asset_id,entity_id,variant_id,role) VALUES(?,?,?,?)",
                        (asset_id, link["entity_id"], link.get("variant_id") or previous.get("variant_id") or None, role),
                    )
            if "set_ids" in data:
                existing_sets = {item["set_id"]: item for item in current["sets"]}
                connection.execute("DELETE FROM reference_set_assets WHERE asset_id=?", (asset_id,))
                for order, set_id in enumerate(data.get("set_ids") or []):
                    previous = existing_sets.get(set_id, {})
                    connection.execute(
                        "INSERT INTO reference_set_assets(set_id,asset_id,role,sort_order) VALUES(?,?,?,?)",
                        (set_id, asset_id, previous.get("role", "member"), previous.get("sort_order", order)),
                    )
            if facets is not None:
                connection.execute("DELETE FROM asset_facets WHERE asset_id=?", (asset_id,))
                for facet in facets:
                    found = connection.execute(
                        "SELECT facet_id FROM facets WHERE namespace=? AND value=?",
                        (facet["namespace"], facet["value"]),
                    ).fetchone()
                    facet_id = found["facet_id"] if found else str(uuid4())
                    if not found:
                        connection.execute(
                            "INSERT INTO facets VALUES(?,?,?,?)",
                            (facet_id, facet["namespace"], facet["value"], int(facet["controlled"])),
                        )
                    connection.execute("INSERT INTO asset_facets VALUES(?,?)", (asset_id, facet_id))
            if "tags" in data:
                connection.execute("DELETE FROM asset_tags WHERE asset_id=?", (asset_id,))
                for tag in sorted({str(value).strip() for value in data.get("tags") or [] if str(value).strip()}):
                    connection.execute("INSERT INTO asset_tags VALUES(?,?)", (asset_id, tag))
            for descriptor_type, text in (descriptors or {}).items():
                self._upsert_descriptor(connection, "asset", asset_id, descriptor_type, str(text or "").strip(), stamp)
            if reference_key:
                set_ids = data.get("set_ids", [item["set_id"] for item in current["sets"]])
                self._save_logical_reference(
                    connection, key=reference_key, label=label, asset_id=asset_id,
                    set_id=(set_ids[0] if set_ids else None), stamp=stamp,
                    status="inactive" if status == "archived" else "active",
                )
            if reference_key is not None:
                connection.execute(
                    "UPDATE assets SET preferred_reference_key=? WHERE asset_id=?",
                    (reference_key, asset_id),
                )
            if status == "archived":
                connection.execute(
                    "UPDATE logical_references SET status='inactive',updated_at=? "
                    "WHERE asset_id=? AND status='active'", (stamp, asset_id),
                )
        return self.get_asset(asset_id)

    def delete_asset(self, asset_id: str, *, confirm_ids=None, expected_versions=None) -> dict:
        return self.set_asset_status(asset_id, "archived", confirm_ids=confirm_ids, expected_versions=expected_versions)

    def create_entity(self, data: dict) -> dict:
        name = self._require(data.get("name"), "Entity name")
        entity_type = str(data.get("entity_type") or "").strip()
        if entity_type not in ENTITY_TYPES:
            raise EntityLibraryServiceError("Invalid entity type.")
        entity_id, stamp = str(uuid4()), _now()
        with self.repository.transaction() as connection:
            connection.execute("INSERT INTO entities VALUES(?,?,?,?,?,?,?)", (entity_id, name, entity_type, str(data.get("description") or "").strip(), "active", stamp, stamp))
        return self.repository.fetchone("SELECT * FROM entities WHERE entity_id=?", (entity_id,)) or {}

    def list_entities(self, entity_type: str = "") -> list[dict]:
        where = " WHERE e.entity_type=?" if entity_type else ""
        params = (entity_type,) if entity_type else ()
        rows = self.repository.fetchall(
            "SELECT e.*,(SELECT count(DISTINCT ae.asset_id) FROM asset_entities ae WHERE ae.entity_id=e.entity_id) AS image_count,"
            "(SELECT count(*) FROM variants v WHERE v.entity_id=e.entity_id) AS variant_count "
            "FROM entities e" + where + " ORDER BY e.name COLLATE NOCASE", params,
        )
        descriptors = self.repository.fetchall(
            "SELECT d.* FROM descriptors d JOIN entities e ON e.entity_id=d.owner_id "
            "WHERE d.owner_type='entity'" + (" AND e.entity_type=?" if entity_type else "") +
            " ORDER BY d.owner_id,d.descriptor_type", params,
        )
        by_entity: dict[str, list[dict]] = {}
        for descriptor in descriptors:
            by_entity.setdefault(descriptor["owner_id"], []).append(descriptor)
        for row in rows:
            row["descriptors"] = by_entity.get(row["entity_id"], [])
        return rows

    def update_entity(self, entity_id: str, data: dict) -> dict:
        current = self.repository.fetchone("SELECT * FROM entities WHERE entity_id=?", (entity_id,))
        if not current:
            raise EntityLibraryServiceError(f"Entity not found: {entity_id}")
        name = self._require(data.get("name", current["name"]), "Entity name")
        with self.repository.transaction() as connection:
            connection.execute("INSERT OR IGNORE INTO entity_name_aliases VALUES(?,?,?)", (current["name"], current["entity_type"], entity_id))
            connection.execute("UPDATE entities SET name=?,description=?,updated_at=? WHERE entity_id=?", (name, str(data.get("description", current["description"]) or "").strip(), _now(), entity_id))
        return self.repository.fetchone("SELECT * FROM entities WHERE entity_id=?", (entity_id,)) or {}

    def delete_entity(self, entity_id: str) -> dict:
        current = self.repository.fetchone("SELECT * FROM entities WHERE entity_id=?", (entity_id,))
        if not current:
            raise EntityLibraryServiceError(f"Entity not found: {entity_id}")
        dependencies = self.repository.fetchall("SELECT 'image' AS kind,count(DISTINCT asset_id) AS n FROM asset_entities WHERE entity_id=? UNION ALL SELECT 'variant',count(*) FROM variants WHERE entity_id=? UNION ALL SELECT 'relationship',count(*) FROM entity_relations WHERE source_entity_id=? OR target_entity_id=?", (entity_id, entity_id, entity_id, entity_id))
        used = [f"{row['n']} {row['kind']}(s)" for row in dependencies if row["n"]]
        if used:
            raise EntityLibraryServiceError("Entity is still in use: " + ", ".join(used))
        with self.repository.transaction() as connection:
            connection.execute("DELETE FROM descriptors WHERE owner_type='entity' AND owner_id=?", (entity_id,))
            connection.execute("DELETE FROM entities WHERE entity_id=?", (entity_id,))
        return {"entity_id": entity_id, "name": current["name"]}

    def create_variant(self, entity_id: str, data: dict) -> dict:
        name = self._require(data.get("name"), "Variant name")
        variant_type = str(data.get("variant_type") or "").strip()
        if variant_type not in VARIANT_TYPES:
            raise EntityLibraryServiceError("Invalid variant type.")
        variant_id, stamp = str(uuid4()), _now()
        with self.repository.transaction() as connection:
            connection.execute("INSERT INTO variants VALUES(?,?,?,?,?,?,?)", (variant_id, entity_id, name, variant_type, str(data.get("description") or "").strip(), stamp, stamp))
        return self.repository.fetchone("SELECT * FROM variants WHERE variant_id=?", (variant_id,)) or {}

    def list_variants(self, entity_id: str = "") -> list[dict]:
        where = " WHERE v.entity_id=?" if entity_id else ""
        params = (entity_id,) if entity_id else ()
        rows = self.repository.fetchall(
            "SELECT v.*,e.name AS entity_name,(SELECT count(DISTINCT ae.asset_id) FROM asset_entities ae "
            "WHERE ae.variant_id=v.variant_id) AS image_count FROM variants v JOIN entities e USING(entity_id)" +
            where + " ORDER BY e.name COLLATE NOCASE,v.name COLLATE NOCASE", params,
        )
        descriptors = self.repository.fetchall(
            "SELECT d.* FROM descriptors d JOIN variants v ON v.variant_id=d.owner_id "
            "WHERE d.owner_type='variant'" + (" AND v.entity_id=?" if entity_id else "") +
            " ORDER BY d.owner_id,d.descriptor_type", params,
        )
        by_variant: dict[str, list[dict]] = {}
        for descriptor in descriptors:
            by_variant.setdefault(descriptor["owner_id"], []).append(descriptor)
        for row in rows:
            row["descriptors"] = by_variant.get(row["variant_id"], [])
        return rows

    def update_variant(self, variant_id: str, data: dict) -> dict:
        current = self.repository.fetchone("SELECT * FROM variants WHERE variant_id=?", (variant_id,))
        if not current:
            raise EntityLibraryServiceError(f"Variant not found: {variant_id}")
        name = self._require(data.get("name", current["name"]), "Variant name")
        with self.repository.transaction() as connection:
            connection.execute("INSERT OR IGNORE INTO variant_name_aliases VALUES(?,?,?,?)", (current["entity_id"], current["name"], current["variant_type"], variant_id))
            connection.execute("UPDATE variants SET name=?,description=?,updated_at=? WHERE variant_id=?", (name, str(data.get("description", current["description"]) or "").strip(), _now(), variant_id))
        return self.repository.fetchone("SELECT * FROM variants WHERE variant_id=?", (variant_id,)) or {}

    def delete_variant(self, variant_id: str) -> dict:
        current = self.repository.fetchone("SELECT * FROM variants WHERE variant_id=?", (variant_id,))
        if not current:
            raise EntityLibraryServiceError(f"Variant not found: {variant_id}")
        count = self.repository.fetchone("SELECT count(DISTINCT asset_id) AS n FROM asset_entities WHERE variant_id=?", (variant_id,))["n"]
        if count:
            raise EntityLibraryServiceError(f"Variant is still assigned to {count} image(s).")
        with self.repository.transaction() as connection:
            connection.execute("DELETE FROM descriptors WHERE owner_type='variant' AND owner_id=?", (variant_id,))
            connection.execute("DELETE FROM variants WHERE variant_id=?", (variant_id,))
        return {"variant_id": variant_id, "name": current["name"]}

    def create_relation(self, data: dict) -> dict:
        source, target = self._require(data.get("source_entity_id"), "Source entity"), self._require(data.get("target_entity_id"), "Target entity")
        relation = str(data.get("relation_type") or "").strip()
        if relation not in RELATION_TYPES:
            raise EntityLibraryServiceError("Invalid entity relationship type.")
        with self.repository.transaction() as connection:
            connection.execute("INSERT OR REPLACE INTO entity_relations VALUES(?,?,?,?)", (source, target, relation, str(data.get("notes") or "").strip()))
        return {"source_entity_id": source, "target_entity_id": target, "relation_type": relation}

    def list_relations(self, entity_id: str) -> list[dict]:
        return self.repository.fetchall(
            "SELECT r.*,s.name AS source_name,t.name AS target_name FROM entity_relations r JOIN entities s ON s.entity_id=r.source_entity_id JOIN entities t ON t.entity_id=r.target_entity_id WHERE source_entity_id=? OR target_entity_id=? ORDER BY relation_type,source_name,target_name",
            (entity_id, entity_id),
        )

    def delete_relation(self, source_entity_id: str, target_entity_id: str, relation_type: str) -> dict:
        with self.repository.transaction() as connection:
            cursor = connection.execute("DELETE FROM entity_relations WHERE source_entity_id=? AND target_entity_id=? AND relation_type=?", (source_entity_id, target_entity_id, relation_type))
            if not cursor.rowcount:
                raise EntityLibraryServiceError("Entity relationship not found.")
        return {"source_entity_id": source_entity_id, "target_entity_id": target_entity_id, "relation_type": relation_type}

    def create_set(self, data: dict) -> dict:
        name = self._require(data.get("name"), "Reference set name")
        set_id, stamp = str(uuid4()), _now()
        with self.repository.transaction() as connection:
            connection.execute("INSERT INTO reference_sets VALUES(?,?,?,?,?,?,?)", (set_id, name, str(data.get("set_type") or "general"), str(data.get("description") or "").strip(), data.get("entity_id") or None, stamp, stamp))
            for order, asset_id in enumerate(data.get("asset_ids") or []):
                connection.execute("INSERT INTO reference_set_assets(set_id,asset_id,role,sort_order) VALUES(?,?,?,?)", (set_id, asset_id, "member", order))
        return self.get_set(set_id)

    def update_set(self, set_id: str, data: dict) -> dict:
        name = self._require(data.get("name"), "Reference set name")
        current = self.repository.fetchone("SELECT * FROM reference_sets WHERE set_id=?", (set_id,))
        if not current:
            raise EntityLibraryServiceError(f"Reference set not found: {set_id}")
        stamp = _now()
        with self.repository.transaction() as connection:
            cursor = connection.execute(
                "UPDATE reference_sets SET name=?,set_type=?,description=?,entity_id=?,updated_at=? WHERE set_id=?",
                (name, str(data.get("set_type", current["set_type"]) or "general").strip() or "general",
                 str(data.get("description", current["description"]) or "").strip(),
                 data.get("entity_id", current["entity_id"]) or None, stamp, set_id),
            )
            if not cursor.rowcount:
                raise EntityLibraryServiceError(f"Reference set not found: {set_id}")
        return self.get_set(set_id)

    def delete_set(self, set_id: str) -> dict:
        """Remove a set and its descriptors while preserving its member images."""
        reference_set = self.get_set(set_id)
        references = self.repository.fetchall("SELECT reference_key FROM logical_references WHERE set_id=? AND status='active'", (set_id,))
        if references:
            raise EntityLibraryServiceError("Reference set is used by active logical references: " + ", ".join(item["reference_key"] for item in references))
        with self.repository.transaction() as connection:
            connection.execute("DELETE FROM descriptors WHERE owner_type='set' AND owner_id=?", (set_id,))
            connection.execute("DELETE FROM reference_sets WHERE set_id=?", (set_id,))
        return {"set_id": set_id, "name": reference_set["name"], "image_count": len(reference_set["assets"])}

    def get_set(self, set_id: str) -> dict:
        item = self.repository.fetchone("SELECT * FROM reference_sets WHERE set_id=?", (set_id,))
        if not item:
            raise EntityLibraryServiceError(f"Reference set not found: {set_id}")
        item["assets"] = self.repository.fetchall("SELECT a.asset_id,a.file_name,a.label,a.status,sa.role,sa.sort_order FROM reference_set_assets sa JOIN assets a ON a.asset_id=sa.asset_id WHERE sa.set_id=? AND (a.lock_owner IS NULL OR a.lock_path IS NOT NULL) ORDER BY sa.sort_order", (set_id,))
        item["image_count"] = len(item["assets"])
        item["descriptors"] = self.repository.fetchall("SELECT * FROM descriptors WHERE owner_type='set' AND owner_id=? ORDER BY priority", (set_id,))
        return item

    def list_sets(self) -> list[dict]:
        return [self.get_set(item["set_id"]) for item in self.repository.fetchall("SELECT set_id FROM reference_sets ORDER BY name COLLATE NOCASE")]

    def add_set_asset(self, set_id: str, asset_id: str, role: str = "member", sort_order: int = 0) -> dict:
        with self.repository.transaction() as connection:
            connection.execute("INSERT OR REPLACE INTO reference_set_assets VALUES(?,?,?,?)", (set_id, asset_id, role, int(sort_order)))
        return self.get_set(set_id)

    def remove_set_asset(self, set_id: str, asset_id: str) -> dict:
        with self.repository.transaction() as connection:
            connection.execute("DELETE FROM reference_set_assets WHERE set_id=? AND asset_id=?", (set_id, asset_id))
        return self.get_set(set_id)

    def save_descriptor(self, data: dict) -> dict:
        owner_type = str(data.get("owner_type") or "").strip()
        owner_id = self._require(data.get("owner_id"), "Descriptor owner")
        descriptor_type = str(data.get("descriptor_type") or "").strip()
        text = str(data.get("text") or "").strip()
        if owner_type not in {"entity", "variant", "set", "asset"} or descriptor_type not in DESCRIPTOR_TYPES:
            raise EntityLibraryServiceError("Invalid descriptor owner or type.")
        existing = self.repository.fetchone("SELECT descriptor_id FROM descriptors WHERE owner_type=? AND owner_id=? AND descriptor_type=?", (owner_type, owner_id, descriptor_type))
        descriptor_id, stamp = (existing["descriptor_id"] if existing else str(uuid4())), _now()
        with self.repository.transaction() as connection:
            connection.execute("INSERT OR REPLACE INTO descriptors VALUES(?,?,?,?,?,?,?,?,?)", (descriptor_id, owner_type, owner_id, descriptor_type, text, int(data.get("priority") or 0), int(bool(data.get("enabled", True))), stamp, stamp))
        return self.repository.fetchone("SELECT * FROM descriptors WHERE descriptor_id=?", (descriptor_id,)) or {}

    def save_facets(self, asset_id: str, facets: list[dict]) -> list[dict]:
        with self.repository.transaction() as connection:
            connection.execute("DELETE FROM asset_facets WHERE asset_id=?", (asset_id,))
            for item in facets:
                namespace, value = self._require(item.get("namespace"), "Facet namespace"), self._require(item.get("value"), "Facet value")
                facet = connection.execute("SELECT facet_id FROM facets WHERE namespace=? AND value=?", (namespace, value)).fetchone()
                facet_id = facet[0] if facet else str(uuid4())
                if not facet:
                    connection.execute("INSERT INTO facets VALUES(?,?,?,?)", (facet_id, namespace, value, int(bool(item.get("controlled", True)))))
                connection.execute("INSERT INTO asset_facets VALUES(?,?)", (asset_id, facet_id))
        return self.repository.fetchall("SELECT f.namespace,f.value FROM asset_facets af JOIN facets f ON f.facet_id=af.facet_id WHERE af.asset_id=? ORDER BY namespace,value", (asset_id,))

    def list_facets(self) -> list[dict]:
        return self.repository.fetchall("SELECT f.facet_id,f.namespace,f.value,f.controlled,count(DISTINCT af.asset_id) AS usage_count FROM facets f LEFT JOIN asset_facets af ON af.facet_id=f.facet_id GROUP BY f.facet_id,f.namespace,f.value,f.controlled ORDER BY namespace,value")

    def create_facet(self, data: dict) -> dict:
        namespace = self._require(data.get("namespace"), "Facet namespace")
        value = self._require(data.get("value"), "Facet value")
        facet_id = str(uuid4())
        with self.repository.transaction() as connection:
            connection.execute("INSERT INTO facets VALUES(?,?,?,?)", (facet_id, namespace, value, int(bool(data.get("controlled", True)))))
        return self.repository.fetchone("SELECT * FROM facets WHERE facet_id=?", (facet_id,)) or {}

    def update_facet(self, facet_id: str, data: dict) -> dict:
        current = self.repository.fetchone("SELECT * FROM facets WHERE facet_id=?", (facet_id,))
        if not current:
            raise EntityLibraryServiceError(f"Facet not found: {facet_id}")
        value = self._require(data.get("value", current["value"]), "Facet value")
        with self.repository.transaction() as connection:
            connection.execute("UPDATE facets SET value=? WHERE facet_id=?", (value, facet_id))
        return self.repository.fetchone("SELECT * FROM facets WHERE facet_id=?", (facet_id,)) or {}

    def delete_facet(self, facet_id: str) -> dict:
        current = self.repository.fetchone("SELECT * FROM facets WHERE facet_id=?", (facet_id,))
        if not current:
            raise EntityLibraryServiceError(f"Facet not found: {facet_id}")
        count = self.repository.fetchone("SELECT count(*) AS n FROM asset_facets WHERE facet_id=?", (facet_id,))["n"]
        if count:
            raise EntityLibraryServiceError(f"Facet is still assigned to {count} image(s).")
        with self.repository.transaction() as connection:
            connection.execute("DELETE FROM facets WHERE facet_id=?", (facet_id,))
        return {"facet_id": facet_id, "namespace": current["namespace"], "value": current["value"]}

    def _merge_snapshot(self, kind: str, source_id: str, target_id: str) -> tuple[dict, list[dict]]:
        tables = {"entity": ("entities", "entity_id"), "variant": ("variants", "variant_id"), "set": ("reference_sets", "set_id"), "facet": ("facets", "facet_id")}
        if kind not in tables:
            raise EntityLibraryServiceError("Unknown organization type.")
        table, key = tables[kind]
        source = self.repository.fetchone(f"SELECT * FROM {table} WHERE {key}=?", (source_id,))
        target = self.repository.fetchone(f"SELECT * FROM {table} WHERE {key}=?", (target_id,))
        if not source or not target or source_id == target_id:
            raise EntityLibraryServiceError("Choose two different existing records to merge.")
        if kind == "entity" and source["entity_type"] != target["entity_type"]:
            raise EntityLibraryServiceError("Entities must have the same type to merge.")
        if kind == "variant" and (source["entity_id"] != target["entity_id"] or source["variant_type"] != target["variant_type"]):
            raise EntityLibraryServiceError("Variants must have the same owner and type to merge.")
        if kind == "facet" and source["namespace"] != target["namespace"]:
            raise EntityLibraryServiceError("Facets must have the same namespace to merge.")
        state = {"kind": kind, "source": source, "target": target}
        conflicts = []
        shared_fields = {"entity": ("description",), "variant": ("description",), "set": ("set_type", "description", "entity_id"), "facet": ()}[kind]
        for field in shared_fields:
            if source.get(field) and target.get(field) and source[field] != target[field]:
                conflicts.append({"key": f"{kind}:{field}", "label": field.replace("_", " "), "source": source[field], "target": target[field]})
        owner_type = {"entity": "entity", "variant": "variant", "set": "set"}.get(kind)
        if owner_type:
            state["source_descriptors"] = self.repository.fetchall("SELECT * FROM descriptors WHERE owner_type=? AND owner_id=? ORDER BY descriptor_type", (owner_type, source_id))
            state["target_descriptors"] = self.repository.fetchall("SELECT * FROM descriptors WHERE owner_type=? AND owner_id=? ORDER BY descriptor_type", (owner_type, target_id))
            target_descriptors = {item["descriptor_type"]: item for item in state["target_descriptors"]}
            for descriptor in state["source_descriptors"]:
                other = target_descriptors.get(descriptor["descriptor_type"])
                if other and descriptor["text"] != other["text"]:
                    conflicts.append({"key": f"descriptor:{descriptor['descriptor_type']}", "label": f"{descriptor['descriptor_type']} descriptor", "source": descriptor["text"], "target": other["text"]})
        if kind == "entity":
            state["source_name_aliases"] = self.repository.fetchall("SELECT name,entity_type,entity_id FROM entity_name_aliases WHERE entity_id=? ORDER BY name", (source_id,))
            state["target_name_aliases"] = self.repository.fetchall("SELECT name,entity_type,entity_id FROM entity_name_aliases WHERE entity_id=? ORDER BY name", (target_id,))
            state["source_assets"] = self.repository.fetchall("SELECT * FROM asset_entities WHERE entity_id=? ORDER BY asset_id,role", (source_id,))
            state["target_assets"] = self.repository.fetchall("SELECT * FROM asset_entities WHERE entity_id=? ORDER BY asset_id,role", (target_id,))
            state["source_relations"] = self.repository.fetchall("SELECT * FROM entity_relations WHERE source_entity_id=? OR target_entity_id=? ORDER BY source_entity_id,target_entity_id,relation_type", (source_id, source_id))
            state["target_relations"] = self.repository.fetchall("SELECT * FROM entity_relations WHERE source_entity_id=? OR target_entity_id=? ORDER BY source_entity_id,target_entity_id,relation_type", (target_id, target_id))
            state["source_variants"] = self.repository.fetchall("SELECT * FROM variants WHERE entity_id=? ORDER BY name", (source_id,))
            state["target_variants"] = self.repository.fetchall("SELECT * FROM variants WHERE entity_id=? ORDER BY name", (target_id,))
            target_variants = {(item["name"].casefold(), item["variant_type"]): item for item in state["target_variants"]}
            for variant in state["source_variants"]:
                other = target_variants.get((variant["name"].casefold(), variant["variant_type"]))
                if other and variant["description"] and other["description"] and variant["description"] != other["description"]:
                    conflicts.append({"key": f"variant:{variant['variant_id']}:description", "label": f"{variant['name']} description", "source": variant["description"], "target": other["description"]})
                if other:
                    source_descriptors = self.repository.fetchall("SELECT * FROM descriptors WHERE owner_type='variant' AND owner_id=? ORDER BY descriptor_type", (variant["variant_id"],))
                    target_descriptors = self.repository.fetchall("SELECT * FROM descriptors WHERE owner_type='variant' AND owner_id=? ORDER BY descriptor_type", (other["variant_id"],))
                    state.setdefault("variant_descriptors", {})[variant["variant_id"]] = {"source": source_descriptors, "target": target_descriptors}
                    for descriptor in source_descriptors:
                        target_descriptor = next((item for item in target_descriptors if item["descriptor_type"] == descriptor["descriptor_type"]), None)
                        if target_descriptor and descriptor["text"] != target_descriptor["text"]:
                            conflicts.append({"key": f"variant_descriptor:{variant['variant_id']}:{descriptor['descriptor_type']}", "label": f"{variant['name']} · {descriptor['descriptor_type']} descriptor", "source": descriptor["text"], "target": target_descriptor["text"]})
        if kind == "set":
            state["source_members"] = self.repository.fetchall("SELECT * FROM reference_set_assets WHERE set_id=? ORDER BY sort_order,asset_id", (source_id,))
            state["target_members"] = self.repository.fetchall("SELECT * FROM reference_set_assets WHERE set_id=? ORDER BY sort_order,asset_id", (target_id,))
            target_members = {item["asset_id"]: item for item in state["target_members"]}
            for member in state["source_members"]:
                other = target_members.get(member["asset_id"])
                if other and other["role"] != member["role"]:
                    asset = self.repository.fetchone("SELECT label,file_name FROM assets WHERE asset_id=?", (member["asset_id"],)) or {}
                    conflicts.append({"key": f"member:{member['asset_id']}:role", "label": f"{asset.get('label') or asset.get('file_name') or member['asset_id']} membership role", "source": member["role"], "target": other["role"]})
            state["source_references"] = self.repository.fetchall("SELECT reference_key,set_id,status FROM logical_references WHERE set_id=? ORDER BY reference_key", (source_id,))
        if kind == "variant":
            state["source_assets"] = self.repository.fetchall("SELECT * FROM asset_entities WHERE variant_id=? ORDER BY asset_id,role", (source_id,))
        if kind == "facet":
            state["source_assets"] = self.repository.fetchall("SELECT asset_id FROM asset_facets WHERE facet_id=? ORDER BY asset_id", (source_id,))
            state["target_assets"] = self.repository.fetchall("SELECT asset_id FROM asset_facets WHERE facet_id=? ORDER BY asset_id", (target_id,))
        state["conflicts"] = conflicts
        return state, conflicts

    def preview_merge(self, kind: str, source_id: str, target_id: str) -> dict:
        state, conflicts = self._merge_snapshot(kind, source_id, target_id)
        token = hashlib.sha256(json.dumps(state, sort_keys=True, default=str).encode("utf-8")).hexdigest()
        counts = {
            "entity": len({item["asset_id"] for item in state.get("source_assets", [])}),
            "variant": len({item["asset_id"] for item in state.get("source_assets", [])}),
            "set": len(state.get("source_members", [])),
            "facet": len({item["asset_id"] for item in state.get("source_assets", [])}),
        }
        return {"kind": kind, "source": state["source"], "target": state["target"], "image_count": counts[kind], "conflicts": conflicts, "token": token}

    def merge_records(self, kind: str, source_id: str, target_id: str, token: str, resolutions: dict | None = None) -> dict:
        state, conflicts = self._merge_snapshot(kind, source_id, target_id)
        current_token = hashlib.sha256(json.dumps(state, sort_keys=True, default=str).encode("utf-8")).hexdigest()
        if not token or token != current_token:
            raise EntityLibraryServiceError("Records changed after preview. Review the merge preview again.")
        resolutions = resolutions or {}
        missing = [item["key"] for item in conflicts if resolutions.get(item["key"]) not in {"source", "target"}]
        if missing:
            raise EntityLibraryServiceError("Choose source or target for each conflict: " + ", ".join(missing))
        source, target = state["source"], state["target"]
        stamp = _now()
        with self.repository.transaction() as connection:
            locked_state, _ = self._merge_snapshot(kind, source_id, target_id)
            locked_token = hashlib.sha256(json.dumps(locked_state, sort_keys=True, default=str).encode("utf-8")).hexdigest()
            if locked_token != token:
                raise EntityLibraryServiceError("Records changed after preview. Review the merge preview again.")
            if kind == "entity" and source.get("description") and target.get("description") and source["description"] != target["description"] and resolutions.get("entity:description") == "source":
                connection.execute("UPDATE entities SET description=?,updated_at=? WHERE entity_id=?", (source["description"], stamp, target_id))
            if kind == "variant" and source.get("description") and target.get("description") and source["description"] != target["description"] and resolutions.get("variant:description") == "source":
                connection.execute("UPDATE variants SET description=?,updated_at=? WHERE variant_id=?", (source["description"], stamp, target_id))
            for conflict in conflicts:
                if conflict["key"].startswith("descriptor:") and resolutions[conflict["key"]] == "source":
                    descriptor_type = conflict["key"].split(":", 1)[1]
                    connection.execute("UPDATE descriptors SET text=?,enabled=?,priority=?,updated_at=? WHERE owner_type=? AND owner_id=? AND descriptor_type=?", (conflict["source"], next(d["enabled"] for d in state["source_descriptors"] if d["descriptor_type"] == descriptor_type), next(d["priority"] for d in state["source_descriptors"] if d["descriptor_type"] == descriptor_type), stamp, {"entity":"entity","variant":"variant","set":"set"}[kind], target_id, descriptor_type))
            for descriptor in state.get("source_descriptors", []):
                other = next((d for d in state.get("target_descriptors", []) if d["descriptor_type"] == descriptor["descriptor_type"]), None)
                if not other:
                    connection.execute("UPDATE descriptors SET owner_id=?,updated_at=? WHERE descriptor_id=?", (target_id, stamp, descriptor["descriptor_id"]))
                else:
                    connection.execute("DELETE FROM descriptors WHERE descriptor_id=?", (descriptor["descriptor_id"],))
            if kind == "entity":
                # Preserve old pipeline names and every image/variant reference while redirecting organization links.
                connection.execute("INSERT OR IGNORE INTO entity_name_aliases SELECT name,entity_type,? FROM entity_name_aliases WHERE entity_id=?", (target_id, source_id))
                connection.execute("INSERT OR IGNORE INTO entity_name_aliases VALUES(?,?,?)", (source["name"], source["entity_type"], target_id))
                connection.execute("INSERT OR IGNORE INTO entity_name_aliases VALUES(?,?,?)", (target["name"], target["entity_type"], target_id))
                for variant in state["source_variants"]:
                    other = next((v for v in state["target_variants"] if v["name"].casefold() == variant["name"].casefold() and v["variant_type"] == variant["variant_type"]), None)
                    variant_aliases = self.repository.fetchall("SELECT name,variant_type FROM variant_name_aliases WHERE variant_id=? ORDER BY name", (variant["variant_id"],))
                    if other:
                        variant_target = other["variant_id"]
                        if variant["description"] and (not other["description"] or resolutions.get(f"variant:{variant['variant_id']}:description") == "source"):
                            connection.execute("UPDATE variants SET description=? WHERE variant_id=?", (variant["description"], variant_target))
                        connection.execute("UPDATE asset_entities SET variant_id=? WHERE variant_id=?", (variant_target, variant["variant_id"]))
                        for descriptor in state.get("variant_descriptors", {}).get(variant["variant_id"], {}).get("source", []):
                            target_descriptor = next((item for item in state["variant_descriptors"][variant["variant_id"]]["target"] if item["descriptor_type"] == descriptor["descriptor_type"]), None)
                            if target_descriptor and resolutions.get(f"variant_descriptor:{variant['variant_id']}:{descriptor['descriptor_type']}") == "source":
                                connection.execute("UPDATE descriptors SET text=?,enabled=?,priority=?,updated_at=? WHERE descriptor_id=?", (descriptor["text"], descriptor["enabled"], descriptor["priority"], stamp, target_descriptor["descriptor_id"]))
                        connection.execute("INSERT OR IGNORE INTO descriptors(descriptor_id,owner_type,owner_id,descriptor_type,text,priority,enabled,created_at,updated_at) SELECT lower(hex(randomblob(16))),'variant',?,descriptor_type,text,priority,enabled,created_at,updated_at FROM descriptors WHERE owner_type='variant' AND owner_id=? AND descriptor_type NOT IN (SELECT descriptor_type FROM descriptors WHERE owner_type='variant' AND owner_id=?)", (variant_target, variant["variant_id"], variant_target))
                        for alias in [*variant_aliases, {"name": variant["name"], "variant_type": variant["variant_type"]}]:
                            connection.execute("INSERT OR REPLACE INTO variant_name_aliases VALUES(?,?,?,?)", (target_id, alias["name"], alias["variant_type"], variant_target))
                        connection.execute("DELETE FROM variants WHERE variant_id=?", (variant["variant_id"],))
                    else:
                        connection.execute("UPDATE variants SET entity_id=?,updated_at=? WHERE variant_id=?", (target_id, stamp, variant["variant_id"]))
                        for alias in [*variant_aliases, {"name": variant["name"], "variant_type": variant["variant_type"]}]:
                            connection.execute("INSERT OR REPLACE INTO variant_name_aliases VALUES(?,?,?,?)", (target_id, alias["name"], alias["variant_type"], variant["variant_id"]))
                        connection.execute("DELETE FROM variant_name_aliases WHERE entity_id=? AND variant_id=?", (source_id, variant["variant_id"]))
                for link in state["source_assets"]:
                    current_link = connection.execute("SELECT variant_id FROM asset_entities WHERE asset_id=? AND entity_id=? AND role=?", (link["asset_id"], source_id, link["role"])).fetchone()
                    if not current_link:
                        continue
                    duplicate = connection.execute("SELECT 1 FROM asset_entities WHERE asset_id=? AND entity_id=? AND role=? AND variant_id IS ?", (link["asset_id"], target_id, link["role"], current_link["variant_id"])).fetchone()
                    if duplicate:
                        connection.execute("DELETE FROM asset_entities WHERE asset_id=? AND entity_id=? AND role=? AND variant_id IS ?", (link["asset_id"], source_id, link["role"], current_link["variant_id"]))
                    else:
                        connection.execute("UPDATE asset_entities SET entity_id=? WHERE asset_id=? AND entity_id=? AND role=? AND variant_id IS ?", (target_id, link["asset_id"], source_id, link["role"], current_link["variant_id"]))
                connection.execute("INSERT OR IGNORE INTO entity_relations(source_entity_id,target_entity_id,relation_type,notes) SELECT ?,target_entity_id,relation_type,notes FROM entity_relations WHERE source_entity_id=? AND target_entity_id<>?", (target_id, source_id, target_id))
                connection.execute("INSERT OR IGNORE INTO entity_relations(source_entity_id,target_entity_id,relation_type,notes) SELECT source_entity_id,?,relation_type,notes FROM entity_relations WHERE target_entity_id=? AND source_entity_id<>?", (target_id, source_id, target_id))
                connection.execute("DELETE FROM entity_relations WHERE source_entity_id=? OR target_entity_id=?", (source_id, source_id))
                connection.execute("DELETE FROM entities WHERE entity_id=?", (source_id,))
            elif kind == "variant":
                connection.execute("INSERT OR IGNORE INTO variant_name_aliases SELECT entity_id,name,variant_type,? FROM variant_name_aliases WHERE variant_id=?", (target_id, source_id))
                connection.execute("INSERT OR REPLACE INTO variant_name_aliases VALUES(?,?,?,?)", (source["entity_id"], source["name"], source["variant_type"], target_id))
                connection.execute("UPDATE asset_entities SET variant_id=? WHERE variant_id=?", (target_id, source_id))
                connection.execute("DELETE FROM variants WHERE variant_id=?", (source_id,))
            elif kind == "set":
                for conflict in conflicts:
                    if conflict["key"].startswith("member:") and resolutions[conflict["key"]] == "source":
                        asset_id = conflict["key"].split(":")[1]
                        connection.execute("UPDATE reference_set_assets SET role=? WHERE set_id=? AND asset_id=?", (conflict["source"], target_id, asset_id))
                max_order = max((item["sort_order"] for item in state["target_members"]), default=-1)
                for member in state["source_members"]:
                    existing_member = next((item for item in state["target_members"] if item["asset_id"] == member["asset_id"]), None)
                    if existing_member:
                        connection.execute("DELETE FROM reference_set_assets WHERE set_id=? AND asset_id=?", (source_id, member["asset_id"]))
                    else:
                        connection.execute("UPDATE reference_set_assets SET set_id=?,sort_order=? WHERE set_id=? AND asset_id=?", (target_id, max_order + member["sort_order"] + 1, source_id, member["asset_id"]))
                connection.execute("UPDATE logical_references SET set_id=? WHERE set_id=?", (target_id, source_id))
                connection.execute("UPDATE reference_sets SET set_type=?,description=?,entity_id=?,updated_at=? WHERE set_id=?", tuple(source[field] if resolutions.get(f"set:{field}") == "source" else target[field] for field in ("set_type", "description", "entity_id")) + (stamp, target_id))
                connection.execute("DELETE FROM reference_sets WHERE set_id=?", (source_id,))
            else:
                connection.execute("INSERT OR IGNORE INTO asset_facets SELECT asset_id,? FROM asset_facets WHERE facet_id=?", (target_id, source_id))
                connection.execute("DELETE FROM facets WHERE facet_id=?", (source_id,))
        return {"kind": kind, "source_id": source_id, "target_id": target_id}

    def save_logical_reference(self, data: dict, reference_key: str = "") -> dict:
        key = self._require(reference_key or data.get("reference_key"), "Logical reference key")
        if not re.fullmatch(r"[a-z0-9][a-z0-9._-]*", key):
            raise EntityLibraryServiceError("Logical reference keys use lowercase letters, numbers, dots, underscores, and hyphens.")
        label = self._require(data.get("label") or key, "Logical reference label")
        stamp = _now()
        with self.repository.transaction() as connection:
            existing = connection.execute(
                "SELECT * FROM logical_references WHERE reference_key=?", (key,)
            ).fetchone()
            asset_id = data.get("asset_id") or None
            status = str(data.get("status") or "active")
            if status == "active" and asset_id:
                result = self._save_logical_reference(
                    connection, key=key, label=label, asset_id=asset_id,
                    set_id=data.get("set_id"), stamp=stamp, allow_reassign=True,
                )
            else:
                connection.execute(
                    """INSERT INTO logical_references(reference_key,label,asset_id,set_id,status,updated_at)
                       VALUES(?,?,?,?,?,?) ON CONFLICT(reference_key) DO UPDATE SET
                       label=excluded.label,asset_id=excluded.asset_id,set_id=excluded.set_id,
                       status=excluded.status,updated_at=excluded.updated_at""",
                    (key, label, asset_id, data.get("set_id"), status, stamp),
                )
                result = dict(connection.execute(
                    "SELECT * FROM logical_references WHERE reference_key=?", (key,)
                ).fetchone())
                if existing and existing["asset_id"]:
                    preferred = connection.execute(
                        "SELECT preferred_reference_key FROM assets WHERE asset_id=?",
                        (existing["asset_id"],),
                    ).fetchone()
                    if preferred and preferred["preferred_reference_key"] == key:
                        self._fallback_preferred_reference(connection, existing["asset_id"], stamp)
        return result

    def list_logical_references(self) -> list[dict]:
        return self.repository.fetchall("SELECT lr.*,a.file_name,a.status AS asset_status FROM logical_references lr LEFT JOIN assets a ON a.asset_id=lr.asset_id ORDER BY reference_key")

    def resolve_reference(self, reference_key: str) -> dict:
        row = self.repository.fetchone("SELECT asset_id,status,set_id FROM logical_references WHERE reference_key=?", (reference_key,))
        if not row or row["status"] != "active" or not row["asset_id"]:
            raise EntityLibraryServiceError(f"Logical image reference is missing or inactive: {reference_key}")
        asset = self.get_asset(row["asset_id"])
        if asset["status"] != "approved":
            raise EntityLibraryServiceError(f"Logical image reference resolves to an ineligible image: {reference_key}")
        asset["reference_set_id"] = row["set_id"] or ""
        return asset

    def register_legacy_reference(self, reference_tag: str, asset_id: str) -> None:
        """Keep a historical AUX tag pointing at its catalog image."""
        self.get_asset(asset_id)
        with self.repository.transaction() as connection:
            connection.execute("INSERT OR REPLACE INTO legacy_image_references VALUES(?,?,?)", (reference_tag, asset_id, _now()))

    def resolve_legacy_reference(self, reference_tag: str) -> dict:
        row = self.repository.fetchone("SELECT asset_id FROM legacy_image_references WHERE reference_tag=?", (reference_tag,))
        if not row:
            raise EntityLibraryServiceError(f"Legacy image reference is missing: {reference_tag}")
        return self.get_asset(row["asset_id"])

    def effective_descriptors(self, asset_id: str, set_id: str = "") -> list[dict]:
        asset = self.get_asset(asset_id)
        owners = [("entity", item["entity_id"]) for item in asset["entities"]]
        owners.extend(("variant", item["variant_id"]) for item in asset["entities"] if item["variant_id"])
        if set_id:
            owners.append(("set", set_id))
        owners.append(("asset", asset_id))
        resolved = {}
        for owner_type, owner_id in owners:
            for descriptor in self.repository.fetchall("SELECT * FROM descriptors WHERE owner_type=? AND owner_id=? AND enabled=1 ORDER BY priority", (owner_type, owner_id)):
                resolved[descriptor["descriptor_type"]] = descriptor
        return list(resolved.values())

    def usage_for_asset(self, asset_id: str) -> list[dict]:
        return self.repository.fetchall(
            "SELECT DISTINCT u.* FROM asset_usages u LEFT JOIN logical_references lr ON lr.reference_key=u.reference_key WHERE (u.asset_id=? OR (u.asset_id IS NULL AND lr.asset_id=?)) AND u.status='current' ORDER BY u.consumer_type,u.consumer_id,u.locator",
            (asset_id, asset_id),
        )

    def search_picker(self, **filters) -> list[dict]:
        return self.list_assets(status="approved", **filters)

    def refresh_usages(self, library_root: str | Path) -> dict:
        """Compatibility entry point for an explicitly requested usage rebuild."""
        if Path(library_root).resolve() != Path(self.path_service.config.base_library_path).resolve():
            raise EntityLibraryServiceError("Usage rebuild belongs to another universe.")
        return self.image_usages.audit(rebuild=True)
