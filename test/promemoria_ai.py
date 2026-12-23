"""15/12/2026 (utente, voce 113 dell'handoff; scheda docs/scouting/2026-12-15-promemoria-eventi-ai.md): promemoria ed eventi
li interpreta Claude, non il riconoscitore locale. Decisioni dell'utente: conferma solo se le due letture discordano; nella PWA
l'AI solo con la chiave Claude; riserva locale dopo 5 s. Chromium 360 px, nessuna AI vera, nessuna spesa:
- A PWA, API Anthropic simulata (ctx.route): senza chiave → locale, 0 chiamate; con la chiave → una chiamata all'interprete
  dell'assistente (Assistente.leggi), vale il titolo di Claude; date uguali → creato subito; date diverse → scelta con un tocco
  (Claude in testa, scelta locale = lezione in MemoriaIA); data passata → scelta; nessuna risposta in 5 s, risposta senza
  evento o rete assente → lettura locale «(senza AI)»; più cose nella frase → foglio a caselle, nulla creato da solo;
  Wind usa la stessa lettura; «creami un promemoria…» (assistente) passa anche lui da Claude.
- B artefatto (dist-artefatto/) con `sample` finto del visore: stessa lettura, livello «rapide», nessuna chiave.
Frasi di ambiti diversi (anatomia, statistica, storia, chimica, vita quotidiana): il confronto è fra campi, non fra parole."""
import json, os, subprocess, time
from playwright.sync_api import sync_playwright
from comune import servi, MASCOTTE_SPENTA, wind, FERMA

RAD = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True)   # dist-artefatto/ fatta qui, come ponte_dati: in CI i gruppi non garantiscono l'ordine
srv1, base1 = servi(os.path.join(RAD, 'dist'))
srv2, base2 = servi(os.path.join(RAD, 'dist-artefatto'))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

# oggi è martedì 15/12/2026, 9:00 (Europe/Rome)
OGGI, DOMANI, DOPODOMANI = '2026-12-15', '2026-12-16', '2026-12-17'
viste, sospese = [], []
stato = {'j': None, 'muta': False}
def anthropic(route):
    r = route.request
    cors = {'access-control-allow-origin': '*', 'access-control-allow-headers': '*', 'content-type': 'application/json'}
    if r.method == 'OPTIONS': route.fulfill(status=204, headers=cors); return
    corpo = json.loads(r.post_data or '{}'); viste.append(corpo)
    if stato['muta']: sospese.append(route); return   # Claude che non risponde: la richiesta resta appesa
    route.fulfill(status=200, headers=cors, body=json.dumps({'model': corpo['model'], 'stop_reason': 'end_turn',
        'content': [{'type': 'text', 'text': json.dumps(stato['j'])}], 'usage': {'input_tokens': 900, 'output_tokens': 60}}))

TASK = "t => Stato.tutti('task').filter(x => !x.deleted && x.titolo.includes(t)).map(x => [x.titolo, x.scadenza || ''])"
EV = "t => Stato.tutti('evento').filter(x => !x.deleted && x.titolo.includes(t)).map(x => [x.titolo, x.inizio])"

def campo(pg, frase):
    pg.locator('input.rapido').first.fill(frase); pg.locator('input.rapido').first.press('Enter')

def ultimo_utente(c):
    m = c['messages'][-1]['content']
    return m if isinstance(m, str) else ' '.join(x.get('text', '') for x in m)

