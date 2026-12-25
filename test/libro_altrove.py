"""28/12/2026 (voci 2 e 5): un libro cambiato o eliminato su un altro dispositivo mentre qui se ne legge il PDF.
La lettura dell'indice e della mappa dura secondi: chi salvava il libro preso prima perdeva il nome nuovo e rimetteva un libro eliminato.
Due dispositivi e un Drive finto; la modifica dell'altro arriva mentre il PDF si sta leggendo (il file si apre solo quando lo dice il test).
Libri di due materie, in italiano e in inglese."""
import os, sys
from playwright.sync_api import sync_playwright
from comune import servi, pdf_testo
from drive_finto import Drive, dispositivo, sync, tutto_su, a_mano, crea, cambia, vede

srv, BASE = servi(os.environ.get('IMC_TEST_DIST', os.path.abspath('dist')))
err = []
def ok(c, m, x=''):
    print('  ok  ' + m if c else '  FAIL %s %s' % (m, x), flush=True)
    if not c: err.append(m)

# le prime due pagine sono i e ii, poi si comincia da 1: così la mappa delle pagine si misura
def pdf(pagine): return list(pdf_testo(pagine, etichette='0 << /S /r >> 2 << /S /D >>'))

CASI = [
    ('it', 'Biologia', 'Biologia di prova', ['Indice', 'Capitolo 1 Le cellule ..... 1', '1.1 La membrana plasmatica ..... 1', '1.2 Il nucleo ..... 2', 'Capitolo 2 Il DNA ..... 3', '2.1 Replicazione del DNA ..... 3', '2.2 Trascrizione ..... 4']),
    ('en', 'History', 'World history', ['Contents', 'Chapter 1 Ancient empires ..... 1', '1.1 The river valleys ..... 1', '1.2 Trade and writing ..... 2', 'Chapter 2 The middle ages ..... 3', '2.1 Feudal society ..... 3', '2.2 Towns and guilds ..... 4']),
]
# La lettura numero `__quale` del file aspetta il «via» del test: come con un PDF grande o una rete lenta
FERMA = """async byte => { await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined'); await PdfCache.conserva('locale-p1', new Uint8Array(byte), 'v1');
  const v = PdfCache.prendi; let n = 0; window.__letto = 0; window.__via = 0; window.__quale = 1;
  PdfCache.prendi = async (...a) => { if (++n === window.__quale) window.__letto = 1; while (n >= window.__quale && !window.__via) await new Promise(k => setTimeout(k, 10)); return v(...a); };
  document.querySelectorAll('.aiuto').forEach(x => x.remove()); }"""
AVVISI = "() => [...document.querySelectorAll('#avvisi .avviso')].map(a => a.innerText)"

