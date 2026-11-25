# Epoch Market (local simulation)

This is a local demonstration, **not a real exchange, security, payment system, loan, or withdrawal service**. All balances, prices, ownership, and borrowing are simulated. Do not expose this service to the internet or use its demo passwords elsewhere. The prototype does not implement custody, real payments, compliance, account recovery, rate limiting, or financial risk controls.

## Run

Requires Python 3.11+ and the frontend described in the root README.

```sh
cd market
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python seed_demo.py
uvicorn app.main:app --reload --host 127.0.0.1 --port 5050 --timeout-graceful-shutdown 2
```

`seed_demo.py` creates the accounts and five listings below. Run it once per database; skip it when the demo accounts already exist. It runs transactionally and refuses to change anything if any demo username already exists; it does not reset balances or existing data. The local database is `market/data/market.db`; use `EPOCH_MARKET_DB_PATH` to choose another file.

The shutdown timeout lets a development reload finish even while browsers have SSE streams open. Those browsers reconnect and reload the latest market data. If a previously started server is already stuck waiting for connections, stop it and start it again with the command above.

| Username | Password | Role |
| --- | --- | --- |
| mira | Mira-demo-2026 | Artist |
| alex | Alex-demo-2026 | Artist |
| jordan | Jordan-demo-2026 | Fan |
| sam | Sam-demo-2026 | Fan |
| taylor | Taylor-demo-2026 | Artist |

These are intentionally public **local demo credentials**, not production accounts. Use **Sign in** at the top right of the landing page to register or sign in before entering Market. Artist accounts can also access Studio; fan accounts cannot. Older databases migrated before roles existed default existing accounts to fan. Accounts start with $1,000 in virtual funds. Mira's five newly seeded songs each start with 10,000 simulated shares at $0.10 per share, for an initial combined valuation of $5,000. Existing listings and their trading histories are not changed.

## Simulation rules

- Each new listing creates 10,000 shares at $0.10 each, a $1,000 simulated initial valuation. 5,000 shares are available for public trading; 5,000 are reserved and cannot currently be traded. Buys debit the buyer's virtual balance; sells credit it. These are not real payments and sale proceeds do not automatically credit the artist.
- Prices use a simulated linear supply curve, not an order book or real counterparty liquidity. Each purchase of 100% of the public float increases price by 50% of the anchor price; returning shares lowers it. On migration, each existing song's current price and available supply become its anchor. No existing trades or balances are reset. The displayed price is rounded to cents; quotes use the area under the curve, rounded up for buys and down for sells, and are rejected if supply or the price changes before execution. The price floor is one cent and the cap is $10,000. The simulation always credits valid sells without maintaining a funded market-maker reserve.
- The artist momentum estimate is an illustrative, manipulable score, not a financial valuation or forecast: $500 per song (maximum 20 songs), $50 per distinct external holder (maximum 20), half the current value of external holdings (maximum $2,500), and $0.10 per share traded by others in the last 30 days (maximum 1,000 shares). No verified audience or revenue data is included. The virtual credit limit is 20% of this score. The maximum new principal accounts for existing virtual debt and a 5% fee, rounded up to the nearest cent and added to debt. Borrowing credits virtual balance and records the stated purpose; repayment reduces debt and balance. Existing debt remains payable even when the estimate falls.
- There is no evidence review, real funding or payments, loan maturity, default process, collateral, or transfer of shares. Any real lending, revenue shares, or default-related ownership transfer requires legal and regulatory review, explicit agreements, and a separate compliant implementation; the reserved shares are not artist holdings.
- The landing-page and Market leaderboards rank up to ten songs and artists by virtual backing: the current price multiplied by shares held, excluding unsold shares. Artist backing is summed across their songs.
- The Market sends SSE refresh signals after listing or trade transactions commit; browsers reload current values and reconnect automatically, falling back to five-second polling while disconnected. The local service checks SQLite for changes twice per second. Price and backing history starts when this feature first observes a listing; older prices are not reconstructed. Charts show rolling 24-hour, 7-day, or 30-day windows. Song charts show share price on the Exchange and virtual backing on the leaderboard; artist charts show total virtual backing.
- These mechanically determined prices and estimates are easily manipulated and do not reflect economic value. Splitting trades can add rounding costs, and past simulated transactions may have used a different pricing model.

## API and configuration

The existing `/health` and `/v1/campaigns` endpoints remain available. The simulation endpoints are under `/v1/exchange`; see `http://127.0.0.1:5050/docs` for request schemas. Login returns a 12-hour bearer token; authenticated requests send `Authorization: Bearer <token>`. Logout revokes that token. Passwords are salted and hashed, and tokens are stored as hashes. The browser keeps the token in session storage.

When creating an account, `/v1/exchange/register` accepts an optional `role` of `fan` (default) or `artist`.

The allowed CORS origins default to `http://localhost:5173` and `http://127.0.0.1:5173`. Set `EPOCH_MARKET_ORIGINS` to a comma-separated allowlist when needed. Set `VITE_EPOCH_MARKET_URL` for the frontend if the API runs at a different address.

Run the integration tests with `python -m unittest discover -s tests -v` from `market/`. Tests use a temporary database and HTTP server.
