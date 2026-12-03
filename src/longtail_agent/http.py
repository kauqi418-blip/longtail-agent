"""Tiny HTTP layer with retries and an injectable transport (for tests)."""
from __future__ import annotations

import json
import time
from typing import Any, Callable

Transport = Callable[[str, str, dict, dict, float], tuple[int, Any]]


class HttpError(RuntimeError):
    def __init__(self, status: int, url: str, body: str = "") -> None:
        super().__init__(f"HTTP {status} for {url}: {body[:200]}")
        self.status = status
        self.url = url
        self.body = body


def requests_transport(method: str, url: str, data: dict, headers: dict, timeout: float):
    import requests

    kwargs = {"headers": headers, "timeout": timeout}
    if method.upper() == "GET":
        resp = requests.get(url, params=data or {}, **kwargs)
    else:
        resp = requests.post(url, json=data or {}, **kwargs)
    try:
        payload = resp.json()
    except ValueError:
        payload = {"raw": resp.text}
    return resp.status_code, payload


class HttpClient:
    def __init__(
        self,
        timeout: float = 20.0,
        max_retries: int = 3,
        transport: Transport | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.timeout = timeout
        self.max_retries = max_retries
        self._transport = transport or requests_transport
        self._sleep = sleep

    def _call(self, method: str, url: str, data: dict, headers: dict) -> Any:
        last: HttpError | None = None
        for attempt in range(self.max_retries + 1):
            status, payload = self._transport(method, url, data or {}, headers or {}, self.timeout)
            if status == 200:
                return payload
            last = HttpError(status, url, json.dumps(payload)[:300])
            retryable = status == 429 or 500 <= status < 600
            if retryable and attempt < self.max_retries:
                self._sleep(0.5 * (2 ** attempt))
                continue
            raise last
        raise last  # pragma: no cover

    def get_json(self, url: str, params: dict | None = None, headers: dict | None = None) -> Any:
        return self._call("GET", url, params or {}, headers or {})

    def post_json(self, url: str, payload: dict | None = None, headers: dict | None = None) -> Any:
        return self._call("POST", url, payload or {}, headers or {})
