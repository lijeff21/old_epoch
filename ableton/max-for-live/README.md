# Epoch Max for Live (MVP)

This folder contains a minimal Max-for-Live patch that streams guidance from the local **Epoch Engine** into Ableton Live.

## What it does

- Collects a one-line idea + stage + optional hints inside Ableton.
- Calls `POST http://127.0.0.1:5040/v1/guidance/stream`.
- Parses Server-Sent Events (SSE) and prints status + guidance items inside the device.

## Files

- [epoch_guidance.maxpat](./epoch_guidance.maxpat) — the Max patch (open in Max, then save as `.amxd` if you want).
- [epoch_sse_client.js](./epoch_sse_client.js) — Node-for-Max script used by the patch.

## Ableton view bridge (device chain + mixer)

- [epoch_ableton_bridge.maxpat](./epoch_ableton_bridge.maxpat) — Max patch that reads Live state and sends it to Node.
- [epoch_ableton_bridge.js](./epoch_ableton_bridge.js) — Node-for-Max HTTP server (defaults to `http://127.0.0.1:57121`).

If you just want to preview the UI without Ableton, run the mock bridge from the repo root:

```bash
npm run ableton:mock
```

## Setup

1. Start the engine:

```bash
cd engine
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 5040
```

2. In Ableton:

- Add a **Max Audio Effect** (or MIDI Effect) onto a track.
- Click the **Edit** button to open Max.
- Open [epoch_guidance.maxpat](./epoch_guidance.maxpat).
- (Optional) Save as a device: `File -> Save As…` and save a `.amxd` into your User Library.

3. To mirror Ableton into the Epoch UI:

- Add another **Max Audio Effect** (or MIDI Effect) onto any track.
- Click **Edit** and open [epoch_ableton_bridge.maxpat](./epoch_ableton_bridge.maxpat).
- Confirm the Node-for-Max script inside that patch is set to [epoch_ableton_bridge.js](./epoch_ableton_bridge.js).
- In the Epoch web UI, open **Studio → Ableton**.

## Notes / constraints

- This MVP assumes the engine runs locally on `127.0.0.1:5040`.
- If you use audio analysis via `audio_path`, the engine only reads audio files under `EPOCH_ALLOWED_AUDIO_ROOT`.
- Node-for-Max must be enabled/available in your Max installation.

