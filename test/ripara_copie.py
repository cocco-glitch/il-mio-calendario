"""24/12/2026 (6g.1.aa, trovato da A): un PDF del dispositivo già copiato su Drive e sostituito con «È una nuova versione» ereditava la copia del vecchio: il nuovo non saliva mai.
La riparazione dei libri già colpiti (07-riparapdf.ts), nel giro di copia dopo la sincronizzazione. Dati inventati, Drive finto che non sa cancellare né sovrascrivere (se ci si prova, è un errore).
- R1 byte giusti: sale il nuovo, la copia vecchia va alla versione vecchia, il libro torna «+ Drive», il secondo giro non chiede niente; R2 e R8 cache sporca (byte vecchi con l'impronta nuova): non sale niente, i byte sbagliati si tolgono;
- R3 copia senza impronta leggibile, una o due versioni; R4 due sostituzioni di fila; R5 rete che cade; R6 copia già giusta; R7 il nuovo è già su Drive; R9 copia normale con byte di un'altra versione; R10 «Esci» lo conta; R11 byte rovinati;
- R18-R20 libri rovinati, PDF nel cestino mentre aspetta il turno, caricamento che non risponde;
- R22 (6g.1.x) versione sostituita mai copiata su Drive;
- R12-R14 etichetta giusta su un file sbagliato: conta il contenuto; R15 sostituito mentre la copia sale.
Uso: python3 test/ripara_copie.py"""
import os
from playwright.sync_api import sync_playwright
from comune import chiudi_rete, ruolo_url, servi
srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
# file: id → { imcHash, vera (impronta dei byte arrivati) }; `cade` = 'meta' o 'put': un errore di rete solo
FINTO = """async () => { const S = window.__S = { file: {}, log: [], cade: '', n: 0, sess: {} }; const hex = async b => Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', b)), x => x.toString(16).padStart(2, '0')).join('');
  Object.defineProperty(Drive, 'collegato', { get: () => true, configurable: true }); Drive.per = () => Drive; Drive.sottocartella = async () => 'cart'; const cade = q => { if (S.cade === q) { S.cade = ''; throw new TypeError('Failed to fetch'); } };
  Drive.api = async (p, o) => { S.log.push('api'); if (o.method && o.method !== 'GET') throw new Error('VIETATO ' + o.method); const m = /^files\\/(.+)$/.exec(p); if (m) { cade('meta'); const f = S.file[m[1]]; if (!f) throw new Error('Drive 404: File not found'); return { sha256Checksum: f.muta ? undefined : f.vera, appProperties: f.imcHash ? { imcHash: f.imcHash } : undefined, trashed: !!f.cestino, modifiedTime: '2026-12-01T10:00:00Z', size: '10' }; }
    const h = /value='([^']+)'/.exec(o.query.q); return { files: h ? Object.entries(S.file).filter(([, f]) => f.imcHash === h[1] && !f.cestino).map(([id, f]) => ({ id, sha256Checksum: f.muta ? undefined : f.vera })) : [] }; };
  Drive.firma = async (u, o = {}) => { if (o.method === 'POST') { const k = 's' + ++S.n; S.sess[k] = JSON.parse(o.body); return new Response('', { headers: { Location: 'https://finto/' + k } }); } if (o.method !== 'PUT') throw new Error('VIETATO ' + o.method); cade('put');
    const k = u.split('/').pop(), id = 'nuova-' + k, m = S.sess[k];
    // a pezzi (N35), come Drive: 308 e i byte arrivati finché manca qualcosa; «bytes */N» chiede solo a che punto è; il file nasce con l'ultimo pezzo
    const [, da, N] = /bytes (?:(\\d+)-\\d+|\\*)\\/(\\d+)/.exec(o.headers['Content-Range']); m.dati ||= new Uint8Array(0); if (da !== undefined) { if (+da !== m.dati.length) return new Response('salto', { status: 400 }); const c = new Uint8Array(await new Response(o.body).arrayBuffer()), t = new Uint8Array(m.dati.length + c.length); t.set(m.dati); t.set(c, m.dati.length); m.dati = t; }
    if (m.dati.length < +N) return new Response(null, { status: 308, headers: m.dati.length ? { Range: 'bytes=0-' + (m.dati.length - 1) } : {} });
    S.log.push('carica'); S.file[id] = { imcHash: m.appProperties.imcHash, vera: await hex(m.dati) }; return new Response(JSON.stringify({ id })); };
  window.__hex = hex; window.__byte = (k, n) => { const b = new Uint8Array(n || 3000); for (let i = 0; i < b.length; i++) b[i] = i * 7 + k * 31 + (i >> 9); return b; };
  // libro con versioni 1..v (la v è quella di adesso); `cache` = versione dei byte tenuti sotto l'impronta di adesso (0 = nessuno, -1 = rovinati)
  window.__libro = async ({ v = 2, drive, cache = v, senzaNome = true, copiaDi = 1, n = 3000, extra = {} }) => { const h = []; for (let i = 1; i <= v; i++) h[i] = await hex(__byte(i, n)); if (drive) S.file[drive] = { imcHash: copiaDi ? h[copiaDi] : undefined, vera: h[copiaDi || 1], muta: !copiaDi, ...extra };
    const id = 'locale-' + h[v]; if (cache) await PdfCache.conserva(id, cache < 0 ? __byte(99, n) : __byte(cache, n), h[v]);
    const precedenti = []; for (let i = v - 1; i; i--) precedenti.push({ id: 'locale-' + h[i], versione: h[i], pagine: 5, quando: i, ...(senzaNome ? {} : { nome: 'Atlante.pdf' }) });
    await Stato.salva({ id: 'lib-a', type: 'libro', updatedAt: 0, nome: 'Atlante', materia: 'BIO', fonte: 'auto', mappa: null, pdf: [{ nome: 'Atlante.pdf', id, versione: h[v], pagine: 6, ...(drive ? { drive, driveModificato: '2026-11-01', byte: 5, figure: '2026-11-01' } : {}), precedenti }] }); await Stato.scritto(); window.__h = h; };
  window.__giro = async () => { S.log = []; const fatto = pdfDaCopiare(); if (fatto) await conCopiaPdf(true); for (let i = 0; i < 100 && Schermo.occupato(); i++) await new Promise(k => setTimeout(k, 30)); const p = (Stato.prendi('lib-a')?.pdf || [{}])[0], c = await (await caches.open('imc-pdf')).keys(); return { h: __h, p, partito: fatto, api: S.log.filter(x => x === 'api').length, su: S.log.filter(x => x === 'carica').length, file: S.file, byte: c.length, dubbia: typeof copiaDubbia === 'undefined' ? null : copiaDubbia(p) }; };
  await caricaChunk('prepara-tutti.js', () => typeof PreparaTutti !== 'undefined'); PreparaTutti.libro = async () => undefined; }"""
