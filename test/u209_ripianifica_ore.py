"""U-209: Ripianifica dei piani AI non supera più le ore massime del giorno (collaudo a corpus, regola R3: 28 piani su 30).

Prima: (1) lo step in ritardo entrava nel primo buffer libero senza guardarne i minuti (60′ in un buffer da 20′);
(2) senza buffer i giorni si contavano a step contro `capienza` (voci del giorno più pieno + 1), non a minuti: 90 + 60 = 150′ su 120.
Piano sintetico «ai_neuro», 2 h al giorno, oggi 10/12, orologio fisso:
  08/12: 3 step da 60′ non fatti (in ritardo)
  11–13/12: step da 90′ + buffer da 20′ (troppo piccolo)      14/12: step da 60′ + buffer da 60′ (ci sta uno step)
  15/12: step da 90′, nessun buffer      16–17/12: liberi      18/12: chiusura
Atteso: il primo ritardo nel buffer del 14/12, gli altri due nei giorni liberi; dopo «applica» nessun giorno oltre 120′.
"""
import os, sys
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url
RADICE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')
srv, BASE = servi(RADICE)
err = []
def ok(c, m, dato=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → %s' % (dato,)))
    if not c: err.append(m)

PIANO = """() => {
  const st = (k, min) => ({ k: 'U209~' + k, t: 'Step ' + k, min, ora: '09:00', livelloCognitivo: 1 }), bf = (d, min) => ({ k: 'U209~BUF~' + d, t: '🧩 Buffer', min, isBuffer: true, speciale: true, ora: '11:00' });
  const g = (data, voci) => ({ data, voci });
  const p = { formato: 'pacchetto-studio', tipo: 'piano', id: 'gen-u209', titolo: 'Piano U-209', aggiornato: '2026-12-01T00:00:00Z', origine: 'ai_neuro', proprio: true, capienza: 3,
    vincoliAI: { dataTarget: '2026-12-22', maxOreGiorno: 2 },
    giorni: [g('2026-12-08', [st('r1', 60), st('r2', 60), st('r3', 60)]),
      g('2026-12-11', [st('a', 90), bf('11', 20)]), g('2026-12-12', [st('b', 90), bf('12', 20)]), g('2026-12-13', [st('c', 90), bf('13', 20)]),
      g('2026-12-14', [st('d', 60), bf('14', 60)]), g('2026-12-15', [st('e', 90)]),
      g('2026-12-18', [{ k: 'CHIUSURA-u209', t: 'Chiusura della teoria', speciale: true }])] };
  Studio.importa(p, false, true); return Studio.pkPiani().some(x => x.id === 'gen-u209');
}"""
PROPONI = "(modo) => Ripianifica.proponi(modo, ymd(new Date()), Studio.pkPiani().find(x => x.id === 'gen-u209')).map(x => [x.k.split('~')[1], x.a, x.buffer ? 'buf' : ''])"
APPLICA = """(modo) => { const p = Studio.pkPiani().find(x => x.id === 'gen-u209'), annulla = Ripianifica.applica(Ripianifica.proponi(modo, ymd(new Date()), p), p);
  const q = Studio.pkPiani().find(x => x.id === 'gen-u209'), tot = {};
  for (const g of q.giorni) for (const v of g.voci) if (!v.speciale && v.min) { const d = Studio.dataVoce(v, g, q.id); if (d > '2026-12-10') tot[d] = (tot[d] || 0) + v.min; }
  annulla(); return tot; }"""

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_context(bypass_csp=True, locale='it-IT', timezone_id='Europe/Rome').new_page()
    pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.clock.install(time='2026-12-10T09:00:00+01:00')
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    ok(pg.evaluate(PIANO), 'piano AI sintetico importato')
    ok(pg.evaluate("Ripianifica.inRitardo(ymd(new Date()), Studio.pkPiani().find(x => x.id === 'gen-u209')).length") == 3, '3 step in ritardo')
    for modo in ('presto', 'leggeri'):
        pr = pg.evaluate(PROPONI, modo)
        ok(['r1', '2026-12-14', 'buf'] in pr, '%s: il ritardo da 60′ va nel buffer da 60′ del 14/12' % modo, pr)
        ok(not any(x[2] and x[1] in ('2026-12-11', '2026-12-12', '2026-12-13') for x in pr), '%s: nessuno step nei buffer da 20′' % modo, pr)
        ok(all(x[1] in ('2026-12-14', '2026-12-16', '2026-12-17') for x in pr), '%s: nessuno nei giorni già a 90′ (sarebbero 150′ su 120)' % modo, pr)
        tot = pg.evaluate(APPLICA, modo)
        ok(all(m <= 120 for m in tot.values()), '%s: dopo «applica» nessun giorno oltre 120′' % modo, tot)
    ok(pg.evaluate("Ripianifica.fattibile(ymd(new Date()), Studio.pkPiani().find(x => x.id === 'gen-u209'))"), '«Ripianifica» proposta: c\'è posto')
    # il foglio vero, a 360 px: le date proposte sono quelle del calcolo
    pg.set_viewport_size({'width': 360, 'height': 780})
    pg.evaluate("apriRipianifica(Studio.pkPiani().find(x => x.id === 'gen-u209'))"); pg.wait_for_selector('.foglio')
    t = pg.inner_text('.foglio')
    pg.wait_for_function("() => (document.getAnimations().every(a => a.playState !== 'running'))")
    ok('nessun posto' not in t and ('16/12' in t or '17/12' in t), 'foglio «Ripianifica i ritardi»: date entro le ore massime', t[:300])
    pg.screenshot(path=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'artifacts', 'u209_ripianifica.png'))
    b.close()
srv.shutdown()
print('\nTUTTO OK' if not err else '\nFALLITI: %d\n%s' % (len(err), '\n'.join(err)))
sys.exit(1 if err else 0)
