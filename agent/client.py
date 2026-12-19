"""Stdlib OpenAI-compatible HTTP client for local VisionPsy2-850M (`llama-server`)."""

from __future__ import annotations

import base64
import json
import time
from dataclasses import dataclass
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class VisionPsyClientError(RuntimeError):
    """Raised when the local VisionPsy2-850M server cannot be reached or fails."""


@dataclass(frozen=True)
class ModelResponse:
    """Raw structured response plus latency & token telemetry from one VLM call."""

    content: str
    latency_ms: float
    prompt_tokens: int | None
    completion_tokens: int | None
    model: str | None
    raw_api_meta: dict[str, Any]


PostJsonFn = Callable[[str, dict[str, Any], float], dict[str, Any]]


def _default_post_json(url: str, payload: dict[str, Any], timeout_s: float) -> dict[str, Any]:
    body = json.dumps(payload).encode("utf-8")
    req = Request(
        url,
        data=body,
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        method="POST",
    )
    try:
        with urlopen(req, timeout=timeout_s) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise VisionPsyClientError(f"HTTP {exc.code} from {url}: {detail}") from exc
    except URLError as exc:
        raise VisionPsyClientError(f"Could not reach VisionPsy2 server at {url}: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise VisionPsyClientError(f"Invalid JSON response from {url}: {exc}") from exc


def png_bytes_to_data_url(png_bytes: bytes) -> str:
    """Encode raw PNG bytes as a base64 `data:image/png;base64,...` URI."""
    if not png_bytes or not png_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("Expected valid PNG bytes.")
    return "data:image/png;base64," + base64.b64encode(png_bytes).decode("ascii")


class VisionPsyClient:
    """Minimal pure-vision client calling `llama-server` `/v1/chat/completions`.

    Enforces VisionPsy2-850M best practices on every call:
    - Image content block ALWAYS placed BEFORE text content block.
    - `temperature=0.0` for deterministic inference.
    - `repeat_penalty=1.0` to avoid penalizing repeated coordinates/tokens.
    - Strict `response_format: json_schema` structured decoding.
    """

    def __init__(
        self,
        server_url: str = "http://127.0.0.1:18080",
        *,
        model: str = "visionpsy2-850m",
        timeout_s: float = 60.0,
        max_tokens: int = 384,
        temperature: float = 0.0,
        repeat_penalty: float = 1.0,
        post_fn: PostJsonFn | None = None,
    ) -> None:
        self.server_url = server_url.rstrip("/")
        self.model = model
        self.timeout_s = timeout_s
        self.max_tokens = max_tokens
        self.temperature = temperature
        self.repeat_penalty = repeat_penalty
        self._post_fn = post_fn or _default_post_json

    def health(self, timeout_s: float = 3.0) -> bool:
        """Return True iff `{server_url}/health` responds HTTP 200."""
        req = Request(f"{self.server_url}/health", method="GET")
        try:
            with urlopen(req, timeout=timeout_s) as resp:
                return resp.status == 200
        except Exception:
            return False

    def server_info(self, timeout_s: float = 3.0) -> dict[str, Any]:
        """Fetch non-fatal metadata from `/props` or `/v1/models` if available."""
        info: dict[str, Any] = {"server_url": self.server_url}
        for path, key in (("/v1/models", "models"), ("/props", "props")):
            req = Request(f"{self.server_url}{path}", method="GET")
            try:
                with urlopen(req, timeout=timeout_s) as resp:
                    if resp.status == 200:
                        info[key] = json.loads(resp.read().decode("utf-8"))
            except Exception:
                continue
        return info

    def query_image_json(
        self,
        png_bytes: bytes,
        prompt: str,
        *,
        schema_name: str,
        schema: dict[str, Any],
        max_tokens: int | None = None,
    ) -> ModelResponse:
        """Send an image-first multimodal chat request constrained by `json_schema`."""
        data_url = png_bytes_to_data_url(png_bytes)
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "image_url", "image_url": {"url": data_url}},
                        {"type": "text", "text": prompt},
                    ],
                }
            ],
            "temperature": self.temperature,
            "repeat_penalty": self.repeat_penalty,
            "max_tokens": max_tokens if max_tokens is not None else self.max_tokens,
            "response_format": {
                "type": "json_schema",
                "json_schema": {
                    "name": schema_name,
                    "strict": True,
                    "schema": schema,
                },
            },
        }
        url = f"{self.server_url}/v1/chat/completions"
        t0 = time.perf_counter()
        data = self._post_fn(url, payload, self.timeout_s)
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        choices = data.get("choices")
        if not isinstance(choices, list) or not choices:
            raise VisionPsyClientError(f"Malformed response (no choices): {data!r}")
        message = choices[0].get("message") or {}
        content = message.get("content")
        if not isinstance(content, str):
            raise VisionPsyClientError(f"Malformed response (missing string content): {data!r}")
        usage = data.get("usage") or {}
        timings = data.get("timings") or {}
        return ModelResponse(
            content=content,
            latency_ms=latency_ms,
            prompt_tokens=usage.get("prompt_tokens"),
            completion_tokens=usage.get("completion_tokens"),
            model=data.get("model"),
            raw_api_meta={
                "finish_reason": choices[0].get("finish_reason"),
                "prompt_ms": timings.get("prompt_ms"),
                "predicted_ms": timings.get("predicted_ms"),
                "prompt_per_second": timings.get("prompt_per_second"),
                "predicted_per_second": timings.get("predicted_per_second"),
            },
        )
