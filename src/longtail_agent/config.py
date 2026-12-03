"""Configuration loading.

Everything is read from environment variables (optionally a local ``.env``).
No secret is ever hard-coded: ``COINGECKO_API_KEY`` must be supplied by the user.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

DEFAULT_BASE_URL = "https://api.coingecko.com/api/v3"
DEFAULT_GECKOTERMINAL_URL = "https://api.geckoterminal.com/api/v2"
DEFAULT_SOLANA_RPC = "https://api.mainnet-beta.solana.com"


def load_dotenv(path: str | os.PathLike[str] = ".env") -> None:
    """Minimal .env loader (real environment wins over the file)."""
    p = Path(path)
    if not p.exists():
        return
    for raw in p.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key:
            os.environ.setdefault(key, value)


def _as_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass
class Config:
    coingecko_api_key: str | None = None
    coingecko_base_url: str = DEFAULT_BASE_URL
    geckoterminal_base_url: str = DEFAULT_GECKOTERMINAL_URL
    solana_rpc_url: str = DEFAULT_SOLANA_RPC
    use_mock: bool = False
    timeout: float = 20.0
    max_retries: int = 3
    watch_interval_seconds: int = 60
    state_dir: str = "state"

    @classmethod
    def from_env(cls, dotenv_path: str | os.PathLike[str] | None = ".env") -> "Config":
        if dotenv_path:
            load_dotenv(dotenv_path)
        return cls(
            coingecko_api_key=(os.environ.get("COINGECKO_API_KEY") or "").strip() or None,
            coingecko_base_url=os.environ.get("COINGECKO_BASE_URL", DEFAULT_BASE_URL).rstrip("/"),
            geckoterminal_base_url=os.environ.get(
                "GECKOTERMINAL_BASE_URL", DEFAULT_GECKOTERMINAL_URL
            ).rstrip("/"),
            solana_rpc_url=os.environ.get("SOLANA_RPC_URL", DEFAULT_SOLANA_RPC),
            use_mock=_as_bool(os.environ.get("LONGTAIL_USE_MOCK"), False),
            timeout=float(os.environ.get("LONGTAIL_HTTP_TIMEOUT", "20")),
            max_retries=int(os.environ.get("LONGTAIL_HTTP_RETRIES", "3")),
            watch_interval_seconds=int(os.environ.get("WATCH_INTERVAL_SECONDS", "60")),
            state_dir=os.environ.get("LONGTAIL_STATE_DIR", "state"),
        )
