"""23/12/2026, caccia agli errori, zona calcoli (diario/progetti/caccia-errori-22-12.md). Dati inventati, nessuna AI, nessuna rete.
- B-1 una voce del piano finita prima del suo giorno resta finita dopo più «Ricalcola» (prima spariva e tornava da fare).
- B-2 eliminato un corso, i suoi argomenti non occupano i posti dei ripassi del giorno e non contano in «a rischio».
- B-3 una fascia di studio che comincia nel calo di dopo pranzo non dà un piano vuoto; se sta tutta nel calo si studia lì.
Uso: python3 test/riparo_calcoli.py"""
import os, re
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url

QUI = os.path.dirname(os.path.abspath(__file__))
srv, base = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(QUI, '..', 'dist'))
CREA = re.search(r'CREA = """(.*?)"""', open(os.path.join(QUI, 'ricalcola_minuti.py'), encoding='utf-8').read(), re.S).group(1)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

STATO = """() => { const l = P().giorni.flatMap(g => g.voci.filter(v => !v.speciale && !v.isRipassoFSRS).map(v => [g.data, v])), n = x => x[1].k.split('~').pop().replace(/\\.r\\d+$/, '');
  return { finiti: l.filter(x => Studio.stepFatto(x[1].k, P())).map(x => n(x) + ' ' + x[0].slice(5)).sort(), aperti: l.filter(x => !Studio.stepFatto(x[1].k, P())).map(n) }; }"""
CORSI = """async () => { await Studio.pronto();
  const corso = (id, m, st) => ({ tipo: 'step', id, step: st, titolo: 'Corso ' + id, proprio: true, aggiornato: '2026-12-01', risorse: { libri: {}, quiz: {} }, materie: [{ m, nome: m, sottostep: [1, 2, 3].map(i => ({ k: m + i + '.1', n: i + '.1', titolo: 'Arg ' + m + i,
    microstep: [{ n: i + '.1.1', titolo: 'x', schede: [{ id: m + '-' + i + '.1.1-1', k: 1, n: 1, titolo: 'Scheda ' + m + i, tipo: 'P', pagine: i + '' }] }] })) }] });
  Stato.salva({ id: 'pk-va', type: 'pacchetto', updatedAt: 0, contenuto: corso('va', 'AAA', 1000) }); Stato.salva({ id: 'pk-vb', type: 'pacchetto', updatedAt: 0, contenuto: corso('vb', 'BBB', 1001) });
  for (const [m, u] of [['AAA', '2026-11-01'], ['BBB', '2026-12-01']]) for (const i of [1, 2, 3]) { const k = m + i + '.1';
    Stato.salva({ id: 'mem-sub-' + k, type: 'memoria', updatedAt: 0, er: 'sub:' + k, d: 5, s: 3, due: '2026-12-10', ultimo: u, n: 2, lapsi: 0, log: [[u, 3]] }); } }"""
RIP = """() => { const g = Ripassi.delGiorno(), a = m => (Ripassi.ricordoMateria(m) || { aRischio: 0 }).aRischio; return { oggi: g.oggi.map(x => x.k), coda: g.coda.length, proposti: CodaRipasso.per('step').map(e => e.k), rischio: [a('AAA'), a('BBB')] }; }"""
PIANO = """async ([da, a, ore]) => { await Studio.pronto(); await PianiAI.adatta(() => undefined);
  const U = [237, 168, 158].map((m, j) => ({ uid: 'U' + (j + 1), titolo: 'Unità ' + (j + 1), prereq: [], densita: 3, minutiBase: m, concettiChiave: [], fileId: 'pdfX', nomeFile: 'x.pdf', pagine: [j * 5 + 1, j * 5 + 5] }));
  const v = { materiaCodice: 'ECO', archetipo: 'umanistico', sorgentiDriveIds: [], dataTarget: ymd(piuGiorni(oggi(), 39)), livelloPartenza: 'da_zero', livelloObiettivo: 3, maxOreGiorno: ore, livelloIntensita: 2,
    finestreSettimanali: [0, 1, 2, 3, 4, 5, 6].map(g => ({ giornoSettimana: g, oraInizio: da, oraFine: a })) };
  const p = (await Pianificatore.creaPiano(v, PianiAI.dipendenze({ usaAI: false, unita: U, pid: 'ai-z', titolo: 'P' }))).piano; if (!p) return null;
  const l = p.giorni.flatMap(g => g.voci), s = l.filter(w => w.uid && !w.isRipassoFSRS);
  return { stato: p.statoFattibilita, unita: new Set(s.map(w => w.uid)).size, nelCalo: s.filter(w => w.ora >= '13:00' && w.ora < '15:00').length, leggere: l.filter(w => w.k.includes('~DIP~')).length }; }"""

