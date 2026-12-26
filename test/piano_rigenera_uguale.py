"""25/12/2026 (peso di app.js): il calcolo dei piani dalle schede (gen-…) è uscito da app.js, nel chunk piano-schede.js. Non deve cambiare nemmeno una voce.
test/piano_rigenera_dati.json contiene piani creati e rigenerati dal modulo con la versione di prima (ad283d53): corsi, punteggi e ripassi inventati,
Biologia e Anatomia in italiano, Law e Statistics in inglese. Qui gli stessi dati, lo stesso giorno, gli stessi tocchi:
- il piano rigenerato è identico, campo per campo: giorni passati, opzioni, argomenti incollati, simulazioni, riserve, secondo giro, metodi, nota;
- lo è anche senza rete, col chunk preso dalla memoria del service worker;
- le opzioni della prova fanno davvero comparire ogni tipo di voce (se no «identico» non proverebbe niente).
Uso: python3 test/piano_rigenera_uguale.py   (per rifare i dati con un'altra versione: IMC_TEST_DIST=<dist> python3 test/piano_rigenera_uguale.py --crea)"""
import json, os, sys
from playwright.sync_api import sync_playwright
from comune import servi, attendi_async, chiudi_rete, ruolo_url, MASCOTTE_SPENTA

QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, 'piano_rigenera_dati.json'); CREA = '--crea' in sys.argv; err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
CORSI = {'it': [('BIO', 'Biologia', ['Membrane', 'Mitosi', 'Enzimi', 'Trascrizione']), ('ANA', 'Anatomia', ['Cuore', 'Polmone', 'Rene'])],
         'en': [('LAW', 'Law', ['Offer and acceptance', 'Consideration', 'Remedies', 'Misrepresentation']), ('STA', 'Statistics', ['Sampling', 'Confidence intervals', 'Regression'])]}
TESTI = {'it': ['Il Rinascimento', 'La Riforma'], 'en': ['Tort: duty of care', 'Bayes theorem']}
PREPARA = """([l, corsi]) => { salvaPacchetto({ tipo: 'step', id: 'corso-' + l, step: 1901, titolo: 'Corso ' + l, aggiornato: '2026-12-01', proprio: true, risorse: { libri: {}, quiz: {} },
    materie: corsi.map(([m, nome, arg]) => ({ m, nome, libro: '', sottostep: arg.map((titolo, i) => ({ k: m + (i + 1), n: String(i + 1), titolo, posizione: '', microstep: [{ n: '1.1', schede: [1, 2].map(j => ({ id: m + (i + 1) + '-1-' + j, tipo: 'P', titolo: titolo + ' ' + j, pag: String(j) })) }] })) })) });
  corsi.forEach(([m], c) => { [30, 95, 55].forEach((punteggio, i) => { if (c && i > 1) return; Studio.segna(m + (i + 1) + '-1-1', { fatta: true, punteggio, daRifare: punteggio < 50 }); });
    Stato.salva({ id: 'mem-sub-' + m + '1', type: 'memoria', updatedAt: 0, er: 'sub:' + m + '1', d: 6, s: 3, due: '2026-12-18', ultimo: '2026-12-12', n: 2, lapsi: 1 }, true); });
  Stato.salva({ id: 'mazzo-' + l, type: 'mazzo', nome: 'Ripasso', sub: corsi[0][0] + '1', updatedAt: 0 }, true); Stato.salva({ id: 'carta-' + l, type: 'carta', mazzo: 'mazzo-' + l, f: 'A', r: 'B', tipo: 'base', updatedAt: 0 }, true);
  Stato.salva({ id: 'esame-' + l, type: 'esame', updatedAt: 0, nome: corsi[0][1], data: '2027-01-22', materie: [corsi[0][0]] }, true); }"""
SETTE = [0, 1, 2, 3, 4, 5, 6]
def opzioni(l):
    a, b = [[m + str(i + 1) for i in range(len(x))] for m, _, x in CORSI[l]]; T = TESTI[l]
    base = {'inizio': '2026-12-16', 'argomenti': a + b, 'deboliPrima': True, 'giorniSett': SETTE, 'riservaOgni': 7, 'simulazioni': 2, 'finale': 7, 'riposo': True, 'secondoGiro': True}
    return [{**base, 'titolo': l + ' 1', 'esame': '2027-01-22', 'modo': 'teoria', 'ore': 6, 'minArg': 120},
            {**base, 'titolo': l + ' 2', 'esame': '2027-01-16', 'modo': 'raffinamento', 'ore': 5, 'minArg': 100, 'simulazioni': 3, 'finale': 3},
            {**base, 'titolo': l + ' 3', 'esame': '2027-01-20', 'modo': 'teoria', 'argomenti': ['TXT-1', a[0], 'TXT-2', b[1]], 'testi': {'TXT-1': T[0], 'TXT-2': T[1]}, 'deboliPrima': False, 'giorniSett': [1, 3, 5], 'ore': 7.5, 'minArg': 130, 'riservaOgni': 5, 'simulazioni': 4, 'finale': 0, 'riposo': False, 'secondoGiro': False},
            {**base, 'titolo': l + ' 4', 'esame': '2026-12-31', 'modo': 'teoria', 'ore': 1.5, 'minArg': 45, 'simulazioni': 1, 'riservaOgni': 0, 'finale': 3}]
PIANI = "() => Object.fromEntries(Studio.pkPiani().filter(p => /^gen-/.test(p.id)).map(p => [p.id, JSON.parse(JSON.stringify(p))]))"

