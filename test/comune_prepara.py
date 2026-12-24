"""Drive finto, libri finti e strumenti dei test di «Prepara tutti per Claude»: prepara_tutti.py e prepara_guasti.py."""
from comune import chiudi_rete, ruolo_url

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
  PdfPezzi.testo = (b, k) => TestoPdf.tutte(async () => b, k);
  // impronte inventate («h01», «g1»): il primo byte del file dice quale. Quella vera la prova ripara_copie.py (24/12, 6g.1.aa)
  await caricaChunk('lettore-file.js', () => typeof improntaPdf !== 'undefined'); improntaPdf = async s => { const r = s.getReader(), n = (await r.read()).value[0]; void r.cancel(); return n > 99 ? 'g' + (n - 100) : 'h' + String(n).padStart(2, '0'); };
  FontiStudioDrive.salvaTesto = async f => { await lento(); const n = 'testo-' + f.id + '-' + sha256Hex(f.modificato).slice(0, 8) + '.json'; __d.testi[n] = (__d.testi[n] || 0) + 1; };
  PdfPezzi.completi = async f => !!__d.pezzi[f.id]; PdfPezzi.prepara = async f => { await lento(); __d.pezzi[f.id] = (__d.pezzi[f.id] || 0) + 1; }; }"""
# dev = libri del dispositivo: byte veri nella cache, `dev` per file (24/12, N35, N40: la copia su Drive li legge dalla cache, non più da PdfCache.prendi)
LIBRI = """async ([n, cod, mat, pre, dev]) => { Stato.salva({ id: 'mat-' + cod, type: 'materia', updatedAt: 0, codice: cod, nome: mat }, true); for (let i = 1; i <= n; i++) { const k = String(i).padStart(2, '0'); if (dev) await PdfCache.conserva('locale-h' + k, new Uint8Array(dev).fill(i, 0, 1), 'h' + k);
  Stato.salva({ id: 'lib-' + pre + k, type: 'libro', updatedAt: 0, nome: pre + ' ' + k, materia: cod, fonte: 'auto', mappa: null, pdf: [dev ? { nome: pre + ' ' + k + '.pdf', id: 'locale-h' + k, versione: 'h' + k } : { nome: pre + ' ' + k + '.pdf', id: 'drv' + k, pagine: 40 }] }, true); } }"""
CARTELLA = "() => { document.querySelectorAll('.aiuto').forEach(x => x.remove()); if (typeof BibliotecaPagina !== 'undefined') { BibliotecaPagina.stato.libro = ''; BibliotecaPagina.stato.qui = ''; BibliotecaPagina.stato.vista = 'tutti'; } vai('biblioteca'); }"
RIQ = '[data-prepara-tutti]'
testo = lambda pg: pg.locator(RIQ).inner_text() if pg.locator(RIQ).count() else ''
STRETTO = "() => document.documentElement.scrollWidth <= innerWidth + 1 && [...document.querySelectorAll('[data-prepara-tutti] button')].every(b => { const r = b.getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth + 1 && b.scrollWidth <= b.clientWidth + 1; })"
def strumenti(br, base, err):
    """pagina, apri, aspetta, scorri, ok."""
    def ok(c, m):
        print(('  ok  ' if c else ' FAIL ') + m)
        if not c: err.append(m)
    def pagina(n=20, cod='BIO', mat='Biologia', pre='Lezione', dev=0, disco=None, rompi=None, ms=0, w=360, scala=1, ctx=None):
        if not ctx: ctx = br.new_context(viewport={'width': w, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce'); chiudi_rete(ctx, forza=True)
        pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror ' + str(e))); pg.goto(ruolo_url(base + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
        if scala != 1: pg.evaluate("s => { Stato.salva({ ...imp(), scala: s }); applicaTema(); }", scala)
        pg.evaluate(FINTO, {'disco': disco or {}, 'rompi': rompi or {}, 'ms': ms})
        if n: pg.evaluate(LIBRI, [n, cod, mat, pre, dev]); pg.evaluate("() => Stato.notifica()")
        return ctx, pg
    def apri(pg, mat='Biologia'): pg.evaluate(CARTELLA); pg.locator('.bc-cart', has_text=mat).first.click(); pg.locator('.bib-riga').first.wait_for()
    def aspetta(pg, t, ms=30000): pg.wait_for_function("t => new RegExp(t).test((document.querySelector('[data-prepara-tutti]') || {}).textContent || '')", arg=t, timeout=ms)
    def scorri(pg, parola):   # fa passare le attese fra un tentativo e l'altro, a orologio finto
        for _ in range(40):
            if parola in testo(pg): break
            pg.clock.run_for(4000); pg.evaluate("() => new Promise(r => { const c = new MessageChannel(); c.port1.onmessage = r; c.port2.postMessage(0); })")
        aspetta(pg, parola, 3000)
    return ok, pagina, apri, aspetta, scorri
