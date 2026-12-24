"""24/12/2026 (N29): le flashcard di un argomento finito scadono oltre l'esame. Dopo «Ricalcola» l'argomento restava senza nessun ripasso; ora ne ha almeno uno prima dell'esame. Dati inventati, servizi spenti.
Uso: python3 test/piano_carte_lontane.py"""
import os
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url
from comune_ricalcola import CREA

QUI = os.path.dirname(os.path.abspath(__file__))
srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(QUI, '..', 'dist')); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
PROVA = """async due => { const P = () => Studio.pkPiani().find(p => p.id === 'ai-r1');
  for (const v of P().giorni.flatMap(g => g.voci)) if (v.uid === 'U1' && !v.isRipassoFSRS) Studio.segna('step-' + v.k, { fatta: true, data: '2026-12-23' });
  if (due) { const mz = creaMazzoPiano('ai-r1', 'U1', 'U1'); Stato.salva({ id: 'ca-1', type: 'carta', updatedAt: 0, mazzo: mz, f: 'f', r: 'r', tipo: 'base' });
    Stato.salva({ id: 'mem-cr-ca-1', type: 'memoria', updatedAt: 0, er: 'carta:ca-1', d: 5, s: 80, due, ultimo: '2026-12-23', n: 2, lapsi: 0, log: [] }); }
  await AdattaPiano.ricalcola(P()); return P().giorni.flatMap(g => g.voci.filter(v => v.uid === 'U1' && v.isRipassoFSRS && !Studio.stepFatto(v.k, P())).map(() => g.data)); }"""
with sync_playwright() as pw:
    br = pw.chromium.launch()
    for cod, nome in (('BIO', 'Biologia'), ('HIS', 'Modern History')):
        for liv, ore, pers in ((1, 2, 0), (2, 4, 0), (3, 6, 0), (2, 4, 1), (3, 10, 1)):
            r = {}; tit = '%s, %s' % (nome, 'Personalizzata %d h' % ore if pers else 'livello %d' % liv)
            for due in (None, '2027-01-05', '2027-01-10', '2027-01-11', '2027-01-12', '2027-03-01'):
                ctx = br.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce'); chiudi_rete(ctx, forza=True); pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror ' + str(e)))
                pg.clock.install(time='2026-12-14T09:00:00+01:00'); pg.goto(ruolo_url(BASE + 'index.html', 'ospite')); pg.wait_for_selector('.tabbar')
                pg.evaluate(CREA, [cod, nome, 16, 28, {'dataTarget': '2027-01-11', 'gradino': 1, 'maxOreGiorno': ore, 'livelloIntensita': liv, **({'personalizzata': True} if pers else {})}, 'ai-r1']); pg.clock.set_fixed_time('2026-12-23T09:00:00+01:00')
                r[due] = pg.evaluate(PROVA, due); ctx.close()
            ok(all(r.values()) and all(d < '2027-01-11' for l in r.values() for d in l), '%s: ripassi prima dell’esame con ogni scadenza %s' % (tit, [len(l) for l in r.values()]))
            ok(all(r[d] and r[d][0] >= '2027-01-05' for d in ('2027-01-11', '2027-01-12', '2027-03-01')), '%s: carte oltre l’esame, il ripasso cade nell’ultima settimana' % tit)
    br.close()
srv.shutdown()
print('ERRORI: ' + '; '.join(err) if err else '\nTUTTO OK'); raise SystemExit(bool(err))
