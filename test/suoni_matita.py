"""Suoni «Matita e carta» (14/12, decisione dell'utente del 13/12): i 4 suoni di su-richiesta/07-suoni.ts
(pannello, giusta, sbagliata, fine quiz) passano al set matitaA di design/notte-1314/effetti, con gli stessi volumi e
lo stesso interruttore. Il test rende ogni suono in un OfflineAudioContext al posto di quello di Tocco e controlla:
- A: ogni suono si sente, dura al massimo 700 ms e non dà errori;
- B: stessa intensità dei suoni di prima allo stesso volume (RMS su 30 ms, mediana di 7 rese, rapporto 0,7-1,4);
- C: al volume massimo il picco resta sotto -3 dBFS;
- D: volume a zero o «Suoni: Spenti» = nessun nodo audio creato;
- E: il foglio «Volume e prova» si apre da Altro › Aspetto e ogni «Prova» crea i nodi del suono nuovo nell'audio dell'app.
La rete esterna è bloccata (l'app prova a caricare l'accesso Google)."""
import os, re
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url
RADICE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')
srv, _ = servi(RADICE)
URL = ruolo_url('http://127.0.0.1:%d/index.html' % srv.server_address[1], 'owner')
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

# Suoni di prima (07-suoni.ts fino al 13/12): riferimento dell'intensità, guadagno volume × 0,22.
MISURA = """async ([cat, vol, vecchio]) => {
  const sr = 44100, oc = new OfflineAudioContext(1, sr, sr), cats = ['nav', 'giusta', 'sbagliata', 'traguardo'];
  if (vecchio) {
    const NOTE = { nav: [[740, 0, .05]], giusta: [[660, 0, .09], [990, .075, .16]], sbagliata: [[330, 0, .12], [262, .1, .2]], traguardo: [[523, 0, .1], [659, .09, .1], [784, .18, .1], [1047, .27, .3]] };
    const PRE = { nav: .3, giusta: .5, sbagliata: .5, traguardo: .6 }, t0 = .01, u = oc.createGain(); u.gain.value = PRE[cat] * .22; u.connect(oc.destination);
    for (const [f, ini, dur] of NOTE[cat]) { const o = oc.createOscillator(), g = oc.createGain(); o.type = cat === 'sbagliata' ? 'triangle' : 'sine';
      o.frequency.setValueAtTime(f, t0 + ini); g.gain.setValueAtTime(.0001, t0 + ini); g.gain.exponentialRampToValueAtTime(1, t0 + ini + .012); g.gain.exponentialRampToValueAtTime(.0001, t0 + ini + dur);
      o.connect(g); g.connect(u); o.start(t0 + ini); o.stop(t0 + ini + dur + .02); }
  } else {
    await caricaChunk('suoni.js', () => typeof Suoni !== 'undefined');
    const prima = Tocco.contesto, i = imp(); let nodi = 0; const cg = oc.createGain.bind(oc); oc.createGain = () => { nodi++; return cg(); };
    const vv = i.volumi; i.volumi = vol === null ? undefined : { nav: vol, quiz: vol, traguardi: vol };
    await new Promise(r => setTimeout(r, 130));   // 07-suoni.ts non ripete lo stesso suono entro 120 ms
    Tocco.contesto = () => oc; try { Suoni.suona(cat, true); } finally { Tocco.contesto = prima; i.volumi = vv; }
    if (!nodi) return { nodi: 0 };
  }
  const x = (await oc.startRendering()).getChannelData(0), w = Math.round(sr * .03);
  let picco = 0, rms = 0, s = 0, ult = 0;
  for (let k = 0; k < x.length; k++) { const a = Math.abs(x[k]); if (a > picco) picco = a; if (a > .00316) ult = k; s += x[k] * x[k]; if (k >= w) s -= x[k - w] * x[k - w]; if (k >= w - 1) rms = Math.max(rms, Math.sqrt(Math.max(0, s) / w)); }
  return { nodi: 1, picco, rms, ms: Math.round(ult / sr * 1000), nan: x.some(v => !isFinite(v)) };
}"""

