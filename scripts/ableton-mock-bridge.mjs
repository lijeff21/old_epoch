/* eslint-disable no-console */
// Local mock for the Ableton (Node-for-Max) bridge.
// Use this to run the Epoch “Ableton” UI without launching Ableton.

import http from 'node:http';

const port = Number(process.env.EPOCH_ABLETON_BRIDGE_PORT || 57121);

const trackNames = [
  'Drums',
  'Bass',
  'Chords',
  'Lead',
  'Vox',
  'FX',
  'Return A',
  'Return B',
];

function makeDevices(prefix) {
  return [
    { index: 0, name: `${prefix} EQ Eight`, is_active: 1 },
    { index: 1, name: `${prefix} Compressor`, is_active: 1 },
    { index: 2, name: `${prefix} Saturator`, is_active: 1 },
    { index: 3, name: `${prefix} Utility`, is_active: 1 },
  ];
}

const tracks = trackNames.map((name, idx) => ({
  index: idx,
  name,
  volume: 0.85,
  mute: 0,
  solo: 0,
  arm: idx === 4 ? 1 : 0,
  devices: makeDevices(name),
}));

const state = {
  port,
  lastUpdateMs: Date.now(),
  live: {
    tempo: 124.0,
    is_playing: 0,
  },
  selected_track_index: 0,
  selected_track: { name: tracks[0]?.name ?? null },
  tracks: tracks.map(({ devices, ...t }) => t),
  devices: tracks[0]?.devices ?? [],
};

function safeJson(res, code, payload) {
  const body = JSON.stringify(payload);
  res.writeHead(code, {
    'content-type': 'application/json',
    'access-control-allow-origin': '*',
    'access-control-allow-methods': 'GET,POST,OPTIONS',
    'access-control-allow-headers': 'content-type',
  });
  res.end(body);
}

function readBody(req) {
  return new Promise((resolve) => {
    let buf = '';
    req.setEncoding('utf8');
    req.on('data', (c) => (buf += c));
    req.on('end', () => resolve(buf));
  });
}

function touch() {
  state.lastUpdateMs = Date.now();
}

function currentTrack() {
  const idx = Number(state.selected_track_index ?? 0);
  return tracks[idx] || tracks[0];
}

function refreshSelected() {
  const t = currentTrack();
  state.selected_track = { name: t?.name ?? null };
  state.devices = t?.devices ?? [];
}

const server = http.createServer(async (req, res) => {
  try {
    if (req.method === 'OPTIONS') {
      res.writeHead(204, {
        'access-control-allow-origin': '*',
        'access-control-allow-methods': 'GET,POST,OPTIONS',
        'access-control-allow-headers': 'content-type',
      });
      res.end();
      return;
    }

    if (req.method === 'GET' && req.url && req.url.startsWith('/state')) {
      safeJson(res, 200, { ok: true, ...state });
      return;
    }

    if (req.method === 'POST' && req.url === '/command') {
      const body = await readBody(req);
      let cmd;
      try {
        cmd = JSON.parse(body || '{}');
      } catch {
        safeJson(res, 400, { ok: false, error: 'bad_json' });
        return;
      }

      const type = String(cmd?.type || '');
      if (!type) {
        safeJson(res, 400, { ok: false, error: 'missing_type' });
        return;
      }

      if (type === 'set_volume') {
        const i = Number(cmd.track_index);
        const v = Number(cmd.value);
        if (Number.isFinite(i) && tracks[i] && Number.isFinite(v)) {
          tracks[i].volume = Math.max(0, Math.min(1, v));
          state.tracks[i].volume = tracks[i].volume;
          touch();
        }
      } else if (type === 'set_mute' || type === 'set_solo' || type === 'set_arm') {
        const i = Number(cmd.track_index);
        const on = cmd.value ? 1 : 0;
        if (Number.isFinite(i) && tracks[i]) {
          tracks[i][type.replace('set_', '')] = on;
          state.tracks[i][type.replace('set_', '')] = on;
          touch();
        }
      } else if (type === 'select_track') {
        const i = Number(cmd.track_index);
        if (Number.isFinite(i) && tracks[i]) {
          state.selected_track_index = i;
          refreshSelected();
          touch();
        }
      } else if (type === 'set_device_active') {
        const i = Number(cmd.device_index);
        const on = cmd.value ? 1 : 0;
        const t = currentTrack();
        if (Number.isFinite(i) && t?.devices?.[i]) {
          t.devices[i].is_active = on;
          refreshSelected();
          touch();
        }
      } else if (type === 'toggle_play') {
        state.live.is_playing = state.live.is_playing ? 0 : 1;
        touch();
      }

      safeJson(res, 200, { ok: true });
      return;
    }

    safeJson(res, 404, { ok: false, error: 'not_found' });
  } catch (e) {
    safeJson(res, 500, { ok: false, error: String(e?.message || e) });
  }
});

server.listen(port, '127.0.0.1', () => {
  console.log(`Epoch mock Ableton bridge listening on http://127.0.0.1:${port}`);
});

