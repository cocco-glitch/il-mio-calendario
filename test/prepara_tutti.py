"""24/12/2026 (N36, richiesta dell'utente): «Prepara tutti per Claude», 20 PDF con un tocco. Dati inventati, Drive finto con file e testi in memoria.
- la cartella dice quanti sono da preparare e quanti pronti (una ricerca sola su Drive); un PDF alla volta, mai due insieme in memoria; avanzamento, poi il conto finale;
- un PDF protetto e uno sparito non fermano gli altri: nome, motivo e «Riprova questi»; rete caduta, accesso scaduto e Drive pieno fermano la coda, senza segnare errori a tutti;
- app chiusa a metà: alla riapertura «Riprendi», niente rifatto e nessun doppione su Drive; «Ferma»; dai libri selezionati e dopo «Aggiungi»; cambiando pagina resta la pillola;
- PDF solo sul dispositivo: copiato una volta; 360 px, testo 1,25.
Uso: python3 test/prepara_tutti.py"""
import json, os
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url
from drive_finto import Drive, dispositivo

QUI = os.path.dirname(os.path.abspath(__file__))
srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(QUI, '..', 'dist')); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
# Drive finto: `disco` sopravvive alla chiusura dell'app (lo tiene il test e lo rimette); `rompi` = id → errore (o 'pwd' per il testo); `ms` = lentezza della rete
FINTO = """async ({ disco, rompi, ms }) => { window.__d = { testi: {}, pezzi: {}, copie: {}, scarichi: {}, ricerche: 0, ...disco }; window.__rompi = rompi || {}; window.__ms = ms || 0; window.__max = 0; window.__ora = 0;
  await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined'); await caricaFontiDrive(); await caricaChunk('copia-pdf.js', () => typeof CopiaPdf !== 'undefined'); await caricaChunk('pdf-pezzi.js', () => typeof PdfPezzi !== 'undefined');
  Object.defineProperty(Drive, 'collegato', { get: () => true, configurable: true }); window.serveGoogle = () => false; const lento = () => new Promise(r => setTimeout(r, __ms));
  const guasto = id => { const e = __rompi[id]; if (e && e !== 'pwd') { if (e.volte !== undefined) { if (e.volte-- <= 0) return; throw new TypeError(e.t); } throw new Error(e); } };
  Drive.per = () => Drive; Drive.sottocartella = async n => 'cart-' + n;
  Drive.api = async (p, o) => { await lento(); const m = /^files\\/(.+)$/.exec(p);
    if (m) { guasto(m[1]); return { modifiedTime: '2026-12-01T10:00:00Z', size: '12000000' }; }
    const q = o.query.q; if (/testo-/.test(q)) { __d.ricerche++; return { files: Object.keys(__d.testi).map(name => ({ id: 't', name })) }; }
    const h = /value='([^']+)'/.exec(q); return { files: h && __d.copie[h[1]] ? [{ id: 'copia-' + h[1] }] : [] }; };
  Drive.firma = async (u, o) => { await lento(); if (o && o.method === 'POST') { const h = JSON.parse(o.body).appProperties.imcHash; return new Response('', { headers: { Location: 'https://finto/' + h } }); }
    const h = u.split('/').pop(); __d.copie[h] = (__d.copie[h] || 0) + 1; return new Response(JSON.stringify({ id: 'copia-' + h })); };
  PdfCache.prendi = async (id, av) => { __d.scarichi[id] = (__d.scarichi[id] || 0) + 1; __ora++; __max = Math.max(__max, __ora); try { av && av(3, 10); await lento(); guasto('byte-' + id); return new Uint8Array(12e6 / 1000 | 0); } finally { setTimeout(() => __ora--, 0); } };
  TestoPdf.tutte = async (f, k) => { await f(); await lento(); const id = /drv:(.+)@/.exec(k)[1]; if (__rompi[id] === 'pwd') { const e = new Error('No password given'); e.name = 'PasswordException'; throw e; } return ['Pagina ' + id]; };
  FontiStudioDrive.salvaTesto = async f => { await lento(); const n = 'testo-' + f.id + '-' + sha256Hex(f.modificato).slice(0, 8) + '.json'; __d.testi[n] = (__d.testi[n] || 0) + 1; };
  PdfPezzi.prepara = async f => { await lento(); __d.pezzi[f.id] = (__d.pezzi[f.id] || 0) + 1; }; }"""
