from longtail_agent.config import Config
from longtail_agent.http import HttpClient
from longtail_agent.solana import SolanaClient


def _rpc_transport(responses):
    def transport(method, url, data, headers, timeout):
        rpc_method = data.get("method")
        return 200, {"jsonrpc": "2.0", "id": data.get("id"), "result": responses[rpc_method]}

    return transport


def _client(responses):
    return SolanaClient(Config(), HttpClient(transport=_rpc_transport(responses),
                                            sleep=lambda _: None))


def test_mint_authorities_parsed():
    responses = {
        "getAccountInfo": {
            "value": {
                "owner": "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA",
                "data": {"parsed": {"info": {"mintAuthority": "AUTH", "freezeAuthority": None,
                                             "decimals": 6, "isInitialized": True}}},
            }
        }
    }
    auth = _client(responses).mint_authorities("mint")
    assert auth["mint_authority"] == "AUTH"
    assert auth["freeze_authority"] is None
    assert auth["decimals"] == 6


def test_holder_concentration_math():
    responses = {
        "getTokenSupply": {"value": {"uiAmount": 1000.0, "decimals": 6}},
        "getTokenLargestAccounts": {
            "value": [
                {"address": "a", "uiAmount": 400.0},
                {"address": "b", "uiAmount": 100.0},
                {"address": "c", "uiAmount": 50.0},
            ]
        },
    }
    hc = _client(responses).holder_concentration("mint", top_n=2)
    assert hc["total_supply"] == 1000.0
    assert hc["top_amount"] == 500.0
    assert hc["top_pct"] == 50.0


def test_holder_concentration_zero_supply_is_none():
    responses = {
        "getTokenSupply": {"value": {"uiAmount": 0.0}},
        "getTokenLargestAccounts": {"value": []},
    }
    assert _client(responses).holder_concentration("mint")["top_pct"] is None


def test_health():
    responses = {"getHealth": "ok"}
    assert _client(responses).get_health() == "ok"


def test_rpc_error_raises():
    def transport(method, url, data, headers, timeout):
        return 200, {"jsonrpc": "2.0", "id": 1, "error": {"code": -32602, "message": "bad"}}

    import pytest

    from longtail_agent.solana import SolanaRpcError

    with pytest.raises(SolanaRpcError):
        SolanaClient(Config(), HttpClient(transport=transport, sleep=lambda _: None)).get_health()


def test_token_accounts_by_owner():
    responses = {"getTokenAccountsByOwner": {"value": [{"pubkey": "acc"}]}}
    out = _client(responses).get_token_accounts_by_owner("owner")
    assert out == [{"pubkey": "acc"}]
