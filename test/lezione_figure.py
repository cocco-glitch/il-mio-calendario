"""16/12/2026 (voce 124 dell'handoff; scheda docs/scouting/2026-12-15-lezione-con-wind.md, blocco L5 approvato):
«A lezione con Wind», figure del libro (+ interventi 14 e 15: domande e Wind nel lettore vedono la figura). Chromium 360 px su dist-artefatto/, `sample` finto del visore, nessuna AI vera, nessuna spesa.
- pagina con figura o tabella = una riga che comincia con la didascalia (Figura 2.1, Fig. 3:, FIGURE 1-2, Tabella 1 –, Table 3.1.):
  regola sulla struttura del libro, in italiano e in inglese; i rimandi nel testo («Figure 3 shows…») e «Table of contents» non contano;
- con il PDF sul dispositivo: la pagina diventa un'immagine (lo stesso disegno degli appunti da PDF) che va a Claude in `images`
  solo per la schermata che la contiene (al massimo 2), e il prompt dice quali pagine sono;
- nella schermata: solo lettere (N49, 24/12); dal nome o da «Altre figure» si apre il riquadro con la didascalia e la pagina stampata; un tocco lo apre grande (153), «Apri nel libro» porta lì;
- senza PDF (artefatto, PDF oltre 10 MB, o mai scaricato): nessun download, nessuna immagine, il prompt dice che la figura non si vede
  e il nome della tabella apre il libro;
- 360 px: niente scorrimento orizzontale.
Due materie e due lingue (anatomia in italiano, statistica in inglese), più esempi di altre materie per la regola."""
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

def pdf(pagine):
    """PDF minimo: righe in Helvetica 14; una pagina con figura ha anche un rettangolo grigio (il disegno)."""
    n = len(pagine); kids = ' '.join('%d 0 R' % (3 + 2 * i) for i in range(n))
    ogg = ['<< /Type /Catalog /Pages 2 0 R >>', '<< /Type /Pages /Kids [%s] /Count %d >>' % (kids, n)]
    for i, righe in enumerate(pagine):
        flusso = ' '.join('BT /F1 14 Tf 72 %d Td (%s) Tj ET' % (720 - 20 * k, r) for k, r in enumerate(righe))
        if any(r.startswith(('Figura', 'Table')) for r in righe): flusso += ' 0.5 g 72 200 300 200 re f'
        ogg += ['<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 %d 0 R >> >> /Contents %d 0 R >>' % (3 + 2 * n, 4 + 2 * i),
                '<< /Length %d >>\nstream\n%s\nendstream' % (len(flusso), flusso)]
    ogg.append('<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>')
    d = bytearray(b'%PDF-1.4\n'); off = []
    for i, o in enumerate(ogg, 1): off.append(len(d)); d.extend(('%d 0 obj\n%s\nendobj\n' % (i, o)).encode('latin-1'))
    x = len(d); d.extend(('xref\n0 %d\n0000000000 65535 f \n' % (len(ogg) + 1)).encode())
    for o in off: d.extend(('%010d 00000 n \n' % o).encode())
    d.extend(('trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n' % (len(ogg) + 1, x)).encode())
    return list(d)

ANAT = [['Il plesso brachiale nasce dalle radici ventrali da C5 a T1.', 'Le radici formano tre tronchi.'],
        ['I tronchi si dividono in divisioni e fasci attorno all\'arteria ascellare.', 'Figura 2.1 Il plesso brachiale e i suoi fasci'],
        ['Il nervo mediano nasce dai fasci laterale e mediale.', 'Innerva i flessori dell\'avambraccio.']]
STAT = [['The standard error is the standard deviation of the sampling distribution.', 'Figure 3 shows how it shrinks.'],
        ['The central limit theorem gives a normal sampling distribution.', 'Table 3.1. Standard errors by sample size']]
testi = lambda p: ['\n'.join(r) for r in p]