with sync_playwright() as p:
    b = p.chromium.launch()
    # ---------------- A: PWA ----------------
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    ctx.route('https://api.anthropic.com/**', anthropic)
    ctx.add_init_script(MASCOTTE_SPENTA)
    pg = ctx.new_page(); perr = []; pg.on('pageerror', lambda e: perr.append(str(e)))
    pg.clock.install(time='2026-12-15T09:00:00+01:00')
    pg.goto(base1 + 'index.html'); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => { document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove()); Object.keys(IA.tutteChiavi()).forEach(k => IA.impostaChiave(k, '')); localStorage.removeItem('imc-claude-chiave'); vai('oggi'); }")
    pg.wait_for_selector('input.rapido')

    # 0. 16/12 (voce 116): verbi di comando ovunque; nomi e domande solo in testa (frasi di materie diverse)
    CASI_R = [('domani alle 9 lezione di anatomia', True), ('giovedì alle 15 laboratorio di chimica e quiz di gruppo', True),
              ('venerdì alle 10 ritiro carte del tirocinio', True), ('sabato alle 11 lezione di storia moderna', True),
              ('lezione di statistica domani alle 9', False), ('quiz di fisiologia domani alle 9', False),
              ('domani crea un quiz sulle leve', False), ('cerca gli appunti di biologia di domani', False), ('dove sono i promemoria di domani?', False)]
    for f, atteso in CASI_R:
        ok(pg.evaluate("f => Assistente.eRapida(f)", f) == atteso, 'eRapida «%s» → %s' % (f, atteso))

    # 1. senza chiave: il locale, subito, nessuna chiamata
    campo(pg, 'ricordami domani alle 16:30 di comprare pane PA1')
    pg.wait_for_function("t => Stato.tutti('task').some(x => x.titolo.includes(t))", arg='PA1', timeout=5000)
    t = pg.evaluate(TASK, 'PA1')
    ok(t == [['Comprare pane PA1', DOMANI + 'T16:30']] and not viste, 'senza chiave Claude: lettura locale, nessuna chiamata (%s)' % t)
    ok('(senza AI)' not in pg.evaluate("document.body.innerText"), 'senza chiave non si dice «senza AI» (è il modo normale)')

    pg.evaluate("localStorage.setItem('imc-claude-chiave', 'sk-ant-prova')")
    # 2. date uguali: vale Claude, creato subito; la chiamata è quella dell'interprete dell'assistente
    stato['j'] = {'azioni': [{'tipo': 'promemoria', 'titolo': 'Ripassare il plesso brachiale PA2', 'data': DOMANI, 'ora': '09:00'}]}
    campo(pg, 'mettimi un promemoria per domani alle 9 che devo ripassare il plesso brachiale PA2')
    pg.wait_for_function("t => Stato.tutti('task').some(x => x.titolo.includes(t))", arg='PA2', timeout=8000)
    t = pg.evaluate(TASK, 'PA2'); c = viste[-1]
    ok(t == [['Ripassare il plesso brachiale PA2', DOMANI + 'T09:00']], 'date uguali: creato subito con la lettura di Claude (%s)' % t)
    ok(len(viste) == 1 and 'Trasforma la richiesta in AZIONI JSON' in json.dumps(c, ensure_ascii=False) and 'plesso brachiale PA2' in ultimo_utente(c),
       'una sola chiamata, con l\'interprete dell\'assistente e la frase dell\'utente')
    ok('Oggi è ' + OGGI in json.dumps(c, ensure_ascii=False) and 'Europe/Rome' in json.dumps(c, ensure_ascii=False), 'nel prompt la data di oggi e il fuso (il modello copia, non calcola)')
    car = len(json.dumps(c.get('system', ''), ensure_ascii=False)) + len(json.dumps(c['messages'], ensure_ascii=False))
    print('  i   PWA: modello %s, prompt dell\'interprete %d caratteri (~%d token)' % (c['model'], car, car / 3.5))
    ok(c['model'] == 'claude-haiku-5-5' and pg.evaluate("localStorage.getItem('imc-claude-modello')") in (None, '', 'claude-opus-5-6'),
       '16/12 voce 116: l\'interprete usa Haiku 5.5 anche se il modello scelto è Opus (%s)' % c['model'])
    pg.wait_for_selector('.avviso', timeout=3000)
    ok('Creato:' in pg.locator('.avviso').last.inner_text() and 'senza AI' not in pg.locator('.avviso').last.inner_text(), 'avviso «Creato: …» con Annulla e Modifica come prima')

    # 3. date diverse: scelta con un tocco, Claude in testa; si sceglie Claude
    stato['j'] = {'azioni': [{'tipo': 'evento', 'titolo': 'Esame di statistica PA3', 'data': DOPODOMANI, 'inizio': '10:00'}]}
    campo(pg, 'domani alle 10 esame di statistica PA3')
    pg.wait_for_selector('dialog.dialogo-sfondo[open]', timeout=8000)
    dl = pg.locator('dialog.dialogo-sfondo[open]')
    bt = dl.locator('button').all_inner_texts()
    ok('non coincidono' in dl.inner_text() and 'Claude · ' in bt[0] and '17 dicembre' in bt[0] and bt[1].startswith('Lettura veloce · ') and '16 dicembre' in bt[1] and 'Annulla' in bt[-1] and not pg.evaluate(EV, 'PA3'),
       'date diverse: nulla creato, scelta con Claude in testa (%s)' % bt)
    ok(pg.evaluate("document.documentElement.scrollWidth") <= 360 and dl.locator('.dialogo').bounding_box()['width'] <= 360, '360 px: la scelta sta nello schermo')
    pg.wait_for_function("() => [...document.querySelectorAll('dialog.dialogo-sfondo[open], dialog.dialogo-sfondo[open] .dialogo')].every(e => getComputedStyle(e).opacity === '1' && e.getAnimations().every(" + FERMA + "))", timeout=3000)
    pg.screenshot(path=os.path.join(RAD, 'test', 'artifacts', 'promemoria_ai_scelta.png'))
    dl.locator('button').first.click()
    pg.wait_for_function("t => Stato.tutti('evento').some(x => x.titolo.includes(t))", arg='PA3', timeout=5000)
    ok(pg.evaluate(EV, 'PA3') == [['Esame di statistica PA3', DOPODOMANI + 'T10:00']], 'scelta Claude: evento del giorno di Claude (%s)' % pg.evaluate(EV, 'PA3'))

    # 4. date diverse, si sceglie la lettura locale: vale quella, e diventa una lezione per l'AI
    stato['j'] = {'azioni': [{'tipo': 'promemoria', 'titolo': 'Studiare la Rivoluzione francese PA4', 'data': DOPODOMANI}]}
    campo(pg, 'ricordami domani di studiare la Rivoluzione francese PA4')
    pg.wait_for_selector('dialog.dialogo-sfondo[open]', timeout=8000)
    pg.locator('dialog.dialogo-sfondo[open] button').nth(1).click()
    pg.wait_for_function("t => Stato.tutti('task').some(x => x.titolo.includes(t))", arg='PA4', timeout=5000)
    t = pg.evaluate(TASK, 'PA4')
    ok(len(t) == 1 and t[0][1].startswith(DOMANI), 'scelta locale: vale la data letta in locale (%s)' % t)
    ok('PA4' in pg.evaluate("JSON.stringify(Stato.tutti('memoriaia').filter(x => !x.deleted))") or 'PA4' in pg.evaluate("MemoriaIA.linee('assistente', 20)"),
       'la scelta locale resta come lezione per l\'interprete (MemoriaIA)')

    # 5. Claude dà una data passata: si chiede, anche se il locale non ha una data
    stato['j'] = {'azioni': [{'tipo': 'promemoria', 'titolo': 'Comprare il reagente PA5', 'data': '2025-12-16'}]}
    campo(pg, 'ricordami di comprare il reagente di chimica PA5')
    pg.wait_for_selector('dialog.dialogo-sfondo[open]', timeout=8000)
    ok('non coincidono' in pg.locator('dialog.dialogo-sfondo[open]').inner_text(), 'data passata da Claude: si chiede')
    pg.locator('dialog.dialogo-sfondo[open] button', has_text='Annulla').click()
    pg.wait_for_selector('dialog.dialogo-sfondo[open]', state='detached', timeout=3000)
    ok(not pg.evaluate(TASK, 'PA5'), 'Annulla nella scelta: nulla creato')

    # 6. Claude non risponde in 5 s: lettura locale, detta
    stato['muta'] = True
    t0 = time.time(); campo(pg, 'venerdì alle 18 palestra PA6')
    pg.wait_for_function("t => Stato.tutti('evento').some(x => x.titolo.includes(t))", arg='PA6', timeout=9000); dt = time.time() - t0
    ok(4.5 <= dt <= 8 and pg.evaluate(EV, 'PA6') == [['Palestra PA6', '2026-12-18T18:00']], 'nessuna risposta: dopo ~5 s la lettura locale (%.1f s, %s)' % (dt, pg.evaluate(EV, 'PA6')))
    ok('(senza AI)' in pg.locator('.avviso').last.inner_text(), 'l\'avviso dice «(senza AI)»')
    for r in sospese: r.abort()
    sospese.clear(); stato['muta'] = False

    # 7. Claude risponde solo a parole: prima creava dalla lettura locale, anche per «cancella tutto quello che ho domani». Ora mostra la risposta e chiede: un evento vero costa un tocco
    stato['j'] = {'azioni': [{'tipo': 'risposta', 'testo': 'Non ho capito.'}]}
    campo(pg, 'domani alle 15 dentista PA7'); pg.get_by_text('Claude risponde').wait_for(timeout=8000)
    ok(pg.evaluate(EV, 'PA7') == [] and 'Non ho capito.' in pg.inner_text('.dialogo'), 'solo parole: mostra la risposta, non crea')
    pg.get_by_role('button', name='Crea l’evento').click(); pg.wait_for_function("t => Stato.tutti('evento').some(x => x.titolo.includes(t))", arg='PA7', timeout=8000)
    ok(pg.evaluate(EV, 'PA7') == [['Dentista PA7', DOMANI + 'T15:00']], '«Crea l’evento»: la lettura locale (%s)' % pg.evaluate(EV, 'PA7'))
    stato['j'] = {'azioni': [{'tipo': 'risposta', 'testo': 'Apri l’evento e scegli Elimina.'}]}; n0 = pg.evaluate("Stato.tutti('evento').length + Stato.tutti('task').length")
    campo(pg, 'aggiungi una nota alla riunione di giovedì'); pg.get_by_text('Claude risponde').wait_for(timeout=8000); pg.keyboard.press('Escape'); pg.wait_for_selector('.dialogo', state='detached')
    ok(pg.evaluate("Stato.tutti('evento').length + Stato.tutti('task').length") == n0, 'una modifica che la regola locale non riconosce: con Claude non crea niente')
    stato['j'] = {'azioni': []}; campo(pg, 'domani alle 16 parrucchiere PA7C'); pg.wait_for_function("t => Stato.tutti('evento').some(x => x.titolo.includes(t))", arg='PA7C', timeout=8000); ok(len(pg.evaluate(EV, 'PA7C')) == 1, 'nessuna risposta utile: lettura locale come prima')

    # 7b. 16/12 (voce 116): Claude legge un'azione che non è un evento → decide lui, nel foglio; niente evento dal locale
    n0 = pg.evaluate("Stato.tutti('evento').length + Stato.tutti('task').length")
    stato['j'] = {'azioni': [{'tipo': 'quiz', 'argomento': 'Ciclo di Krebs PA7B'}]}
    campo(pg, 'domani alle 18 ripasso con quiz sul ciclo di Krebs PA7B')
    pg.locator('.foglio', has_text='Assistente').first.wait_for(timeout=8000)
    ok('Krebs PA7B' in pg.locator('.foglio', has_text='Assistente').first.inner_text() and pg.evaluate("Stato.tutti('evento').length + Stato.tutti('task').length") == n0,
       'Claude legge un quiz: foglio dell\'assistente, nessun evento creato dal locale')
    pg.keyboard.press('Escape'); pg.wait_for_selector('.foglio', state='detached', timeout=3000)

    # 8. più cose nella frase secondo Claude: foglio a caselle, nulla creato da solo
    stato['j'] = {'azioni': [{'tipo': 'promemoria', 'titolo': 'Stampare gli appunti PA8', 'data': DOMANI}, {'tipo': 'promemoria', 'titolo': 'Chiamare il tutor PA8', 'data': DOMANI}]}
    campo(pg, 'domani stampare gli appunti PA8 poi chiamare il tutor')
    pg.locator('.foglio', has_text='Assistente').first.wait_for(timeout=8000)
    f = pg.locator('.foglio', has_text='Assistente').first.inner_text()
    ok('Stampare gli appunti PA8' in f and 'Chiamare il tutor PA8' in f and not pg.evaluate(TASK, 'PA8'), 'più cose: foglio a caselle, nulla creato prima di «Fai»')
    pg.locator('.foglio .btn-testo.forte', has_text='Fai').click()
    pg.wait_for_function("t => Stato.tutti('task').filter(x => x.titolo.includes(t)).length === 2", arg='PA8', timeout=5000)
    ok(len(pg.evaluate(TASK, 'PA8')) == 2, '«Fai»: due promemoria')

    # 9. rete assente: lettura locale, nessuna chiamata
    n0 = len(viste); ctx.set_offline(True)
    campo(pg, 'sabato alle 11 seminario di storia PA9')
    pg.wait_for_function("t => Stato.tutti('evento').some(x => x.titolo.includes(t))", arg='PA9', timeout=5000)
    ok(len(viste) == n0 and pg.evaluate(EV, 'PA9') == [['Seminario di storia PA9', '2026-12-19T11:00']], 'senza rete: lettura locale, nessuna chiamata')
    ctx.set_offline(False)

    # 10. assistente: «creami un promemoria…» passa anche lui da Claude (prima la lettura locale e basta)
    n0 = len(viste)
    stato['j'] = {'azioni': [{'tipo': 'promemoria', 'titolo': 'Chiamare Luca PA10', 'data': DOMANI, 'ora': '10:00'}]}
    campo(pg, 'creami un promemoria per domani alle 10 di chiamare Luca PA10')
    pg.locator('.foglio', has_text='Assistente').first.wait_for(timeout=8000)
    ok(len(viste) == n0 + 1 and 'Chiamare Luca PA10' in pg.locator('.foglio', has_text='Assistente').first.inner_text(), 'assistente: la frase va a Claude e il foglio mostra la sua lettura')
    pg.locator('.foglio .btn-testo.forte', has_text='Fai').click()
    pg.wait_for_function("t => Stato.tutti('task').some(x => x.titolo.includes(t))", arg='PA10', timeout=5000)

    # 11. Wind: stessa lettura di Claude, conferma nel messaggio
    pg.evaluate("localStorage.setItem('imc-mascotte', '1')"); pg.reload(); wind(pg)
    pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
    wind(pg).click(); pg.wait_for_selector('.masc-chat', timeout=5000)
    n0 = len(viste)
    stato['j'] = {'azioni': [{'tipo': 'promemoria', 'titolo': 'Portare il camice in laboratorio PA11', 'data': DOMANI, 'ora': '08:00'}]}
    pg.get_by_label('Messaggio per la mascotte').fill('ricordami domani alle 8 che devo portare il camice in laboratorio PA11'); pg.keyboard.press('Enter')
    pg.wait_for_function("() => /^Fatto/.test([...document.querySelectorAll('.masc-msg.lei')].pop().textContent)", timeout=8000)
    m = pg.evaluate("[...document.querySelectorAll('.masc-msg.lei')].pop().textContent")
    ok(len(viste) == n0 + 1 and 'Trasforma la richiesta in AZIONI JSON' in json.dumps(viste[-1], ensure_ascii=False) and 'Sei Wind' not in json.dumps(viste[-1], ensure_ascii=False),
       'Wind: una chiamata all\'interprete dell\'assistente, non al prompt lungo di Wind')
    ok('Portare il camice in laboratorio PA11' in m and 'Annulla' in m and 'Modifica' in m and pg.evaluate(TASK, 'PA11') == [['Portare il camice in laboratorio PA11', DOMANI + 'T08:00']],
       'Wind: «Fatto: …» con il titolo di Claude, Annulla e Modifica (%s)' % m[:90])
    ok(pg.evaluate("document.documentElement.scrollWidth") <= 360, '360 px: nessuno scorrimento laterale in Wind')
    pg.screenshot(path=os.path.join(RAD, 'test', 'artifacts', 'promemoria_ai_wind.png'))
    ok(not perr, 'PWA: nessun errore di pagina (%s)' % perr[:2])
    ctx.close()

    # ---------------- B: artefatto, `sample` finto del visore ----------------
    SAMPLE = """window.__chiamate = []; window.claude = { use: async c => c !== 'sample' ? null : async (turni, o) => {
      window.__chiamate.push({ turni, tier: o.modelTier }); await new Promise(r => setTimeout(r, 300));
      return { text: JSON.stringify({ azioni: [{ tipo: 'promemoria', titolo: 'Consegnare la relazione di chimica PB1', data: '%s', ora: '14:00' }] }), modelTierApplied: o.modelTier, modelApplied: null }; } };""" % DOMANI
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    ctx.add_init_script(SAMPLE); ctx.add_init_script(MASCOTTE_SPENTA)
    pg = ctx.new_page(); perr = []; pg.on('pageerror', lambda e: perr.append(str(e)))
    pg.clock.install(time='2026-12-15T09:00:00+01:00')
    pg.goto(base2 + 'index.html'); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => { document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove()); vai('oggi'); }"); pg.wait_for_selector('input.rapido')
    ok(pg.evaluate("IA.claude && !localStorage.getItem('imc-claude-chiave')"), 'artefatto: Claude c\'è senza chiave (sample del visore)')
    campo(pg, 'domani alle 14 consegnare la relazione di chimica PB1')
    ok(pg.locator('.rapido-anteprima').first.inner_text() == 'Claude legge…', 'in attesa: «Claude legge…» sotto il campo')
    pg.wait_for_function("t => Stato.tutti('task').some(x => x.titolo.includes(t))", arg='PB1', timeout=8000)
    ch = pg.evaluate("window.__chiamate.map(c => ({ tier: c.tier, n: JSON.stringify(c.turni).length, frase: JSON.stringify(c.turni).includes('relazione di chimica PB1') }))")
    ok(pg.evaluate(TASK, 'PB1') == [['Consegnare la relazione di chimica PB1', DOMANI + 'T14:00']], 'artefatto: promemoria letto da Claude (%s)' % pg.evaluate(TASK, 'PB1'))
    ok(len(ch) == 1 and ch[0]['frase'] and ch[0]['tier'] in ('quick', 'default'), 'artefatto: una chiamata `sample`, livello delle risposte rapide (%s)' % ch)
    print('  i   prompt dell\'interprete: %d caratteri (~%d token)' % (ch[0]['n'], ch[0]['n'] / 3.5) if ch else '')
    ok(not perr, 'artefatto: nessun errore di pagina (%s)' % perr[:2])
    b.close()

print('PROMEMORIA AI: %d controlli falliti' % len(err) if err else 'TUTTO OK promemoria AI')
raise SystemExit(1 if err else 0)
