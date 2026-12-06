"""Ondata 0 (spedizione 05/12): perdite di dati piccole ma frequenti.
U-003 la cache dei PDF (10 file) cancellava i PDF scelti dal dispositivo, che sono l'unica copia.
U-006 l'appunto si perdeva se l'app andava in background entro 1,5 s dall'ultima pausa.
U-010 sfondo, Esc e Annulla chiudevano un foglio con modifiche senza chiedere.
U-011 «Elimina appunto», «Elimina mazzo e carte» ed «Elimina riga» senza conferma né Annulla.
U-016 due eventi dello stesso giorno con lo stesso preavviso avevano la stessa chiave ntfy (uno si perdeva).
K-01 negli argomenti di un corso proprio, dopo un'eliminazione nasceva una chiave doppia."""
import functools, http.server, os, threading
from playwright.sync_api import sync_playwright

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=root))
srv.RequestHandlerClass.log_message = lambda *a: None
threading.Thread(target=srv.serve_forever, daemon=True).start()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx.route('https://**/*', lambda r: r.abort())
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.clock.install(time='2026-11-11T09:00:00+01:00')
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')

    # --- U-003 ---
    r = pg.evaluate("""async () => {
      const c = await caches.open('imc-pdf'), u = k => location.origin + '/__pdf/' + encodeURIComponent(k);
      for (let i = 0; i < 12; i++) await PdfCache.conserva('locale-' + i, new Uint8Array([37, 80, 68, 70, i]), 'h' + i);
      for (let i = 0; i < 12; i++) await PdfCache.conserva('drv' + i, new Uint8Array([37, 80, 68, 70, i]), 'v' + i);
      const loc = [], drv = [];
      for (let i = 0; i < 12; i++) { loc.push(!!await c.match(u('locale-' + i + '@h' + i))); drv.push(!!await c.match(u('drv' + i + '@v' + i))); }
      let e = ''; try { await PdfCache.prendi('locale-0', undefined, 'h0'); } catch (x) { e = String(x.message); }
      return { loc, drv, e };
    }""")
    ok(all(r['loc']), 'U-003: 12 PDF dal dispositivo tutti ancora in cache (%s)' % r['loc'])
    ok(r['drv'].count(True) == 10 and not r['drv'][0] and not r['drv'][1], 'U-003: delle copie di Drive restano le 10 più recenti (%s)' % r['drv'])
    ok(r['e'] == '', 'U-003: il primo PDF locale si apre ancora (%s)' % r['e'])
    # stesso millisecondo per tutti (macchina carica): l'ordine LRU deve restare quello di arrivo
    t = pg.evaluate("""async () => {
      const c = await caches.open('imc-pdf'), u = k => location.origin + '/__pdf/' + encodeURIComponent(k), ora = Date.now;
      Date.now = () => 1800000000000;
      try { for (let i = 0; i < 12; i++) await PdfCache.conserva('pari' + i, new Uint8Array([37, 80, 68, 70, i]), 'p' + i); } finally { Date.now = ora; }
      const out = []; for (let i = 0; i < 12; i++) out.push(!!await c.match(u('pari' + i + '@p' + i))); return out;
    }""")
    ok(t.count(True) == 10 and not t[0] and not t[1], 'U-003: anche con 12 salvataggi nello stesso millisecondo escono i 2 più vecchi (%s)' % t)

    # --- U-006 ---
    pg.evaluate("vai('appunti'); apriAppunto()"); pg.wait_for_selector('.appunto-testo')
    pg.locator('.appunto-testo').fill('Il nefrone filtra il sangue')
    pg.evaluate("Object.defineProperty(document, 'visibilityState', { value: 'hidden', configurable: true }); document.dispatchEvent(new Event('visibilitychange'))")
    ok(any(a['testo'].startswith('Il nefrone') for a in pg.evaluate("Stato.tutti('appunto')")), 'U-006: andando in background l’appunto è già salvato (prima del timer da 1,5 s)')
    pg.evaluate("Object.defineProperty(document, 'visibilityState', { value: 'visible', configurable: true })")
    pg.locator('.appunto-testo').fill('Il nefrone filtra il sangue\nDomanda :: risposta')
    pg.evaluate("dispatchEvent(new Event('pagehide'))")
    ok(any('Domanda :: risposta' in a['testo'] for a in pg.evaluate("Stato.tutti('appunto')")), 'U-006: anche su pagehide')
    pg.keyboard.press('Escape'); pg.wait_for_timeout(200)
    pg.evaluate("document.querySelectorAll('.visore').forEach(v => v.chiudi && v.chiudi())")

    # --- U-010 ---
    pg.evaluate("apriNota()"); pg.wait_for_selector('.foglio input')
    pg.locator('.foglio input').first.fill('Nota importante')
    pg.mouse.click(5, 5)   # sfondo
    pg.wait_for_selector('dialog.dialogo-sfondo[open]')
    ok('Salvare le modifiche?' in pg.inner_text('dialog.dialogo-sfondo[open]'), 'U-010: tocco sullo sfondo con modifiche → «Salvare le modifiche?»')
    pg.locator('dialog.dialogo-sfondo[open]').get_by_role('button', name='Salva', exact=True).click(); pg.wait_for_timeout(200)
    ok(not pg.locator('.foglio-sfondo').count() and any(n['titolo'] == 'Nota importante' for n in pg.evaluate("Stato.tutti('nota')")), 'U-010: «Salva» salva e chiude')
    pg.evaluate("apriNota()"); pg.wait_for_selector('.foglio input')
    pg.locator('.foglio input').first.fill('Da buttare')
    pg.keyboard.press('Escape'); pg.wait_for_selector('dialog.dialogo-sfondo[open]')
    pg.keyboard.press('Escape'); pg.wait_for_timeout(200)
    ok(pg.locator('.foglio-sfondo').count() == 1, 'U-010: Esc sul dialogo = resta nel foglio, niente perso')
    pg.get_by_role('button', name='Annulla').first.click(); pg.wait_for_selector('dialog.dialogo-sfondo[open]')
    pg.locator('dialog.dialogo-sfondo[open]').get_by_role('button', name='Non salvare').click(); pg.wait_for_timeout(200)
    ok(not pg.locator('.foglio-sfondo').count() and not any(n['titolo'] == 'Da buttare' for n in pg.evaluate("Stato.tutti('nota')")), 'U-010: «Non salvare» chiude senza salvare')
    pg.evaluate("apriNota()"); pg.wait_for_selector('.foglio input'); pg.get_by_role('button', name='Annulla').first.click(); pg.wait_for_timeout(200)
    ok(not pg.locator('.foglio-sfondo').count() and not pg.locator('dialog.dialogo-sfondo[open]').count(), 'U-010: senza modifiche Annulla chiude subito')
    # falsi allarmi: cercare non è scrivere; un foglio il cui tasto è «Chiudi» (controlli che si salvano da soli) non chiede
    pg.evaluate("foglio({ titolo: 'Cerca', corpo: h('div', null, h('input', { type: 'search', 'aria-label': 'prova-cerca-u010' })), salva: () => {} }); 0")
    pg.get_by_label('prova-cerca-u010', exact=True).fill('membrana'); pg.keyboard.press('Escape'); pg.wait_for_timeout(200)
    ok(not pg.locator('.foglio-sfondo').count() and not pg.locator('dialog.dialogo-sfondo[open]').count(), 'U-010: scrivere solo nella ricerca non fa chiedere «Salvare?»')
    pg.evaluate("foglio({ titolo: 'Preparazione', etichettaSalva: 'Chiudi', salva: () => {}, corpo: h('div', null, h('input', { 'aria-label': 'prova-minuti-u010' })) }); 0")
    pg.get_by_label('prova-minuti-u010', exact=True).fill('10'); pg.keyboard.press('Escape'); pg.wait_for_timeout(200)
    ok(not pg.locator('.foglio-sfondo').count() and not pg.locator('dialog.dialogo-sfondo[open]').count(), 'U-010: foglio con «Chiudi» (si salva da solo) si chiude senza chiedere')
    # nota esistente svuotata: eliminata, ma con Annulla
    nid = pg.evaluate("Stato.tutti('nota').find(n => n.titolo === 'Nota importante').id")
    pg.evaluate("apriNota(Stato.prendi('%s'))" % nid); pg.wait_for_selector('.foglio input')
    pg.locator('.foglio input').first.fill(''); pg.locator('.foglio textarea').first.fill('')
    pg.locator('.foglio').get_by_role('button', name='Salva', exact=True).click()
    pg.locator('.avviso-azione', has_text='Annulla').click(); pg.wait_for_timeout(300)
    ok(pg.evaluate("!!Stato.prendi('%s')" % nid), 'U-010: nota svuotata → «Annulla» la riporta')

    # --- U-011 ---
    pg.evaluate("Appunti.salva(Object.assign(Appunti.nuovo({ titolo: 'Rene' }), { testo: 'Cos’è il nefrone? :: l’unità del rene\\nIl {{glomerulo}} filtra' }))")
    aid = pg.evaluate("Stato.tutti('appunto').find(a => a.titolo === 'Rene').id")
    carte0 = pg.evaluate("Carte.carte().filter(c => c.mazzo === 'mz-ap-' + '%s'.replace(/^ap-/, '')).map(c => c.id)" % aid)
    ok(len(carte0) == 2, 'U-011: appunto di prova con 2 carte (%d)' % len(carte0))
    pg.evaluate("Appunti.elimina(Stato.prendi('%s'))" % aid); pg.wait_for_timeout(200)
    ok(not pg.evaluate("!!Stato.prendi('%s')" % aid) and pg.locator('.avviso-azione', has_text='Annulla').count() == 1, 'U-011: «Elimina appunto» → eliminato con «Annulla» nel messaggio')
    pg.locator('.avviso-azione', has_text='Annulla').click(); pg.wait_for_timeout(300)
    ok(pg.evaluate("!!Stato.prendi('%s')" % aid) and all(pg.evaluate("!!Stato.prendi('%s')" % c) for c in carte0), 'U-011: «Annulla» riporta appunto e carte')
    # mazzo: conferma col numero di carte
    pg.evaluate("Carte.nuovoMazzo('Mazzo prova')"); mz = pg.evaluate("Carte.mazzi().find(m => m.nome === 'Mazzo prova').id")
    pg.evaluate("Stato.salva({ id: 'cp1', type: 'carta', updatedAt: 0, mazzo: '%s', f: 'a', r: 'b', tipo: 'base' })" % mz)
    pg.evaluate("opzioniMazzo(Stato.prendi('%s'))" % mz); pg.wait_for_selector('dialog.dialogo-sfondo[open]')
    pg.locator('dialog.dialogo-sfondo[open]').get_by_role('button', name='Elimina mazzo e carte').click(); pg.wait_for_selector('dialog.dialogo-sfondo[open]')
    ok('Elimina mazzo e 1 carta' in pg.inner_text('dialog.dialogo-sfondo[open]'), 'K-05: «Elimina mazzo» chiede conferma col numero di carte')
    pg.locator('dialog.dialogo-sfondo[open]').get_by_role('button', name='Elimina mazzo e 1 carta').click(); pg.wait_for_timeout(200)
    ok(not pg.evaluate("!!Stato.prendi('cp1')"), 'K-05: mazzo e carta eliminati')
    pg.locator('.avviso-azione', has_text='Annulla').click(); pg.wait_for_timeout(300)
    ok(pg.evaluate("!!Stato.prendi('cp1') && !!Stato.prendi('%s')" % mz), 'K-05: «Annulla» riporta mazzo e carta')
    # --- U-016 ---
    pg.evaluate("""Stato.salva({ id: 'e1', type: 'evento', updatedAt: 0, titolo: 'Lezione A', inizio: '2026-11-11T14:00', fine: '2026-11-11T15:00', categoriaId: 'cat-uni', promemoria: [15] });
      Stato.salva({ id: 'e2', type: 'evento', updatedAt: 0, titolo: 'Lezione B', inizio: '2026-11-11T16:00', fine: '2026-11-11T17:00', categoriaId: 'cat-uni', promemoria: [15] })""")
    ch = pg.evaluate("Notifiche.calcola().filter(d => d.chiave.startsWith('ev:')).map(d => d.chiave + '|' + d.titolo)")
    ok(len(ch) == 2 and len(set(c.split('|')[0] for c in ch)) == 2, 'U-016: due eventi dello stesso giorno con 15 min di preavviso = due notifiche distinte (%s)' % ch)

    # --- K-01 ---
    pg.evaluate("""salvaPacchetto({ tipo: 'step', id: 'mio1', step: 9, titolo: 'Corso prova', aggiornato: '', proprio: true, risorse: { libri: {}, quiz: {} },
      materie: [{ m: 'PRV', nome: 'Prova', libro: '', sottostep: [] }] })""")
    def nuovo_arg(t):
        pg.evaluate("const pk = Studio.pkStep().find(p => p.id === 'mio1'); editorSottostep(pk, pk.materie[0])"); pg.wait_for_selector('.foglio input.titolo-grande')
        pg.locator('.foglio input.titolo-grande').fill(t); pg.locator('.foglio').get_by_role('button', name='Salva', exact=True).click(); pg.wait_for_timeout(150)
    for t in ['Fegato', 'Rene', 'Cuore']: nuovo_arg(t)
    pk = lambda: pg.evaluate("Studio.pkStep().find(p => p.id === 'mio1').materie[0].sottostep.map(s => s.k + ':' + s.titolo)")
    pg.evaluate("const pk = Studio.pkStep().find(p => p.id === 'mio1'); editorSottostep(pk, pk.materie[0], pk.materie[0].sottostep[0])"); pg.wait_for_selector('.foglio')
    pg.locator('.foglio .btn.pericolo').click(); pg.locator('dialog.dialogo-sfondo[open]').get_by_role('button', name='Elimina').click(); pg.wait_for_timeout(200)
    nuovo_arg('Polmone')
    ks = [x.split(':')[0] for x in pk()]
    ok(len(ks) == 3 and len(set(ks)) == 3, 'K-01: dopo eliminazione e nuovo argomento le chiavi restano uniche (%s)' % pk())
    ok([x.split(':')[1] for x in pk()] == ['Rene', 'Cuore', 'Polmone'], 'K-01: eliminato solo «Fegato» (%s)' % pk())
    b.close()
srv.shutdown()
print('TUTTO OK ondata0_dati: cache PDF, appunti in background, fogli, Annulla, notifiche, argomenti' if not err else 'FALLITO: ' + '; '.join(err))
