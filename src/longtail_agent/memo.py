"""Render a short, source-traceable due-diligence memo from a risk report."""
from __future__ import annotations

from .models import RiskReport


def _fmt(value, unit: str = "") -> str:
    if value is None:
        return "n/a"
    if isinstance(value, float):
        return f"{value:,.4f}{unit}" if abs(value) < 1 else f"{value:,.2f}{unit}"
    return f"{value}{unit}"


def render_memo(report: RiskReport) -> str:
    m = report.metrics
    lines: list[str] = []
    lines.append(f"# Due diligence: {report.symbol or '(unknown)'}  `{report.mint}`")
    lines.append("")
    lines.append(
        f"**Risk score {report.risk_score}/100 ({report.risk_level.upper()})**  "
        f"_generated {report.generated_at}_"
    )
    lines.append("")
    lines.append("## Snapshot")
    lines.append(f"- Price: {_fmt(m.get('price_usd'), ' USD')}")
    lines.append(f"- 24h change: {_fmt(m.get('price_change_24h'), '%')}")
    lines.append(f"- Liquidity: {_fmt(m.get('liquidity_usd'), ' USD')}")
    lines.append(f"- FDV: {_fmt(m.get('fdv_usd'), ' USD')}")
    lines.append(f"- 24h volume: {_fmt(m.get('volume_24h_usd'), ' USD')}")
    lines.append(f"- Top-10 holder share: {_fmt(m.get('top10_holder_pct'), '%')}")
    lines.append(f"- Mint authority: {m.get('mint_authority') or 'renounced'}")
    lines.append(f"- Freeze authority: {m.get('freeze_authority') or 'renounced'}")
    lines.append("")
    lines.append("## Findings (every figure is traceable to its source)")
    for f in report.findings:
        src = f"  \n  <sub>source: {f.source}</sub>" if f.source else ""
        lines.append(f"- **[{f.severity}] {f.code}** - {f.message}{src}")
    lines.append("")
    lines.append("## Data sources")
    for s in report.sources:
        lines.append(f"- {s}")
    lines.append("")
    lines.append("_Data: CoinGecko API + Solana JSON-RPC. Not financial advice._")
    return "\n".join(lines)
