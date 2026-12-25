"""Authenticated loopback routes used by the scheduled issue worker."""
from collections.abc import Callable

from fastapi import APIRouter, Body, HTTPException, Request


def create_worker_router(provider: Callable) -> APIRouter:
    router = APIRouter(prefix="/api/tasks/worker", tags=["issue worker"])

    @router.post("/{action}")
    def worker_action(action: str, request: Request, payload: dict = Body(...)):
        try:
            bridge = provider()
            return bridge.execute(action, payload, request.headers.get("authorization", ""),
                                  request.client.host if request.client else "")
        except (ValueError, RuntimeError) as exc:
            raise HTTPException(getattr(exc, "status_code", 503), str(exc)) from exc

    return router
