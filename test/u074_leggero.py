"""U-074 (R8, 11/12): redesign del modulo leggero «Scrivi o importa domande» (skill unslop, regole ⭐ del menu e dei tasti multifunzione).
Prima: 22 controlli visibili a 360 px, emoji come icone, export dall'archivio doppione di «I miei quiz».
1. A 360 px: al massimo 7 impostazioni visibili (campi) e 5 azioni (pulsanti), niente scorrimento orizzontale, nessuna emoji.
2. Niente export doppione («Esporta dall'archivio» è in «I miei quiz», 07-crea.ts).
3. «Altre fonti» (tendina) ha le 6 fonti; «Leggi» tenuto premuto (contextmenu) apre 4 scorciatoie, tutte anche nella tendina.
4. Flusso: JSON incollato → «Leggi» → elenco con 1 domanda; il numero sta sul tasto «Salva»; l'accento passa da «Leggi» a «Salva».
5. «Da un appunto…» apre la lista degli appunti; toccandone uno arrivano i completamenti.
6. «Genera con l'AI…» apre un foglio con il numero di domande; senza chiavi compare il prompt per un chatbot.
7. Pagine di riferimento piegate; voci tutorial in ELENCO (07-aiuti.ts) per la tendina e per il tocco prolungato.
Servizi simulati: nessuna chiave AI, rete esterna chiusa, nessun account Google. 360 px."""
import re, sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

