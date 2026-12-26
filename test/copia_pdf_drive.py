"""Intervento A (14/12): i PDF della Biblioteca scelti dal dispositivo hanno una copia su Drive («Biblioteca app»).
- alla sincronizzazione il PDF «locale-…» si carica a riprese (sessione + PUT), il libro ricorda l'id della copia (`drive`);
- un secondo giro non ricarica nulla; un altro dispositivo riscarica i byte dalla copia;
- la stessa impronta già su Drive non crea un doppione (appProperties.imcHash);
- «Esci e cancella» con un PDF non copiabile chiede prima di perderlo; «Annulla» non cancella nulla;
- mentre la copia sale (25/12): il libro si rinomina, riceve un altro PDF, si elimina, perde quel PDF, lo sostituisce, o cambia sull'altro dispositivo: niente si perde e niente torna;
- il misuratore dello spazio non lo conta più come «solo su questo dispositivo» dopo la copia.
Drive finto (fetch e GIS simulati) come in sync.py, con il caricamento a riprese.
"""
import os, sys, http.server, json
from playwright.sync_api import sync_playwright
from comune import servi, attesa
RADICE = os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')
http.server.SimpleHTTPRequestHandler.protocol_version = 'HTTP/1.1'
srv, _ = servi(RADICE)
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
FINTO = r"""
(() => {
  // Finto Drive in memoria, condiviso tra "dispositivi" tramite window.name? No: lo passa il test.
  const S = window.__drive = window.__drive || { files: {}, next: 1, log: [] };
  window.google = { accounts: { oauth2: {
    initTokenClient: (o) => (window.__gsiPronto = true, { requestAccessToken(p) { setTimeout(() => this.callback({ access_token: 'tok', expires_in: 3600 }), 0); } }),
    revoke: (t, cb) => cb && cb(),
  } } };
  const risp = (obj, ct = 'application/json') => new Response(typeof obj === 'string' ? obj : JSON.stringify(obj), { status: 200, headers: { 'content-type': ct } });
  window.fetch = async (url, opz = {}) => {
    const u = new URL(url); S.log.push((opz.method || 'GET') + ' ' + u.pathname + u.search);
    if (u.pathname.endsWith('/userinfo')) return risp({ email: 'cocco.haloa@gmail.com' });
    const m = u.pathname.match(/\/files\/?([^/]*)$/);
    const id = m && m[1];
    if (id === 'generateIds') return risp({ ids: ['r' + S.next++] });   // 25/12: l'id riservato prima di creare il file (registrazioni)
    if (u.pathname.startsWith('/upload/') && u.searchParams.get('uploadType') === 'resumable') {
      if (S.rotto) return new Response('rotto', { status: 500 });
      S.sess = S.sess || {};
      const sid = u.searchParams.get('upload_id');
      if (!sid) { const n = 's' + S.next++; S.sess[n] = JSON.parse(opz.body); S.sess[n].len = +opz.headers['X-Upload-Content-Length'];
        return new Response('', { status: 200, headers: { Location: 'https://www.googleapis.com/upload/drive/v3/files?uploadType=resumable&upload_id=' + n } }); }
      const meta = S.sess[sid], by = Array.from(new Uint8Array(await new Response(opz.body).arrayBuffer())), fid = 'p' + S.next++;
      S.files[fid] = { id: fid, name: meta.name, parents: meta.parents, appProperties: meta.appProperties, bin: by, dichiarati: meta.len, mimeType: 'application/pdf', modifiedTime: new Date().toISOString(),
        sha256Checksum: Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', new Uint8Array(by))), x => x.toString(16).padStart(2, '0')).join('') };   // come Drive vero: l'impronta dei byte arrivati
      return risp({ id: fid });
    }
    if (u.pathname.startsWith('/upload/')) {
      const fd = opz.body; const meta = JSON.parse(await fd.get('metadata').text()); const file = fd.get('file');
      const testo = await file.text();
      const fid = id || meta.id || ('f' + S.next++);
      S.files[fid] = { ...(S.files[fid] || {}), id: fid, name: meta.name, parents: meta.parents || (S.files[fid] || {}).parents, body: testo, size: String(file.size), mimeType: file.type, modifiedTime: new Date().toISOString() };
      return risp({ id: fid, name: meta.name });
    }
    if (!id) {
      if (opz.method === 'POST') { const b = JSON.parse(opz.body); const fid = 'd' + S.next++; S.files[fid] = { id: fid, ...b, modifiedTime: new Date().toISOString() }; return risp({ id: fid }); }
      const q = u.searchParams.get('q') || '';
      const nome = (q.match(/name = '([^']+)'/) || [])[1]; const parent = (q.match(/'([^']+)' in parents/) || [])[1];
      const contiene = (q.match(/name contains '([^']+)'/) || [])[1];
      const ap = (q.match(/key='imcHash' and value='([^']+)'/) || [])[1];
      const cart = q.includes("mimeType = 'application/vnd.google-apps.folder'");
      const files = Object.values(S.files).filter(f => !f.trashed && (!nome || f.name === nome) && (!parent || (f.parents || []).includes(parent)) && (!cart || f.mimeType === 'application/vnd.google-apps.folder') && (!contiene || f.name.includes(contiene)) && (!ap || (f.appProperties || {}).imcHash === ap));
      return risp({ files });
    }
    if (u.searchParams.get('alt') === 'media' && S.files[id] && S.files[id].bin) return new Response(new Uint8Array(S.files[id].bin), { status: 200, headers: { 'content-type': 'application/pdf' } });
    if (u.searchParams.get('alt') === 'media') { const f = S.files[id]; return f ? risp(f.body, 'application/json') : new Response('nf', { status: 404 }); }
    if (opz.method === 'PATCH') { const f = S.files[id]; const add = u.searchParams.get('addParents'), rem = u.searchParams.get('removeParents'); if (add) f.parents = (f.parents || []).filter(p => p !== rem).concat([add]); return risp({ id }); }
    return risp({ id, ...S.files[id] });
  };
})();
"""
# un PDF finto (byte qualsiasi) nella cache del dispositivo e il suo libro: id «locale-<impronta>», come daDispositivo
METTI = """async ([lid, nome, seme]) => {
  const dati = new Uint8Array(3000).map((_, i) => (i * seme + 7) % 251); dati.set(new TextEncoder().encode('%PDF-1.4'), 0);
  const hash = Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', dati)), x => x.toString(16).padStart(2, '0')).join(''), id = 'locale-' + hash;
  await PdfCache.conserva(id, dati, hash);
  Stato.salva({ id: lid, type: 'libro', updatedAt: 0, nome, materia: 'Prova', pdf: [{ nome: nome + '.pdf', id, versione: hash }] });
  return hash; }"""
