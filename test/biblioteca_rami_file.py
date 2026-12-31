"""N59 (26/12/2026): i file nella Biblioteca a mappa. Lì in passato si sono persi PDF: qui ogni caso si fa dai tasti, coi byte veri, e si controlla che niente sparisca e che la schermata dica il vero.
- F1 50 PDF scelti insieme: 50 libri nella cartella aperta, 50 copie intere sul dispositivo; stessi record della Biblioteca di oggi;
- F2 copia su Drive interrotta a metà: «+ Drive» solo sui libri la cui copia c'è davvero, coi byte giusti; ripresa, ci sono tutte, nessuna doppia;
- F3 un PDF sostituito con una versione nuova non dice «+ Drive» finché la sua copia non c'è; la versione di prima resta tra le precedenti;
- F4 dieci libri nel cestino e «Annulla»: record identici a prima e file ancora leggibili; cestino e «Ripristina»: tornano nella loro cartella;
- F5 «+ Drive» in un libro con due PDF solo se tutte e due le copie sono confermate.
Simulati: Drive e accesso (fetch e GIS), da test/copia_pdf_drive.py."""
import hashlib, json, os, sys, tempfile
from playwright.sync_api import sync_playwright
from comune import servi, accedi, pdf_testo
QUI = os.path.dirname(os.path.abspath(__file__)); srv, BASE = servi(); err = []; D = tempfile.mkdtemp(); N = 50
with open(os.path.join(QUI, 'copia_pdf_drive.py'), encoding='utf8') as x: t = x.read()
i = t.index('FINTO = r"""') + 12; FINTO = t[i:t.index('"""', i)]
def pdf(nome, testo, dove='a'):
    os.makedirs(os.path.join(D, dove), exist_ok=True); f = os.path.join(D, dove, nome); b = bytes(pdf_testo([[testo], ['Pagina due di ' + testo]]))
    with open(f, 'wb') as x: x.write(b)
    return f, hashlib.sha256(b).hexdigest()
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else ' -> %s' % (d,)))
    if not c: err.append(m)
NOMI = ['Moto e forze %s.pdf' % c for c in 'abcdefghijklmnopqrstuvwxyz'] + ['Ancient trade and coinage %s.pdf' % c for c in 'abcdefghijklmnopqrstuvwx']   # nomi senza numeri: con i numeri l'app li unisce in un libro solo
FILE = [pdf(n, 'Testo di ' + n[:-4]) for n in NOMI]; NUOVA = pdf(NOMI[0], 'Seconda edizione, riscritta', 'b')
# i record che contano, senza gli orari
REC = """() => JSON.stringify([...Stato.rec.values()].filter(r => /^(libro|cartella|posto)$/.test(r.type)).map(r => { const { updatedAt, ...x } = r; return x; }).sort((a, b) => a.id < b.id ? -1 : 1), (k, v) => /At$|^(via|dal|quando|aggiunto|creato)$/.test(k) && typeof v === 'number' ? 0 : v)"""
CACHE = """async () => { const o = []; for (const l of Stato.tutti('libro')) for (const p of [...l.pdf, ...(l.pdfCestino || [])]) { const d = await PdfCache.prendi(p.id, undefined, p.versione).then(async b => Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', b)), x => x.toString(16).padStart(2, '0')).join(''), e => String(e)); o.push(d === p.versione); } return [o.length, o.filter(Boolean).length]; }"""
# per ogni libro: ciò che dice la schermata, e se su Drive c'è un file con la sua impronta e i suoi byte
VERO = """async qui => { const S = BibliotecaPagina.stato, el = document.querySelector('.pagina.bib'), o = []; for (const l of Stato.tutti('libro').filter(l => l.pdf.length)) { Object.assign(S, { vista: 'tutti', qui: Cartelle.di(l.id), cerca: '', libro: l.id, tab: 'panoramica' }); BibliotecaPagina.monta(el);
  const detto = /\\+ Drive/.test([...document.querySelectorAll('.rm-pan > small')].pop().textContent), veri = l.pdf.map(p => Object.values(__drive.files).filter(f => f.bin && (f.appProperties || {}).imcHash === p.versione && f.sha256Checksum === p.versione).length); o.push([l.nome, detto, veri]); } S.libro = ''; BibliotecaPagina.monta(el); return o; }"""
