"""Canonical turn relationships used by Costume Pose prompts and pair boards."""

from zet.services.view_conditioning_service import VIEW_ORDER


SUPPORTED_TURN_STEPS = (2, 1, -1, -2)


def turn_steps(body_view: str, head_view: str) -> int | None:
    """Return the signed shortest supported turn from body to head."""
    if body_view not in VIEW_ORDER or head_view not in VIEW_ORDER:
        return None
    offset = (VIEW_ORDER.index(head_view) - VIEW_ORDER.index(body_view)) % len(VIEW_ORDER)
    if offset == len(VIEW_ORDER) // 2:
        return 2
    signed_offset = offset if offset < len(VIEW_ORDER) // 2 else offset - len(VIEW_ORDER)
    return signed_offset if abs(signed_offset) in {1, 2} else None
