"""Shared machine-local state and checkout identity for the issue worker."""
from __future__ import annotations

from zet.repositories.task_workflow_repository import TaskWorkflowRepository
from zet.services.github_client import GitHubClient, validate_repository


class TaskService:
    def __init__(self, repository: str, timeout_seconds: float = 20, *, state_root, github=None):
        self.repository = validate_repository(repository)
        self.github = github or GitHubClient(repository, timeout_seconds)
        self.store = TaskWorkflowRepository(state_root)
