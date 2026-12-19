"""Audit 17/12 n. 9 (P1-9, 19/12): Appunti e Promemoria a blocchi da 50 con «Mostra altri».
Misura di partenza (800 voci, CPU 4x, 360 px): Appunti 86–242 ms e 3.277 nodi, Promemoria 107–121 ms e 3.274 nodi, perché ogni
ridisegno costruiva tutte le voci di tutti i gruppi. Ora si costruiscono le prime 50 (in ordine, anche attraverso i gruppi); il
pulsante aggiunge il blocco successivo sul posto, senza ridisegnare la schermata. I titoli dei gruppi contano sempre tutte le voci.
- A: Appunti con 800 appunti = 50 tessere, «Mostra altri», titolo del gruppo con 800; la prima è la più recente.
- B: «Mostra altri» = 100 tessere senza ridisegno; il fuoco va sulla 51ª.
- C: un salvataggio (ridisegno nella stessa scheda) tiene le 100 tessere.
- D: si esce e si rientra: di nuovo 50.
- E: una ricerca con meno di 50 risultati: niente pulsante; vista Elenco: 50 righe e pulsante.
- F: l'ultimo blocco toglie il pulsante (800 = 16 blocchi).
- G: Promemoria «Fatti» con 800 completati = 50 righe e pulsante; «Mostra altri» = 100; cambiando filtro si riparte da 50.
- H: «Da fare» con gruppi Scaduti/Oggi/Prossimi/Inbox: i gruppi oltre il blocco nascono quando arriva la loro prima voce.
- I: nodi e tempo di vistaAppunti e vistaTask con 800 voci (CPU 4x): sotto la metà dei nodi di partenza.
Allineamento (19/12, utente «tutti e tre»): le altre liste lunghe sullo stesso componente aBlocchi.
- J: Studio › Errori: 20 domande, «Mostra altre 40 di N» sul posto senza ridisegno (prima ridisegnava); cambiando filtro si riparte da 20.
- K: mazzo aperto: 200 carte, «Mostra altre 200 di N» senza ridisegno.
- L: Cerca: eventi e promemoria a blocchi da 50; prima oltre la 50ª voce non c'era modo di vederle."""
import os
from playwright.sync_api import sync_playwright
from comune import servi

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
url = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

