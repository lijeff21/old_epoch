# Epoch

Epoch has a Studio for song analysis and a simulated Market for exploring artist and song rankings. Both run locally.

## Run it

Requires Node.js 18 or newer.

```sh
npm install
npm run dev
```

Open the local URL printed by Vite, then create an account or sign in. Artist accounts can enter Studio and Market; fan accounts can enter Market. Start the Market service for authentication and rankings, and the Engine service for Studio analysis.

## Run the local engine

The engine is a separate Python service used by the Studio prototype UI.

See `engine/README.md`.

## Run the Market service

The Market service is a separate local backend with a simulated song exchange and virtual borrowing. It does not handle real money or securities.

See `market/README.md`.

## Optional: Song analysis engine (MVP)

This repo includes an optional local engine in `engine/` that can ingest Ableton `.als` files (as data) and power agent-style analysis.

## Organization

The frontend is feature-oriented: `app/` owns app composition, `features/` owns domain pages, types, and stores, and `components/common/` holds shared UI. Market and Engine are separate local backend services.
