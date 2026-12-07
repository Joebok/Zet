"""Shared issue labels used by worker checkpoints and project synchronization."""

WORKFLOW_LABELS = frozenset({"codex-ready", "in-progress", "needs-input", "needs-review", "plan-ready"})
STARTED_LABELS = frozenset({"in-progress", "needs-input", "needs-review", "plan-ready"})
ATTENTION_LABELS = frozenset({"needs-input", "needs-review", "plan-ready"})
MANUAL_STAGES = frozenset({"Ready to ship", "On Test"})