with sync_playwright() as pw:
    br = pw.chromium.launch()
    def pagina(ora):
        ctx = br.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); pg = ctx.new_page()
        pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); pg.clock.install(time=ora); pg.goto(ruolo_url(base + 'index.html', 'owner')); pg.wait_for_selector('.tabbar'); return ctx, pg
    ctx, pg = pagina('2026-12-14T08:00:00+01:00'); pg.evaluate(CREA, ['FIS', 'Potenziale di membrana'])
    pg.evaluate("l => P().giorni.flatMap(g => g.voci).filter(v => l.includes(v.k.split('~').pop())).forEach(v => Studio.segnaStepAMano(v.k, P(), true))", ['L1-1', 'L1-2', 'L2', 'L3'])
    a = pg.evaluate(STATO); pg.evaluate("ric"); b = pg.evaluate(STATO); pg.evaluate("ric"); c = pg.evaluate(STATO)
    ok(a['finiti'][-1] == 'L3 12-16' and b['finiti'] == c['finiti'] == ['L1-1 12-14', 'L1-2 12-14', 'L2 12-14', 'L3 12-14'], 'B-1 L3 era per il 16, finita il 14: dopo uno e due «Ricalcola» è finita, il 14 (%s)' % c['finiti'])
    ok(b['aperti'] == c['aperti'] == ['L4'], 'B-1 da fare resta solo L4 (%s, %s)' % (b['aperti'], c['aperti']))
    for da, aa, ore in (('13:00', '17:00', 1), ('13:00', '17:00', 2), ('14:00', '18:00', 1), ('13:00', '15:00', 1.5)):
        r = pg.evaluate(PIANO, [da, aa, ore]); ok(bool(r) and r['unita'] == 3 and r['stato'] != 'critico', 'B-3 %s–%s, %s h al giorno: tutte e 3 le unità nel piano (%s)' % (da, aa, ore, r))
        if aa == '17:00': ok(bool(r) and r['nelCalo'] == 0, 'B-3 niente studio nel calo quando dopo c’è posto')
    r = pg.evaluate(PIANO, ['13:00', '18:00', 3]); ok(bool(r) and r['leggere'] > 0 and r['nelCalo'] == 0, 'B-3 dalle 13 con 3 h le flashcard leggere nel calo restano (%s)' % r)
    ctx.close()
    ctx, pg = pagina('2026-12-22T10:00:00+01:00'); pg.evaluate(CORSI); a = pg.evaluate(RIP)
    ok(a['oggi'] == ['AAA1.1', 'AAA2.1', 'AAA3.1'] and a['rischio'] == [3, 3], 'B-2 prima: i 3 posti del giorno ai più dimenticati (%s)' % a)
    pg.evaluate("() => eliminaCorso(Studio.pkStep().find(x => x.id === 'va'))"); pg.locator('button', has_text='Elimina il corso').last.click()
    pg.wait_for_function("() => !Studio.pkStep().some(x => x.id === 'va')"); b = pg.evaluate(RIP)
    ok(b['oggi'] == b['proposti'] == ['BBB1.1', 'BBB2.1', 'BBB3.1'] and b['coda'] == 0, 'B-2 eliminato il corso, i posti vanno agli argomenti che ci sono (%s)' % b)
    ok(b['rischio'] == [0, 3], 'B-2 «a rischio» in Progressi non conta gli argomenti eliminati (%s)' % b['rischio'])
    pg.locator('#avvisi button', has_text='Annulla').click(); pg.wait_for_function("() => Studio.pkStep().some(x => x.id === 'va')"); c = pg.evaluate(RIP)
    ok(c['oggi'] == a['oggi'] and c['rischio'] == a['rischio'], 'B-2 con «Annulla» tornano con il loro ricordo (%s)' % c)
    ctx.close(); br.close()
print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