with sync_playwright() as pw:
    br = pw.chromium.launch()
    def giro(libro, altri=1, cade='', prima=''):
        ctx = br.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce'); chiudi_rete(ctx, forza=True); pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror ' + str(e)))
        pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar'); pg.evaluate(FINTO); pg.evaluate('l => __libro(l)', libro)
        if prima: pg.evaluate(prima)
        pg.evaluate('c => { __S.cade = c; }', cade); return [pg.evaluate('() => __giro()') for _ in range(altri)] + [pg, ctx]
    giusta = lambda r: r['p'].get('drive') in r['file'] and r['file'][r['p']['drive']]['imcHash'] == r['file'][r['p']['drive']]['vera'] == r['h'][-1]
    vecchi = lambda r: [x.get('drive') for x in r['p']['precedenti']]
    vere = lambda r: all(f['imcHash'] == f['vera'] for i, f in r['file'].items() if i.startswith('nuova'))   # ogni file caricato ha il contenuto della sua etichetta
    nomi = lambda r: all(x.get('nome') == 'Atlante.pdf' for x in r['p']['precedenti'])
    ferma = lambda r, d: r['su'] == 0 and r['p'].get('drive') == d and not any('nome' in x for x in r['p']['precedenti'])

    for n in (3000, 12000000):
        a, b, pg, c = giro({'drive': 'V', 'n': n}, 2); ok(giusta(a) and a['su'] == 1 and vecchi(a) == ['V'] and nomi(a) and 'driveModificato' not in a['p'] and 'figure' not in a['p'] and 'V' in a['file'], 'R1 byte giusti (%d): il nuovo sale, la copia vecchia resta alla versione vecchia (%s, %s)' % (n, a['p'].get('drive'), vecchi(a))); ok(not b['partito'] and b['api'] == b['su'] == 0, 'R1 secondo giro: nessuna richiesta')
        c.close()
    a, b, pg, c = giro({'drive': 'V', 'cache': 1}, 2); ok(ferma(a, 'V') and a['byte'] == 0 and a['dubbia'], 'R2 cache sporca: non sale niente, i byte vecchi con l’impronta nuova si tolgono, il libro resta da riparare (%s)' % a['p'].get('drive')); ok(b['su'] == b['api'] == 0, 'R2 finché l’app è aperta non si richiede'); c.close()
    a, pg, c = giro({'drive': 'V', 'copiaDi': 0}); ok(giusta(a) and vecchi(a) == ['V'], 'R3 copia senza impronta, una versione sola: è sua'); c.close()
    a, pg, c = giro({'drive': 'V', 'copiaDi': 0, 'v': 3}); ok(giusta(a) and vecchi(a) == [None, None] and nomi(a), 'R3 copia senza impronta, due versioni: non si tira a indovinare (%s)' % vecchi(a)); c.close()
    a, pg, c = giro({'drive': 'V'}, prima='() => { delete __S.file.V; }'); ok(giusta(a), 'R3 copia vecchia tolta da Drive: il nuovo sale lo stesso'); c.close()
    a, pg, c = giro({'drive': 'V', 'v': 3}); ok(giusta(a) and vecchi(a) == [None, 'V'], 'R4 due sostituzioni di fila: la copia va alla prima versione (%s)' % vecchi(a)); c.close()
    for q in ('meta', 'put'):
        a, pg, c = giro({'drive': 'V'}, cade=q); prova = ferma(a, 'V') and a['dubbia'] and a['byte'] == 1; b = pg.evaluate('() => __giro()'); ok(prova and giusta(b) and vecchi(b) == ['V'], 'R5 rete caduta (%s): tutto com’era, al giro dopo si ripara' % q); c.close()
    a, b, pg, c = giro({'drive': 'G', 'copiaDi': 2}, 2); ok(giusta(a) and a['su'] == 0 and a['p']['drive'] == 'G' and a['p'].get('figure') and nomi(a) and not b['partito'], 'R6 copia già giusta: non si ricarica, testo e figure restano'); c.close()
    a, pg, c = giro({'drive': 'G', 'copiaDi': 2, 'extra': {'cestino': True}}); ok(giusta(a) and a['su'] == 1, 'R6 copia giusta ma nel cestino di Drive: se ne fa un’altra'); c.close()
    a, pg, c = giro({'drive': 'V'}, prima="() => { __S.file.N = { imcHash: __h[2], vera: __h[2] }; }"); ok(giusta(a) and a['p']['drive'] == 'N' and a['su'] == 0, 'R7 il nuovo è già su Drive: si collega, non si ricarica'); c.close()
    a, b, pg, c = giro({'drive': 'G', 'copiaDi': 2, 'cache': 1, 'senzaNome': False}, 2, prima="() => { __S.file.V = { imcHash: __h[1], vera: __h[1] }; }"); ok(a['byte'] == 0 and a['su'] == 0 and a['p']['drive'] == 'G' and not b['partito'], 'R8 riparato altrove, cache sporca qui: i byte sbagliati si tolgono, una volta sola'); c.close()
    a, pg, c = giro({'cache': 1, 'senzaNome': False}); ok('drive' not in a['p'] and vere(a) and a['h'][2] not in [f['imcHash'] for f in a['file'].values()] and vecchi(a)[0] in a['file'], 'R9 copia normale con byte di un’altra versione: non salgono come nuovo, ma col loro nome (%s)' % vecchi(a)); c.close()
    a, pg, c = giro({'drive': 'V'}, cade='meta'); n = pg.evaluate("async () => { await Privacy.conProteggi(); return (await Proteggi.soloQui()).pdf; }"); ok(n == 1, 'R10 «Esci e cancella» lo conta fra i PDF solo su questo dispositivo (%s)' % n); c.close()
    CHIAVI = "async () => (await (await caches.open('imc-pdf')).keys()).map(r => decodeURIComponent(r.url.split('/__pdf/')[1]))"
    a, pg, c = giro({'drive': 'V', 'cache': -1}); k = pg.evaluate(CHIAVI); v = pg.evaluate("() => __hex(__byte(99, 3000))"); ok(ferma(a, 'V') and k == ['locale-%s@%s' % (v, v)], 'R11 byte rovinati che su Drive non ci sono: non salgono e non si perdono, ma non stanno più sotto il nome del nuovo'); c.close()
    # R21 (D, 6g.1.ad): la versione vecchia è stata tolta da Drive e qui c'erano solo i suoi byte, col nome della nuova
    a, pg, c = giro({'drive': 'V', 'cache': 1}, prima="() => { delete __S.file.V; }"); h = a['h']; k = pg.evaluate(CHIAVI); r = pg.evaluate("async () => { const p = Stato.prendi('lib-a').pdf[0], leggi = (id, v) => PdfCache.prendi(id, undefined, v, true).then(__hex, e => e.message); return [await leggi(p.id, p.versione), await leggi(p.precedenti[0].id, p.precedenti[0].versione)]; }")
    ok(k == ['locale-%s@%s' % (h[1], h[1])] and 'seleziona di nuovo il file' in r[0] and r[1] == h[1] and vere(a) and a['file'].get(vecchi(a)[0], {}).get('vera') == h[1], 'R21 vecchia tolta da Drive: i suoi byte restano, sotto il suo nome, e il PDF nuovo non apre la vecchia (%s)' % [x[:45] for x in r]); n = pg.evaluate("async () => { await Privacy.conProteggi(); return (await Proteggi.soloQui()).pdf; }"); ok(n == 0, 'R21 e risalgono su Drive col loro nome: «Esci» non li conta più (%s)' % n); c.close()
    a, pg, c = giro({'v': 1}, prima="() => { const p = Drive.firma; Drive.firma = async (u, o) => { if (o.method === 'PUT') { const l = Stato.prendi('lib-a'), x = l.pdf[0]; await Stato.salva({ ...l, pdf: [{ nome: x.nome, id: 'locale-altra', versione: 'altra', precedenti: [{ id: x.id, versione: x.versione, nome: x.nome, quando: 1 }] }] }); } return p(u, o); }; }"); ok(vecchi(a) == ['nuova-s1'] and 'drive' not in a['p'], 'R15 sostituito mentre saliva: la copia resta scritta nella versione vecchia (%s)' % vecchi(a)); c.close()
    a, pg, c = giro({'drive': 'V'}, prima="async () => { const l = Stato.prendi('lib-a'), h = await __hex(__byte(3)); await PdfCache.conserva('locale-' + h, __byte(3), h); await Stato.salva({ ...conVersioni(l, [{ nome: 'Atlante.pdf', id: 'locale-' + h, versione: h, pagine: 7 }], 9).l }); __h.push(h); }"); ok(giusta(a) and vere(a) and a['file'].get(vecchi(a)[0], {}).get('vera') == a['h'][2], 'R16 sostituito di nuovo prima della riparazione: quella di mezzo ha la sua copia, non la vecchia (%s)' % vecchi(a)); c.close()
    a, b, pg, c = giro({'drive': 'V', 'cache': 0, 'senzaNome': False}, 2, prima="async () => { __S.file.N = { imcHash: __h[2], vera: __h[2] }; const l = Stato.prendi('lib-a'); await Stato.salva({ ...l, pdf: [{ ...l.pdf[0], precedenti: [{ ...l.pdf[0].precedenti[0], drive: 'V' }] }] }); }"); ok(a['p']['drive'] == 'N' and vecchi(a) == ['V'] and a['su'] == 0 and not b['partito'], 'R17 la stessa copia nel PDF nuovo e nel vecchio (unione con un dispositivo non riparato): si corregge, anche senza i byte (%s, %s)' % (a['p']['drive'], vecchi(a))); c.close()
    for rotto in ('7', '[null]', '[{ id: 12 }]', '"x"', 'null'):   # 6g.1.ac (D): un libro rovinato non ferma la copia degli altri
        a, pg, c = giro({'v': 1}, prima="() => { Stato.salva({ id: 'lib-0', type: 'libro', updatedAt: 0, nome: 'Rotto', materia: 'BIO', fonte: 'auto', mappa: null, pdf: %s }, true); }" % rotto); ok(giusta(a), 'R18 un libro con pdf %s: gli altri si copiano lo stesso' % rotto); c.close()
    # R22 (6g.1.x): una versione sostituita mai copiata su Drive, coi byte qui: sale anche lei, una volta; senza i byte non ferma gli altri
    a, b, pg, c = giro({'v': 3, 'senzaNome': False}, 2, prima="async () => { await PdfCache.conserva('locale-' + __h[2], __byte(2), __h[2]); }"); f = a['file']; v = vecchi(a); ok(giusta(a) and a['su'] == 2 and f.get(v[0], {}).get('vera') == a['h'][2] and v[1] is None and b['su'] == 0, 'R22 la versione sostituita e mai copiata sale anche lei, col suo contenuto (%s)' % v); c.close()
    # R19 (D): messo nel cestino, o il libro eliminato, mentre aspetta il turno: non sale. Ripristinato, sale al giro dopo
    for come in ('cestino', 'libro'):
        a, pg, c = giro({'v': 1}, prima="() => { const l = Stato.prendi('lib-a'); window.__l = JSON.parse(JSON.stringify(l)); const t = Schermo.turno; Schermo.turno = async f => { Schermo.turno = t; %s; return t(f); }; }" % ("await Stato.salva({ ...l, pdf: [{ nome: 'B.pdf', id: 'drvB' }], pdfCestino: [{ ...l.pdf[0], via: 5 }] })" if come == 'cestino' else "await Stato.salva({ ...l, deleted: true })"))
        b = pg.evaluate("async () => { await Stato.salva({ ...__l, deleted: false, pdfCestino: [] }); return __giro(); }"); ok(a['su'] == 0 and giusta(b) and b['su'] == 1, 'R19 %s mentre aspetta il turno: non sale; ripristinato, sale (%d, %d)' % ('PDF nel cestino' if come == 'cestino' else 'libro eliminato', a['su'], b['su'])); c.close()
    # R20 (D): un caricamento che non risponde mai si ferma da sé (2 minuti a pezzo, qui 300 ms) e libera il turno
    a, b, d, pg, c = giro({'v': 1, 'n': 6000000}, 3, prima="() => { const v = AbortSignal.timeout.bind(AbortSignal), f = Drive.firma; AbortSignal.timeout = ms => v(ms === 12e4 ? 300 : ms); let muta = 2; window.__pz = []; Drive.firma = (u, o) => { const r = o.method === 'PUT' && /bytes (\\d+)-(\\d+)/.exec(o.headers['Content-Range']); if (r) __pz.push(r[2] - r[1] + 1); return r && muta-- > 0 ? new Promise((_, no) => o.signal.addEventListener('abort', () => no(o.signal.reason))) : f(u, o); }; }")
    z = pg.evaluate('() => __pz'); ok(a['su'] == b['su'] == 0 and 'drive' not in b['p'] and giusta(d) and pg.evaluate("async () => (await navigator.locks.query()).held.filter(l => l.name === 'imc-pdf-pesante').length") == 0, 'R20 caricamento muto: si ferma, il turno si libera, più avanti sale (%s)' % d['p'].get('drive')); ok(z[:3] == [4194304, 2097152, 1048576] and set(z[3:-1]) == {1048576}, 'R20 su una rete troppo lenta il pezzo si dimezza a ogni scadenza (%s)' % z); c.close()
    for muta in (False, True):   # D: il secondo dispositivo ha caricato per primo: su Drive l'etichetta del nuovo copre il contenuto del vecchio
        a, b, pg, c = giro({'drive': 'V'}, 2, prima="() => { __S.file.X = { imcHash: __h[2], vera: __h[1], muta: %s }; }" % str(muta).lower()); ok(giusta(a) and a['su'] == 1 and 'X' in a['file'] and not b['partito'], 'R12 etichetta giusta su un file sbagliato%s: il nuovo sale lo stesso (%s)' % (', senza SHA-256 di Drive' if muta else '', a['p'].get('drive'))); c.close()
        a, pg, c = giro({'drive': 'X', 'copiaDi': 2}, prima="() => { Object.assign(__S.file.X, { vera: __h[1], muta: %s }); }" % str(muta).lower()); ok(giusta(a) and a['su'] == 1 and vecchi(a) == [None if muta else 'X'], 'R13 il libro è collegato proprio a quel file%s: sale il nuovo, il vecchio va alla versione di cui è il contenuto (%s)' % (', senza SHA-256 di Drive' if muta else '', vecchi(a))); c.close()
    a, pg, c = giro({}, prima="() => { __S.file.X = { imcHash: __h[2], vera: __h[1] }; }"); ok(giusta(a) and a['su'] == 1, 'R14 anche la copia normale non si fida di un’etichetta smentita da Drive'); c.close()
    br.close()
srv.shutdown()
print('\n%s' % ('%d ERRORI' % len(err) if err else 'TUTTO OK')); [print(' -', e) for e in err]
raise SystemExit(1 if err else 0)
