"""High-level service shared by the CLI and the MCP server."""
from __future__ import annotations

import datetime as _dt
from dataclasses import asdict

from .coingecko import CoinGeckoClient
from .config import Config
from .mock_data import mock_metrics
from .models import RiskReport, TokenMetrics
from .risk import evaluate_metrics, level_for, score
from .solana import SolanaClient


def _now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).replace(microsecond=0).isoformat()


class SentinelService:
    def __init__(self, config: Config, cg: CoinGeckoClient | None = None, sol: SolanaClient | None = None):
        self.config = config
        self.cg = cg or CoinGeckoClient(config)
        self.sol = sol or SolanaClient(config)

    # -- metrics ---------------------------------------------------------
    def token_metrics(self, mint: str) -> TokenMetrics:
        if self.config.use_mock:
            return mock_metrics(mint)
        return self._live_metrics(mint)

    def _live_metrics(self, mint: str) -> TokenMetrics:
        m = TokenMetrics(mint=mint)
        # --- CoinGecko onchain ---
        tokens = self.cg.onchain_tokens([mint]).get("data") or []
        if tokens:
            a = tokens[0].get("attributes", {})
            m.symbol = a.get("symbol") or ""
            m.name = a.get("name") or ""
            m.price_usd = _f(a.get("price_usd"))
            m.fdv_usd = _f(a.get("fdv_usd"))
            m.market_cap_usd = _f(a.get("market_cap_usd"))
            m.liquidity_usd = _f(a.get("total_reserve_in_usd"))
            m.total_supply = _f(a.get("total_supply"))
            vol = a.get("volume_usd") or {}
            m.volume_24h_usd = _f(vol.get("h24") if isinstance(vol, dict) else vol)
            chg = a.get("price_change_percentage") or {}
            m.price_change_24h = _f(chg.get("h24") if isinstance(chg, dict) else None)
            m.sources.append(f"coingecko://onchain/solana/tokens/{mint}")
        pools = self.cg.onchain_token_pools(mint).get("data") or []
        m.pool_count = len(pools)
        # --- Solana on-chain verification ---
        try:
            auth = self.sol.mint_authorities(mint)
            m.mint_authority = auth.get("mint_authority")
            m.freeze_authority = auth.get("freeze_authority")
            if m.total_supply is None:
                m.total_supply = _f(auth.get("decimals"))
            m.sources.append(f"solana-rpc://getAccountInfo/{mint}")
        except Exception as exc:  # keep going; report the gap
            m.extra["solana_mint_error"] = str(exc)
        try:
            hc = self.sol.holder_concentration(mint)
            m.top10_holder_pct = hc.get("top_pct")
            if m.total_supply is None:
                m.total_supply = hc.get("total_supply")
            m.sources.append(f"solana-rpc://getTokenLargestAccounts/{mint}")
        except Exception as exc:
            m.extra["solana_holders_error"] = str(exc)
        return m

    # -- reports ---------------------------------------------------------
    def scan(self, mint: str) -> RiskReport:
        m = self.token_metrics(mint)
        findings = evaluate_metrics(m)
        s = score(findings)
        return RiskReport(
            mint=m.mint,
            symbol=m.symbol,
            name=m.name,
            risk_score=s,
            risk_level=level_for(s),
            findings=findings,
            metrics=asdict(m),
            sources=m.sources,
            generated_at=_now(),
        )

    def memo(self, mint: str) -> str:
        from .memo import render_memo

        return render_memo(self.scan(mint))

    def compare(self, mints: list[str]) -> list[RiskReport]:
        reports = [self.scan(m) for m in mints]
        return sorted(reports, key=lambda r: r.risk_score, reverse=True)

    def price(self, ids) -> dict:
        if self.config.use_mock:
            from .mock_data import mock_token

            out = {}
            for i in (ids if isinstance(ids, list) else [ids]):
                out[i] = {"usd": mock_token(i)["price_usd"]}
            return out
        return self.cg.simple_price(ids)

    def trending(self) -> list:
        if self.config.use_mock:
            from .mock_data import MOCK_TOKENS

            return [
                {"symbol": d["symbol"], "mint": k, "price_change_24h": d["price_change_24h"]}
                for k, d in MOCK_TOKENS.items()
            ]
        pools = self.cg.onchain_trending_pools().get("data") or []
        return [
            {
                "name": p.get("attributes", {}).get("name"),
                "pool": p.get("attributes", {}).get("address"),
                "price_change_24h": (p.get("attributes", {}).get("price_change_percentage") or {}).get("h24"),
            }
            for p in pools
        ]


def _f(value):
    try:
        return float(value) if value is not None else None
    except (TypeError, ValueError):
        return None