with sync_playwright() as p:
    b = p.chromium.launch(); dati = {} if CREA else json.load(open(DATI, encoding='utf-8'))
    def apri(url, giorno, sw='block'):
        c = b.new_context(viewport={'width': 360, 'height': 780}, service_workers=sw, locale='it-IT', timezone_id='Europe/Rome'); c.add_init_script(MASCOTTE_SPENTA)
        if sw == 'block': chiudi_rete(c, forza=True)
        pg = c.new_page(); pg.set_default_timeout(15000); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
        if sw == 'block': pg.clock.set_fixed_time(giorno + 'T09:00:00+01:00')
        pg.goto(ruolo_url(url + 'index.html', 'ospite')); pg.wait_for_selector('.tabbar'); return pg
    def modulo(pg, avvio):
        pg.evaluate(avvio[0], avvio[1]); pg.wait_for_selector('dialog[open] .pai-schede'); pg.click('.foglio-testa .forte'); pg.wait_for_selector('dialog[open] .pai-schede', state='detached')
        pg.wait_for_selector('.dialogo'); pg.keyboard.press('Escape'); pg.wait_for_selector('.dialogo', state='detached')   # «Nascondere …?»: gli altri piani coprono gli stessi giorni
    def rigenera(pg, ids):
        for i in ids: modulo(pg, ("id => { vociPiano(Studio.pkPiani().find(p => p.id === id)).find(v => v && /Rigenera/.test(v.testo)).azione(); }", i))
        return pg.evaluate(PIANI)
    for l in ('it', 'en'):
        srv, URL = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(QUI, '..', 'dist'))
        if CREA:
            pg = apri(URL, '2026-12-15'); pg.evaluate(PREPARA, [l, CORSI[l]])
            pg.evaluate("() => ['', 'raffinamento'].forEach((modo, i) => Stato.salva({ id: 'pk-testimone' + i, type: 'pacchetto', updatedAt: 0, contenuto: { formato: 'pacchetto-studio', tipo: 'piano', id: 'testimone' + i, modo, titolo: 'Testimone ' + i, aggiornato: '2026-12-15', giorniTeoria: 0, giorni: [{ data: '2026-12-17', n: 1, voci: [] }, { data: '2026-12-29', n: 2, voci: [] }] } }, true))")
            for o in opzioni(l): modulo(pg, ("o => PianiAI.apri(false, { base: o })", o))
            rec = pg.evaluate("() => [...Stato.rec.values()].filter(r => ['pacchetto', 'memoria', 'mazzo', 'carta', 'esame', 'progresso', 'materia'].includes(r.type) || /-1-[12]$/.test(r.id))")
            pg = apri(URL, '2026-12-19'); pg.evaluate("l => l.forEach(r => Stato.salva(r, true))", rec); ids = sorted(pg.evaluate(PIANI)); dati[l] = {'record': rec, 'attesi': rigenera(pg, ids)}; srv.shutdown(); continue
        d = dati[l]; ids = sorted(d['attesi']); pg = apri(URL, '2026-12-19'); pg.evaluate("l => l.forEach(r => Stato.salva(r, true))", d['record']); prima = pg.evaluate(PIANI)
        ok(len(ids) == 4 and sorted(prima) == ids, '%s: quattro piani creati con la versione di prima' % l)
        ok(pg.evaluate("() => typeof GeneraPiano") == 'undefined', '%s: all’avvio il calcolo non è caricato' % l)
        def confronta(r, come):
            for i in ids:
                a, z = d['attesi'][i], r.get(i) or {}; male = [k for k in sorted(set(a) | set(z)) if a.get(k) != z.get(k)]
                ok(not male, '%s, «%s» rigenerato%s: identico (%d giorni, %d voci)%s' % (l, a['titolo'], come, len(a['giorni']), sum(len(g['voci']) for g in a['giorni']), ' diversi: %s' % male if male else ''))
        r = rigenera(pg, ids); confronta(r, '')
        voci = [v for i in ids for g in r[i]['giorni'] for v in g['voci']]; tipi = {v['k'].split('-')[0] for v in voci}
        ok({'SIM', 'REV', 'RISERVA', 'FINALE', 'RIPOSO', 'G2', 'TXT'} <= tipi and any(v.get('metodi') for v in voci) and any(g['data'] < '2026-12-19' for i in ids for g in r[i]['giorni']), '%s: nella prova c’è ogni tipo di voce, più metodi e giorni passati (%s)' % (l, sorted(tipi)))
        # senza rete: su http l'app non registra il worker, lo fa la prova; poi il server si spegne davvero
        pg = apri(URL, '', 'allow'); pg.evaluate("() => navigator.serviceWorker.register('sw.js').then(() => navigator.serviceWorker.ready).then(() => 1)")
        attendi_async(pg, "async () => (await navigator.serviceWorker.getRegistration())?.active?.state === 'activated'"); srv.shutdown(); srv.server_close()
        pg.clock.set_fixed_time('2026-12-19T09:00:00+01:00'); pg.reload(); pg.wait_for_selector('.tabbar'); ok(pg.evaluate("() => !!navigator.serviceWorker.controller") and pg.evaluate("() => fetch('https://esempio.invalid').then(() => 1, () => 0)") == 0, '%s: server spento, l’app si apre dalla memoria del worker' % l)
        pg.evaluate("l => l.forEach(r => Stato.salva(r, true))", d['record']); confronta(rigenera(pg, ids), ' senza rete')
    b.close()
if CREA: json.dump(dati, open(DATI, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'), sort_keys=True); print('dati scritti, %d byte' % os.path.getsize(DATI))
print('\nTUTTO OK' if not err else '\nFALLITI: %d' % len(err)); raise SystemExit(1 if err else 0)
