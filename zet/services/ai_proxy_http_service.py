"""Ollama chat transport through the configured AI_Proxy HTTP listener."""
from __future__ import annotations

import json
from urllib import error, request


class AIProxyHttpService:
    def __init__(self, base_url: str):
        self.base_url = str(base_url or "").rstrip("/")

    def available(self):
        if not self.base_url:
            return False
        try:
            with request.urlopen(self.base_url + "/_proxy/status", timeout=2) as response:
                return response.status == 200 and isinstance(json.loads(response.read(65536)), dict)
        except (OSError, ValueError, error.URLError):
            return False

    def prepare_chat(self, model: str, messages: list[dict], *, role="general_chat", context=None, base_system="", schema=None,
                     prepared_instructions=None):
        if prepared_instructions is None:
            from zet.services.llm_skill_service import prepare_instructions
            prepared = prepare_instructions(role, model, base_system, context or {}, schema)
        else:
            prepared = dict(prepared_instructions)
        payload = [dict(message) for message in messages]
        if prepared["system"]:
            payload.insert(0, {"role": "system", "content": prepared["system"]})
        prepared["messages"] = payload
        import hashlib
        prepared["llm_guidance"]["messages_sha256"] = hashlib.sha256(json.dumps(payload, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
        return prepared

    def chat(self, model: str, messages: list[dict], *, timeout: float = 7600, prepared=None):
        if not self.base_url:
            raise RuntimeError("Configure AIProxy.HttpBaseURL to use local chat models.")
        prepared = prepared or {"messages": messages}
        body = self.request_body(model, prepared)
        req = request.Request(self.base_url + "/api/chat", body,
                              {"Content-Type": "application/json"}, method="POST")
        with request.urlopen(req, timeout=timeout) as response:
            raw = response.read(2 * 1024 * 1024 + 1)
            if len(raw) > 2 * 1024 * 1024:
                raise ValueError("The local model response exceeds 2 MiB.")
            value = json.loads(raw)
            content = value.get("message", {}).get("content")
            if not isinstance(content, str) or value.get("done") is False:
                raise ValueError("The local model returned an incomplete chat response.")
            if value.get("done_reason") == "length":
                raise ValueError("The local model answer reached the 1,024-token limit.")
            return content, {"request_id": response.headers.get("X-AI-Proxy-Request-ID", ""),
                             "model": value.get("model", model), "done_reason": value.get("done_reason", "")}

    @staticmethod
    def request_body(model: str, prepared: dict) -> bytes:
        return json.dumps({"model": model.removeprefix("ollama:"), "messages": prepared["messages"],
                           "stream": False, "options": {"num_ctx": 8192, "num_predict": 1024}},
                          ensure_ascii=False).encode("utf-8")
