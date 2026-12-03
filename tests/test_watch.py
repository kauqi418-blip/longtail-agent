from types import SimpleNamespace

from longtail_agent.models import Finding, RiskReport
from longtail_agent.watch import WatchEngine, diff_alerts, snapshot


def _report(score=10, liq=100_000, price=1.0, top=30.0, ma=None, fa=None):
    return RiskReport(
        mint="m", symbol="X", name="", risk_score=score, risk_level="low",
        findings=[Finding("x", "low", "m")],
        metrics={"liquidity_usd": liq, "price_usd": price, "top10_holder_pct": top,
                 "mint_authority": ma, "freeze_authority": fa},
        sources=[], generated_at="2026-01-01T00:00:00+00:00",
    )


def test_no_alerts_without_previous_snapshot():
    assert diff_alerts({"mint": "m"}, None, {"risk_score": 50}) == []


def test_liquidity_drop_alert():
    prev = {"liquidity_usd": 100_000, "risk_score": 10}
    cur = {"liquidity_usd": 40_000, "risk_score": 10}
    codes = {a.code for a in diff_alerts({"mint": "m", "label": "L"}, prev, cur)}
    assert "liquidity_drop" in codes


def test_risk_score_jump_alert():
    alerts = diff_alerts({"mint": "m"}, {"risk_score": 10}, {"risk_score": 30})
    assert any(a.code == "risk_score_up" for a in alerts)


def test_price_swing_alert():
    alerts = diff_alerts({"mint": "m"}, {"price_usd": 1.0}, {"price_usd": 1.5})
    assert any(a.code == "price_swing" for a in alerts)


def test_mint_authority_appeared_is_critical():
    alerts = diff_alerts({"mint": "m"}, {"mint_authority": None}, {"mint_authority": "A"})
    assert alerts[0].code == "mint_authority_appeared"
    assert alerts[0].severity == "critical"


def test_snapshot_extracts_metrics():
    snap = snapshot(_report())
    assert snap["liquidity_usd"] == 100_000
    assert snap["risk_score"] == 10


class _StubService:
    def __init__(self, reports):
        self._reports = reports
        self._i = 0
        self.config = SimpleNamespace(state_dir="state", watch_interval_seconds=1)

    def scan(self, mint):
        r = self._reports[min(self._i, len(self._reports) - 1)]
        self._i += 1
        return r


def test_engine_detects_change_between_cycles():
    svc = _StubService([_report(liq=100_000), _report(liq=30_000)])
    engine = WatchEngine(svc, state_path=None)
    engine.add("m", "label")
    first = engine.check_once()
    second = engine.check_once()
    assert first == []
    assert any(a.code == "liquidity_drop" for a in second)


def test_engine_persists_state(tmp_path):
    path = tmp_path / "state.json"
    svc = _StubService([_report()])
    engine = WatchEngine(svc, state_path=str(path))
    engine.add("m", "label")
    engine.check_once()
    assert path.exists()

    reloaded = WatchEngine(svc, state_path=str(path))
    assert reloaded.list()[0]["mint"] == "m"
    assert "m" in reloaded.previous


def test_engine_run_iterations():
    svc = _StubService([_report(), _report(liq=10_000)])
    engine = WatchEngine(svc, state_path=None)
    engine.add("m")
    seen = []
    engine.run(interval=0, iterations=2, on_alert=seen.append, sleep=lambda _: None)
    assert any(a.code == "liquidity_drop" for a in seen)


def test_add_dedupes():
    svc = _StubService([_report()])
    engine = WatchEngine(svc, state_path=None)
    engine.add("m")
    engine.add("m")
    assert len(engine.list()) == 1
