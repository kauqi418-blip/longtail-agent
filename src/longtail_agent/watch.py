"""Watch engine: periodic scanning plus delta-based anomaly alerts (the 24/7 part)."""
from __future__ import annotations

import datetime as _dt
import json
import time
from dataclasses import dataclass, field
from pathlib import Path

from .models import RiskReport
from .service import SentinelService


@dataclass
class Alert:
    mint: str
    label: str
    code: str
    severity: str
    message: str
    previous: dict = field(default_factory=dict)
    current: dict = field(default_factory=dict)
    ts: str = ""

    def to_dict(self) -> dict:
        return self.__dict__


def _now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).replace(microsecond=0).isoformat()


def snapshot(report: RiskReport) -> dict:
    m = report.metrics
    return {
        "risk_score": report.risk_score,
        "liquidity_usd": m.get("liquidity_usd"),
        "price_usd": m.get("price_usd"),
        "top10_holder_pct": m.get("top10_holder_pct"),
        "mint_authority": m.get("mint_authority"),
        "freeze_authority": m.get("freeze_authority"),
        "ts": report.generated_at or _now(),
    }


def diff_alerts(item: dict, prev: dict | None, cur: dict) -> list[Alert]:
    """Compare two snapshots and emit alerts for material changes."""
    if not prev:
        return []
    alerts: list[Alert] = []

    def add(code: str, sev: str, msg: str):
        alerts.append(Alert(item["mint"], item.get("label", ""), code, sev, msg, prev, cur, _now()))

    # liquidity collapse
    p_liq, c_liq = prev.get("liquidity_usd"), cur.get("liquidity_usd")
    if p_liq and c_liq is not None and p_liq > 0:
        drop = (p_liq - c_liq) / p_liq * 100
        if drop >= 30:
            add("liquidity_drop", "critical" if drop >= 60 else "high",
                f"Liquidity fell {drop:.1f}% to ${c_liq:,.0f}")

    # risk score jump
    p_s, c_s = prev.get("risk_score", 0), cur.get("risk_score", 0)
    if c_s - p_s >= 15:
        add("risk_score_up", "high", f"Risk score rose {p_s} -> {c_s}")

    # price swing
    p_px, c_px = prev.get("price_usd"), cur.get("price_usd")
    if p_px and c_px:
        chg = (c_px - p_px) / p_px * 100
        if abs(chg) >= 40:
            add("price_swing", "high", f"Price moved {chg:+.1f}% since last check")

    # authorities changed
    if cur.get("mint_authority") and cur.get("mint_authority") != prev.get("mint_authority"):
        add("mint_authority_appeared", "critical", "Mint authority is now active")
    if cur.get("freeze_authority") and cur.get("freeze_authority") != prev.get("freeze_authority"):
        add("freeze_authority_appeared", "high", "Freeze authority is now active")

    # concentration increase
    p_c, c_c = prev.get("top10_holder_pct"), cur.get("top10_holder_pct")
    if p_c is not None and c_c is not None and c_c - p_c >= 10:
        add("concentration_up", "high", f"Top-10 holder share rose {p_c:.1f}% -> {c_c:.1f}%")

    return alerts


class WatchEngine:
    def __init__(self, service: SentinelService, state_path: str | None = None):
        self.service = service
        self.state_path = Path(state_path) if state_path else None
        self.items: list[dict] = []
        self.previous: dict[str, dict] = {}
        if self.state_path and self.state_path.exists():
            self._load()

    # -- watchlist -------------------------------------------------------
    def add(self, mint: str, label: str = "") -> dict:
        item = {"mint": mint, "label": label or mint}
        if not any(i["mint"] == mint for i in self.items):
            self.items.append(item)
        self._save()
        return item

    def remove(self, mint: str) -> bool:
        before = len(self.items)
        self.items = [i for i in self.items if i["mint"] != mint]
        self._save()
        return len(self.items) != before

    def list(self) -> list[dict]:
        return list(self.items)

    # -- scanning --------------------------------------------------------
    def check_once(self) -> list[Alert]:
        alerts: list[Alert] = []
        for item in self.items:
            report = self.service.scan(item["mint"])
            cur = snapshot(report)
            alerts.extend(diff_alerts(item, self.previous.get(item["mint"]), cur))
            self.previous[item["mint"]] = cur
        self._save()
        return alerts

    def run(self, interval: int | None = None, iterations: int | None = None,
            on_alert=lambda a: None, sleep=time.sleep, stop=lambda: False):
        interval = interval or self.service.config.watch_interval_seconds
        count = 0
        while True:
            for a in self.check_once():
                on_alert(a)
            count += 1
            if iterations is not None and count >= iterations:
                break
            if stop():
                break
            sleep(interval)

    # -- persistence -----------------------------------------------------
    def _save(self) -> None:
        if not self.state_path:
            return
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        self.state_path.write_text(
            json.dumps({"items": self.items, "previous": self.previous}, indent=2),
            encoding="utf-8",
        )

    def _load(self) -> None:
        data = json.loads(self.state_path.read_text(encoding="utf-8"))
        self.items = data.get("items", [])
        self.previous = data.get("previous", {})
