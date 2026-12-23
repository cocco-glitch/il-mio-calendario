"""Fusione F5a (interventi 5, 6, 7, 15; B14 dell'altro artefatto): rituali della giornata nel chunk rituali.js.
Mattino (sonno, energia, quando e dove → intenzione), richiamo serale dentro la chiusura (un solo record Giorno), serie gentile
con 2 giorni salvati al mese, concentrazione a fine sessione con durata consigliata dopo 20 voti, sonno medio → profilo del piano,
voce «Richiamo serale» nel menu lungo di Studia ora."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, attesa

RADICE = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(RADICE)
URL = ruolo_url('http://127.0.0.1:%d/index.html' % srv.server_address[1], 'owner')
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

def apri(p, quando):
    ctx = p.chromium.launch().new_context(bypass_csp=True, viewport={'width': 360, 'height': 800}, locale='it-IT', timezone_id='Europe/Rome')
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.clock.install(time=quando); pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.wait_for_function("() => (!!Studio.pkPiano())")
    pg.evaluate("(() => { const i = imp(); i.widgetNascosti = []; i.modoEsame = 'no'; Stato.salva(i, true); vai('oggi'); })()")
    pg.wait_for_selector('.card-titolo')
    return pg

def ultimo_foglio(pg):
    return pg.locator('.foglio').last

with sync_playwright() as p:
    # ---------- mattino ----------
    pg = apri(p, '2026-11-12T08:30:00+01:00')
    # 5 notti da 5 h negli ultimi giorni e un profilo del piano a 7–9 h: dopo il punto del mattino si propone di aggiornarlo
    pg.evaluate("""() => { for (const d of ['07', '08', '09', '10', '11']) Stato.salva({ id: 'g-2026-11-' + d, type: 'giorno', updatedAt: 0, data: '2026-11-' + d, sonno: 5 });
      PianiAI.salvaProfilo({ cronotipo: 'intermedio', oreSonnoMedie: '7-9', bloccoMin: 45 }); vai('oggi'); }""")
    pg.wait_for_selector('.card-titolo')
    ok(pg.locator('.adesso .rituale button:has-text("Inizia la giornata")').count() == 1, 'la mattina «Inizia la giornata» sta dentro «Adesso» (nessun riquadro in più)')
    pg.click('.adesso button:has-text("Inizia la giornata")'); pg.wait_for_selector('.foglio input[type=time]')
    f = ultimo_foglio(pg)
    f.locator('button.chip', has_text='5 h').first.click()   # «≤5 h»
    ok('Sotto le 7 ore' in f.inner_text(), 'con poco sonno il consiglio a parole (prima ripassi e quiz brevi)')
    f.locator('button.chip', has_text='3').first.click()
    f.locator('input[type=time]').fill('15:30')
    f.locator('button.chip', has_text='Biblioteca').click()
    ok(f.locator('button.chip[aria-pressed=true]', has_text='Biblioteca').count() == 1, 'il luogo scelto è segnato anche per i lettori di schermo (aria-pressed)')
    w = pg.evaluate("() => document.documentElement.scrollWidth")
    ok(w <= 360, 'foglio del mattino senza scorrimento orizzontale a 360 px (%s)' % w)
    f.locator('button:has-text("Fatto")').click()
    pg.wait_for_selector('.dialogo-titolo')
    g = pg.evaluate("Stato.prendi('g-2026-11-12')")
    ok(g and g.get('mattino') and g.get('sonno') == 5 and g.get('energia') == 3 and g.get('ora') == '15:30' and g.get('dove') == 'biblioteca', 'il punto del mattino sta nel record del giorno: %s' % g)
    ok(g and g.get('intenzione') == 'Oggi alle 15:30, in biblioteca.', 'intenzione salvata a parole: %s' % (g or {}).get('intenzione'))
    d = pg.inner_text('.dialogo-titolo')
    ok('media 5,0 h' in d and 'meno di 6 h' in d, 'sonno medio di 6 notti → proposta di aggiornare il profilo del piano: «%s»' % d)
    pg.click('button:has-text("Aggiorna")')
    ok(attesa(lambda: pg.wait_for_function("() => (PianiAI.profiloSalvato().oreSonnoMedie === '<6')")), 'profilo del piano aggiornato a «<6» solo dopo il sì')
    pg.wait_for_selector('.adesso p.intenzione')
    ok(pg.locator('.adesso p.intenzione', has_text='Oggi alle 15:30, in biblioteca.').count() == 1 and pg.locator('.adesso .rituale').count() == 0, 'dopo il punto, «Adesso» mostra l\'intenzione al posto dell\'invito')

    # menu lungo di Studia ora: «Richiamo serale», al massimo 6 voci
    pg.evaluate("vai('oggi')"); pg.wait_for_selector('.adesso .bottoni button.btn')
    pg.dispatch_event('.adesso .bottoni button.btn', 'contextmenu'); pg.wait_for_selector('.lungo-voce')
    voci = pg.eval_on_selector_all('.lungo-voce', 'els => els.map(e => e.textContent.trim())')
    ok(any('Richiamo serale' in v for v in voci) and len(voci) <= 6, 'tieni premuto Studia: «Richiamo serale» tra al massimo 6 voci (%s)' % voci)
    pg.keyboard.press('Escape'); pg.wait_for_selector('.lungo-voce', state='detached')
    # ---------- serie, concentrazione, durata consigliata (puri) ----------
    r = pg.evaluate("""async () => { await caricaChunk('rituali.js', () => typeof Rituali !== 'undefined');
      const mem = (id, giorni) => Stato.salva({ id, type: 'memoria', er: 'scheda:' + id, updatedAt: 0, log: giorni.map(g => ['2026-11-' + g, 3]) });
      mem('mem-a', ['12', '11']); mem('mem-b', ['09', '08']);   // il 10 manca: un giorno salvato
      const s1 = Rituali.serie();
      mem('mem-c', ['05']);   // 7 e 6 mancano: sarebbero il 2° e il 3° giorno salvato del mese, il 5 non conta più
      const s2 = Rituali.serie();
      const ses = (i, minuti, focus) => Stato.salva({ id: 'sor-t' + i, type: 'sessioneora', updatedAt: 0, inizio: Date.UTC(2026, 10, 1 + (i % 10), 9), minuti, obiettivo: 'auto', voci: [], chiusa: 1, focus });
      for (let i = 0; i < 19; i++) ses(i, i % 2 ? 25 : 50, i % 2 ? 4 : 2);
      const meno = Rituali.durataConsigliata(); ses(19, 25, 4);
      return { s1, s2, meno, d: Rituali.durataConsigliata() }; }""")
    ok(r['s1'] == {'n': 4, 'salvati': 1}, 'serie: 4 giorni con un giorno saltato salvato (%s)' % r['s1'])
    ok(r['s2']['n'] == 4, 'serie: oltre 2 giorni saltati nello stesso mese la serie si ferma (%s)' % r['s2'])
    ok('19 sessioni su 20' in r['meno'], 'sotto le 20 sessioni votate dice quante mancano: «%s»' % r['meno'])
    ok(r['d'] == 'Ti concentri di più in sessioni da 25 min (4,0/5 su 10), contro 2,0 da 50 min.', 'dopo 20 voti, durata che rende di più: «%s»' % r['d'])
    pg.evaluate("Stato.salva({ id: 'sor-voto', type: 'sessioneora', updatedAt: 0, inizio: Date.now(), minuti: 25, obiettivo: 'auto', voci: [], chiusa: Date.now() }); conRituali(R => R.chiediFocus('sor-voto'))")
    pg.locator('button[aria-label="Concentrazione 4 su 5"]').click()
    ok(attesa(lambda: pg.wait_for_function("() => (Stato.prendi('sor-voto').focus === 4)")), 'voto di concentrazione salvato nella sessione')
    pg.context.close()

    # ---------- sera: richiamo serale dentro la chiusura ----------
    pg = apri(p, '2026-11-12T21:30:00+01:00')
    pg.evaluate("Stato.salva({ id: 'g-2026-11-12', type: 'giorno', updatedAt: 0, data: '2026-11-12', mattino: true, sonno: 7 })")
    pg.evaluate("apriChiusura()"); pg.wait_for_selector('.foglio .interruttore input')
    f = ultimo_foglio(pg)
    ok('Già segnato stamattina' in f.inner_text(), 'la chiusura sa che il sonno è già stato segnato la mattina')
    f.locator('button:has-text("Fallo adesso a libro chiuso")').click()
    pg.wait_for_selector('textarea[aria-label="Cosa ricordi di oggi"]')
    s = ultimo_foglio(pg)
    s.locator('button:has-text("Fatto")').click()
    pg.wait_for_selector('#avvisi :text("Scrivi prima qualcosa")')
    ok(pg.locator('textarea[aria-label="Cosa ricordi di oggi"]').count() == 1, 'richiamo vuoto: non si chiude e lo dice')
    pg.fill('textarea[aria-label="Cosa ricordi di oggi"]', 'Membrana, trasporto attivo, pompa sodio-potassio')
    s.locator('button:has-text("Fatto")').click()
    pg.wait_for_function("() => (!document.querySelector('textarea[aria-label=\"Cosa ricordi di oggi\"]'))")
    pg.wait_for_selector('button:has-text("Fallo adesso a libro chiuso")', state='detached', timeout=5000)
    ok(pg.locator('.foglio .interruttore input').is_checked() and pg.locator('button:has-text("Fallo adesso a libro chiuso")').count() == 0, 'tornati alla chiusura: ripasso serale già acceso, pulsante sparito')
    ok(pg.evaluate("Stato.prendi('g-2026-11-12').ripassoSerale") is True, 'il richiamo serale scrive lo stesso campo della chiusura (ripassoSerale)')
    ultimo_foglio(pg).locator('button:has-text("Fatto")').click()
    pg.wait_for_function("() => (Stato.prendi('g-2026-11-12').chiuso === true)")
    g = pg.evaluate("Stato.prendi('g-2026-11-12')")
    ok(g['ripassoSerale'] and g['sonno'] == 7 and g['mattino'], 'chiudendo la giornata il richiamo serale e il sonno del mattino restano (%s)' % g)
    pg.context.close()
srv.shutdown()
print('TUTTO OK' if not err else 'ERRORI: %d' % len(err))
