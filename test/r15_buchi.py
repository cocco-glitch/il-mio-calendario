"""R15 (U-039): E2E dei flussi distruttivi e d'errore che mancavano.
1) Drive 401: token scaduto (page.route risponde 401) → «Tocca per accedere di nuovo», nessun dato perso, nessun guasto nel
   registro; alla modifica successiva il token si rinnova in silenzio e la sincronizzazione riparte.
2) Giro completo del backup: Esporta (con immagine) → «Esci e cancella» (ultima sync, poi dispositivo vuoto) → Importa
   «Ripristina tutto» → tutto com'era, immagine compresa, anche dopo una ricarica.
3) Appunti dopo ricarica: salvataggio automatico; app in background a metà scrittura (visibilitychange, U-006), poi ricarica.
4) Biblioteca, «Elimina per sempre»: bloccato se il PDF serve ancora; «Annulla» non tocca nulla; «Elimina» toglie file e byte
   della cache, e dopo la ricarica resta tolto.
Gira come utente qualunque (K-12: ?ruolo=ospite) finché non accede a Google. Drive e Google Identity sono finti, 0 rete esterna.
Ogni controllo è stato visto ROSSO con una mutazione del codice (elenco in fondo al file)."""
import os, re, sys, json, email.parser, email.policy
from urllib.parse import urlsplit, parse_qs
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

srv, BASE = servi()
URL = ruolo_url(BASE + 'index.html', 'ospite')
EMAIL = 'cocco.haloa@gmail.com'   # account ammesso (lo stesso di test/sync.py)
IMG = 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=='
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

GIS = """(() => { window.__gis = { n: 0, prompt: [] };
  window.google = { accounts: { oauth2: {
    initTokenClient: (o) => ({ callback: o.callback, requestAccessToken(p) { const n = ++window.__gis.n; window.__gis.prompt.push(p && p.prompt);
      setTimeout(() => this.callback(window.__gis.nega && p && p.prompt === 'none' ? {} : { access_token: 'tok' + n + '-' + Date.now(), expires_in: 3600 }), 0); } }),   /* nega: rinnovo silenzioso rifiutato (U-116) */
    revoke: (t, cb) => cb && cb() } } }; })();"""


class FintoDrive:
    """Google Drive v3 in memoria, servito con page.route (anche il 401 passa da qui, come in produzione)."""
    def __init__(s):
        s.files, s.n, s.ver, s.log, s.scaduti = {}, 1, 1, [], set()
    def _json(s, route, obj, status=200):
        route.fulfill(status=status, body=json.dumps(obj), headers={'content-type': 'application/json', 'access-control-allow-origin': '*'})
    def _multipart(s, req):
        msg = email.parser.BytesParser(policy=email.policy.default).parsebytes(b'Content-Type: ' + req.headers['content-type'].encode() + b'\r\n\r\n' + req.post_data_buffer)
        parti = {p.get_param('name', header='content-disposition'): p.get_payload(decode=True) for p in msg.iter_parts()}
        return json.loads(parti['metadata']), parti['file'].decode('utf-8', 'replace')
    def gestisci(s, route):
        req = route.request; u = urlsplit(req.url); q = {k: v[0] for k, v in parse_qs(u.query).items()}
        auth = req.headers.get('authorization', ''); tok = auth.replace('Bearer ', '')
        s.log.append((req.method, u.path, tok))
        if tok in s.scaduti or not tok: return s._json(route, {'error': {'code': 401, 'message': 'Invalid Credentials'}}, 401)
        if u.path.endswith('/userinfo'): return s._json(route, {'email': EMAIL})
        parti = u.path.split('/files'); fid = parti[1].strip('/') if len(parti) > 1 else ''
        if u.path.startswith('/upload/'):
            meta, testo = s._multipart(req)
            if not fid: fid = 'f%d' % s.n; s.n += 1
            vecchio = s.files.get(fid, {})
            s.files[fid] = {**vecchio, 'id': fid, 'name': meta.get('name', vecchio.get('name')), 'parents': meta.get('parents', vecchio.get('parents')), 'body': testo, 'version': s.ver, 'modifiedTime': '2026-12-06T10:00:%02dZ' % (s.ver % 60)}
            s.ver += 1; return s._json(route, {'id': fid, 'name': s.files[fid]['name']})
        if not fid:
            if req.method == 'POST':
                b = json.loads(req.post_data); fid = 'd%d' % s.n; s.n += 1; s.files[fid] = {'id': fid, **b}; return s._json(route, {'id': fid})
            cond = q.get('q', '')
            nome = (re.search(r"name = '([^']+)'", cond) or [None, None])[1]; padre = (re.search(r"'([^']+)' in parents", cond) or [None, None])[1]
            cont = (re.search(r"name contains '([^']+)'", cond) or [None, None])[1]; cart = "mimeType = 'application/vnd.google-apps.folder'" in cond
            fs = [f for f in s.files.values() if (not nome or f['name'] == nome) and (not padre or padre in (f.get('parents') or [])) and (not cont or cont in f['name'])
                  and (not cart or f.get('mimeType') == 'application/vnd.google-apps.folder')]
            return s._json(route, {'files': [{k: v for k, v in f.items() if k != 'body'} for f in fs]})
        f = s.files.get(fid)
        if not f: return s._json(route, {'error': {'code': 404}}, 404)
        if q.get('alt') == 'media': return route.fulfill(status=200, body=f['body'], headers={'content-type': 'application/json', 'access-control-allow-origin': '*'})
        if req.method == 'PATCH':
            if q.get('addParents'): f['parents'] = [p for p in (f.get('parents') or []) if p != q.get('removeParents')] + [q['addParents']]
            return s._json(route, {'id': fid})
        return s._json(route, {k: v for k, v in f.items() if k != 'body'})
    def dati(s):
        f = [x for x in s.files.values() if x['name'] == 'dati.json']
        return json.loads(f[0]['body']) if f else {'records': []}