SPIA = """() => { if (window.__spia) return; window.__spia = 1; window.__n = 0; const d = window.disegna; window.disegna = function () { window.__n++; return d.apply(this, arguments); }; }"""
ATTESA = "() => new Promise(ok => requestAnimationFrame(() => setTimeout(ok, 60)))"
SEMINA = """() => {
  const ora = Date.now(), ieri = new Date(ora - 864e5).toISOString().slice(0, 10), domani = new Date(ora + 864e5).toISOString().slice(0, 10);
  const r = [];
  for (let i = 0; i < 800; i++) r.push({ id: 'ap-bl-' + i, type: 'appunto', updatedAt: ora - i * 1000, titolo: 'Appunto ' + i, testo: 'Domanda ' + i + ' :: risposta ' + i + '\\nAltra riga di testo ' + i });
  for (let i = 0; i < 800; i++) r.push({ id: 'task-bl-' + i, type: 'task', updatedAt: ora - i * 1000, titolo: 'Fatto ' + i, priorita: 0, fatto: true, fattoIl: new Date(ora - i * 6e4).toISOString() });
  // «Da fare»: 30 scaduti, 30 senza data (Inbox) e 30 prossimi
  for (let i = 0; i < 30; i++) r.push({ id: 'task-sc-' + i, type: 'task', updatedAt: ora, titolo: 'Scaduto ' + i, priorita: 0, fatto: false, scadenza: ieri });
  for (let i = 0; i < 30; i++) r.push({ id: 'task-pr-' + i, type: 'task', updatedAt: ora, titolo: 'Prossimo ' + i, priorita: 0, fatto: false, scadenza: domani });
  for (let i = 0; i < 30; i++) r.push({ id: 'task-in-' + i, type: 'task', updatedAt: ora, titolo: 'Senza data ' + i, priorita: 0, fatto: false });
  Stato.unisci(r);
}"""
TESSERE = "() => document.querySelectorAll('main .nota-tessera:not(.mp-tessera)').length"
RIGHE = "() => document.querySelectorAll('main .voce-lista').length"
ALTRO = "() => { const b = document.querySelector('main .blocchi-altro'); return b ? b.textContent.trim() : ''; }"
TESTI_ALTRO = "() => Array.from(document.querySelectorAll('main .blocchi-altro')).map(b => b.textContent.trim())"
MISURA = """(f) => { const t = performance.now(); const el = window[f](); const ms = performance.now() - t; return [Math.round(ms), el.querySelectorAll('*').length]; }"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx.route('https://**/*', lambda r: r.abort())
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(url); pg.wait_for_selector('.tabbar'); pg.wait_for_function('() => (typeof Stato !== "undefined" && Stato.ver > 0)')
    pg.evaluate("() => document.querySelectorAll('.foglio-sfondo, dialog').forEach(x => x.remove())")
    pg.evaluate(SEMINA)
    pg.evaluate("() => { UI.apVista = 'griglia'; UI.apCerca = ''; vai('appunti'); }"); pg.evaluate(ATTESA)
    pg.evaluate(SPIA)

    # --- A ---
    n = pg.evaluate(TESSERE)
    ok(n == 50, 'A: 800 appunti = 50 tessere (erano 800): %d' % n)
    ok('Mostra altri' in pg.evaluate(ALTRO), 'A: c\'è «Mostra altri»: «%s»' % pg.evaluate(ALTRO))
    tit = pg.evaluate("() => Array.from(document.querySelectorAll('main .gruppo-titolo')).map(x => x.textContent.trim())")
    ok(any(t.endswith('· 800') for t in tit), 'A: il titolo del gruppo conta tutti gli 800: %s' % tit)
    prima = pg.evaluate("() => document.querySelector('main .nota-tessera:not(.mp-tessera) .nota-titolo').textContent.trim()")
    ok(prima == 'Appunto 0', 'A: la prima tessera è la più recente: %s' % prima)

    # --- B ---
    pg.evaluate("() => { window.__n = 0; }")
    pg.locator('main .blocchi-altro').click(); pg.evaluate(ATTESA)
    ok(pg.evaluate(TESSERE) == 100, 'B: «Mostra altri» = 100 tessere: %d' % pg.evaluate(TESSERE))
    ok(pg.evaluate("() => window.__n") == 0, 'B: senza ridisegno della schermata: %d' % pg.evaluate("() => window.__n"))
    fuoco = pg.evaluate("() => { const a = document.activeElement; return a && a.querySelector('.nota-titolo') ? a.querySelector('.nota-titolo').textContent.trim() : String(a && a.className); }")
    ok(fuoco == 'Appunto 50', 'B: il fuoco va sulla 51ª tessera: %s' % fuoco)

    # --- C ---
    pg.evaluate("() => Stato.salva({ id: 'task-qualsiasi', type: 'task', updatedAt: 0, titolo: 'x', priorita: 0, fatto: false })"); pg.evaluate(ATTESA)
    ok(pg.evaluate("() => window.__n") >= 1 and pg.evaluate(TESSERE) == 100, 'C: dopo un ridisegno nella stessa scheda restano 100 tessere: %d (ridisegni %d)' % (pg.evaluate(TESSERE), pg.evaluate("() => window.__n")))

    # --- D ---
    pg.evaluate("() => vai('oggi')"); pg.evaluate(ATTESA); pg.evaluate("() => vai('appunti')"); pg.evaluate(ATTESA)
    ok(pg.evaluate(TESSERE) == 50, 'D: uscita e rientro = di nuovo 50: %d' % pg.evaluate(TESSERE))

    # --- E ---
    pg.evaluate("() => { UI.apCerca = 'Appunto 7'; disegna(); }"); pg.evaluate(ATTESA)   # 7, 70-79, 700-799 = 111; «Appunto 7» + spazio/fine no: norm include
    nE = pg.evaluate(TESSERE)
    pg.evaluate("() => { UI.apCerca = 'Appunto 12'; disegna(); }"); pg.evaluate(ATTESA)   # 12, 120-129 = 11
    ok(pg.evaluate(TESSERE) == 11 and pg.evaluate(ALTRO) == '', 'E: ricerca con 11 risultati = 11 tessere, nessun pulsante: %d «%s»' % (pg.evaluate(TESSERE), pg.evaluate(ALTRO)))
    ok(nE == 50, 'E: ricerca con 111 risultati = 50 tessere: %d' % nE)
    pg.evaluate("() => { UI.apCerca = ''; UI.apVista = 'elenco'; disegna(); }"); pg.evaluate(ATTESA)
    ok(pg.evaluate(RIGHE) == 50 and 'Mostra altri' in pg.evaluate(ALTRO), 'E: vista Elenco = 50 righe e il pulsante: %d' % pg.evaluate(RIGHE))

    # --- F ---
    for _ in range(15): pg.locator('main .blocchi-altro').click()
    pg.evaluate(ATTESA)
    ok(pg.evaluate(RIGHE) == 800 and pg.evaluate(ALTRO) == '', 'F: dopo 15 «Mostra altri» 800 righe e niente pulsante: %d «%s»' % (pg.evaluate(RIGHE), pg.evaluate(ALTRO)))
    pg.evaluate("() => { UI.apVista = 'griglia'; }")

    # --- G ---
    pg.evaluate("() => { UI.filtroTask = 'fatti'; vai('task'); }"); pg.evaluate(ATTESA)
    ok(pg.evaluate(RIGHE) == 50 and 'Mostra altri' in pg.evaluate(ALTRO), 'G: 800 completati = 50 righe e pulsante: %d «%s»' % (pg.evaluate(RIGHE), pg.evaluate(ALTRO)))
    tit = pg.evaluate("() => document.querySelector('main .card-titolo').textContent.trim()")
    ok(tit.endswith('· 800'), 'G: il titolo conta tutti gli 800: %s' % tit)
    pg.locator('main .blocchi-altro').click(); pg.evaluate(ATTESA)
    ok(pg.evaluate(RIGHE) == 100, 'G: «Mostra altri» = 100 righe: %d' % pg.evaluate(RIGHE))
    pg.locator('main .segmenti button', has_text='Inbox').click(); pg.evaluate(ATTESA)
    pg.locator('main .segmenti button', has_text='Fatti').click(); pg.evaluate(ATTESA)
    ok(pg.evaluate(RIGHE) == 50, 'G: cambiando filtro si riparte da 50: %d' % pg.evaluate(RIGHE))

    # --- H ---
    pg.locator('main .segmenti button', has_text='Da fare').click(); pg.evaluate(ATTESA)
    tit = pg.evaluate("() => Array.from(document.querySelectorAll('main .card-titolo')).map(x => x.textContent.trim())")
    ok(pg.evaluate(RIGHE) == 50 and len(tit) == 2 and tit[0] == 'Scaduti · 30', 'H: Da fare = 50 righe in 2 gruppi (Scaduti 30 + 20 del successivo): %d %s' % (pg.evaluate(RIGHE), tit))
    pg.locator('main .blocchi-altro').click(); pg.evaluate(ATTESA)
    tit = pg.evaluate("() => Array.from(document.querySelectorAll('main .card-titolo')).map(x => x.textContent.trim())")
    ok(pg.evaluate(RIGHE) == 91 and len(tit) == 3 and pg.evaluate(ALTRO) == '', 'H: dopo «Mostra altri» tutti i 91 (con il promemoria del passo C) in 3 gruppi: %d %s' % (pg.evaluate(RIGHE), tit))

    # --- I ---
    cdp = ctx.new_cdp_session(pg); cdp.send('Emulation.setCPUThrottlingRate', {'rate': 4})
    pg.evaluate("() => { UI.filtroTask = 'fatti'; vai('appunti'); }"); pg.evaluate(ATTESA)
    ap = [pg.evaluate(MISURA, 'vistaAppunti') for _ in range(3)]
    pg.evaluate("() => vai('task')"); pg.evaluate(ATTESA)
    tk = [pg.evaluate(MISURA, 'vistaTask') for _ in range(3)]
    cdp.send('Emulation.setCPUThrottlingRate', {'rate': 1})
    print('  ..  CPU 4x, 800 voci: Appunti %s ms / %d nodi; Promemoria «Fatti» %s ms / %d nodi' % ([x[0] for x in ap], ap[0][1], [x[0] for x in tk], tk[0][1]))
    ok(ap[0][1] < 1640 and tk[0][1] < 1640, 'I: nodi sotto la metà della partenza (3.277): Appunti %d, Promemoria %d' % (ap[0][1], tk[0][1]))

    # --- J: allineamento, Studio › Errori ---
    pg.evaluate("""() => { const r = []; for (let i = 0; i < 130; i++) r.push({ id: 'dom-bl-' + i, type: 'domanda', updatedAt: Date.now(), schedaId: 'sim:bl', titolo: 'Prova BL',
      q: 'Domanda BL numero ' + i, giusta: 'R' + i, volte: 1, giuste: 0, ultima: '2026-12-0' + (1 + i % 9), esito: 'sbagliata' }); Stato.unisci(r);
      UI.studioVista = 'errori'; UI.domFiltro = 'aperte'; vai('studio'); }"""); pg.evaluate(ATTESA)
    DOM = "() => document.querySelectorAll('main .dom-voce').length"
    ok(pg.evaluate(DOM) == 20 and pg.evaluate(ALTRO) == 'Mostra altre 40 di 110', 'J: Errori = 20 domande e «Mostra altre 40 di 110»: %d «%s»' % (pg.evaluate(DOM), pg.evaluate(ALTRO)))
    pg.evaluate("() => { window.__n = 0; }"); pg.locator('main .blocchi-altro').click(); pg.evaluate(ATTESA)
    ok(pg.evaluate(DOM) == 60 and pg.evaluate("() => window.__n") == 0, 'J: «Mostra altre» = 60 senza ridisegno (prima ridisegnava): %d, ridisegni %d' % (pg.evaluate(DOM), pg.evaluate("() => window.__n")))
    pg.locator('main .segmenti button', has_text='Ricorrenti').click(); pg.evaluate(ATTESA)
    pg.locator('main .segmenti button', has_text='Aperte').click(); pg.evaluate(ATTESA)
    ok(pg.evaluate(DOM) == 20, 'J: cambiando filtro si riparte da 20: %d' % pg.evaluate(DOM))

    # --- K: allineamento, mazzo aperto ---
    pg.evaluate("""() => { const m = Carte.nuovoMazzo('Mazzo BL'); const r = []; for (let i = 0; i < 450; i++) r.push({ id: 'car-bl-' + i, type: 'carta', updatedAt: Date.now(), mazzo: m.id, f: 'Fronte BL ' + i, r: 'Retro ' + i, tipo: 'base' });
      Stato.unisci(r); UI.studioVista = 'carte'; UI.mazzoAperto = m.id; vai('studio'); }"""); pg.evaluate(ATTESA)
    CAR = "() => Array.from(document.querySelectorAll('main button.voce-lista')).filter(x => x.textContent.includes('Fronte BL')).length"
    ok(pg.evaluate(CAR) == 200 and 'Mostra altre 200 di 250' in pg.evaluate(TESTI_ALTRO), 'K: mazzo = 200 carte e «Mostra altre 200 di 250»: %d «%s»' % (pg.evaluate(CAR), pg.evaluate(TESTI_ALTRO)))
    pg.evaluate("() => { window.__n = 0; }"); pg.locator('main .blocchi-altro', has_text='Mostra altre 200').click(); pg.evaluate(ATTESA)
    ok(pg.evaluate(CAR) == 400 and pg.evaluate("() => window.__n") == 0, 'K: «Mostra altre» = 400 senza ridisegno: %d, ridisegni %d' % (pg.evaluate(CAR), pg.evaluate("() => window.__n")))
    pg.evaluate("() => { UI.mazzoAperto = undefined; }")

    # --- L: allineamento, Cerca (prima: oltre la 50ª voce irraggiungibile) ---
    pg.evaluate("""() => { const r = []; for (let i = 0; i < 60; i++) r.push({ id: 'ev-bl-' + i, type: 'evento', updatedAt: Date.now(), titolo: 'Riunione BL ' + i, inizio: '2026-11-' + String(1 + i % 28).padStart(2, '0') + 'T10:00', fine: '2026-11-' + String(1 + i % 28).padStart(2, '0') + 'T11:00', tuttoGiorno: false });
      Stato.unisci(r); UI.q = 'Fatto'; vai('cerca'); }"""); pg.evaluate(ATTESA)
    TK = "() => document.querySelectorAll('main .voce-lista.task').length"
    ok(pg.evaluate(TK) == 50 and pg.evaluate(ALTRO) == 'Mostra altri 50 di 750', 'L: Cerca «Fatto» = 50 promemoria e «Mostra altri 50 di 750»: %d «%s»' % (pg.evaluate(TK), pg.evaluate(ALTRO)))
    pg.locator('main .blocchi-altro').click(); pg.evaluate(ATTESA)
    ok(pg.evaluate(TK) == 100, 'L: «Mostra altri» = 100 promemoria: %d' % pg.evaluate(TK))
    pg.evaluate("() => { UI.q = 'Riunione BL'; disegna(); }"); pg.evaluate(ATTESA)
    EV = "() => Array.from(document.querySelectorAll('main button.voce-lista')).filter(x => x.textContent.includes('Riunione BL')).length"
    ok(pg.evaluate(EV) == 50 and pg.evaluate(ALTRO) == 'Mostra altri 10 di 10', 'L: Cerca eventi = 50 e «Mostra altri 10 di 10»: %d «%s»' % (pg.evaluate(EV), pg.evaluate(ALTRO)))
    pg.locator('main .blocchi-altro').click(); pg.evaluate(ATTESA)
    ok(pg.evaluate(EV) == 60 and pg.evaluate(ALTRO) == '', 'L: anche il 60° evento è raggiungibile: %d' % pg.evaluate(EV))

    ok(not pagina_err, 'nessun errore di pagina: %s' % pagina_err[:3])
    b.close()

print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
raise SystemExit(1 if err else 0)
