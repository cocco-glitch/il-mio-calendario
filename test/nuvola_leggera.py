"""
Sync dell'artefatto leggera (22/12/2026, segnalazione dell'utente: «l'artefatto lagga tanto, le lezioni hanno l'audio a scatti»).
Prima, 3 s dopo OGNI salvataggio si rileggeva e si univa l'intera nuvola. Chromium con processore rallentato 4×; `db` e `user` finti
(contratto 0.2.111: get, set, update), nuvola da ~15 MB. Nessun servizio vero: lo scaricamento reale non è misurato, i byte sì.
- A: un salvataggio legge meno di 300 KB, nessuna lettura dell'intera raccolta, nessun blocco oltre 50 ms; il record arriva nella nuvola.
- B: una modifica di un altro dispositivo (pacco + timbro nell'indice) arriva con la sync dopo, leggendo solo quel pacco.
- D: la lettura completa («Copia ora», apertura) lavora a fette: nessun blocco oltre 50 ms.
- E: in secondo piano parte subito ciò che aspettava i 3 s; al ritorno si legge solo l'indice.
- C: mentre la voce della lezione parla la sync aspetta; alla pausa parte.
Nuvola di 13 MB: 64 pacchi da ~200 KB, la media dei dati veri.
Uso: python3 test/nuvola_leggera.py   (IMC_NUVOLA_DIST = un'altra build, per la prova rossa)
"""
import os, subprocess, sys
from playwright.sync_api import sync_playwright
from comune import servi
RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.environ.get('IMC_NUVOLA_DIST')
if not DIST:
    subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True); DIST = os.path.join(RAD, 'dist-artefatto')
srv, base = servi(DIST)
MB = float(os.environ.get('IMC_NUVOLA_MB', '13'))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
FINTO = """{ const DB = window.__db = {}, C = window.__c = { intere: 0, byte: 0, doc: [], scritti: [] };
  const peso = o => JSON.stringify(o ?? null).length, attesa = () => new Promise(r => setTimeout(r, 60));
  const unisci = (a, b) => { for (const k in b) if (b[k] && typeof b[k] === 'object' && !Array.isArray(b[k]) && a[k] && typeof a[k] === 'object') unisci(a[k], b[k]); else a[k] = b[k]; return a; };
  const gelo = o => { if (o && typeof o === 'object') { Object.freeze(o); Object.values(o).forEach(gelo); } return o; };
  const col = p => ({ get: async () => { await attesa(); const o = DB[p] || {}, docs = [];
      for (const id of Object.keys(o).sort()) { const d = structuredClone(o[id]); docs.push({ id, data: () => d }); if (p.startsWith('data/')) C.byte += peso(d); await new Promise(r => setTimeout(r)); }   // la copia la fa il visore: qui a pezzi, per misurare solo l'app
      if (p.startsWith('data/')) C.intere++; return { docs, metadata: { fromCache: false } }; },
    doc: id => ({ get: async () => { await attesa(); const x = (DB[p] || {})[id]; C.doc.push(id); C.byte += peso(x); const d = structuredClone(x); return { exists: !!x, data: () => d }; },
      set: async d => { await attesa(); (DB[p] = DB[p] || {})[id] = structuredClone(d); C.scritti.push(id); },
      update: async d => { await attesa(); const x = (DB[p] || {})[id]; if (!x) throw Object.assign(new Error('manca'), { code: 'invalid_argument' }); unisci(x, structuredClone(d)); C.scritti.push(id); } }) });
  window.claude = { use: async n => n === 'db' ? { collection: col } : n === 'user' ? { id: async () => 'u1', isOwner: async () => true } : null };
  try { localStorage.setItem('imc-nuvola-rec', '1'); } catch (e) {}
  window.__lunghi = []; new PerformanceObserver(l => l.getEntries().forEach(e => __lunghi.push([Math.round(e.startTime), Math.round(e.duration)]))).observe({ entryTypes: ['longtask'] }); }"""
SEME = """mb => { const n = Math.round(mb * 1e6 / 2600), t = 'parola di prova '.repeat(150).slice(0, 2300);
  const id = i => 'ap-' + [2654435761, 40503, 2246822519].map(k => (Math.imul(i + 7, k) >>> 0).toString(36)).join('');   // sparsi come gli id veri: in fila affollerebbero pochi pacchi
  for (let i = 0; i < n; i++) Stato.salva({ id: id(i), type: 'appunto', titolo: 'Appunto ' + i, testo: t + i, updatedAt: 0 }, true); }"""
QUIETE = "() => window.Artefatto === undefined && typeof Artefatto !== 'undefined' && Artefatto.nuvola.stato === 'ok'"
DOVE = "id => Object.values(__db['data/users/u1'] || {}).some(d => d.r && d.r[id])"
azzera = "() => { Object.assign(__c, { intere: 0, byte: 0, doc: [], scritti: [] }); __lunghi.length = 0; window.__t0 = performance.now(); }"
def blocchi(pg): return pg.evaluate("() => __lunghi.filter(x => x[0] >= __t0 && x[1] > 50).map(x => [Math.round(x[0] - __t0), x[1]])")