SAMPLE = """window.__chiamate = []; window.claude = { use: async c => c !== 'sample' ? null : async (turni, o) => {
  const p = turni.map(t => t.content).join('\\n');
  const img = (o.images || []).map(b => [b.type, b.size]);
  if (p.includes('domande di verifica')) { (window.__dom = window.__dom || []).push({ p, img }); return { text: JSON.stringify({ domande: p.includes('The standard error shrinks') ? ['Che cosa succede allo standard error?', 'Quando n cresce, che ne è della media?'].map(q => ({ q, opts: ['cala', 'cresce', 'resta'], giusta: 'cala', spieg: 'Cala [p. 1].', prova: 'The standard error shrinks with n' })) : [], perche: { q: 'Perché?', attesa: 'Perché sì [p. 1].' } }), modelTierApplied: o.modelTier }; }   // due buone dove si contano le richieste: con meno l'app ne chiede altre (N79)
  if (p.includes('RICHIESTA:')) { (window.__wind = window.__wind || []).push({ p, img }); return { text: JSON.stringify({ risposta: 'La figura mostra i fasci.', azioni: [] }), modelTierApplied: o.modelTier }; }
  window.__chiamate.push({ p, img });
  const t = p.includes('«fasci e figura»') ? 'I tronchi diventano fasci [p. 42].\\n\\nLa figura mostra i fasci attorno all\\'arteria [p. 42].'
    : p.includes('«nervo mediano»') ? 'Il nervo mediano nasce dai fasci [p. 43].'
    : p.includes('«radici»') ? 'Le radici vanno da C5 a T1 [p. 41].' : 'The standard error shrinks with n [p. 1].\\n\\nSee the table [p. 2].';
  return { text: t, modelTierApplied: o.modelTier, modelApplied: null }; } };"""

