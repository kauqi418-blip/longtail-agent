"""Command line interface: ``longtail <command>``.

Examples:
    longtail scan XsDoVfqeBukxuZHWhdvWHBhgEHjGNst4MLodqsJHzoB
    longtail memo XsDoVfqeBukxuZHWhdvWHBhgEHjGNst4MLodqsJHzoB
    longtail watch add <mint> --label TSLAx
    longtail watch run --interval 30 --iterations 3
"""
from __future__ import annotations

import argparse
import json
import sys

from .config import Config
from .mock_data import xstock_catalog
from .service import SentinelService
from .watch import WatchEngine


def _service(args) -> SentinelService:
    cfg = Config.from_env(getattr(args, "env", ".env"))
    if getattr(args, "mock", False):
        cfg.use_mock = True
    if getattr(args, "live", False):
        cfg.use_mock = False
    return SentinelService(cfg)


def _engine(args) -> WatchEngine:
    svc = _service(args)
    state = str(getattr(args, "_state", "") or (svc.config.state_dir + "/watchlist.json"))
    return WatchEngine(svc, state_path=state)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="longtail", description="Solana long-tail risk sentinel")
    p.add_argument("--env", default=".env", help="path to .env file")
    p.add_argument("--mock", action="store_true", help="force offline mock data")
    p.add_argument("--live", action="store_true", help="force live data")
    sub = p.add_subparsers(dest="command", required=True)

    sub.add_parser("ping", help="check the CoinGecko / Solana connectivity")

    sp = sub.add_parser("scan", help="risk-scan one token")
    sp.add_argument("mint")
    sp.add_argument("--json", action="store_true")

    sp = sub.add_parser("memo", help="write a due-diligence memo")
    sp.add_argument("mint")

    sp = sub.add_parser("compare", help="scan several tokens, riskiest first")
    sp.add_argument("mints", nargs="+")
    sp.add_argument("--json", action="store_true")

    sub.add_parser("trending", help="trending Solana pools / tokens")

    sp = sub.add_parser("price", help="simple price lookup")
    sp.add_argument("ids", nargs="+")

    sub.add_parser("catalog", help="list known xStock mints")

    w = sub.add_parser("watch", help="watchlist management")
    wsub = w.add_subparsers(dest="watch_command", required=True)
    wa = wsub.add_parser("add")
    wa.add_argument("mint")
    wa.add_argument("--label", default="")
    wsub.add_parser("list")
    wr = wsub.add_parser("run")
    wr.add_argument("--interval", type=int, default=None)
    wr.add_argument("--iterations", type=int, default=None)

    sub.add_parser("serve-mcp", help="run the MCP server on stdio")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.command == "serve-mcp":
        from .mcp_server import main as mcp_main

        mcp_main()
        return 0

    if args.command == "ping":
        cfg = Config.from_env(args.env)
        svc = SentinelService(cfg)
        out = {"mode": "mock" if cfg.use_mock else "live", "has_key": svc.cg.has_key}
        if not cfg.use_mock:
            out["coingecko"] = svc.cg.ping().get("gecko_says")
            out["solana"] = svc.sol.get_health()
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0

    if args.command == "scan":
        report = _service(args).scan(args.mint)
        if args.json:
            print(json.dumps(report.to_dict(), ensure_ascii=False, indent=2))
        else:
            print(f"{report.symbol}  score {report.risk_score}/100 ({report.risk_level})")
            for f in report.findings:
                print(f"  [{f.severity:8}] {f.code}: {f.message}")
        return 0

    if args.command == "memo":
        print(_service(args).memo(args.mint))
        return 0

    if args.command == "compare":
        reports = _service(args).compare(args.mints)
        if args.json:
            print(json.dumps([r.to_dict() for r in reports], ensure_ascii=False, indent=2))
        else:
            for r in reports:
                print(f"{r.risk_score:3}  {r.risk_level:8}  {r.symbol or r.mint}")
        return 0

    if args.command == "trending":
        print(json.dumps(_service(args).trending(), ensure_ascii=False, indent=2))
        return 0

    if args.command == "price":
        print(json.dumps(_service(args).price(args.ids), ensure_ascii=False, indent=2))
        return 0

    if args.command == "catalog":
        print(json.dumps(xstock_catalog(), ensure_ascii=False, indent=2))
        return 0

    if args.command == "watch":
        engine = _engine(args)
        if args.watch_command == "add":
            print(json.dumps(engine.add(args.mint, args.label), ensure_ascii=False))
        elif args.watch_command == "list":
            print(json.dumps(engine.list(), ensure_ascii=False, indent=2))
        elif args.watch_command == "run":
            def on_alert(a):
                print(f"ALERT [{a.severity}] {a.label}: {a.message}")

            engine.run(interval=args.interval, iterations=args.iterations, on_alert=on_alert)
        return 0

    return 1


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
