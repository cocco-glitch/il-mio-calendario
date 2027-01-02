# Test Fase 4: aggiunta rapida, .ics, specchio Google Calendar, aspetto e barra (preset tolti il 19/12).
import re, os, sys, http.server, threading, functools, json
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, MASCOTTE_SPENTA, attesa, accedi
RADICE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')
http.server.SimpleHTTPRequestHandler.protocol_version = 'HTTP/1.1'   # Windows: con HTTP/1.0 la chiusura del socket a volte tronca app.js (ERR_CONNECTION_RESET)
srv, _ = servi(RADICE)
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
URL = ruolo_url(URL, 'owner')  # K-12: proprietario locale esplicito (senza ?ruolo=owner la prova locale gira come utente qualunque)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
FINTO = r"""
window.__gc = { cal: null, ev: {}, log: [] };
window.google = { accounts: { oauth2: { initTokenClient: () => (window.__gsiPronto = true, { requestAccessToken(o) { window.__scope = o && o.scope; setTimeout(() => this.callback({ access_token: 'tok', expires_in: 3600 }), 0); } }), revoke() {} } } };
const _f = window.fetch.bind(window);
window.fetch = async (url, opz = {}) => {
  const u = new URL(url, location.href); if (u.origin === location.origin) return _f(url, opz);
  const j = (o, st = 200) => new Response(JSON.stringify(o), { status: st, headers: { 'content-type': 'application/json' } });
  if (u.pathname.endsWith('/userinfo')) return j({ email: 'proprietario@example.com' });
  if (u.hostname === 'www.googleapis.com' && u.pathname.startsWith('/calendar/')) {
    const G = window.__gc, m = opz.method || 'GET'; G.log.push(m + ' ' + u.pathname);
    if (u.pathname.endsWith('/calendars') && m === 'POST') { G.cal = 'cal1'; return j({ id: 'cal1' }); }
    if (/\/calendars\/[^/]+$/.test(u.pathname)) return G.cal ? j({ id: G.cal }) : j({}, 404);
    const mm = u.pathname.match(/\/events\/?([^/]*)$/), id = mm[1];
    if (m === 'PUT') { if (!G.ev[id]) return j({}, 404); G.ev[id] = JSON.parse(opz.body); return j(G.ev[id]); }
    if (m === 'POST') { const b = JSON.parse(opz.body); G.ev[b.id] = b; return j(b); }
    if (m === 'DELETE') { if (!G.ev[id]) return j({}, 404); delete G.ev[id]; return new Response(null, { status: 204 }); }
  }
  if (u.searchParams.get('alt') === 'media') return new Response('{"records":[]}', { headers: { 'content-type': 'application/json' } });
  if (u.pathname.startsWith('/upload/')) return j({ id: 'up1' });
  if (opz.method === 'POST') return j({ id: 'c' + Math.random() });
  return j({ files: [] });
};
"""
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(bypass_csp=True, viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='it-IT', timezone_id='Europe/Rome', color_scheme='dark')
    ctx.route('**/accounts.google.com/**', lambda r: r.fulfill(status=200, content_type='application/javascript', body='//'))
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.add_init_script(MASCOTTE_SPENTA)   # 15/12: il campo di Oggi c'è con la mascotte spenta
    pg.clock.install(time='2026-11-11T09:00:00+01:00')   # mercoledì 11/11/2026
    pg.add_init_script(FINTO); pg.goto(URL); pg.wait_for_selector('.tabbar')
    I = lambda f: pg.evaluate("(() => { const r = interpreta(%s); return r && { tipo: r.tipo, titolo: r.titolo, g: ymd(r.giorno), ora: r.ora, fine: r.fine, tutto: r.tuttoIlGiorno, rr: r.rrule, cat: r.categoriaId }; })()" % json.dumps(f))
    c = [
      ('domani 15-17 Chimica 3.1', dict(tipo='evento', titolo='Chimica 3.1', g='2026-11-12', ora=[15, 0], fine=[17, 0], tutto=False, cat='cat-studio')),
      ('ogni lunedì 9 palestra', dict(titolo='Palestra', g='2026-11-16', ora=[9, 0], rr={'freq': 'W', 'interval': 1, 'byday': [0]})),
      ('ven 18:30 cena da Marco', dict(titolo='Cena da Marco', g='2026-11-13', ora=[18, 30], fine=None)),
      ('12/11 tutto il giorno gita', dict(titolo='Gita', g='2026-11-12', tutto=True)),
      ('ricorda lunedì alle 10 chiamare il medico', dict(tipo='task', titolo='Chiamare il medico', g='2026-11-16', ora=[10, 0])),
      ('dalle 9 alle 10:30 ripasso fisica', dict(titolo='Ripasso fisica', g='2026-11-11', ora=[9, 0], fine=[10, 30], cat='cat-studio')),
      ('ogni giorno 7:30 corsa fino al 30/11', dict(titolo='Corsa', ora=[7, 30], rr={'freq': 'D', 'interval': 1, 'until': '2026-11-30'})),
      ('3 dicembre esame fisica', dict(titolo='Esame fisica', g='2026-12-03', tutto=True)),
      ('ogni martedì e giovedì 18-19 inglese', dict(titolo='Inglese', g='2026-11-12', ora=[18, 0], rr={'freq': 'W', 'interval': 1, 'byday': [1, 3]})),
    ]
    for frase, att in c:
        r = I(frase); bad = {k: (r or {}).get(k) for k, v in att.items() if (r or {}).get(k) != v}
        ok(not bad, 'rapido «%s»%s' % (frase, '' if not bad else ' → diverso: %s' % bad))
    # campo rapido nell'interfaccia
    # la pagina Oggi si ridisegna quando finisce di caricare il piano: se il campo viene sostituito dopo il fill, riscrivo
    pg.wait_for_function("() => (!!Studio.pkPiano())")
    for _ in range(3):
        pg.fill('.rapido-box .rapido', 'domani 15-17 Chimica 3.1')
        if attesa(lambda: pg.wait_for_function("() => (document.querySelector('.rapido-anteprima') || {}).textContent?.includes('12 novembre')", timeout=3000)): break
    # R15 U-122: prima bastava «12 novembre» nel testo; ora l'anteprima intera (tipo, titolo, giorno, orario, categoria)
    ap = pg.inner_text('.rapido-anteprima').strip()
    ok(ap == 'Evento: «Chimica 3.1» — Giovedì 12 novembre · 15:00–17:00 · Studio', 'anteprima: ' + ap)
    pg.press('.rapido-box .rapido', 'Enter')
    attesa(lambda: pg.wait_for_function("() => (Stato.tutti('evento').some(e => e.titolo === 'Chimica 3.1'))", timeout=5000))
    ok(pg.evaluate("Stato.tutti('evento').some(e => e.titolo === 'Chimica 3.1' && e.inizio === '2026-11-12T15:00' && e.fine === '2026-11-12T17:00')"), 'evento creato dal campo rapido')
    pg.screenshot(path='test/30-rapido.png')
    # ICS: esporta e reimporta (andata/ritorno)
    pg.evaluate("Stato.salva({id:'11111111-2222-4333-8444-555555555555',type:'evento',updatedAt:0,titolo:'Palestra, pesi; gambe',inizio:'2026-11-16T09:00',fine:'2026-11-16T10:00',tuttoIlGiorno:false,rrule:{freq:'W',interval:1,byday:[0,3],until:'2026-12-31'},exdate:['2026-11-23'],promemoria:[30],luogo:'Via Roma 1'})")
    pg.evaluate("caricaChunk('ics.js', () => typeof importaIcs !== 'undefined')")   # 08/12 (U-013): .ics nel chunk su richiesta
    ics = pg.evaluate("esportaIcs()").replace("\r\n ", "")
    ok('RRULE:FREQ=WEEKLY;INTERVAL=1;BYDAY=MO,TH;UNTIL=20261231T225959Z' in ics and 'EXDATE;TZID=Europe/Rome:20261123T090000' in ics and 'SUMMARY:Palestra\\, pesi\; gambe' in ics, 'esportazione .ics con ricorrenza, eccezione ed escape')
    pg.evaluate("Stato.elimina('11111111-2222-4333-8444-555555555555')")
    n = pg.evaluate("importaIcs(esportaIcs.toString() && %s)" % json.dumps(ics))
    r = pg.evaluate("Stato.prendi('11111111-2222-4333-8444-555555555555') || Stato.rec.get('11111111-2222-4333-8444-555555555555')")
    ok(r and r['titolo'] == 'Palestra, pesi; gambe' and r['rrule']['byday'] == [0, 3] and r['exdate'] == ['2026-11-23'] and r['promemoria'] == [30] and r['inizio'] == '2026-11-16T09:00', 'reimportazione .ics identica: %s' % (r and {k: r[k] for k in ['titolo', 'inizio', 'rrule', 'exdate', 'promemoria']}))
    n2 = pg.evaluate("importaIcs(%s)" % json.dumps(ics)); ok(pg.evaluate("Stato.tutti('evento').filter(e => e.titolo.startsWith('Palestra,')).length") == 1, 'reimportare non duplica')
    gics = "BEGIN:VCALENDAR\nBEGIN:VEVENT\nUID:abc@google.com\nDTSTART:20261120T140000Z\nDTEND:20261120T150000Z\nSUMMARY:Da Google\nEND:VEVENT\nBEGIN:VEVENT\nUID:xyz\nDTSTART;VALUE=DATE:20261125\nDTEND;VALUE=DATE:20261126\nSUMMARY:Tutto il giorno\nEND:VEVENT\nEND:VCALENDAR"
    pg.evaluate("importaIcs(%s)" % json.dumps(gics))
    ok(pg.evaluate("(() => { const a = Stato.tutti('evento').find(e => e.titolo === 'Da Google'), b = Stato.tutti('evento').find(e => e.titolo === 'Tutto il giorno'); return a.inizio === '2026-11-20T15:00' && b.tuttoIlGiorno && b.inizio === '2026-11-25T00:00' && b.fine === '2026-11-25T23:59'; })()"), '.ics di Google: ora UTC → Roma, tutto il giorno corretto')
    # Specchio Google Calendar
    accedi(pg); pg.wait_for_function("() => Drive.pronto && !!Drive.stato.email")   # 23/12: il token non basta, senza l'account non parte niente
    pg.evaluate("(() => { const i = imp(); i.gcal = true; Stato.salva(i); })()")
    ok('calendar.app.created' in pg.evaluate("scopeAttuale()"), 'permesso Calendar richiesto solo con lo specchio attivo')
    n = pg.evaluate("GCal.allinea(true)")
    G = pg.evaluate("window.__gc")
    ok(G['cal'] == 'cal1' and n == len(G['ev']) and n >= 4, 'calendario dedicato creato e %d eventi copiati' % n)
    e = G['ev'].get(pg.evaluate("Stato.tutti('evento').find(e => e.titolo === 'Chimica 3.1').id.replace(/-/g,'')"))
    ok(e and e['start']['dateTime'] == '2026-11-12T15:00:00' and e['start']['timeZone'] == 'Europe/Rome' and e['reminders']['overrides'] == [{'method': 'popup', 'minutes': 30}], 'evento con orario e notifica 30 min')
    pg.evaluate("Stato.salva({id:'tt1',type:'task',updatedAt:0,titolo:'Pagare bolletta',priorita:0,fatto:false,scadenza:'2026-11-14T10:00'})")
    pg.evaluate("GCal.allinea()"); ok(pg.evaluate("!!window.__gc.ev['tt1'.padEnd(5,'0')] || Object.values(window.__gc.ev).some(x => x.summary === '☑ Pagare bolletta')"), 'promemoria con ora copiato come evento')
    pg.evaluate("Stato.elimina(Stato.tutti('evento').find(e => e.titolo === 'Chimica 3.1').id)"); pg.evaluate("GCal.allinea()")
    ok(not any(x['summary'] == 'Chimica 3.1' for x in pg.evaluate("Object.values(window.__gc.ev)")), 'evento eliminato anche dallo specchio')
    pg.evaluate("(() => { const i = imp(); i.gcalCategorie = ['cat-salute']; Stato.salva(i); })()"); pg.evaluate("GCal.allinea(true)")
    ok(len(pg.evaluate("window.__gc.ev")) == 0, 'filtro categorie: copiati solo quelli scelti')
    pg.evaluate("(() => { const i = imp(); i.vecchieSchede = 'visibili'; i.gcalStudio = true; i.gcalStudioOra = '08:30'; i.gcalCategorie = []; Stato.salva(i); })()"); pg.evaluate("GCal.allinea()")
    st = [x for x in pg.evaluate("Object.values(window.__gc.ev)") if x['summary'].startswith(('📚', 'Raffina'))]
    ok(len(st) >= 50 and any(x['summary'] == '📚 Bio 2.2 · Bioenergetica: glicolisi, Krebs, catena respiratoria' and x['start']['dateTime'] == '2026-11-12T08:30:00' for x in st), 'piano di studio copiato con avviso alle 8:30 (%d blocchi)' % len(st))
    # allineamento 2 (08/12): una sessione del piano AI va su Google al suo orario e con la sua durata, non all'ora fissa dell'avviso
    pg.evaluate("PianiAI.salvaPiano({ formato: 'pacchetto-studio', versione: 1, tipo: 'piano', id: 'ai-specchio', origine: 'ai_neuro', titolo: 'Specchio AI', aggiornato: '2026-11-11', giorniTeoria: 1, giorni: [{ data: '2026-11-13', voci: [{ k: 'C~specchio~U1~L1', t: 'Sessione specchio', uid: 'U1', livelloCognitivo: 1, ora: '16:20', min: 35 }] }] })")
    pg.evaluate("GCal.allinea()")
    sp = [x for x in pg.evaluate("Object.values(window.__gc.ev)") if 'Sessione specchio' in x['summary']]
    ok(len(sp) == 1 and sp[0]['start'].get('dateTime') == '2026-11-13T16:20:00' and sp[0]['end'].get('dateTime') == '2026-11-13T16:55:00', 'sessione AI nello specchio al suo orario e con la sua durata: %s' % [(x['start'], x['end']) for x in sp])
    pg.evaluate("Studio.sposta('B2.2', '2026-12-01')"); pg.evaluate("GCal.allinea()")
    ok(any(x['summary'].startswith('📚 Bio 2.2') and x['start']['dateTime'].startswith('2026-12-01') for x in pg.evaluate("Object.values(window.__gc.ev)")) and len([x for x in pg.evaluate("Object.values(window.__gc.ev)") if x['summary'].startswith('📚 Bio 2.2')]) == 1, 'step spostato: spostato anche su Google Calendar, senza doppioni')
    # 22/12: vecchie schede archiviate → i blocchi dei due piani del sito si tolgono da Google, il resto non si tocca; «Visibili» li ricopia una volta sola
    EV = "() => window.__gc.ev"; SCELTA = "async v => { const i = imp(); i.vecchieSchede = v; await Stato.salva(i); window.__gc.log.length = 0; const n = await GCal.allinea(); return [n, window.__gc.log.filter(x => /^DELETE/.test(x)).length, window.__gc.log.filter(x => /^(PUT|POST)/.test(x)).length]; }"
    prima = pg.evaluate(EV); vecchi = {k for k, x in prima.items() if re.search(r'dal Piano di (studio|raffinamento)', x.get('description', ''))}; resto = {k: x for k, x in prima.items() if k not in vecchi}
    ok(len(vecchi) >= 50 and any('Sessione specchio' in x['summary'] for x in resto.values()) and any(x['summary'].startswith('Palestra,') for x in resto.values()), 'prima: %d blocchi dei vecchi piani, più %d altri (impegni e piano intelligente)' % (len(vecchi), len(resto)))
    r = pg.evaluate(SCELTA, 'archiviate')
    ok(pg.evaluate(EV) == resto and r == [0, len(vecchi), 0], 'archiviate: tolti solo i %d blocchi vecchi, gli altri %d eventi identici e nessuna scrittura %s' % (len(vecchi), len(resto), r))
    r = pg.evaluate(SCELTA, 'visibili'); r2 = pg.evaluate(SCELTA, 'visibili')
    ok(pg.evaluate(EV) == prima and r[0] == len(vecchi) and r[1] == 0 and r2 == [0, 0, 0], '«Visibili»: ricopiati uguali a prima, spostamento compreso, una volta sola %s %s' % (r, r2))
    pg.evaluate("(() => { const i = imp(); i.gcalStudio = false; Stato.salva(i); })()"); pg.evaluate("GCal.allinea()")
    ok(not any(x['summary'].startswith('📚') for x in pg.evaluate("Object.values(window.__gc.ev)")), 'piano tolto dallo specchio quando lo disattivi')
    # intervento 2 (06/12): un evento che Google rifiuta (500) va nel registro come avviso; 401/403 no (è autorizzazione, già mostrata)
    REG = "() => JSON.parse(localStorage['imc-errori'] || '[]').filter(x => x.c === 'calendario')"
    pg.evaluate('''async () => { const f = window.fetch; let una = true; window.fetch = async (u, o = {}) => (o.method === 'PUT' && una && /calendar/.test(String(u))) ? (una = false, new Response('{"error":{"message":"Backend Error"}}', { status: 500 })) : f(u, o);
      try { await GCal.allinea(true); } finally { window.fetch = f; } }''')
    v = pg.evaluate(REG)
    ok(len(v) == 1 and v[0]['l'] == 'avviso' and 'evento non copiato' in v[0]['m'], 'evento rifiutato (500) → una voce [calendario·avviso] (%s)' % [x['m'][:80] for x in v])
    pg.evaluate('''async () => { const f = window.fetch; window.fetch = async (u, o = {}) => /calendar/.test(String(u)) ? new Response('{}', { status: 401 }) : f(u, o);
      try { await GCal.allinea(true); } catch (_) { /* atteso */ } finally { window.fetch = f; } }''')
    ok(len(pg.evaluate(REG)) == 1, '401 (autorizzazione) non aggiunge voci al registro')
    # 19/12 (Fase 1 punto 6): niente preset; tema e accento da Aspetto, sezione nascosta dal foglio «Barra e vista iniziale»
    pg.click('.tabbar >> text=Altro'); pg.click('.riga-gruppo >> text=Aspetto')
    pg.locator('.riga', has_text='Tema').locator('select').select_option('scuro')
    pg.get_by_role('button', name=re.compile('^Colore accento: ')).click(); pg.get_by_role('radio', name='Ambra').click(); pg.wait_for_selector('.foglio-sfondo', state='detached')
    ok(pg.evaluate("[document.documentElement.dataset.tema, imp().accento]") == ['scuro', '#e9a23b'] and pg.locator('main .chip').count() == 0, 'tema scuro e accento Ambra da Aspetto, nessun preset')
    pg.screenshot(path='test/31-impostazioni.png', full_page=True)
    pg.click('.tabbar >> text=Oggi'); pg.wait_for_function("() => (document.querySelector('main').dataset.scheda === 'oggi')"); t = pg.locator('.card-titolo').all_inner_texts()   # redesign blocco 2: il cambio dalla barra è una View Transition (asincrono)
    # 19/12 (Oggi a 3 elementi): Oggi è sempre riepilogo, «Adesso», Agenda
    ok(t == ['Agenda di oggi'] and pg.locator('main .og-riepilogo').count() == 1 and pg.locator('main .card.adesso').count() == 1, 'Oggi: 3 elementi fissi (%s)' % t[:3])
    pg.click('.tabbar >> text=Altro'); pg.click('.riga-gruppo >> text=Aspetto')
    pg.get_by_role('button', name=re.compile('^Barra e vista iniziale: ')).click(); pg.get_by_label('Mostra «Appunti» nella barra').uncheck(force=True); pg.keyboard.press('Escape'); pg.wait_for_selector('.foglio-sfondo', state='detached')
    ok(pg.locator('.tabbar button', has_text='Appunti').count() == 0, 'sezione Appunti nascosta dalla barra')
    pg.click('.tabbar >> text=Oggi'); pg.screenshot(path='test/32-minimal.png')
    pg.evaluate("(async () => { const i = imp(); i.scala = 1.25; i.font = 'serif'; await Stato.salva(i); applicaTema(); await Stato.scritto(); })()")
    # v0.56.1: attesa deterministica — il record impostazioni deve risultare su IndexedDB prima del reload
    su_idb = pg.evaluate("""() => new Promise(ok => { const rq = indexedDB.open('il-mio-calendario'); rq.onsuccess = () => {
      const db = rq.result, g = db.transaction('records').objectStore('records').get('impostazioni');
      g.onsuccess = () => { db.close(); ok(g.result ? [g.result.scala, g.result.tabNascoste] : null); }; }; })""")
    ok(su_idb == [1.25, ['appunti']], 'impostazioni confermate su IndexedDB prima del reload (%s)' % su_idb)
    pg.reload(); pg.wait_for_selector('.tabbar')
    ok(pg.evaluate("[getComputedStyle(document.documentElement).getPropertyValue('--scala').trim(), imp().tabNascoste, document.documentElement.style.getPropertyValue('--font')]") == ['1.25', ['appunti'], ''], 'aspetto salvato dopo ricarica; il carattere «serif» salvato è ignorato')
    b.close()
print('ERRORI:' if err else 'TUTTO OK', *err, sep='\n'); sys.exit(1 if err else 0)