with sync_playwright() as p:
    ctx = p.chromium.launch().new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome')
    ctx.route('https://**/*', lambda r: r.abort())
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    med = lambda v: sorted(v)[len(v) // 2]
    for cat in ('nav', 'giusta', 'sbagliata', 'traguardo'):
        nuovi = [pg.evaluate(MISURA, [cat, None, False]) for _ in range(7)]
        vecchio = pg.evaluate(MISURA, [cat, None, True])
        ok(all(r['nodi'] and r['rms'] > 1e-3 and not r['nan'] for r in nuovi) and max(r['ms'] for r in nuovi) <= 700,
           'A %s: si sente e dura %d ms (≤ 700)' % (cat, max(r['ms'] for r in nuovi)))
        rap = med([r['rms'] for r in nuovi]) / vecchio['rms']
        ok(0.7 <= rap <= 1.4, 'B %s: intensità %.2f volte quella di prima al volume predefinito (0,7-1,4)' % (cat, rap))
        alto = max(pg.evaluate(MISURA, [cat, 1, False])['picco'] for _ in range(5))
        ok(alto <= 0.708, 'C %s: picco a volume 1 = %.3f (≤ 0,708, cioè -3 dBFS)' % (cat, alto))
        ok(pg.evaluate(MISURA, [cat, 0, False])['nodi'] == 0, 'D %s: volume a zero non crea nodi audio' % cat)
    # D: interruttore generale spento → Tocco.suono non carica né suona nulla
    spento = pg.evaluate("""async () => { await caricaChunk('suoni.js', () => typeof Suoni !== 'undefined'); const i = imp(), s = i.suono, prima = Tocco.contesto; let chiesto = 0;
      Tocco.contesto = () => { chiesto++; return null; }; i.suono = 'no'; try { Tocco.suono('giusta'); Suoni.suona('traguardo'); } finally { i.suono = s; Tocco.contesto = prima; } return chiesto; }""")
    ok(spento == 0, 'D: con «Suoni: Spenti» nessun suono chiede l’audio (%d)' % spento)
    # E: percorso reale Altro › Aspetto › «Suoni e voce», prove dei tre tipi di suono
    pg.evaluate("document.querySelectorAll('.aiuto').forEach(x => x.remove()); UI.altroSez = 'aspetto'; vai('altro')")
    pg.get_by_role('button', name=re.compile('^Suoni e voce: ')).click()   # 19/12: foglio «Suoni e voce» (prima «Volume e prova»)
    pg.wait_for_selector('text=Volume a zero spegne solo quel tipo')
    # nodi creati da ogni prova: [sorgenti di rumore, oscillatori] (Tocco = clic di 04-tocco.ts, fuori da questo cambio)
    pg.evaluate("""() => { const c = Tocco.contesto(); window.__n = [0, 0];
      const b = c.createBufferSource.bind(c), o = c.createOscillator.bind(c);
      c.createBufferSource = () => { __n[0]++; return b(); }; c.createOscillator = () => { __n[1]++; return o(); }; }""")
    # +1 sorgente: il clic di tocco sul pulsante «Prova»; giusta 2 tratti + 2 note, sbagliata 2 + 1; fine quiz: pagina + 4 note
    ATTESI = {'Pannelli': [2, 0], 'Quiz': [5, 3], 'Fine quiz': [2, 4]}
    for nome, attesi in ATTESI.items():
        pg.evaluate('window.__n = [0, 0]'); pg.get_by_role('button', name='Prova: ' + nome).click()
        pg.wait_for_function('([a, b]) => __n[0] >= a && __n[1] >= b', arg=attesi)   # «Quiz» suona la sbagliata dopo 420 ms
        n = pg.evaluate('window.__n')
        ok(n == attesi, 'E: «Prova» di %s crea %d sorgenti di rumore e %d note (attesi %s)' % (nome, n[0], n[1], attesi))
    stato = pg.evaluate('Tocco.contesto().state')
    ok(stato == 'running', 'E: AudioContext dell\u2019app in esecuzione (%s)' % stato)
    ctx.close()
print('errori:', [e for e in err if e.startswith('pageerror')] or 'nessuno')
print('TUTTO OK' if not err else '%d FALLITI' % len(err))
raise SystemExit(1 if err else 0)
