"""P8, lapidi magre (21/12/2026, proposta 8 approvata da B): una lapide eliminata da oltre 30 giorni tiene solo
id, tipo, data (+1 ms), deleted e acc; il record intero va prima nel cestino locale (CopieLocali, tipo «cestino», tetto
4 MB di testo, escono per primi i più vecchi). Esclusi i libri (Cestino della Biblioteca) e i tipi di servizio.
Percorso provato a 360 px: lapidi vecchie → Stato.snellisci → ricarica → Altro › Dati e backup › Copie automatiche →
riga del cestino → «Solo mancanti o eliminati» → gli elementi tornano. Esempi di più tipi (evento, appunto, carta, quiz)."""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

G = 86400000
TESTO = 'Paragrafo di prova con abbastanza parole da pesare come un appunto vero. ' * 40
PREPARA = """([g, testo]) => { const ora = Date.now(), v = ora - 40 * g, r = ora - 10 * g;
  const l = [
    { id: 'p8-ev', type: 'evento', updatedAt: v, deleted: true, titolo: 'Lezione eliminata', inizio: '2026-10-01T09:00', fine: '2026-10-01T10:00', note: testo },
    { id: 'p8-ap', type: 'appunto', updatedAt: v, deleted: true, titolo: 'Appunto eliminato', testo, acc: 'utente@example.com' },
    { id: 'p8-ca', type: 'carta', updatedAt: v, deleted: true, f: 'Fronte', r: testo },
    { id: 'p8-qz', type: 'quiz', updatedAt: v, deleted: true, titolo: 'Quiz eliminato', domande: [{ q: testo, o: ['a', 'b'] }] },
    { id: 'p8-li', type: 'libro', updatedAt: v, deleted: true, nome: 'Libro nel Cestino', materia: 'x', pdf: [], fonte: 'auto', mappa: null },
    { id: 'p8-re', type: 'appunto', updatedAt: r, deleted: true, titolo: 'Eliminato da poco', testo },
    { id: 'p8-vi', type: 'appunto', updatedAt: v, titolo: 'Vivo e vecchio', testo } ];
  Stato.unisci(l); return l.map(x => x.updatedAt); }"""
