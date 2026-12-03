"""Minimal Solana JSON-RPC client (stdlib + requests only).

Used for the on-chain side of the risk check: SPL mint authorities, supply and
the largest token accounts (a proxy for holder concentration). Public mainnet RPC
is fine for read-only calls.
"""
from __future__ import annotations

from .config import Config
from .http import HttpClient


class SolanaRpcError(RuntimeError):
    pass


class SolanaClient:
    def __init__(self, config: Config, http: HttpClient | None = None) -> None:
        self.config = config
        self.http = http or HttpClient(config.timeout, config.max_retries)
        self._id = 0

    def _rpc(self, method: str, params: list | None = None) -> dict:
        self._id += 1
        payload = {"jsonrpc": "2.0", "id": self._id, "method": method, "params": params or []}
        headers = {"Content-Type": "application/json"}
        data = self.http.post_json(self.config.solana_rpc_url, payload, headers)
        if isinstance(data, dict) and data.get("error"):
            raise SolanaRpcError(str(data["error"]))
        return data.get("result", {}) if isinstance(data, dict) else {}

    # -- read-only helpers ----------------------------------------------
    def get_health(self) -> str:
        return self._rpc("getHealth")

    def get_token_supply(self, mint: str) -> dict:
        result = self._rpc("getTokenSupply", [mint])
        return result.get("value", {}) if isinstance(result, dict) else {}

    def get_token_largest_accounts(self, mint: str) -> list:
        result = self._rpc("getTokenLargestAccounts", [mint])
        return result.get("value", []) if isinstance(result, dict) else []

    def get_account_info(self, pubkey: str, encoding: str = "jsonParsed") -> dict:
        result = self._rpc("getAccountInfo", [pubkey, {"encoding": encoding}])
        return result.get("value") or {}

    def get_token_accounts_by_owner(self, owner: str, mint: str | None = None) -> list:
        params = [
            owner,
            {"mint": mint} if mint else {"programId": "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"},
            {"encoding": "jsonParsed"},
        ]
        result = self._rpc("getTokenAccountsByOwner", params)
        return result.get("value", []) if isinstance(result, dict) else []

    def get_balance(self, pubkey: str) -> int:
        result = self._rpc("getBalance", [pubkey])
        return int(result.get("value", 0)) if isinstance(result, dict) else 0

    # -- composed --------------------------------------------------------
    def mint_authorities(self, mint: str) -> dict:
        info = self.get_account_info(mint)
        parsed = (((info or {}).get("data") or {}).get("parsed") or {}).get("info") or {}
        return {
            "mint_authority": parsed.get("mintAuthority"),
            "freeze_authority": parsed.get("freezeAuthority"),
            "decimals": parsed.get("decimals"),
            "program": info.get("owner"),
            "initialized": parsed.get("isInitialized"),
        }

    def holder_concentration(self, mint: str, top_n: int = 10) -> dict:
        """Share of supply held by the largest ``top_n`` token accounts."""
        supply = self.get_token_supply(mint)
        accounts = self.get_token_largest_accounts(mint)
        total = float(supply.get("uiAmount") or 0.0)
        top = accounts[:top_n]
        top_amount = sum(float(a.get("uiAmount") or 0.0) for a in top)
        pct = (top_amount / total * 100.0) if total else None
        return {
            "total_supply": total,
            "top_n": top_n,
            "top_amount": top_amount,
            "top_pct": pct,
            "accounts": top,
        }
