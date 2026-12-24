"""Registrazioni lunghe (24/12/2026): due ore superano i 24 MB di Groq. Prima l'app apriva tutto l'audio in memoria (oltre 1,5 GB) e finiva in errore, senza testo.
- A una registrazione vera, webm e mp4, si divide in parti che si ascoltano da sole, coprono tutto e hanno secondi in comune (nessuna parola persa sul taglio).
- D un m4a con indice unico (come Memo Vocali) e un mp3: ogni parte suona quello che deve, al secondo giusto (test/audio/scala.*: una nota diversa ogni secondo).
- E un punto dubbio fa riascoltare solo la parte che lo contiene, e la correzione è la stessa di quando si riascoltava tutto.
- B oltre 24 MB: ogni frase una volta sola, in ordine e coi minuti giusti; le frasi tagliate ai bordi spariscono; l'audio non viene mai decodificato.
- B2 Groq spezza le frasi in punti diversi nelle due parti (a caso, 20 semi): nessuna parola persa e nessuna doppia.
- C un file che non si può dividere: lo dice, e una registrazione salvata si può scaricare.
Microfono finto di Chromium; Groq sostituito in pagina. L'mp4 è quello di Chromium, non di Safari."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url
srv, BASE = servi(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); URL = ruolo_url(BASE + 'index.html', 'owner')
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
REGISTRA = """async tipo => { const s = await navigator.mediaDevices.getUserMedia({ audio: true }), r = new MediaRecorder(s, { mimeType: tipo, audioBitsPerSecond: 32000 }), p = []; r.ondataavailable = e => p.push(e.data);
  r.start(2000); await new Promise(ok => { const t = performance.now(), g = () => performance.now() - t > 13000 ? ok() : requestAnimationFrame(g); g(); }); await new Promise(ok => { r.onstop = ok; r.stop(); }); s.getTracks().forEach(t => t.stop()); window.__b = new Blob(p, { type: r.mimeType });
  const c = window.__c = new AudioContext(), dura = async b => (await c.decodeAudioData(await b.arrayBuffer())).duration, x = await Lezioni.dividi(__b, 1) ; if (!x) return null;
  const due = await Lezioni.dividi(__b, Math.ceil(__b.size / 2)), o = []; for (const y of due) o.push([y.da, y.da + await dura(y.b), y.nome]); return { intero: await dura(__b), parti: o, minime: x.length }; }"""
# un webm oltre 24 MB fatto di gruppi veri ripetuti, ognuno col suo orario (2 s): intestazione + gruppi della registrazione appena fatta
LUNGO = """async () => { const u = new Uint8Array(await __b.arrayBuffer()), g = []; for (let i = 0; i < u.length - 4; i++) if (u[i] === 0x1F && u[i + 1] === 0x43 && u[i + 2] === 0xB6 && u[i + 3] === 0x75) g.push(i);
  const testa = u.slice(0, g[0]), corpo = u.slice(g[1] + 12, g[2]), p = [testa]; let q = g[1] + 12, n = 0, tot = 0; const pt = u[g[1] + 13] & 127, dati = u.slice(g[1] + 14 + pt, g[2]);
  while (tot < 25.5 * 1048576) { const t = n * 2000, c = new Uint8Array([0x1F, 0x43, 0xB6, 0x75, 1, 255, 255, 255, 255, 255, 255, 255, 0xE7, 0x84, t >>> 24, t >>> 16 & 255, t >>> 8 & 255, t & 255]); p.push(c, dati); tot += c.length + dati.length; n++; }
  window.__l = new Blob(p, { type: 'audio/webm;codecs=opus' }); return [__l.size, n * 2]; }"""
PROVA = """async fine => { window.__dec = 0; const v = BaseAudioContext.prototype.decodeAudioData; BaseAudioContext.prototype.decodeAudioData = function (...a) { __dec++; return v.apply(this, a); };
  Spiega.pronta = async () => true; Spiega.chat = async () => ({ dubbi: [], termini: [], correzioni: [] }); const da = (await Lezioni.dividi(__l)).map(x => x.da); da.push(fine); let k = 0; window.__mis = [];
  IA.trascrivi = async (b, o) => { const i = k++, inizio = da[i], stop = i + 2 < da.length ? da[i + 1] + 8 : fine, s = []; __mis.push(b.size);   // una frase ogni 5 s (3-8, 8-13…): ai bordi quella tagliata arriva storpiata
    for (let t = 3; t < fine; t += 5) { const a = Math.max(t, inizio), e = Math.min(t + 5, stop); if (e - a < .3) continue; s.push({ start: a - inizio, end: e - inizio, text: e - a < 4.9 && t + 5 <= fine ? 'tagliata' + t : 'f' + t, avg_logprob: -.1 }); } return { segments: s }; };
  const r = await Lezioni.processa(__l, { titolo: 'x', step: '', testo: '' }, () => {}); BaseAudioContext.prototype.decodeAudioData = v; return { t: r.seg.map(x => x.t.toLowerCase()), s: r.seg.map(x => x.s), chiamate: k, dec: __dec, mis: __mis }; }"""
# parole ogni mezzo secondo, frasi di lunghezza a caso diverse per ogni parte; le parole a cavallo del bordo arrivano storpiate
CASO = """async ([fine, seme]) => { let x = seme; const rnd = () => (x = x * 48271 % 2147483647) / 2147483647, da = (await Lezioni.dividi(__l)).map(x => x.da); let k = 0;
  IA.trascrivi = async () => { const i = k++, a = da[i], stop = i + 1 < da.length ? da[i + 1] + 8 : fine, s = []; let q = Math.ceil(a * 2); const ult = Math.floor(stop * 2); if (i && rnd() < .5) s.push({ start: 0, end: .3, text: 'mozza', avg_logprob: -.1 });
    while (q < ult) { const n = Math.min(ult - q, 2 + Math.floor(rnd() * 16)), w = []; for (let j = 0; j < n; j++) w.push('p' + (q + j)); s.push({ start: q / 2 - a, end: (q + n) / 2 - a, text: w.join(' ') + '.', avg_logprob: -.1 }); q += n; } return { segments: s }; };
  const r = await Lezioni.processa(__l, { titolo: 'x', step: '', testo: '' }, () => {}), w = r.seg.map(x => x.t).join(' ').toLowerCase().match(/[a-z]+[0-9]*/g), n = {}; w.forEach(y => n[y] = (n[y] || 0) + 1); const tot = Math.floor(fine * 2);
  let perse = 0, doppie = 0; for (let j = 0; j < tot; j++) { const c = n['p' + j] || 0; if (!c) perse++; if (c > 1) doppie++; } return [perse, doppie, n.mozza || 0, tot]; }"""
NOTE = """async () => { const f = document.querySelector('#ff').files[0], c = new AudioContext({ sampleRate: 22050 }), suona = async b => { const x = await c.decodeAudioData(await b.arrayBuffer()); return [x.getChannelData(0), x.duration]; };
  const nota = (d, t) => { let n = 0; const a = Math.round(t * 22050), z = a + 6615; for (let i = a + 1; i < z; i++) if (d[i - 1] < 0 && d[i] >= 0) n++; return n / .3; };   // passaggi per lo zero in 0,3 s
  const [, intero] = await suona(f), p = await Lezioni.dividi(f, 16000), parti = [], male = []; let prove = 0;
  for (const x of p || []) { const [d, s] = await suona(x.b); parti.push({ da: x.da, fine: x.da + s }); for (let k = Math.ceil(x.da + .1); k + 1 < x.da + s; k++) { prove++; const h = nota(d, k + .35 - x.da); if (Math.abs(h - 300 - 100 * k) > 20) male.push([x.nome, k, Math.round(h)]); } } await c.close(); return { intero, parti, male, prove }; }"""
DUBBIO = """async fine => { const quale = Math.round(fine / 2 / 5), chat = Spiega.chat, L = Lezioni.dividi, tutte = await L(__l), fini = await L(__l, 2 << 20), voce = (da, a) => { const s = []; for (let t = Math.ceil(da / 5) * 5; t + 5 <= a; t += 5) s.push({ start: t - da, end: t + 5 - da, text: 'v' + t + ' x', avg_logprob: t === quale * 5 ? -1.4 : -.1 }); return s; };
  let ascolti = 0, secondi = 0, v2 = null; const estremi = l => l.map((x, i) => [x.da, i + 1 < l.length ? l[i + 1].da + 8 : fine]);
  IA.trascrivi = async (b, o) => { const l = /turbo/.test(o.modello) ? tutte : fini, i = +o.nome.match(/[0-9]+/)[0] - 1, [a, z] = estremi(l)[i]; if (l === tutte) ascolti++; else secondi += z - a; return { segments: voce(a, z) }; };
  Spiega.chat = async m => { const t = m[1].content; if (/Segmenti numerati/.test(t)) return { dubbi: [t.includes('\\n' + quale + ' |') || t.includes(quale + ' | ') ? { i: quale, motivo: 'x' } : { i: -1 }], termini: [] }; const c = JSON.parse(t.slice(t.lastIndexOf('\\n') + 1)); v2 = c[0].v2; return { correzioni: [] }; };
  await Lezioni.processa(__l, { titolo: 'x', step: '', testo: '' }, () => {}); Spiega.chat = chat; const t = quale * 5; return { ascolti, parti: tutte.length, secondi: Math.round(secondi), v2, attesa: [t - 5, t, t + 5].map(x => 'v' + x + ' x').join(' ') }; }"""
with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream']); ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', service_workers='block', permissions=['microphone'], accept_downloads=True)
    pg = ctx.new_page(); er = []; pg.on('pageerror', lambda e: er.append(str(e))); pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.evaluate("() => caricaChunk('lezioni-audio.js', () => typeof Lezioni !== 'undefined')")
    for tipo in ('audio/mp4', 'audio/webm;codecs=opus'):
        r = pg.evaluate(REGISTRA, tipo); q = r and r['parti'] or []; n = tipo.split(';')[0]
        ok(len(q) > 1, 'A %s: si divide (%s)' % (n, q)); ok(bool(q) and q[0][0] < .2 and abs(q[-1][1] - r['intero']) < .3, 'A %s: dal principio alla fine (%.1f s)' % (n, r['intero']))
        ok(all(y[0] < x[1] - 1 for x, y in zip(q, q[1:])) and len(q) > 1, 'A %s: secondi in comune %s' % (n, ['%.1f' % (x[1] - y[0]) for x, y in zip(q, q[1:])]))
    size, fine = pg.evaluate(LUNGO); ok(size > 24 * 1048576, 'B file di %.1f MB, %d minuti' % (size / 1048576, fine // 60)); r = pg.evaluate(PROVA, fine); atteso = ['f%d' % t for t in range(3, fine, 5)]
    ok(r['chiamate'] > 1 and max(r['mis']) < 24 * 1048576, 'B %d parti, tutte sotto il limite' % r['chiamate']); ok(r['dec'] == 0, 'B l’audio non viene mai decodificato')
    ok(r['t'][:-1] == atteso[:-1], 'B ogni frase una volta sola e in ordine (%d su %d; diverse: %s)' % (len(r['t']), len(atteso), [x for x in r['t'] if x not in atteso][:4])); ok(all(abs(s - 3 - 5 * i) < .01 for i, s in enumerate(r['s'][:-1])), 'B coi minuti giusti')
    v = [pg.evaluate(CASO, [fine, s]) for s in range(1, 21)]; ok(all(x[0] == 0 for x in v), 'B2 frasi spezzate a caso, 20 semi: parole perse %s su %d' % ([x[0] for x in v], v[0][3])); ok(all(x[1] == 0 for x in v), 'B2 parole doppie %s' % [x[1] for x in v]); ok(all(x[2] == 0 for x in v), 'B2 mozziconi al bordo %s' % [x[2] for x in v])
    pg.evaluate("() => { const i = document.createElement('input'); i.type = 'file'; i.id = 'ff'; document.body.append(i); }")
    for f in ('scala.m4a', 'scala.mp3'):
        pg.set_input_files('#ff', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'audio', f)); r = pg.evaluate(NOTE)
        ok(len(r['parti']) > 2 and r['parti'][0]['da'] == 0 and abs(r['parti'][-1]['fine'] - r['intero']) < .15, 'D %s: %d parti, dal principio alla fine (%.1f s)' % (f, len(r['parti']), r['intero'])); ok(all(y['da'] < x['fine'] - .5 for x, y in zip(r['parti'], r['parti'][1:])), 'D %s: secondi in comune' % f)
        ok(r['prove'] > 14 and not r['male'], 'D %s: ogni parte suona i suoi secondi (%d note; sbagliate %s)' % (f, r['prove'], r['male'][:4]))
    v = pg.evaluate(DUBBIO, fine); ok(v['ascolti'] == v['parti'], 'E prima passata: %d parti' % v['parti']); ok(0 < v['secondi'] < fine / 8, 'E secondo ascolto: %d s su %d' % (v['secondi'], fine)); ok(v['v2'] == v['attesa'], 'E arrivano le stesse parole che dal riascolto intero (%s)' % v['v2'])
    # C: byte che non sono audio, salvati come registrazione
    pg.evaluate("() => Registrazioni.aggiungi({ id: 'reg-1', nome: 'Lunga', tipo: 'audio/mp4', n: 0, quando: '2026-12-24T08:00:00' }, new Blob([new Uint8Array(25 * 1048576)])).then(() => lezioneAudio({ titolo: '', step: '', testo: '' }, () => {}))"); pg.locator('.dialogo button', has_text='Trascrivi «').click()
    pil = pg.locator('.audio-pillola', has_text='troppo lungo'); pil.wait_for(timeout=15000); ok('resta salvato' in pil.inner_text(), 'C lo dice, e l’audio resta salvato (%s)' % pil.inner_text()[:90].replace('\n', ' '))
    with pg.expect_download() as d: pil.get_by_role('button', name='Scarica').click()
    ok(d.value.suggested_filename == 'Lunga.mp4' and os.path.getsize(d.value.path()) == 25 * 1048576, 'C «Scarica» dà il file intero (%s)' % d.value.suggested_filename)
    ok(pil.evaluate("e => { const r = e.getBoundingClientRect(); const t = e.querySelector('.audio-stato'); return r.left >= 0 && r.right <= innerWidth && t.scrollHeight <= t.clientHeight + 1 && [...e.querySelectorAll('button')].every(b => b.scrollWidth <= b.clientWidth && b.getBoundingClientRect().right <= r.right) && !e.querySelector('.audio-giro')?.checkVisibility(); }"), 'C a 360 px testo e tasti interi, niente rotella')
    if os.environ.get('IMC_FOTO'): pg.screenshot(path=os.path.join(os.environ['IMC_FOTO'], 'audio_lungo.png'))
    ok(not er, 'nessun errore di pagina %s' % er[:2]); b.close()
srv.shutdown()
print('TUTTO OK' if not err else '%d FALLITI' % len(err)); raise SystemExit(1 if err else 0)
