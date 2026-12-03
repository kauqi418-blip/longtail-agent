"""Risk engine: turn merged metrics into findings and a 0-100 risk score.

0 = looks safe, 100 = severe. Every finding carries a ``source`` so a judge (or
the agent's own memo) can trace the number back to CoinGecko or the Solana chain.
"""
from __future__ import annotations

from .models import Finding, TokenMetrics

# how much each severity contributes to the score
SEVERITY_WEIGHT = {"info": 0, "low": 4, "medium": 10, "high": 22, "critical": 35}

ALLOWED_SEVERITIES = set(SEVERITY_WEIGHT)


def _fmt_usd(value: float | None) -> str:
    if value is None:
        return "n/a"
    if value >= 1_000_000:
        return f"${value/1_000_000:.2f}M"
    if value >= 1_000:
        return f"${value/1_000:.1f}K"
    return f"${value:.0f}"


def evaluate_metrics(m: TokenMetrics) -> list[Finding]:
    """Apply the rule set to one token's metrics."""
    f: list[Finding] = []
    cg = "coingecko"
    sol = "solana-rpc"

    # -- liquidity -------------------------------------------------------
    if m.liquidity_usd is not None:
        if m.liquidity_usd < 10_000:
            f.append(Finding("thin_liquidity", "critical",
                             f"Liquidity is only {_fmt_usd(m.liquidity_usd)} - exit will move price badly.",
                             m.liquidity_usd, cg))
        elif m.liquidity_usd < 50_000:
            f.append(Finding("low_liquidity", "high",
                             f"Liquidity is thin at {_fmt_usd(m.liquidity_usd)} (below $50K).",
                             m.liquidity_usd, cg))
        elif m.liquidity_usd < 250_000:
            f.append(Finding("moderate_liquidity", "medium",
                             f"Liquidity {_fmt_usd(m.liquidity_usd)} is moderate; size trades carefully.",
                             m.liquidity_usd, cg))

    # -- holder concentration (on-chain largest accounts) ---------------
    if m.top10_holder_pct is not None:
        pct = m.top10_holder_pct
        if pct >= 80:
            f.append(Finding("extreme_concentration", "critical",
                             f"Top 10 accounts hold {pct:.1f}% of supply - dump risk.", pct, sol))
        elif pct >= 60:
            f.append(Finding("high_concentration", "high",
                             f"Top 10 accounts hold {pct:.1f}% of supply.", pct, sol))
        elif pct >= 40:
            f.append(Finding("concentration", "medium",
                             f"Top 10 accounts hold {pct:.1f}% of supply.", pct, sol))

    # -- mint / freeze authority (on-chain SPL mint) --------------------
    if m.mint_authority:
        f.append(Finding("mint_authority_live", "high",
                         "Mint authority is still active - supply can be inflated at will.",
                         m.mint_authority, sol))
    if m.freeze_authority:
        f.append(Finding("freeze_authority_live", "medium",
                         "Freeze authority is active - holders can be frozen.",
                         m.freeze_authority, sol))

    # -- activity --------------------------------------------------------
    if m.volume_24h_usd is not None and m.liquidity_usd:
        if m.liquidity_usd > 0 and m.volume_24h_usd / m.liquidity_usd < 0.01:
            f.append(Finding("dead_volume", "medium",
                             "24h volume is under 1% of liquidity - very little real trading.",
                             m.volume_24h_usd, cg))

    if m.pool_count == 1:
        f.append(Finding("single_venue", "low",
                         "Only one liquidity pool - single point of failure.", m.pool_count, cg))

    # -- volatility ------------------------------------------------------
    if m.price_change_24h is not None and abs(m.price_change_24h) >= 50:
        f.append(Finding("volatile_24h", "medium",
                         f"Price moved {m.price_change_24h:+.1f}% in 24h.", m.price_change_24h, cg))

    # -- valuation vs liquidity -----------------------------------------
    if m.fdv_usd and m.liquidity_usd and m.liquidity_usd > 0:
        if m.fdv_usd / m.liquidity_usd >= 100:
            f.append(Finding("fdv_liquidity_gap", "medium",
                             "FDV exceeds liquidity by 100x+ - valuation is far from what can be sold.",
                             round(m.fdv_usd / m.liquidity_usd, 1), cg))

    if not f:
        f.append(Finding("no_major_flags", "info",
                         "No major risk flags triggered by the current rule set.", None, cg))
    return f


def score(findings: list[Finding]) -> int:
    total = sum(SEVERITY_WEIGHT.get(x.severity, 0) for x in findings)
    return max(0, min(100, total))


def level_for(score_value: int) -> str:
    if score_value >= 70:
        return "critical"
    if score_value >= 45:
        return "high"
    if score_value >= 25:
        return "medium"
    if score_value >= 10:
        return "low"
    return "info"
