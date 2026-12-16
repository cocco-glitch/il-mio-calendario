"""16/12/2026 (intervento 18 della voce 126, approvato dall'utente): la schermata non si ferma a metà frase. Banco L6: 2 dei 3 paragrafi
infedeli dicevano «il testo si interrompe qui» mentre il seguito stava nella pagina dopo, fuori dal prompt della schermata.
Regola sulla struttura di un libro qualsiasi: l'ultima pagina della schermata finisce senza punteggiatura finale e la pagina dopo è nella
lezione → nel prompt l'inizio di quella, fino alla prima frase chiusa (etichettato [p. N, solo l'inizio…]); la prima pagina comincia
con la minuscola e la pagina prima è nella lezione → la fine di quella. Pagine che finiscono e cominciano con una frase intera: niente.
Chromium su dist-artefatto/, `sample` finto, nessuna AI vera. Due materie e due lingue (anatomia IT, economia EN)."""
import os, subprocess
from playwright.sync_api import sync_playwright
from comune import servi, MASCOTTE_SPENTA

RAD = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True)
srv, base = servi(os.path.join(RAD, 'dist-artefatto'))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

ANAT = ['Il plesso brachiale nasce dalle radici ventrali dei nervi spinali da C5 a T1. Le radici si uniscono in tre tronchi: superiore, medio e',
        'inferiore, che passano sopra la prima costa. Ogni tronco si divide poi in una divisione anteriore e una posteriore. ' + 'Le divisioni formano i fasci attorno all\'arteria ascellare. ' * 30,
        'Il nervo mediano nasce dai fasci laterale e mediale. Innerva i flessori dell\'avambraccio.']
ECON = ['Exchange rates are set in the foreign exchange market. The demanders of a currency include exporters, tourists and',
        'foreign investors who buy assets abroad. Suppliers of a currency are the same groups seen from the other side of the trade. ' + 'Hedging reduces the risk of a currency loss. ' * 30]
SAMPLE = """window.__p = []; window.claude = { use: async c => c !== 'sample' ? null : async (turni, o) => {
  const p = turni.map(t => t.content).join('\\n');
  if (p.includes('domande di verifica')) return { text: JSON.stringify({ domande: [] }), modelTierApplied: o.modelTier, modelApplied: null };
  if (p.includes('Dividi queste pagine')) return { text: p.includes('plesso') ? JSON.stringify({ concetti: [{ titolo: 'Radici e tronchi', pagine: ['41'] }, { titolo: 'Divisioni', pagine: ['42'] }, { titolo: 'Nervo mediano', pagine: ['43'] }] })
    : JSON.stringify({ concetti: [{ titolo: 'Demand for currency', pagine: ['7'] }, { titolo: 'Hedging', pagine: ['8'] }] }), modelTierApplied: o.modelTier, modelApplied: null };
  window.__p.push(p); return { text: 'Spiegazione [p. 41].', modelTierApplied: o.modelTier, modelApplied: null }; } };"""

with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', service_workers='block')
    ctx.add_init_script(SAMPLE); ctx.add_init_script(MASCOTTE_SPENTA)
    pg = ctx.new_page(); perr = []; pg.on('pageerror', lambda e: perr.append(str(e)))
    pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
    pg.evaluate("""([a, e]) => Promise.all([
      Stato.salva({ id: 'lc-anat', type: 'libro', updatedAt: 0, nome: 'Anatomia', materia: 'Anatomia', fonte: 'mano', mappa: { fonte: 'mano', affidabilita: 'esatta', tratti: [{ pdfDa: 1, pdfA: 3, stampDa: 41 }] },
        pdf: [{ nome: 'a.pdf', id: 'locale-lcanat', versione: 'v1', pagine: 3 }] }), TestoPdf.inCache('bib:locale-lcanat', 'eol', a),
      Stato.salva({ id: 'lc-econ', type: 'libro', updatedAt: 0, nome: 'Economics', materia: 'Economics', fonte: 'mano', mappa: { fonte: 'mano', affidabilita: 'esatta', tratti: [{ pdfDa: 1, pdfA: 2, stampDa: 7 }] },
        pdf: [{ nome: 'e.pdf', id: 'locale-lcecon', versione: 'v1', pagine: 2 }] }), TestoPdf.inCache('bib:locale-lcecon', 'eol', e),
      caricaChunk('lezione.js', () => typeof Lezione !== 'undefined')])""", [ANAT, ECON])

    def prompt_di(libro, pagine, n):
        pg.evaluate("([l, p]) => { window.__p.length = 0; Lezione.apri(l, p); }", [libro, pagine])
        pg.wait_for_function("n => window.__p.length >= n", arg=n, timeout=8000)
        out = pg.evaluate("() => window.__p.slice()")
        pg.evaluate("() => document.querySelectorAll('.visore').forEach(v => v.remove())")
        return out

    a = prompt_di('lc-anat', [1, 2, 3], 2)   # schermata 1 e precarico della 2
    p1 = next((x for x in a if '«Radici e tronchi»' in x), ''); p2 = next((x for x in a if '«Divisioni»' in x), '')
    ok('[p. 42, solo l\'inizio' in p1 and 'inferiore, che passano sopra la prima costa.' in p1, 'IT: la p. 41 finisce a metà frase → l\'inizio della p. 42 fino alla frase chiusa')
    ok('Ogni tronco si divide' not in p1, 'IT: dalla pagina dopo solo la prima frase chiusa, non la pagina intera')
    ok('[p. 41, solo la fine' in p2 and 'superiore, medio e' in p2, 'IT: la p. 42 comincia con la minuscola → la fine della p. 41')
    ok('[p. 43, solo l\'inizio' not in p2, 'IT: la p. 42 finisce con una frase intera → niente pagina dopo')
    e = prompt_di('lc-econ', [1, 2], 2)
    q1 = next((x for x in e if '«Demand for currency»' in x), '')
    ok('[p. 8, solo l\'inizio' in q1 and 'foreign investors who buy assets abroad.' in q1, 'EN: la p. 7 finisce a metà frase → l\'inizio della p. 8')
    ok('Suppliers of a currency' not in q1, 'EN: solo la prima frase chiusa della pagina dopo')
    q2 = next((x for x in e if '«Hedging»' in x), '')
    ok('[p. 7, solo la fine' in q2 and 'exporters, tourists and' in q2, 'EN: la p. 8 comincia con la minuscola → la fine della p. 7')
    ok(not perr, 'nessun errore di pagina (%s)' % perr[:2])
    b.close()

print('LEZIONE CONTORNO: %d controlli falliti' % len(err) if err else 'TUTTO OK lezione contorno')
raise SystemExit(1 if err else 0)