with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    ctx.add_init_script(SAMPLE); ctx.add_init_script(MASCOTTE_SPENTA)
    pg = ctx.new_page(); perr = []; pg.on('pageerror', lambda e: perr.append(str(e)))
    pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
    pg.evaluate("""async ([a, s, pa]) => { await caricaFontiStudio(); await PdfCache.conserva('locale-lzfa', new Uint8Array(pa), 'v1');
      await Promise.all([
      Stato.salva({ id: 'lzf-anat', type: 'libro', updatedAt: 0, nome: 'Anatomia con figure', materia: 'Anatomia', fonte: 'auto',
        mappa: { fonte: 'mano', affidabilita: 'esatta', tratti: [{ pdfDa: 1, pdfA: 3, stampDa: 41 }] }, pdf: [{ nome: 'anat.pdf', id: 'locale-lzfa', versione: 'v1', pagine: 3 }] }),
      Stato.salva({ id: 'lzf-stat', type: 'libro', updatedAt: 0, nome: 'Statistics tables', materia: 'Statistics', fonte: 'auto', mappa: null,
        pdf: [{ nome: 'stat.pdf', id: 'locale-lzfs', versione: 'v1', pagine: 2 }] }),
      TestoPdf.inCache('bib:locale-lzfa', 'eol', a), TestoPdf.inCache('bib:locale-lzfs', 'eol', s)]); }""", [testi(ANAT), testi(STAT), pdf(ANAT)])
    pg.evaluate("() => Promise.all([caricaChunk('lezione.js', () => typeof Lezione !== 'undefined'), caricaChunk('lettore.js', () => typeof Lettore !== 'undefined')])")

    # 1. la regola della didascalia, su più materie e due lingue
    casi = {'Figura 2.1 Il plesso brachiale e i suoi fasci': True, 'Fig. 3: The cardiac cycle': True, 'FIGURE 1-2 The normal curve': True,
            'Tabella 1 – Dinastie dei Tudor': True, 'Table 3.1. Standard errors by sample size': True, 'Figure A.4 Titration curve of acetic acid': True,
            'Tab. 12 Costanti di equilibrio': True, 'Figura 7.3': True,
            'Figure 3 shows how it shrinks.': False, 'Table of contents': False, 'La figura 2 mostra il plesso.': False,
            'Il valore in tabella è 3.': False, 'Figurative language in poetry': False, 'Tabelline e calcolo mentale': False}
    r = pg.evaluate("c => Object.keys(c).map(x => [x, !!Locale.didascalia(x)])", casi)
    sbagli = [x for x, v in r if v != casi[x]]
    ok(not sbagli, 'didascalie riconosciute in italiano e inglese, rimandi e titoli ignorati (errori: %s)' % sbagli)
    # 20 (voce 128): i crediti dell'immagine non fanno parte della didascalia (forma della didascalia, IT+EN, più materie)
    cred = {'FIGURE 1.19 Brain vasculature Image credit: Torso has labels added, original by Laboratoires Servier': 'FIGURE 1.19 Brain vasculature',
            'Figure 18.1 Domestic Tires (Credit: "Tires" by Jayme del Rosario/Flickr Creative Commons, CC BY 2.0)': 'Figure 18.1 Domestic Tires',
            'Figura 3.2 Il ciclo di Krebs (fonte: Wikimedia Commons)': 'Figura 3.2 Il ciclo di Krebs',
            'Tabella 4 Popolazione per regione. Fonte: ISTAT, 2021': 'Tabella 4 Popolazione per regione.',
            'Figure 7.4 The Parthenon. Photo: Steve Swayne, CC BY 2.0': 'Figure 7.4 The Parthenon.',
            'Figura 5.1 Fonte di energia e catena alimentare': 'Figura 5.1 Fonte di energia e catena alimentare',
            'Table 2.3 Source and sink of carbon': 'Table 2.3 Source and sink of carbon'}
    r = pg.evaluate("c => Object.keys(c).map(x => [x, Locale.didascalia(x)])", cred)
    sbagli = [(x, v) for x, v in r if v != cred[x]]
    ok(not sbagli, '20: crediti tolti dalla didascalia, «Fonte di…»/«Source and…» nel titolo restano (errori: %s)' % sbagli)
    ok(pg.evaluate("() => Locale.didascalia('Testo della pagina.\\n  Figura 2.1 Il plesso brachiale e i suoi fasci  \\nAltro.')") == 'Figura 2.1 Il plesso brachiale e i suoi fasci',
       'didascalia: la riga intera, ripulita, presa dal testo della pagina')

    # 2. con il PDF sul dispositivo: immagine della pagina a Claude e nella schermata
    pg.evaluate("() => { Lezione.apri('lzf-anat', [1, 2, 3], { titolo: 'Plesso', concetti: ['radici', 'fasci e figura', 'nervo mediano'] }); }")
    pg.wait_for_function("() => window.__chiamate.length >= 1", timeout=8000)
    pg.wait_for_selector('.lz-testo .linguetta')
    c0 = pg.evaluate("window.__chiamate.find(c => c.p.includes('«radici»'))")
    ok(c0 and not c0['img'] and 'immagini allegate' not in c0['p'] and 'non vedi' not in c0['p'], 'schermata senza figura: nessuna immagine, prompt invariato')
    ok(pg.locator('.lz-rim, .lz-altre').count() == 0, 'schermata senza figura: nessun nome toccabile, nessuna riga in fondo')
    pg.locator('.lz-nav button', has_text='Avanti').click()
    pg.wait_for_function("() => window.__chiamate.some(c => c.p.includes('«fasci e figura»'))", timeout=8000)
    c1 = pg.evaluate("window.__chiamate.find(c => c.p.includes('«fasci e figura»'))")
    ok(c1['img'] and len(c1['img']) == 1 and c1['img'][0][0] == 'image/jpeg' and c1['img'][0][1] > 2000, 'schermata con figura: la pagina va a Claude come immagine JPEG (%s)' % c1['img'])
    ok('immagini allegate' in c1['p'] and '[p. 42]' in c1['p'].split('immagini allegate')[1][:200], 'prompt: dice che l\'immagine è la pagina 42 (stampata) e come usarla')
    pg.wait_for_function("() => (window.__dom || []).some(c => c.p.includes('«fasci e figura»'))", timeout=8000)
    d1 = pg.evaluate("window.__dom.find(c => c.p.includes('«fasci e figura»'))"); d0 = pg.evaluate("window.__dom.find(c => c.p.includes('«radici»'))")
    ok(len(d1['img']) == 1 and d1['img'][0][0] == 'image/jpeg' and 'immagini allegate' in d1['p'], 'intervento 14: le domande della schermata con figura vedono la pagina (%s)' % d1['img'])
    ok(d0 and not d0['img'] and 'immagini allegate' not in d0['p'], 'intervento 14: le domande della schermata senza figura restano solo testo')
    pg.wait_for_selector('.lz-altre .lz-rim', timeout=8000); prima = pg.evaluate("() => [document.querySelector('.lz-altre').textContent, document.querySelectorAll('.lz-altre').length, document.querySelectorAll('.lz img').length, document.querySelector('.lz-altre .lz-rim').ariaLabel, document.querySelector('.lz-altre .lz-rim').tagName]")
    ok(prima == ['Altre figure: Figura 2.1', 1, 0, 'Figura 2.1, apri la figura', 'BUTTON'], 'il testo non la nomina: una riga in fondo con un tasto, nessuna immagine nella pagina (%s)' % prima)
    pg.evaluate("() => { document.querySelector('.lz-altre .lz-rim').click(); }"); pg.wait_for_selector('.lz-apre img', timeout=8000)
    fig = pg.evaluate("""() => { const b = document.querySelector('.lz-apre'), i = b.querySelector('img'), t = i.closest('button');
      return { n: document.querySelectorAll('.lz-apre').length, testo: b.textContent, aria: t?.getAttribute('aria-label'), w: i.naturalWidth, h: i.naturalHeight, src: i.src.slice(0, 23), alt: i.getAttribute('alt'), tag: t?.tagName } }""")
    ok(fig['n'] == 1 and fig['tag'] == 'BUTTON', 'un riquadro, e la figura è un tasto (%s)' % fig)
    ok('Figura 2.1 Il plesso brachiale' in fig['testo'] and 'p. 42' in fig['testo'], 'riquadro: didascalia e pagina stampata (%r)' % fig['testo'])
    ok(fig['w'] >= 900 and fig['src'] == 'data:image/jpeg;base64,', 'riquadro: la figura disegnata (%s px)' % fig['w'])
    ok(fig['h'] < fig['w'] * 1.2, '19 (voce 128): ritaglio sulla figura, non la pagina intera (%sx%s; pagina intera 1000x1294)' % (fig['w'], fig['h']))
    ok(fig['alt'] == '' and (fig['aria'] or '').startswith('Mostra grande: Figura 2.1') and 'p. 42' in fig['aria'], 'riquadro: nome per lo screen reader sul tasto, immagine decorativa (%r)' % fig['aria'])
    ok(pg.evaluate("[...document.querySelectorAll('.visore-corpo')].every(x => x.scrollWidth <= x.clientWidth + 1)"), 'niente scorrimento orizzontale a 360 px')
    box = pg.evaluate("(() => { const r = document.querySelector('.lz-apre').getBoundingClientRect(); return [r.left, r.right]; })()")
    ok(box[0] >= 0 and box[1] <= 360, 'riquadro dentro lo schermo a 360 px (%s)' % box)
    os.makedirs(os.path.join(RAD, 'test', 'artifacts'), exist_ok=True)
    pg.screenshot(path=os.path.join(RAD, 'test', 'artifacts', 'lezione_l5.png'))
    # nessuna figura salvata nel record (si sincronizza su Drive: niente immagini pesanti)
    ok('data:image' not in pg.evaluate("JSON.stringify(Lezione.prendi(Lezione.idDi('lzf-anat', [1,2,3])))"), 'record della lezione senza immagini dentro')
    # R0 (23/12, SCOUT 26): tipo e numero insieme. «La Tabella 2.1 riassume» faceva comparire lì sotto la FIGURA 2.1; vale anche al contrario e in inglese.
    # Nodi staccati e un libro senza PDF: si prova solo la regola, la lezione aperta non cambia (il giro dopo la rimette).
    dove = pg.evaluate("""async () => { const lib = { ...Stato.prendi('lzf-anat'), pdf: [] }, dopo = async (dida, ps) => {
        const testo = document.createElement('div');
        ps.forEach(x => { const p = document.createElement('p'); p.textContent = x; testo.append(p); });
        await FigureLibro.metti(testo, lib, [{ n: 2, s: '42', testo: dida + '\\nAltro testo della pagina.' }]);
        const f = testo.querySelector('.lz-rim'); return !f ? 'nessuna' : f.closest('p')?.textContent || 'fondo'; };
      return [await dopo('Figura 2.1 Il plesso', ['La Tabella 2.1 riassume i nervi.', 'La Figura 2.1 mostra i fasci.']),
        await dopo('Table 3.1. Standard errors', ['See Figure 3.1 for the curve.', 'Table 3.1 lists the errors.']),
        await dopo('Figura 2.1 Il plesso', ['La Tabella 2.1 riassume i nervi.']), await dopo('Tabella 4 Popolazione', ['Lo dice la tab. 4 del capitolo.'])]; }""")
    ok(dove == ['La Figura 2.1 mostra i fasci.', 'Table 3.1 lists the errors.', 'fondo', 'Lo dice la tab. 4 del capitolo.'], 'figura e tabella con lo stesso numero non si scambiano (%s)' % dove)
    pag = pg.evaluate("""async () => { await caricaChunk('strumenti-quiz.js', () => typeof CodaQuizQualita !== 'undefined');
      return ['Manuale, cap. 3, step 4, p. 133', 'Pagina 42', '[[Fonte, p. 45]]', 'pp. 42-43', 'pag. 7', 'page 12', 'P.9', 'Concept 5'].map(fonte => CodaQuizQualita.pagineCitate({ fonte })); }""")
    ok(pag == [[133], [42], [45], [42], [7], [12], [9], []], 'pagine citate da un quiz: «cap. 3», «step 4» e «Concept 5» non sono pagine (%s)' % pag)
    # 153 (D2, 17/12): il tocco apre la figura grande sopra la lezione; «Apri nel libro» porta alla pagina
    pg.locator('.lz-foto').click(); pg.wait_for_selector('.fig-zoom img', timeout=8000)
    ok(not pg.locator('.pdf-num').count() and pg.locator('.lz').count() == 1, 'tocco sul riquadro: la figura grande sopra la lezione, nessun lettore')
    pg.get_by_role('button', name='Apri nel libro').click()
    pg.wait_for_function("() => document.querySelector('.pdf-num') && document.querySelector('.pdf-num').textContent.startsWith('2 / 3')", timeout=8000)
    ok(not pg.locator('.fig-zoom').count(), '«Apri nel libro»: il libro si apre alla pagina della figura')
    pg.evaluate("() => document.querySelectorAll('.visore').forEach(v => v.via ? v.via() : v.remove())")

    # 3. senza PDF sul dispositivo: nessun download, solo testo e didascalia
    reti = []; pg.on('request', lambda q: reti.append(q.url) if 'googleapis' in q.url else None)
    pg.evaluate("() => { Lezione.apri('lzf-stat', [1, 2], { titolo: 'SE', concetti: ['standard error and table'] }); }")
    pg.wait_for_function("() => window.__chiamate.some(c => c.p.includes('«standard error and table»'))", timeout=8000)
    c2 = pg.evaluate("window.__chiamate.find(c => c.p.includes('«standard error and table»'))")
    ok(not c2['img'], 'senza PDF: nessuna immagine a Claude')
    ok('non vedi' in c2['p'] and '[p. 2]' in c2['p'].split('non vedi')[0][-200:], 'senza PDF: il prompt dice che la tabella di p. 2 non si vede')
    ok('[p. 1] ' not in c2['p'].split('non vedi')[0][-200:], 'p. 1 («Figure 3 shows…» è un rimando) non conta come figura')
    pg.wait_for_selector('.lz-rim'); pg.wait_for_selector('.lz-testo .linguetta', timeout=8000)   # testo arrivato = figura già cercata
    f2 = pg.evaluate("() => [...document.querySelectorAll('.lz-rim')].map(b => [b.textContent, b.ariaLabel, !!b.fig.i])")
    ok(f2 == [['Table 3.1', 'Table 3.1, apri il libro a pagina 2', False]], 'senza PDF: il nome apre il libro (%s)' % f2)
    ok(not reti, 'senza PDF: nessuna richiesta a Drive per la figura (%s)' % reti[:2])

    ok(len([c for c in pg.evaluate("window.__dom") if 'standard error and table' in c['p'] and 'non vedi' in c['p'] and not c['img']]) == 1, 'intervento 14: senza PDF anche le domande sanno della tabella che non vedono')
    pg.evaluate("() => document.querySelectorAll('.visore').forEach(v => v.via ? v.via() : v.remove())")

    # 4. intervento 15: Wind nel lettore vede la pagina aperta quando ha una figura (e solo allora)
    pg.evaluate("localStorage.setItem('imc-mascotte', '1')"); pg.reload(); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
    pg.evaluate("async () => { await caricaFontiStudio(); await caricaChunk('lettore.js', () => typeof Lettore !== 'undefined'); const l = Stato.prendi('lzf-anat'); Lettore.apri(l, l.pdf[0], 1); }")
    pg.wait_for_function("() => /^1 \\/ 3/.test((document.querySelector('.pdf-num') || {}).textContent || '')", timeout=15000)
    def chiedi_wind(testo, n):
        pg.locator('dialog.visore .masc-tasto').click(); pg.wait_for_selector('.masc-chat')
        pg.get_by_label('Messaggio per la mascotte').fill(testo); pg.keyboard.press('Enter')
        pg.wait_for_function("n => (window.__wind || []).length >= n", arg=n, timeout=15000)
        pg.keyboard.press('Escape'); pg.wait_for_function("() => !document.querySelector('.masc-chat')")
        return pg.evaluate("window.__wind[window.__wind.length - 1]")
    w1 = chiedi_wind('spiegami questa pagina', 1)
    ok(not w1['img'] and 'immagine allegata' not in w1['p'], 'Wind nel lettore, pagina senza figura: solo testo')
    pg.locator('button[aria-label="Pagina successiva"]').click(); pg.wait_for_function("() => Lettore.ora().pagina() === 2")
    w2 = chiedi_wind('cosa mostra la figura?', 2)
    ok(len(w2['img']) == 1 and w2['img'][0][0] == 'image/jpeg' and w2['img'][0][1] > 2000, 'Wind nel lettore, pagina con figura: la pagina va a Claude come immagine (%s)' % w2['img'])
    ok('immagine allegata è questa pagina' in w2['p'] and 'Figura 2.1' in w2['p'], 'Wind: il messaggio dice che l\'immagine è la pagina aperta')

    ok(not perr, 'nessun errore JavaScript (%s)' % perr[:2])
    b.close()
print('LEZIONE L5: %d controlli falliti' % len(err) if err else 'TUTTO OK lezione figure')
raise SystemExit(1 if err else 0)