JSON_Q = '[{"q":"Quale organello produce ATP nella cellula eucariote?","o":["Mitocondrio","Ribosoma","Lisosoma","Nucleo","Vacuolo"],"e":"Il mitocondrio."}]'
EMOJI = re.compile('[\U0001F300-\U0001FAFF☀-➿⬀-⯿]')
V = 'dialog.visore[open]'

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    chiudi_rete(ctx)
    pg = ctx.new_page(); pg.set_default_timeout(10000); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(BASE + 'index.html'); pg.wait_for_selector('.tabbar')
    pg.evaluate("""() => Appunti.salva(Object.assign(Appunti.nuovo({ titolo: 'Respirazione cellulare',
      testo: 'Il **mitocondrio** produce la maggior parte dell\\'ATP della cellula eucariote.\\nLa **glicolisi** avviene nel citosol e produce due molecole di piruvato.\\nIl **ciclo di Krebs** avviene nella matrice mitocondriale.' }), { creato: '2026-12-01' }))""")
    pg.evaluate("() => CreaQuiz.leggero({})")
    pg.locator(V + ' .pagina.modulo').wait_for()

    # 1. quanti controlli si vedono, scorrimento, emoji
    conta = pg.evaluate("""s => { const d = document.querySelector(s), vis = e => e.checkVisibility() && !e.closest('[hidden]');   // checkVisibility: un <details> chiuso non conta
      return { campi: [...d.querySelectorAll('input, textarea, select')].filter(vis).length,
               azioni: [...d.querySelectorAll('.pagina.modulo button')].filter(vis).length,
               largo: d.querySelector('.pagina.modulo').scrollWidth - d.querySelector('.pagina.modulo').clientWidth,
               alto: d.querySelector('.pagina.modulo').scrollHeight, testo: d.textContent }; }""", V)
    ok(conta['campi'] <= 7, '1: impostazioni visibili ≤ 7 (%d; prima 8 campi su 22 controlli)' % conta['campi'])
    ok(conta['azioni'] <= 5, '1: azioni visibili ≤ 5 (%d; prima 14 pulsanti)' % conta['azioni'])
    ok(conta['largo'] <= 0, '1: nessuno scorrimento orizzontale a 360 px (%d px in più)' % conta['largo'])
    ok(conta['alto'] < 900, '1: il modulo vuoto sta in poco più di uno schermo (%d px; prima 1.649)' % conta['alto'])
    ok(not EMOJI.search(conta['testo']), '1: nessuna emoji usata come icona (%s)' % EMOJI.findall(conta['testo'])[:5])

    # 2. niente export doppione
    ok('Esporta dall' not in conta['testo'] and 'Illusioni di competenza' not in conta['testo'], '2: «Esporta dall\'archivio» tolto dal modulo (resta in «I miei quiz»)')

    # 3. tendina e tocco prolungato
    pg.locator(V + ' .cql-altre').click()
    voci = pg.locator('.tendina-menu [role=menuitem]').all_inner_texts()
    ok(len(voci) == 6 and any('appunto' in v for v in voci) and any('AI' in v for v in voci), '3: «Altre fonti» ha 6 fonti (%s)' % voci)
    pg.keyboard.press('Escape')
    pg.locator(V + ' .cql-leggi').dispatch_event('contextmenu')
    lunghe = pg.locator('.lungo-sfondo [role=menuitem]').all_inner_texts()
    ok(len(lunghe) == 4 and all(any(l.split('\n')[-1].strip().rstrip('…') in v for v in voci) for l in lunghe),
       '3: «Leggi» tenuto premuto: 4 scorciatoie, tutte anche in «Altre fonti» (%s)' % lunghe)
    pg.keyboard.press('Escape'); pg.locator('.lungo-sfondo').wait_for(state='detached')
    pg.wait_for_function("() => performance.now() - lungoAppena > 520")   # 08-lungo.ts: il clic subito dopo il tocco lungo è ignorato

    # 4. flusso JSON → Leggi → elenco → Salva col numero
    salva = pg.locator(V + ' .cql-salva'); leggi = pg.locator(V + ' .cql-leggi')
    ok('neutro' not in leggi.get_attribute('class') and 'neutro' in salva.get_attribute('class'), '4: elenco vuoto: l\'accento è su «Leggi»')
    pg.locator(V + ' textarea[aria-label="Domande in JSON o testo"]').fill(JSON_Q)
    leggi.click()
    pg.wait_for_function("s => /Pronte da salvare: 1/.test(document.querySelector(s).textContent)", arg=V)
    ok(salva.inner_text().strip() == 'Salva 1 domanda e apri', '4: il numero delle pronte è sul tasto (%r)' % salva.inner_text())
    ok('neutro' in leggi.get_attribute('class') and 'neutro' not in salva.get_attribute('class'), '4: con domande pronte l\'accento passa a «Salva»')
    pg.locator(V + ' .cql-domanda input[type=checkbox]').uncheck()
    ok(salva.inner_text().strip() == 'Salva e apri il quiz', '4: togliendo la spunta il numero scende (%r)' % salva.inner_text())
    pg.locator(V + ' .cql-domanda input[type=checkbox]').check()
    ok(pg.locator(V + ' .cql-domanda button[aria-label="Modifica domanda"]').count() == 1, '4: ogni domanda ha la sua «Modifica domanda»')

    # 5. da un appunto
    pg.locator(V + ' .cql-altre').click()
    pg.locator('.tendina-menu [role=menuitem]', has_text='Da un appunto').click()
    pg.locator('.foglio .voce-lista', has_text='Respirazione cellulare').click()
    pg.wait_for_function("s => /completamenti dalle frasi chiave/.test(document.querySelector(s).textContent)", arg=V)
    n = pg.locator(V + ' .cql-domanda').count()
    ok(n > 1, '5: «Da un appunto…» aggiunge i completamenti dell\'appunto (%d domande in elenco)' % n)

    # 6. AI senza chiavi: foglio col numero, poi il prompt per un chatbot
    pg.locator(V + ' .cql-altre').click()
    pg.locator('.tendina-menu [role=menuitem]', has_text='AI').click()
    pg.locator('.foglio input[type=number]').fill('8')
    pg.locator('.foglio button', has_text='Genera domande').click()
    pg.locator(V + ' button', has_text='Copia il prompt').wait_for()
    ok('chatbot' in pg.inner_text(V + ' .qz-neuro'), '6: senza chiavi il foglio AI porta al prompt per un chatbot')

    # 7. pagine piegate, tutorial
    ok(pg.evaluate("s => !document.querySelector(s + ' details.cql-pagine').open", V), '7: «Pagine di riferimento» piegate')
    pg.evaluate("() => caricaChunk('aiuti.js', () => typeof Aiuti !== 'undefined')")
    pg.wait_for_function("() => typeof Aiuti !== 'undefined'")
    pg.evaluate("() => Aiuti.uno('lungoleggi', true)")
    pg.locator('.aiuto').wait_for()
    ok('Tieni premuto' in pg.inner_text('.aiuto'), '7: tutorial «Tieni premuto» ancorato a «Leggi»')

    # salvataggio con la materia
    pg.evaluate("() => document.querySelectorAll('.aiuto').forEach(x => x.remove())")
    pg.locator(V + ' .cql-campo', has_text='Materia').locator('input').fill('Biologia')
    salva.click()
    pg.wait_for_function("() => Stato.tutti('qcreato').length === 1")
    r = pg.evaluate("() => { const r = Stato.tutti('qcreato')[0]; return { m: r.materia, n: r.domande.length }; }")
    ok(r['m'] == 'Biologia' and r['n'] == n, '4: «Salva» salva le %d domande spuntate con la materia (%s)' % (n, r))
    ok(not pagina_err, 'nessun errore JS: %s' % pagina_err[:3])
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
sys.exit(1 if err else 0)
