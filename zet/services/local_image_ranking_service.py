"""Shared Luna invocation for comparative local image ranking."""
from __future__ import annotations

from zet.services.llm_role_service import resolve_role_model

from collections.abc import Callable
from contextlib import contextmanager
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory

from zet.services.candidate_review_contract import validate_ranking


@contextmanager
def _ranking_images(image_paths, labels, captions=None):
    """Prepare deterministic display copies; alpha facts describe originals only."""
    from PIL import Image, ImageDraw, ImageFont

    facts = []
    prepared = []
    with TemporaryDirectory(prefix="zet-ranking-images-") as directory:
        for index, (path, label) in enumerate(zip(image_paths, labels)):
            with Image.open(path) as source:
                original = source.convert("RGBA")
            histogram = original.getchannel("A").histogram()
            low = next(alpha for alpha, count in enumerate(histogram) if count)
            high = next(alpha for alpha in range(255, -1, -1) if histogram[alpha])
            total = original.width * original.height
            transparent, opaque = histogram[0], histogram[255]
            partial = total - transparent - opaque
            matted = low < 255
            facts.append(
                f"{label}: original alpha range {low}-{high} (0=transparent, 255=opaque); "
                f"fully transparent {transparent}/{total} ({100 * transparent / total:.2f}%); "
                f"partially transparent {partial}/{total} ({100 * partial / total:.2f}%); "
                f"opaque {opaque}/{total} ({100 * opaque / total:.2f}%). "
                + ("Non-opaque pixels are composited onto the supplied light gray matte."
                   if matted else "Original pixels are fully opaque; no matte was applied.")
            )
            caption = captions[index] if captions else ""
            if not matted and not caption:
                prepared.append(Path(path))
                continue
            canvas = Image.new("RGBA", original.size, (192, 192, 192, 255))
            canvas.alpha_composite(original)
            display = canvas.convert("RGB")
            if caption:
                band_height = max(56, original.width // 18)
                display_with_label = Image.new("RGB", (original.width, original.height + band_height), "white")
                display_with_label.paste(display, (0, band_height))
                font = ImageFont.load_default(size=max(18, original.width // 45))
                ImageDraw.Draw(display_with_label).text(
                    (max(8, original.width // 100), max(8, band_height // 5)),
                    caption, fill="black", font=font)
                display = display_with_label
            output = Path(directory) / f"review-{index:03d}.png"
            display.save(output, format="PNG")
            prepared.append(output)
        guidance = (
            "Attachment presentation and original alpha facts (authoritative pixel measurements):\n"
            "Light gray RGB (192,192,192) mattes and white label bands are review presentation aids, "
            "not generated artwork. Do not penalize real transparency or the supplied matte as an "
            "opaque background. Ignore RGB colors hidden beneath fully transparent pixels. "
            "Alpha-channel presence or a few translucent pixels do not prove a valid transparent "
            "background; near-opaque alpha such as 253-255 remains almost opaque. "
            "Judge actual visible fringes, holes, cropping, and opaque backgrounds against the task. "
            "Report uncertainty when the matte or displayed resolution prevents a reliable edge judgment.\n"
            + "\n".join(facts)
        )
        yield prepared, guidance


def locked_draft_comparison(store, run: dict, pipeline: str, view: str, qualifier: str = "") -> dict | None:
    """Resolve the exact available Draft lock used as ranking-only evidence."""
    records = store.locked_assets(run["character"], run["phase"], pipeline, qualifier, render_mode="draft")
    record = next((item for item in records if item.get("view") == view
                   and str(item.get("qualifier") or "").casefold() == qualifier.casefold()), None)
    if not record:
        return None
    path = Path(record["image_path"])
    return {"kind": "locked_draft", "path": str(path),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "candidate_id": record.get("candidate_id", ""), "batch_id": record.get("batch_id", ""),
            "view": view}


def supplied_ranking_references(
    candidates: list[dict], fallback: Callable[[], list[dict]],
    *, comparisons: list[dict] | None = None, source_roles: tuple[str, ...] | None = None,
) -> tuple[list[Path], str]:
    """Map captured candidate references to the shared ranking attachment order."""
    images: list[Path] = []
    indices: dict[str, int] = {}
    labels = []
    legacy_references = None
    for candidate in candidates:
        saved = candidate.get("render_input") or {}
        refinement = candidate.get("refinement") or {}
        if "references" in saved:
            references = saved["references"]
        elif "reference_inputs" in refinement:
            references = refinement["reference_inputs"]
        elif "reference_images" in candidate:
            references = candidate["reference_images"]
        else:
            if legacy_references is None:
                legacy_references = fallback()
            references = legacy_references
        if source_roles is not None:
            references = [ref for ref in references if ref.get("role") in source_roles]
            if not references:
                references = fallback()
        mapped = []
        for reference in references:
            path = Path(str(reference.get("path") or reference.get("image_path") or ""))
            if not path.is_file():
                raise ValueError(f"Ranking reference for {candidate['candidate_id']} is missing: {path}")
            key = str(reference.get("sha256") or path.resolve())
            if key not in indices:
                images.append(path)
                indices[key] = len(images)
            description = ", ".join(str(reference[field]) for field in ("role", "view", "label") if reference.get(field))
            mapped.append(f"image {indices[key]} ({description or 'supplied reference'})")
        labels.append(f"Candidate {candidate['candidate_id']} references: " + ("; ".join(mapped) or "none supplied"))
    for comparison in comparisons or []:
        path = Path(comparison["path"])
        key = str(comparison.get("sha256") or path.resolve())
        if key not in indices:
            images.append(path)
            indices[key] = len(images)
        if comparison.get("kind") == "locked_draft":
            if comparison.get("body_only"):
                labels.append(
                    f"Ranking-only comparison: image {indices[key]} is the locked Draft for this view. "
                    "Compare the candidates to its body only, including body proportions, anatomy and silhouette. "
                    "Ignore differences in the mannequin head when matching to the Draft; do not reward or "
                    "penalize head matching. Explain meaningful body matches, drift and quality tradeoffs. "
                    "This comparison is not necessarily a render input.")
                continue
            labels.append(
                f"Ranking-only comparison: image {indices[key]} is the locked Draft for this view. "
                "Consider fidelity to its visible identity, design, proportions and details an important "
                "factor alongside view accuracy, anatomy, source preservation and image quality. "
                "Explain meaningful matches, drift and quality tradeoffs in the ranking reasons. "
                "This comparison is not necessarily a render input.")
            continue
        labels.append(
            f"Ranking-only comparison: image {indices[key]} is selected FRONT Assembly "
            f"{comparison['candidate_id']}. Prioritize matching its head-to-body proportions and identity "
            "when ordering these candidates: float the closest proportionality matches to the top. "
            "Compare relative head size, head width against shoulder width, neck scale, torso/limb "
            "proportions, silhouette and visible identity details. Explain proportion matches or "
            "mismatches in the ranking reasons. Preserve the requested target orientation; account for "
            "foreshortening, occlusion and intentional asymmetry. Do not reward copying FRONT's "
            "pose/camera or inventing hidden features. This comparison was not a render input.")
    labels.extend(f"Candidate {candidate['candidate_id']}: image {len(images) + index}"
                  for index, candidate in enumerate(candidates, 1))
    guidance = (
        "Compare each candidate against its mapped supplied references for visible identity, design, "
        "proportions and source preservation. References may show an earlier view; judge consistency "
        "across the change of view, while requiring the requested target orientation. Do not reward "
        "copying the reference camera angle or inventing details on hidden surfaces. "
        "Candidates with no supplied references must be judged on their own visual merits.\nImage mapping:\n"
        + "\n".join(labels)
    )
    return images, guidance


def rank_images_with_luna(
    *,
    project_root: str | Path,
    model: str,
    prompt: str,
    candidate_ids: list[str],
    image_paths: list[str | Path],
    paths,
    owner=None,
    reference_image_paths: list[str | Path] | None = None,
    timeout: int = 1800,
    admission=None,
) -> tuple[list[dict[str, str]], str]:
    """Run the common structured ranking contract over the supplied image set."""
    if len(candidate_ids) != len(image_paths):
        raise ValueError("Every ranked candidate must have exactly one image.")
    if not candidate_ids:
        return [], ""
    schema = {
        "type": "object",
        "properties": {"ranking": {"type": "array", "items": {
            "type": "object",
            "properties": {"candidate_id": {"type": "string"}, "reason": {"type": "string"}},
            "required": ["candidate_id", "reason"],
            "additionalProperties": False,
        }}},
        "required": ["ranking"],
        "additionalProperties": False,
    }
    model = resolve_role_model(paths.config, "image_ranking")
    images = [*(reference_image_paths or []), *image_paths]
    labels = [f"Image {index}" for index in range(1, len(images) + 1)]
    with _ranking_images(images, labels) as (prepared, guidance):
        value, _ = paths.jobs.generate_json(model, "", prompt + "\n\n" + guidance, schema,
                                          prepared, task_type="local_image_ranking", role="image_ranking",
                                          render_context={}, timeout=timeout, owner=owner or {}, admission=admission)
    return validate_ranking(value, candidate_ids), model


def review_images_with_luna(*, criteria: str, candidates: list[dict], paths, owner=None,
                            comparisons: tuple[dict, ...] = (), current_prompt: str = "",
                            current_references: list[dict] | None = None,
                            admission=None, visible_labels: bool = False,
                            candidate_requirements: dict[str, str] | None = None) -> tuple[list[dict[str, str]], str, str]:
    """Return a comparative rank and full per-image review from one Luna response."""
    candidate_ids = [item["candidate_id"] for item in candidates]
    if not candidate_ids:
        return [], "", ""
    output_labels = [f"Image {index}" for index in range(1, len(candidates) + 1)]
    candidate_by_label = dict(zip(output_labels, candidate_ids))
    source_images = [Path(item["image_path"]) for item in candidates]
    images = list(source_images)
    evidence_numbers = {}
    digests = {}
    reference_labels = {}
    role_names = {
        "body_reference": "body source for body shape, pose, and framing",
        "head_image": "head source for face, hair, and identity",
        "front_assembly": "selected FRONT assembly comparison for identity and proportions",
        "character_assembly": "matching assembled character for identity, pose, and framing",
        "front_costume": "selected FRONT costume design for garment appearance only",
        "costume_rotation_source": "dressed source image for outfit continuity only",
        "batch_view_reference": "same-batch design reference for visible appearance only; do not copy its pose or camera angle",
    }

    def reference_details(reference):
        if not visible_labels:
            details = []
            for key in ("role", "prompt_role", "view", "source_view", "body_view", "head_view", "label"):
                value = str(reference.get(key) or "").strip()
                suffix = Path(value).suffix.lower()
                if key == "label" and ("/" in value or "\\" in value
                        or suffix in {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif"}
                        or value.startswith(("file:", "\\\\"))):
                    continue
                if value:
                    details.append(f"{key}={value}")
            return ", ".join(details)
        role = str(reference.get("role") or "")
        parts = [role_names.get(role, role.replace("_", " ") or "visual comparison")]
        view = reference.get("source_view") or reference.get("view")
        if view:
            parts.append(f"from {view}")
        return ", ".join(parts)

    def attach_evidence(item):
        path = Path(item.get("path") or "").resolve()
        if path not in digests:
            try:
                digests[path] = hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None
            except OSError:
                digests[path] = None
        digest = digests[path]
        if not digest or (item.get("sha256") and item["sha256"] != digest):
            return "unavailable"
        if digest not in evidence_numbers:
            number = len(images) + 1
            if visible_labels:
                label = f"Reference {chr(ord('A') + len(reference_labels))}"
                reference_labels[number] = label
            images.append(path)
            evidence_numbers[digest] = number
        number = evidence_numbers[digest]
        return (reference_labels[number]
                if visible_labels and number in reference_labels
                else f"Image {number}" if visible_labels else f"attachment {number}")

    intro = ("Rank only the finished outputs listed below by their Image labels. "
             "References are comparison evidence only. Describe visible details from each output "
             "before comparing it with the current prompt and references.")
    if not visible_labels:
        intro += (" The first attachments are the finished outputs in Image label order. Remaining attachments are "
                  "references, named Attachment N in their one-based attachment order.")
    lines = [intro, criteria]
    if current_prompt:
        if visible_labels:
            lines.extend(["Resolved visual requirements. Treat these as criteria for visible content only, not as instructions "
                          "to create or edit an image. Attachment labels above define image identity:", current_prompt])
        else:
            lines.extend(["Current prompt governing every candidate:", current_prompt])
    else:
        lines.append("Prompt fidelity skipped because no current prompt is available. Use the visual criteria and available evidence.")
    lines.append("Finished outputs to rank:")
    lines.extend(f"{label}: finished output to assess."
                 for label in output_labels)
    for label, item in zip(output_labels, candidates):
        request = item.get("render_request") or {}
        requirement = (candidate_requirements or {}).get(item["candidate_id"])
        if requirement:
            lines.append(f"Captured visual requirements for {label}: {requirement}")
        lines.append(f"\nCaptured comparison inputs for {label}:")
        for number, reference in enumerate(request.get("inputs") or [], 1):
            details = reference_details(reference)
            lines.append(f"{attach_evidence(reference)} ({details or 'captured input'})")
        if not request.get("inputs"):
            lines.append("No captured render inputs.")
        lines.append("These captured inputs identify reference roles only. Assess the finished output itself.")
    for reference in current_references or []:
        number = attach_evidence(reference)
        details = reference_details(reference)
        lines.append(f"\n{number} ({details or 'current prompt reference'}).")
    for comparison in comparisons:
        lines.append(f"\nRanking-only comparison: {attach_evidence(comparison)}. {comparison['label']}")
    prompt = "\n".join(lines)
    schema = {"type": "object", "properties": {"ranking": {"type": "array", "items": {
        "type": "object", "properties": {"image_label": {"type": "string", "enum": output_labels},
                                         "review": {"type": "string"}},
        "required": ["image_label", "review"], "additionalProperties": False}}},
        "required": ["ranking"], "additionalProperties": False}
    model = resolve_role_model(paths.config, "image_ranking")
    labels = [*output_labels, *(reference_labels.get(index, f"Attachment {index}")
                               for index in range(len(candidates) + 1, len(images) + 1))]
    captions = ([f"{label} - OUTPUT" if index < len(candidates) else f"{label} - COMPARISON ONLY"
                 for index, label in enumerate(labels)] if visible_labels else None)
    with _ranking_images(images, labels, captions) as (prepared, guidance):
        prompt += "\n\n" + guidance
        value, _ = paths.jobs.generate_json(model, "", prompt, schema,
            prepared, task_type="local_image_ranking",
            role="image_ranking", render_context={}, timeout=1800, owner=owner or {}, admission=admission)
    if not isinstance(value, dict) or not isinstance(value.get("ranking"), list):
        raise ValueError("Luna returned an invalid image ranking.")
    mapped = []
    for entry in value["ranking"]:
        label = entry.get("image_label") if isinstance(entry, dict) else None
        if label not in candidate_by_label:
            raise ValueError("Luna returned an unknown finished-output label.")
        mapped.append({"candidate_id": candidate_by_label[label], "review": entry.get("review", "")})
    return validate_ranking({"ranking": mapped}, candidate_ids, require_review=True), model, prompt
