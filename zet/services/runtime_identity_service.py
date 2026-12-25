"""Resolve the running checkout revision and commit timestamp."""
from __future__ import annotations

import re
import subprocess
from pathlib import Path


class RuntimeIdentityService:
    def __init__(self, project_root: str | Path):
        self.revision = self._revision(project_root)
        self.revision_at = self._revision_timestamp(project_root, self.revision)

    @staticmethod
    def _revision(project_root):
        try:
            result = subprocess.run(
                ["git", "-C", str(project_root), "rev-parse", "HEAD"],
                capture_output=True,
                text=True,
                timeout=2,
            )
            value = result.stdout.strip()
            return value if result.returncode == 0 and re.fullmatch(r"[0-9a-f]{40}", value) else None
        except (OSError, subprocess.TimeoutExpired):
            return None

    @staticmethod
    def _revision_timestamp(project_root, revision):
        if not revision:
            return None
        try:
            result = subprocess.run(
                ["git", "-C", str(project_root), "show", "-s", "--format=%cI", revision],
                capture_output=True,
                text=True,
                timeout=2,
            )
            value = result.stdout.strip()
            valid = r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[+-]\d{2}:\d{2}"
            return value if result.returncode == 0 and re.fullmatch(valid, value) else None
        except (OSError, subprocess.TimeoutExpired):
            return None
