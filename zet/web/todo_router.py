"""Transport for saved workspace reminders."""
from fastapi import APIRouter, HTTPException, Query

from zet.services.todo_service import TodoService


def create_todo_router(resolve_app):
    router = APIRouter()

    def service(universe_id):
        app = resolve_app()
        if not universe_id or universe_id != app.universe_id:
            raise HTTPException(status_code=404, detail="The requested universe is not active.")
        return TodoService(app)

    @router.get("/api/todo")
    def listing(universe_id: str = Query("")):
        return service(universe_id).list()

    @router.delete("/api/todo/{reminder_id}")
    def dismiss(reminder_id: str, universe_id: str = Query("")):
        if len(reminder_id) != 32 or any(char not in "0123456789abcdef" for char in reminder_id):
            raise HTTPException(status_code=404, detail="Reminder not found.")
        store = service(universe_id)
        if not store.dismiss(reminder_id):
            raise HTTPException(status_code=404, detail="Reminder not found.")
        return {"dismissed": True}

    @router.post("/api/todo/{reminder_id}/luna-review")
    def luna_review(reminder_id: str, universe_id: str = Query("")):
        store = service(universe_id)
        owner = store.get_board_reminder(reminder_id)
        if not owner:
            raise HTTPException(status_code=404, detail="Review reminder not found.")
        app = resolve_app()
        try:
            if "container_id" in owner:
                from zet.services.character_asset_container_service import CharacterAssetContainerService
                CharacterAssetContainerService(app).luna_review(
                    owner["character"], owner["phase"], owner["pipeline"], owner.get("costume", ""), owner["view"],
                    outerwear=owner.get("outerwear", ""))
            elif {"story", "scene", "target"} <= owner.keys():
                app.narrative_generation_service.luna_review(owner["story"], owner["scene"], owner["target"])
            else:
                value = app.minor_character_service._read(owner["session_id"])
                app.minor_character_service.text_action(owner["session_id"], owner["view"], "luna-review",
                                                        {"revision": value["revision"]})
        except (ValueError, KeyError, FileNotFoundError) as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        return {"started": True}

    return router
