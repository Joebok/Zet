"""Scoped text guidance and deterministic prompts for head-turn Poses."""
from __future__ import annotations

import hashlib
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote
from uuid import uuid4

from zet.services.atomic_file_service import read_json, write_json_atomic
from zet.services.workflow_storage import file_lock


class CostumePoseTemplateError(ValueError):
    pass


def _split_feature_rules(text, scope, body_view, head_view):
    import re
    heading = re.compile(r"^\s{0,3}#{1,6}\s+Feature:\s*([A-Za-z0-9][A-Za-z0-9 _-]{0,79})\s*$", re.IGNORECASE)
    general, sections, active_key, active_lines = [], {}, "", []

    def save_active():
        if not active_key:
            return
        body = "\n".join(active_lines).strip()
        if not body:
            raise CostumePoseTemplateError(f"Feature guidance '{active_key}' is empty in the {scope} scope.")
        key = " ".join(active_key.casefold().replace("_", " ").split())
        sections.setdefault(key, []).append((active_key.strip(), body))

    for line in str(text or "").splitlines():
        match = heading.match(line)
        if match:
            save_active()
            active_key, active_lines = match.group(1).strip(), []
        elif active_key:
            active_lines.append(line)
        else:
            general.append(line)
    save_active()
    from zet.services.view_conditioning_service import ViewContext, condition_section, _TAG, _expand
    context = ViewContext(body_view=body_view, head_view=head_view)

    def condition(value, label):
        try:
            return condition_section(value, "POSE_GUIDANCE",
                {"source_path": f"Pose guidance ({label})", "start_line": 1}, context)[0]
        except ValueError as exc:
            raise CostumePoseTemplateError(str(exc)) from exc

    selected = {}
    for key, variants in sections.items():
        active = []
        for label, body in variants:
            rendered = condition(body, scope)
            if not rendered.strip():
                continue
            view_specific = False
            for line_no, line in enumerate(body.splitlines(), 1):
                tag = _TAG.match(line)
                if not tag:
                    continue
                domain, allowed = _expand(tag.group(2), path=f"Pose guidance ({scope})",
                                          section="POSE_GUIDANCE", line=line_no)
                requested = context.requested(domain) if domain else None
                if requested in allowed:
                    view_specific = True
                    break
            active.append((view_specific, label, rendered.strip()))
        if not active:
            continue
        specificity = max(1 if item[0] else 0 for item in active)
        preferred = [item for item in active if (1 if item[0] else 0) == specificity]
        if len(preferred) > 1:
            raise CostumePoseTemplateError(
                f"Feature guidance key '{preferred[0][1]}' overlaps in the {scope} scope for "
                f"Body {body_view} / Head {head_view}.")
        _, label, rendered = preferred[0]
        selected[key] = (label, rendered)
    return condition("\n".join(general).strip(), scope), selected


