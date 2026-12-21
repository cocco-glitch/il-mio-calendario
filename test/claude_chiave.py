"""Notte 13→14/12/2026 (utente): fornitore Claude con la chiave API dell'utente; chiavi gratuite nascoste per ora.
API di Anthropic simulata (pg.route): nessuna chiamata vera, nessuna spesa.
- con la chiave Claude IA.testo e IA.json vanno a Claude con le intestazioni giuste (x-api-key, anthropic-version, accesso dal browser);
- lo schema JSON diventa output_config.format «stretto»; il revisore cieco (evita) riceve un modello diverso;
- spesa contata da `usage`, tetto giornaliero che ferma le chiamate; 401 → messaggio chiaro; 429 → errore transitorio;
- 21/12 regola dei modelli: gli id stanno solo in MODELLI, uno per famiglia; una scelta salvata di una versione vecchia passa alla nuova della
  stessa famiglia; il revisore evita la famiglia; `schema_enforcement_failed` (HTTP 200, JSON tagliato) si scarta e si richiede senza schema;
- la chiave Claude non entra nelle chiavi copiate su Drive (IA.tutteChiavi) e va via con le chiavi sensibili;
- Altro › Studio e AI: riquadro Claude aperto, chiavi gratuite in una riga chiusa; a 360 px niente scorrimento laterale."""
import glob, json, os, re
from playwright.sync_api import sync_playwright
from comune import servi, attesa

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

viste = []
stato = {'codice': 200, 'schema_ko': False}
def anthropic(route):
    r = route.request
    if r.method == 'OPTIONS':
        route.fulfill(status=204, headers={'access-control-allow-origin': '*', 'access-control-allow-headers': '*', 'access-control-allow-methods': 'POST'}); return
    corpo = json.loads(r.post_data or '{}'); viste.append({'h': dict(r.headers), 'b': corpo})
    cors = {'access-control-allow-origin': '*', 'content-type': 'application/json'}
    if stato['codice'] != 200:
        route.fulfill(status=stato['codice'], headers={**cors, 'retry-after': '7'}, body=json.dumps({'type': 'error', 'error': {'type': 'x', 'message': 'simulato'}})); return
    fmt = (corpo.get('output_config') or {}).get('format')
    testo = json.dumps({'risposta': 'ok', 'n': 3}) if fmt or 'JSON' in (corpo.get('system') or '') else 'ok'
    if stato['schema_ko'] and fmt:   # il JSON tagliato è leggibile apposta: senza guardare stop_reason passerebbe per buono
        route.fulfill(status=200, headers=cors, body=json.dumps({'model': corpo['model'], 'stop_reason': 'schema_enforcement_failed',
            'content': [{'type': 'text', 'text': '{"risposta": "tagliata"}'}], 'usage': {'input_tokens': 1000, 'output_tokens': 500}})); return
    route.fulfill(status=200, headers=cors, body=json.dumps({'model': corpo['model'], 'stop_reason': 'end_turn',
        'content': [{'type': 'thinking', 'thinking': ''}, {'type': 'text', 'text': testo}], 'usage': {'input_tokens': 1000, 'output_tokens': 500}}))

