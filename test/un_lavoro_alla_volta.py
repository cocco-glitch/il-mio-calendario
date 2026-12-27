"""24/12/2026 (N40, video dell'utente: iPad, l'app si chiude 3 s dopo un'aggiunta, mentre «Prepara tutti» lavora e un PDF grande aspetta la copia su Drive). Dati inventati, Drive finto.
Un PDF pesante alla volta in tutta l'app: la copia (dopo la sincronizzazione) e la preparazione non si sovrappongono mai.
- V1 coda al lavoro: la copia parte solo a coda finita; V2 copia già in corso: la coda aspetta, lo dice e poi va avanti; V3 il PDF da copiare è anche nella coda: niente attesa incrociata, una copia sola;
- V4 un'aggiunta in corso: la copia aspetta; V5 chi esce o cancella i dati non aspetta la coda; V6 un errore libera il turno; V7 senza navigator.locks; V8 due schede;
- V10 «Prepara» e la copia dopo la sincronizzazione sullo stesso libro, nella stessa scheda e in due: un file solo su Drive (24/12, D: online ne nascevano 2, 4 giri su 4);
- V11 col vero pdf.js: il testo di un PDF grande letto a intervalli è uguale a quello letto intero, resta nella cache, e un pezzo illeggibile dà un errore invece di un'attesa senza fine;
- V12 (6g.1.p) un libro con tre PDF, preparato mentre parte la copia: tre file su Drive, tre PDF nel libro;
- V13 (24/12, D) «Su questo dispositivo + Drive» solo se ogni PDF del libro ha la sua copia: tre parti con 0, 1, 2 o 3 copie, un PDF sostituito, un libro misto;
- V9 app chiusa con la copia in attesa: riparte alla sincronizzazione dopo; mentre aspetta l'app è libera di aggiornarsi.
Uso: python3 test/un_lavoro_alla_volta.py"""
import base64, os
from playwright.sync_api import sync_playwright
from comune import attesa, ruolo_url, servi
from comune_prepara import strumenti
srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); err = []
# segna ogni inizio e fine di copia (PUT) e preparazione (lettura del testo); `insieme` = quante al massimo nello stesso momento
SPIA = """() => { window.__r = []; window.__ins = 0; let ora = 0; const segna = async (t, f) => { ora++; __ins = Math.max(__ins, ora); __r.push(t + '+'); try { return await f(); } finally { ora--; __r.push(t + '-'); } };
  const p = Drive.firma, t = TestoPdf.tutte; Drive.firma = (u, o) => o && o.method === 'PUT' ? segna('copia', async () => { if (window.__cade) { __cade = 0; throw new TypeError('Failed to fetch'); } await (window.__tieni || new Promise(k => setTimeout(k, window.__lunga || 120))); return p(u, o); }) : p(u, o);
  TestoPdf.tutte = (...a) => segna('testo', async () => { await new Promise(k => setTimeout(k, 60)); return t(...a); }); }"""
