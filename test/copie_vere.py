"""R49 (26/12/2026, trovato da D): le copie dei PDF tolte da Drive fuori dall'app. L'app si fidava del segno `drive` del libro, e «Esci e cancella» toglieva l'ultima copia dal dispositivo
senza chiedere (12 PDF → 0). Ora prima di cancellare legge l'elenco vero di «Biblioteca app». Drive finto (tutto di prova: impronte, cestino, cartelle, elenco a pagine di 5), 360 px, IT ed EN.
- V1 copie a posto: esce e cancella, una lettura sola dell'elenco, niente ricaricato. V2 file nel cestino, eliminati, cartella nel cestino, copia di un'altra versione: si ricopia, poi esce; su Drive
  tutte le impronte. V3 la copia non riesce: chiede, «Annulla» non tocca niente. V4 elenco in errore, incompleto, o seconda pagina che manca: non cancella. V5 elenco vuoto per sbaglio: guarda i file uno per uno prima di
  ricaricare. V6 «Salva e scollega»: come l'uscita. V7 su Drive niente viene cancellato né tolto dal cestino.
  V8 file spostati o cartella rinominata: nessuna domanda, nessun doppione. V9 cambio di account: con PDF di prima qui ci si ferma e lo si dice; senza, come sempre.
  V10–V12 registrazioni e foto: la stessa regola (cestino, eliminate, cartella, 0 byte, byte diversi, Drive guasto, copia spenta). V14 (rilievi di E) più lunga su Drive, eliminate, un'altra finestra. V17 foto troncate o con altri byte. V18 foto di un appunto eliminato, o rimaste solo in memoria. V19 PDF presi da Drive senza più una copia uguale: li nomina. V20 foto con un omonimo rovinato. V15 (E12) sparisce altro mentre la domanda è aperta. V16 il pezzo che controlla non arriva: niente cancellato. V13 «Cancella i dati da qui»: se non si può controllare lo dice.
Uso: python3 test/copie_vere.py"""
import base64, hashlib, json, os, re
from urllib.parse import urlparse, parse_qs
from playwright.sync_api import sync_playwright
import drive_finto
from drive_finto import Drive, a_mano, sync, tutto_su
from comune import servi
drive_finto.GIS = drive_finto.GIS.replace("const [st,t]=await __drv(o.method||'GET',u,String(c));", """if(o.body instanceof Blob) c='b64:'+btoa(Array.from(new Uint8Array(await o.body.arrayBuffer()),x=>String.fromCharCode(x)).join(''));
 const [st,t,h={}]=await __drv(o.method||'GET',u,String(c));""").replace("testo:await o.body.get('file').text()}", "testo:await o.body.get('file').text(),b64:btoa(Array.from(new Uint8Array(await o.body.get('file').arrayBuffer()),x=>String.fromCharCode(x)).join(''))}").replace("headers:{'content-type':'application/json'}", "headers:{'content-type':'application/json',...h}")
CART = 'application/vnd.google-apps.folder'
class DrivePdf(Drive):
    """Il Drive finto di sempre, più: caricamento a riprese dei PDF con lo SHA-256 calcolato qui, ricerca per impronta, figli di una cartella cestinata invisibili, elenco a pagine."""
    def __init__(s): super().__init__(); s.sess = {}; s.guasto = ''; s.elenchi = s.saliti = s.altri = 0; s.rotto = False
    def via(s, x):
        while x:
            if x.get('trashed'): return True
            x = s.f.get((x.get('parents') or [''])[0])
        return False
    def chiama(s, metodo, url, corpo):
        u = urlparse(url); q = {k: v[0] for k, v in parse_qs(u.query).items()}; t = q.get('q', '')
        if q.get('uploadType') == 'resumable':
            if s.rotto: return [500, 'guasto']
            if 'upload_id' not in q: k = 's%d' % len(s.sess); s.sess[k] = json.loads(corpo); return [200, '', {'Location': 'https://www.googleapis.com/upload/drive/v3/files?uploadType=resumable&upload_id=' + k}]
            by = base64.b64decode(corpo[4:]); m = s.sess[q['upload_id']]; fid = 'p%d' % s.n; s.n += 1; s.saliti += 1
            s.f[fid] = s._tocca({'id': fid, 'name': m['name'], 'parents': m['parents'], 'mimeType': 'application/pdf', 'appProperties': m['appProperties'], 'sha256Checksum': hashlib.sha256(by).hexdigest(), 'body': ''}); return [200, json.dumps({'id': fid})]
        if u.path.endswith('/generateIds'): s.n += 1; return [200, json.dumps({'ids': ['r%d' % s.n]})]
        if u.path.startswith('/upload/') and s.rotto and 'dati.json' not in corpo[:300]: return [500, 'guasto']
        if u.path.startswith('/upload/'):   # registrazioni e foto: grandezza e impronta dei byte veri, e l'id riservato
            c = json.loads(corpo); by = base64.b64decode(c['b64']); i = u.path.split('/')[-1]; i = '' if i == 'files' else i; fid = i or c['meta'].get('id') or 'f%d' % s.n; s.n += 1
            if i and i not in s.f: return [404, '404 File not found']
            if not i and fid in s.f: return [409, '409 id già usato']
            if c['meta']['name'] != 'dati.json': s.altri += 1
            x = s.f.setdefault(fid, {'id': fid, 'parents': c['meta'].get('parents')}); x.update(name=c['meta']['name'], body=c['testo'], mimeType='application/json', size=str(len(by)), sha256Checksum=hashlib.sha256(by).hexdigest()); return [200, json.dumps({k: v for k, v in s._tocca(x).items() if k != 'body'})]
        if metodo == 'GET' and u.path.endswith('/files'):
            par = re.search(r"'([^']+)' in parents", t); imp = re.search(r"key='imcHash' and value='([^']+)'", t); bib = par and s.f.get(par[1], {}).get('name') in ('Biblioteca app', 'Lezioni audio', 'Allegati app') and not imp and 'name' not in t
            if bib:
                s.elenchi += 1; g = s.guasto
                if g == 'errore' or g == 'pagina2' and q.get('pageToken'): return [503, 'guasto']
                if g == 'incompleto': return [200, json.dumps({'files': [], 'incompleteSearch': True})]
                if g == 'vuoto': s.guasto = ''; return [200, json.dumps({'files': []})]
            if bib or imp:
                l = [{k: v for k, v in x.items() if k != 'body'} for x in s.f.values() if not s.via(x) and par[1] in (x.get('parents') or []) and (not imp or (x.get('appProperties') or {}).get('imcHash') == imp[1])]
                da = int(q.get('pageToken') or 0); return [200, json.dumps({'files': l[da:da + 5], **({'nextPageToken': str(da + 5)} if len(l) > da + 5 else {})})]
            r = super().chiama(metodo, url, corpo); j = json.loads(r[1]); j['files'] = [x for x in j['files'] if not s.via(s.f[x['id']])]; return [r[0], json.dumps(j)]
        if metodo == 'GET' and u.path.split('/')[-1] in s.f and s.guasto == 'uno': return [503, 'guasto']
        r = super().chiama(metodo, url, corpo); i = u.path.split('/')[-1]
        if metodo == 'GET' and i in s.f and 'alt' not in q: r = [r[0], json.dumps({**json.loads(r[1]), 'trashed': s.via(s.f[i])})]   # come Drive: nel cestino anche se lo è solo la cartella
        return r
    def pdf(s): return [x for x in s.f.values() if x.get('mimeType') == 'application/pdf']
    def in_cartella(s, nome): c = {x['id'] for x in s.f.values() if x['name'] == nome}; return [x for x in s.f.values() if set(x.get('parents') or []) & c]
    def vivi(s, nome): return {x['sha256Checksum'] for x in s.in_cartella(nome) if not s.via(x) and x.get('size') != '0'}
    def buoni(s): return {x['sha256Checksum'] for x in s.pdf() if not s.via(x)}
srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); err = []
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → ' + str(d)[:300]), flush=True)
    if not c: err.append(m)
METTI = """async n => { const c = await caches.open('imc-pdf'), imp = [], T = ['Anatomia', 'Statistics', 'Diritto', 'Modern History'];
  for (let i = 0; i < n; i++) { const by = new TextEncoder().encode('%PDF-1.4 ' + i + ' ' + 'x'.repeat(200 + i)), h = Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', by)), x => x.toString(16).padStart(2, '0')).join('');
    imp.push(h); await c.put(location.origin + '/__pdf/' + encodeURIComponent('locale-' + h), new Response(new Blob([by], { type: 'application/pdf' })));
    await Stato.salva({ id: 'lib-' + i, type: 'libro', updatedAt: 0, titolo: T[i % 4] + ' ' + i, materia: '', pdf: [{ id: 'locale-' + h, nome: T[i % 4] + ' ' + i + '.pdf', pagine: 3 }] }); }
  return imp; }"""
QUI = "async () => (await (await caches.open('imc-pdf')).keys()).length"
SEGNATI = "() => Stato.tutti('libro').filter(l => l.pdf[0].drive).length"
with sync_playwright() as pw:
    b = pw.chromium.launch(); N = 12
    def pronto():
        d = DrivePdf(); g = drive_finto.dispositivo(b, BASE, d); g.set_viewport_size({'width': 360, 'height': 780}); a_mano(g); sync(g); imp = g.evaluate(METTI, N); sync(g)   # la copia parte in sottofondo: prima si aspetta lei, poi l'ultima modifica
        g.wait_for_function(SEGNATI.replace('.length', '.length === %d' % N), timeout=40000); tutto_su(g); assert d.buoni() == set(imp); d.elenchi = d.saliti = 0; d.f0 = {k: bool(v.get('trashed')) for k, v in d.f.items()}; return d, g, set(imp)
    def esci(g):
        """«Esci e cancella»: torna 'uscito', oppure il testo della domanda o dell'avviso."""
        g.evaluate("() => { document.querySelectorAll('#avvisi .avviso, .aiuto').forEach(x => x.remove()); window.__qui = 1; void Privacy.esci(true); }")
        g.wait_for_function("() => !window.__qui || document.querySelector('.dialogo') || /Non cancello nulla/.test(document.querySelector('#avvisi')?.textContent || '')", timeout=60000); g.wait_for_load_state()
        return g.evaluate("() => !window.__qui ? 'uscito' : (document.querySelector('.dialogo') || document.querySelector('#avvisi')).textContent")
    d, g, imp = pronto(); r = esci(g); ok(r == 'uscito' and g.evaluate(QUI) == 0 and d.saliti == 0 and d.elenchi == 3, 'V1 copie a posto: esce, l’elenco si legge una volta (3 pagine), niente ricaricato', (r, d.elenchi, d.saliti)); g.context.close()
    def cestina(d): [x.update(trashed=True) for x in d.pdf()]
    def elimina(d): [d.f.pop(x['id']) for x in d.pdf()]
    def cartella(d): [x.update(trashed=True) for x in d.f.values() if x['name'] == 'Biblioteca app']
    def quattro(d): [x.update(trashed=True) for x in d.pdf()[3:7]]
    def altra(d): d.pdf()[2].update(sha256Checksum='0' * 64)
    def spostati_via(d): d.f['altrove'] = {'id': 'altrove', 'name': 'Libri miei', 'mimeType': CART, 'parents': ['root'], 'trashed': True, 'createdTime': '2026', 'modifiedTime': '2026'}; [x.update(parents=['altrove']) for x in d.pdf()[:4]]
    for nome, fai, quanti in (('spostati in una cartella nel cestino', spostati_via, 4), ('tutti nel cestino', cestina, N), ('eliminati', elimina, N), ('cartella nel cestino', cartella, N), ('quattro nel cestino', quattro, 4), ('una copia di un’altra versione', altra, 1)):
        d, g, imp = pronto(); fai(d); d.f0 = {k: bool(v.get('trashed')) for k, v in d.f.items()}; r = esci(g)
        ok(r == 'uscito' and g.evaluate(QUI) == 0 and imp <= d.buoni() and d.saliti == quanti, 'V2 %s: ricopia %d PDF su Drive, poi esce' % (nome, quanti), (r, 'su Drive %d di %d' % (len(imp & d.buoni()), N), 'saliti', d.saliti))
        ok(all(k in d.f and bool(d.f[k].get('trashed')) == v for k, v in d.f0.items()), 'V7 %s: su Drive niente cancellato né tolto dal cestino' % nome); g.context.close()
    def spostati(d): d.f['altrove'] = {'id': 'altrove', 'name': 'Libri miei', 'mimeType': CART, 'parents': ['root'], 'createdTime': '2026', 'modifiedTime': '2026'}; [x.update(parents=['altrove']) for x in d.pdf()[:4]]
    def rinomina(d): [x.update(name='Libri miei') for x in d.f.values() if x['name'] == 'Biblioteca app']
    for nome, fai in (('quattro spostati in un’altra cartella', spostati), ('cartella rinominata', rinomina)):
        d, g, imp = pronto(); fai(d); r = esci(g); ok(r == 'uscito' and d.saliti == 0 and imp <= d.buoni(), 'V8 %s: nessuna domanda, nessun doppione' % nome, (r, d.saliti)); g.context.close()
    d, g, imp = pronto(); quattro(d); d.rotto = True; r = esci(g); ok('4 PDF' in r and g.evaluate(QUI) == N, 'V3 la copia non riesce: chiede, con il numero giusto', r)
    if r != 'uscito': g.get_by_role('button', name='Annulla', exact=True).click(); g.wait_for_function("() => !document.querySelector('.dialogo')"); ok(g.evaluate(QUI) == N and g.evaluate('() => Drive.collegato'), 'V3 «Annulla»: i PDF restano e non si esce')
    g.context.close()
    for guasto in ('errore', 'incompleto', 'pagina2', 'uno'):
        d, g, imp = pronto(); quattro(d) if guasto == 'pagina2' else cestina(d); d.guasto = guasto; r = esci(g); ok('Non cancello nulla' in r and g.evaluate(QUI) == N and g.evaluate(SEGNATI) == N, 'V4 elenco %s: non cancella, e non tocca i segni' % guasto, (r, g.evaluate(SEGNATI))); g.context.close()
    d, g, imp = pronto(); d.guasto = 'vuoto'; r = esci(g); ok(r == 'uscito' and d.saliti == 0 and imp <= d.buoni(), 'V5 elenco vuoto per sbaglio: guarda i file, niente ricaricato', (r, d.saliti)); g.context.close()
    for nome, fai in (('quattro nel cestino', quattro), ('elenco in errore', lambda d: (cestina(d), setattr(d, 'guasto', 'errore')))):
        d, g, imp = pronto(); fai(d); g.evaluate("async () => { const r = Stato.prendi(Privacy.idDispositivo()); r.revocato = true; await Stato.salva(r); }"); sync(g)
        if 'errore' in nome: ok(g.evaluate(QUI) == N and g.evaluate('() => Drive.collegato'), 'V6 «Salva e scollega», %s: non svuota' % nome, g.evaluate(QUI))
        else:
            for _ in range(4):
                if not g.evaluate('() => Drive.collegato'): break
                sync(g)
            ok(not g.evaluate('() => Drive.collegato') and g.evaluate(QUI) == 0 and imp <= d.buoni(), 'V6 «Salva e scollega», %s: ricopia, poi svuota' % nome, (g.evaluate(QUI), len(imp & d.buoni())))
        g.context.close()
    for con in (True, False):
        d, g, imp = pronto(); g.evaluate("async () => { await Privacy.conProteggi(); }"); con or g.evaluate("async () => { await caches.delete('imc-pdf'); }")
        r = g.evaluate("() => Proteggi.cambio('prima@prova.it').then(() => '', e => e.message)"); atteso = 'Su questo dispositivo ci sono PDF di prima@prova.it, e da qui non posso controllare se la copia su Drive c’è ancora. Rientra con prima@prova.it, tocca «Esci e cancella i dati da qui», poi cambia account. Se non puoi più rientrare: Altro › Dati e backup › I miei dati, «Cancella i dati da qui».' if con else ''
        ok(r == atteso, 'V9 cambio di account %s' % ('con PDF di prima: si ferma e lo dice' if con else 'senza PDF: come sempre'), r); g.context.close()
    # registrazioni e foto (D: si perdevano allo stesso modo). Due lezioni, tre foto in due appunti (una citata da tutti e due)
    ALTRO = """async () => { await Privacy.conProteggi(); const h = async b => Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', b)), x => x.toString(16).padStart(2, '0')).join(''), audio = [], foto = [];
      for (const [i, nome] of ['Cellula e membrana', 'Standard error'].entries()) { const p = [0, 1].map(k => new Uint8Array(4000).map((_, j) => (i * 31 + k * 7 + j * 13) % 256)), id = 'reg-' + i;
        await Proteggi.negozio('readwrite', (r, z) => { p.forEach((x, k) => z.put(new Blob([x], { type: 'audio/mp4' }), id + '|' + String(k).padStart(6, '0'))); r.put({ id, nome, tipo: 'audio/mp4', n: 2, quando: '2026-12-2' + i + 'T08:00:00Z' }, id); }); audio.push(await h(await new Blob(p).arrayBuffer())); }
      const rif = []; for (let i = 0; i < 3; i++) { const s = 'data:image/png;base64,' + btoa('foto ' + i + 'y'.repeat(90 + i)); foto.push(await h(new TextEncoder().encode(s))); rif.push(await Allegati.metti(s)); }
      const im = s => ({ x: 0, y: 0, w: 9, h: 9, s }); for (const [id, l] of [['ap-1', [0, 1]], ['ap-2', [1, 2]]]) await Stato.salva({ id, type: 'appunto', updatedAt: 0, titolo: id, testo: '', creato: '2026-12-25', mano: { t: [], h: 900, im: l.map(i => im(rif[i])) } });
      return [audio, foto]; }"""
    RESTA = "async () => { const r = await Proteggi.negozio('readonly', x => x.count()), d = await new Promise(k => { const q = indexedDB.open('imc-allegati'); q.onsuccess = () => k(q.result); q.onerror = () => k(null); }); if (!d || !d.objectStoreNames.contains('img')) return [r, 0]; return [r, await new Promise(k => { const q = d.transaction('img').objectStore('img').count(); q.onsuccess = () => { d.close(); k(q.result); }; })]; }"
    LA, FO = 'Lezioni audio', 'Allegati app'
    def ricco():
        d = DrivePdf(); g = drive_finto.dispositivo(b, BASE, d); g.set_viewport_size({'width': 360, 'height': 780}); a_mano(g); sync(g); a, f = g.evaluate(ALTRO); sync(g); g.evaluate("() => Proteggi.caricaAudio('')"); tutto_su(g)
        assert d.vivi(LA) == set(a) and d.vivi(FO) == set(f), (len(d.vivi(LA)), len(d.vivi(FO))); d.altri = 0; return d, g, set(a), set(f)
    def tipo(fai):
        return lambda d: [fai(d, x) for n in (LA, FO) for x in d.in_cartella(n)]
    cestino = tipo(lambda d, x: x.update(trashed=True)); via = tipo(lambda d, x: d.f.pop(x['id'])); vuoti = tipo(lambda d, x: x.update(size='0', body='', sha256Checksum=hashlib.sha256(b'').hexdigest()))
    cartelle = lambda d: [x.update(trashed=True) for x in list(d.f.values()) if x['name'] in (LA, FO)]
    d, g, a, f = ricco(); r = esci(g); ok(r == 'uscito' and d.altri == 0, 'V10 registrazioni e foto a posto: nessuna domanda, niente in salita', (r, d.altri)); g.context.close()
    for nome, fai in (('nel cestino', cestino), ('eliminate', via), ('cartelle nel cestino', cartelle)):
        d, g, a, f = ricco(); fai(d); r = esci(g); ok(r == 'uscito' and d.vivi(LA) == a and d.vivi(FO) == f, 'V11 registrazioni e foto %s: ricopiate, poi esce' % nome, (r, len(d.vivi(LA) & a), len(d.vivi(FO) & f))); g.context.close()
    d, g, a, f = ricco(); vuoti(d); r = esci(g); audio_ok = d.vivi(LA) == a; ok(audio_ok and (r == 'uscito' and d.vivi(FO) == f or '3 immagini' in r and g.evaluate(RESTA)[1] == 3), 'V11 file da 0 byte: audio ricaricato, foto ricaricate o chieste col numero giusto', (r, len(d.vivi(LA) & a), len(d.vivi(FO) & f))); g.context.close()
    for nome, fai in (('troncate', lambda x: x.update(size=str(int(x['size']) // 2), body=x['body'][:len(x['body']) // 2], sha256Checksum='3' * 64)), ('con gli stessi byte in numero ma diverse', lambda x: x.update(sha256Checksum='4' * 64))):   # per le foto si guardavano solo il nome e «non vuota»
        d, g, a, f = ricco(); v = d.in_cartella(FO)[:2]; [fai(x) for x in v]; v = {x['id']: x['sha256Checksum'] for x in v}; r = esci(g); ok(r == 'uscito' and d.vivi(FO) >= f and d.altri == 2 and all(d.f[k]['sha256Checksum'] == h and not d.f[k].get('trashed') for k, h in v.items()), 'V17 due foto %s: ricopiate come file nuovi, i vecchi restano, poi esce' % nome, (r, d.altri, len(d.vivi(FO) & f))); g.context.close()
    d, g, a, f = ricco(); [x.update(sha256Checksum='4' * 64) for x in d.in_cartella(FO)[:2]]; d.rotto = True; r = esci(g); ok('2 immagini' in r and g.evaluate(RESTA)[1] == 3, 'V17 foto con altri byte e la copia nuova non riesce: chiede, col numero giusto', r); g.context.close()
    # V18 (E, 26/12): si guardano tutte le foto che sono qui, non solo quelle degli appunti vivi
    d, g, a, f = ricco(); g.evaluate("async () => { await Stato.elimina('ap-2'); }"); sync(g); tutto_su(g); cestino(d); d.altri = 0; r = esci(g); ok(r == 'uscito' and d.vivi(FO) == f, 'V18 foto citata solo da un appunto eliminato (chi lo ripristina la rivuole): ricopiata anche quella', (r, len(d.vivi(FO) & f))); g.context.close()
    d, g, a, f = ricco(); g.evaluate("() => new Promise(k => { const q = indexedDB.open('imc-allegati'); q.onsuccess = () => { const t = q.result.transaction('img', 'readwrite'); t.objectStore('img').clear(); t.oncomplete = () => { q.result.close(); k(); }; }; })"); cestino(d); r = esci(g)
    ok(d.vivi(FO) == f and r == 'uscito', 'V18 archivio delle foto svuotato sotto la finestra: quelle ancora in memoria si ricopiano', (r, len(d.vivi(FO) & f))); g.context.close()
    # V19 PDF presi da Drive (D: E17; A): l'app non li ricarica, la copia di qui può essere l'ultima. `quanti` da Drive, l'ultimo a pezzi se `grande`
    PRENDI = """async ([n, grande]) => { const c = await caches.open('imc-pdf'), u = JSON.parse(localStorage.getItem('imc-pdf-uso') || '{}'), o = [], q = k => location.origin + '/__pdf/' + encodeURIComponent(k);
      for (let i = 0; i < n; i++) { const g = grande && i === n - 1, t = '%PDF-1.4 da Drive ' + i + ' ' + 'z'.repeat(g ? 5e6 : 300 + i), by = new TextEncoder().encode(t), k = 'dr-' + i + '@2026-12-01T00:00:00Z', nome = ['Lezione', 'Slides'][i % 2] + ' ' + i + '.pdf';
        if (g) { await c.put(q(k + '#0'), new Response(by.slice(0, 4194304))); await c.put(q(k + '#1'), new Response(by.slice(4194304))); await c.put(q(k + '#ok'), new Response('' + by.length)); } else await c.put(q(k), new Response(by));
        u[k] = Date.now() + i; o.push([nome, t, Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', by)), x => x.toString(16).padStart(2, '0')).join('')]);
        await Stato.salva({ id: 'ld-' + i, type: 'libro', updatedAt: 0, titolo: nome, materia: '', pdf: [{ id: 'dr-' + i, nome, pagine: 3 }] }); }
      localStorage.setItem('imc-pdf-uso', JSON.stringify(u)); return o; }"""
    def presi(n=5, grande=False, d=None, g=None):
        if not d: d = DrivePdf(); g = drive_finto.dispositivo(b, BASE, d); g.set_viewport_size({'width': 360, 'height': 780}); a_mano(g); sync(g)
        for i, (nome, t, h) in enumerate(g.evaluate(PRENDI, [n, grande])): d.f['dr-%d' % i] = d._tocca({'id': 'dr-%d' % i, 'name': nome, 'parents': ['root'], 'mimeType': 'application/pdf', 'size': str(len(t)), 'sha256Checksum': h, 'body': t})
        sync(g); tutto_su(g); d.saliti = d.altri = 0; return d, g
    def no(d, *ii): return [d.f['dr-%d' % i] for i in ii]
    UNA, DUE = 'Su Drive non trovo più una copia uguale di questo PDF: ', 'Su Drive non trovo più una copia uguale di questi PDF: '
    def divieto(testo): return lambda d: setattr(d, 'prima', lambda m, u, c: (403, testo) if m == 'GET' and u.endswith('/dr-1') else None)
    CASI = [('intatti, uno a pezzi', lambda d: None, 'uscito'), ('rinominati e spostati, con la data nuova', lambda d: [d._tocca(x).update(name='altro.pdf', parents=['d9']) for x in no(d, 0, 1, 2)], 'uscito'),
        ('uno nel cestino', lambda d: no(d, 1)[0].update(trashed=True), UNA + 'Slides 1.pdf. '), ('uno a pezzi nel cestino', lambda d: no(d, 4)[0].update(trashed=True), UNA + 'Lezione 4.pdf. '),
        ('due eliminati per sempre', lambda d: [d.f.pop('dr-0'), d.f.pop('dr-1')], DUE + 'Lezione 0.pdf, Slides 1.pdf. '), ('quattro nel cestino', lambda d: [x.update(trashed=True) for x in no(d, 0, 1, 2, 3)], ' e un altro. '),
        ('tutti nel cestino', lambda d: [x.update(trashed=True) for x in no(d, *range(5))], ' e altri 2. '), ('permesso tolto', divieto('{"error":{"code":403,"message":"The user does not have sufficient permissions for this file."}}'), UNA + 'Slides 1.pdf. '),
        ('stessa misura, contenuto diverso', lambda d: no(d, 1)[0].update(sha256Checksum='5' * 64), UNA + 'Slides 1.pdf. '), ('da 0 byte', lambda d: no(d, 1)[0].update(size='0', body='', sha256Checksum=hashlib.sha256(b'').hexdigest()), UNA + 'Slides 1.pdf. '),
        ('troppe richieste (403)', divieto('{"error":{"code":403,"message":"User Rate Limit Exceeded."}}'), 'Non cancello nulla'), ('Drive guasto su uno', lambda d: setattr(d, 'prima', lambda m, u, c: (500, 'guasto') if m == 'GET' and u.endswith('/dr-1') else None), 'Non cancello nulla'),
        ('Drive non dà nessuna impronta', lambda d: [x.pop('sha256Checksum', 0) for x in d.f.values()], 'uscito'), ('senza impronta e troncato', lambda d: [x.pop('sha256Checksum', 0) for x in d.f.values()] + [no(d, 1)[0].update(body='%PDF-1.4 da')], UNA + 'Slides 1.pdf. ')]
    for nome, fai, atteso in CASI:
        d, g = presi(5, True); prima = g.evaluate(QUI); fai(d); r = esci(g); giusto = r == atteso if atteso == 'uscito' else atteso in r and g.evaluate(QUI) == prima
        if atteso != 'uscito' and 'Non cancello' not in atteso: giusto = giusto and g.evaluate("() => { const x = document.querySelector('.dialogo'); return x.scrollWidth <= x.clientWidth + 1 && !/eliminat/.test(x.textContent); }")
        ok(giusto and d.saliti == d.altri == 0, 'V19 PDF presi da Drive, %s: %s' % (nome, 'esce senza domande' if atteso == 'uscito' else 'si ferma' if 'Non' in atteso else 'chiede e dice quali'), (r, d.saliti, d.altri))
        if nome == 'uno nel cestino':
            g.locator('.dialogo').screenshot(path=os.path.join(os.environ.get('FOTO', '/tmp'), 'v19.png')); g.get_by_role('button', name='Annulla', exact=True).click(); t = g.evaluate("async () => (await PdfCache.intero('dr-1', undefined, '2026-12-01T00:00:00Z', true)).length"); ok(t > 300 and g.evaluate('() => Drive.collegato'), 'V19 «Annulla»: il PDF si apre ancora, e non si esce', t)
            r = esci(g); g.get_by_role('button', name='Esci e cancellale').click(); g.wait_for_function('() => !window.__qui', timeout=30000); g.wait_for_load_state(); ok(g.evaluate(QUI) == 0, 'V19 «Esci e cancellale»: esce, una domanda sola')
        g.context.close()
    d, g, imp = pronto(); presi(5, False, d, g); quattro(d); [x.update(trashed=True) for x in no(d, 0, 1)]; d.rotto = True; r = esci(g); ok('4 PDF della Biblioteca' in r and DUE + 'Lezione 0.pdf, Slides 1.pdf. ' in r, 'V19 misti: una domanda sola, quelli del dispositivo e quelli di Drive', r); g.context.close()
    d, g = presi(); r = g.evaluate("() => Proteggi.cambio('prima@prova.it').then(() => 'passa', e => e.message)") if g.evaluate("() => Privacy.conProteggi().then(() => 1)") else ''; ok(r.startswith('Su questo dispositivo ci sono PDF di prima@prova.it'), 'V19 cambio di account con PDF presi da Drive: ci si ferma', r)
    no(d, 1)[0].update(trashed=True); g.evaluate("() => { void caricaChunk('backup.js', () => typeof Backup !== 'undefined').then(() => Backup.cancellaQui()); }"); g.locator('.dialogo').wait_for(); t = g.inner_text('.dialogo'); ok(UNA + 'Slides 1.pdf. ' in t and 'Non riesco' not in t and g.get_by_role('button', name='Cancella i dati', exact=True).count() == 1, 'V19 «Cancella i dati da qui»: lo dice, e si può', t); g.context.close()
    for risposta in ('Annulla', 'Cancella i dati'):
        d, g = presi(); no(d, 1)[0].update(trashed=True); g.evaluate("async () => { const r = Stato.prendi(Privacy.idDispositivo()); r.revocato = true; await Stato.salva(r); void Drive.sincronizza(false); }"); g.locator('.dialogo').wait_for(timeout=30000); t = g.inner_text('.dialogo'); g.get_by_role('button', name=risposta, exact=True).click()
        g.wait_for_function("() => !Drive.collegato || /1 PDF di cui su Drive non c’è più una copia uguale/.test(Drive.stato.messaggio)", timeout=30000); z = [g.evaluate(QUI), g.evaluate('() => Drive.collegato')]
        ok(UNA + 'Slides 1.pdf. ' in t and z == ([5, True] if risposta == 'Annulla' else [0, False]), 'V19 «Salva e scollega», risposta «%s»: %s' % (risposta, 'non cancella e lo dice' if risposta == 'Annulla' else 'cancella ed esce'), (t, z)); g.context.close()
    # V20 (E19): due file con lo stesso nome, il più recente rovinato: un altro dispositivo vede la foto buona
    d, g, a, f = ricco(); x = d.in_cartella(FO)[0]; d.f['rov'] = d._tocca({**x, 'id': 'rov', 'body': x['body'][:20], 'sha256Checksum': '6' * 64}); r = esci(g); g.context.close(); g = drive_finto.dispositivo(b, BASE, d); a_mano(g); sync(g)
    v = g.evaluate("async () => { const o = []; for (const r of new Set(Stato.tutti('appunto').flatMap(a => a.mano.im.map(i => i.s)))) o.push(await Allegati.risolvi(r)); return o; }"); ok(r == 'uscito' and len(v) == 3 and all(t.startswith('data:image/png') for t in v), 'V20 due file con lo stesso nome, il più recente rovinato: si vede la foto buona', (r, [t[:12] for t in v])); g.context.close()
    # più lunga su Drive e diversa: è un altro audio (R60, 27/12). Resta com'è, e accanto se ne salva una uguale a quella di qui
    def lunga(d): d.in_cartella(LA)[0].update(size='99999', sha256Checksum='1' * 64)
    accanto = lambda d, a: a <= d.vivi(LA) and '1' * 64 in d.vivi(LA) and d.altri == 1
    def muta(d): x = d.in_cartella(LA)[0]; x.pop('sha256Checksum'); x.update(body='x' * int(x['size'])); return x['id']   # stessa grandezza, altri byte, e Drive non dà l'impronta
    d, g, a, f = ricco(); lunga(d); r = esci(g); ok(r == 'uscito' and accanto(d, a), 'V14 registrazione più lunga su Drive: non si tocca, se ne salva una uguale accanto, poi esce', (r, d.altri)); g.context.close()
    d, g, a, f = ricco(); [d.f.pop(x['id']) for x in d.in_cartella(LA)]; no = []; vero = d.chiama; d.chiama = lambda m, u, c: (lambda x: (no.append(x[0]) if m == 'POST' and '/upload/' in u else 0, x)[1])(vero(m, u, c)); g.evaluate("() => Privacy.conAltrui().then(() => CopieVere.sicure())")
    ok(409 not in no and d.vivi(LA) == a and d.altri == 2, 'V14 registrazioni eliminate: un caricamento ciascuna, nessun rifiuto', (no, d.altri)); g.context.close()
    d, g, a, f = ricco(); cestino(d); r = g.evaluate("""async () => { await Privacy.conAltrui(); await caricaChunk('audio-drive.js', () => typeof AudioDrive !== 'undefined'); const D = Drive.per(), reg = await Proteggi.negozio('readonly', x => x.getAll()), m = reg[0];
      await Proteggi.negozio('readwrite', x => x.put({ ...m, drive: 'nuovo-altra-finestra' }, m.id)); await AudioDrive.controlla(D, [m], new Map()); const y = await Proteggi.negozio('readonly', x => x.get(m.id)); return [y.drive, y.mis === m.mis]; }""")
    ok(r == ['nuovo-altra-finestra', True], 'V14 un’altra finestra ha appena finito la copia: il segno nuovo resta', r); g.context.close()
    # V14-bis (27/12, E): «Annulla» e subito di nuovo «Esci e cancella». La copia partita con la sincronizzazione dell'uscita si accontentava di «più lunga su Drive»: la seconda volta la registrazione spariva senza domanda. Qui la copia non riesce mai
    def lunga_ferma(d): lunga(d); d.rotto = True
    def foto_rotta(d): d.in_cartella(FO)[0].update(size='5', body='altro', sha256Checksum=hashlib.sha256(b'altro').hexdigest()); d.rotto = True
    def pdf_altro(d): d.pdf()[2].update(sha256Checksum='0' * 64); d.rotto = True
    for cosa, prep, fai in (('1 registrazione audio', ricco, lunga_ferma), ('1 immagine', ricco, foto_rotta), ('1 PDF della Biblioteca', pronto, pdf_altro)):
        d, g, *_ = prep(); fai(d); r = [esci(g)]
        while len(r) < 3 and g.locator('.dialogo').count():
            g.get_by_role('button', name='Annulla', exact=True).click(); g.wait_for_function("() => !document.querySelector('.dialogo')"); r.append(esci(g))
        ok(len(r) == 3 and all(cosa in x for x in r), 'V14-bis %s, «Annulla» e subito di nuovo: chiede ogni volta' % cosa, [x[:90] for x in r]); g.context.close()
    # R60 (27/12, D e A): lo stesso alla prima uscita, senza misura (le registrazioni di prima del 25/12), e con la copia automatica che finisce tardi: a metà del controllo, o dopo l'ultimo
    PREPARA = """async ([id, come]) => { await Privacy.conAltrui(); await caricaChunk('audio-drive.js', () => typeof AudioDrive !== 'undefined'); const tutte = () => Proteggi.negozio('readonly', x => x.getAll()), m = (await tutte()).find(x => x.drive === id);
      delete m.mis; await Proteggi.negozio('readwrite', x => { x.put(m, m.id); }); const c = AudioDrive.carica, fo = AudioDrive.foto, re = CopieVere.resta;
      if (come === 'a metà del controllo') { let via; const p = new Promise(k => { via = k; }); AudioDrive.carica = async (...a) => { await p; return c(...a); }; AudioDrive.foto = async (...a) => { via(); await Proteggi.inCorso; AudioDrive.foto = fo; return fo(...a); }; void Proteggi.caricaAudio(); }
      if (come === 'dopo l’ultimo controllo') CopieVere.resta = async () => { await c(Drive.per(), (await tutte()).filter(Proteggi.daCaricare)); return re(); }; }"""
    for come in ('quando capita', 'a metà del controllo', 'dopo l’ultimo controllo'):
        d, g, a, f = ricco(); lunga(d); g.evaluate(PREPARA, [d.in_cartella(LA)[0]['id'], come]); r = esci(g)
        ok(accanto(d, a) if r == 'uscito' else '1 registrazione audio' in r and g.evaluate(RESTA)[0] == 2, 'R60 più lunga su Drive, senza misura, la copia automatica finisce %s: salvata accanto, o chiede' % come, (r[:90], d.altri)); g.context.close()
        d, g, a, f = ricco(); lunga_ferma(d); g.evaluate(PREPARA, [d.in_cartella(LA)[0]['id'], come]); r = esci(g); ok('1 registrazione audio' in r and g.evaluate(RESTA)[0] == 2, 'R60 e se la copia non riesce, %s: chiede' % come, r[:90]); g.context.close()
    d, g, a, f = ricco(); lunga(d); g.evaluate(PREPARA, [d.in_cartella(LA)[0]['id'], '']); g.evaluate("async () => { for (let i = 0; i < 10; i++) await Proteggi.caricaAudio(); }"); ok(accanto(d, a) and g.evaluate("() => Proteggi.soloQui().then(x => x.audio)") == 0, 'R60 dieci sincronizzazioni: un caricamento solo, e non resta «solo qui»', d.altri); g.context.close()
    for come in ('', 'quando capita', 'a metà del controllo', 'dopo l’ultimo controllo'):
        d, g, a, f = ricco(); i = muta(d); come and g.evaluate(PREPARA, [i, come]); r = esci(g); buoni = {x.get('sha256Checksum') for x in d.in_cartella(LA)}
        ok(d.f[i]['body'].strip('x') == '' and (a <= buoni if r == 'uscito' else '1 registrazione audio' in r and g.evaluate(RESTA)[0] == 2), 'R60 stessa grandezza, altri byte, Drive senza impronta (%s): salvata accanto, o chiede' % (come or 'segno a posto'), (r[:90], d.altri)); g.context.close()
    for caso in ('sparisce altro', 'Drive cade'):   # E12: mentre la domanda è aperta
        d, g, a, f = ricco(); lunga_ferma(d); r = esci(g); assert '1 registrazione audio' in r, r
        if caso == 'sparisce altro': d.in_cartella(LA)[1].update(size='99998', sha256Checksum='2' * 64)
        else: d.prima = lambda m, u, c: (503, 'guasto') if m == 'GET' else None
        g.get_by_role('button', name='Esci e cancellale').click(); g.wait_for_function("() => /2 registrazioni audio/.test(document.querySelector('.dialogo')?.textContent || '') || /Non cancello nulla/.test(document.querySelector('#avvisi')?.textContent || '')", timeout=30000)
        t = g.inner_text('body'); ok(g.evaluate(RESTA)[0] == 2 and ('2 registrazioni audio' in t if caso == 'sparisce altro' else 'Non cancello nulla' in t), 'V15 con la domanda aperta %s: non cancella, %s' % (caso, 'richiede col numero nuovo' if caso == 'sparisce altro' else 'e lo dice'), t[-200:]); g.context.close()
    d, g, a, f = ricco(); d.in_cartella(LA)[0].update(sha256Checksum='0' * 64); r = esci(g); ok(r == 'uscito' and d.vivi(LA) == a | {'0' * 64} and d.altri == 1, 'V11 registrazione con gli stessi byte in numero ma diversi: non si copre, se ne salva una uguale accanto', (r, d.altri)); g.context.close()
    d, g, a, f = ricco(); cestino(d); d.rotto = True; r = esci(g); ok(r != 'uscito' and g.evaluate(RESTA) == [2, 3] and ('2 registrazioni' in r and '3 immagini' in r or 'Non cancello nulla' in r), 'V12 non si riesce a ricopiare: non cancella da solo, e i numeri sono giusti', (r, r != 'uscito' and g.evaluate(RESTA))); g.context.close()
    d, g, a, f = ricco(); cestino(d); d.prima = lambda m, u, c: (503, 'guasto') if m == 'GET' and u.endswith('/files') is False and '/files/' in u and u.split('/')[-1][:1] == 'r' else None; r = esci(g)
    ok('Non cancello nulla' in r and g.evaluate(RESTA) == [2, 3], 'V12 Drive non dice se la registrazione c’è: non cancella', (r, r != 'uscito' and g.evaluate(RESTA))); g.context.close()
    d, g, a, f = ricco(); cestino(d); g.evaluate("async () => { const i = imp(); i.audioSuDrive = false; await Stato.salva(i); }"); r = esci(g); ok('2 registrazioni audio' in r and g.evaluate(RESTA)[0] == 2, 'V12 copia dell’audio spenta e copie sparite: chiede', r); g.context.close()
    d, g, a, f = ricco(); r = g.evaluate("() => Proteggi.cambio('prima@prova.it').then(() => '', e => e.message)"); ok(r.startswith('Su questo dispositivo ci sono registrazioni o foto di prima@prova.it, e da qui non posso controllare') and d.altri == 0, 'V9 cambio di account: nomina solo ciò che c’è, niente sale nel Drive nuovo', (r, d.altri))
    ok(g.evaluate('() => Allegati.attesa().length') == 0, 'V9 e le foto non risultano «in attesa»')
    chiede = "() => { document.querySelectorAll('.dialogo').forEach(x => x.closest('dialog')?.close()); void caricaChunk('backup.js', () => typeof Backup !== 'undefined').then(() => Backup.cancellaQui()); }"
    FR = 'Non riesco a controllare se le copie su Drive ci sono ancora: registrazioni e foto potrebbero essere solo qui.'
    g.evaluate(chiede); g.locator('.dialogo').wait_for(); t = g.inner_text('.dialogo'); ok('Non riesco' not in t and 'Solo qui ci sono anche' not in t, 'V13 «Cancella i dati da qui», copie a posto: nessuna frase in più', t); g.get_by_role('button', name='Annulla', exact=True).click()
    d.guasto = 'errore'; d.prima = lambda m, u, c: (503, 'guasto') if m == 'GET' else None; g.evaluate(chiede); g.locator('.dialogo').wait_for(); t = g.inner_text('.dialogo')
    ok(FR in t and g.get_by_role('button', name='Cancella i dati', exact=True).count() == 1 and g.evaluate("() => { const x = document.querySelector('.dialogo'); return x.scrollWidth <= x.clientWidth + 1; }"), 'V13 Drive non risponde: lo dice, i pulsanti sono gli stessi, 360 px', t); g.context.close()
    # V16: il pezzo che controlla non arriva (rete assente, primo avvio)
    d, g, a, f = ricco(); cestino(d); g.context.route('**/fonti-indice.js*', lambda r: r.abort()); g.reload(); g.wait_for_selector('.tabbar'); g.evaluate("() => { void Drive.login(); }"); g.wait_for_function('() => Drive.collegato'); a_mano(g); sync(g)
    assert g.evaluate("() => typeof CopieVere === 'undefined'"); r = esci(g); ok('Non cancello nulla' in r and g.evaluate(RESTA) == [2, 3], 'V16 il pezzo non arriva, «Esci e cancella»: non cancella e lo dice', r)
    r = g.evaluate("() => Proteggi.cambio('prima@prova.it').then(() => 'passa', e => e.message)"); ok(r != 'passa' and g.evaluate(RESTA) == [2, 3], 'V16 il pezzo non arriva, cambio di account: ci si ferma', r)
    g.evaluate(chiede); g.locator('.dialogo').wait_for(); t = g.inner_text('.dialogo'); ok('Non riesco a controllare se le copie su Drive ci sono ancora' in t, 'V16 il pezzo non arriva, «Cancella i dati da qui»: lo dice', t); g.context.close()
    b.close()
srv.shutdown(); print('\nTUTTO OK' if not err else '\nFALLITI: %d' % len(err)); raise SystemExit(1 if err else 0)
