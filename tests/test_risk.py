from longtail_agent.models import TokenMetrics
from longtail_agent.risk import evaluate_metrics, level_for, score


def _codes(findings):
    return {f.code for f in findings}


def test_clean_token_scores_low():
    m = TokenMetrics(
        mint="m", liquidity_usd=5_000_000, top10_holder_pct=20,
        mint_authority=None, freeze_authority=None, pool_count=5,
        volume_24h_usd=1_000_000, price_change_24h=2.0, fdv_usd=50_000_000,
    )
    findings = evaluate_metrics(m)
    assert _codes(findings) == {"no_major_flags"}
    assert score(findings) == 0
    assert level_for(0) == "info"


def test_risky_token_flags_everything():
    m = TokenMetrics(
        mint="bad", liquidity_usd=5_000, top10_holder_pct=90,
        mint_authority="auth", freeze_authority="frz", pool_count=1,
        volume_24h_usd=1_000, price_change_24h=-70, fdv_usd=5_000_000,
    )
    findings = evaluate_metrics(m)
    codes = _codes(findings)
    assert "thin_liquidity" in codes
    assert "extreme_concentration" in codes
    assert "mint_authority_live" in codes
    assert "freeze_authority_live" in codes
    assert "single_venue" in codes
    assert score(findings) >= 70
    assert level_for(score(findings)) == "critical"


def test_findings_carry_sources():
    m = TokenMetrics(mint="x", liquidity_usd=1_000, top10_holder_pct=85,
                     mint_authority="a")
    findings = evaluate_metrics(m)
    assert all(f.source for f in findings)


def test_score_capped_at_100():
    m = TokenMetrics(
        mint="x", liquidity_usd=1, top10_holder_pct=99, mint_authority="a",
        freeze_authority="b", pool_count=1, volume_24h_usd=0,
        price_change_24h=-99, fdv_usd=10**12,
    )
    assert score(evaluate_metrics(m)) == 100


def test_thresholds_are_monotonic():
    assert level_for(0) == "info"
    assert level_for(10) == "low"
    assert level_for(25) == "medium"
    assert level_for(45) == "high"
    assert level_for(70) == "critical"
