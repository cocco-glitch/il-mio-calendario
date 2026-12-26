"""24/12/2026 (N54, condizione di B e dell'utente: i PDF non si perdono tornando a una versione vecchia dell'app). Stesso profilo e stesso indirizzo, tre passaggi: versione di adesso → quella di origin/main → di nuovo adesso.
Dati inventati, Drive finto di pdf_a_pezzi.py. Con la versione vecchia: 1) i PDF tenuti a pezzi si aprono (li riscarica), 2) senza rete dice un errore e nessuna schermata cade, 3) «Esci» non li conta come solo qui, e «Esci e cancella» toglie anche i pezzi;
4) tornando alla nuova si aprono senza rete e senza doppioni. Attrezzo a mano per un'altra versione: IMC_BASE_DIST=<dist> python3 test/ritorno_versione.py"""
import base64, functools, hashlib, http.server, os, threading
from playwright.sync_api import sync_playwright
from comune import attesa, chiudi_rete, ruolo_url
from comune_base import base
QUI = os.path.dirname(os.path.abspath(__file__)); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
with open(os.path.join(QUI, 'pdf_a_pezzi.py'), encoding='utf8') as f: S = f.read()
ns = {'hashlib': hashlib}; exec(S[S.index('def pdf('):S.index('G, P =')], ns); G = ns['pdf'](11); HG = hashlib.sha256(G).hexdigest(); B64 = base64.b64encode(G).decode()
ns = {}; a = S.index('FINTO = """'); exec(S[a:S.index('"""', a + 11) + 3], ns)
FINTO = ns['FINTO'].replace('PdfCache.opz.soglia = 5e6;', 'if (PdfCache.opz) PdfCache.opz.soglia = 5e6;').replace('x instanceof PdfAPezzi ?', "typeof PdfAPezzi !== 'undefined' && x instanceof PdfAPezzi ?")
NUOVA = os.environ.get('IMC_TEST_DIST') or os.path.join(QUI, '..', 'dist'); VECCHIA, motivo = base(); ora = [NUOVA]
if not VECCHIA: print(' FAIL la versione di confronto non c’è: ' + motivo); raise SystemExit(1)
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    def translate_path(self, p): return os.path.join(ora[0], p.split('?')[0].lstrip('/'))
    def end_headers(self): self.send_header('Cache-Control', 'no-store'); super().end_headers()
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(H)); threading.Thread(target=srv.serve_forever, daemon=True).start(); BASE = 'http://127.0.0.1:%d/' % srv.server_address[1]
METTI = """async h => { const id = 'locale-' + h; await Stato.salva({ id: 'l', type: 'libro', updatedAt: 0, nome: 'Atlante', materia: 'BIO', fonte: 'auto', mappa: null, pdf: [{ nome: 'Atlante.pdf', id, versione: h, drive: 'G9', pagine: 12 }, { nome: 'Due.pdf', id: 'G1', pagine: 12 }] }); await Stato.scritto(); return [await __e(PdfCache.prendi(id, undefined, h)), await __e(PdfCache.prendi('G1')), await __nomi()]; }"""
USA = """async h => { const id = 'locale-' + h, imp = async x => __imp(x instanceof Uint8Array ? x : await x.slice().arrayBuffer()), leggi = async f => { try { return await imp(await f()); } catch (e) { return 'errore: ' + e.message; } }, due = async () => [await leggi(() => PdfCache.prendi(id, undefined, h)), await leggi(() => PdfCache.prendi('G1'))];
  const vera = Drive.firma; Drive.firma = async () => { throw new TypeError('Failed to fetch'); }; const senza = await due(); await Privacy.conProteggi(); const solo = (await Proteggi.soloQui()).pdf; Drive.firma = vera; return { senza, solo, con: await due(), nomi: await __nomi() }; }"""
with sync_playwright() as pw:
    br = pw.chromium.launch(); ctx = br.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', service_workers='block'); chiudi_rete(ctx, forza=True)
    def apri(d):
        ora[0] = d; pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror ' + str(e))); pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar'); pg.evaluate(FINTO, [B64, B64]); return pg
    pg = apri(NUOVA); r = pg.evaluate(METTI, HG); ok(r[:2] == ['pezzi', 'pezzi'] and len(r[2]) == 8, 'adesso: due PDF tenuti a pezzi (%d voci)' % len(r[2])); pg.close()
    pg = apri(VECCHIA); r = pg.evaluate(USA, HG); vecchia = not pg.evaluate('() => !!PdfCache.intero'); print('      versione di confronto: %s%s' % (motivo, '' if vecchia else ' (conosce già i pezzi)'))
    ok(r['con'] == [HG, HG], '1 si aprono, byte giusti'); ok(not vecchia or all(x.startswith('errore: ') for x in r['senza']), '2 senza rete un errore, non un PDF monco (%s)' % r['senza']); ok(r['solo'] == 0, '3 «Esci»: nessuno risulta solo su questo dispositivo')
    pg.evaluate("() => { document.querySelectorAll('.aiuto').forEach(x => x.remove()); vai('biblioteca'); }"); ok(attesa(lambda: pg.locator('.bc-cart, .bib-riga').first.wait_for(timeout=15000)), '2 la Biblioteca si apre'); pg.close()
    pg = apri(NUOVA); r = pg.evaluate(USA, HG); ok(r['senza'] == r['con'] == [HG, HG] and len(r['nomi']) == 8, '4 di nuovo adesso: si aprono senza rete, senza doppioni (%d voci)' % len(r['nomi'])); pg.close()
    pg = apri(VECCHIA); r = pg.evaluate("async () => { await Privacy.svuotaAccount(); return __nomi(); }"); ok(r == [], '3 «Esci e cancella» con la versione vecchia: via anche i pezzi (%s)' % r); br.close()
srv.shutdown()
print('\n%s' % ('%d ERRORI' % len(err) if err else 'TUTTO OK')); [print(' -', e) for e in err]
raise SystemExit(1 if err else 0)
