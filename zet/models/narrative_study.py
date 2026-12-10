"""Universe-owned manual narrative studies."""
from dataclasses import dataclass, field
from uuid import uuid4


ESTABLISHED_FIELDS = (
    "motivations", "temperament", "relationships", "history", "voice",
    "behavioral_tendencies", "purpose", "significance", "rules",
    "creative_constraints",
)
STUDY_KINDS = {"character", "prop", "environment", "other"}


def new_study_id() -> str:
    return uuid4().hex


@dataclass
class NarrativeStudy:
    title: str
    kind: str = "character"
    id: str = field(default_factory=new_study_id)
    version: int = 1
    universe_id: str = ""
    revision: int = 1
    established: dict[str, str] = field(default_factory=dict)
    notes: str = ""
    questions: str = ""
    source_links: list[dict] = field(default_factory=list)
    supporting_asset_ids: list[str] = field(default_factory=list)
    created_at: str = ""
    updated_at: str = ""