# regola dei modelli: un id per famiglia, scritto in un posto solo
sorg = {f: open(f, encoding='utf-8').read() for f in glob.glob('src/**/*.ts', recursive=True)}
ids = [(os.path.basename(f), i) for f, s in sorg.items() for i in re.findall(r"claude-(?:opus|sonnet|haiku|fable)-\d[\d-]*", s)]
ok(sorted(ids) == [('07-aiclaude.ts', 'claude-haiku-5-5'), ('07-aiclaude.ts', 'claude-opus-5-6'), ('07-aiclaude.ts', 'claude-sonnet-5-6')],
   'id dei modelli scritti una volta sola, in MODELLI (%s)' % sorted(ids))

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT')
    ctx.route('https://api.anthropic.com/**', anthropic)
    ctx.route('https://**/*', lambda r: r.abort() if 'anthropic.com' not in r.request.url and not r.request.url.startswith('http://127.0.0.1') else r.fallback())
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => { Object.keys(IA.tutteChiavi()).forEach(k => IA.impostaChiave(k, '')); localStorage.setItem('imc-claude-chiave', 'sk-ant-prova'); localStorage.removeItem('imc-claude-uso'); }")
    ok(pg.evaluate("IA.unaChiave && IA.claude"), 'con la sola chiave Claude l\'app ha una chiave AI (IA.unaChiave)')

    t = pg.evaluate("IA.testo([{ role: 'system', content: 'Sei un tutor.' }, { role: 'user', content: 'ciao' }], 'veloce').then(x => [x.testo, x.prov, x.modello])")
    ok(t == ['ok', 'claude', 'claude-opus-5-6'], 'IA.testo va a Claude, modello predefinito Opus 5.6 (%s)' % t)
    v = viste[-1]
    ok(v['h'].get('x-api-key') == 'sk-ant-prova' and v['h'].get('anthropic-version') == '2026-10-21' and v['h'].get('anthropic-dangerous-direct-browser-access') == 'true',
       'intestazioni: x-api-key, anthropic-version 2026-10-21, accesso diretto dal browser')
    ok(v['b'].get('system') == 'Sei un tutor.' and v['b']['messages'] == [{'role': 'user', 'content': 'ciao'}], 'system separato, messaggi tradotti')
    ok('temperature' not in v['b'] and v['b']['output_config'].get('effort') == 'low' and v['b'].get('max_tokens') == 16000, 'niente temperature, sforzo basso per «veloce», max_tokens 16000 (%s)' % {k: v['b'].get(k) for k in ('output_config', 'max_tokens')})
    ok(v['b'].get('fallbacks') == 'default' and v['h'].get('anthropic-beta') == 'server-side-fallback-2026-07-01', 'ripiego del server sui rifiuti (fallbacks default)')

    sch = {'type': 'object', 'properties': {'risposta': {'type': 'string'}, 'n': {'type': 'number'}, 'x': {'type': 'object', 'properties': {'y': {'type': 'string'}}}}}
    j = pg.evaluate("s => IA.chiedi([{ role: 'user', content: 'dammi json' }], 'genera', { schema: s, evita: 'claude-opus-5-6' }).then(x => [x.j, x.modello])", sch)
    f = viste[-1]['b']['output_config'].get('format') or {}
    ok(j[0] == {'risposta': 'ok', 'n': 3}, 'IA.chiedi restituisce il JSON (%s)' % j[0])
    ok(f.get('type') == 'json_schema' and f['schema'].get('additionalProperties') is False and f['schema']['required'] == ['risposta', 'n', 'x']
       and f['schema']['properties']['x'].get('additionalProperties') is False, 'schema stretto in output_config.format (oggetti chiusi, campi richiesti)')
    ok(j[1] == 'claude-sonnet-5-6' and viste[-1]['b']['output_config']['effort'] == 'medium', 'revisore cieco: con evita=Opus usa Sonnet 5.6, sforzo medio')

    img = pg.evaluate("IA.testo([{ role: 'user', content: [{ type: 'text', text: 'cosa vedi' }, { type: 'image_url', image_url: { url: 'data:image/png;base64,QUJD' } }] }], 'visione').then(x => x.testo)")
    c = viste[-1]['b']['messages'][0]['content']
    ok(img == 'ok' and c[1] == {'type': 'image', 'source': {'type': 'base64', 'media_type': 'image/png', 'data': 'QUJD'}}, 'immagini data: tradotte in blocchi image base64')

    u = pg.evaluate("JSON.parse(localStorage.getItem('imc-claude-uso'))")
    atteso = 2 * (1000 * 4 + 500 * 20) / 1e6 + (1000 * 2 + 500 * 10) / 1e6   # 2 chiamate Opus (testo, visione) a 4/20 $ e 1 Sonnet a 2/10 $ per milione
    ok(u['chiamate'] == 3 and abs(u['dollari'] - atteso) < 1e-9, 'spesa contata dai token veri e dal listino del modello (%s, attesi %.3f $)' % (u, atteso))

    # 21/12: passaggio di versione
    pg.evaluate("localStorage.setItem('imc-claude-tetto', '5')")
    manda = "o => IA.chiedi([{ role: 'user', content: 'dammi json' }], 'genera', o).then(x => [x.j, x.modello])"
    m = pg.evaluate(manda, {'evita': 'claude-opus-5-5'})
    ok(m[1] == 'claude-sonnet-5-6', 'quiz scritto da un Opus vecchio: il revisore resta di un\'altra famiglia (%s)' % m[1])
    pg.evaluate("localStorage.setItem('imc-claude-modello', 'claude-sonnet-5-5')")
    m = pg.evaluate(manda, {})
    ok(m[1] == 'claude-sonnet-5-6', 'scelta salvata Sonnet 5.5 → Sonnet 5.6, non Opus al doppio del prezzo (%s)' % m[1])
    m = pg.evaluate(manda, {'evita': 'claude-sonnet-5-5'})
    ok(m[1] == 'claude-opus-5-6', 'scrittore Sonnet vecchio: revisore Opus (%s)' % m[1])
    pg.evaluate("localStorage.removeItem('imc-claude-modello')")
    stato['schema_ko'] = True; prima = len(viste); u1 = pg.evaluate("JSON.parse(localStorage.getItem('imc-claude-uso'))")
    m = pg.evaluate(manda, {'schema': sch}); u2 = pg.evaluate("JSON.parse(localStorage.getItem('imc-claude-uso'))"); stato['schema_ko'] = False
    ok(m[0] == {'risposta': 'ok', 'n': 3} and len(viste) - prima == 2 and 'format' not in viste[-1]['b']['output_config'],
       'schema_enforcement_failed: risposta tagliata scartata, seconda richiesta senza schema (%s, %d chiamate)' % (m[0], len(viste) - prima))
    ok(u2['chiamate'] - u1['chiamate'] == 2, 'la risposta scartata conta nella spesa (%d)' % (u2['chiamate'] - u1['chiamate']))

    pg.evaluate("localStorage.setItem('imc-claude-tetto', '0.01')")
    e = pg.evaluate("IA.testo([{ role: 'user', content: 'ancora' }], 'veloce').then(() => '', e => e.message)")
    ok('Tetto di spesa' in e, 'tetto giornaliero raggiunto: la chiamata si ferma prima di partire (%s)' % e[:60])
    pg.evaluate("localStorage.setItem('imc-claude-tetto', '5')")

    stato['codice'] = 401
    e = pg.evaluate("IA.testo([{ role: 'user', content: 'x' }], 'veloce').then(() => '', e => e.message)")
    ok('Chiave Claude non valida' in e, 'chiave rifiutata: messaggio chiaro (%s)' % e[:60])
    stato['codice'] = 429
    e = pg.evaluate("IA.testo([{ role: 'user', content: 'x' }], 'veloce').then(() => null, e => [e.message, !!e.transitorio, e.riprovaIl > Date.now() + 5000])")
    ok(e and e[1] and e[2], 'limite (429): errore transitorio con ora di ripresa da retry-after (%s)' % e)
    stato['codice'] = 200

    ok('claude' not in pg.evaluate("Object.keys(IA.tutteChiavi())"), 'la chiave Claude non entra nelle chiavi copiate su Drive')

    # Altro › Studio e AI
    pg.evaluate("() => { document.body.appendChild(Spiega.sezione()); }")
    pg.get_by_label('Chiave Claude', exact=True).wait_for(timeout=10000)
    ok(pg.locator('details.chiave-claude').get_attribute('open') is not None, 'riquadro Claude aperto in Altro › Studio e AI')
    ok(pg.get_by_label('Modello Claude').locator('option').all_inner_texts() == ['Opus 5.6 · il migliore', 'Sonnet 5.6 · metà costo', 'Haiku 5.5 · economico']
       and 'con Opus 5.6:' in pg.locator('details.chiave-claude').inner_text(), 'menu del modello e costo indicativo con i nomi nuovi')
    ok(all(pg.get_by_role('button', name=a + ' chiave Claude', exact=True).count() >= 1 for a in ('Incolla', 'Salva', 'Prova', 'Elimina')), 'Incolla, Salva, Prova, Elimina')
    ok(pg.locator('#sez-ai details.chiavi-gratuite').get_attribute('open') is None and not pg.get_by_label('Chiave Groq', exact=True).first.is_visible(), 'chiavi gratuite nascoste in una riga chiusa')
    pg.get_by_role('button', name='Prova chiave Claude', exact=True).first.click()
    ok(attesa(lambda: pg.wait_for_function("() => [...document.querySelectorAll('.chiave-claude [aria-live]')].some(e => /funziona/.test(e.textContent))", timeout=10000)), '«Prova» chiama Claude e dice che la chiave funziona')
    ok(not pg.evaluate("document.documentElement.scrollWidth > innerWidth + 1"), 'a 360 px senza scorrimento laterale')
    pg.screenshot(path=os.path.join('test', 'artifacts', 'claude-chiave.png')) if os.path.isdir(os.path.join('test', 'artifacts')) else None

    # privacy: le chiavi sensibili vanno via all'uscita
    pg.evaluate("Privacy && Privacy.pulisciLocalStorage ? Privacy.pulisciLocalStorage(false) : null")
    tolta = pg.evaluate("typeof Privacy !== 'undefined' && Privacy.pulisciLocalStorage ? localStorage.getItem('imc-claude-chiave') : 'salta'")
    ok(tolta in (None, 'salta'), 'all\'uscita dall\'account la chiave Claude va via con le altre chiavi (%s)' % tolta)

    # 21/12 (misura a mezzanotte): il giorno della spesa è quello locale. In UTC il tetto si azzerava all'01:00 di Roma (02:00 d'estate)
    ctx = b.new_context(service_workers='block', locale='it-IT', timezone_id='Europe/Rome'); ctx.route('https://api.anthropic.com/**', anthropic)
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.clock.install(time='2026-12-22T00:30:00+01:00')
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
    prova = """g => { localStorage.setItem('imc-claude-chiave', 'sk-ant-prova'); localStorage.setItem('imc-claude-tetto', '2');
      localStorage.setItem('imc-claude-uso', JSON.stringify({ giorno: g, dollari: 2, chiamate: 9, tin: 0, tout: 0 }));
      return IA.testo([{ role: 'user', content: 'ciao' }], 'veloce').then(() => JSON.parse(localStorage.getItem('imc-claude-uso')).giorno, e => e.message); }"""
    r = pg.evaluate(prova, '2026-12-21')
    ok(r == '2026-12-22', 'alle 00:30 di Roma la spesa di ieri al tetto non ferma più la chiamata, che conta su oggi (%s)' % r[:60])
    r = pg.evaluate(prova, '2026-12-22')
    ok('Tetto di spesa' in r, 'alle 00:30 di Roma il tetto raggiunto oggi ferma la chiamata (%s)' % r[:60])
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'ERRORI: %d' % len(err))
raise SystemExit(1 if err else 0)