class CostumePoseTemplateService:
    SCOPE_TYPES = ("shared", "type", "character", "phase", "outfit", "pair")
    MASTER_VERSION = "v2"

    def __init__(self, app):
        self.app = app
        self.root = Path(app.config.base_library_path).resolve() / "_state" / "CostumePoseTemplates"
        self.master = Path(__file__).resolve().parents[2] / "Config" / "Prompt_Templates" / "costume_pose_v2.md"

    def _path(self, scope, character, phase, costume, outerwear, body_view="", head_view="", species_id=""):
        pieces = [scope]
        if scope == "type":
            pieces.append(species_id)
        elif scope in {"character", "phase", "outfit", "pair"}:
            pieces.append(character)
        if scope in {"phase", "outfit", "pair"}:
            pieces.append(phase)
        if scope in {"outfit", "pair"}:
            pieces.extend((costume, outerwear or "_"))
        if scope == "pair":
            pieces.extend((body_view, head_view))
        path = self.root.joinpath(*(quote(str(part), safe="-_.") for part in pieces), "rules.json")
        if not path.resolve().is_relative_to(self.root):
            raise CostumePoseTemplateError("Pose guidance scope escapes its universe.")
        return path

    def _scope_path(self, scope, character, phase, costume, outerwear, body_view="", head_view=""):
        if scope not in self.SCOPE_TYPES:
            raise CostumePoseTemplateError("Choose shared, character type, character, phase, outfit, or pair guidance.")
        for value in (character, phase, costume, outerwear, body_view, head_view):
            if value and (value in {".", ".."} or Path(value).name != value
                          or "/" in value or "\\" in value):
                raise CostumePoseTemplateError("Pose guidance scope contains an invalid name.")
        if scope != "shared" and not character:
            raise CostumePoseTemplateError("Choose a character for scoped guidance.")
        if scope in {"type", "phase", "outfit", "pair"} and not phase:
            raise CostumePoseTemplateError("Choose a phase for scoped guidance.")
        if scope in {"outfit", "pair"} and not costume:
            raise CostumePoseTemplateError("Choose a costume for outfit guidance.")
        if scope == "pair":
            from zet.services.costume_pose_view_service import turn_steps
            if turn_steps(body_view, head_view) is None:
                raise CostumePoseTemplateError("Choose valid body and head views for pair guidance.")
        species_id = self._species_id(character, phase) if scope == "type" else ""
        return self._path(scope, character, phase, costume, outerwear, body_view, head_view, species_id)

    def _species_id(self, character, phase):
        from zet.services.species_service import SpeciesCatalog, species_value
        template = Path(self.app.config.base_character_path) / character / phase / "Character.md"
        value = species_value(template.read_text(encoding="utf-8")) if template.is_file() else ""
        try:
            species_id, _, _ = SpeciesCatalog(
                Path(__file__).resolve().parents[2], self.app.config.base_library_path).resolve(value, default=True)
        except (OSError, ValueError) as exc:
            raise CostumePoseTemplateError(str(exc)) from exc
        return species_id

    def _proposal_path(self, proposal_id):
        if len(proposal_id) != 32 or any(char not in "0123456789abcdef" for char in proposal_id):
            raise CostumePoseTemplateError("Invalid Pose guidance proposal identity.")
        return self.root / "proposals" / f"{proposal_id}.json"

    def _read_proposal(self, proposal_id):
        path = self._proposal_path(proposal_id)
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise CostumePoseTemplateError("Pose guidance proposal is unavailable.") from exc
        if record.get("proposal_id") != proposal_id or record.get("universe_id") != self.app.universe_id:
            raise CostumePoseTemplateError("Pose guidance proposal belongs to another universe.")
        return record

    @staticmethod
    def _scope_piece(value):
        return quote(str(value), safe="-_.")

    def _outfit_rule_moves(self, character, phase, old_costume, new_costume,
                           *, old_outerwear=None, new_outerwear=None):
        character, phase = self._scope_piece(character), self._scope_piece(phase)
        old_costume, new_costume = self._scope_piece(old_costume), self._scope_piece(new_costume)
        if old_outerwear is None:
            old_outwear_piece, new_outwear_piece = None, None
        else:
            old_outwear_piece, new_outwear_piece = self._scope_piece(old_outerwear), self._scope_piece(new_outerwear)
        moves = []
        for scope in ("outfit", "pair"):
            if old_outerwear is None:
                old_path = self.root / scope / character / phase / old_costume
                new_path = self.root / scope / character / phase / new_costume
                if old_path != new_path:
                    moves.append((old_path, new_path))
            else:
                base_root = self.root / scope / character / phase / old_costume
                if scope == "outfit" and base_root.is_dir():
                    for outerwear_root in base_root.iterdir():
                        old_path = outerwear_root / old_outwear_piece
                        new_path = outerwear_root / new_outwear_piece
                        if old_path != new_path:
                            moves.append((old_path, new_path))
                else:
                    for costume_root in (self.root / scope / character / phase).iterdir() if (self.root / scope / character / phase).is_dir() else ():
                        old_path = costume_root / old_outwear_piece
                        new_path = costume_root / new_outwear_piece
                        if old_path != new_path:
                            moves.append((old_path, new_path))
        return moves

    def _matching_proposals(self, character, phase, field, old_name):
        root = self.root / "proposals"
        result = []
        for path in root.glob("*.json") if root.is_dir() else ():
            try:
                record = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError) as exc:
                raise CostumePoseTemplateError(f"Cannot read a Pose guidance proposal: {path}") from exc
            scope = record.get("scope") or {}
            if (scope.get("character") == character and scope.get("phase") == phase
                    and scope.get(field) == old_name):
                result.append((path, record))
        return result

    def _validate_scope_moves(self, moves, proposals):
        for old_path, new_path in moves:
            if old_path.exists() and new_path.exists():
                raise CostumePoseTemplateError("Pose guidance already exists at the rename destination.")
        if any(record.get("status") == "PROPOSING" for _, record in proposals):
            raise CostumePoseTemplateError("Wait for affected Pose guidance reviews before renaming.")

    def _rename_scope_moves(self, moves, proposals, field, new_name):
        for old_path, new_path in moves:
            if old_path.is_dir():
                new_path.parent.mkdir(parents=True, exist_ok=True)
                old_path.rename(new_path)
        for path, record in proposals:
            scope = record.get("scope") or {}
            if scope.get("type") in {"outfit", "pair"}:
                scope[field] = new_name
            if record.get("status") == "READY":
                record.update(status="STALE", stale_reason="The outfit identity changed after this proposal.")
                write_json_atomic(path, record)

    def validate_costume_rename(self, character, phase, old_costume, new_costume):
        moves = self._outfit_rule_moves(character, phase, old_costume, new_costume)
        proposals = self._matching_proposals(character, phase, "costume", old_costume)
        self._validate_scope_moves(moves, proposals)

    def rename_costume(self, character, phase, old_costume, new_costume):
        self.validate_costume_rename(character, phase, old_costume, new_costume)
        moves = self._outfit_rule_moves(character, phase, old_costume, new_costume)
        proposals = self._matching_proposals(character, phase, "costume", old_costume)
        self._rename_scope_moves(moves, proposals, "costume", new_costume)

    def validate_outerwear_rename(self, character, phase, old_outerwear, new_outerwear):
        moves = self._outfit_rule_moves(character, phase, "", "",
            old_outerwear=old_outerwear, new_outerwear=new_outerwear)
        proposals = self._matching_proposals(character, phase, "outerwear", old_outerwear)
        self._validate_scope_moves(moves, proposals)

    def rename_outerwear(self, character, phase, old_outerwear, new_outerwear):
        self.validate_outerwear_rename(character, phase, old_outerwear, new_outerwear)
        moves = self._outfit_rule_moves(character, phase, "", "",
            old_outerwear=old_outerwear, new_outerwear=new_outerwear)
        proposals = self._matching_proposals(character, phase, "outerwear", old_outerwear)
        self._rename_scope_moves(moves, proposals, "outerwear", new_outerwear)

    def identity_rename_moves(self, character, phase, new_name, scope):
        character_piece, phase_piece, new_piece = map(self._scope_piece, (character, phase, new_name))
        if scope == "character":
            return [(self.root / name / character_piece, self.root / name / new_piece)
                    for name in ("character", "phase", "outfit", "pair")]
        if scope == "phase":
            return [(self.root / name / character_piece / phase_piece,
                     self.root / name / character_piece / new_piece)
                    for name in ("phase", "outfit", "pair")]
        raise CostumePoseTemplateError("Choose character or phase guidance rename.")

    def validate_identity_rename(self, character, phase, new_name, scope):
        moves = self.identity_rename_moves(character, phase, new_name, scope)
        field, old_name = ("character", character) if scope == "character" else ("phase", phase)
        proposals = []
        root = self.root / "proposals"
        for path in root.glob("*.json") if root.is_dir() else ():
            try:
                record = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError) as exc:
                raise CostumePoseTemplateError(f"Cannot read a Pose guidance proposal: {path}") from exc
            identity = record.get("scope") or {}
            if identity.get(field) == old_name and (scope != "phase" or identity.get("character") == character):
                proposals.append((path, record))
        self._validate_scope_moves(moves, proposals)

    def finish_identity_rename(self, character, phase, new_name, scope):
        field, old_name = ("character", character) if scope == "character" else ("phase", phase)
        proposals = []
        root = self.root / "proposals"
        for path in root.glob("*.json") if root.is_dir() else ():
            try:
                record = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError) as exc:
                raise CostumePoseTemplateError(f"Cannot read a Pose guidance proposal: {path}") from exc
            identity = record.get("scope") or {}
            if identity.get(field) == old_name and (scope != "phase" or identity.get("character") == character):
                identity[field] = new_name
                if record.get("status") == "READY":
                    record.update(status="STALE", stale_reason="The character identity changed after this proposal.")
                proposals.append((path, record))
        for path, record in proposals:
            write_json_atomic(path, record)

    def invalidate_proposals(self, predicate, reason):
        root = self.root / "proposals"
        records = []
        for path in root.glob("*.json") if root.is_dir() else ():
            try:
                record = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError) as exc:
                raise CostumePoseTemplateError(f"Cannot read a Pose guidance proposal: {path}") from exc
            if predicate(record):
                if record.get("status") == "PROPOSING":
                    raise CostumePoseTemplateError("Wait for affected Pose guidance reviews to finish.")
                records.append((path, record))
        for path, record in records:
            if record.get("status") == "READY":
                record.update(status="STALE", stale_reason=reason)
                write_json_atomic(path, record)

    def validate_removal(self, character, phase="", costume=""):
        root = self.root / "proposals"
        for path in root.glob("*.json") if root.is_dir() else ():
            try:
                record = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError) as exc:
                raise CostumePoseTemplateError(f"Cannot read a Pose guidance proposal: {path}") from exc
            scope = record.get("scope") or {}
            if (scope.get("character") != character
                    or (phase and scope.get("phase") != phase)
                    or (costume and scope.get("costume") != costume
                        and scope.get("outerwear") != costume)):
                continue
            if record.get("status") == "PROPOSING":
                raise CostumePoseTemplateError("Wait for affected Pose guidance reviews to finish.")

    def read(self, scope, character="", phase="", costume="", outerwear="", body_view="", head_view=""):
        path = self._scope_path(scope, character, phase, costume, outerwear, body_view, head_view)
        with file_lock(path.with_suffix(".lock")):
            value = read_json(path) if path.is_file() else {"revision": 0, "text": ""}
        if type(value.get("revision")) is not int or not isinstance(value.get("text"), str):
            raise CostumePoseTemplateError("Pose guidance record is invalid.")
        return value

    def save(self, scope, character, phase, costume, outerwear, text, expected_revision, body_view="", head_view=""):
        if not isinstance(text, str) or len(text) > 12000:
            raise CostumePoseTemplateError("Guidance must be text under 12,000 characters.")
        path = self._scope_path(scope, character, phase, costume, outerwear, body_view, head_view)
        with file_lock(path.with_suffix(".lock")):
            current = read_json(path) if path.is_file() else {"revision": 0, "text": ""}
            if current.get("revision") != expected_revision:
                raise CostumePoseTemplateError("Pose guidance changed. Refresh before saving.")
            value = {"revision": expected_revision + 1, "text": text}
            write_json_atomic(path, value)
            return value

    def compile(self, character, phase, costume, outerwear, body, head, *, override=None):
        if not self.master.is_file():
            raise CostumePoseTemplateError("The Pose prompt template is unavailable.")
        from zet.services.costume_pose_view_service import turn_steps
        steps = turn_steps(body, head)
        if steps is None:
            raise CostumePoseTemplateError("Choose a supported body and head turn.")
        direction = "left" if steps > 0 else "right"
        if abs(steps) == 2:
            body_instruction = (
                f"For this 90-degree head turn toward screen-{direction}, keep the feet, legs, hips, and stance fixed "
                "to Image 1. Confine any follow-through to a small, natural rotation above the waist through the "
                "shoulders and upper torso, only as needed to support the neck and clothing transition. Keep the "
                "camera, framing, outfit, lighting, and overall pose anchored to Image 1. "
                f"The body must remain readable as {body.replace('_', ' ')}. Do not rotate the whole figure."
            )
        else:
            body_instruction = (
                f"Preserve the exact body pose and torso orientation of {body.replace('_', ' ')} in Image 1. "
                "Do not rotate the torso or change the stance."
            )
        rear_instruction = ""
        if head == "BACK":
            rear_instruction = (
                " The back of the skull, hair, and nape face the camera squarely. The face points directly away, "
                "with no facial features visible."
            )
        elif head in {"BACK_LEFT_3_4", "BACK_RIGHT_3_4"}:
            side = "left" if head == "BACK_LEFT_3_4" else "right"
            rear_instruction = (
                f" Show a rear three-quarter head with the back of the skull dominant and the near {side} side "
                "visible as in Image 2. Keep facial contour limited to what Image 2 shows. The face may be fully hidden."
            )
        base = self.master.read_text(encoding="utf-8").strip().format(
            character=character, phase=phase, outfit=costume.replace("_", " ") +
            (" layered with " + outerwear.replace("_", " ") if outerwear else ""),
            body_view=body.replace("_", " "), head_view=head.replace("_", " "),
            body_instruction=body_instruction, rear_instruction=rear_instruction)
        scopes = [("shared", "", "", "", ""),
                  ("type", character, phase, "", ""),
                  ("character", character, "", "", ""),
                  ("phase", character, phase, "", ""),
                  ("outfit", character, phase, costume, outerwear)]
        parts = [base]
        provenance = [{"scope": "master", "revision": self.MASTER_VERSION}]
        feature_rules = {}
        applied_rules = []
        for scope, scoped_character, scoped_phase, scoped_costume, scoped_outerwear in scopes:
            value = self.read(scope, scoped_character, scoped_phase, scoped_costume, scoped_outerwear)
            text = override["text"] if override and override["scope"] == scope else value["text"]
            revision = override["revision"] if override and override["scope"] == scope else value["revision"]
            general, features = _split_feature_rules(text, scope, body, head)
            if general:
                parts.append(f"Additional {scope} guidance:\n{general}")
                applied_rules.append({"scope": scope, "feature_key": "", "kind": "general"})
            for key, rule in features.items():
                feature_rules[key] = {"label": rule[0], "text": rule[1], "scope": scope}
            scope_provenance = {"scope": scope, "revision": revision}
            if scope == "type":
                scope_provenance["species_id"] = self._species_id(character, phase)
            provenance.append(scope_provenance)
        pair = self.read("pair", character, phase, costume, outerwear, body, head)
        pair_text = override["text"] if override and override["scope"] == "pair" else pair["text"]
        pair_revision = override["revision"] if override and override["scope"] == "pair" else pair["revision"]
        pair_general, pair_features = _split_feature_rules(pair_text, "pair", body, head)
        for key, rule in pair_features.items():
            feature_rules[key] = {"label": rule[0], "text": rule[1], "scope": "pair"}
        if pair_general:
            parts.append(f"Exact Body {body} / Head {head} guidance:\n{pair_general}")
            applied_rules.append({"scope": "pair", "feature_key": "", "kind": "general"})
        if feature_rules:
            parts.append("Feature-specific guidance (the most specific matching scope is shown for each feature):")
            for rule in feature_rules.values():
                parts.append(f"Feature: {rule['label']} ({rule['scope']} scope)\n{rule['text']}")
            applied_rules.extend({"scope": value["scope"], "feature_key": key, "kind": "feature"}
                                 for key, value in feature_rules.items())
        provenance.append({"scope": "pair", "revision": pair_revision,
                           "body_view": body, "head_view": head,
                           "feature_scopes": {key: value["scope"] for key, value in feature_rules.items()},
                           "applied_rules": applied_rules})
        prompt = "\n\n".join(parts)
        return prompt, provenance

    def start_proposal(self, character, phase, costume, outerwear, body, head, *,
                       scope, direction, expected_revision, candidate_id=""):
        if not isinstance(direction, str) or len(direction) > 20000:
            raise CostumePoseTemplateError("Enter a focused improvement direction under 20,000 characters.")
        if not isinstance(candidate_id, str):
            raise CostumePoseTemplateError("Choose a finished pose candidate as evidence.")
        if not candidate_id and not direction.strip():
            raise CostumePoseTemplateError("Enter an improvement direction or choose a finished candidate.")
        current = self.read(scope, character, phase, costume, outerwear, body, head)
        if type(expected_revision) is not int or current["revision"] != expected_revision:
            raise CostumePoseTemplateError("Pose guidance changed. Refresh before requesting suggestions.")
        before_prompt, _ = self.compile(character, phase, costume, outerwear, body, head)
        proposal_id = uuid4().hex
        directory = self._proposal_path(proposal_id).parent / proposal_id
        directory.mkdir(parents=True, exist_ok=False)
        evidence = []
        evidence_hashes = []
        evidence_roles = []
        candidate_prompt = ""
        try:
            if candidate_id:
                from zet.services.costume_pose_service import CostumePoseService
                from zet.services.render_slot_service import verify_input
                poses = CostumePoseService(self.app)
                pair = poses.pair_detail(character, phase, costume, outerwear, body, head)
                candidate = next((item for item in pair["candidates"] if item.get("id") == candidate_id), None)
                if not candidate or candidate.get("status") != "COMPLETE":
                    raise CostumePoseTemplateError("Choose a finished candidate from this exact pose pair.")
                saved = poses._read(character, phase, costume, outerwear)["pairs"][f"{body}:{head}"]["candidates"][candidate_id]
                request = saved.get("request") or {}
                if (request.get("universe_id") != self.app.universe_id
                        or request.get("target_id") != f"{poses.repository.read(character, phase, costume, outerwear)['pose_id']}:{body}:{head}"
                        or request.get("candidate_id") != candidate_id):
                    raise CostumePoseTemplateError("Candidate production evidence does not match this pose pair.")
                verify_input({"references": request.get("inputs", [])})
                source = Path(saved.get("image_path") or "").resolve()
                if not source.is_relative_to(poses.library_root) or not source.is_file():
                    raise CostumePoseTemplateError("Candidate evidence is unavailable.")
                image_copy = directory / ("candidate" + source.suffix.lower())
                shutil.copy2(source, image_copy)
                evidence.append(str(image_copy))
                evidence_hashes.append(hashlib.sha256(image_copy.read_bytes()).hexdigest())
                evidence_roles.append("finished pose candidate")
                for index, item in enumerate(request.get("inputs", []), 1):
                    path = Path(item["path"])
                    copied = directory / f"reference-{index}{path.suffix.lower()}"
                    shutil.copy2(path, copied)
                    if hashlib.sha256(copied.read_bytes()).hexdigest() != item.get("sha256"):
                        raise CostumePoseTemplateError("Captured pose reference changed during proposal preparation.")
                    evidence.append(str(copied))
                    evidence_hashes.append(item["sha256"])
                    evidence_roles.append(f"original input {index}, {item.get('role', 'reference')}")
                candidate_prompt = str(saved.get("prompt") or request.get("prompt") or "")
            record = {"schema_version": 1, "proposal_id": proposal_id,
                "universe_id": self.app.universe_id,
                "scope": {"type": scope, "character": character, "phase": phase,
                    "costume": costume, "outerwear": outerwear, "body_view": body, "head_view": head},
                "revision": current["revision"], "before_text": current["text"],
                "before_prompt": before_prompt, "direction": direction,
                "candidate_id": candidate_id, "candidate_prompt": candidate_prompt,
                "evidence_paths": evidence, "evidence_sha256": evidence_hashes, "evidence_roles": evidence_roles,
                "status": "PROPOSING", "created_at": datetime.now(timezone.utc).isoformat()}
            write_json_atomic(self._proposal_path(proposal_id), record)
            from zet.services.ai_workflow_service import AIWorkflowService
            AIWorkflowService(self.app).submit(self._proposal_job, [proposal_id],
                service="costume_pose_template_revision", key="costume_pose_template_" + proposal_id,
                owner={"proposal_id": proposal_id, "scope": record["scope"]})
            return {key: record.get(key) for key in ("proposal_id", "scope", "revision", "status", "created_at")}
        except Exception:
            shutil.rmtree(directory, ignore_errors=True)
            self._proposal_path(proposal_id).unlink(missing_ok=True)
            raise

    def _proposal_job(self, proposal_id):
        record = self._read_proposal(proposal_id)
        scope = record["scope"]
        current = self.read(scope["type"], scope["character"], scope["phase"], scope["costume"],
                            scope["outerwear"], scope["body_view"], scope["head_view"])
        if current["revision"] != record["revision"] or current["text"] != record["before_text"]:
            raise CostumePoseTemplateError("Pose guidance changed while suggestions were being prepared.")
        if len(record.get("evidence_paths", [])) != len(record.get("evidence_sha256", [])) or any(
                not Path(path).is_file() or hashlib.sha256(Path(path).read_bytes()).hexdigest() != digest
                for path, digest in zip(record.get("evidence_paths", []), record.get("evidence_sha256", []))):
            raise CostumePoseTemplateError("Saved candidate evidence changed; start a new guidance review.")
        prompt = ("Suggest one focused improvement to this Pose guidance for the requested body/head turn. "
            "Preserve character identity and the input roles. Do not restate general instructions or invent visual facts. "
            "If the evidence indicates a defect already present in a source image or master prompt, return it as an "
            "upstream finding and do not encode it as Pose guidance. Return the complete replacement text for the "
            "selected guidance scope.\n\n"
            f"Scope: {scope['type']}\nBody view: {scope['body_view']}\nHead view: {scope['head_view']}\n"
            f"Operator direction: {record['direction']}\nCurrent scope text:\n{record['before_text']}\n\n"
            f"Compiled prompt:\n{record['before_prompt']}\n\nCandidate's original prompt:\n{record['candidate_prompt']}\n\n"
            f"Attached image order: {', '.join(record.get('evidence_roles', [])) or 'no images'}.")
        schema = {"type": "object", "properties": {"summary": {"type": "string"},
            "rationale": {"type": "string"}, "replacement": {"type": "string"},
            "upstream_findings": {"type": "array", "items": {"type": "object",
                "properties": {"source": {"type": "string"}, "finding": {"type": "string"}},
                "required": ["source", "finding"], "additionalProperties": False}}},
            "required": ["summary", "rationale", "replacement", "upstream_findings"],
            "additionalProperties": False}
        from zet.services.llm_role_service import resolve_role_model
        model = str(resolve_role_model(self.app.config, "character_prompt_review", ""))
        answer, runtime = self.app.ai_proxy_service.ai_proxy_path_service.jobs.generate_json(
            model, "", prompt, schema, [Path(path) for path in record.get("evidence_paths", [])],
            task_type="character_template_revision", role="template_revision",
            render_context={"operation": "mixed", "bindings_owned_by_zet": True},
            workflow="costume-pose", owner={"proposal_id": proposal_id, "candidate_id": record.get("candidate_id", "")})
        if not isinstance(answer, dict) or not isinstance(answer.get("replacement"), str):
            raise CostumePoseTemplateError("Pose guidance review returned an invalid proposal.")
        replacement = answer["replacement"]
        if len(replacement) > 12000:
            raise CostumePoseTemplateError("Suggested guidance exceeds the 12,000 character limit.")
        after_prompt, provenance = self.compile(scope["character"], scope["phase"], scope["costume"],
            scope["outerwear"], scope["body_view"], scope["head_view"],
            override={"scope": scope["type"], "revision": record["revision"] + 1, "text": replacement})
        allowed_sources = {"costume-dressing", "head-image-edit"}
        findings = answer.get("upstream_findings")
        if not isinstance(findings, list) or any(not isinstance(item, dict)
                or item.get("source") not in allowed_sources or not isinstance(item.get("finding"), str)
                for item in findings):
            raise CostumePoseTemplateError("Pose guidance review returned an invalid upstream finding.")
        record.update(status="READY", model=model, summary=str(answer.get("summary", "")),
            rationale=str(answer.get("rationale", "")), replacement=replacement,
            after_prompt=after_prompt, after_provenance=provenance, upstream_findings=findings, runtime=runtime)
        write_json_atomic(self._proposal_path(proposal_id), record)

    def proposal(self, proposal_id):
        record = self._read_proposal(proposal_id)
        if record.get("status") == "PROPOSING":
            from zet.services.ai_workflow_service import AIWorkflowService
            workflows = AIWorkflowService(self.app)
            workflow_id = "costume_pose_template_" + proposal_id
            workflow = None
            for path in (workflows.local_root / (workflow_id + ".json"), workflows.root / (workflow_id + ".json")):
                try:
                    item = workflows._read(path)
                    if workflow is None or item.get("updated_at", "") > workflow.get("updated_at", ""):
                        workflow = item
                except (OSError, ValueError):
                    continue
            if workflow and workflow.get("status") in {"FAILED", "CANCELLED", "COMPLETE"}:
                record.update(status="FAILED", error=workflow.get("error") or
                    "Pose guidance review ended without saving a proposal.")
                write_json_atomic(self._proposal_path(proposal_id), record)
        fields = ("proposal_id", "scope", "revision", "before_text", "before_prompt",
                  "direction", "candidate_id", "candidate_prompt", "status", "created_at",
                  "summary", "rationale", "replacement", "after_prompt", "after_provenance",
                  "upstream_findings", "error", "accepted_revision")
        return {field: record[field] for field in fields if field in record}

    def accept_proposal(self, proposal_id, expected_revision):
        record = self.proposal(proposal_id)
        if record.get("status") != "READY":
            raise CostumePoseTemplateError("Wait for a ready Pose guidance proposal before saving it.")
        if expected_revision != record.get("revision"):
            raise CostumePoseTemplateError("Pose guidance changed since this proposal. Review the current scope first.")
        scope = record["scope"]
        saved = self.save(scope["type"], scope["character"], scope["phase"], scope["costume"],
            scope["outerwear"], record["replacement"], expected_revision,
            scope["body_view"], scope["head_view"])
        record.update(status="ACCEPTED", accepted_revision=saved["revision"])
        write_json_atomic(self._proposal_path(proposal_id), record)
        return {"status": record["status"], "revision": saved["revision"], "proposal_id": proposal_id}