with sync_playwright() as pw:
    b = pw.chromium.launch(); ctx = b.new_context(viewport={'width': 1180, 'height': 820}, locale='it-IT', service_workers='block'); ctx.add_init_script(FINTO)
    pg = ctx.new_page(); pe = []; pg.on('pageerror', lambda e: pe.append(str(e))); pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar')
    pg.wait_for_function(QUIETE, timeout=30000); pg.evaluate(SEME, MB)
    pg.wait_for_function("n => Object.values(__db['data/users/u1'] || {}).reduce((s, d) => s + Object.keys(d.r || {}).length, 0) + Object.values(__db['data/users/u1'] || {}).filter(d => d.z).length >= n", arg=round(MB * 1e6 / 2600), timeout=60000)
    pg.wait_for_function(QUIETE, timeout=30000); peso = pg.evaluate("() => JSON.stringify(__db).length / 1e6")
    pg.evaluate("() => CopieLocali.giornaliera()")   # la copia del giorno parte a 15 s dall'avvio e cadeva dentro la misura (~520 ms a 4×): non è la sync
    cd = ctx.new_cdp_session(pg); cd.send('Emulation.setCPUThrottlingRate', {'rate': 4})
    # A. un salvataggio
    pg.evaluate(azzera); pg.evaluate("() => Stato.salva({ id: 'ap-uno', type: 'appunto', titolo: 'Uno', testo: 'una riga', updatedAt: 0 }, true)")
    pg.wait_for_function(DOVE, arg='ap-uno', timeout=20000); pg.wait_for_function(QUIETE, timeout=20000)
    c, bl = pg.evaluate('() => __c'), blocchi(pg)
    print('      nuvola %.1f MB · letti %d KB · letture intere %d · documenti %s · blocchi > 50 ms %s (totale %d ms)' % (peso, c['byte'] / 1000, c['intere'], c['doc'], bl, sum(x[1] for x in bl)))
    ok(c['intere'] == 0 and c['byte'] < 300000, 'A un salvataggio legge meno di 300 KB, mai tutta la nuvola (%d KB, %d letture intere)' % (c['byte'] / 1000, c['intere']))
    ok(not bl, 'A nessun blocco oltre 50 ms (%s)' % bl)
    # B. un altro dispositivo ha scritto un pacco
    pg.evaluate(azzera); pg.evaluate("""() => { const o = __db['data/users/u1'], p = Artefatto.paccoDi('ap-altro'), t = Date.now();
      (o[p] ||= { v: 1, r: {} }).r['ap-altro'] = { id: 'ap-altro', type: 'appunto', titolo: 'Altro', testo: 'x', updatedAt: t }; if (o.indice) o.indice.s[p] = 'altro' + t; Artefatto.sincronizza(); }""")
    pg.wait_for_function("() => !!Stato.prendi('ap-altro')", timeout=20000); c = pg.evaluate('() => __c')
    ok(c['intere'] == 0 and c['byte'] < 300000, 'B la modifica di un altro dispositivo arriva leggendo solo il suo pacco (%d KB, %s)' % (c['byte'] / 1000, c['doc']))
    pg.wait_for_function(QUIETE, timeout=20000)
    # D. lettura completa
    pg.evaluate(azzera); pg.evaluate("() => Artefatto.sincronizza(true)"); c, bl = pg.evaluate('() => __c'), blocchi(pg)
    ok(c['intere'] == 1 and not bl, 'D la lettura completa non blocca la pagina oltre 50 ms (%d letture intere, blocchi %s)' % (c['intere'], bl))
    # E. secondo piano e ritorno
    VISTA = "n => { Object.defineProperty(document, 'hidden', { configurable: true, get: () => n }); document.dispatchEvent(new Event('visibilitychange')); }"
    pg.evaluate("() => { window.__voce = false; }"); pg.evaluate(azzera); pg.evaluate("() => { Stato.salva({ id: 'ap-via', type: 'appunto', titolo: 'Via', testo: 'x', updatedAt: 0 }, true); }"); pg.evaluate(VISTA, True)
    pg.wait_for_function(DOVE, arg='ap-via', timeout=8000); t = pg.evaluate("() => performance.now() - __t0")
    ok(t < 2900, 'E in secondo piano la copia parte subito, senza aspettare i 3 s (%d ms)' % t); pg.wait_for_function(QUIETE)
    pg.evaluate(azzera); pg.evaluate(VISTA, False); pg.wait_for_function("() => __c.doc.includes('indice')", timeout=8000); pg.wait_for_function(QUIETE); c = pg.evaluate('() => __c')
    ok(c['intere'] == 0 and c['byte'] < 300000, 'E al ritorno in primo piano si guarda l’indice, non tutta la nuvola (%d KB, %s)' % (c['byte'] / 1000, c['doc']))
    # C. la voce parla
    pg.evaluate("() => caricaChunk('lezione-voce.js', () => typeof LezioneVoce !== 'undefined')")
    pg.evaluate("() => { window.__voce = true; Object.defineProperty(LezioneVoce, 'parla', { configurable: true, get: () => window.__voce }); }")
    pg.evaluate(azzera); pg.evaluate("() => Stato.salva({ id: 'ap-due', type: 'appunto', titolo: 'Due', testo: 'x', updatedAt: 0 }, true)")
    pg.wait_for_function("() => performance.now() - __t0 > 7000", timeout=15000); c = pg.evaluate('() => __c')
    ok(not c['doc'] and not c['intere'] and not c['scritti'], 'C mentre la voce parla la sync aspetta (letti %s, scritti %s)' % (c['doc'], c['scritti']))
    pg.evaluate("() => { window.__voce = false; }"); 
    try: pg.wait_for_function(DOVE, arg='ap-due', timeout=8000); partita = True
    except Exception as e: partita = False; print('      ', str(e)[:80])
    ok(partita, 'C alla pausa la sync parte da sola'); ok(not pe, '0 errori di pagina %s' % pe[:2]); b.close()
srv.shutdown(); print('TUTTO OK' if not err else '%d FALLITI' % len(err)); sys.exit(1 if err else 0)
