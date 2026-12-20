// P0 (20/12/2026) — prova Piper: motore in un worker classico, un filo solo (numThreads = 1: niente intestazioni COOP/COEP su GitHub Pages).
// Non fa parte dell'app: nessun chunk, nessun legame con public/sw.js. Versioni fissate; il modello resta fuori da git.
'use strict';
const ORT = 'https://cdn.jsdelivr.net/npm/onnxruntime-web@1.18.0/dist/';
const PW = 'https://cdn.jsdelivr.net/npm/@diffusionstudio/piper-wasm@1.0.0/build/';
const VOCE = 'https://huggingface.co/rhasspy/piper-voices/resolve/main/it/it_IT/paola/medium/it_IT-paola-medium.onnx';
const CACHE = 'prova-piper-motore-1';   // il worker tiene in cache voce e motore (circa 95 MB) e li apre da blob: senza rete non dipende dal service worker

let conf = null, sessione = null, fon = null, risposta = null;
const file = {};
let daRete = false;   // vero se almeno un file è arrivato dalla rete in questo avvio
const ora = () => performance.now();

// Scarica un file (o lo prende dalla cache) e riporta l'avanzamento.
async function prendi(url, etichetta) {
  const c = await caches.open(CACHE);
  const t0 = ora();
  let r = await c.match(url);
  if (r) return { buf: await r.arrayBuffer(), ms: ora() - t0, da: 'cache' };
  daRete = true;
  r = await fetch(url);
  if (!r.ok) throw new Error(etichetta + ': HTTP ' + r.status);
  const tot = +r.headers.get('content-length') || 0, lettore = r.body.getReader(), pezzi = [];
  let n = 0, ultimo = 0;
  for (;;) {
    const { done, value } = await lettore.read();
    if (done) break;
    pezzi.push(value); n += value.length;
    if (ora() - ultimo > 250) { ultimo = ora(); postMessage({ tipo: 'scarico', etichetta, n, tot }); }
  }
  const buf = new Uint8Array(n); let o = 0;
  for (const p of pezzi) { buf.set(p, o); o += p.length; }
  await c.put(url, new Response(buf, { headers: { 'content-type': 'application/octet-stream' } }));
  return { buf: buf.buffer, ms: ora() - t0, da: 'rete' };
}

async function nuovoFonemizzatore() {
  return self.createPiperPhonemize({
    print: d => { if (risposta) { const f = risposta; risposta = null; f.ok(JSON.parse(d).phoneme_ids); } },
    printErr: m => { if (risposta && /error/i.test(m)) { const f = risposta; risposta = null; f.no(new Error(m)); } },
    locateFile: u => u.endsWith('.wasm') ? file.wasm : u.endsWith('.data') ? file.data : PW + u
  });
}

function fonemi(testo) {
  return new Promise((ok, no) => {
    risposta = { ok, no };
    try { fon.callMain(['-l', conf.espeak.voice, '--input', JSON.stringify([{ text: testo }]), '--espeak_data', '/espeak-ng-data']); }
    catch (e) { risposta = null; no(e); }
  });
}

async function avvia() {
  const t = {}, t0 = ora();
  const blob = async (url, tipo) => URL.createObjectURL(new Blob([(await prendi(url, url.split('/').pop())).buf], { type: tipo }));
  const [ortJs, pwJs, ortWasm] = await Promise.all([blob(ORT + 'ort.wasm.min.js', 'text/javascript'), blob(PW + 'piper_phonemize.js', 'text/javascript'),
    blob(ORT + 'ort-wasm-simd.wasm', 'application/wasm')]);
  file.wasm = await blob(PW + 'piper_phonemize.wasm', 'application/wasm');
  file.data = await blob(PW + 'piper_phonemize.data', 'application/octet-stream');
  importScripts(ortJs, pwJs);
  t.script = ora() - t0;
  self.ort.env.wasm.numThreads = 1;
  self.ort.env.wasm.simd = true;
  self.ort.env.wasm.wasmPaths = { 'ort-wasm-simd.wasm': ortWasm };
  const j = await prendi(VOCE + '.json', 'configurazione');
  conf = JSON.parse(new TextDecoder().decode(j.buf));
  const m = await prendi(VOCE, 'voce');
  t.scarico = m.ms; t.da = daRete ? 'rete' : 'cache'; t.mb = m.buf.byteLength / 1e6;
  let t1 = ora();
  fon = await nuovoFonemizzatore();
  t.fonemizzatore = ora() - t1;
  t1 = ora();
  sessione = await self.ort.InferenceSession.create(m.buf, { executionProviders: ['wasm'] });
  t.sessione = ora() - t1;
  t.totale = ora() - t0;
  return t;
}

async function pezzo(testo) {
  let t0 = ora(), id;
  try { id = await fonemi(testo); }
  catch (e) { fon = await nuovoFonemizzatore(); id = await fonemi(testo); }   // se il modulo non si riusa, se ne crea uno nuovo
  const tFon = ora() - t0, T = self.ort.Tensor, inf = conf.inference;
  const ingressi = {
    input: new T('int64', BigInt64Array.from(id, BigInt), [1, id.length]),
    input_lengths: new T('int64', BigInt64Array.from([BigInt(id.length)]), [1]),
    scales: new T('float32', Float32Array.from([inf.noise_scale, inf.length_scale, inf.noise_w]), [3])
  };
  if (Object.keys(conf.speaker_id_map || {}).length) ingressi.sid = new T('int64', BigInt64Array.from([0n]), [1]);
  t0 = ora();
  const pcm = (await sessione.run(ingressi)).output.data;
  return { pcm: Float32Array.from(pcm), tFon, tInf: ora() - t0 };
}

onmessage = async e => {
  const d = e.data;
  try {
    if (d.tipo === 'avvia') postMessage({ tipo: 'pronto', t: await avvia(), sr: conf.audio.sample_rate });
    else if (d.tipo === 'parla') {
      for (let i = 0; i < d.pezzi.length; i++) {
        const r = await pezzo(d.pezzi[i]);
        postMessage({ tipo: 'audio', id: d.id, i, ultimo: i === d.pezzi.length - 1, ...r }, [r.pcm.buffer]);
      }
    }
  } catch (err) { postMessage({ tipo: 'errore', id: d.id, msg: String(err && err.message || err) }); }
};
