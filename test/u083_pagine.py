"""U-083 (R9): in Studio › Schede l'etichetta «pagine lette» contava le pagine delle schede FATTE (`Studio.numeri` →
`pagLette`): un quiz, senza aprire il libro, la faceva salire (misurato l'08/12: 0/97 → 3/97, sottostep 0 → 3 di 23).
La lettura vera resta nel visore delle fonti («Pagina letta», `LibroRec.lettureStudio`), scelta dell'utente.
Controlli (360 px, owner, rete chiusa, 0 token, orologio 08/12 07:00):
A) totale della materia (19/12: in Studio › Progressi, riga «N argomenti»; prima card dello step in Studio › Schede): «pag. schede fatte»,
   mai «lette»; su una riga.
B) sottostep: «Pagine delle schede fatte: x di y», mai «Pagine lette».
C) dopo un quiz su una prioritaria di 3 pagine e la ✓ su una di raffinamento, il conteggio è l'unione delle pagine delle
   schede fatte (oracolo calcolato nel test; la metrica non cambia, cambia il nome) e nessuna lettura è stata registrata (`lettureStudio` vuoto): il nome non deve promettere una lettura."""
import os, re, sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

NUMERI = """() => [...document.querySelectorAll('main section.card .numeri .numero')].map(n => ({
  v: n.querySelector('strong').textContent, e: n.querySelector('span').textContent, h: Math.round(n.querySelector('span').getBoundingClientRect().height) }))"""
TOTALE = """(x) => { const c = [...document.querySelectorAll('main section.card')].find(c => (c.querySelector('h2.card-titolo') || {}).textContent?.includes(nomeMateria(x.m)));
  const s = c && c.querySelector('details.st-argomenti > summary .st-arg-pag'); if (!s) return null;   // 19/12: le pagine sono la seconda riga del titolo
  const m = s.textContent.match(/(\\d+\\/\\d+) (pag\\. schede fatte)$/);
  return { t: s.textContent, v: m ? m[1] : '', e: m ? m[2] : '', h: Math.round(s.getBoundingClientRect().height),
    etichette: [...c.querySelectorAll('.numeri .numero span')].map(e => e.textContent) }; }"""
