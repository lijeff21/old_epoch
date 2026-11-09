/* eslint-disable no-console */
// Node-for-Max script: streams Epoch Engine SSE into Max.

const http = require('http');
const https = require('https');
const { URL } = require('url');

let maxApi;
try {
  // Provided by Node-for-Max
  // eslint-disable-next-line import/no-unresolved
  maxApi = require('max-api');
} catch (_) {
  // Allow running in plain Node for debugging.
  maxApi = {
    addHandler: () => {},
    outlet: (...args) => console.log('OUTLET', ...args),
    post: (...args) => console.log('POST', ...args),
  };
}

const state = {
  engineUrl: process.env.EPOCH_ENGINE_URL || 'http://127.0.0.1:5040',
  one_liner: '',
  stage: 'production',
  vibe_words: [],
  reference_queries: [],
  constraints: [],
  audio_path: null,
};

function parseCsv(s) {
  if (!s) return [];
  return String(s)
    .split(',')
    .map((x) => x.trim())
    .filter(Boolean)
    .slice(0, 12);
}

function emitStatus(message) {
  maxApi.outlet(['status', String(message || '')]);
}

function emitError(message) {
  maxApi.outlet(['error', String(message || '')]);
}

function emitPass(passName) {
  maxApi.outlet(['pass', String(passName || '')]);
}

function emitItem(item) {
  maxApi.outlet([
    'item',
    String(item.title || ''),
    String(item.why || ''),
    String(item.ableton_where || ''),
  ]);
}

function requestSse(url, payload) {
  return new Promise((resolve, reject) => {
    const u = new URL(url);
    const lib = u.protocol === 'https:' ? https : http;
    const req = lib.request(
      {
        method: 'POST',
        hostname: u.hostname,
        port: u.port,
        path: u.pathname,
        headers: {
          'content-type': 'application/json',
          accept: 'text/event-stream',
        },
      },
      (res) => {
        if (res.statusCode < 200 || res.statusCode >= 300) {
          reject(new Error(`Engine error: ${res.statusCode}`));
          return;
        }

        let buf = '';
        res.setEncoding('utf8');

        res.on('data', (chunk) => {
          buf += chunk;
          while (true) {
            const idx = buf.indexOf('\n\n');
            if (idx < 0) break;
            const block = buf.slice(0, idx);
            buf = buf.slice(idx + 2);

            const lines = block.split('\n');
            const dataLines = lines.filter((l) => l.startsWith('data:'));
            if (!dataLines.length) continue;

            const jsonText = dataLines
              .map((l) => l.replace(/^data:\s?/, ''))
              .join('\n')
              .trim();
            if (!jsonText) continue;

            let ev;
            try {
              ev = JSON.parse(jsonText);
            } catch (e) {
              emitError(`Bad JSON event: ${e}`);
              continue;
            }

            if (ev.type === 'status') emitStatus(ev.message);
            else if (ev.type === 'error') emitError(ev.message);
            else if (ev.type === 'guidance') {
              emitPass(ev.pass_name);
              if (Array.isArray(ev.items)) {
                for (const it of ev.items) emitItem(it);
              }
            }
          }
        });

        res.on('end', () => resolve());
        res.on('error', (err) => reject(err));
      }
    );

    req.on('error', (err) => reject(err));
    req.write(JSON.stringify(payload));
    req.end();
  });
}

maxApi.addHandler('setEngineUrl', (url) => {
  if (url) state.engineUrl = String(url);
  emitStatus(`Engine URL: ${state.engineUrl}`);
});

maxApi.addHandler('setIdea', (s) => {
  state.one_liner = String(s || '');
});

maxApi.addHandler('setStage', (s) => {
  const v = String(s || '').toLowerCase();
  if (v === 'production' || v === 'mixing' || v === 'mastering') state.stage = v;
});

maxApi.addHandler('setVibes', (s) => {
  state.vibe_words = parseCsv(s);
});

maxApi.addHandler('setRefs', (s) => {
  state.reference_queries = parseCsv(s).slice(0, 6);
});

maxApi.addHandler('setConstraints', (s) => {
  state.constraints = parseCsv(s);
});

maxApi.addHandler('setAudioPath', (s) => {
  const p = String(s || '').trim();
  state.audio_path = p ? p : null;
});

maxApi.addHandler('run', async () => {
  const oneLiner = String(state.one_liner || '').trim();
  if (!oneLiner) {
    emitError('Missing idea (setIdea)');
    return;
  }

  const payload = {
    one_liner: oneLiner,
    stage: state.stage,
    vibe_words: state.vibe_words,
    reference_queries: state.reference_queries,
    constraints: state.constraints,
    audio_path: state.audio_path,
  };

  emitStatus('Starting guidance run');
  try {
    await requestSse(`${state.engineUrl}/v1/guidance/stream`, payload);
    emitStatus('Run complete');
  } catch (e) {
    emitError(String(e && e.message ? e.message : e));
  }
});

emitStatus(`Ready (engine: ${state.engineUrl})`);

