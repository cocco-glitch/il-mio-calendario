"""24/12/2026 (N35): i PDF scelti dal dispositivo, letti a pezzi, e la loro copia su Drive. Dati inventati, Drive finto.
- impronta uguale a SHA-256 a ogni grandezza critica; un file già in Biblioteca da prima non diventa un doppione;
- un gruppo con un PDF protetto, uno vuoto e uno che non è un PDF: gli altri entrano, ognuno col suo perché, «Riprova» solo dove serve; 360 px, testo 1 e 1,25;
- «Annulla» tiene i finiti; app chiusa a metà: niente libri a metà, e i byte rimasti si tolgono all'aggiunta dopo; due schede insieme non si disturbano;
- file che diventa illeggibile o copia monca nella cache: non è «aggiunto»; spazio finito: si ferma e lo dice;
- Drive: rete caduta a metà = si riprende da lì; sessione scaduta = da capo; un file solo, mai una cancellazione; percentuale a vista; scarico muto fermato, uno lento no.
Uso: python3 test/pdf_dispositivo.py"""
import hashlib, io, os
from playwright.sync_api import sync_playwright
from reportlab.pdfgen import canvas
from comune import attendi_async, servi, chiudi_rete, ruolo_url

QUI = os.path.dirname(os.path.abspath(__file__))
srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(QUI, '..', 'dist')); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
def pdf(testo, pagine=2, chiave=None):
    b = io.BytesIO(); c = canvas.Canvas(b, encrypt=chiave, invariant=1)
    for i in range(pagine): c.drawString(72, 700, '%s %d' % (testo, i + 1)); c.showPage()
    c.save(); return b.getvalue()
def f(nome, dati): return {'name': nome, 'mimeType': 'application/pdf', 'buffer': dati}
# libri e byte del dispositivo: ogni libro ha i suoi byte e viceversa
STATO = """async () => { const l = Stato.tutti('libro').filter(l => l.pdf.some(p => /^locale-/.test(p.id || ''))), k = (await (await caches.open('imc-pdf')).keys()).map(r => decodeURIComponent(r.url.split('/__pdf/')[1]).split('@')[0]).filter(x => /^locale-/.test(x));
  return { libri: l.map(l => l.nome).sort(), pagine: l.flatMap(l => l.pdf.map(p => p.pagine)), byte: k.length, orfani: k.filter(x => !l.some(l => l.pdf.some(p => p.id === x))).length, monchi: l.filter(l => l.pdf.some(p => !k.includes(p.id))).length }; }"""
MODULO = """async () => { await caricaBibliotecaUI(); document.querySelectorAll('dialog[open]').forEach(d => d.close()); window.__m = BibliotecaUI.moduloAggiungi('BIO', '', (a, t) => { window.__a = a; __m.stato.textContent = t; }); foglio({ titolo: 'Aggiungi materiali', corpo: h('div.modulo', { id: 'prova' }, __m.el), senzaBozza: true }); }"""
STRETTO = "() => document.documentElement.scrollWidth <= innerWidth + 1 && [...document.querySelectorAll('#prova button')].filter(b => b.offsetParent).every(b => { const r = b.getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth + 1 && b.scrollWidth <= b.clientWidth + 1; })"

