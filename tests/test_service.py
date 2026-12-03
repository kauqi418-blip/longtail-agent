from longtail_agent.config import Config
from longtail_agent.service import SentinelService

TSLAX = "XsDoVfqeBukxuZHWhdvWHBhgEHjGNst4MLodqsJHzoB"
RUG = "DEMOmeme111111111111111111111111111111111111"


def _mock_service():
    return SentinelService(Config(use_mock=True))


def test_mock_scan_shape():
    report = _mock_service().scan(TSLAX)
    assert report.mint == TSLAX
    assert report.symbol == "TSLAx"
    assert 0 <= report.risk_score <= 100
    assert report.sources and report.generated_at


def test_mock_rug_is_riskier_than_xstock():
    svc = _mock_service()
    assert svc.scan(RUG).risk_score > svc.scan(TSLAX).risk_score


def test_memo_contains_sources_and_findings():
    memo = _mock_service().memo(RUG)
    assert "Risk score" in memo
    assert "source:" in memo
    assert "CoinGecko" in memo


def test_compare_orders_riskiest_first():
    reports = _mock_service().compare([TSLAX, RUG])
    assert reports[0].mint == RUG
    assert reports[0].risk_score >= reports[1].risk_score


def test_unknown_mint_still_scans():
    report = _mock_service().scan("SomeUnknownMintAddress1111111111111111111")
    assert report.mint
    assert isinstance(report.risk_score, int)


def test_live_metrics_merge_with_fake_clients():
    class FakeCG:
        def onchain_tokens(self, addrs, network="solana"):
            return {"data": [{"attributes": {
                "symbol": "TESTx", "name": "Test", "price_usd": "10.5",
                "fdv_usd": "1000000", "market_cap_usd": "1000000",
                "total_reserve_in_usd": "50000", "total_supply": "100000",
                "volume_usd": {"h24": "25000"},
                "price_change_percentage": {"h24": "12.5"},
            }}]}

        def onchain_token_pools(self, addr, network="solana"):
            return {"data": [{}, {}]}

    class FakeSol:
        def mint_authorities(self, mint):
            return {"mint_authority": "AUTH", "freeze_authority": None, "decimals": 6}

        def holder_concentration(self, mint):
            return {"top_pct": 55.0, "total_supply": 100000.0}

    svc = SentinelService(Config(use_mock=False), cg=FakeCG(), sol=FakeSol())
    report = svc.scan("mint")
    assert report.symbol == "TESTx"
    assert report.metrics["liquidity_usd"] == 50000.0
    assert report.metrics["pool_count"] == 2
    assert report.metrics["top10_holder_pct"] == 55.0
    assert report.metrics["mint_authority"] == "AUTH"
    assert any("coingecko" in s for s in report.sources)
    assert any("solana-rpc" in s for s in report.sources)