with sync_playwright() as p:
    b = p.chromium.launch(args=['--no-sandbox'])
    for L, mat, nome, righe in CASI:
        byte = pdf([[nome], righe, ['Testo uno'], ['Testo due'], ['Testo tre'], ['Testo quattro']])
        def coppia(byte=byte, **x):
            """A legge il PDF; B è l'altro dispositivo. Tutti e due hanno il libro."""
            d = Drive(); A = dispositivo(b, BASE, d); B = dispositivo(b, BASE, d)
            crea(A, 'l1', '', 'libro', nome=nome, materia=mat, fonte='auto', mappa=None, pdf=[{'nome': nome + '.pdf', 'id': 'locale-p1', 'versione': 'v1', 'pagine': 6}], **x)
            tutto_su(A); tutto_su(B); sync(A); a_mano(A); a_mano(B); A.evaluate(FERMA, byte); return d, A, B
        def leggi(A, B, gesto, altrove):
            """`gesto` parte su A e si ferma sul file; intanto B fa `altrove` e la modifica arriva su A; poi la lettura riprende."""
            A.evaluate("g => { window.__fine = 0; (0, eval)('(' + g + ')')().catch(e => { window.__ko = String(e); }).finally(() => { window.__fine = 1; }); }", gesto)
            A.wait_for_function('() => window.__letto > 0', timeout=20000)
            if altrove: altrove(B); sync(B); sync(A)
            A.evaluate('() => { window.__via = 1; }'); A.wait_for_function('() => window.__fine', timeout=60000)
        def fine(A, B): sync(A); sync(B); sync(A); return [vede(A, 'l1', 'nome'), vede(B, 'l1', 'nome')]
        voci = "() => (Stato.rec.get('l1').indice || []).length"
        ESTRAI = "async () => { await Biblioteca.estraiIndice(Stato.prendi('l1')); }"
        LETTORE = "async () => { const { blob } = await Biblioteca.file('locale-p1'); await TestoPdf.con(blob, d => Biblioteca.misuraLettore(window.__l, window.__l.pdf[0], d, () => false)); }"

        d, A, B = coppia(); leggi(A, B, ESTRAI, None)
        ok(fine(A, B) == [nome, nome] and A.evaluate(voci) >= 4, L + ', senza intoppi: indice letto e salvato', [A.evaluate(voci), A.evaluate('() => window.__ko')])
        n = A.evaluate(voci)

        # indice preso dai segnalibri del PDF: il file si legge una seconda volta, a libro già in mano
        segn = list(pdf_testo([['Pagina %d' % i, 'prova %d' % i] for i in range(1, 13)], schema=[(righe[2].split(' .')[0], 1, []), (righe[3].split(' .')[0], 4, []), (righe[5].split(' .')[0], 8, [])]))
        for che, fai, atteso in (('nome cambiato', lambda B: cambia(B, 'l1', nome='Nome nuovo'), 'Nome nuovo'), ('libro eliminato', lambda B: B.evaluate("async () => { await Stato.elimina('l1'); }"), '(eliminato)')):
            d, A, B = coppia(segn); A.evaluate('() => { window.__quale = 2; }'); leggi(A, B, ESTRAI, fai)
            r = fine(A, B); k = B.evaluate("() => { const l = Stato.prendi('l1'); return l ? (l.indice || []).length : 3; }"); ok(r == [atteso] * 2 and k == 3, L + ', segnalibri, %s altrove: resta così' % che, [r, k])

        d, A, B = coppia(); leggi(A, B, ESTRAI, lambda B: cambia(B, 'l1', nome='Nome nuovo'))
        r = fine(A, B); ok(r == ['Nome nuovo'] * 2 and B.evaluate(voci) == n, L + ', nome cambiato altrove durante la lettura: resta il nome nuovo, con l’indice', [r, B.evaluate(voci)])

        d, A, B = coppia(); leggi(A, B, ESTRAI, lambda B: B.evaluate("async () => { await Stato.elimina('l1'); }"))
        r = fine(A, B); ok(r == ['(eliminato)'] * 2, L + ', libro eliminato altrove durante la lettura: non ricompare', r)

        d, A, B = coppia(); leggi(A, B, ESTRAI, lambda B: cambia(B, 'l1', indice=[{'capitolo': '1.1 Corretto a mano', 'pagina': 9}]))
        r = fine(A, B); x = B.evaluate("() => Stato.prendi('l1').indice.map(v => v.capitolo)"); ok(x == ['1.1 Corretto a mano'], L + ', indice corretto altrove durante la lettura: resta quello corretto', x)

        # dal pulsante vero: il messaggio dice com'è andata, mai «Indice estratto» se non lo è
        for che, fai, frase in (('eliminato', lambda B: B.evaluate("async () => { await Stato.elimina('l1'); }"), 'Questo libro non c’è più: è stato eliminato da un altro dispositivo.'),
                                ('con l’indice cambiato', lambda B: cambia(B, 'l1', indice=[{'capitolo': '1.1 Corretto a mano', 'pagina': 9}]), 'L’indice è cambiato intanto: resta com’è.')):
            d, A, B = coppia(); A.set_viewport_size({'width': 360, 'height': 800})
            A.evaluate("""async () => { vai('biblioteca'); await caricaBibliotecaUI(); await caricaChunk('cartelle-viste.js', () => typeof CartelleViste !== 'undefined'); await caricaChunk('biblioteca-pagina.js', () => typeof BibliotecaPagina !== 'undefined');
              Object.assign(BibliotecaPagina.stato, { libro: 'l1', tab: 'indice' }); disegna(); }""")
            A.locator('.bib-estrai').click(); A.wait_for_function('() => window.__letto > 0', timeout=20000)
            fai(B); sync(B); sync(A); A.evaluate('() => { window.__via = 1; }')
            try: A.wait_for_function("f => [...document.querySelectorAll('#avvisi .avviso')].some(a => a.innerText.includes(f))", arg=frase, timeout=15000); detto = True
            except Exception: detto = False
            ok(detto and 'Indice estratto' not in A.locator('#vista, main').first.inner_text(), L + ', dal pulsante, libro ' + che + ': lo dice', A.evaluate(AVVISI))
            ok(not A.errori, L + ', nessun errore JavaScript', A.errori)

        # il lettore misura le pagine in sottofondo, col libro preso all'apertura
        for che, fai, atteso in (('nome cambiato', lambda B: cambia(B, 'l1', nome='Nome nuovo'), 'Nome nuovo'), ('libro eliminato', lambda B: B.evaluate("async () => { await Stato.elimina('l1'); }"), '(eliminato)')):
            d, A, B = coppia(); A.evaluate("() => { window.__l = Stato.prendi('l1'); }"); leggi(A, B, LETTORE, fai)
            r = fine(A, B); m = B.evaluate("() => { const l = Stato.prendi('l1'); return !l || !!l.mappa?.tratti.length; }"); ok(r == [atteso] * 2 and m, L + ', lettore, %s altrove durante la misura' % che, r)
    b.close()
print('\nTUTTO OK' if not err else '\n%d FALLITI' % len(err)); sys.exit(1 if err else 0)
