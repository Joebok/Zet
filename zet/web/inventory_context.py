"""HTTP surfaces whose actions read or write universe-owned Inventory records."""

INVENTORY_API_ROOTS = (
    "/api/entity-library", "/api/image-catalog", "/api/file", "/api/narrative-studies",
    "/api/narrative", "/api/image-generation", "/api/character-containers",
    "/api/minor-characters", "/api/character-wizard", "/api/costume-wizard",
    "/api/identity-keys", "/api/general-chat",
    "/api/costumes", "/api/local",
    "/api/assets", "/api/render-review", "/api/render-console",
    "/api/turnarounds", "/api/expressions", "/api/scene-appearances",
    "/api/phase-comparison", "/api/compare",
    "/api/character", "/api/character-phase", "/api/stories", "/api/zines",
    "/api/scene-image-picker", "/api/pipeline-controls/batch-render-reset",
)


def requires_inventory_universe(path: str) -> bool:
    if path == "/api/downtime-boards/enrollment":
        return True
    return any(path == root or path.startswith(root + "/") for root in INVENTORY_API_ROOTS)


def inventory_request_universe(headers, query) -> str:
    """Reject ambiguity before selecting an app or touching its storage."""
    values = [value.strip() for value in (
        *headers.getlist("x-zet-universe"), *query.getlist("universe_id"))]
    if not values or any(not value for value in values):
        raise ValueError("An explicit universe is required for Inventory operations.")
    if len(set(values)) != 1:
        raise ValueError("Inventory request universe values disagree.")
    return values[0]