SOTTO = "() => [...document.querySelectorAll('main .tenue.piccolo')].map(e => e.textContent).filter(t => /^Pagine/.test(t))"
LETTE = re.compile(r'\blett[ei]\b', re.I)

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); errori = []
    pg.on('pageerror', lambda e: errori.append(str(e)))
    pg.clock.install(time='2026-12-08T07:00:00+01:00')
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    pg.wait_for_function("() => Studio.pkStep().length >= 1", timeout=20000)
    # un sottostep con una prioritaria e una di raffinamento non fatte, con pagine (la metrica deve contare entrambi i tipi)
    sid = pg.evaluate("""() => { for (const pk of Studio.pkStep()) for (const m of pk.materie) for (const s of m.sottostep) {
      const l = Studio.schedeDi(s).filter(x => !Studio.fatta(x.id) && Studio.pagineSet(x.pagine).size);
      const P = l.find(x => x.tipo === 'P' && Studio.pagineSet(x.pagine).size === 3), R = l.find(x => x.tipo === 'R' && [...Studio.pagineSet(x.pagine)].some(n => !Studio.pagineSet(P ? P.pagine : '').has(n)));
      if (P && R) return { id: P.id, idR: R.id, k: s.k, step: pk.id, m: m.m }; } return null; }""")
    ok(bool(sid), 'sottostep con una prioritaria (3 pagine) e una di raffinamento non fatte (%s)' % sid)
    # oracolo indipendente da Studio.numeri: unione delle pagine delle schede fatte del sottostep e dello step
    ORACOLO = """(x) => { const u = l => { const o = new Set(); l.filter(s => Studio.fatta(s.id)).forEach(s => Studio.pagineSet(s.pagine).forEach(p => o.add(p))); return o.size; };
      const pk = Studio.pkStep().find(p => p.id === x.step), sub = pk.materie.flatMap(m => m.sottostep).find(s => s.k === x.k);
      return [u(Studio.schedeDi(sub)), u(Studio.pkStep().flatMap(p => p.materie.filter(m => m.m === x.m).flatMap(m => m.sottostep.flatMap(Studio.schedeDi))))]; }"""
    def totale():
        pg.evaluate("(x) => { UI.studioSub = null; vaiStudio('schede', { step: x.step }); }", sid); pg.wait_for_selector('main details.st-argomenti')
        return pg.evaluate(TOTALE, sid)
    def sotto():
        pg.evaluate("(x) => vaiStudio('schede', { sub: x.k, step: x.step })", sid); pg.wait_for_selector('main .blocchi')
        return pg.evaluate(SOTTO)
    num = lambda s: [int(x) for x in re.findall(r'\d+', s)]

    # A) totale prima del quiz
    t0 = totale(); pag0 = {'v': (t0 or {}).get('v', ''), 'e': (t0 or {}).get('e', '')}
    ok(bool(t0), 'A: la materia ha la riga degli argomenti in Progressi (%s)' % t0)
    ok(pag0['e'] == 'pag. schede fatte', 'A: etichetta «pag. schede fatte» (%s)' % pag0['e'])
    ok(t0 and not LETTE.search(t0['t']) and not any(LETTE.search(e) for e in t0['etichette']), 'A: nessuna etichetta parla di pagine lette (%s)' % (t0 and t0['etichette']))
    ok(t0 and t0['h'] <= 24, 'A: etichetta su una riga (%s px)' % (t0 and t0['h']))
    # B) sottostep prima del quiz
    s0 = sotto()
    ok(len(s0) == 1 and re.fullmatch(r'Pagine delle schede fatte: \d+ di \d+', s0[0] or ''), 'B: «Pagine delle schede fatte: x di y» (%s)' % s0)
    ok(not any(LETTE.search(x) for x in s0) and 'Pagine lette' not in pg.inner_text('main'), 'B: nessun «Pagine lette» nel sottostep')

    # C) un quiz sulla scheda: il conteggio sale di 3, nessuna lettura registrata
    pg.evaluate("(id) => Cattura.salva(id, { pct: 80, giuste: 8, totale: 10 }, undefined, true)", sid['id'])
    pg.evaluate("(id) => Studio.segna(id, { fatta: true })", sid['idR'])   # raffinamento segnata con ✓ (stessa via della spunta)
    atteso = pg.evaluate(ORACOLO, sid)
    s1 = sotto()
    ok(s0 and s1 and num(s0[0])[0] + 3 <= atteso[0] and num(s1[0]) == [atteso[0], num(s0[0])[1]],
       'C: nel sottostep conta le pagine delle schede fatte, prioritarie e di raffinamento (%s → %s, atteso %d)' % (s0, s1, atteso[0]))
    t1 = totale()
    ok(t1 and num(t1['v'])[0] == atteso[1] and atteso[1] >= num(pag0['v'])[0] + 3 and t1['e'] == 'pag. schede fatte',
       'C: nel totale della materia lo stesso conteggio con la stessa etichetta (%s → %s, atteso %d)' % (pag0['v'], t1, atteso[1]))
    ok(pg.evaluate("() => Stato.tutti('libro').every(l => !Object.keys(l.lettureStudio || {}).length)"), 'C: nessuna lettura registrata dal quiz')
    if '--foto' in sys.argv: pg.screenshot(path=os.environ.get('FOTO', 'u083') + '-schede.png')

    ok(pg.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'niente scorrimento orizzontale a 360 px')
    ok(not errori, 'nessun errore di pagina (%s)' % errori[:2])
    ctx.close(); b.close()

srv.shutdown()
if err:
    print('\nFALLITI %d' % len(err)); sys.exit(1)
print('\nTUTTO OK')
