"""MCP server exposing the sentinel as tools for any MCP-capable agent.

Run:  longtail-mcp        (or:  python -m longtail_agent.mcp_server)
Add to Claude Code / Cursor:
    claude mcp add --transport stdio sol-sentinel -- longtail-mcp
"""
from __future__ import annotations

from .config import Config
from .service import SentinelService
from .watch import WatchEngine


def default_service() -> SentinelService:
    return SentinelService(Config.from_env())


def _server_class():
    """Return the MCP server class, supporting both SDK v1 and v2."""
    try:  # MCP SDK v1
        from mcp.server.fastmcp import FastMCP

        return FastMCP
    except Exception:  # MCP SDK v2 renamed FastMCP -> MCPServer
        from mcp.server.mcpserver import MCPServer

        return MCPServer


def build_server(service: SentinelService | None = None, engine: WatchEngine | None = None):
    """Create the MCP server. Imported lazily so tests can skip if mcp is absent."""
    ServerClass = _server_class()

    svc = service or default_service()
    watch = engine or WatchEngine(svc, state_path=f"{svc.config.state_dir}/watchlist.json")
    mcp = ServerClass("sol-longtail-sentinel")

    @mcp.tool()
    def scan_token(mint: str) -> dict:
        """Risk-scan a Solana mint: liquidity, holder concentration, authorities."""
        return svc.scan(mint).to_dict()

    @mcp.tool()
    def token_memo(mint: str) -> str:
        """Return a short source-traceable due-diligence memo for a mint."""
        return svc.memo(mint)

    @mcp.tool()
    def compare_tokens(mints: list[str]) -> list:
        """Scan several mints and return them ordered riskiest first."""
        return [r.to_dict() for r in svc.compare(mints)]

    @mcp.tool()
    def get_price(ids: list[str]) -> dict:
        """CoinGecko simple price lookup for a list of coins or contract addresses."""
        return svc.price(ids)

    @mcp.tool()
    def add_to_watchlist(mint: str, label: str = "") -> dict:
        """Add a mint to the 24/7 watchlist."""
        return watch.add(mint, label)

    @mcp.tool()
    def list_watchlist() -> list:
        """Return the current watchlist."""
        return watch.list()

    @mcp.tool()
    def check_alerts() -> list:
        """Run one watch cycle and return any anomaly alerts."""
        return [a.to_dict() for a in watch.check_once()]

    return mcp


def main() -> None:  # pragma: no cover
    build_server().run()


if __name__ == "__main__":  # pragma: no cover
    main()