GRANDE = "async n => { for (let i = 1; i <= n; i++) { await PdfCache.conserva('locale-g' + i, new Uint8Array(9500000).fill(100 + i, 0, 1), 'g' + i); await Stato.salva({ id: 'lib-g' + i, type: 'libro', updatedAt: 0, nome: 'Grande ' + i, materia: 'BIO', fonte: 'auto', mappa: null, pdf: [{ nome: 'Grande ' + i + '.pdf', id: 'locale-g' + i, versione: 'g' + i, pagine: 700 }] }, true); } await Stato.scritto(); }"
CODA = "n => PreparaTutti.avvia(Array.from({ length: n }, (_, i) => 'lib-Lezione0' + (i + 1)))"
FINITA = "() => !localStorage.getItem('imc-prepara-claude')"
COPIATO = "() => Stato.tutti('libro').filter(l => /^Grande/.test(l.nome)).every(l => l.pdf[0].drive)"
def pdf(pagine=30):
    """Un PDF vero con testo e un riempitivo per pagina, così il file occupa più intervalli."""
    og = [b'<</Type/Catalog/Pages 2 0 R>>', b'<</Type/Pages/Count %d/Kids[%s]>>' % (pagine, b' '.join(b'%d 0 R' % (4 + 3 * i) for i in range(pagine))), b'<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>']
    for i in range(pagine):
        t = b'BT /F1 12 Tf 40 780 Td 14 TL (Pagina %d: la soluzione tampone) Tj T* (The buffer keeps pH stable) Tj ET' % (i + 1); z = b'x' * 20000
        og += [b'<</Type/Page/Parent 2 0 R/MediaBox[0 0 595 842]/Contents %d 0 R/Resources<</Font<</F1 3 0 R>>>>>>' % (5 + 3 * i), b'<</Length %d>>stream\n%s\nendstream' % (len(t), t), b'<</Length %d>>stream\n%s\nendstream' % (len(z), z)]
    f, dove = b'%PDF-1.4\n', []
    for n, o in enumerate(og, 1): dove.append(len(f)); f += b'%d 0 obj\n%s\nendobj\n' % (n, o)
    x = len(f); return f + b'xref\n0 %d\n0000000000 65535 f \n' % (len(og) + 1) + b''.join(b'%010d 00000 n \n' % d for d in dove) + b'trailer<</Size %d/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF' % (len(og) + 1, x)
