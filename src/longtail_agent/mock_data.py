"""Offline fixtures so the agent runs end to end with no network or API key.

xStock mint addresses below are the public Backed/xStocks Solana mints (verify on
Solscan before any real trade). The memecoin entry is a deliberately risky demo
token used to exercise the rule set.
"""
from __future__ import annotations

import hashlib
from typing import Any

from .models import TokenMetrics

# A few real xStocks (tokenized stocks) on Solana, plus demo long-tail tokens.
MOCK_TOKENS: dict[str, dict[str, Any]] = {
    "XsDoVfqeBukxuZHWhdvWHBhgEHjGNst4MLodqsJHzoB": {
        "symbol": "TSLAx", "name": "Tesla xStock",
        "price_usd": 412.55, "price_change_24h": 1.8, "liquidity_usd": 3_450_000,
        "fdv_usd": 42_000_000, "market_cap_usd": 42_000_000, "volume_24h_usd": 820_000,
        "pool_count": 6, "top10_holder_pct": 38.0,
        "mint_authority": None, "freeze_authority": "JDq14BWvqCRFNu1krb12bcRpbGtJZ1FLEakMw6FdxJNs",
        "total_supply": 101_800,
    },
    "XsbEhLAtcf6HdfpFZ5xEMdqW8nfAvcsP5bdudRLJzJp": {
        "symbol": "AAPLx", "name": "Apple xStock",
        "price_usd": 233.10, "price_change_24h": -0.6, "liquidity_usd": 2_100_000,
        "fdv_usd": 35_600_000, "market_cap_usd": 35_600_000, "volume_24h_usd": 540_000,
        "pool_count": 4, "top10_holder_pct": 41.5,
        "mint_authority": None, "freeze_authority": "JDq14BWvqCRFNu1krb12bcRpbGtJZ1FLEakMw6FdxJNs",
        "total_supply": 153_760,
    },
    "Xsc9qvGR1efVDFGLrVsmkzv3qi45LTBjeUKSPmx9qEh": {
        "symbol": "NVDAx", "name": "NVIDIA xStock",
        "price_usd": 178.40, "price_change_24h": 3.2, "liquidity_usd": 4_020_000,
        "fdv_usd": 55_100_000, "market_cap_usd": 55_100_000, "volume_24h_usd": 1_100_000,
        "pool_count": 7, "top10_holder_pct": 33.0,
        "mint_authority": None, "freeze_authority": "JDq14BWvqCRFNu1krb12bcRpbGtJZ1FLEakMw6FdxJNs",
        "total_supply": 308_900,
    },
    # deliberately nasty demo memecoin
    "DEMOmeme111111111111111111111111111111111111": {
        "symbol": "RUGME", "name": "Rug Me (demo)",
        "price_usd": 0.00042, "price_change_24h": -63.0, "liquidity_usd": 7_300,
        "fdv_usd": 4_200_000, "market_cap_usd": 4_200_000, "volume_24h_usd": 40_000,
        "pool_count": 1, "top10_holder_pct": 88.5,
        "mint_authority": "9xQeWvG816bUx9EPjHmaT23yvVM2ZWbrrpZb9PusVFin",
        "freeze_authority": "9xQeWvG816bUx9EPjHmaT23yvVM2ZWbrrpZb9PusVFin",
        "total_supply": 10_000_000_000,
    },
}

_XSTOCK_SYMBOLS = ["SPYx", "QQQx", "MSFTx", "GOOGLx", "AMZNx", "METAx", "CRCLx", "GLDx"]


def _seed(mint: str) -> int:
    return int(hashlib.sha256(mint.encode()).hexdigest()[:8], 16)


def mock_token(mint: str) -> dict[str, Any]:
    """Return fixture data for a mint, synthesising a stable one if unknown."""
    if mint in MOCK_TOKENS:
        return dict(MOCK_TOKENS[mint])
    r = _seed(mint)
    return {
        "symbol": f"TKN{r % 9999:04d}",
        "name": "Synthetic long-tail token",
        "price_usd": round((r % 10_000) / 10_000 + 0.0001, 6),
        "price_change_24h": round(((r >> 3) % 120) - 60, 2),
        "liquidity_usd": float((r >> 5) % 400_000),
        "fdv_usd": float((r >> 7) % 40_000_000),
        "market_cap_usd": float((r >> 7) % 40_000_000),
        "volume_24h_usd": float((r >> 9) % 200_000),
        "pool_count": (r % 5) + 1,
        "top10_holder_pct": round(((r >> 11) % 90) + 5, 1),
        "mint_authority": None if (r % 3 == 0) else f"Auth{r % 10**6:06d}",
        "freeze_authority": None if (r % 4 == 0) else f"Frz{r % 10**6:06d}",
        "total_supply": float((r % 10**9) + 1_000_000),
    }


def mock_metrics(mint: str) -> TokenMetrics:
    d = mock_token(mint)
    return TokenMetrics(
        mint=mint,
        symbol=d["symbol"],
        name=d["name"],
        price_usd=d["price_usd"],
        price_change_24h=d["price_change_24h"],
        liquidity_usd=d["liquidity_usd"],
        fdv_usd=d["fdv_usd"],
        market_cap_usd=d["market_cap_usd"],
        volume_24h_usd=d["volume_24h_usd"],
        pool_count=d["pool_count"],
        top10_holder_pct=d["top10_holder_pct"],
        mint_authority=d["mint_authority"],
        freeze_authority=d["freeze_authority"],
        total_supply=d["total_supply"],
        sources=[
            f"coingecko://onchain/solana/tokens/{mint} (mock)",
            f"solana-rpc://getAccountInfo/{mint} (mock)",
        ],
    )


def xstock_catalog() -> list[dict[str, str]]:
    """Return the set of xStock-style symbols paired with known mints."""
    out = []
    for mint, d in MOCK_TOKENS.items():
        if d["symbol"].endswith("x"):
            out.append({"symbol": d["symbol"], "name": d["name"], "mint": mint})
    for s in _XSTOCK_SYMBOLS:
        if not any(o["symbol"] == s for o in out):
            out.append({"symbol": s, "name": f"{s} xStock (catalog)", "mint": ""})
    return out
