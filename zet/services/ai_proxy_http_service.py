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

    def chat(self, model: str, messages: list[dict], *, timeout: float = 7600):
        if not self.base_url:
            raise RuntimeError("Configure AIProxy.HttpBaseURL to use local chat models.")
        body = json.dumps({"model": model.removeprefix("ollama:"), "messages": messages,
                           "stream": False,
                           "options": {"num_ctx": 8192, "num_predict": 1024}},
                          ensure_ascii=False).encode("utf-8")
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
