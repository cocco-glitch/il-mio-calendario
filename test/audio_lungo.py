"""Registrazioni lunghe (24/12/2026): due ore superano i 24 MB di Groq. Prima l'app apriva tutto l'audio in memoria (oltre 1,5 GB) e finiva in errore, senza testo.
- A una registrazione vera, webm e mp4, si divide in parti che si ascoltano da sole, coprono tutto e hanno secondi in comune (nessuna parola persa sul taglio).
- D un m4a con indice unico (come Memo Vocali) e un mp3: ogni parte suona quello che deve, al secondo giusto (test/audio/scala.*: una nota diversa ogni secondo).
- E un punto dubbio fa riascoltare solo la parte che lo contiene, e la correzione è la stessa di quando si riascoltava tutto.
- B oltre 24 MB: ogni frase una volta sola, in ordine e coi minuti giusti; le frasi tagliate ai bordi spariscono; l'audio non viene mai decodificato.
- B2 Groq spezza le frasi in punti diversi nelle due parti (a caso, 20 semi): nessuna parola persa e nessuna doppia.
- F wav, flac, ogg e aac non sono mp3 anche se qualche byte ci somiglia (trovato da D: 8 parti illeggibili su 8): si decodificano, e ogni parte suona il suo. Conta
  il contenuto, non il nome del file. Un mp3 con 100 KB rovinati e un m4a troncato: ogni parte si apre e gli orari dopo il guasto restano giusti.
  Mp3 incollati con frequenze diverse (trovato da D: spariva la seconda metà, senza dirlo): si ritrova ogni secondo.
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
# riapre ogni parte di un file (dividi, o la riserva che decodifica) e controlla le note: una diversa ogni secondo, ripetute ogni `giro` secondi
FORMATI = """async ([giro, max, riserva, inizi = [0]]) => { const f = window.__f || document.querySelector('#ff').files[0], c = new AudioContext({ sampleRate: 22050 }), x = await Lezioni.dividi(f, max), p = x || (riserva ? await DividiAudio.decodifica(f) : []), parti = [], male = [], sentite = new Set(); let prove = 0, chiuse = 0;
  for (const y of p) { let d; try { d = await c.decodeAudioData(await y.b.arrayBuffer()); } catch (_) { chiuse++; continue; } const v = d.getChannelData(0); parti.push([+y.da.toFixed(2), +(y.da + d.duration).toFixed(2), y.nome, y.b.type]);
    if (giro) inizi.forEach((da, i) => { for (let k = 0; ; k++) { const t = da + k + .35 - y.da; if (t + y.da + .4 > (inizi[i + 1] ?? 1e9) || t + .65 > d.duration) break; if (t < .45) continue; sentite.add(i + ' ' + k); prove++; let n = 0; const a = Math.round(t * 22050); for (let q = a + 1; q < a + 6615; q++) if (v[q - 1] < 0 && v[q] >= 0) n++; if (Math.abs(n / .3 - 300 - 100 * (k % giro)) > 20) male.push([y.nome, i, k, Math.round(n / .3)]); } }); }
  await c.close(); return { divisi: !!x, parti, chiuse, male, prove, sentite: sentite.size, max: Math.max(...p.map(y => y.b.size)) }; }"""
# 15 minuti di wav a 16 kHz (28,8 MB): fruscio e una nota diversa ogni secondo, 60 note
WAV = """() => { const n = 900 * 16000, x = new Int16Array(n); let s = 7; for (let i = 0; i < n; i++) { s = s * 48271 % 2147483647; x[i] = 9000 * Math.sin(2 * Math.PI * (300 + 100 * (Math.floor(i / 16000) % 30)) * i / 16000) + s % 400 - 200; }
  window.__f = new Blob([new Uint32Array([0x46464952, 36 + n * 2, 0x45564157, 0x20746D66, 16, 0x10001, 16000, 32000, 0x100002, 0x61746164, n * 2]), x], { type: 'audio/wav' }); return __f.size; }"""
PARTI = """async () => { Spiega.pronta = async () => true; Spiega.chat = async () => ({ dubbi: [], termini: [], correzioni: [] }); const o = [], c = new AudioContext(); IA.trascrivi = async b => { let d = 0; try { d = (await c.decodeAudioData(await b.arrayBuffer())).duration; } catch (_) { /* illeggibile: 0 */ } o.push([b.size, Math.round(d)]); return { segments: [{ start: 1, end: 2, text: 'parola' + o.length, avg_logprob: -.1 }] }; };
  await Lezioni.processa(__f, { titolo: 'x', step: '', testo: '' }, () => {}); await c.close(); return o; }"""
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
    qui = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'audio'); leggi = lambda n: open(os.path.join(qui, n), 'rb').read(); flac, ogg, mp3, m4a = [leggi('scala.' + e) for e in ('flac', 'ogg', 'mp3', 'm4a')]
    def prova(nome, tipo, dati, giro, max=16000, inizi=[0]): pg.set_input_files('#ff', {'name': nome, 'mimeType': tipo, 'buffer': dati}); return pg.evaluate(FORMATI, [giro, max, True, inizi])
    pg.evaluate("() => { delete window.__f; }")
    for nome, tipo, dati, n in (('a.flac', 'audio/flac', flac, 7), ('a.ogg', 'audio/ogg', ogg, 13), ('flac chiamato mp3', 'audio/mpeg', flac, 7), ('ogg chiamato wav', 'audio/wav', ogg, 13)):
        r = prova(nome, tipo, dati, 20); ok(not r['divisi'] and not r['chiuse'] and r['prove'] >= n and not r['male'], 'F %s: non è un mp3, si decodifica e suona giusto (parti %s, illeggibili %d, note %d, sbagliate %s)' % (nome, r['parti'][:2], r['chiuse'], r['prove'], r['male'][:3]))
    r = prova('mp3 chiamato wav', 'audio/wav', mp3, 20); ok(r['divisi'] and not r['chiuse'] and not r['male'] and all(x[2].endswith('.mp3') and x[3] == 'audio/mpeg' for x in r['parti']), 'F mp3 chiamato wav: si divide, e le parti si chiamano mp3 (%s)' % r['parti'][:2])
    # registrazioni incollate una dopo l'altra: frequenza, canali o bitrate cambiano a metà. Ogni secondo di ognuna si ritrova, con la sua nota
    n48, n44s, n44, n22 = leggi('nota48.mp3'), leggi('nota44s.mp3'), leggi('nota44.mp3'), leggi('nota22.mp3'); dura = lambda d: prova('x.mp3', 'audio/mpeg', d, 0, 1 << 20)['parti'][-1][1]; d22, d48, d44, d44m = dura(n22), dura(n48), dura(n44s), dura(n44)
    for nome, pezzi in (('22 + 48 kHz', [(n22, d22), (n48, d48)]), ('48 + 22 kHz', [(n48, d48), (n22, d22)]), ('48 mono + 44,1 stereo + 22', [(n48, d48), (n44s, d44), (n22, d22)]), ('stessa frequenza, bitrate diverso', [(mp3, dura(mp3)), (n22, d22)]), ('stessa frequenza, mono + stereo + mono', [(n44, d44m), (n44s, d44), (n44, d44m)])):
        inizi, t = [], 0
        for _, x in pezzi: inizi.append(t); t += x
        r = prova('incollati.mp3', 'audio/mpeg', b''.join(x for x, _ in pezzi), 20, 16000, inizi); attese = sum(int(x - .7) for _, x in pezzi)
        ok(r['divisi'] and not r['chiuse'] and not r['male'] and r['sentite'] >= attese and abs(r['parti'][-1][1] - t) < .5, 'F incollati, %s: ritrovati %d secondi su %d, fine %.1f su %.1f (illeggibili %d, sbagliate %s)' % (nome, r['sentite'], attese, r['parti'][-1][1], t, r['chiuse'], r['male'][:3]))
    # 24/12: fra i due c'è altro, oltre il 2% del file. Prima si decodificava, e la decodifica si ferma al primo: metà registrazione spariva senza avviso
    id3 = lambda n: b'ID3\x03\x00\x00' + bytes([n >> 21, n >> 14 & 127, n >> 7 & 127, n & 127]) + bytes(i * 7 % 251 for i in range(n)); dm = dura(mp3)
    for nome, x, y, dx, dy in (('22 + 48 kHz', n22, n48, d22, d48), ('48 mono + 44,1 stereo', n48, n44s, d48, d44), ('stessa forma', mp3, mp3, dm, dm)):
        for n in (5000, 60000):
            r = prova('copertina.mp3', 'audio/mpeg', x + id3(n) + y, 20, 16000, [0, dx]); attese = int(dx - .7) + int(dy - .7)
            ok(r['divisi'] and not r['chiuse'] and not r['male'] and r['sentite'] >= attese and abs(r['parti'][-1][1] - dx - dy) < .5, 'F incollati, %s, copertina di %d B in mezzo: ritrovati %d secondi su %d, fine %.1f su %.1f (sbagliate %s)' % (nome, n, r['sentite'], attese, r['parti'][-1][1], dx + dy, r['male'][:3]))
    r = prova('guasto.mp3', 'audio/mpeg', n22 + bytes(5000) + n48, 20, 16000, [0, d22 + 5000 * d22 / len(n22)]); ok(r['divisi'] and not r['chiuse'] and not r['male'] and r['sentite'] >= int(d22 - .7) + int(d48 - .7), 'F incollati, 22 + 48 kHz con 5 KB rovinati in mezzo: tutti e due, e il guasto conta come tempo (%d secondi, sbagliate %s)' % (r['sentite'], r['male'][:3]))
    tanti = mp3 * 130; intero = prova('tanti.mp3', 'audio/mpeg', tanti, 0, 600000); meta = len(tanti) // 2; rotto = tanti[:meta] + bytes(100000) + tanti[meta + 100000:]; r = prova('rotto.mp3', 'audio/mpeg', rotto, 0, 600000); f1, f2 = intero['parti'][-1][1], r['parti'][-1][1]
    ok(r['divisi'] and not r['chiuse'] and r['max'] <= 700000, 'F mp3 con 100 KB rovinati su %.1f MB: ogni parte si apre (%d illeggibili), nessuna enorme (%d B)' % (len(tanti) / 1e6, r['chiuse'], r['max'])); ok(abs(f1 - f2) < 1.5, 'F mp3 rovinato: orari giusti dopo il guasto (fine %.1f, intero %.1f)' % (f2, f1))
    r = prova('mezzo.mp3', 'audio/mpeg', mp3 + bytes(5000) + mp3, 0, 60000); ok(not r['divisi'] and not r['chiuse'], 'F perso più del 2%% del file: non si taglia, si decodifica tutto (parti %s)' % r['parti'])
    k, q = m4a.index(b'mdat') - 4, m4a.index(b'moov') - 4; moov = bytearray(m4a[q:]); c = moov.index(b'stco') + 8; quanti = int.from_bytes(moov[c:c + 4], 'big')   # indice davanti ai dati, come nei file scaricati a metà
    for i in range(quanti): z = c + 4 + 4 * i; moov[z:z + 4] = (int.from_bytes(moov[z:z + 4], 'big') + len(moov)).to_bytes(4, 'big')
    davanti = m4a[:k] + bytes(moov) + m4a[k:q]; r = prova('davanti.m4a', 'audio/mp4', davanti, 20); ok(r['divisi'] and not r['chiuse'] and not r['male'] and r['prove'] > 14, 'F m4a con l’indice davanti: %d note, sbagliate %s' % (r['prove'], r['male'][:3])); r = prova('tronco.m4a', 'audio/mp4', davanti[:len(davanti) * 2 // 3], 20)
    ok(r['divisi'] and not r['chiuse'] and not r['male'] and r['prove'] > 8, 'F m4a troncato: le parti che ci sono si aprono e suonano giusto (%s)' % [r['chiuse'], r['prove'], r['male'][:3]])
    peso = pg.evaluate(WAV); r = pg.evaluate(FORMATI, [30, 8 << 20, True]); ok(peso > 25e6 and not r['chiuse'] and len(r['parti']) == 2 and r['prove'] > 890 and not r['male'], 'F wav di %.1f MB: parti %s, illeggibili %d, note %d, sbagliate %s' % (peso / 1e6, r['parti'][:3], r['chiuse'], r['prove'], r['male'][:3]))
    r = pg.evaluate(PARTI); ok(len(r) >= 2 and all(x[0] < 24 * 1048576 and x[1] > 60 for x in r), 'F wav lungo fino a Groq: parti [byte, secondi] %s' % r[:9])
    v = pg.evaluate(DUBBIO, fine); ok(v['ascolti'] == v['parti'], 'E prima passata: %d parti' % v['parti']); ok(0 < v['secondi'] < fine / 8, 'E secondo ascolto: %d s su %d' % (v['secondi'], fine)); ok(v['v2'] == v['attesa'], 'E arrivano le stesse parole che dal riascolto intero (%s)' % v['v2'])
    # C: byte che non sono audio, salvati come registrazione
    pg.evaluate("() => Registrazioni.aggiungi({ id: 'reg-1', nome: 'Lunga', tipo: 'audio/mp4', n: 0, quando: '2026-12-24T08:00:00' }, new Blob([new Uint8Array(25 * 1048576)])).then(() => lezioneAudio({ titolo: '', step: '', testo: '' }, () => {}))"); pg.locator('.dialogo button', has_text='Registrazioni salvate').click(); pg.locator('.reg-riga').get_by_role('button', name='Trascrivi').click()
    pil = pg.locator('.audio-pillola', has_text='troppo lungo'); pil.wait_for(timeout=15000); ok('resta salvato' in pil.inner_text(), 'C lo dice, e l’audio resta salvato (%s)' % pil.inner_text()[:90].replace('\n', ' '))
    with pg.expect_download() as d: pil.get_by_role('button', name='Scarica').click()
    ok(d.value.suggested_filename == 'Lunga.mp4' and os.path.getsize(d.value.path()) == 25 * 1048576, 'C «Scarica» dà il file intero (%s)' % d.value.suggested_filename)
    ok(pil.evaluate("e => { const r = e.getBoundingClientRect(); const t = e.querySelector('.audio-stato'); return r.left >= 0 && r.right <= innerWidth && t.scrollHeight <= t.clientHeight + 1 && [...e.querySelectorAll('button')].every(b => b.scrollWidth <= b.clientWidth && b.getBoundingClientRect().right <= r.right) && !e.querySelector('.audio-giro')?.checkVisibility(); }"), 'C a 360 px testo e tasti interi, niente rotella')
    if os.environ.get('IMC_FOTO'): pg.screenshot(path=os.path.join(os.environ['IMC_FOTO'], 'audio_lungo.png'))
    ok(not er, 'nessun errore di pagina %s' % er[:2]); b.close()
srv.shutdown()
print('TUTTO OK' if not err else '%d FALLITI' % len(err)); raise SystemExit(1 if err else 0)
