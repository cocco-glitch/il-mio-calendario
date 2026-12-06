# 04/12: quiz 20/20. Il 25% delle domande è difettoso (il revisore cieco sbaglia la risposta):
# le sospese non occupano posti, il quiz arriva al numero richiesto; «Rigenera tutte» sempre (scelta dell'utente 06/12), dopo 3 tentativi anche «Scrivila tu / Elimina».
import os, re, http.server, threading, functools
from playwright.sync_api import sync_playwright
RADICE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')
http.server.ThreadingHTTPServer.request_queue_size = 128
http.server.SimpleHTTPRequestHandler.protocol_version = 'HTTP/1.1'
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=RADICE))
srv.RequestHandlerClass.log_message = lambda *a: None
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
FONTE = "Una leva è una macchina semplice costituita da un'asta rigida che può ruotare attorno a un punto fisso detto fulcro."
MCQ = '      const mcq = i => ({ lv: [\'Sbarramento\',\'Applicativo\',\'Trabocchetto\',\'Problema\'][i % 4], q: [\'Fulcro\',\'Bicipite\',\'Avambraccio\',\'Testa\',\'Colonna\',\'Braccio\',\'Resistenza\',\'Motrice\',\'Asta\',\'Guadagno\',\'Rotazione\',\'Equilibrio\',\'Momento\',\'Forbici\',\'Carriola\',\'Pinzette\',\'Piede\',\'Caviglia\',\'Gomito\',\'Ginocchio\',\'Mandibola\',\'Remo\',\'Altalena\',\'Martello\'][i % 24] + \' \' + [\'alfa\',\'beta\',\'gamma\',\'delta\',\'epsilon\',\'zeta\',\'eta\',\'theta\',\'iota\',\'kappa\',\'lambda\',\'mu\',\'nu\',\'xi\',\'omicron\',\'pi\',\'rho\',\'sigma\',\'tau\',\'upsilon\',\'phi\',\'chi\',\'psi\',\'omega\'][(i * 7) % 24] + \' \' + i + \' w\' + i + \'a w\' + i + \'b w\' + i + \'c w\' + i + \'d: quale affermazione è corretta?\', o: [\'Giusta \' + i, \'Sbagliata A\' + i + \' più lunga\', \'Sbagliata B\' + i + \' più lunga\', \'Sbagliata C\' + i + \' più lunga\', \'Sbagliata D\' + i + \' più lunga\'],\n        e: [\'Cosa chiede: x\', \'Il concetto: y\', \'Passaggio 1: z\', \'In sintesi: w\'], ew: [\'a\',\'b\',\'c\',\'d\'], r: \'Leve, p. 3\', cit: [{ t: "Una leva è una macchina semplice costituita da un\'asta rigida che può ruotare attorno a un punto fisso detto fulcro", f: \'Leve, p. 3\' }] });\n'
with sync_playwright() as p:
    browser = p.chromium.launch()
    pg = browser.new_context(bypass_csp=True, viewport={'width': 360, 'height': 800}, locale='it-IT').new_page()
    pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    pg.evaluate("localStorage.setItem('imc-groq-chiave', 'gsk_test')")
    pg.evaluate("""() => {
      window._F = %r; window._chiamate = { genera: 0, revisione: 0 }; window._tuttoKo = false;
%s      let k = 0;
      window.fetch = async (u, o) => {
        if (window._un429 && String(u).includes('chat/completions')) { window._un429 = false; return new Response('{"error":{"message":"rate limit"}}', { status: 429, headers: { 'retry-after': '1' } }); }
        const b = JSON.parse(o.body), sys = b.messages[0].content, us = b.messages[1].content;
        let out;
        if (sys.includes('revisore delle correzioni')) out = { correzioni: JSON.parse(us.split('\\n')[1]).map(d => ({ i: d.i, problema: '' })) };
        else if (sys.includes('revisore')) {
          _chiamate.revisione++;
          const blocchi = us.split('DOMANDE:')[1].split('FONTI:')[0].trim().split(/\\n\\n(?=\\d+\\))/);
          out = { esiti: blocchi.map(bl => { const i = +bl.match(/^(\\d+)\\)/)[1], n = +(bl.match(/ w(\\d+)a /) || [0, 0])[1];
            const m = bl.match(/\\n\\s+([A-E])\\) Giusta/), giusta = m ? m[1] : 'A', difettosa = _tuttoKo || n %% 4 === 3;
            return { i, applicazione_verificata: true, risposta: difettosa ? (giusta === 'A' ? 'B' : 'A') : giusta, ambigua: false, errori_contenuto: '', errori_italiano: '' }; }) };
        } else { _chiamate.genera++; const nm = (us.match(/Scrivi (\\d+) domande a risposta multipla/) || [])[1];
          out = { domande: Array.from({ length: +nm || 0 }, () => mcq(k++)) }; }
        return new Response(JSON.stringify({ choices: [{ message: { content: JSON.stringify(out) } }] }), { status: 200 });
      };
      Drive.scaricaTesto = async () => _F;
    }""" % (FONTE, MCQ))
    fonti = "[{ id: 'doc1', name: 'Leve.txt', mimeType: 'text/plain', modifiedTime: '', punti: 50, perche: [] }]"
    # 1) 20 richieste, 25% difettose → 20/20 pronte, 0 in coda
    pg.evaluate("CreaQuiz.avvia({ argomento: 'fulcro della leva', materia: 'Fisica', cosa: 'mcq', extra: 'fulcro', nMcq: 20, nFill: 0, fonti: %s })" % fonti)
    try: pg.locator('.audio-fine').wait_for(timeout=60000)
    except Exception: print('DEBUG', pg.text_content('.audio-pillola'), pg.evaluate('_chiamate'), err); raise
    testo = pg.text_content('.audio-fine')
    r = pg.evaluate("() => { const q = CreaQuiz.tutti().find(r => r.argomento === 'fulcro della leva'); return [q.domande.length, (q.daRivedere || []).length, new Set(q.domande.map(d => d.q)).size]; }")
    ok(r == [20, 0, 20], '20 richieste con il 25%% difettoso → 20 pronte, 0 in coda, nessun doppione: %s' % r)
    ok(testo.startswith('20/20 pronte'), 'pillola: «%s»' % testo)
    c = pg.evaluate("_chiamate")
    ok(c['genera'] <= 6, 'richieste di generazione: %s (minimo 4 lotti da 6; il 25%% difettoso entra nei lotti successivi)' % c)
    pg.locator('.audio-fine').click()
    pg.wait_for_selector('.qz-occhiello')
    pg.evaluate("document.querySelectorAll('.visore').forEach(v => v.remove())")
    # 2) tutto difettoso: in coda, giro automatico (tentativo 1), poi «Rigenera tutte» fino a 3 → «Scrivila tu / Elimina»
    pg.evaluate("window._tuttoKo = true")
    pg.evaluate("CreaQuiz.avvia({ argomento: 'asta rigida della leva', materia: 'Fisica', cosa: 'mcq', extra: 'fulcro', nMcq: 4, nFill: 0, fonti: %s })" % fonti)
    pg.locator('.audio-fine').wait_for(timeout=60000)
    ok(pg.text_content('.audio-fine').startswith('0/4 pronte · 4 in coda'), 'pillola con coda: «%s»' % pg.text_content('.audio-fine'))
    ok(pg.evaluate("() => CreaQuiz.tutti().find(r => r.argomento === 'asta rigida della leva').daRivedere.every(x => x.tentativi === 1)"), 'il giro automatico conta il tentativo 1')
    pg.locator('.audio-fine').click()
    for n in (2, 3):
        pg.get_by_role('button', name='Rigenera tutte (4)').click()
        pg.wait_for_function("n => CreaQuiz.tutti().find(r => r.argomento === 'asta rigida della leva').daRivedere.every(x => x.tentativi === n)", arg=n, timeout=30000)
    pg.get_by_role('button', name='Scrivila tu').first.wait_for()
    ok(pg.get_by_role('button', name='Scrivila tu').count() == 4 and pg.get_by_role('button', name='Rigenera tutte (4)').count() == 1, 'dopo 3 tentativi: 4 × «Scrivila tu / Elimina» e «Rigenera tutte (4)» ancora lì (non pronto finché non è 4/4)')
    ok('0/4 pronte · 4 da rigenerare o scrivere a mano' in pg.text_content('.visore'), 'riga compatta: 0/4 pronte, 4 da rigenerare o scrivere a mano')
    larga = pg.evaluate("document.documentElement.scrollWidth <= 360")
    ok(larga, 'a 360 px nessuno scorrimento orizzontale')
    pg.screenshot(path='test/quiz-venti.png')
    pg.get_by_role('button', name='Elimina').first.click()
    pg.wait_for_function("() => CreaQuiz.tutti().find(r => r.argomento === 'asta rigida della leva').daRivedere.length === 3")
    ok(pg.get_by_role('button', name='Elimina').count() == 3, '«Elimina» toglie la domanda dalla coda')
    # 2b) un 429 durante «Crea quiz»: il router cambia modello o aspetta da solo, nessuna conferma all'utente.
    # 06/12: il 429 colpisce la generazione (prima prendeva per caso la richiesta /models e il caso vero non era provato: 0/6 con revisore in pausa)
    dialoghi = []
    pg.on('dialog', lambda d: (dialoghi.append(d.message), d.dismiss()))
    pg.evaluate("window._tuttoKo = false; window._un429 = true")
    n429 = pg.evaluate("async () => (await CreaQuiz.crea({ argomento: 'fulcro della leva', materia: 'Fisica', cosa: 'mcq', extra: 'fulcro', nMcq: 6, nFill: 0, fonti: %s }, () => {})).domande.length" % fonti)
    ok(n429 == 6 and not dialoghi and pg.locator('.foglio, dialog.dialogo-sfondo[open]').count() == 0, '429 simulato: 6/6 senza conferme (%s, dialoghi %s)' % (n429, dialoghi))
    # 3) coda in app: riga «AI pronta», chiavi e quote solo in «Dettagli tecnici» in fondo; dopo un 429 riparte da sola, 0 tocchi
    pg.evaluate("document.querySelectorAll('.visore, .foglio-sfondo, .foglio').forEach(v => v.remove())")
    pg.evaluate("""async () => {
      await caricaStrumentiQuiz(); const acc = CodaQuiz.accountAttuale();
      await CodaQuizRunner.creaDaTesto(acc, 'Una leva ruota attorno al fulcro: testo sufficiente per una domanda.', { quantita: 1, argomento: 'ripresa' }, 'ripresa-ui');
      window._avanza = 0; const vero = CodaQuizRunner.avanza;
      CodaQuizRunner.avanza = async a => { _avanza++; const l = (await CodaQuiz.lista(a)).find(x => x.sorgente.tipo !== 'qcreato');
        return _avanza === 1 ? { esito: 'rimandato', prossimoTentativoIl: Date.now() + 1500, errore: '429', lavoro: l } : { esito: 'completato', lavoro: l }; };
      CodaQuizUI.apri(); }""")
    pg.locator('[data-ai-riga]').wait_for()
    ok(pg.text_content('[data-ai-riga]').startswith('🟢 AI pronta'), 'riga di stato: «%s»' % pg.text_content('[data-ai-riga]'))
    ok(pg.evaluate("() => { const d = document.querySelector('[data-quote-ai]').closest('details'); return !d.open && !d.nextElementSibling; }"), 'provider e quote piegati in fondo al foglio')
    pg.get_by_role('button', name='Continua').first.click()
    pg.wait_for_function("() => _avanza >= 2", timeout=8000)
    ok(pg.evaluate("_avanza") == 2, 'dopo il limite del provider la coda riparte da sola (2 passi, 1 solo tocco)')
    # 4) motore unico B2: la generazione passa dalla coda persistente. App chiusa a metà → riaperta → riprende da sola fino a 12/12.
    pg.evaluate("document.querySelectorAll('.visore, .foglio-sfondo, .foglio, .audio-pillola').forEach(v => v.remove())")
    ok(pg.evaluate("""async () => { const r = CreaQuiz.tutti().find(r => r.argomento === 'fulcro della leva' && r.domande.length === 20);
      const ls = await CodaQuiz.lista(CodaQuiz.accountAttuale()); return ls.some(l => l.sorgente.tipo === 'qcreato' && l.sorgente.id === r.id && l.stato === 'completato'); }"""),
      'Crea quiz è un lavoro della coda persistente (qcreato, completato)')
    MOCK_RIPRESA = """(() => { let k = 1000 + 100 * +(localStorage.getItem('_mockGiri') || 0); localStorage.setItem('_mockGiri', String(+(localStorage.getItem('_mockGiri') || 0) + 1)); window._gen = 0;
%s      window.fetch = async (u, o) => { const b = JSON.parse(o.body), sys = b.messages[0].content, us = b.messages[1].content; let out;
        if (sys.includes('revisore delle correzioni')) out = { correzioni: JSON.parse(us.split('\\n')[1]).map(d => ({ i: d.i, problema: '' })) };
        else if (sys.includes('revisore')) { const bl = us.split('DOMANDE:')[1].split('FONTI:')[0].trim().split(/\\n\\n(?=\\d+\\))/);
          out = { esiti: bl.map(x => { const m = x.match(/\\n\\s+([A-E])\\) Giusta/); return { i: +x.match(/^(\\d+)\\)/)[1], risposta: m ? m[1] : 'A', ambigua: false, errori_contenuto: '', errori_italiano: '' }; }) }; }
        else { window._gen++; if (window._blocca && window._gen >= 2) return new Promise(() => {}); const nm = +((us.match(/Scrivi (\\d+) domande a risposta multipla/) || [])[1] || 0); out = { domande: Array.from({ length: nm }, () => mcq(k++)) }; }
        return new Response(JSON.stringify({ choices: [{ message: { content: JSON.stringify(out) } }] }), { status: 200 }); }; })()""" % MCQ
    c2 = browser.new_context(bypass_csp=True, viewport={'width': 360, 'height': 800}, locale='it-IT')
    c2.add_init_script(MOCK_RIPRESA)
    p2 = c2.new_page(); p2.on('pageerror', lambda e: err.append('pageerror ripresa: ' + str(e)))
    p2.goto(URL); p2.wait_for_selector('.tabbar')
    p2.evaluate("localStorage.setItem('imc-groq-chiave', 'gsk_test'); window._blocca = true")
    p2.evaluate("() => { void CreaQuiz.avvia({ argomento: 'fulcro della leva', materia: 'Fisica', cosa: 'mcq', extra: 'fulcro', nMcq: 12, nFill: 0, fonti: [], testoIncollato: %r }); }" % FONTE)
    p2.wait_for_function("() => window._gen >= 2 && CreaQuiz.tutti().some(r => r.domande.length === 6 && r.ripresa)", timeout=20000)
    p2.reload(); p2.wait_for_selector('.tabbar')   # «chiusura» a metà del secondo lotto
    p2.set_default_timeout(20000)
    lease = p2.evaluate("""() => new Promise(ok => { const rq = indexedDB.open('imc-coda-quiz'); rq.onerror = () => ok('errore apertura');
      rq.onsuccess = () => { try { const db = rq.result, tx = db.transaction('lease', 'readwrite'); tx.objectStore('lease').clear(); tx.oncomplete = () => { db.close(); ok('ok'); }; tx.onerror = () => ok('errore tx'); } catch (e) { ok('eccezione ' + e); } }; setTimeout(() => ok('tempo scaduto'), 10000); })""")   # = lease scaduto (> 2 min)
    ok(lease == 'ok', 'lease della scheda chiusa azzerato (%s)' % lease)
    p2.wait_for_function("() => CreaQuiz.tutti().some(r => r.domande.length === 12 && !r.ripresa)", timeout=60000)
    p2.locator('.audio-fine').wait_for(timeout=10000)
    ok(p2.text_content('.audio-fine').startswith('12/12 pronte'), 'riaperta l’app, la generazione riprende da sola: «%s»' % p2.text_content('.audio-fine'))
    c2.close()
print('TUTTO OK' if not err else 'ERRORI: %d' % len(err))
for e in err: print('  ' + e)
