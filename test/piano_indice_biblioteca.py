"""17/12 (segnalazione dell'utente): «Crea piano» chiedeva l'indice nella scheda anche quando il libro della materia ha già
l'indice mappato in Biblioteca. Ora l'indice mappato vale da solo (0 token, nessuna rete, 360 px):
A. nessun libro scelto, materia con UN libro mappato → il piano nasce dall'indice della Biblioteca, il libro risulta scelto;
B. libro scelto con il PDF dell'indice non leggibile (Drive scollegato) → si riprova con l'indice mappato, niente richiesta;
C. materia con DUE libri mappati e nessuno scelto → non se ne sceglie uno a caso: resta la richiesta dell'indice (com'era).
D (157 D4). Libro con la mappa delle pagine e un PDF che non contiene tutto il libro: le voci dell'indice fuori dal PDF
(capitoli di un altro volume, appendici oltre l'ultima pagina) non entrano nel piano; prima prendevano il numero stampato
come pagina del PDF e cadevano su un altro capitolo. IT (parte del libro che parte da p. 261) ed EN (appendice oltre la fine).
Esempi di più materie (Neurologia, Economia, Immunologia, Physics) per la regola dell'universalità."""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url, scegli_materia

srv, BASE = servi()
err = []
def ok(c, m, dato=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → %s' % (dato,)))
    if not c: err.append(m)

VOCI = lambda pre: [{'capitolo': '%d %s %d' % (i + 1, pre, i + 1), 'pagina': 1 + i * 10} for i in range(6)]
ESITO = "() => [...document.querySelectorAll('.foglio .tenue.piccolo, .foglio .pai-esito')].map(x => x.textContent).join(' | ')"   # 156: l'esito sta in .pai-esito

def prova(pg, materia, libro=None):
    pg.evaluate("() => { document.querySelectorAll('dialog, .visore, .foglio-sfondo').forEach(x => x.remove()); UI.studioPiano = null; PianiAI.apri(); }")
    pg.wait_for_selector('.pai-base .prof-riga')
    scegli_materia(pg, '.pai-base', materia)
    if libro: pg.locator('.pai-base select[aria-label="Libro della Biblioteca del piano"]').select_option(libro)
    pg.locator('.pai-base input[type=date]').fill(pg.evaluate('() => ymd(piuGiorni(new Date(), 29))'))   # esame tra 29 giorni: con la data fissa (20/01/2027) dal 12/01 le ore non bastavano più
    pg.locator('details.pai-avanzate > summary').click(); pg.locator('details.pai-indice > summary').click()
    ai = pg.locator('details.pai-avanzate label:has-text("Mappa gli argomenti") input[type=checkbox]')
    if ai.count() and ai.is_enabled() and ai.is_checked(): ai.uncheck()
    pg.locator('.foglio-testa button.forte', has_text='Crea').last.click()
    pg.wait_for_function("() => (!document.querySelector('.pai-base') && UI.studioPiano) || !!document.querySelector('.foglio .pai-scala') || /mi serve l’indice|Piano non creato/.test((document.querySelector('.foglio .pai-esito') || {}).textContent || '')", timeout=20000)
    pid = pg.evaluate("() => !document.querySelector('.pai-base') ? UI.studioPiano : null")
    titoli = pg.evaluate("id => { const p = Studio.pkPiani().find(x => x.id === id); return p ? (p.unita || []).map(u => u.titolo) : []; }", pid) if pid else []
    return pid, titoli, ('' if pid else pg.evaluate(ESITO))

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    pg.evaluate("""([a, b, c, d]) => { localStorage.setItem('imc-profilo-bio', JSON.stringify({ cronotipo: 'intermedio', oreSonnoMedie: '7-9', bloccoMin: 45 }));
      for (const [k, n] of [['NEU', 'Neurologia'], ['ECO', 'Economia'], ['STO', 'Storia']]) Stato.salva({ id: 'mat-' + k, type: 'materia', updatedAt: 0, codice: k, nome: n, colore: '#4a7' }, true);
      const lib = (id, nome, mat, indice, pdf) => Stato.salva({ id, type: 'libro', updatedAt: 0, nome, materia: mat, fonte: 'auto', mappa: null, indice, pdf: pdf || [], ...(pdf ? { indicePdf: pdf[0].id } : {}) }, true);
      lib('lb-neu', 'Neuroanatomia clinica', 'NEU', a);
      lib('lb-eco', 'Microeconomics', 'ECO', b, [{ nome: 'Micro.pdf', id: 'drive-non-leggibile-eco', versione: 'v1', pagine: 300 }]);
      lib('lb-sto1', 'Storia moderna', 'STO', c); lib('lb-sto2', 'Storia contemporanea', 'STO', d);
      // 157 D4: libri con la mappa delle pagine e PDF parziale
      for (const [k, n] of [['IMM', 'Immunologia'], ['FIS', 'Physics']]) Stato.salva({ id: 'mat-' + k, type: 'materia', updatedAt: 0, codice: k, nome: n, colore: '#47a' }, true);
      const parte = (id, nome, mat, indice, pdfId, pagine, tratti) => Stato.salva({ id, type: 'libro', updatedAt: 0, nome, materia: mat, fonte: 'auto', indice, indicePdf: pdfId,
        mappa: { fonte: 'auto-stampati', tratti, affidabilita: 'stimata' }, pdf: [{ nome: nome + '.pdf', id: pdfId, versione: 'v1', pagine }] }, true);
      parte('lb-imm', 'Patologia generale, vol. 2', 'IMM', [['1 Generalia patologica', 1], ['2 Eziologia generale', 21], ['9.1 Generalia sul complemento', 263], ['9.2 Attivazione del complemento', 265],
        ['10.1 Biologia della fagocitosi', 283], ['17.1 Shock circolatorio', 600]].map(([capitolo, pagina]) => ({ capitolo, pagina })), 'locale-pdf-immunologia-parte-seconda', 40, [{ pdfDa: 1, pdfA: 40, stampDa: 261 }]);
      parte('lb-fis', 'University Physics', 'FIS', [['1.1 Kinematics', 1], ['1.2 Forces', 20], ['2.1 Energy', 40], ['2.2 Momentum', 47], ['3.1 Rotation', 70], ['3.2 Gravitation', 85]]
        .map(([capitolo, pagina]) => ({ capitolo, pagina })), 'pdf-fis', 60, [{ pdfDa: 13, pdfA: 60, stampDa: 1 }]); }""",
      [VOCI('Midollo spinale'), VOCI('Demand and supply'), VOCI('Riforma'), VOCI('Guerra')])

    pid, tit, es = prova(pg, 'Neurologia')
    ok(pid and any('Midollo spinale' in t for t in tit), 'A: nessun libro scelto → piano dall’indice mappato in Biblioteca (%d unità)' % len(tit), es or tit[:3])

    pid, tit, es = prova(pg, 'Economia', 'lb-eco')
    ok(pid and any('Demand and supply' in t for t in tit), 'B: PDF dell’indice non leggibile → si usa l’indice mappato (%d unità)' % len(tit), es or tit[:3])

    pid, tit, es = prova(pg, 'Storia')
    ok(not pid and 'mi serve l’indice' in es, 'C: due libri mappati e nessuno scelto → nessuna scelta a caso, resta la richiesta', pid or es)

    pid, tit, es = prova(pg, 'Immunologia', 'lb-imm')
    ok(pid and sorted(tit) == ['Attivazione del complemento', 'Biologia della fagocitosi', 'Generalia sul complemento'],
       'D (IT): PDF che parte da p. 261 → solo i capitoli nel PDF, niente «Generalia patologica» né «Shock» (%d unità)' % len(tit), es or tit)
    pid, tit, es = prova(pg, 'Physics', 'lb-fis')
    ok(pid and 'Rotation' not in tit and 'Gravitation' not in tit and 'Momentum' in tit,
       'D (EN, id corto → indice mappato del ripiego): voci oltre l’ultima pagina del PDF restano fuori (%d unità)' % len(tit), es or tit)

    ok(not pagina_err, 'nessun errore in pagina', pagina_err[:2])
    b.close()

srv.shutdown()
if err:
    print('\nFALLITI %d' % len(err)); sys.exit(1)
print('\nTUTTO OK')
