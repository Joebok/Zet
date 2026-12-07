"""Pure identity and bounded storage traversal for character containers."""
from pathlib import Path
from urllib.parse import quote


def normalized(scope):
    value = dict(scope)
    value.setdefault("outerwear", "")
    return value


def container_path(library_root, scope):
    parts = [scope["character"], scope["phase"], scope["pipeline"], scope["costume"] or "_"]
    root = Path(library_root).resolve() / "_state" / "CharacterAssetContainers"
    path = root.joinpath(*(quote(part, safe="-_.") for part in parts))
    if scope.get("outerwear"):
        path = path / "outerwear" / quote(scope["outerwear"], safe="-_.")
    if not path.resolve().is_relative_to(root):
        raise ValueError("Container path escapes its library.")
    return path / "container.json"


def container_paths(pipeline_dir):
    for base in Path(pipeline_dir).iterdir():
        if not base.is_dir() or base.resolve().parent != Path(pipeline_dir).resolve():
            continue
        yield base / "container.json"
        variants = base / "outerwear"
        if variants.is_dir() and variants.resolve().parent == base.resolve():
            for layer in variants.iterdir():
                if layer.is_dir() and layer.resolve().parent == variants.resolve():
                    yield layer / "container.json"


def category(scope, view):
    from zet.services.local_asset_store_service import LocalAssetStoreService
    if not scope.get("outerwear"):
        return LocalAssetStoreService.key(scope["pipeline"], view, scope.get("costume", ""))
    return f"costume-dressing:{scope['costume']}:outerwear:{scope['outerwear']}:{view}"


def template_containers(library_root, character, phase, costume):
    import json
    scope = {"character": character, "phase": phase, "pipeline": "costume-dressing", "costume": costume}
    pipeline = container_path(library_root, scope).parent.parent
    if not pipeline.is_dir():
        return []
    result = []
    encoded = quote(costume, safe="-_.")
    for path in container_paths(pipeline):
        relative = path.relative_to(pipeline).parts
        if relative[0] != encoded and not (len(relative) == 4 and relative[1] == "outerwear" and relative[2] == encoded):
            continue
        if not path.is_file():
            if path.parent.is_dir() and any(child.name not in {"container.lock", "outerwear"} for child in path.parent.iterdir()):
                raise ValueError("An affected Dressing container is incomplete.")
            continue
        record = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(record, dict) or record.get("schema_version") not in {1, 2}:
            raise ValueError("An affected Dressing container has an unsupported format.")
        boards = record.get("boards")
        if not isinstance(boards, dict) or any(not isinstance(board, dict) or not isinstance(board.get("candidates"), dict) or any(not isinstance(candidate, dict) for candidate in board["candidates"].values()) for board in boards.values()):
            raise ValueError("An affected Dressing container has invalid board state.")
        identity = record.get("scope", {})
        if identity.get("costume") != costume and identity.get("outerwear") != costume:
            continue
        if (identity.get("character") != character or identity.get("phase") != phase
                or container_path(library_root, identity).resolve() != path.resolve()):
            raise ValueError("Container identity does not match its location.")
        result.append((path, record))
    return result


def combination_token(base, outerwear):
    """An unambiguous token for consumers with a single target identifier."""
    return f"{len(base)}-{base}-{len(outerwear)}-{outerwear}"
