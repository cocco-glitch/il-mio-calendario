# R6 (06/12) · Difesa in profondità sui contenuti: U-040, U-041, U-042, U-043, U-044, U-125, U-126, U-127, U-128.
# Gira CON la CSP vera (niente bypass_csp, come csp.py): ogni correzione deve reggere sotto la politica pubblicata.
# Rete esterna simulata: Google (GIS finto) e ntfy.sh sono instradati qui; tutto il resto è bloccato.
# U-043 (07/12): l'OCR è servito dall'app (public/lib/tesseract-5.1.1); i file manomessi si simulano intercettando quei percorsi.
import os, re, json, http.server, threading, functools
from playwright.sync_api import sync_playwright
from comune import servi as servi_comune, ruolo_url, classico
QUI = os.path.dirname(os.path.abspath(__file__))
RADICE = os.path.join(QUI, '..')
DIST = os.environ.get('IMC_TEST_DIST', os.path.join(RADICE, 'dist'))
http.server.SimpleHTTPRequestHandler.protocol_version = 'HTTP/1.1'
http.server.SimpleHTTPRequestHandler.log_message = lambda *a: None

def servi(cartella):
    s, _ = servi_comune(cartella)
    return s
srv = servi(DIST)
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
URL = ruolo_url(URL, 'owner')  # K-12: proprietario locale esplicito (senza ?ruolo=owner la prova locale gira come utente qualunque)
# U-040: un sito ostile su un'altra origine (altra porta) che incornicia l'app
import tempfile
OSTILE = tempfile.mkdtemp()
open(os.path.join(OSTILE, 'cornice.html'), 'w').write('<!doctype html><title>ostile</title><iframe id="app" src="%s" width="360" height="600"></iframe>' % URL)
srv2 = servi(OSTILE)

err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

GIS_FINTO = """window.google = { accounts: { oauth2: {
  initTokenClient: o => { const c = { callback: o.callback, requestAccessToken() { setTimeout(() => c.callback({ access_token: 'tok-finto-r6', expires_in: 3600 }), 0); } }; return c; },
  revoke() {} } } };"""
