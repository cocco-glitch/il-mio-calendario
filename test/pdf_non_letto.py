"""27/12/2026 (R10): se la memoria dei PDF del dispositivo non si apre, «non lo so» valeva «non c'è». La versione sostituita di un PDF, mai copiata su Drive, era segnata come «sta su un altro dispositivo»:
non saliva più, e lo scollegamento a distanza la buttava senza dirlo. Ora si segna solo ciò che manca davvero, e un segno sbagliato di prima si toglie se il PDF è qui.
Drive finto, PDF inventati. Uso: python3 test/pdf_non_letto.py"""
import os
from playwright.sync_api import sync_playwright
from comune import servi
from drive_finto import Drive, a_mano, dispositivo, tutto_su
srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); err = []
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → ' + str(d)[:400]), flush=True)
    if not c: err.append(m)
# un libro col PDF di adesso su Drive e la versione di prima solo qui (`byte`) o su un altro dispositivo
METTI = """async byte => { await Privacy.conProteggi(); await Privacy.conAltrui(); const x = new Uint8Array(3000).fill(9), h = Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', x)), y => y.toString(16).padStart(2, '0')).join(''), id = 'locale-' + h;
  if (byte) await PdfCache.conserva(id, x, h); await Stato.salva({ id: 'l', type: 'libro', updatedAt: 0, nome: 'Libro', materia: 'Prova', pdf: [{ nome: 'nuovo.pdf', id: 'su-drive', versione: 'v', precedenti: [{ id, versione: h, nome: 'vecchio.pdf', quando: 1 }] }] });
  window.__apri = caches.open.bind(caches); window.__rotto = 0; caches.open = async n => { if (n !== 'imc-pdf' || !__rotto) return __apri(n); if (__rotto === 1) throw new DOMException('no', 'UnknownError'); return { match: async () => { throw new DOMException('no', 'UnknownError'); }, keys: async () => { throw new DOMException('no', 'UnknownError'); } }; }; return id; }"""
SEGNO = "id => localStorage.getItem('imc-pdf-provato:' + id)"
QUI = "async id => (await (await __apri('imc-pdf')).keys()).some(r => decodeURIComponent(r.url).includes(id))"
with sync_playwright() as p:
    b = p.chromium.launch()
    def nuova(byte):
        g = dispositivo(b, BASE, Drive()); g.evaluate("() => Drive.sincronizza(true)"); g.wait_for_function("() => Drive.stato.sync === 'ok'"); a_mano(g); tutto_su(g); return g, g.evaluate(METTI, byte)
    for modo, nome in ((1, 'non si apre'), (2, 'si apre ma non si legge')):
        g, id = nuova(True); g.evaluate("m => { __rotto = m; }", modo); tutto_su(g); r = g.evaluate("async () => { const n = await conCopiaPdf(); __rotto = 0; return n; }")
        ok(g.evaluate(SEGNO, id) is None and r == 1 and g.evaluate("() => pdfDaCopiare()"), 'la memoria dei PDF %s: la versione di prima resta da copiare' % nome, [r, g.evaluate(SEGNO, id)])
        d = g.evaluate("() => Altrui.scollega('', '')"); ok('1 PDF' in d and g.evaluate(QUI, id), '… e lo scollegamento si ferma: il PDF è ancora qui', d); g.context.close()
    g, id = nuova(True); g.evaluate("id => localStorage.setItem('imc-pdf-provato:' + id, '1')", id); tutto_su(g); d = g.evaluate("() => Altrui.scollega('', '')")
    ok('1 PDF' in d and g.evaluate(QUI, id) and g.evaluate("() => pdfDaCopiare()"), 'segnato per sbaglio da una versione di prima, ma il PDF è qui: non si cancella e torna da copiare', d); g.context.close()
    # chi non ha i byte non deve aspettarli per sempre, e un PDF senza più un libro non ferma lo scollegamento
    g, id = nuova(False); tutto_su(g); g.evaluate("() => conCopiaPdf()"); r = [g.evaluate(SEGNO, id), g.evaluate("() => pdfDaCopiare()")]; d = g.evaluate("() => Altrui.scollega('', '')")
    ok(r == ['1', False] and d == '', 'i byte sono su un altro dispositivo: si segna, e qui niente da salvare', [r, d]); g.context.close()
    g, id = nuova(True); g.evaluate("() => { Stato.elimina('l'); }"); tutto_su(g); d = g.evaluate("() => Altrui.scollega('', '')"); ok(d == '', 'libro eliminato: il suo PDF non ferma lo scollegamento, come prima', d); g.context.close()
    # la Biblioteca non chiede di riaggiungere un PDF che forse c'è
    g, id = nuova(True); r = g.evaluate("async id => { const k = id + '@' + id.slice(7), f = []; f.push(await PdfCache.presente(k)); __rotto = 1; f.push(await PdfCache.presente(k)); __rotto = 2; f.push(await PdfCache.presente(k)); __rotto = 0; f.push(await PdfCache.presente('locale-x@x')); return f.map(String); }", id)
    ok(r == ['true', 'undefined', 'undefined', 'false'], '«c’è», «non lo so» e «non c’è» sono tre risposte diverse', r); g.context.close()
    b.close()
srv.shutdown(); print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK'); raise SystemExit(1 if err else 0)
