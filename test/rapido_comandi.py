"""15/12/2026 (utente, voce 109 dell'handoff): due bug dei promemoria. Chromium 360 px, nessuna chiamata AI.
(a) «mettimi un promemoria per domani alle 16:30 in cui devo comprare pane e Nutella» diventava
    «Mettimi un in cui devo comprare pane e Nutella» e «ricordami domani alle 16:30 di comprare…» → «Di comprare…».
    Causa: il riconoscitore unico (interpreta, src/07-rapido.ts) toglieva solo la parola chiave. Ora regole di lingua
    italiana, non elenchi di frasi: verbo di comando + articolo + «promemoria/evento/impegno» o «in calendario/agenda»;
    in testa al titolo di un promemoria «di/per» + infinito, «che/in cui/dove» + verbo modale; «per il»/«entro il» prima
    della data. Frasi di materie diverse (chimica, anatomia, statistica, storia, fisica, biologia) e di vita quotidiana.
    Stessa lettura nel campo di Oggi, in Wind e nell'assistente (Locale.capisci usa interpreta).
(b) In Wind la conferma compariva due volte: messaggio «Fatto: …» e sopra l'avviso «Creato: … Annulla» che lo copriva.
    Ora niente avviso: «Annulla» e «Modifica» stanno nel messaggio di Wind; Annulla toglie il promemoria e lo dice lì.
"""
import json, os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, wind, attesa

srv, base = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