MANOMESSO = "window.__manomesso = 1; window.Tesseract = { createWorker: async () => ({ recognize: async () => ({ data: { text: 'finto' } }), terminate: async () => 0 }) };"

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = classico(b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome'))
    rete = {'ntfy': [], 'google': [], 'cdn': [], 'altre': []}
    file_ocr = {'tesseract.min.js': 'manomesso', 'worker.min.js': 'manomesso'}
    def instrada(r):
        u = r.request.url
        if u.startswith('https://accounts.google.com/gsi/client'): return r.fulfill(status=200, content_type='text/javascript', body=GIS_FINTO)
        if u.startswith('https://ntfy.sh/'):
            rete['ntfy'].append({'url': u, 'auth': r.request.headers.get('authorization', ''), 'body': r.request.post_data or ''}); return r.fulfill(status=200, body='{}')
        if u.startswith('https://www.googleapis.com/'):
            rete['google'].append({'url': u, 'auth': r.request.headers.get('authorization', '')}); return r.fulfill(status=200, content_type='application/json', body='{"ok":true}')
        if u.startswith('https://cdn.jsdelivr.net/'): rete['cdn'].append(u); return r.abort()
        rete['altre'].append(u); return r.abort()
    ctx.route('https://**/*', instrada)
    def ocr_locale(r):   # U-043: stessi file dell'app, o manomessi a richiesta del test
        f = r.request.url.rsplit('/', 1)[-1]
        if file_ocr.get(f) == 'manomesso': return r.fulfill(status=200, content_type='text/javascript', body=MANOMESSO)
        return r.continue_()
    ctx.route('**/lib/tesseract-5.1.1/*.js', ocr_locale)
    pg = ctx.new_page(); pe = []
    pg.on('pageerror', lambda e: 'serviceWorker' in str(e) or pe.append(str(e)))   # con service_workers='block' Playwright legge serviceWorker anche nei frame in sandbox (verificato: senza l'opzione 0 errori)
    pg.add_init_script("window.__csp = []; document.addEventListener('securitypolicyviolation', e => window.__csp.push(e.violatedDirective + ' ' + e.blockedURI));")
    pg.goto(URL); pg.wait_for_selector('.tabbar')

    # ---------- U-040: clickjacking e CSP ----------
    ok(pg.evaluate("window.top === window.self") and pg.locator('.tabbar').count() == 1, 'U-040: in una finestra sua l\'app parte come sempre')
    pg2 = ctx.new_page(); pg2.goto('http://127.0.0.1:%d/cornice.html' % srv2.server_address[1])
    fr = pg2.frame_locator('#app')
    fr.locator('a[target="_blank"], .tabbar').first.wait_for(timeout=10000)   # l'app ha deciso: link o barra (cricchetto_attese)
    incorniciata = fr.locator('.tabbar').count()
    ok(incorniciata == 0, 'U-040: dentro la cornice di un altro sito l\'app non si disegna (barra schede: %d)' % incorniciata)
    ok(fr.locator('a[target="_blank"]', has_text='Apri Il mio calendario').count() == 1, 'U-040: nella cornice resta solo il link per aprirla in una finestra sua')
    pg2.close()
    html = open(os.path.join(RADICE, 'public', 'index.html'), encoding='utf-8').read()
    m = re.search(r'http-equiv="Content-Security-Policy" content="([^"]+)"', html)
    csp = {d.strip().split(' ')[0]: d.strip().split(' ')[1:] for d in m.group(1).split(';') if d.strip()}
    nudi = [d for d in csp if any('jsdelivr' in x for x in csp[d])]
    ok(not nudi, 'U-040/U-043: jsDelivr fuori dalla CSP, l\'OCR è servito dall\'app (%s)' % (nudi or 'nessuna direttiva'))
    ok('frame-ancestors' not in csp, 'U-040: niente frame-ancestors nel meta (ignorato dal browser: la difesa è in JS)')
    # R6 U-040 (07/12): script-src senza 'unsafe-inline'; i quiz HTML girano in quiz-host.html (CSP sua, rete chiusa)
    ok("'unsafe-inline'" not in csp.get('script-src', []), "U-040: niente 'unsafe-inline' in script-src")
    iniet = pg.evaluate("""() => new Promise(res => { window.__iniettato = 0;
        const d = document.createElement('div'); d.innerHTML = '<img src="data:," onerror="window.__iniettato=1">';
        const s = document.createElement('script'); s.textContent = 'window.__iniettato = 2'; document.body.append(d, s);
        setTimeout(() => { d.remove(); s.remove(); res(window.__iniettato); }, 300); })""")
    ok(iniet == 0, 'U-040: uno script inline o un attributo on* iniettato nella pagina non gira (%s)' % iniet)
    vecchio = pg.evaluate("""() => new Promise(res => { let v = 'nessun messaggio'; const f = document.createElement('iframe'); f.setAttribute('sandbox', 'allow-scripts');
        f.srcdoc = '<script>parent.postMessage({ imc: "r6-srcdoc" }, "*")<\\/script>';
        addEventListener('message', e => { if (e.data && e.data.imc === 'r6-srcdoc') v = 'eseguito'; });
        document.body.appendChild(f); setTimeout(() => { f.remove(); res(v); }, 800); })""")
    ok(vecchio == 'nessun messaggio', 'U-040: un iframe srcdoc eredita la CSP e il suo script inline non gira (%s)' % vecchio)
    viol = pg.evaluate("() => window.__csp.splice(0)")   # le due iniezioni qui sopra DEVONO produrre violazioni: si contano qui e non dopo
    ok(any('script-src-attr' in v for v in viol) and any('script-src-elem' in v for v in viol), 'U-040: la CSP ha segnalato i due script iniettati (%s)' % viol)
    QUIZ = ('<!doctype html><html><body><p id="t">quiz</p><button onclick="window.__c=1">ok</button><script>'
            'var esiti = { ls: "", rete: "", cookie: "" };'
            'try { esiti.ls = String(localStorage.getItem("imc-groq-chiave")); } catch (e) { esiti.ls = "negato"; }'
            'try { esiti.cookie = document.cookie; } catch (e) { esiti.cookie = "negato"; }'
            'fetch("https://api.groq.com/openai/v1/models").then(function(){ esiti.rete = "aperta"; }, function(){ esiti.rete = "chiusa"; })'
            '.then(function(){ document.querySelector("button").click(); parent.postMessage({ imc: "r6-quiz", esiti: esiti, click: window.__c || 0, testo: document.getElementById("t").textContent }, "*"); });'
            '</script></body></html>')
    pg.evaluate("localStorage.setItem('imc-groq-chiave', 'gsk_segreta_r6')")
    q = pg.evaluate("""(html) => new Promise(res => { const f = iframeQuiz('iframe.visore-frame', { sandbox: 'allow-scripts allow-forms allow-modals' }, html);
        addEventListener('message', e => { if (e.source === f.contentWindow && e.data && e.data.imc === 'r6-quiz') { f.remove(); res(e.data); } });
        document.body.appendChild(f); setTimeout(() => res(null), 8000); })""", QUIZ)
    ok(q is not None and q['testo'] == 'quiz' and q['click'] == 1, 'U-040: un quiz con script inline e onclick gira in quiz-host.html (%s)' % q)
    ok(q is not None and q['esiti']['rete'] == 'chiusa', 'U-040: dal quiz nessuna richiesta di rete (connect-src none) (%s)' % (q and q['esiti']))
    ok(q is not None and 'gsk_segreta_r6' not in json.dumps(q['esiti']), 'U-040: il quiz non legge chiavi e dati dell\'app (origine opaca) (%s)' % (q and q['esiti']))
    pg.evaluate("localStorage.removeItem('imc-groq-chiave')")

    # ---------- U-041: Strict Privacy ----------
    ok(pg.evaluate("IA.PROVIDER_FREE_QUOTAS.gemini.trainsOnFreeTier === true"), 'U-041: Gemini (piano gratuito) è marcato come fornitore che addestra sui dati')
    pg.evaluate("UI.altroSez = 'studio'; vai('altro')"); pg.wait_for_function("[...document.querySelectorAll('main section.card h2')].some(h => /Spiegazioni AI/.test(h.textContent))")
    pg.evaluate("() => { const s = [...document.querySelectorAll('main section.card')].find(c => /Spiegazioni AI/.test((c.querySelector('h2') || {}).textContent || '')); if (s) { s.id = 'sez-ai'; s.querySelectorAll('details').forEach(d => d.open = true); } }")
    spunta = pg.locator('#sez-ai label', has_text='Strict Privacy')
    ok(spunta.count() == 1, 'U-041: la casella «Strict Privacy» compare in Altro › Spiegazioni AI')
    if spunta.count():
        spunta.locator('input').check()
        r = pg.evaluate("() => { IA.impostaChiave('gemini', 'AIza' + 'y'.repeat(35)); const s = IA.stato().gemini; IA.impostaOpzione('strictPrivacy', false); IA.impostaChiave('gemini', ''); return s; }")
        ok(r.get('motivo') == 'privacy', 'U-041: con la casella accesa Gemini resta escluso (%s)' % r)

    # ---------- U-044: chiavi in campi password, testo onesto sulla copia su Drive ----------
    tipi = pg.evaluate("[...document.querySelectorAll('#sez-ai details.chiave-ai input')].filter(i => /^Chiave /.test(i.getAttribute('aria-label') || '')).map(i => i.type)")
    ok(len(tipi) == 3 and all(t == 'password' for t in tipi), 'U-044: i 3 campi chiave (Claude dal 14/12, Groq, Gemini; xkiro ritirato il 12/12, Requesty e Cohere il 13/12) sono di tipo password (%s)' % tipi)
    testo = pg.evaluate("document.querySelector('#sez-ai').textContent")
    ok('La chiave resta su questo dispositivo;' not in testo and 'salvate solo su questo dispositivo' not in testo, 'U-044: la scheda non dice più che le chiavi restano solo sul dispositivo')
    ok('copia sul tuo Drive' in testo, 'U-044: la scheda dice che, se lo accetti, le chiavi hanno una copia sul tuo Drive')

    # ---------- U-042: richieste firmate solo verso Google, token mai fuori dal modulo ----------
    r = pg.evaluate("""async () => { let fuori = ''; try { const t = typeof Drive.tokenValido === 'function' ? await Drive.tokenValido(false) : ''; fuori = typeof t === 'string' ? t : ''; } catch (e) { fuori = ''; }
      let esito = 'inviata'; try { await Drive.api('imc-r6-topic', { method: 'POST', body: 'x' }, 'https://ntfy.sh/'); } catch (e) { esito = String(e.message || e); }
      return { fuori, esito }; }""")
    ok('tok-finto' not in r['fuori'], 'U-042: nessuna funzione pubblica di Drive restituisce il token (%r)' % r['fuori'][:12])
    ok(not any('tok-finto' in x['auth'] for x in rete['ntfy']), 'U-042: Drive.api non manda il token di Google a un altro host (ntfy.sh: %s)' % [x['auth'][:20] for x in rete['ntfy']])
    ok(r['esito'] != 'inviata', 'U-042: Drive.api verso un host non Google è rifiutata (%s)' % r['esito'][:80])
    r = pg.evaluate("""async () => { const out = {}; try { const x = await Drive.firma('https://www.googleapis.com/drive/v3/about'); out.google = x.status; } catch (e) { out.google = String(e.message || e); }
      try { await Drive.firma('https://ntfy.sh/imc-r6'); out.altro = 'inviata'; } catch (e) { out.altro = String(e.message || e); }
      try { await Drive.firma('https://www.googleapis.com.example.org/x'); out.simile = 'inviata'; } catch (e) { out.simile = String(e.message || e); }
      return out; }""") if pg.evaluate("typeof Drive.firma === 'function'") else {'google': 'manca Drive.firma', 'altro': 'inviata', 'simile': 'inviata'}
    ok(r['google'] == 200 and any(x['auth'] == 'Bearer tok-finto-r6' for x in rete['google']), 'U-042: Drive.firma firma le richieste a www.googleapis.com (%s)' % r['google'])
    ok(r['altro'] != 'inviata' and r['simile'] != 'inviata', 'U-042: Drive.firma rifiuta gli altri host, anche con nome simile (%s | %s)' % (r['altro'][:50], r['simile'][:50]))

    # ---------- U-043: OCR con integrità verificata ----------
    def prova_ocr():
        return pg.evaluate("""async () => { await caricaChunk('ocr-pdf.js', () => typeof OcrPdf !== 'undefined');
          try { const t = await OcrPdf.con(async () => 'letto'); return { esito: t, manomesso: !!window.__manomesso }; }
          catch (e) { return { esito: 'errore: ' + String(e.message || e), manomesso: !!window.__manomesso }; } }""")
    r = prova_ocr()
    ok(not r['manomesso'] and r['esito'].startswith('errore'), 'U-043: una libreria OCR manomessa non gira nella pagina (%s)' % r)
    file_ocr['tesseract.min.js'] = 'integro'
    r = pg.evaluate("""async () => { try { await OcrPdf.con(async () => 'letto'); return 'nessun errore'; } catch (e) { return String(e.message || e); } }""")
    ok(pg.evaluate("typeof Tesseract === 'object' && !window.__manomesso"), 'U-043: con il file integro la libreria si carica')
    ok('integrit' in r.lower(), 'U-043: worker manomesso rifiutato prima di avviarlo (%s)' % r[:100])
    ok(not rete['cdn'], 'U-043: nessuna richiesta a jsDelivr (%s)' % rete['cdn'][:2])

    # ---------- U-126: svgSicuro senza <style> ----------
    r = pg.evaluate("""svgSicuro('<svg xmlns="http://www.w3.org/2000/svg"><style>@import url(https://traccia.example/a.css); rect{fill:url(https://traccia.example/b)}</style>'
      + '<rect width="5" height="5" style="background:url(https://traccia.example/c)" fill="url(https://traccia.example/d)"/><circle r="2" fill="url(#g)"/></svg>')""")
    ok('<style' not in r, 'U-126: il nodo <style> esce dall\'SVG')
    ok('traccia.example' not in r, 'U-126: nessun url() verso l\'esterno negli attributi (%s)' % r[:200])
    ok('url(#g)' in r and '<circle' in r, 'U-126: i riferimenti interni (url(#id)) restano')
    # v0.80.1 (revisione di sicurezza): escape CSS e image-set() aggiravano il controllo testuale su url(
    r = pg.evaluate(r"""svgSicuro('<svg xmlns="http://www.w3.org/2000/svg"><rect width="5" height="5" style="background:u\\72 l(https://traccia.example/e)"/>'
      + '<rect width="4" height="4" style="background-image:image-set(&quot;https://traccia.example/f&quot; 1x)"/><rect width="3" height="3" fill="u\\rl(https://traccia.example/g)"/>'
      + '<rect id="buono" width="2" height="2" style="fill:#c00;stroke:rgb(0,0,0);stroke-width:2"/></svg>')""")
    ok('traccia.example' not in r, 'svgSicuro: niente richieste esterne con escape CSS o image-set() (%s)' % r[:240])
    ok('fill:#c00' in r.replace(' ', '') and 'rgb(0,0,0)' in r.replace(' ', ''), 'svgSicuro: gli stili innocui (fill, stroke, rgb()) restano')

    # ---------- U-127: URL dei contenuti importati ----------
    r = pg.evaluate("""typeof urlSicuro === 'function' ? [urlSicuro('javascript:alert(1)'), urlSicuro(' JaVaScRiPt:alert(1)'), urlSicuro('data:text/html,x'), urlSicuro('\\u0001javascript:x'),
      urlSicuro(' https://esempio.it/a?b=1 '), urlSicuro('http://esempio.it'), urlSicuro(null)] : null""")
    ok(r == ['', '', '', '', 'https://esempio.it/a?b=1', 'http://esempio.it', ''], 'U-127: urlSicuro() lascia passare solo http(s) (%s)' % r)
    pg.evaluate("() => caricaChunk('tabelle.js', () => typeof vistaTabelleUI !== 'undefined')")   # 09/12: l'editor delle tabelle è nel chunk tabelle.js
    r = pg.evaluate("""() => { const col = { id: 'c1', nome: 'Link', tipo: 'link' };
      const t = { id: 'tab-r6', type: 'tabella', updatedAt: 0, nome: 'R6', colonne: [col], righe: [], sheet: { id: 's', nome: 'Foglio', url: 'javascript:window.__x=1' } };
      const r = { id: 'r1', c: { c1: [{ nome: 'Cattivo', url: 'javascript:window.__x=2' }, 'javascript:window.__x=3', { nome: 'Buono', url: 'https://esempio.it/doc' }] } };
      t.righe.push(r); const el = cella(t, r, col), v = vistaTabella(t);
      return { js: [...el.querySelectorAll('a'), ...v.querySelectorAll('a')].filter(a => /^\\s*javascript:/i.test(a.getAttribute('href') || '')).length,
        buoni: [...el.querySelectorAll('a')].map(a => a.getAttribute('href')), testo: el.textContent }; }""")
    ok(r['js'] == 0, 'U-127: tabelle, nessun link javascript: (celle e Google Sheet collegato) (%d)' % r['js'])
    ok(r['buoni'] == ['https://esempio.it/doc'] and 'Cattivo' in r['testo'], 'U-127: il link https resta, quello cattivo resta solo come testo (%s)' % r['buoni'])
    h = pg.evaluate("htmlCarta('![schema](https://esempio.it/a.png)')")
    ok('referrerpolicy="no-referrer"' in h and 'src="https://esempio.it/a.png"' in h, 'U-127: le immagini esterne delle carte partono senza Referer (%s)' % h)
    pg.evaluate("""async () => { const t = trovaScheda('C-3.1.1-1');
      await QuizApp.apri(t.pk, t.m, t.micro, t.s, () => [{ id: 'r6-q', sk: t.s.id, t: 'mcq', lv: 'Sbarramento', q: 'Domanda R6?', o: ['Uno', 'Due', 'Tre', 'Quattro'], e: 'Spiegazione.',
        cit: [{ t: 'Fonte cattiva', f: 'Libro', l: 'javascript:window.__x=4' }, { t: 'Fonte buona', f: 'Sito', l: 'https://esempio.it/p' }] }], { occh: 'R6', titolo: 'R6', modo: 'neuro' }); }""")
    pg.locator('[data-az="fonti"]').first.click(); pg.wait_for_selector('.qz-box')
    r = pg.evaluate("[...document.querySelectorAll('.qz-box a')].map(a => a.getAttribute('href'))")
    ok(r == ['https://esempio.it/p'], 'U-127: nella spiegazione dalle fonti del quiz solo il link https, niente javascript: (%s)' % r)
    pg.keyboard.press('Escape')

    # ---------- U-128: titoli degli eventi su ntfy ----------
    r = pg.evaluate("""() => { const i = imp(); i.ntfy = true; i.ntfyTopic = 'imc-r6'; delete i.ntfyTitoli; Stato.salva(i, true);
      const d = new Date(); d.setDate(d.getDate() + 1); d.setHours(12, 0, 0, 0); const t0 = d.getTime(),   /* K-03: domani alle 12, fuori dal silenzio (con «tra 3 ore» di notte l'evento finiva prima della fine del silenzio) */ p2 = n => String(n).padStart(2, '0'), dt = x => x.getFullYear() + '-' + p2(x.getMonth() + 1) + '-' + p2(x.getDate()) + 'T' + p2(x.getHours()) + ':' + p2(x.getMinutes());
      Stato.salva({ id: 'ev-r6', type: 'evento', updatedAt: 0, titolo: 'Visita cardiologo', luogo: 'Ospedale', inizio: dt(d), fine: dt(new Date(t0 + 3600000)), tuttoIlGiorno: false, promemoria: [30] }, true);
      Stato.salva({ id: 'tk-r6', type: 'task', updatedAt: 0, titolo: 'Pagare affitto segreto', scadenza: dt(new Date(t0 + 7200000)), priorita: 0, fatto: false }, true);
      const base = JSON.stringify(Notifiche.calcola().filter(x => /^(ev|task):/.test(x.chiave)));
      const j = imp(); j.ntfyTitoli = true; Stato.salva(j, true);
      const scelto = JSON.stringify(Notifiche.calcola().filter(x => /^(ev|task):/.test(x.chiave)));
      const k = imp(); k.ntfy = false; delete k.ntfyTitoli; Stato.salva(k, true); Stato.elimina('ev-r6'); Stato.elimina('tk-r6');
      return { base, scelto }; }""")
    ok('Visita' not in r['base'] and 'Ospedale' not in r['base'] and 'affitto' not in r['base'] and 'Promemoria' in r['base'],
       'U-128: di base ntfy riceve solo «Promemoria», senza titolo né luogo (%s)' % r['base'][:160])
    ok('Visita cardiologo' in r['scelto'] and 'Pagare affitto segreto' in r['scelto'], 'U-128: con «Mostra i titoli» acceso i titoli tornano (scelta dell\'utente)')

    # ---------- U-125: rischio dell'origine condivisa documentato ----------
    man = open(os.path.join(RADICE, 'docs', 'MANUTENZIONE.md'), encoding='utf-8').read()
    ok('Origine condivisa' in man and 'cocco-glitch.github.io' in man and 'localStorage' in man, 'U-125: MANUTENZIONE.md spiega il rischio dell\'origine condivisa e cosa non pubblicare accanto all\'app')

    # ---------- U-129 (v0.83.0): hash degli account con sale e 2.000 iterazioni ----------
    import hashlib
    prova = 'persona.di.prova@example.com'
    atteso = hashlib.sha256(('imc-account-v1|' + prova).encode()).hexdigest()
    for _ in range(2000): atteso = hashlib.sha256(('imc-account-v1|' + atteso).encode()).hexdigest()
    hh = pg.evaluate("e => [hashEmail(e), sha256Hex(e), hashEmail(' ' + e.toUpperCase() + ' '), accountAmmesso(e)]", prova)
    ok(hh[0] == atteso and hh[0] != hh[1] and hh[2] == atteso and hh[3] is False,
       'U-129: hash dell\'account con sale e 2.000 iterazioni (non lo SHA-256 semplice), email normalizzata, account estraneo non ammesso')
    ok(pg.evaluate("HASH_PROPRIETARIO.length === 64 && !HASH_AMMESSI_SENZA_SALE.includes(HASH_PROPRIETARIO)"), 'U-129: l\'hash del proprietario è nel formato nuovo')

    v = pg.evaluate('window.__csp')
    ok(not v, 'nessuna violazione CSP nel percorso provato (%s)' % (v[:3] or 'nessuna'))
    ok(not rete['altre'], 'nessuna richiesta verso host non simulati (%s)' % rete['altre'][:3])
    ok(not pe, 'nessun errore di pagina (%s)' % pe[:2])
    b.close()
srv.shutdown(); srv2.shutdown()
print('TUTTO OK' if not err else '%d FALLITI' % len(err))