MISURA = "() => JSON.stringify({ formato: 'il-mio-calendario', versione: 1, records: Stato.esportaTutto() }).length"

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    date = pg.evaluate(PREPARA, [G, TESTO])
    pg.evaluate("() => new Promise(r => setTimeout(r, 300))")
    prima = pg.evaluate(MISURA)
    n = pg.evaluate("Stato.snellisci()")
    dopo = pg.evaluate(MISURA)
    ok(n == 4, 'snelliti 4 su 7: evento, appunto, carta, quiz (%d)' % n)
    print('       byte del file dati (stessa forma di dati.json): %d → %d (−%d, −%.1f %%)' % (prima, dopo, prima - dopo, 100 * (prima - dopo) / prima))
    ok(dopo < prima - 4 * 2000, 'dati.json più leggero di almeno 8 kB')
    m = pg.evaluate("() => ['p8-ev', 'p8-ap', 'p8-ca', 'p8-qz'].map(id => Stato.rec.get(id))")
    ok(all(sorted(x.keys()) == (['acc', 'deleted', 'id', 'type', 'updatedAt'] if x['id'] == 'p8-ap' else ['deleted', 'id', 'type', 'updatedAt']) for x in m),
       'le magre tengono solo id, tipo, data, deleted (e acc se c\'era): %s' % [sorted(x.keys()) for x in m])
    ok(all(x['updatedAt'] == date[0] + 1 and x['deleted'] is True for x in m), 'data + 1 ms, così la magra vince nella sincronizzazione')
    ok(m[1].get('acc') == 'utente@example.com', 'acc tenuto (filtro dell\'account)')
    ok(pg.evaluate("() => Stato.rec.get('p8-li').nome") == 'Libro nel Cestino', 'il libro eliminato resta intero (lo ripristina il Cestino della Biblioteca)')
    ok(pg.evaluate("() => Stato.rec.get('p8-re').testo.length") > 1000, 'la lapide di 10 giorni resta intera')
    ok(pg.evaluate("() => !Stato.rec.get('p8-vi').deleted && Stato.rec.get('p8-vi').testo.length > 1000"), 'il record vivo e vecchio non si tocca')
    ok(pg.evaluate("Stato.snellisci()") == 0, 'seconda passata: niente da fare (idempotente)')
    # cestino: i record interi, in una sola copia
    c = pg.evaluate("CopieLocali.elenco().then(l => l.filter(c => c.tipo === 'cestino'))")
    ok(len(c) == 1 and c[0]['n'] == 4, 'una copia «cestino» con 4 record (%s)' % c)
    ok(pg.evaluate("CopieLocali.leggi('cestino').then(l => l.find(r => r.id === 'p8-ev').note.length)") > 1000, 'il cestino ha il record intero (le note dell\'evento)')
    # pareggio: la lapide intera di un dispositivo che non ha snellito non torna
    pg.evaluate("t => Stato.unisci([{ id: 'p8-ap', type: 'appunto', updatedAt: t, deleted: true, titolo: 'Appunto eliminato', testo: 'x'.repeat(500) }])", date[1])
    ok(pg.evaluate("() => !('testo' in Stato.rec.get('p8-ap'))"), 'unione con la lapide intera di un altro dispositivo: resta la magra')
    # ricarica: l'evento magro (senza date) è una lapide, non un record opaco
    pg.reload(); pg.wait_for_selector('.tabbar')
    ok(pg.evaluate("() => { const r = Stato.rec.get('p8-ev'); return !!r && r.deleted === true && !('inizio' in r); }"), 'dopo la ricarica l\'evento magro è una lapide in Stato')
    ok(pg.evaluate("() => Stato.esportaTutto().length === Stato.esporta().length"), 'nessun record opaco dopo la ricarica')
    ok(pg.evaluate("() => !Stato.tutti('evento').some(e => e.id === 'p8-ev')"), 'l\'evento magro non compare nelle viste')
    # tetto: 4 MB di testo, escono per primi i più vecchi, mai quelli appena arrivati
    t = pg.evaluate("""async g => { const big = (id, t) => ({ id, type: 'appunto', updatedAt: t, deleted: true, testo: 'y'.repeat(1500000) });
      const ora = Date.now(); await CopieLocali.cestino([big('p8-t1', ora - 90 * g), big('p8-t2', ora - 80 * g)]);
      await CopieLocali.cestino([big('p8-t3', ora - 200 * g)]);
      const l = await CopieLocali.leggi('cestino'); return l.map(r => r.id); }""", G)
    ok('p8-t3' in t and 'p8-t1' not in t and 'p8-t2' in t, 'oltre 4 MB esce il più vecchio già nel cestino; l\'arrivato resta anche se più vecchio (%s)' % t)
    # ripristino dall'interfaccia: riparto dal cestino dei 4 record
    pg.evaluate("""async () => { const d = await new Promise(r => { const q = indexedDB.open('imc-copie'); q.onsuccess = () => r(q.result); });
      await new Promise(r => { const t = d.transaction('copie', 'readwrite'); t.objectStore('copie').delete('cestino'); t.oncomplete = r; }); }""")
    pg.evaluate("""() => CopieLocali.cestino(['p8-ev', 'p8-ap', 'p8-ca', 'p8-qz'].map(id => ({ ...Stato.rec.get(id), testo: 'ripreso dal cestino', titolo: 'Dal cestino ' + id,
      inizio: '2026-10-01T09:00', fine: '2026-10-01T10:00', f: 'F', r: 'R', updatedAt: Stato.rec.get(id).updatedAt - 1 })))""")
    pg.evaluate("() => { UI.altroSez = 'dati'; vai('altro'); }")
    pg.get_by_role('button', name='Copie automatiche').click()
    pg.wait_for_selector('.riga-copia')
    riga = pg.locator('.riga-copia').filter(has_text='eliminati da oltre 30 giorni')
    ok(riga.count() == 1, 'la riga del cestino dice «eliminati da oltre 30 giorni»')
    ok('4 elementi' in (riga.inner_text() if riga.count() else ''), 'e quanti sono (4 elementi)')
    pg.wait_for_function("() => !document.getAnimations().some(a => a.playState === 'running')")
    largo = pg.evaluate("() => document.documentElement.scrollWidth - innerWidth")
    tagliati = pg.evaluate("() => [...document.querySelectorAll('.riga-copia span, .riga-copia button')].filter(x => x.scrollWidth > x.clientWidth + 1 || x.getBoundingClientRect().right > innerWidth).map(x => x.textContent)")
    ok(largo <= 1 and not tagliati, '360 px: niente scorrimento (+%d px) né testo tagliato (%s)' % (largo, tagliati))
    pg.screenshot(path='test/artifacts/p8-cestino-360.png')
    riga.get_by_role('button', name='Ripristina…').click()
    pg.get_by_role('button', name='Solo mancanti o eliminati').click()
    pg.wait_for_function("() => { const r = Stato.rec.get('p8-ap'); return r && !r.deleted; }", timeout=5000)
    tornati = pg.evaluate("() => ['p8-ev', 'p8-ap', 'p8-ca', 'p8-qz'].filter(id => { const r = Stato.rec.get(id); return r && !r.deleted; }).length")
    ok(tornati == 4, 'ripristinati dal cestino i 4 elementi (%d)' % tornati)
    ok(pg.evaluate("() => Stato.tutti('evento').some(e => e.id === 'p8-ev')"), 'l\'evento ripreso è di nuovo nel calendario')
    ok(not pagina_err, 'nessun errore in pagina (%s)' % pagina_err[:2])
    ctx.close(); b.close()

srv.shutdown()
if err:
    print('\nFALLITI %d' % len(err)); sys.exit(1)
print('\nTUTTO OK')