# frase → (tipo, titolo, giorno, ora); oggi è martedì 15/12/2026
CASI = [
    ('mettimi un promemoria per domani alle 16:30 in cui devo comprare pane e Nutella', ('task', 'Comprare pane e Nutella', '2026-12-16', [16, 30])),
    ('ricordami domani alle 16:30 di comprare pane e Nutella', ('task', 'Comprare pane e Nutella', '2026-12-16', [16, 30])),
    ('ricordami venerdì alle 9 di ripassare il capitolo 4 di anatomia', ('task', 'Ripassare il capitolo 4 di anatomia', '2026-12-18', [9, 0])),
    ('mi metti un promemoria per lunedì che devo consegnare la relazione di chimica', ('task', 'Consegnare la relazione di chimica', '2026-12-21', None)),
    ('aggiungi un promemoria: dopodomani alle 10 chiamare il tutor di statistica', ('task', 'Chiamare il tutor di statistica', '2026-12-17', [10, 0])),
    ('segnami un promemoria per il 20/12 di studiare la Rivoluzione francese', ('task', 'Studiare la Rivoluzione francese', '2026-12-20', None)),
    ('puoi impostarmi un promemoria entro il 22/12 per stampare gli appunti di biologia', ('task', 'Stampare gli appunti di biologia', '2026-12-22', None)),
    ('ricordami che domani dovrò portare il camice in laboratorio', ('task', 'Portare il camice in laboratorio', '2026-12-16', None)),
    ('metti in calendario giovedì 15-17 laboratorio di fisica', ('evento', 'Laboratorio di fisica', '2026-12-17', [15, 0])),
    ('aggiungi un evento sabato alle 20 cena con i colleghi di biologia', ('evento', 'Cena con i colleghi di biologia', '2026-12-19', [20, 0])),
    # invariati: le regole non toccano titoli che cominciano da soli con un verbo o una preposizione
    ('ricordami di comprare il latte domani', ('task', 'Comprare il latte', '2026-12-16', None)),
    ('promemoria: chiamare Luca', ('task', 'Chiamare Luca', None, None)),
    ('domani 15-17 Chimica 3.1', ('evento', 'Chimica 3.1', '2026-12-16', [15, 0])),
    ('segnare i voti di storia domani', ('evento', 'Segnare i voti di storia', '2026-12-16', None)),
    ('dentista domani alle 15 per il controllo', ('evento', 'Dentista per il controllo', '2026-12-16', [15, 0])),
    ('di nuovo palestra domani alle 18', ('evento', 'Di nuovo palestra', '2026-12-16', [18, 0])),
]
LEGGI = "(f => { const r = interpreta(f); return r && { tipo: r.tipo, titolo: r.titolo, g: r.dataEsplicita ? ymd(r.giorno) : null, ora: r.ora || null }; })"

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 740}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    ctx.route('https://**/*', lambda r: r.abort())   # nessun servizio esterno: niente AI
    ctx.add_init_script("window.__mascotteAuto = true;")
    pg = ctx.new_page(); pagina_err = []; pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.clock.install(time='2026-12-15T09:00:00+01:00')
    pg.goto(ruolo_url(base + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')

    # ---------- (a) il riconoscitore ----------
    for frase, (tipo, titolo, g, ora) in CASI:
        r = pg.evaluate(LEGGI + '(%s)' % json.dumps(frase))
        ok(r and r['tipo'] == tipo and r['titolo'] == titolo and r['g'] == g and r['ora'] == ora,
           'a «%s» → %s «%s» %s %s (%s)' % (frase, tipo, titolo, g, ora, r))
    # stessa lettura per l'assistente (Locale.capisci) e per la decisione locale/AI
    a = pg.evaluate("Locale.capisci('mettimi un promemoria per domani alle 16:30 in cui devo comprare pane e Nutella')")
    ok(a and len(a) == 1 and a[0]['tipo'] == 'promemoria' and a[0]['titolo'] == 'Comprare pane e Nutella' and a[0]['data'] == '2026-12-16' and a[0]['ora'] == '16:30',
       'a assistente: stessa lettura (%s)' % a)
    ok(pg.evaluate("Assistente.eRapida('mettimi un promemoria per domani alle 16:30 in cui devo comprare pane e Nutella')"), 'a la frase resta locale (niente AI)')

    # ---------- (b) Wind: una sola conferma, con Annulla e Modifica nel messaggio ----------
    wind(pg)
    pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
    pg.evaluate("vai('calendario')"); pg.wait_for_function("() => UI.scheda === 'calendario'")
    wind(pg).click(); pg.wait_for_selector('.masc-chat', timeout=5000)
    campo = pg.get_by_label('Messaggio per la mascotte')
    campo.fill('mettimi un promemoria per domani alle 16:30 in cui devo comprare pane e Nutella'); campo.press('Enter')
    pg.wait_for_function("() => Stato.tutti('task').some(t => t.titolo === 'Comprare pane e Nutella')", timeout=5000)
    t = pg.evaluate("Stato.tutti('task').find(t => t.titolo === 'Comprare pane e Nutella')")
    ok(t['scadenza'] == '2026-12-16T16:30', 'b Wind crea il promemoria giusto (%s)' % t['scadenza'])
    pg.wait_for_selector('.masc-msg.lei .bottoni')
    ok(pg.evaluate("!/Creato/.test(document.getElementById('avvisi').textContent)"), 'b nessun avviso «Creato…» sopra la risposta di Wind')
    msg = pg.locator('.masc-msg.lei').last; attesa(msg.filter(has_text='Fatto').wait_for, timeout=8000)
    ok('Comprare pane e Nutella' in msg.inner_text() and '16:30' in msg.inner_text(), 'b la conferma è nel messaggio di Wind (%s)' % msg.inner_text().replace('\n', ' | '))
    annulla = msg.get_by_role('button', name='Annulla'); modifica = msg.get_by_role('button', name='Modifica')
    ok(annulla.count() == 1 and modifica.count() == 1, 'b «Annulla» e «Modifica» dentro il messaggio')
    box = pg.evaluate("(() => { const m = [...document.querySelectorAll('.masc-msg.lei')].pop(), r = m.getBoundingClientRect(); return [r.left, r.right, Math.max(...[...m.querySelectorAll('button')].map(b => b.getBoundingClientRect().right))]; })()")
    ok(box[0] >= 0 and box[2] <= 360 and box[1] <= 360, 'b a 360 px il messaggio e i pulsanti stanno nello schermo (%s)' % box)
    ok(pg.evaluate("document.documentElement.scrollWidth <= 360"), 'b 360 px senza scorrimento laterale')
    pg.screenshot(path=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'artifacts', 'rapido_comandi_wind.png'))
    annulla.click(); pg.wait_for_function("() => !document.querySelector('.masc-msg.lei .bottoni')"); attesa(msg.filter(has_text='Annullato').wait_for, timeout=8000)   # il testo arriva dopo la scrittura sul disco (seSalvato)
    ok(pg.evaluate("!Stato.tutti('task').some(t => t.titolo === 'Comprare pane e Nutella' && !t.deleted)"), 'b «Annulla» toglie il promemoria')
    ok('Annullato' in msg.inner_text() and msg.get_by_role('button').count() == 0, 'b il messaggio dice «Annullato» e i pulsanti spariscono (%s)' % msg.inner_text())
    ok(pg.evaluate("!/Creato|Annullato/.test(document.getElementById('avvisi').textContent)"), 'b nemmeno l\'annullamento passa da un avviso')
    # Modifica apre la scheda del promemoria
    campo.fill('ricordami venerdì alle 9 di ripassare il capitolo 4 di anatomia'); campo.press('Enter')
    pg.wait_for_function("() => Stato.tutti('task').some(t => t.titolo === 'Ripassare il capitolo 4 di anatomia')", timeout=5000)
    pg.locator('.masc-msg.lei').last.get_by_role('button', name='Modifica').click()
    pg.wait_for_selector('.foglio, dialog[open]', timeout=5000)
    ok(pg.evaluate("[...document.querySelectorAll('input')].some(i => i.value === 'Ripassare il capitolo 4 di anatomia')"), 'b «Modifica» apre la scheda del promemoria')
    ok(pg.evaluate("(e => !!e && !e.closest('.masc-chat') && !!e.closest('.foglio, dialog'))(document.elementFromPoint(180, 300))"), 'b la scheda sta sopra la chat di Wind, non dietro')
    ok(not pagina_err, 'nessun errore di pagina (%s)' % pagina_err[:2])
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'ERRORI: %d' % len(err))