with sync_playwright() as pw:
    br = pw.chromium.launch()
    def pagina(ctx=None, scala=1):
        if not ctx: ctx = br.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce'); chiudi_rete(ctx, forza=True)
        pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror ' + str(e))); pg.goto(ruolo_url(BASE + 'index.html', 'ospite')); pg.wait_for_selector('.tabbar')
        pg.evaluate("async s => { await Stato.salva({ ...imp(), scala: s }); applicaTema(); await Stato.salva({ id: 'mat-BIO', type: 'materia', updatedAt: 0, codice: 'BIO', nome: 'Biologia' }, true); }", scala); return ctx, pg
    def scegli(pg, files): pg.locator('#prova input[type=file]').set_input_files(files)
    def riga(pg): return pg.locator('#prova [aria-live=polite]').inner_text()
    def fine(pg): pg.wait_for_function("() => window.__a"); pg.evaluate("() => { window.__a = null; }"); return pg.evaluate(STATO)

    # ---------- impronta ----------
    ctx, pg = pagina(); P = 8388608; mis = [0, 1, 55, 56, 63, 64, 65, 119, 120, 128, 1000, P - 1, P, P + 1, P + 64, 2 * P + 57]
    r = pg.evaluate("""async mis => { await caricaBibliotecaUI(); await caricaChunk('lettore-file.js', () => typeof AggiungiPdf !== 'undefined'); return mis.map(n => { const b = new Uint8Array(n); for (let i = 0; i < n; i++) b[i] = (i * 31 + 7) % 251; const H = [...SHA_H]; let o = 0; for (; o + 8388608 < n; o += 8388608) sha256Passo(H, b.subarray(o, o + 8388608)); return sha256Fine(H, b.subarray(o), n); }); }""", mis)
    giro = bytes((i * 31 + 7) % 251 for i in range(251)); att = [hashlib.sha256((giro * (n // 251 + 1))[:n]).hexdigest() for n in mis]; ok(r == att, 'impronta a pezzi = SHA-256 per %d grandezze, da 0 byte a 16 MB' % len(mis))
    A = pdf('Fisiologia'); pg.evaluate("""async b => { b = new Uint8Array(b); const h = Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', b)), x => x.toString(16).padStart(2, '0')).join(''), id = 'locale-' + h; await PdfCache.conserva(id, b, h); await Stato.salva({ id: 'lib-prima', type: 'libro', updatedAt: 0, nome: 'Vecchio nome', materia: 'BIO', fonte: 'auto', mappa: null, pdf: [{ nome: 'Vecchio nome.pdf', id, versione: h, pagine: 2 }] }); }""", list(A))
    pg.evaluate(MODULO); scegli(pg, [f('Fisiologia.pdf', A)]); s = fine(pg); ok(s['libri'] == ['Vecchio nome'] and s['byte'] == 1 and 'già presente in «Vecchio nome»' in riga(pg), 'file già in Biblioteca da prima: riconosciuto, nessun doppione (%s, %s)' % (s['libri'], riga(pg))); ctx.close()

    # ---------- gruppo con file che non vanno ----------
    for scala, buoni in ((1, ('Biologia 1', 'Biologia 2')), (1.25, ('Modern History', 'World Atlas'))):
        ctx, pg = pagina(scala=scala); pg.evaluate(MODULO); n = 'testo %s: ' % scala
        scegli(pg, [f(buoni[0] + '.pdf', pdf(buoni[0], 3)), f('Protetto.pdf', pdf('x', 1, 'segreto')), f('Vuoto.pdf', b''), f('Lista della spesa.pdf', b'pane, latte, uova ' * 20), f(buoni[1] + '.pdf', pdf(buoni[1], 5))]); s = fine(pg); pg.locator('#prova .voce-titolo').first.wait_for(); t = riga(pg)
        ok(s == {'libri': sorted(buoni), 'pagine': s['pagine'], 'byte': 2, 'orfani': 0, 'monchi': 0} and sorted(s['pagine']) == [3, 5], n + 'gli altri entrano, con le loro pagine (%s)' % s)
        ok('2 PDF aggiunti, 3 non aggiunti' in t and 'PDF protetto da password' in t and 'Il file è vuoto' in t and 'Il file non è un PDF leggibile' in t and not pg.locator('#prova .btn', has_text='Riprova').count(), n + 'ognuno col suo perché, senza «Riprova» inutile (%s)' % t.replace('\n', ' '))
        ok(pg.evaluate(STRETTO), n + 'tutto dentro i 360 px')
        if os.environ.get('FOTO'): pg.screenshot(path=os.path.join(os.environ['FOTO'], 'n35-errori-%s.png' % scala))
        ctx.close()

    # ---------- «Annulla», app chiusa a metà, due schede ----------
    GRANDI = [f('Capitolo %d.pdf' % i, pdf('Capitolo %d' % i, i)) for i in (1, 2, 3, 4)]
    LENTO = "n => { const v = PdfCache.conserva; let k = 0; PdfCache.conserva = async (...a) => { const r = await v(...a); if (++k === n) { window.__fermo = 1; await new Promise(ok => { window.__via = ok; }); } return r; }; }"
    ctx, pg = pagina(); pg.evaluate(MODULO); pg.evaluate(LENTO, 3); scegli(pg, GRANDI); pg.wait_for_function('() => window.__fermo'); t = riga(pg); ok('3 di 4 · «Capitolo 3»' in t and 'Lo salvo…' in t and 'Tieni l’app aperta: quelli finiti restano in Biblioteca.' in t and pg.evaluate(STRETTO), 'durante: quale, quanti e cosa fa (%s)' % t.replace('\n', ' '))
    if os.environ.get('FOTO'): pg.screenshot(path=os.path.join(os.environ['FOTO'], 'n35-durante.png'))
    pg.locator('#prova .btn', has_text='Annulla').click(); pg.evaluate('() => __via()'); s = fine(pg); pg.locator('#prova b', has_text='Annullato').wait_for(); t = riga(pg)
    ok(s['libri'] == ['Capitolo 1', 'Capitolo 2'] and s['byte'] == 2 and s['orfani'] == s['monchi'] == 0 and 'Annullato: 2 PDF aggiunti, 2 non aggiunti' in t and 'I 2 finiti restano in Biblioteca.' in t, '«Annulla»: i 2 finiti restano, quello in corso non lascia byte (%s, %s)' % (s, t.replace('\n', ' ')))
    if os.environ.get('FOTO'): pg.screenshot(path=os.path.join(os.environ['FOTO'], 'n35-annullato.png'))
    ctx.close()
    ctx, pg = pagina(); pg.evaluate(MODULO); pg.evaluate(LENTO, 2); scegli(pg, GRANDI); pg.wait_for_function('() => window.__fermo'); pg.evaluate('() => Stato.scritto()'); pg.close(run_before_unload=False); _, pg = pagina(ctx); s = pg.evaluate(STATO)
    ok(s['libri'] == ['Capitolo 1'] and s['orfani'] == 1 and s['monchi'] == 0, 'app chiusa durante il secondo: un libro intero, nessuno a metà (%s)' % s)
    pg.evaluate(MODULO); scegli(pg, GRANDI[2:3]); s = fine(pg); ok(s['libri'] == ['Capitolo 1', 'Capitolo 3'] and s['orfani'] == 0 and s['byte'] == 2, 'all’aggiunta dopo i byte rimasti senza libro sono tolti (%s)' % s); ctx.close()
    ctx, pg = pagina(); _, p2 = pagina(ctx); pg.evaluate(MODULO); p2.evaluate(MODULO); pg.evaluate(LENTO, 1); scegli(pg, GRANDI[:1]); pg.wait_for_function('() => window.__fermo'); scegli(p2, GRANDI[1:2]); attendi_async(p2, "async () => (await navigator.locks.query()).pending.length === 1"); pg.evaluate('() => __via()'); s = fine(pg); p2.wait_for_function('() => window.__a'); s = pg.evaluate("async () => (await (await caches.open('imc-pdf')).keys()).length"); ok(s == 2, 'due schede insieme: una aspetta l’altra, i byte di tutte e due restano (%d)' % s); ctx.close()

    # ---------- file illeggibile, copia monca, spazio finito ----------
    ctx, pg = pagina(); pg.evaluate(MODULO); pg.evaluate("() => { const v = Blob.prototype.stream; window.__rotto = true; Blob.prototype.stream = function () { return __rotto && this.name === 'Capitolo 1.pdf' ? new ReadableStream({ start(c) { c.error(new DOMException('x', 'NotReadableError')); } }) : v.call(this); }; }"); scegli(pg, GRANDI[:2]); s = fine(pg); pg.locator('#prova .btn', has_text='Riprova questo').wait_for(); t = riga(pg)
    ok(s['libri'] == ['Capitolo 2'] and '1 PDF aggiunto, 1 non aggiunto' in t and 'Non riesco a leggerlo: aprilo nell’app File, poi riprova' in t, 'file non ancora sceso da iCloud: lo dice, l’altro entra (%s)' % t.replace('\n', ' '))
    pg.evaluate('() => { __rotto = false; }'); pg.locator('#prova .btn', has_text='Riprova questo').click(); s = fine(pg); ok(s['libri'] == ['Capitolo 1', 'Capitolo 2'] and s['monchi'] == 0, '«Riprova questo» lo aggiunge (%s)' % s['libri']); ctx.close()
    for nome, rovina in (('copia monca', 'b.slice(0, 300)'), ('copia con byte sbagliati in mezzo', 'b.fill(0, 400, 420)')):
        ctx, pg = pagina(); pg.evaluate(MODULO); pg.evaluate("() => { const v = Cache.prototype.put; Cache.prototype.put = async function (u, r) { const b = new Uint8Array(await r.arrayBuffer()); return v.call(this, u, new Response(/__pdf/.test(u) ? ROVINA : b)); }; }".replace('ROVINA', rovina)); scegli(pg, GRANDI[:1]); s = fine(pg); ok(s['libri'] == [] and s['byte'] == 0 and 'Non riesco a leggerlo' in riga(pg), nome + ' nella cache: non è «aggiunto» e non resta niente (%s)' % s); ctx.close()
    ctx, pg = pagina(); pg.evaluate(MODULO); pg.evaluate("() => { const v = Cache.prototype.put; let k = 0; Cache.prototype.put = function (u, r) { return /__pdf/.test(u) && ++k > 1 ? Promise.reject(new DOMException('x', 'QuotaExceededError')) : v.call(this, u, r); }; }"); scegli(pg, GRANDI); s = fine(pg); pg.locator('#prova b', has_text='non aggiunti').wait_for(); t = riga(pg)
    ok(s['libri'] == ['Capitolo 1'] and s['orfani'] == 0 and '1 PDF aggiunto, 3 non aggiunti' in t and 'Spazio del dispositivo esaurito' in t and 'Riprova questi 3' in t, 'spazio finito: si ferma, il primo resta (%s)' % t.replace('\n', ' ')[:160]); ctx.close()

    # ---------- copia su Drive a pezzi: 10 MB = 3 pezzi ----------
    FINTO = """guasti => { const S = window.__S = { sess: {}, file: [], log: [], guasti, n: 0 }; Object.defineProperty(Drive, 'collegato', { get: () => true, configurable: true }); Drive.per = () => Drive; Drive.sottocartella = async () => 'cart'; radice().querySelectorAll('dialog').forEach(d => d.close());
      Drive.api = async (p, o) => ({ files: S.file.filter(f => o.query.q.includes(f.hash)).map(f => ({ id: f.id })) });
      Drive.firma = async (u, o = {}) => { S.log.push(o.method + ' ' + (o.headers?.['Content-Range'] || 'apre')); if (o.method === 'DELETE') throw new Error('mai');
        if (o.method === 'POST') { const k = 's' + ++S.n; S.sess[k] = { meta: JSON.parse(o.body), dati: new Uint8Array(0) }; return new Response('', { headers: { Location: 'https://www.googleapis.com/upload/' + k } }); }
        const s = S.sess[u.split('/').pop()], [, da, a, N] = /bytes (?:(\\d+)-(\\d+)|\\*)\\/(\\d+)/.exec(o.headers['Content-Range']), corpo = new Uint8Array(await new Response(o.body).arrayBuffer()), g = da !== undefined && S.guasti.shift();
        const p = document.querySelector('[data-copia-pdf]'); S.pill = [...S.pill || [], p ? p.textContent : ''];
        if (g === 'rete') throw new TypeError('Failed to fetch'); if (g === 'scade') { delete S.sess[u.split('/').pop()]; throw new TypeError('Failed to fetch'); } if (!s) return new Response('no', { status: 404 });
        if (s.id) return new Response(JSON.stringify({ id: s.id })); const prendi = g === 'meta' ? corpo.slice(0, 2097152) : corpo;
        if (da !== undefined) { if (+da !== s.dati.length) return new Response('salto', { status: 400 }); const t = new Uint8Array(s.dati.length + prendi.length); t.set(s.dati); t.set(prendi, s.dati.length); s.dati = t; }
        if (s.dati.length < +N) return new Response(null, { status: 308, headers: s.dati.length ? { Range: 'bytes=0-' + (s.dati.length - 1) } : {} });
        const d = Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', s.dati)), x => x.toString(16).padStart(2, '0')).join(''); s.id = 'f' + S.file.length; S.file.push({ id: s.id, hash: s.meta.appProperties.imcHash, vera: d }); if (g === 'persa') throw new TypeError('Failed to fetch'); return new Response(JSON.stringify({ id: s.id })); }; }"""
    LIBRO = """async () => { const b = new Uint8Array(1e7); for (let i = 0; i < b.length; i++) b[i] = i * 7 + (i >> 9); const h = Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', b)), x => x.toString(16).padStart(2, '0')).join(''), id = 'locale-' + h; await PdfCache.conserva(id, b, h);
      await Stato.salva({ id: 'lib-g', type: 'libro', updatedAt: 0, nome: 'Atlante', materia: 'BIO', fonte: 'auto', mappa: null, pdf: [{ nome: 'Atlante.pdf', id, versione: h, pagine: 2 }] }); await caricaChunk('copia-pdf.js', () => typeof CopiaPdf !== 'undefined'); await caricaChunk('prepara-tutti.js', () => typeof PreparaTutti !== 'undefined'); PreparaTutti.libro = async () => undefined; }"""
    for guasti, giri, nome, prova in (([], 1, 'senza guasti', lambda l: len(l) == 4), ([None, 'rete'], 2, 'rete caduta al secondo pezzo', lambda l: l.count('PUT bytes 0-4194303/10000000') == 1 and l.count('POST apre') == 1), (['meta'], 1, 'Drive tiene solo mezzo pezzo', lambda l: 'PUT bytes 2097152-6291455/10000000' in l), ([None, 'scade'], 2, 'sessione scaduta', lambda l: l.count('POST apre') == 2 and l.count('PUT bytes 0-4194303/10000000') == 2), ([None, None, 'persa'], 2, 'arrivato tutto ma risposta persa', lambda l: l.count('POST apre') == 1)):
        ctx, pg = pagina(); pg.evaluate(LIBRO); pg.evaluate(FINTO, guasti); r = [pg.evaluate("async () => { const n = await CopiaPdf.copiaTutti(); return [n, !!Stato.prendi('lib-g').pdf[0].drive, !!document.querySelector('[data-copia-pdf]')]; }") for _ in range(giri)]; S = pg.evaluate('() => ({ log: __S.log, file: __S.file, pill: __S.pill })')
        ok(r[-1] == [0, True, False] and all(x == [1, False, False] for x in r[:-1]) and len(S['file']) == 1 and S['file'][0]['hash'] == S['file'][0]['vera'] and prova(S['log']), 'Drive, %s: un file solo, byte identici (%s)' % (nome, ', '.join(S['log'])))
        if not guasti: ok(S['pill'] == ['Copio su Drive · 1 di 1 · %d%%' % x for x in (0, 42, 84)], 'percentuale a vista, e alla fine sparisce (%s)' % S['pill'])
        ctx.close()

    # 24/12 (6g.1.t): l'app si chiude a metà copia. Il finto Drive tiene la sessione, come quello vero; la pagina nuova riprende da dove era arrivato
    TIENI = "() => ({ sess: Object.fromEntries(Object.entries(__S.sess).map(([k, s]) => [k, { ...s, dati: Array.from(s.dati.slice(-3)), n: s.dati.length }])), file: __S.file, n: __S.n })"
    RIDAI = "([x, resto]) => { Object.assign(__S, { file: x.file, n: x.n }); for (const [k, s] of Object.entries(x.sess)) { const b = new Uint8Array(s.n); for (let i = 0; i < s.n; i++) b[i] = i * 7 + (i >> 9); __S.sess[k] = { ...s, dati: b }; } __S.prima = resto; const v = Drive.firma; Drive.firma = (u, o) => __S.prima.length && /\\*/.test(o.headers?.['Content-Range'] || '') ? (__S.log.push('stato ' + __S.prima[0]), Promise.resolve(new Response('no', { status: __S.prima.shift() }))) : v(u, o); }"
    COPIA = "async () => [await CopiaPdf.copiaTutti(), !!Stato.prendi('lib-g').pdf[0].drive]"; CHIAVI = "() => Object.keys(localStorage).filter(k => k.startsWith('imc-copia:')).length"
    CARICA = "async () => { await caricaChunk('copia-pdf.js', () => typeof CopiaPdf !== 'undefined'); await caricaChunk('prepara-tutti.js', () => typeof PreparaTutti !== 'undefined'); PreparaTutti.libro = async () => undefined; }"
    def chiusa(guasti, resto=(), prima=None):
        ctx, pg = pagina(); pg.evaluate(LIBRO); pg.evaluate(FINTO, guasti); r = pg.evaluate(COPIA); s = pg.evaluate(TIENI); pg.evaluate('() => Stato.scritto()'); pg.close(run_before_unload=False); _, pg = pagina(ctx); pg.evaluate(CARICA); n = pg.evaluate(CHIAVI)
        if prima: pg.evaluate(prima)
        pg.evaluate(FINTO, []); pg.evaluate(RIDAI, [s, list(resto)]); return ctx, pg, r, n
    INTERO = 'PUT bytes 0-4194303/10000000'
    ctx, pg, r, n = chiusa([None, 'rete']); r2 = pg.evaluate(COPIA); l = pg.evaluate('() => __S.log'); f = pg.evaluate('() => __S.file')
    ok(r == [1, False] and n == 1 and r2 == [0, True] and l == ['PUT bytes */10000000', 'PUT bytes 4194304-8388607/10000000', 'PUT bytes 8388608-9999999/10000000'] and len(f) == 1 and f[0]['hash'] == f[0]['vera'], 'app chiusa a metà copia: riaperta, continua dal secondo pezzo, byte identici (%s)' % l)
    ok(pg.evaluate(CHIAVI) == 0, 'finita la copia, l’indirizzo del caricamento è cancellato'); ctx.close()
    ctx, pg, r, n = chiusa([None, 'rete'], [503, 429]); r2 = [pg.evaluate(COPIA) for _ in range(3)]; l = pg.evaluate('() => __S.log')
    ok(r2 == [[1, False], [1, False], [0, True]] and 'POST apre' not in l and INTERO not in l, 'Drive occupato (503, 429) quando si riprende: ciò che è già salito non si butta (%s)' % l); ctx.close()
    ctx, pg, r, n = chiusa([None, 'rete'], [404]); r2 = pg.evaluate(COPIA); l = pg.evaluate('() => __S.log'); ok(r2 == [0, True] and l.count('POST apre') == 1 and INTERO in l and pg.evaluate(CHIAVI) == 0, 'dopo una settimana l’indirizzo è scaduto: da capo, e finisce (%s)' % l); ctx.close()
    ctx, pg, r, n = chiusa([None, None, 'persa']); pg.evaluate("() => { const v = Drive.api; Drive.api = async (p, o) => /imcHash/.test(o.query?.q || '') ? { files: [] } : v(p, o); }"); r2 = pg.evaluate(COPIA); l = pg.evaluate('() => __S.log'); ok(r2 == [0, True] and l == ['PUT bytes */10000000'] and len(pg.evaluate('() => __S.file')) == 1, 'arrivato tutto, app chiusa prima di saperlo, ricerca di Drive in ritardo: nessun doppione (%s)' % l); ctx.close()
    for nome, via in (('«Esci»', 'Privacy.pulisciLocalStorage(false)'), ('«Esci e cancella» e cambio di account', 'Privacy.pulisciLocalStorage(true)')):
        ctx, pg, r, n = chiusa([None, 'rete'], prima='() => { ' + via + '; }'); ok(n == 1 and pg.evaluate(CHIAVI) == 0, nome + ': l’indirizzo del caricamento va via'); ctx.close()
    ctx, pg, r, n = chiusa([None, 'rete']); pg.evaluate("() => { Drive.sottocartella = async () => 'cart-due'; }"); r2 = pg.evaluate(COPIA); l = pg.evaluate('() => __S.log'); ok(r2 == [0, True] and l[0] == 'POST apre' and not any('*/' in x for x in l), 'un altro account ha un’altra cartella: l’indirizzo del primo non si usa (%s)' % l); ctx.close()
    ctx, pg, r, n = chiusa([None, 'rete']); t = pg.evaluate("async () => { await Stato.scritto(); return JSON.stringify([...Stato.rec.values()]); }"); ok('/upload/' not in t and 'imc-copia' not in t, 'l’indirizzo non sta nei dati che si sincronizzano'); ctx.close()

    # 25/12 (D): memoria del dispositivo piena e rete che cade ad app aperta: l'indirizzo resta almeno in memoria, se no un libro grande su rete debole ripartiva da capo ogni volta
    ctx, pg = pagina(); pg.evaluate(LIBRO); pg.evaluate(FINTO, [None, 'rete']); pg.evaluate(CARICA); pg.evaluate("() => { const v = Storage.prototype.setItem; Storage.prototype.setItem = function (k, x) { if (String(k).startsWith('imc-copia:')) throw new DOMException('x', 'QuotaExceededError'); return v.call(this, k, x); }; }")
    r = [pg.evaluate(COPIA), pg.evaluate(COPIA)]; l = pg.evaluate('() => __S.log'); f = pg.evaluate('() => __S.file'); ok(r == [[1, False], [0, True]] and l.count('POST apre') == 1 and l.count(INTERO) == 1 and pg.evaluate(CHIAVI) == 0 and len(f) == 1 and f[0]['hash'] == f[0]['vera'], 'memoria piena, la rete cade a metà: riprende da dove era, senza rimandare il primo pezzo (%s)' % l); ctx.close()

    # 24/12 (D): «Prepara» e la copia dopo la sincronizzazione sullo stesso libro, su un Drive che risponde 400 a un pezzo già arrivato: senza il turno unico fallivano tutte e due
    ctx, pg = pagina(); pg.evaluate(LIBRO); pg.evaluate(FINTO, []); r = pg.evaluate("""async () => { const passi = [], p = Stato.prendi('lib-g').pdf[0]; await Promise.all([Schermo.turno(() => CopiaPdf.copiaUno(Stato.prendi('lib-g'), p.id, (x, t) => passi.push(Math.round(x / t * 100)))), CopiaPdf.copiaTutti(true)]);
      return [__S.file.length, __S.log.length, passi, !!Stato.prendi('lib-g').pdf[0].drive]; }"""); ok(r == [1, 4, [0, 42, 84], True], '«Prepara» e copia insieme, Drive severo: un file solo, nessun pezzo mandato due volte, percentuale anche per chi prepara (%s)' % r); ctx.close()

    # ---------- scarico che non risponde ----------
    ctx, pg = pagina(); r = pg.evaluate("""async () => { const vero = setTimeout; window.setTimeout = (f, t, ...a) => vero(f, t === 6e4 ? 300 : t, ...a); Drive.per = () => Drive; const prova = (pezzi, ogni) => { Drive.firma = async (u, o) => /alt=media/.test(u) ? new Response(new ReadableStream({ async start(c) { o.signal.addEventListener('abort', () => c.error(o.signal.reason)); for (let i = 0; i < pezzi; i++) { await new Promise(r => vero(r, ogni)); c.enqueue(new TextEncoder().encode('%PDF-1.4 x')); } if (pezzi > 5) c.close(); } })) : new Response('{}'); return PdfCache.prendi('drv' + pezzi, undefined, 'v').then(b => b.length, e => e.name); };
      return [await prova(2, 50), await prova(8, 150)]; }"""); ok(r == ['TimeoutError', 80], 'scarico muto fermato; uno lento, ma vivo, arriva in fondo anche oltre il limite (%s)' % r); ctx.close()
    br.close()
srv.shutdown()
print('\n%s' % ('%d ERRORI' % len(err) if err else 'TUTTO OK')); [print(' -', e) for e in err]
raise SystemExit(1 if err else 0)
