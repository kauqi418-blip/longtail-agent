import pytest

from longtail_agent.coingecko import CoinGeckoClient
from longtail_agent.config import Config
from longtail_agent.http import HttpClient


def _recording_transport(responder):
    calls = []

    def transport(method, url, data, headers, timeout):
        calls.append({"method": method, "url": url, "data": data, "headers": headers})
        return 200, responder(url, data)

    return transport, calls


def _client(monkeypatch, key="", responder=None):
    cfg = Config(coingecko_api_key=key or None)
    responder = responder or (lambda url, data: {"ok": True})
    transport, calls = _recording_transport(responder)
    http = HttpClient(transport=transport, sleep=lambda _: None)
    return CoinGeckoClient(cfg, http), calls


def test_ping_uses_demo_base():
    client, calls = _client(None)
    client.ping()
    assert calls[0]["url"] == "https://api.coingecko.com/api/v3/ping"


def test_key_added_to_header_when_present():
    client, calls = _client(None, key="secret-demo-key")
    client.ping()
    assert calls[0]["headers"]["x-cg-demo-api-key"] == "secret-demo-key"


def test_no_key_no_header():
    client, calls = _client(None, key="")
    client.ping()
    assert "x-cg-demo-api-key" not in calls[0]["headers"]


def test_onchain_uses_coingecko_when_key_present():
    client, calls = _client(None, key="k")
    client.onchain_tokens(["mint1"])
    assert "/onchain/networks/solana/tokens/multi/mint1" in calls[0]["url"]
    assert calls[0]["url"].startswith("https://api.coingecko.com")


def test_onchain_falls_back_to_geckoterminal_without_key():
    client, calls = _client(None, key="")
    client.onchain_tokens(["mint1"])
    assert calls[0]["url"].startswith("https://api.geckoterminal.com/api/v2")
    assert "/onchain" not in calls[0]["url"]
    assert "/networks/solana/tokens/multi/mint1" in calls[0]["url"]


def test_simple_price_joins_ids():
    client, calls = _client(None)
    client.simple_price(["bitcoin", "ethereum"])
    assert calls[0]["data"]["ids"] == "bitcoin,ethereum"
    assert calls[0]["data"]["vs_currencies"] == "usd"


def test_http_retries_on_500_then_succeeds():
    attempts = {"n": 0}

    def transport(method, url, data, headers, timeout):
        attempts["n"] += 1
        return (500, {"err": 1}) if attempts["n"] == 1 else (200, {"ok": 1})

    http = HttpClient(transport=transport, max_retries=2, sleep=lambda _: None)
    cfg = Config()
    assert CoinGeckoClient(cfg, http).ping() == {"ok": 1}
    assert attempts["n"] == 2


def test_http_raises_after_retries():
    from longtail_agent.http import HttpError

    http = HttpClient(transport=lambda *a: (429, {"err": "rate"}), max_retries=1,
                      sleep=lambda _: None)
    with pytest.raises(HttpError):
        CoinGeckoClient(Config(), http).ping()