with sync_playwright() as pw:
    br = pw.chromium.launch(); ok, pagina, apri, aspetta, scorri = strumenti(br, BASE, err)
    def app(grandi=1, ctx=None, n=5):
        c, pg = pagina(n=n, ctx=ctx, ms=5); pg.evaluate("() => caricaChunk('prepara-tutti.js', () => typeof PreparaTutti !== 'undefined')"); pg.evaluate(SPIA)
        if grandi: pg.evaluate(GRANDE, grandi)
        return c, pg
    aspettata = lambda pg, f, ms=9000: attesa(lambda: pg.wait_for_function(f, timeout=ms))

    c, pg = app(); pg.evaluate(CODA, 5); pg.wait_for_function("() => __r.includes('testo+')"); pg.evaluate('() => { void conCopiaPdf(true); }'); fine = aspettata(pg, COPIATO); r = pg.evaluate('() => __r'); i = r.index('copia+') if 'copia+' in r else -1
    ok(fine and pg.evaluate('() => __ins') == 1 and r[:i].count('testo-') == 5, 'V1 coda di 5: la copia parte solo quando è finita, mai insieme (%d insieme, %s)' % (pg.evaluate('() => __ins'), ' '.join(r))); c.close()

    # 26/12: la copia resta in corso finché la coda non l'ha detto (prima durava 1,2 s: se il pannello si apriva più tardi era già finita)
    c, pg = app(); pg.evaluate('() => { window.__tieni = new Promise(k => { window.__lascia = k; }); void conCopiaPdf(true); }'); pg.wait_for_function("() => __r.includes('copia+')"); pg.evaluate(CODA, 3); apri(pg); detto = attesa(lambda: aspetta(pg, 'Aspetto la copia su Drive', 9000)); pg.evaluate('() => { window.__tieni = null; __lascia(); }'); fine = aspettata(pg, FINITA); r = pg.evaluate('() => __r')
    ok(detto and fine and pg.evaluate('() => __ins') == 1 and r[:2] == ['copia+', 'copia-'] and r.count('testo-') >= 3, 'V2 copia in corso: la coda lo dice, aspetta e poi finisce (%s)' % ' '.join(r)); c.close()

    c, pg = app(); pg.evaluate("() => PreparaTutti.avvia(['lib-Lezione01', 'lib-g1', 'lib-Lezione02'])"); pg.evaluate('() => { void conCopiaPdf(true); }'); fine = aspettata(pg, FINITA) and aspettata(pg, COPIATO); aspettata(pg, '() => !Schermo.occupato()'); r = pg.evaluate('() => __r'); ok(fine and r.count('copia+') == 1 and pg.evaluate('() => __ins') == 1, 'V3 il PDF grande è anche nella coda: una copia sola, nessuna attesa incrociata (%s)' % ' '.join(r)); c.close()

    c, pg = app(); pg.evaluate("() => { void Schermo.durante(new Promise(k => { window.__finito = k; })); void conCopiaPdf(true); }"); presto = aspettata(pg, "() => __r.includes('copia+')", 2500); pg.evaluate('() => __finito()'); ok(not presto and aspettata(pg, COPIATO), 'V4 un’aggiunta in corso: la copia aspetta, poi parte'); c.close()

    c, pg = app(); pg.evaluate(CODA, 5); pg.wait_for_function("() => __r.includes('testo+')"); r = pg.evaluate("async () => { void conCopiaPdf(true); await new Promise(k => setTimeout(k, 50)); const n = await conCopiaPdf(); return [n, __r.filter(x => x === 'testo-').length, !!localStorage.getItem('imc-prepara-claude')]; }"); ok(r[0] == 0 and r[1] < 5 and r[2] and pg.evaluate('() => __ins') == 1 and aspettata(pg, FINITA), 'V5 uscita o cancellazione dei dati: la copia prende il primo turno libero, non aspetta tutta la coda (%s)' % r); c.close()

    c, pg = app(grandi=2); r = pg.evaluate("async () => { __cade = 1; const n = await conCopiaPdf(true); for (let i = 0; i < 40 && (await navigator.locks.query()).held.some(l => l.name === 'imc-pdf-pesante'); i++) await new Promise(k => setTimeout(k, 50)); return [n, (await navigator.locks.query()).held.filter(l => l.name === 'imc-pdf-pesante').length]; }"); pg.evaluate(CODA, 2); ok(r[0] == 1 and r[1] == 0 and aspettata(pg, FINITA), 'V6 la prima copia fallisce: il turno si libera, l’altra e la coda vanno avanti (%s)' % r); r = pg.evaluate('() => conCopiaPdf(true)'); ok(r == 0, 'V6 al giro dopo si copia anche quella'); c.close()

    c, pg = pagina(n=5, ms=5); pg.evaluate("() => Object.defineProperty(navigator, 'locks', { value: undefined, configurable: true })"); pg.evaluate("() => caricaChunk('prepara-tutti.js', () => typeof PreparaTutti !== 'undefined')"); pg.evaluate(SPIA); pg.evaluate(GRANDE, 2); pg.evaluate("() => { void conCopiaPdf(true); }"); pg.evaluate(CODA, 5); ok(aspettata(pg, FINITA) and aspettata(pg, COPIATO) and pg.evaluate('() => __ins') == 1, 'V7 senza navigator.locks: lo stesso, una alla volta (%d insieme)' % pg.evaluate('() => __ins')); c.close()

    c, pg = app(); _, p2 = app(grandi=0, ctx=c, n=0); p2.wait_for_function("() => Stato.tutti('libro').some(l => l.id === 'lib-g1')"); pg.evaluate(CODA, 5); pg.wait_for_function("() => __r.includes('testo+')"); p2.evaluate('() => { void conCopiaPdf(true); }'); p2.wait_for_function("() => __r.includes('copia+')", timeout=9000); ok(pg.evaluate(FINITA) and pg.evaluate("() => __r.filter(x => x === 'testo-').length") == 5, 'V8 due schede: la copia di una aspetta la coda dell’altra'); c.close()

    c, pg = app(); pg.evaluate("() => { void Schermo.durante(new Promise(() => 0)); void conCopiaPdf(true); }"); pg.close(run_before_unload=False); _, pg = app(grandi=0, ctx=c, n=0); a = pg.evaluate("() => [pdfDaCopiare(), Schermo.occupato()]"); pg.evaluate("() => { void conCopiaPdf(true); }"); ok(a == [True, False] and aspettata(pg, COPIATO), 'V9 app chiusa con la copia in attesa: al giro dopo si fa (%s)' % a)
    c.close()

    # il Drive finto sta nel localStorage, uguale per le schede; un caricamento dura 700 ms: chi cerca la copia intanto non la trova ancora
    DISCO = """() => { window.__lunga = 700; const a = Drive.api, f = Drive.firma, su = () => JSON.parse(localStorage.finto || '{}'); Drive.api = async (p, o) => { if (/imcHash/.test((o && o.query && o.query.q) || '')) __d.copie = su(); return a(p, o); };
      Drive.firma = async (u, o) => { const r = await f(u, o); if (o && o.method === 'PUT') { const h = u.split('/').pop(), x = su(); x[h] = (x[h] || 0) + 1; localStorage.finto = JSON.stringify(x); } return r; }; }"""
    PREPARA = "() => { window.__f = 0; PreparaTutti.libro(Stato.prendi('lib-g1')).finally(() => { __f = 1; }); }"; SU = "() => JSON.parse(localStorage.finto || '{}')"
    c, pg = app(n=0); pg.evaluate(DISCO); pg.evaluate(PREPARA); pg.wait_for_function("() => __r.includes('copia+')"); pg.evaluate('() => conCopiaPdf(true)'); pg.wait_for_function('() => __f'); r = pg.evaluate(SU); ok(r == {'g1': 1} and pg.evaluate("() => Stato.prendi('lib-g1').pdf[0].drive") == 'copia-g1', 'V10 «Prepara», poi la sincronizzazione sullo stesso libro: un file solo su Drive (%s)' % r); c.close()
    c, pg = app(n=0); pg.evaluate(DISCO); _, p2 = app(grandi=0, ctx=c, n=0); p2.evaluate(DISCO); p2.wait_for_function("() => Stato.tutti('libro').some(l => l.id === 'lib-g1')")
    pg.evaluate(PREPARA); pg.wait_for_function("() => __r.includes('copia+')"); p2.evaluate('() => conCopiaPdf(true)'); pg.wait_for_function('() => __f'); r = pg.evaluate(SU); ok(r == {'g1': 1}, 'V10 due schede sullo stesso libro: un file solo su Drive (%s)' % r); c.close()

    c, pg = app(n=0, grandi=3); pg.evaluate(DISCO); pg.evaluate("async () => { const ps = [1, 2, 3].map(i => Stato.prendi('lib-g' + i).pdf[0]); await Stato.salva({ ...Stato.prendi('lib-g1'), pdf: ps }, true); for (const i of [2, 3]) await Stato.salva({ ...Stato.prendi('lib-g' + i), deleted: true }, true); }")
    pg.evaluate(PREPARA); pg.wait_for_function("() => __r.includes('copia+')"); pg.evaluate('() => conCopiaPdf(true)'); pg.wait_for_function('() => __f && !Schermo.occupato()'); r = [pg.evaluate(SU), pg.evaluate("() => Stato.prendi('lib-g1').pdf.map(p => [p.id, p.drive])"), pg.evaluate('() => __ins')]
    ok(r == [{'g1': 1, 'g2': 1, 'g3': 1}, [['locale-g%d' % i, 'copia-g%d' % i] for i in (1, 2, 3)], 1], 'V12 un libro con tre PDF: ognuno copiato una volta, uno alla volta, e nel libro restano tutti e tre (%s)' % r); c.close()

    # V13 (24/12, D): «+ Drive» è una promessa sui dati, vale solo se ogni PDF del libro ha la SUA copia
    c, pg = app(grandi=0, n=0); pg.evaluate("""async () => { Stato.salva({ id: 'mat-BIO', type: 'materia', updatedAt: 0, codice: 'BIO', nome: 'Biologia' }, true); await caricaBibliotecaUI(); const L = (nome, pdf) => Stato.salva({ id: 'lib-' + nome, type: 'libro', updatedAt: 0, nome, materia: 'BIO', fonte: 'auto', mappa: null, pdf }, true);
      let k = 0; const p = async (x = {}) => { const v = 'v' + ++k; await PdfCache.conserva('locale-' + v, new Uint8Array(10), v); return { nome: v + '.pdf', id: 'locale-' + v, versione: v, pagine: 5, ...x }; }, su = { drive: 'copia' }, d = { nome: 'd.pdf', id: 'drv9', pagine: 5 };
      for (const n of [0, 1, 2, 3]) L('Copie' + n, [await p(n > 0 ? su : {}), await p(n > 1 ? su : {}), await p(n > 2 ? su : {})]);
      L('Sostituito', [await p({ ...su, precedenti: [{ id: 'locale-vecchio', versione: 'vecchio' }] })]); L('Riparato', [await p({ ...su, precedenti: [{ id: 'locale-vecchio', versione: 'vecchio', nome: 'a.pdf' }] })]); L('Misto', [await p(), d]); L('MistoCopiato', [await p(su), d]); L('SoloDrive', [d]); await Stato.scritto(); }""")
    pg.evaluate("() => { document.querySelectorAll('.aiuto').forEach(x => x.remove()); vai('biblioteca'); }"); pg.locator('.bc-cart', has_text='Biologia').first.click(); pg.locator('.bib-riga').nth(8).wait_for()
    r = pg.evaluate("() => Object.fromEntries([...document.querySelectorAll('.bib-riga')].map(x => [/(Copie\\d|Sostituito|Riparato|MistoCopiato|Misto|SoloDrive)/.exec(x.textContent)[1], /Su .*Drive|Su questo dispositivo/.exec(x.textContent)[0]]))"); q, t = 'Su questo dispositivo', 'Su questo dispositivo + Drive'
    ok(r == {'Copie0': q, 'Copie1': q, 'Copie2': q, 'Copie3': t, 'Sostituito': q, 'Riparato': t, 'Misto': q, 'MistoCopiato': t, 'SoloDrive': 'Su Drive'}, 'V13 «+ Drive» solo se ogni PDF del libro ha la sua copia (%s)' % r); c.close()

    c = br.new_context(service_workers='block'); pg = c.new_page(); pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar'); pg.evaluate("() => caricaChunk('pdf-pezzi.js', () => typeof PdfPezzi !== 'undefined')")
    r = pg.evaluate("""async s => { const b = new Blob([Uint8Array.from(atob(s), x => x.charCodeAt(0))]), i = await TestoPdf.tutte(b, null, 'eol'), a = await PdfPezzi.testo(b, 'drv:v11@1'), c = await TestoPdf.daCache('drv:v11@1', 'eol');
      const rotto = { size: b.size, slice: () => ({ arrayBuffer: () => Promise.reject(new Error('illeggibile')) }) }, e = await Promise.race([PdfPezzi.testo(rotto, 'drv:v11@2').then(() => 'nessun errore', x => x.message), new Promise(k => setTimeout(k, 5000, 'attesa senza fine'))]); return [i, a, c, e]; }""", base64.b64encode(pdf()).decode())
    ok(len(r[0]) == 30 and 'Pagina 30' in r[0][29] and r[0] == r[1] == r[2], 'V11 testo a intervalli = testo intero, anche nella cache (%d pagine)' % len(r[1])); ok(r[3] == 'illeggibile', 'V11 un pezzo illeggibile è un errore (%s)' % r[3]); c.close(); br.close()
srv.shutdown()
print('\n%s' % ('%d ERRORI' % len(err) if err else 'TUTTO OK')); [print(' -', e) for e in err]
raise SystemExit(1 if err else 0)
