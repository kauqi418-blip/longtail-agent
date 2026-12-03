# Solana Long-Tail Sentinel

A 24/7 risk-scan and anomaly-alert agent for **Solana long-tail memecoins and
tokenized stocks (xStocks)**. Point it at a mint and it pulls CoinGecko market +
on-chain data, verifies the token against the Solana chain itself, scores the
risk, writes a source-traceable memo and keeps watching for changes.

Built for the **Superteam × CoinGecko "Long Tail" hackathon — AI Agents track**.

> **Powered by CoinGecko** — market & on-chain data via the CoinGecko API.

- No UI on purpose: it is a **CLI + MCP server** an agent (or a human) can drive.
- Every number is traceable: each finding carries the endpoint it came from.
- Runs **fully offline with mock data**, then switches to live by config only.

---

## Why it is useful

A trader or a small fund wants a quick, honest read on an obscure token before
touching it. Sentinel answers three questions in one command:

1. **Can I get out?** → liquidity, depth, 24h turnover.
2. **Who controls it?** → mint/freeze authority read live from the SPL mint.
3. **Is it getting worse?** → the `watch` loop alerts on liquidity drops,
   concentration jumps, new authorities and sharp moves.

## Architecture

```
config .env ─┐
             ├─ CoinGeckoClient ─┐
             │  (market + onchain)├─► SentinelService ─► risk engine ─► RiskReport ─► memo
             └─ SolanaClient ─────┘        │                                   │
                (SPL mint + holders)       └──────────────► WatchEngine ──► alerts
                                                                  │
                                                        CLI  +  MCP server
```

## Setup

```bash
python -m venv .venv && . .venv/Scripts/activate   # Windows
pip install -r requirements-dev.txt                # runtime + pytest

copy .env.example .env      # then optionally fill COINGECKO_API_KEY
```

`COINGECKO_API_KEY` is **never** written into code — it is read from the
environment (or `.env`, which is git-ignored). With no key the agent still works
using keyless CoinGecko endpoints and the public GeckoTerminal API for `/onchain`.

| Variable | Purpose |
| --- | --- |
| `COINGECKO_API_KEY` | Demo or hackathon **Analyst** key. Empty = keyless. |
| `COINGECKO_BASE_URL` | `https://api.coingecko.com/api/v3` (Pro: `pro-api...`) |
| `GECKOTERMINAL_BASE_URL` | used automatically for onchain data when no key |
| `SOLANA_RPC_URL` | Solana JSON-RPC (public mainnet by default) |
| `LONGTAIL_USE_MOCK` | `1` = offline fixtures, `0` = live |

> Get the free hackathon Analyst key here (deadline 12 Dec, 23:59 UTC):
> **https://tally.so/r/4arjxO**

## Usage

```bash
export PYTHONPATH=src           # or: pip install -e .

# connectivity
python -m longtail_agent ping

# scan a token (xStocks Tesla)
python -m longtail_agent scan XsDoVfqeBukxuZHWhdvWHBhgEHjGNst4MLodqsJHzoB
python -m longtail_agent scan <mint> --json

# a source-traceable memo
python -m longtail_agent memo <mint>

# rank several, riskiest first
python -m longtail_agent compare <mint> <mint>

# the 24/7 loop
python -m longtail_agent watch add <mint> --label TSLAx
python -m longtail_agent watch run --interval 30

# run as an MCP server for any MCP-capable agent
python -m longtail_agent serve-mcp
```

### MCP tools exposed

`scan_token`, `token_memo`, `compare_tokens`, `get_price`,
`add_to_watchlist`, `list_watchlist`, `check_alerts`.

Register with Claude Code / Cursor:

```bash
claude mcp add --transport stdio sol-sentinel -- python -m longtail_agent serve-mcp
```

## How CoinGecko API is used

CoinGecko is the market + liquidity backbone, driving the score (not decoration):

- `GET /onchain/networks/solana/tokens/multi/{addresses}` →
  price, FDV, market cap, **total reserve (liquidity)**, 24h volume, 24h change.
- `GET /onchain/networks/solana/tokens/{address}/pools` → pool count (single-venue risk).
- `GET /onchain/networks/solana/trending_pools` → `trending` command.
- `GET /simple/price` → `price` command.
- Keyless fallback to **GeckoTerminal v2** (`/networks/solana/...`) when no key is
  set, so the agent still works without an account.

The liquidity, volume, pool-count and FDV/liquidity findings are all fed by these
endpoints. Solana RPC supplies the parts CoinGecko's demo tier does not.

## How Solana is used

The on-chain verification is what makes the agent "grounded":

- `getAccountInfo(mint, jsonParsed)` → **live** `mintAuthority` / `freezeAuthority`
  straight from the SPL mint (not from a cached API). A live mint authority is a
  `high` finding; a live freeze authority is `medium`.
- `getTokenSupply` + `getTokenLargestAccounts` → **holder concentration**: the
  share of supply held by the largest 10 token accounts, a proxy for dump risk.
- The watch loop re-reads these each cycle and alerts when an authority appears.

## Risk model

Findings carry a severity; the score is the capped sum of severity weights
(`info 0, low 4, medium 10, high 22, critical 35`), giving a 0–100 score and a
level (`info → low → medium → high → critical`). Rules cover thin liquidity,
holder concentration, live authorities, dead volume, single venue, volatility and
FDV/liquidity gaps.

## Tests

```bash
python -m pytest -q      # 42 tests, no network required
```

Coverage: risk thresholds, memo rendering, CoinGecko URL/auth + retry logic,
Solana RPC parsing, the watch/diff engine, the CLI and the MCP wiring.

## Demo video

An ~80s auto-recorded walkthrough with English voiceover (live CLI + MCP):

[`docs/demo/longtail-agent-demo.mp4`](docs/demo/longtail-agent-demo.mp4)

▶ **Watch on YouTube:** https://youtu.be/QuYcErdUxYQ

## Demo screenshots

Captured against the **live CoinGecko Analyst API** (`x-cg-pro-api-key`) and the
Solana mainnet RPC, `LONGTAIL_USE_MOCK=0`.

**Live CLI scan** — `ping`, a risk `scan` of the Tesla xStock mint, and a price lookup:

![Live CLI scan](docs/screenshots/01-live-scan.png)

**Source-traceable memo** — every figure carries the endpoint it came from:

![Due-diligence memo](docs/screenshots/02-live-memo.png)

**MCP server** — the same service exposed as MCP tools, with a live `scan_token` call:

![MCP tools](docs/screenshots/03-mcp-tools.png)

## Attribution

**Powered by CoinGecko.** Market & onchain data by **CoinGecko API**. Attribution
follows the [CoinGecko attribution guide](https://brand.coingecko.com/resources/attribution-guide).
Not financial advice.
