"""Data models shared across the agent."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

SEVERITY_ORDER = ["info", "low", "medium", "high", "critical"]


@dataclass
class Finding:
    code: str
    severity: str
    message: str
    value: Any = None
    source: str = ""

    def to_dict(self) -> dict:
        return {
            "code": self.code,
            "severity": self.severity,
            "message": self.message,
            "value": self.value,
            "source": self.source,
        }


@dataclass
class TokenMetrics:
    """Normalised metrics for one token, merged from CoinGecko + Solana on-chain."""

    mint: str
    symbol: str = ""
    name: str = ""
    price_usd: float | None = None
    price_change_24h: float | None = None
    liquidity_usd: float | None = None
    fdv_usd: float | None = None
    market_cap_usd: float | None = None
    volume_24h_usd: float | None = None
    pool_count: int = 0
    top10_holder_pct: float | None = None
    mint_authority: str | None = None
    freeze_authority: str | None = None
    total_supply: float | None = None
    sources: list[str] = field(default_factory=list)
    extra: dict = field(default_factory=dict)


@dataclass
class RiskReport:
    mint: str
    symbol: str
    name: str
    risk_score: int
    risk_level: str
    findings: list[Finding] = field(default_factory=list)
    metrics: dict = field(default_factory=dict)
    sources: list[str] = field(default_factory=list)
    generated_at: str = ""

    def to_dict(self) -> dict:
        return {
            "mint": self.mint,
            "symbol": self.symbol,
            "name": self.name,
            "risk_score": self.risk_score,
            "risk_level": self.risk_level,
            "findings": [f.to_dict() for f in self.findings],
            "metrics": self.metrics,
            "sources": self.sources,
            "generated_at": self.generated_at,
        }