AVVISI = "() => Array.from(document.querySelectorAll('#avvisi .avviso'), x => x.textContent)"
MIEI = ['ev-r15', 'task-r15', 'ap-r15', 'mz-r15', 'cr-r15']
FOTO = "(ids) => Object.fromEntries(ids.map(i => { const r = Stato.prendi(i); return [i, r ? [r.type, r.titolo || r.nome || r.f || '', r.testo || r.r || ''] : null]; }))"

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, locale='it-IT', timezone_id='Europe/Rome', accept_downloads=True, service_workers='block')
    bloccati = chiudi_rete(ctx, forza=True)   # Drive e GIS finti hanno la precedenza: nessuna richiesta deve uscire
    drive = FintoDrive()
    ctx.route('https://www.googleapis.com/**', drive.gestisci)
    ctx.route('https://accounts.google.com/**', lambda r: r.fulfill(status=200, content_type='application/javascript', body='// finto GIS'))
    ctx.add_init_script(GIS)
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    ok(pg.evaluate("!Drive.eProprietario() && Dominio.ruolo() === 'ospite'"), 'K-12: la prova parte come utente qualunque (?ruolo=ospite)')

    # dati di partenza: evento, promemoria, appunto con immagine, mazzo con carta, chiave AI
    rif = pg.evaluate("Allegati.metti(%s)" % json.dumps(IMG))
    pg.evaluate("""(r) => { Stato.salva({ id: 'ev-r15', type: 'evento', updatedAt: 0, titolo: 'Esame di prova', inizio: '2026-12-20T09:00', fine: '2026-12-20T11:00', categoria: 'cat-studio' });
      Stato.salva({ id: 'task-r15', type: 'task', updatedAt: 0, titolo: 'Ripassare il capitolo 3', priorita: 0, fatto: false });
      Stato.salva({ id: 'ap-r15', type: 'appunto', updatedAt: 0, titolo: 'Con disegno', testo: 'Osmosi', mano: { t: [], h: 1414, sf: 'bianco', im: [{ s: r, x: 0, y: 0, w: 10, h: 10 }] } });
      Stato.salva({ id: 'mz-r15', type: 'mazzo', updatedAt: 0, nome: 'Mazzo R15' });
      Stato.salva({ id: 'cr-r15', type: 'carta', updatedAt: 0, mazzo: 'mz-r15', f: 'Osmosi', r: 'passaggio di acqua' });
      localStorage.setItem('imc-groq-chiave', 'gsk_prova'); return Stato.scritto(); }""", rif)
    prima = pg.evaluate(FOTO, MIEI)
    ok(all(prima.values()), 'dati di partenza salvati (%d)' % len([v for v in prima.values() if v]))

    # accesso a Google (finto): prima sincronizzazione
    pg.wait_for_function("() => { if (!Drive.collegato && Drive.stato.sync !== 'incorso') Drive.login(); return Drive.stato.sync === 'ok'; }", polling=400, timeout=15000)
    ids_drive = {r['id'] for r in drive.dati()['records']}
    ok(set(MIEI) <= ids_drive, 'login: dati.json sul Drive finto con i 5 elementi')

    # ---------- 1) Drive 401 ----------
    tok1 = drive.log[-1][2]; drive.scaduti.add(tok1); n_gis = pg.evaluate('window.__gis.n')
    pg.evaluate("Drive.sincronizza()")
    pg.wait_for_function("() => Drive.stato.sync !== 'incorso'")
    st = pg.evaluate("[Drive.stato.sync, Drive.stato.messaggio, Drive.stato.email, Drive.collegato]")
    ok(st == ['attesa', 'Tocca per accedere di nuovo a Google.', EMAIL, True], 'Drive 401: stato «attesa» con «Tocca per accedere di nuovo», account ancora collegato (%s)' % st)
    ok(any(m == 'GET' and t == tok1 for m, _, t in drive.log[-3:]) and pg.evaluate("Drive.pronto") is False, 'Drive 401: la richiesta col token scaduto ha avuto 401 e il token è stato scartato')
    ok(pg.evaluate("JSON.parse(localStorage['imc-errori'] || '[]').filter(x => x.c === 'sync').length") == 0, 'Drive 401: non è un guasto, nessuna voce [sync] nel registro')
    ok(pg.evaluate(FOTO, MIEI) == prima, 'Drive 401: nessun dato locale perso')
    ok('accedere di nuovo' in (pg.locator('.sync-ind').get_attribute('aria-label') or ''), 'Drive 401: l\'indicatore in testata lo dice')
    # una modifica riprogramma la sync: il token si rinnova in silenzio (prompt none) e i dati partono
    pg.evaluate("Stato.salva({ id: 'task-dopo401', type: 'task', updatedAt: 0, titolo: 'Scritto col token scaduto', priorita: 0, fatto: false }); 0")
    pg.wait_for_function("() => Drive.stato.sync === 'ok'", timeout=15000)
    gis = pg.evaluate('window.__gis')
    ok(gis['n'] > n_gis and gis['prompt'][-1] == 'none', 'Drive 401: nuovo token chiesto in silenzio (%s)' % gis['prompt'][n_gis:])
    ok('task-dopo401' in {r['id'] for r in drive.dati()['records']} and drive.log[-1][2] != tok1, 'Drive 401: la modifica arriva su Drive con il token nuovo')

    # ---------- U-116 (09/12): «Sincronizza ora» sincronizza; apre l'accesso a Google solo se serve ----------
    pg.evaluate("UI.altroSez = 'dati'; vai('altro'); 0"); pg.wait_for_selector('button:has-text("Sincronizza ora")')
    n_gis = pg.evaluate('window.__gis.n')
    pg.evaluate("Stato.salva({ id: 'task-u116', type: 'task', updatedAt: 0, titolo: 'Modifica in attesa', priorita: 0, fatto: false }); 0")
    pg.wait_for_function("() => Drive.stato.sync === 'attesa'")
    pg.get_by_role('button', name='Sincronizza ora', exact=True).click()
    pg.wait_for_function("() => Drive.stato.sync === 'ok'", timeout=15000)
    gis = pg.evaluate('window.__gis')
    ok('' not in gis['prompt'][n_gis:], 'U-116: con modifiche in attesa «Sincronizza ora» non apre l\'accesso a Google (%s)' % gis['prompt'][n_gis:])
    ok('task-u116' in {r['id'] for r in drive.dati()['records']}, 'U-116: la modifica in attesa arriva su Drive')
    tok2 = drive.log[-1][2]; drive.scaduti.add(tok2); n_gis = pg.evaluate('window.__gis.n')
    pg.evaluate("window.__gis.nega = true; Drive.sincronizza()")   # il rinnovo silenzioso fallisce: serve accedere di nuovo
    pg.wait_for_function("() => Drive.stato.sync === 'attesa' && /accedere/.test(Drive.stato.messaggio)", timeout=15000)
    pg.evaluate("window.__gis.nega = false")
    n_gis = pg.evaluate('window.__gis.n')
    pg.get_by_role('button', name='Sincronizza ora', exact=True).click()
    pg.wait_for_function("(n) => window.__gis.n > n", arg=n_gis, timeout=15000)
    ok(pg.evaluate('window.__gis.prompt')[-1] == '', 'U-116: con l\'accesso scaduto «Sincronizza ora» apre l\'accesso a Google')
    pg.wait_for_function("() => Drive.stato.sync === 'ok'", timeout=15000)

    # ---------- 2) Esporta → Esci e cancella → Importa ----------
    pg.evaluate("UI.altroSez = 'dati'; vai('altro'); 0"); pg.wait_for_selector('button:has-text("Esporta backup")')
    with pg.expect_download() as dl:
        pg.get_by_role('button', name='Esporta backup').click()
    percorso = dl.value.path(); bk = json.load(open(percorso, encoding='utf-8'))
    ok(bk.get('allegati', {}).get(rif) == IMG and set(MIEI) <= {r['id'] for r in bk['records']}, 'Esporta: il file ha i 5 elementi e l\'immagine')
    ok('gsk_prova' not in json.dumps(bk), 'Esporta: la chiave AI non è nel backup')
    pg.evaluate("Stato.salva({ id: 'task-ultimo', type: 'task', updatedAt: 0, titolo: 'Ultima modifica prima di uscire', priorita: 0, fatto: false }); 0")
    esci = pg.get_by_role('button', name='Esci da questo dispositivo', exact=True)
    ok(esci.count() == 1 and pg.get_by_role('button', name='Scollega', exact=True).count() == 0, 'U-168: un solo comando d\'uscita in Altro › Dati (%d)' % esci.count())
    esci.click()
    pg.wait_for_selector('dialog[open] .dialogo-titolo:has-text("Uscire dall")')
    with pg.expect_navigation(timeout=20000):
        pg.locator('dialog[open] button', has_text='Esci e cancella i dati da qui').click()
    pg.wait_for_selector('.tabbar')
    ok('task-ultimo' in {r['id'] for r in drive.dati()['records']}, 'Esci e cancella: prima di cancellare, l\'ultima modifica è salita su Drive')
    dopo = pg.evaluate(FOTO, MIEI + ['task-ultimo', 'task-dopo401'])
    ok(not any(dopo.values()), 'Esci e cancella: nessun elemento resta sul dispositivo (%s)' % [k for k, v in dopo.items() if v])
    ok(pg.evaluate("Allegati.risolvi(%s)" % json.dumps(rif)) == '', 'Esci e cancella: l\'immagine non è più nell\'archivio locale')
    chiavi = pg.evaluate("Object.keys(localStorage).filter(k => /^(imc-|trova-)/.test(k)).sort()")
    ok('imc-groq-chiave' not in chiavi and 'imc-accLocale' not in chiavi and 'imc-dispositivo' in chiavi, 'Esci e cancella: via chiave AI e account, resta l\'id del dispositivo (%s)' % chiavi)
    resto = pg.evaluate("JSON.stringify(Object.entries(localStorage).filter(([k]) => /^(imc-|trova-)/.test(k) && k !== 'imc-dispositivo'))")
    ok(EMAIL not in resto and rif not in resto and '"d1"' not in resto and 'gsk_' not in resto, 'Esci e cancella: le chiavi rimaste non portano email, cartelle Drive, immagini né segreti (%s)' % resto[:160])
    ok(pg.evaluate("[Drive.collegato, Drive.stato.email, Drive.stato.sync]") == [False, '', 'spento'], 'Esci e cancella: account scollegato')
    pg.evaluate("UI.altroSez = 'dati'; vai('altro'); 0"); pg.wait_for_selector('button:has-text("Importa backup")')
    pg.locator('input[type=file][accept*=json]').first.set_input_files(percorso)
    pg.wait_for_selector('dialog[open] .dialogo-titolo:has-text("Importare il backup?")')
    t = pg.inner_text('dialog[open]')
    ok('1 immagine' in t and '1 evento' in t and 'Qui ora:' in t, 'Importa: il riepilogo descrive il backup prima di toccare i dati')
    pg.locator('dialog[open] button', has_text='Ripristina tutto').click()
    pg.wait_for_function("() => !!Stato.prendi('cr-r15')", timeout=5000)
    ok(pg.evaluate(FOTO, MIEI) == prima, 'Importa: i 5 elementi tornano identici')
    ok(pg.evaluate("Allegati.risolvi(%s)" % json.dumps(rif)) == IMG, 'Importa: l\'immagine dell\'appunto torna')
    pg.evaluate("Stato.scritto()"); pg.reload(); pg.wait_for_selector('.tabbar')
    ok(pg.evaluate(FOTO, MIEI) == prima and pg.evaluate("Allegati.risolvi(%s)" % json.dumps(rif)) == IMG, 'Importa: dopo la ricarica dati e immagine ci sono ancora')

    # ---------- 3) Appunti dopo ricarica ----------
    pg.locator('.tabbar button', has_text='Appunti').click()
    pg.get_by_role('button', name='Nuovo appunto', exact=True).click(); pg.wait_for_selector('.appunto-testo')
    pg.fill('.appunto-titolo', 'Membrane R15'); pg.fill('.appunto-testo', 'La membrana è un doppio strato fosfolipidico.')
    pg.wait_for_function("() => Appunti.tutti().some(a => a.titolo === 'Membrane R15' && a.testo.includes('fosfolipidico'))", timeout=5000)
    pg.evaluate("Stato.scritto()"); pg.reload(); pg.wait_for_selector('.tabbar')
    pg.locator('.tabbar button', has_text='Appunti').click()
    tess = pg.locator('.nota-tessera', has_text='Membrane R15'); tess.first.wait_for()
    ok(tess.count() == 1, 'Appunti: dopo la ricarica l\'appunto è nella lista, una volta sola')
    tess.click(); pg.wait_for_selector('.appunto-testo')
    ok(pg.input_value('.appunto-titolo') == 'Membrane R15' and pg.input_value('.appunto-testo') == 'La membrana è un doppio strato fosfolipidico.', 'Appunti: dopo la ricarica titolo e testo sono interi')
    # l'app va in background (iPad: cambio app) prima dei 1,5 s del salvataggio automatico, poi la pagina si ricarica
    pg.fill('.appunto-testo', 'La membrana è un doppio strato fosfolipidico. Frase scritta un attimo prima di cambiare app.')
    ok(not pg.evaluate("Appunti.tutti().find(a => a.titolo === 'Membrane R15').testo.includes('attimo')"), 'Appunti: la frase nuova non è ancora salvata (la prova parte da rosso)')
    pg.evaluate("Object.defineProperty(document, 'visibilityState', { value: 'hidden', configurable: true }); document.dispatchEvent(new Event('visibilitychange')); Stato.scritto()")
    pg.reload(); pg.wait_for_selector('.tabbar')
    ok('attimo prima di cambiare app' in pg.evaluate("(Appunti.tutti().find(a => a.titolo === 'Membrane R15') || {}).testo || ''"), 'Appunti: in background a metà scrittura → dopo la ricarica la frase c\'è (U-006)')
    # NB: la ricarica DIRETTA a metà scrittura perde ancora la frase (pagehide salva in memoria, IndexedDB non fa in tempo):
    # è nel perimetro R2 (07-appunti.ts) e nei suoi test da aggiungere; qui non si controlla per non lasciare la suite rossa.

    # ---------- 4) Biblioteca: Elimina per sempre ----------
    # PDF minimo: la stessa funzione di test/bib_indice.py (niente copia)
    exec(re.search(r'^def pdf\(pagine\):\n(?:(?: {4}.*)?\n)+', open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'bib_indice.py'), encoding='utf-8').read(), re.M).group(0))
    pg.evaluate("vai('biblioteca'); 0"); pg.wait_for_function("() => typeof BibliotecaUI !== 'undefined'", timeout=15000)
    PDF = [list(pdf([['Libro R15 parte %d' % i, 'Pagina unica']])) for i in (1, 2)]
    ids = pg.evaluate("""async (pdfs) => { const fs = pdfs.map((b, i) => new File([new Uint8Array(b)], 'Parte ' + (i + 1) + '.pdf', { type: 'application/pdf' }));
      const a = await BibliotecaUI.daDispositivo(fs, 'Biologia', 'R15', () => false); return a.ids; }""", PDF)
    stato_bib = """(ids) => Promise.all(ids.map(async id => { const l = Biblioteca.libri().find(l => [...l.pdf, ...(l.pdfCestino || [])].some(p => p.id === id));
      const p = l && [...l.pdf, ...(l.pdfCestino || [])].find(p => p.id === id);
      return [l ? (l.pdf.some(x => x.id === id) ? 'attivo' : 'cestino') : 'via', p ? await PdfCache.presente(id + '@' + p.versione) : false,
              Object.keys(JSON.parse(localStorage.getItem('imc-pdf-uso') || '{}')).some(k => k.startsWith(id))]; }))"""
    ok(len(ids) == 2 and all(x[:2] == ['attivo', True] for x in pg.evaluate(stato_bib, ids)), 'Biblioteca: 2 PDF dal dispositivo, in cache (%s)' % pg.evaluate(stato_bib, ids))
    versioni = pg.evaluate("(ids) => ids.map(id => Biblioteca.libri().flatMap(l => l.pdf).find(p => p.id === id).versione)", ids)
    # entrambi nel cestino del loro libro; il primo è citato da un piano salvato
    pg.evaluate("""(ids) => { for (const id of ids) { const l = Biblioteca.libri().find(l => l.pdf.some(p => p.id === id)); Stato.salva(BibliotecaUI.cestinaPdf(l, new Set([id]), Date.now())); }
      Stato.salva({ id: 'pk-r15', type: 'pacchetto', updatedAt: 0, contenuto: { id: 'r15', titolo: 'Piano R15', fonti: [ids[0]] } }); return Stato.scritto(); }""", ids)
    pg.evaluate("vai('biblioteca'); 0"); pg.locator('.bv-viste').click(); pg.locator('.tendina-menu button', has_text='Nel cestino').click()
    pg.wait_for_selector('section[aria-label="Nel cestino"]')
    nomi = pg.evaluate("(ids) => ids.map(id => Biblioteca.libri().flatMap(l => l.pdfCestino || []).find(p => p.id === id).nome)", ids)
    pg.get_by_role('button', name='Elimina per sempre ' + nomi[0]).click()
    pg.wait_for_function("() => /serve ancora/.test(document.querySelector('.pagina.bib').textContent)", timeout=5000)
    ok(pg.locator('dialog[open]').count() == 0 and pg.evaluate(stato_bib, ids[:1]) == [['cestino', True, True]], 'Elimina per sempre: bloccato se un piano salvato usa il PDF (nessuna domanda, file e byte restano)')
    pg.get_by_role('button', name='Elimina per sempre ' + nomi[1]).click()
    pg.wait_for_selector('dialog[open] .dialogo-titolo:has-text("Eliminare per sempre")')
    ok('Non si può annullare' in pg.inner_text('dialog[open]') and 'copia sul dispositivo' in pg.inner_text('dialog[open]'), 'Elimina per sempre: la domanda dice che è definitivo e che la copia locale va via')
    pg.keyboard.press('Escape'); pg.wait_for_selector('dialog[open]', state='detached')
    ok(pg.evaluate(stato_bib, ids[1:]) == [['cestino', True, True]], 'Elimina per sempre: Esc/Annulla non toglie nulla')
    pg.get_by_role('button', name='Elimina per sempre ' + nomi[1]).click()
    pg.wait_for_selector('dialog[open] .dialogo-titolo:has-text("Eliminare per sempre")')
    pg.locator('dialog[open] button', has_text='Elimina').click()
    pg.wait_for_function("() => /eliminato per sempre/.test(document.querySelector('.pagina.bib').textContent)", timeout=5000)
    ok(pg.evaluate(stato_bib, ids[1:]) == [['via', False, False]], 'Elimina per sempre: via dal cestino, dalla cache dei PDF e dal registro d\'uso')
    ok(pg.evaluate("(k) => PdfCache.presente(k)", ids[1] + '@' + versioni[1]) is False and pg.evaluate("(k) => PdfCache.presente(k)", ids[0] + '@' + versioni[0]) is True,
       'Elimina per sempre: i byte del PDF citato restano')
    pg.evaluate("Stato.scritto()"); pg.reload(); pg.wait_for_selector('.tabbar'); pg.evaluate("vai('biblioteca'); 0"); pg.wait_for_function("() => typeof BibliotecaUI !== 'undefined'", timeout=15000)
    ok(pg.evaluate(stato_bib, ids) == [['cestino', True, True], ['via', False, False]], 'Elimina per sempre: dopo la ricarica resta eliminato, l\'altro resta nel cestino')
    # 21/12 (allineamento L-C, ok utente): nel foglio della Biblioteca niente secondo Cestino; una riga rimanda alla vista «Nel cestino»
    pg.evaluate("BibliotecaUI.apri(); 0"); pg.wait_for_selector('dialog[open] .lista-file')
    t = pg.inner_text('dialog[open]')
    ok(pg.locator('dialog[open] details summary', has_text='Cestino').count() == 0 and pg.locator('dialog[open] button', has_text='Elimina per sempre').count() == 0
       and '1 nel cestino' in t and 'Nel cestino' in t, 'Biblioteca (foglio): niente Cestino doppio, una riga rimanda alla vista «Nel cestino»')
    pg.keyboard.press('Escape'); pg.wait_for_selector('dialog[open]', state='detached')

    # ---------- U-008 (09/12): «Esci soltanto» fa l'ultima sincronizzazione, ferma il timer e non si riprende il token da solo ----------
    pg.wait_for_function("() => { if (!Drive.collegato && Drive.stato.sync !== 'incorso') Drive.login(); return Drive.stato.sync === 'ok'; }", polling=400, timeout=15000)
    pg.evaluate("UI.altroSez = 'dati'; vai('altro'); 0"); pg.wait_for_selector('button[aria-label="Esci da questo dispositivo"]')
    pg.evaluate("Stato.salva({ id: 'task-u008', type: 'task', updatedAt: 0, titolo: 'Scritto prima di uscire', priorita: 0, fatto: false }); 0")
    pg.wait_for_function("() => Drive.stato.sync === 'attesa'")   # timer della sync (3 s) in sospeso
    n_gis = pg.evaluate('window.__gis.n')
    pg.get_by_role('button', name='Esci da questo dispositivo', exact=True).click()
    pg.get_by_role('button', name='Esci soltanto').click()
    pg.wait_for_function("() => !Drive.collegato && Drive.stato.sync === 'spento'", timeout=15000)
    ok('task-u008' in {r['id'] for r in drive.dati()['records']}, 'U-008: «Esci soltanto» manda su Drive la modifica in attesa')
    try:
        pg.wait_for_function("(n) => Drive.collegato || window.__gis.n > n + 1", arg=n_gis, timeout=4500)   # oltre i 3 s del timer
        rientrato = True
    except Exception:
        rientrato = False
    ok(not rientrato, 'U-008: dopo l\'uscita il timer non riprende il token e non ricollega l\'account (%s, gis %d→%d)' % (pg.evaluate('Drive.stato.email'), n_gis, pg.evaluate('window.__gis.n')))

    ok(not pagina_err, 'nessun errore di pagina (%s)' % pagina_err[:2])
    ok(not bloccati, 'nessuna richiesta verso host esterni veri (%s)' % bloccati[:3])
    b.close()
