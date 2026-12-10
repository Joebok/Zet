"""Image Generation admission, conflict protection and atomic rewrite application."""
from copy import deepcopy
import hashlib
import json

from zet.services.ai_workflow_service import AIWorkflowService
from zet.services.prompt_rewrite_service import PromptRewriteService
from zet.services.render_slot_service import RenderSlotConflict


class ImageGenerationPromptRewriteService:
    def __init__(self, generator):
        self.generator = generator
        self.core = PromptRewriteService(generator.zet_app)

    @staticmethod
    def context(board):
        inputs = deepcopy(board["inputs"])
        inputs.setdefault("mode", "txt2img")
        if inputs["mode"] not in {"txt2img", "img2img"}:
            raise ValueError("Choose a valid generation mode.")
        refs = [ref for ref in inputs.get("reference_images", []) if ref.get("image")]
        inputs["reference_images"] = refs if inputs["mode"] == "img2img" else []
        return inputs

    @classmethod
    def basis(cls, board):
        return hashlib.sha256(json.dumps(cls.context(board), sort_keys=True).encode()).hexdigest()

    def status(self, workspace):
        with workspace.locked():
            board = workspace._load()
            state = board.get("prompt_rewrite", {})
            result = {"revision": board["revision"], "basis": self.basis(board), "receipt": state.get("receipt")}
            if state.get("request_id"):
                job = self.core.read(state["request_id"])
                result.update({key: job.get(key) for key in ("id", "status", "error", "prompt", "model")})
                result["captured_basis"] = state["basis"]
            return result

    def action(self, workspace, operation, payload):
        with workspace.locked():
            board = workspace._load()
            state = board.setdefault("prompt_rewrite", {})
            request_id = payload.get("client_request_id") if operation == "rewrite" else payload.get("request_id")
            self.core.folder(request_id)
            if operation == "rewrite" and state.get("request_id") == request_id:
                pass  # Re-submit the same durable continuation if admission was interrupted.
            elif (operation in {"rewrite-apply", "rewrite-undo"}
                  and (state.get("receipt") or {}).get("request_id") == request_id
                  and (operation == "rewrite-apply" or state["receipt"].get("undone"))):
                return workspace._detail(board)
            else:
                workspace._check_revision(board, payload)
                if operation == "rewrite":
                    if state.get("request_id") and self.core.read(state["request_id"])["status"] == "RUNNING":
                        raise RenderSlotConflict("Wait for the current rewrite to finish.")
                    instructions = payload.get("instructions")
                    context = self.context(board)
                    if not isinstance(instructions, str) or not instructions.strip() or not str(context.get("prompt", "")).strip():
                        raise ValueError("Enter a prompt and rewrite instructions.")
                    if context["mode"] == "img2img" and not context["reference_images"]:
                        raise ValueError("Attach an image for Image to image rewriting.")
                    if (self.core.folder(request_id) / "request.json").exists():
                        raise RenderSlotConflict("Use a new identity for a new rewrite.")
                    self.core.prepare(request_id, {"image_generation_asset_id": workspace.asset_id}, context, instructions)
                    state.update(request_id=request_id, basis=self.basis(board))
                elif operation == "rewrite-undo":
                    receipt = state.get("receipt") or {}
                    if receipt.get("request_id") != request_id:
                        raise RenderSlotConflict("This is no longer the latest rewrite.")
                    if receipt.get("undone"):
                        return workspace._detail(board)
                    if board["inputs"].get("prompt") != receipt["after"]:
                        raise RenderSlotConflict("The prompt changed after rewriting.")
                    board["inputs"]["prompt"] = receipt["before"]
                    receipt["undone"] = True
                else:
                    if state.get("request_id") != request_id:
                        raise RenderSlotConflict("This rewrite is no longer current.")
                    if operation == "rewrite-discard":
                        state.pop("request_id")
                    elif operation == "rewrite-apply":
                        receipt = state.get("receipt") or {}
                        if receipt.get("request_id") == request_id:
                            return workspace._detail(board)
                        job = self.core.read(request_id)
                        expected = payload.get("basis") if payload.get("explicit") else state["basis"]
                        if job["status"] != "READY" or self.basis(board) != expected:
                            raise RenderSlotConflict("Rewrite ready; inputs changed. Review before replacing the prompt.")
                        state["receipt"] = {"request_id": request_id, "before": board["inputs"].get("prompt", ""),
                                             "after": job["prompt"], "model": job.get("model")}
                        board["inputs"]["prompt"] = job["prompt"]
                    else:
                        raise ValueError("Unknown rewrite action.")
                workspace._save(board)
        if operation == "rewrite":
            AIWorkflowService(self.generator.zet_app).submit(self.core._run, [request_id], service="prompt_rewrite",
                key="rewrite-" + request_id, owner={"image_generation_asset_id": workspace.asset_id})
        return workspace.detail()
