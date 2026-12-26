"""R49 (26/12/2026, trovato da D): le copie dei PDF tolte da Drive fuori dall'app. L'app si fidava del segno `drive` del libro, e «Esci e cancella» toglieva l'ultima copia dal dispositivo
senza chiedere (12 PDF → 0). Ora prima di cancellare legge l'elenco vero di «Biblioteca app». Drive finto (tutto di prova: impronte, cestino, cartelle, elenco a pagine di 5), 360 px, IT ed EN.
- V1 copie a posto: esce e cancella, una lettura sola dell'elenco, niente ricaricato. V2 file nel cestino, eliminati, cartella nel cestino, copia di un'altra versione: si ricopia, poi esce; su Drive
  tutte le impronte. V3 la copia non riesce: chiede, «Annulla» non tocca niente. V4 elenco in errore, incompleto, o seconda pagina che manca: non cancella. V5 elenco vuoto per sbaglio: guarda i file uno per uno prima di
  ricaricare. V6 «Salva e scollega»: come l'uscita. V7 su Drive niente viene cancellato né tolto dal cestino.
  V8 file spostati o cartella rinominata: nessuna domanda, nessun doppione. V9 cambio di account: con PDF di prima qui ci si ferma e lo si dice; senza PDF, come sempre.
Uso: python3 test/copie_vere.py"""
import base64, hashlib, json, os, re
from urllib.parse import urlparse, parse_qs
from playwright.sync_api import sync_playwright
import drive_finto
from drive_finto import Drive, a_mano, sync, tutto_su
from comune import servi
drive_finto.GIS = drive_finto.GIS.replace("const [st,t]=await __drv(o.method||'GET',u,String(c));", """if(o.body instanceof Blob) c='b64:'+btoa(Array.from(new Uint8Array(await o.body.arrayBuffer()),x=>String.fromCharCode(x)).join(''));
 const [st,t,h={}]=await __drv(o.method||'GET',u,String(c));""").replace("headers:{'content-type':'application/json'}", "headers:{'content-type':'application/json',...h}")
CART = 'application/vnd.google-apps.folder'
class DrivePdf(Drive):
    """Il Drive finto di sempre, più: caricamento a riprese dei PDF con lo SHA-256 calcolato qui, ricerca per impronta, figli di una cartella cestinata invisibili, elenco a pagine."""
    def __init__(s): super().__init__(); s.sess = {}; s.guasto = ''; s.elenchi = s.saliti = 0; s.rotto = False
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
        if metodo == 'GET' and u.path.endswith('/files'):
            par = re.search(r"'([^']+)' in parents", t); imp = re.search(r"key='imcHash' and value='([^']+)'", t); bib = par and s.f.get(par[1], {}).get('name') == 'Biblioteca app' and not imp and 'name' not in t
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
        r = g.evaluate("() => Proteggi.cambio('prima@prova.it').then(() => '', e => e.message)"); atteso = 'Su questo dispositivo ci sono PDF di prima@prova.it, e da qui non posso controllare se la copia su Drive c’è ancora. Rientra con prima@prova.it, tocca «Esci e cancella i dati da qui», poi cambia account.' if con else ''
        ok(r == atteso, 'V9 cambio di account %s' % ('con PDF di prima: si ferma e lo dice' if con else 'senza PDF: come sempre'), r); g.context.close()
    b.close()
srv.shutdown(); print('\nTUTTO OK' if not err else '\nFALLITI: %d' % len(err)); raise SystemExit(1 if err else 0)