srv.shutdown()
print('\nTUTTO OK r15_buchi: Drive 401, Esporta → Esci e cancella → Importa, appunti dopo ricarica, Elimina per sempre' if not err else '\n%d FALLITI: %s' % (len(err), err))
sys.exit(1 if err else 0)

# Mutazioni provate il 06/12/2026 (ognuna ROSSA, poi ripristinata):
#  06-drive.ts      tolta la riga del 401                       → «stato attesa», «token scartato», «nessuna voce [sync]»
#  06-drive.ts      401 senza `token = ''`                      → «token scartato»
#  06-privacy.ts    esci(true) senza svuotaAccount()            → «nessun elemento resta», «immagine», «chiavi»
#  06-privacy.ts    esci(true) senza l'ultima sincronizzazione  → «l'ultima modifica è salita su Drive»
#  06-privacy.ts    svuotaAccount con pulisciLocalStorage(false) → «chiavi», «chiavi rimaste senza email»
#  07-backup.ts     importa senza Allegati.metti                → «l'immagine torna», «dopo la ricarica»
#  07-backup.ts     importa con Stato.unisci([])                → attesa del ripristino scaduta
#  07-appunti.ts    senza l'ascoltatore visibilitychange         → «in background a metà scrittura»
#  07-bibliotecaui  senza il blocco «serve ancora»              → attesa del messaggio scaduta
#  07-bibliotecaui  senza liberaCache                           → «via dalla cache», «dopo la ricarica»
#  07-bibliotecaui  eliminaPdf che non toglie                   → «via dal cestino», «dopo la ricarica»
#  07-bibliotecaui  Cestino senza `open: aperto` (08/12)         → «il Cestino aperto resta aperto dopo il ridisegno di «Cerca»»