with sync_playwright() as p:
    b = p.chromium.launch()
    def apri(acceso, limite=None):
        ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', reduced_motion='reduce', service_workers='block'); pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
        for h in ('accounts', 'apis'): ctx.route('**/%s.google.com/**' % h, lambda r: r.fulfill(status=200, content_type='application/javascript', body='// finto'))
        # la rete «cade» quando le copie arrivate sono `limite`
        pg.add_init_script(('localStorage.setItem("imc-rami", "1");' if acceso else '') + FINTO + 'window.__lim = %s; Object.defineProperty(__drive, "rotto", { get: () => Object.values(__drive.files).filter(f => f.bin).length >= __lim });' % ('Infinity' if limite is None else limite))
        pg.goto(BASE + 'index.html'); pg.wait_for_selector('.tabbar'); accedi(pg); fermo(pg); pg.evaluate("async () => { await Stato.salva({ id: 'mat-FIS', type: 'materia', updatedAt: 0, codice: 'FIS', nome: 'Fisica' }); await Stato.salva({ id: 'c1', type: 'cartella', updatedAt: 1, nome: 'Corso' }); }")
        pg.locator('.tabbar button', has_text='Biblioteca').click(); pg.wait_for_selector('.bib-cerca'); pg.locator('[data-dest="c1"]').first.click(); return pg
    def fermo(pg): pg.wait_for_function("() => Drive.stato.sync === 'ok'", timeout=15000)
    def copia(pg): pg.evaluate("() => conCopiaPdf()"); pg.evaluate("() => Drive.sincronizza()"); fermo(pg)
    def aggiungi(pg, f, attesi, nuova=False):
        pg.get_by_role('button', name='Aggiungi').first.click(); m = pg.locator('.foglio, dialog').last; m.locator('select[aria-label="Materia"]').select_option(label='Fisica'); m.locator('input[type=file]').set_input_files(f)
        if nuova: pg.get_by_role('button', name='È una nuova versione').click()
        pg.wait_for_function("n => new RegExp(n + ' PDF aggiunt').test([...document.querySelectorAll('.foglio [aria-live=polite], dialog [aria-live=polite]')].map(x => x.textContent).join(' '))", arg=attesi, timeout=15000 if nuova else 60000)
        prep = m.locator('button', has_text='Preparali per Claude').count(); m.get_by_role('button', name='Fatto').click(); pg.wait_for_selector('.foglio, dialog[open]', state='detached'); return prep

    # F1, a interruttore spento e acceso
    esiti = []
    for acceso, N1 in ((False, 12), (True, N)):   # spento ne bastano 12: si confrontano quelli
        pg = apri(acceso, 0); prep = aggiungi(pg, [f for f, _ in FILE[:N1]], N1); pg.evaluate('() => Stato.scritto()'); r = pg.evaluate("() => { const l = Stato.tutti('libro'); return [l.length, l.filter(x => Cartelle.di(x.id) === 'c1').length, new Set(l.map(x => x.pdf[0].versione)).size]; }"); esiti.append(pg.evaluate(REC))
        ok(r == [N1] * 3 and prep == 1, 'F1 %s: %d PDF, %d libri nella cartella aperta, «Preparali per Claude»' % ('acceso' if acceso else 'spento', N1, r[1]), r)
        if not acceso: pg.context.close()
    sp, ac = [{x['id']: x for x in json.loads(e)} for e in esiti]; ok(len(sp) > 24 and all(ac.get(k) == x for k, x in sp.items()), 'F1 stessi record a interruttore spento e acceso (%d)' % len(sp), [(x, ac.get(k)) for k, x in sp.items() if ac.get(k) != x][:1]); ok(pg.locator('.rm-ls .rm-rl').count() == N, 'F1 la lista li mostra tutti'); c = pg.evaluate(CACHE); ok(c == [N, N], 'F1 ogni file è sul dispositivo coi suoi byte', c)
    # F2
    pg.evaluate('() => { window.__lim = 23; }'); copia(pg); v = pg.evaluate(VERO); si = [x for x in v if x[1]]; veri = [x for x in v if all(x[2])]
    ok(len(veri) == 23 and 0 < len(si) <= 23 and all(all(x[2]) for x in si), 'F2 interrotta a 23 su %d: «+ Drive» su %d libri, tutti con la copia vera' % (N, len(si)), [x for x in si if not all(x[2])][:3]); c = pg.evaluate(CACHE); ok(c == [N, N], 'F2 i file del dispositivo ci sono ancora tutti', c)
    pg.evaluate('() => { window.__lim = Infinity; }'); copia(pg); v = pg.evaluate(VERO); ok(all(x[1] and x[2] == [1] for x in v) and len(v) == N, 'F2 ripresa: %d libri «+ Drive», una copia ciascuno' % N, [x for x in v if not x[1] or x[2] != [1]][:3])
    # F3
    pg.evaluate("() => { window.__lim = 0; Object.assign(BibliotecaPagina.stato, { qui: 'c1' }); BibliotecaPagina.monta(document.querySelector('.pagina.bib')); }"); aggiungi(pg, NUOVA[0], 1, True); l = pg.evaluate("n => Stato.tutti('libro').find(l => l.nome === n)", NOMI[0][:-4]); v = [x for x in pg.evaluate(VERO) if x[0] == NOMI[0][:-4]]
    ok(l['pdf'][0]['versione'] == NUOVA[1] and l['pdf'][0]['precedenti'][0].get('drive') and v == [[NOMI[0][:-4], False, [0]]], 'F3 versione nuova: niente «+ Drive», quella di prima resta tra le precedenti', v)
    pg.evaluate('() => { window.__lim = Infinity; }'); copia(pg); v = [x for x in pg.evaluate(VERO) if x[0] == NOMI[0][:-4]]; ok(v == [[NOMI[0][:-4], True, [1]]], 'F3 copiata: «+ Drive»', v)
    # F4
    entra = "() => { Object.assign(BibliotecaPagina.stato, { vista: 'tutti', qui: 'c1', libro: '' }); BibliotecaPagina.monta(document.querySelector('.pagina.bib')); }"; pg.evaluate(entra); prima = pg.evaluate(REC)
    def scegli10(): pg.locator('[data-v=sel]').click(); [pg.locator('.rm-ls .rm-rl > button').nth(k).click() for k in range(10)]; pg.locator('.rm-sl button', has_text='Nel cestino').click(); pg.wait_for_function("() => document.querySelectorAll('.rm-ls .rm-rl').length === %d" % (N - 10))
    scegli10(); pg.locator('.bib-msg button', has_text='Annulla').click(); pg.wait_for_function("() => document.querySelectorAll('.rm-ls .rm-rl').length === %d" % N); pg.evaluate('() => Stato.scritto()'); dopo = pg.evaluate(REC)
    pul = lambda s: [{k: x for k, x in r.items() if not (k == 'pdfCestino' and not x or k == 'pdfVia' and all(y < 0 for y in x.values()))} for r in json.loads(s)]   # pdfVia negativo = «ripristinato», per la sincronizzazione
    ok(pul(prima) == pul(dopo), 'F4 dieci nel cestino e «Annulla»: record identici', [(x, y) for x, y in zip(pul(prima), pul(dopo)) if x != y][:1]); c = pg.evaluate(CACHE); ok(c == [N, N], 'F4 i file si leggono ancora', c)
    scegli10(); pg.locator('.testata .indietro').click(); pg.locator('[data-v="v|cestino"]').click(); pg.wait_for_selector('.bib-gruppo-file'); n = pg.locator('.bib-gruppo-file').count()
    for k in range(10, 0, -1): pg.locator('.bib-gruppo-file button', has_text='Ripristina').first.click(); pg.wait_for_function("k => document.querySelectorAll('.bib-gruppo-file').length === k", arg=k - 1)
    ok(n == 10 and pg.evaluate("() => Stato.tutti('libro').filter(l => l.pdf.length && Cartelle.di(l.id) === 'c1').length") == N and pg.evaluate(CACHE) == [N, N], 'F4 dal cestino tornano tutti nella loro cartella, coi file')
    # F5
    r = pg.evaluate("""async () => { const [a, b] = Stato.tutti('libro').slice(0, 2), q = async x => { await Stato.salva({ ...Stato.prendi(a.id), pdf: [a.pdf[0], x] }); Object.assign(BibliotecaPagina.stato, { vista: 'tutti', qui: 'c1', cerca: '', libro: a.id, tab: 'panoramica' }); BibliotecaPagina.monta(document.querySelector('.pagina.bib')); return [...document.querySelectorAll('.rm-pan > small')].pop().textContent; };
      const { drive, ...senza } = b.pdf[0]; return [await q(b.pdf[0]), await q(senza)]; }""")
    ok(r == ['Su questo dispositivo + Drive', 'Su questo dispositivo'], 'F5 due PDF: «+ Drive» solo se le copie sono due', r); b.close()
srv.shutdown(); print('\nTUTTO OK' if not err else '\nFALLITI: %d %s' % (len(err), err)); sys.exit(1 if err else 0)