LIBRI = """([n, cod, mat, pre, dev]) => { Stato.salva({ id: 'mat-' + cod, type: 'materia', updatedAt: 0, codice: cod, nome: mat }, true); for (let i = 1; i <= n; i++) { const k = String(i).padStart(2, '0');
  Stato.salva({ id: 'lib-' + pre + k, type: 'libro', updatedAt: 0, nome: pre + ' ' + k, materia: cod, fonte: 'auto', mappa: null, pdf: [dev ? { nome: pre + ' ' + k + '.pdf', id: 'locale-h' + k, versione: 'h' + k } : { nome: pre + ' ' + k + '.pdf', id: 'drv' + k, pagine: 40 }] }, true); } }"""
CARTELLA = "() => { document.querySelectorAll('.aiuto').forEach(x => x.remove()); if (typeof BibliotecaPagina !== 'undefined') { BibliotecaPagina.stato.libro = ''; BibliotecaPagina.stato.qui = ''; BibliotecaPagina.stato.vista = 'tutti'; } vai('biblioteca'); }"
RIQ = '[data-prepara-tutti]'
testo = lambda pg: pg.locator(RIQ).inner_text() if pg.locator(RIQ).count() else ''
with sync_playwright() as pw:
    br = pw.chromium.launch()
    def pagina(n=20, cod='BIO', mat='Biologia', pre='Lezione', dev=0, disco=None, rompi=None, ms=0, w=360, scala=1, ctx=None):
        if not ctx: ctx = br.new_context(viewport={'width': w, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce'); chiudi_rete(ctx, forza=True)
        pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror ' + str(e))); pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
        if scala != 1: pg.evaluate("s => { Stato.salva({ ...imp(), scala: s }); applicaTema(); }", scala)
        pg.evaluate(FINTO, {'disco': disco or {}, 'rompi': rompi or {}, 'ms': ms})
        if n: pg.evaluate(LIBRI, [n, cod, mat, pre, dev]); pg.evaluate("() => Stato.notifica()")
        return ctx, pg
    def apri(pg, mat='Biologia'): pg.evaluate(CARTELLA); pg.locator('.bc-cart', has_text=mat).first.click(); pg.locator('.bib-riga').first.wait_for()
    def aspetta(pg, t, ms=30000): pg.wait_for_function("t => new RegExp(t).test((document.querySelector('[data-prepara-tutti]') || {}).textContent || '')", arg=t, timeout=ms)
    stretto = "() => document.documentElement.scrollWidth <= innerWidth + 1 && [...document.querySelectorAll('[data-prepara-tutti] button')].every(b => { const r = b.getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth + 1 && b.scrollWidth <= b.clientWidth + 1; })"

    # A. venti libri, due già pronti, uno protetto, uno sparito; italiano e inglese, testo 1 e 1,25
    for cod, mat, pre, scala in (('BIO', 'Biologia', 'Lezione', 1), ('HIS', 'Modern History', 'Lecture', 1.25)):
        n = mat + ': '; ctx, pg = pagina(cod=cod, mat=mat, pre=pre, scala=scala, ms=15, rompi={'drv07': 'pwd', 'drv13': 'HTTP 404: File not found'})
        pg.evaluate("() => { for (const k of ['01', '02']) { __d.testi['testo-drv' + k + '-' + sha256Hex('2026-12-01T10:00:00Z').slice(0, 8) + '.json'] = 1; const l = Stato.prendi(Stato.tutti('libro').find(l => l.pdf[0].id === 'drv' + k).id); Stato.salva({ ...l, pdf: [{ ...l.pdf[0], driveModificato: '2026-12-01T10:00:00Z' }] }, true); } }"); r0 = pg.evaluate("() => __d.ricerche"); apri(pg, mat)
        aspetta(pg, 'Prepara tutti'); t = testo(pg); ok('Prepara tutti per Claude (18)' in t and '2 sono già pronti' in t and pg.evaluate("() => __d.ricerche") == r0 + 1, n + '18 da preparare, 2 pronti, una ricerca sola (%s)' % t.replace('\n', ' ')[:70]); ok(pg.evaluate(stretto), n + 'il tasto sta nello schermo')
        if os.environ.get('FOTO'): pg.screenshot(path=os.path.join(os.environ['FOTO'], 'n36-tasto-%s.png' % cod))
        pg.locator(RIQ + ' .btn', has_text='Prepara tutti').click(); aspetta(pg, r'[3-6] di 18'); t = testo(pg); ok('«' + pre in t and 'Ferma' in t and 'Tieni l’app aperta e lo schermo acceso' in t, n + 'avanzamento (%s)' % t.replace('\n', ' ')[:80]); ok(pg.evaluate(stretto), n + 'avanzamento nello schermo')
        if os.environ.get('FOTO'): pg.screenshot(path=os.path.join(os.environ['FOTO'], 'n36-corso-%s.png' % cod))
        pg.evaluate("() => vai('oggi')"); pg.locator('[data-prepara-pillola]').wait_for(timeout=5000); p1 = pg.locator('[data-prepara-pillola]').inner_text(); ok('di 18' in p1, n + 'in un’altra pagina resta la pillola (%s)' % p1.strip())
        pg.locator('[data-prepara-pillola]').click(); pg.locator(RIQ).wait_for() if pg.locator('.bib-riga').count() else apri(pg, mat); aspetta(pg, 'pronti per Claude, 2 no'); t = testo(pg)
        ok('16 pronti per Claude, 2 no' in t and pre + ' 07' in t and 'protetto da password' in t and pre + ' 13' in t and 'Non c’è più su Drive' in t and 'Riprova questi 2' in t, n + 'fine: quali no e perché (%s)' % t.replace('\n', ' ')[:150]); ok(pg.evaluate(stretto), n + 'conto finale nello schermo')
        if os.environ.get('FOTO'): pg.screenshot(path=os.path.join(os.environ['FOTO'], 'n36-fine-%s.png' % cod))
        d = pg.evaluate("() => ({ ...__d, max: __max })"); ok(d['max'] == 1 and len(d['testi']) == 18 and set(d['testi'].values()) == {1} and 'drv01' not in d['scarichi'], n + 'un PDF alla volta (%d insieme), 16 testi nuovi scritti una volta, i pronti non riscaricati' % d['max'])
        pg.evaluate("() => { window.__rompi = {}; }"); pg.locator(RIQ + ' .btn', has_text='Riprova').click(); pg.wait_for_function("() => Object.keys(__d.testi).length === 20 && !localStorage.getItem('imc-prepara-claude')", timeout=15000)
        ok(set(pg.evaluate("() => Object.values(__d.testi)")) == {1} and 'pronti per Claude' in pg.locator('#avvisi').inner_text(), n + '«Riprova questi» rifà solo i 2, poi la coda si svuota'); apri(pg, mat); aspetta(pg, 'Tutti pronti per Claude'); ok(not pg.locator(RIQ + ' button').count(), n + 'tutti pronti: niente tasto, lo dice'); ctx.close()

    # B. app chiusa a metà, anche durante un libro: si riprende, niente doppioni; il libro interrotto ricomincia
    ctx, pg = pagina(ms=60); apri(pg); aspetta(pg, 'Prepara tutti'); pg.locator(RIQ + ' .btn', has_text='Prepara tutti').click(); aspetta(pg, '6 di 20'); disco = pg.evaluate("() => __d"); pg.close(run_before_unload=False)
    c2, pg = pagina(n=0, disco=disco, ctx=ctx); pg.locator('[data-prepara-pillola]').wait_for(timeout=9000); t = pg.locator('[data-prepara-pillola]').inner_text(); ok('interrotta' in t and '15 rimasti' in t, 'riaperta l’app: «%s»' % t.strip())
    pg.evaluate(LIBRI, [20, 'BIO', 'Biologia', 'Lezione', 0]) if not pg.evaluate("() => Stato.tutti('libro').length") else None; apri(pg); aspetta(pg, 'Riprendi'); t = testo(pg); ok('5 pronti, 15 rimasti' in t, 'nella cartella «Riprendi (15)» (%s)' % t.replace('\n', ' ')[:90])
    if os.environ.get('FOTO'): pg.screenshot(path=os.path.join(os.environ['FOTO'], 'n36-riprendi.png'))
    prima = dict(pg.evaluate("() => __d.scarichi")); pg.locator(RIQ + ' .btn', has_text='Riprendi').click(); pg.wait_for_function("() => !localStorage.getItem('imc-prepara-claude')", timeout=20000); d = pg.evaluate("() => __d")
    ok(len(d['testi']) == 20 and max(d['testi'].values()) == 1 and all(d['scarichi']['drv%02d' % i] == prima.get('drv%02d' % i) for i in range(1, 6)), 'ripresa: 20 testi, nessun doppione, i primi 5 non riscaricati'); ctx.close()

    # C. la rete cade: riprova da sola; se resta giù la coda si ferma e nessun libro è segnato come sbagliato
    ctx, pg = pagina(n=5, rompi={'byte-drv03': {'t': 'Failed to fetch', 'volte': 1}}); pg.clock.install(); apri(pg); aspetta(pg, 'Prepara tutti'); pg.locator(RIQ + ' .btn', has_text='Prepara tutti').click(); aspetta(pg, 'riprovo'); pg.clock.run_for(2500); pg.wait_for_function("() => !localStorage.getItem('imc-prepara-claude')", timeout=9000); ok(len(pg.evaluate("() => __d.testi")) == 5, 'rete giù per un momento: riprova da sola e finisce'); ctx.close()
    ctx, pg = pagina(n=5, rompi={'byte-drv03': {'t': 'Load failed', 'volte': 99}}); pg.clock.install(); apri(pg); aspetta(pg, 'Prepara tutti'); pg.locator(RIQ + ' .btn', has_text='Prepara tutti').click()
    for _ in range(2): aspetta(pg, 'riprovo'); pg.clock.run_for(9000)
    aspetta(pg, 'interrotta'); t = testo(pg); ok('La rete si è interrotta' in t and '2 pronti, 3 rimasti' in t and ' no' not in t.replace('non', ''), 'rete giù a lungo: ferma, 3 rimasti, nessun errore segnato (%s)' % t.replace('\n', ' ')[:110])
    pg.locator(RIQ + ' .btn', has_text='Riprendi').click()
    for _ in range(2): aspetta(pg, 'riprovo'); pg.clock.run_for(9000)
    aspetta(pg, '1 no'); t = testo(pg); ok('4 pronti per Claude, 1 no' in t and 'Lezione 03' in t, 'se è sempre lo stesso libro, alla seconda passa oltre (%s)' % t.replace('\n', ' ')[:90]); ctx.close()
    for guasto, frase in (('NOLOGIN', 'Accedi di nuovo a Google'), ("The user's Drive storage quota has been exceeded", 'Drive è pieno')):
        ctx, pg = pagina(n=4, rompi={'drv02': guasto}); apri(pg); aspetta(pg, 'Prepara tutti'); pg.locator(RIQ + ' .btn', has_text='Prepara tutti').click(); aspetta(pg, 'interrotta'); t = testo(pg); ok(frase in t and '1 pronto, 3 rimasti' in t, '«%s»: ferma e lo dice (%s)' % (guasto[:20], t.replace('\n', ' ')[:110])); ctx.close()

    # D. «Ferma», poi «Lascia stare»
    ctx, pg = pagina(n=8, ms=60); apri(pg); aspetta(pg, 'Prepara tutti'); pg.locator(RIQ + ' .btn', has_text='Prepara tutti').click(); aspetta(pg, '2 di 8'); pg.locator(RIQ + ' .btn', has_text='Ferma').click(); aspetta(pg, 'interrotta'); t = testo(pg); ok('L’hai fermata tu' in t and '2 pronti, 6 rimasti' in t, '«Ferma» finisce il libro in corso e si ferma (%s)' % t.replace('\n', ' ')[:100])
    pg.locator(RIQ + ' .btn', has_text='Lascia stare').click(); aspetta(pg, r'Prepara tutti per Claude \(6\)'); ok('2 sono già pronti' in testo(pg) and not pg.evaluate("() => localStorage.getItem('imc-prepara-claude')"), '«Lascia stare»: torna il tasto, con 6'); ctx.close()

    # E. libri selezionati; PDF solo sul dispositivo (una copia ciascuno, uno alla volta); dopo «Aggiungi»
    ctx, pg = pagina(n=4, dev=1, ms=10); apri(pg); pg.get_by_role('button', name='Seleziona', exact=True).click()
    for i in (0, 2): pg.locator('.bib-riga input[type=checkbox]').nth(i).check()
    b = pg.locator('.bib-sel .btn', has_text='Prepara per Claude'); ok(b.count() == 1 and pg.evaluate("() => { const s = document.querySelector('.bib-sel'); return s.scrollWidth <= s.clientWidth + 1; }"), 'nella barra dei selezionati c’è «Prepara per Claude» e la barra sta a 360 px')
    if os.environ.get('FOTO'): pg.screenshot(path=os.path.join(os.environ['FOTO'], 'n36-selezione.png'))
    b.click(); pg.wait_for_function("() => !localStorage.getItem('imc-prepara-claude') && Object.keys(__d.copie).length === 2", timeout=15000); d = pg.evaluate("() => ({ ...__d, max: __max })"); ok(d['copie'] == {'h01': 1, 'h03': 1} and d['max'] == 1, 'solo i 2 scelti: una copia ciascuno su Drive, uno alla volta (%s, %d)' % (d['copie'], d['max'])); ctx.close()
    ctx, pg = pagina(n=3); pg.evaluate("() => { window.scegliFileDrive = async () => Array.from({ length: 20 }, (_, i) => ({ id: 'nuovo' + (i + 1), name: 'Nuova lezione ' + String.fromCharCode(65 + i) + '.pdf', mimeType: 'application/pdf' })); }"); apri(pg); pg.locator('button', has_text='Aggiungi').first.click(); pg.locator('dialog[open] .btn', has_text='Da Drive').click()
    b = pg.locator('dialog[open] .btn', has_text='Preparali per Claude'); b.wait_for(timeout=20000); ok('20 PDF aggiunti da Drive' in pg.locator('dialog[open]').inner_text(), 'venti PDF aggiunti da Drive in una volta')
    if os.environ.get('FOTO'): pg.screenshot(path=os.path.join(os.environ['FOTO'], 'n36-aggiunti.png'))
    b.click(); pg.wait_for_function("() => !localStorage.getItem('imc-prepara-claude') && Object.keys(__d.testi).length === 20", timeout=20000); ok(all('nuovo' in x for x in pg.evaluate("() => Object.keys(__d.testi)")) and not pg.locator('dialog[open]').count(), 'dopo «Da Drive»: «Preparali per Claude» prepara solo i 20 aggiunti'); ctx.close()
    # F. il giro intero con il selettore di Drive vero: cartella, «Seleziona tutti», «Aggiungi», «Preparali per Claude»; testi scritti davvero sul Drive finto. Simulata solo la lettura dei PDF
    d = Drive(); PDF, CART = 'application/pdf', 'application/vnd.google-apps.folder'
    for i, nome, padre in (('uni', 'Università', 'root'), ('bio', 'Biologia cellulare', 'uni')): d.f[i] = {'id': i, 'name': nome, 'parents': [padre], 'mimeType': CART, 'modifiedTime': '2026-12-01T10:00:00Z'}
    for i in range(1, 19): d.f['lz%d' % i] = {'id': 'lz%d' % i, 'name': ('Lezione %d.pdf' if i % 3 else 'scan_%04d (1).pdf') % i, 'parents': ['bio'], 'mimeType': PDF, 'modifiedTime': '2026-12-%02dT10:00:00Z' % i, 'size': '8000000'}
    pg = dispositivo(br, BASE, d); pg.set_viewport_size({'width': 360, 'height': 780}); pg.evaluate("async () => { Stato.salva({ id: 'mat-BIO', type: 'materia', updatedAt: 0, codice: 'BIO', nome: 'Biologia' }); await Drive.sincronizza(false); PdfCache.prendi = async () => new Uint8Array(1000); TestoPdf.tutte = async (f, k) => { await f(); return ['Pagina ' + k]; }; }")
    fermo = "() => document.querySelector('.lista-file') && !/Cerco…/.test(document.querySelector('.lista-file').textContent)"
    pg.evaluate(CARTELLA); pg.locator('button', has_text='Aggiungi').first.click(); pg.locator('dialog[open] select').select_option(label='Biologia'); pg.locator('dialog[open] .btn', has_text='Da Drive').click(); pg.get_by_role('tab', name='Cartelle').click(); pg.wait_for_function(fermo)
    for x in ('Università', 'Biologia cellulare'): pg.locator('.lista-file button.voce-lista', has_text=x).click(); pg.wait_for_function(fermo)
    pg.locator('.foglio button', has_text='Seleziona tutti (18)').click(); pg.locator('.foglio-piede .btn', has_text='Aggiungi 18 file').click(); b = pg.locator('dialog[open] .btn', has_text='Preparali per Claude'); b.wait_for(timeout=20000); ok('18 PDF aggiunti da Drive' in pg.locator('dialog[open]').last.inner_text(), 'giro intero: cartella di Drive, «Seleziona tutti», 18 PDF aggiunti')
    b.click(); pg.wait_for_function("() => !localStorage.getItem('imc-prepara-claude') && /18 libri pronti per Claude/.test(document.querySelector('#avvisi').textContent)", timeout=60000); t = [x['name'] for x in d.f.values() if x['name'].startswith('testo-')]
    ok(len(t) == 18 and len(set(t)) == 18, 'giro intero: 18 testi sul Drive, nessun doppione (%d)' % len(t)); apri(pg); aspetta(pg, 'Tutti pronti per Claude'); ok(pg.evaluate("() => Stato.tutti('libro').filter(l => l.pdf[0].driveModificato).length") == 18, 'giro intero: la cartella dice «Tutti pronti per Claude»')
    ok(not pg.errori, 'giro intero: nessun errore JS %s' % pg.errori); pg.context.close()
    br.close()
srv.shutdown()
print('\n%s' % ('%d ERRORI' % len(err) if err else 'TUTTO OK')); [print(' -', e) for e in err]
raise SystemExit(1 if err else 0)
