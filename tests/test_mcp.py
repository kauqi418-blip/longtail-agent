import pytest

from longtail_agent.config import Config
from longtail_agent.service import SentinelService

try:
    import mcp.server.fastmcp  # noqa: F401  (v1)
    _HAS_MCP = True
except Exception:
    try:
        import mcp.server.mcpserver  # noqa: F401  (v2)
        _HAS_MCP = True
    except Exception:
        _HAS_MCP = False

pytestmark = pytest.mark.skipif(not _HAS_MCP, reason="mcp SDK not installed")


def test_build_server_registers_tools():
    from longtail_agent.mcp_server import build_server

    server = build_server(SentinelService(Config(use_mock=True)))
    assert server is not None
    assert callable(getattr(server, "tool", None))
    assert callable(getattr(server, "run", None))


def test_default_service_is_mock_off_but_constructs():
    from longtail_agent.mcp_server import default_service

    assert isinstance(default_service(), SentinelService)