DRIVE = "(lid) => (Stato.prendi(lid).pdf[0].drive || '')"
with sync_playwright() as p:
    b = p.chromium.launch()
    stato_drive = {'files': {}, 'next': 1, 'log': []}
    def dispositivo(nome):
        ctx = b.new_context(bypass_csp=True, viewport={'width': 390, 'height': 844}, locale='it-IT', timezone_id='Europe/Rome')
        pg = ctx.new_page()
        pg.on('pageerror', lambda e: err.append(nome + ' pageerror: ' + str(e)))
        ctx.route('**/accounts.google.com/**', lambda r: r.fulfill(status=200, content_type='application/javascript', body='// finto'))
        ctx.route('**/apis.google.com/**', lambda r: r.fulfill(status=200, content_type='application/javascript', body='// finto'))
        pg.add_init_script('window.__drive = ' + json.dumps(stato_drive) + ';' + FINTO)
        pg.goto(URL); pg.wait_for_selector('.tabbar')
        pg.evaluate("new Promise(r => setTimeout(() => { Drive.login(); r(); }, 300))"); pg.wait_for_function("() => (Drive.stato.sync === 'ok')", timeout=10000)
        return pg
    caricamenti = lambda pg: [l for l in pg.evaluate('window.__drive.log') if 'uploadType=resumable' in l and 'upload_id' not in l]

    a = dispositivo('A')
    h1 = a.evaluate(METTI, ['libro-fisio', 'Fisiologia', 3])
    a.wait_for_function(DRIVE, arg='libro-fisio', timeout=15000)
    pid = a.evaluate(DRIVE, 'libro-fisio')
    f = a.evaluate("(id) => window.__drive.files[id]", pid)
    cart = a.evaluate("() => Object.values(window.__drive.files).find(x => x.name === 'Biblioteca app')")
    ok(len(caricamenti(a)) == 1 and any('upload_id' in l and l.startswith('PUT') for l in a.evaluate('window.__drive.log')), 'caricamento a riprese: sessione + PUT (%s)' % caricamenti(a))
    ok(bool(cart) and cart['id'] in f['parents'], 'la copia sta in «Biblioteca app»')
    ok(f['name'] == 'Fisiologia.pdf' and f['appProperties'] == {'imcHash': h1} and len(f['bin']) == 3000 and f['dichiarati'] == 3000, 'nome, impronta e 3000 byte dichiarati e arrivati')
    ok(attesa(lambda: a.wait_for_selector('#avvisi .avviso:has-text("1 PDF della Biblioteca copiato su Drive.")', timeout=5000)), 'avviso «1 PDF della Biblioteca copiato su Drive.»')
    a.evaluate("async () => { await Drive.sincronizza(); await conCopiaPdf(); }"); a.wait_for_function("() => (Drive.stato.sync === 'ok')", timeout=10000)
    ok(len(caricamenti(a)) == 1, 'secondo giro: nessun nuovo caricamento')
    a.evaluate("() => { UI.altroSez = 'dati'; vai('altro'); }"); a.wait_for_selector('.spazio')
    ok('solo su questo dispositivo' not in a.inner_text('.spazio'), 'il misuratore non lo conta più come «solo qui»')
    stato_drive.update(a.evaluate('window.__drive'))

    # mentre la copia sale il libro cambia: il PUT arriva a Drive, la risposta resta ferma finché il libro non è cambiato
    a.evaluate("() => { const f = window.fetch; window.fetch = async (u, o) => { const r = await f(u, o); if (window.__ferma && String(u).includes('upload_id')) { window.__ferma = 0; await new Promise(k => { window.__via = k; }); } return r; }; }")
    MENTRE = "(async () => { const p = (id) => ({ nome: 'altro.pdf', id: 'drive-' + id, versione: 'v' }), x = JSON.parse(JSON.stringify(Stato.prendi(l))); %s })()"
    def mentre(lid, seme, cosa):
        a.evaluate("() => { window.__via = null; window.__ferma = 1; }"); h = a.evaluate(METTI, [lid, 'Libro ' + lid, seme]); a.evaluate("() => { window.__f = conCopiaPdf(); }"); a.wait_for_function('() => !!window.__via', timeout=15000)
        assert a.evaluate(DRIVE, lid) == '', 'la copia è già segnata prima della risposta'
        a.evaluate("async (l) => { await " + MENTRE % cosa + "; await Stato.scritto(); __via(); await __f; await Stato.scritto(); }", lid)
        su = [k for k, v in a.evaluate('window.__drive.files').items() if (v.get('appProperties') or {}).get('imcHash') == h]; return h, su, a.evaluate("l => Stato.rec.get(l) || null", lid)
    h, su, l = mentre('m-nome', 11, "x.nome = 'Rinominato'; x.materia = 'Altra'; await Stato.salva(x);")
    ok(len(su) == 1 and [l['nome'], l['materia'], l['pdf'][0].get('drive')] == ['Rinominato', 'Altra', su[0]], 'libro rinominato mentre la copia sale: nome e materia restano, la copia è segnata')
    h, su, l = mentre('m-altro', 13, "x.pdf.push(p('m')); x.pdf[0].nome = 'nuovo nome.pdf'; await Stato.salva(x);")
    ok(len(su) == 1 and [y['nome'] for y in l['pdf']] == ['nuovo nome.pdf', 'altro.pdf'] and [y.get('drive') for y in l['pdf']] == [su[0], None], 'altro PDF aggiunto e questo rinominato: ci sono tutti e due, la copia è solo del suo')
    h, su, l = mentre('m-via', 17, "Stato.elimina(l);")
    ok(len(su) == 1 and (l is None or l.get('deleted') is True) and a.evaluate("() => !Stato.tutti('libro').some(x => x.id === 'm-via')"), 'libro eliminato mentre la copia sale: non torna')
    h, su, l = mentre('m-tolto', 19, "x.pdf = [p('n')]; await Stato.salva(x);")
    ok([y['nome'] for y in l['pdf']] == ['altro.pdf'] and not l['pdf'][0].get('drive'), 'PDF tolto dal libro: non torna, e il suo posto non prende la copia di un altro')
    h, su, l = mentre('m-nuovo', 23, "const v = x.pdf[0]; x.pdf = [{ ...p('q'), precedenti: [{ id: v.id, versione: v.versione, nome: v.nome, quando: Date.now() }] }]; await Stato.salva(x);")
    ok(len(su) == 1 and not l['pdf'][0].get('drive') and l['pdf'][0]['precedenti'][0].get('drive') == su[0], 'PDF sostituito: la copia va alla versione di prima, non alla nuova')
    h, su, l = mentre('m-lontano', 29, "x.nome = 'Da un altro dispositivo'; x.updatedAt = Date.now() + 5; Stato.unisci([x], 'unisci', true);")
    ok(len(su) == 1 and [l['nome'], l['pdf'][0].get('drive')] == ['Da un altro dispositivo', su[0]], 'modifica arrivata dall’altro dispositivo: resta, e la copia è segnata')
    a.evaluate("() => Drive.sincronizza(false)"); a.wait_for_function("() => Drive.stato.sync === 'ok'", timeout=10000)
    d = a.evaluate("() => { const f = Object.values(window.__drive.files).find(x => x.name === 'dati.json'); return Object.fromEntries(JSON.parse(f.body).records.map(r => [r.id, r])); }")
    ok(d['m-nome']['nome'] == 'Rinominato' and bool(d['m-nome']['pdf'][0].get('drive')) and len(d['m-altro']['pdf']) == 2 and bool(d['m-altro']['pdf'][0].get('drive')), 'e tutto questo arriva anche su Drive')

    # B: un altro dispositivo riscarica i byte dalla copia
    bb = dispositivo('B')
    bb.wait_for_function("() => !!Stato.prendi('libro-fisio')", timeout=10000)
    r = bb.evaluate("async (h) => { const d = await PdfCache.prendi('locale-' + h, undefined, h); return [d.length, String.fromCharCode(...d.slice(0, 8))]; }", h1)
    ok(r == [3000, '%PDF-1.4'], 'B riscarica il PDF dalla copia su Drive (%s)' % r)
    ok(any(l.startswith('GET /drive/v3/files/' + pid + '?alt=media') for l in bb.evaluate('window.__drive.log')), 'scaricato dalla copia (%s)' % pid)
    # stessa impronta già su Drive: niente doppione
    prima = len([x for x in bb.evaluate('Object.values(window.__drive.files)') if x.get('bin')])
    bb.evaluate(METTI, ['libro-fisio-2', 'Fisiologia bis', 3])
    bb.wait_for_function(DRIVE, arg='libro-fisio-2', timeout=15000)
    dopo = len([x for x in bb.evaluate('Object.values(window.__drive.files)') if x.get('bin')])
    ok(bb.evaluate(DRIVE, 'libro-fisio-2') == pid and dopo == prima, 'stessa impronta: collegata alla copia esistente, nessun doppione')
    # Drive rotto: «Esci e cancella» chiede prima di perdere il PDF; Annulla non cancella
    bb.evaluate("window.__drive.rotto = true")
    bb.evaluate(METTI, ['libro-bio', 'Biologia', 5])
    resto = bb.evaluate("() => conCopiaPdf()")
    ok(resto == 1 and bb.evaluate(DRIVE, 'libro-bio') == '', 'con Drive guasto il PDF resta senza copia (%s da copiare)' % resto)
    bb.evaluate("() => { void Privacy.esci(true); }")
    bb.wait_for_selector('.dialogo-titolo:has-text("PDF solo su questo dispositivo")', timeout=15000)
    ok('si perdono' in bb.inner_text('.dialogo'), 'il dialogo dice che si perdono')
    bb.locator('.dialogo button.btn.neutro', has_text='Annulla').click(); bb.wait_for_function("() => !document.querySelector('.dialogo-titolo')")
    ok(bb.evaluate("!!Stato.prendi('libro-bio') && Drive.collegato"), 'Annulla: nessuna cancellazione, account ancora collegato')
    b.close()
srv.shutdown()
print('\nFALLITI %d' % len(err) if err else '\nTUTTO OK')
raise SystemExit(1 if err else 0)
