# Epoch

Epoch is a small personal chapter planner: create time-bounded epochs, write an intention, and track milestones as they move from upcoming to complete. Data persists in the browser using local storage.

This repo also contains an optional local-first backend scaffold in `engine/` that will power future “studio” workflows (LangGraph orchestration, SSE streaming guidance, and integrations).

## Run it

Requires Node.js 18 or newer.

```sh
npm install
npm run dev
```

Open the local URL printed by Vite. Use **New epoch** to plan a chapter; use **Add milestone** to set the next step. The microphone button accepts simple spoken epoch creation in browsers that support Web Speech API (Chrome/Edge).

## Optional: run the local engine

The engine is a separate Python service used by the Studio prototype UI.

See `engine/README.md`.

## Optional: Ableton Live bridge (MVP)

For a minimal in-Ableton UI that streams guidance from the local engine, and a local bridge that mirrors mixer + device chain into the Epoch UI, see `ableton/max-for-live/`.

Quick start (no Ableton required):

```sh
npm run ableton:mock
npm run dev
```

Then open **Studio → Ableton** to see the device chain + mixer UI.

## Organization

The frontend follows the Voice Activated Organizer POC's feature-oriented organization: `app/` owns app composition and voice intent handling, `features/` owns domain pages, types, and stores, and `components/common/` holds shared UI. MuseMan's layered approach informed the separation of domain data/state from page presentation. The initial version is deliberately local-first and has no backend or external service dependency.
