/* eslint-disable no-console */
// Node-for-Max: exposes Ableton state + commands over localhost HTTP.
// The Max patch is responsible for reading/writing Live Object Model data.

const http = require('http');

let maxApi;
try {
  // eslint-disable-next-line import/no-unresolved
  maxApi = require('max-api');
} catch (_) {
  maxApi = {
    addHandler: () => {},
    outlet: (...args) => console.log('OUTLET', ...args),
    post: (...args) => console.log('POST', ...args),
  };
}

const state = {
  port: Number(process.env.EPOCH_ABLETON_BRIDGE_PORT || 57121),
  lastUpdateMs: 0,
  live: {
    tempo: null,
    time: null,
    is_playing: null,
  },
  selected_track_index: null,
  selected_track: { name: null },
  tracks: [], // [{index,name,volume,mute,solo,arm}]
  devices: [], // for selected track only: [{index,name,is_active}]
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

function commandToMax(cmd) {
  // Send as a list so Max can route it easily.
  const t = String(cmd.type || '');
  if (t === 'set_volume') {
    maxApi.outlet(['cmd', 'set_volume', Number(cmd.track_index), Number(cmd.value)]);
    return;
  }
  if (t === 'set_mute') {
    maxApi.outlet(['cmd', 'set_mute', Number(cmd.track_index), Number(cmd.value ? 1 : 0)]);
    return;
  }
  if (t === 'set_solo') {
    maxApi.outlet(['cmd', 'set_solo', Number(cmd.track_index), Number(cmd.value ? 1 : 0)]);
    return;
  }
  if (t === 'set_arm') {
    maxApi.outlet(['cmd', 'set_arm', Number(cmd.track_index), Number(cmd.value ? 1 : 0)]);
    return;
  }
  if (t === 'select_track') {
    maxApi.outlet(['cmd', 'select_track', Number(cmd.track_index)]);
    return;
  }
  if (t === 'set_device_active') {
    maxApi.outlet(['cmd', 'set_device_active', Number(cmd.device_index), Number(cmd.value ? 1 : 0)]);
    return;
  }

  maxApi.outlet(['cmd', 'unknown', t]);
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
      } catch (e) {
        safeJson(res, 400, { ok: false, error: 'bad_json' });
        return;
      }

      if (!cmd || typeof cmd.type !== 'string') {
        safeJson(res, 400, { ok: false, error: 'missing_type' });
        return;
      }

      commandToMax(cmd);
      safeJson(res, 200, { ok: true });
      return;
    }

    safeJson(res, 404, { ok: false, error: 'not_found' });
  } catch (e) {
    safeJson(res, 500, { ok: false, error: String(e && e.message ? e.message : e) });
  }
});

server.listen(state.port, '127.0.0.1', () => {
  maxApi.post(`Epoch Ableton Bridge listening on http://127.0.0.1:${state.port}`);
  maxApi.outlet(['status', `bridge_listening ${state.port}`]);
});

function ensureTrack(index) {
  const idx = Number(index);
  if (!Number.isFinite(idx) || idx < 0) return null;
  while (state.tracks.length <= idx) {
    state.tracks.push({ index: state.tracks.length, name: null, volume: null, mute: null, solo: null, arm: null });
  }
  return state.tracks[idx];
}

function ensureDevice(index) {
  const idx = Number(index);
  if (!Number.isFinite(idx) || idx < 0) return null;
  while (state.devices.length <= idx) {
    state.devices.push({ index: state.devices.length, name: null, is_active: null });
  }
  return state.devices[idx];
}

// Max patch sends lightweight updates (no dict/JSON required).
maxApi.addHandler('live', (key, value) => {
  state.lastUpdateMs = Date.now();
  const k = String(key || '');
  if (k === 'tempo') state.live.tempo = Number(value);
  if (k === 'is_playing') state.live.is_playing = Number(value);
});

maxApi.addHandler('selected', (key, value) => {
  state.lastUpdateMs = Date.now();
  const k = String(key || '');
  if (k === 'name') state.selected_track.name = String(value || '');
});

maxApi.addHandler('track', (index, key, value) => {
  state.lastUpdateMs = Date.now();
  const row = ensureTrack(index);
  if (!row) return;
  const k = String(key || '');
  if (k === 'name') row.name = String(value || '');
  if (k === 'volume') row.volume = Number(value);
  if (k === 'mute') row.mute = Number(value);
  if (k === 'solo') row.solo = Number(value);
  if (k === 'arm') row.arm = Number(value);
});

maxApi.addHandler('device', (index, key, value) => {
  state.lastUpdateMs = Date.now();
  const row = ensureDevice(index);
  if (!row) return;
  const k = String(key || '');
  if (k === 'name') row.name = String(value || '');
  if (k === 'is_active') row.is_active = Number(value);
});

// Allow Max to set the port at runtime.
maxApi.addHandler('setPort', (port) => {
  const p = Number(port);
  if (!Number.isFinite(p) || p < 1024) return;
  // NOTE: Node-for-Max doesn't love server restarts; keep simple for MVP.
  state.port = p;
});

