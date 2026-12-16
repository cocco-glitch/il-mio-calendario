"""16/12/2026 (L6 di «A lezione con Wind», intervento 7 della voce 119, approvato dall'utente il 15/12): le parole citate stanno sulla
pagina? Chromium 360 px su dist-artefatto/, `sample` finto del visore, nessuna AI vera, nessuna spesa.
- Lezione.controllo, 0 token: per ogni [p. N] le parole del testo che la precede, presenti nelle pagine della lezione, cercate con
  MappaPagine.verifica (la regola delle citazioni dei quiz) sulla pagina citata e su quelle accanto. ✅ giusta, ↔ pagina accanto
  (si corregge), ⚠/✗ da controllare, ❓ non verificabile (spiegazione in italiano su un libro inglese senza termini originali).
- MappaPagine.parole: una sola regola delle parole chiave per quiz (07-centro.ts) e lezione.
- Nella schermata: ↔ = linguetta con la pagina giusta che apre quella; ⚠/✗ = «p. N?» toccabile, detto a parole nella riga delle fonti.
Due materie e due lingue (anatomia e storia in italiano, statistica in inglese): niente di su misura per una fonte.
Numeri della regola (banco L6, test/corpus/banco_lezione.py, 20 pagine, 4 materie, IT + EN): 0 allarmi su 74 citazioni giuste in
italiano, 2 su 38 in inglese; citazioni spostate di una pagina corrette 73/73 alla pagina giusta."""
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

ANAT = ['Il plesso brachiale nasce dalle radici ventrali dei nervi spinali da C5 a T1. Le radici si uniscono in tronchi superiore, medio e inferiore.',
        'I tronchi si dividono in divisioni anteriori e posteriori, che formano i fasci laterale, posteriore e mediale attorno all\'arteria ascellare.',
        'Il nervo mediano nasce dai fasci laterale e mediale. Innerva i muscoli flessori dell\'avambraccio e la regione tenar della mano.',
        'La lesione del nervo mediano al polso produce la sindrome del tunnel carpale, con parestesie alle prime tre dita.']
STORIA = ['Nel 1494 il trattato di Tordesillas divise le terre scoperte fuori dall\'Europa tra Castiglia e Portogallo lungo un meridiano.',
          'La compagnia olandese delle Indie orientali, fondata nel 1602, ottenne il monopolio del commercio delle spezie con l\'Asia.',
          'Le piantagioni di zucchero del Brasile usarono lavoratori schiavizzati portati dall\'Africa occidentale attraverso l\'Atlantico.']
STAT = ['A sampling distribution is the distribution of a statistic over all possible samples of the same size drawn from a population.',
        'The central limit theorem states that the sampling distribution of the mean approaches a normal distribution as sample size grows.',
        'The standard error is the standard deviation of the sampling distribution; it shrinks with the square root of the sample size.']
pagine = lambda testi, da: [{'n': i + 1, 's': str(da + i), 'testo': t} for i, t in enumerate(testi)]

SAMPLE = """window.__chiamate = []; window.claude = { use: async c => c !== 'sample' ? null : async (turni, o) => {
  const p = turni.map(t => t.content).join('\\n');
  if (p.includes('domande di verifica')) return { text: JSON.stringify({ domande: [] }), modelTierApplied: o.modelTier, modelApplied: null };
  window.__chiamate.push(p);
  const t = 'Dalle pagine si ricostruisce il percorso: il plesso nasce dalle radici ventrali da C5 a T1 [p. 41].\\n\\n'
    + 'Il nervo mediano nasce dai fasci laterale e mediale e innerva i flessori dell\\'avambraccio [p. 44].\\n\\n'
    + 'La sindrome del tunnel carpale dà parestesie alle prime tre dita [p. 41].\\n\\n'
    + 'Il polso conta molto [p. 43].';
  return { text: t, modelTierApplied: o.modelTier, modelApplied: null }; } };"""

with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    ctx.add_init_script(SAMPLE); ctx.add_init_script(MASCOTTE_SPENTA)
    pg = ctx.new_page(); perr = []; pg.on('pageerror', lambda e: perr.append(str(e)))
    pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
    pg.evaluate("() => Promise.all([caricaChunk('lezione.js', () => typeof Lezione !== 'undefined'), caricaFontiStudio()])")

    # 1. una sola regola delle parole chiave (quiz e lezione)
    pv = pg.evaluate("() => [typeof MappaPagine.parole === 'function' && MappaPagine.parole('Quale funzione svolge il nervo mediano nella mano? ATP e Nervo mediano'),"
                     " typeof MappaPagine.parole === 'function' && MappaPagine.parole('uno due tre quattro cinque sei sette otto nove dieci undici dodici tredici', 3)]")
    ok(pv[0] == ['svolge', 'nervo', 'mediano', 'atp'], 'MappaPagine.parole: 5+ lettere e sigle, senza parole vuote e doppioni (%s)' % pv[0])
    ok(pv[1] == ['quattro', 'cinque', 'sette'], 'MappaPagine.parole: al massimo `max` parole (%s)' % pv[1])

    # 2. Lezione.controllo, due materie in italiano
    c = pg.evaluate("""([a, s]) => typeof Lezione.controllo !== 'function' ? null : [
        Lezione.controllo('Il plesso nasce dalle radici ventrali dei nervi spinali da C5 a T1 [p. 41].', a),
        Lezione.controllo('Il nervo mediano nasce dai fasci laterale e mediale e innerva i flessori [p. 44].', a),
        Lezione.controllo('La sindrome del tunnel carpale dà parestesie alle prime tre dita [p. 41].', a),
        Lezione.controllo('Dalle pagine fornite si ricostruisce bene il ragionamento complessivo del capitolo: le radici ventrali da C5 a T1 formano il plesso [p. 41].', a),
        Lezione.controllo('Le radici formano i tronchi, poi divisioni e fasci attorno all\\'arteria ascellare [pp. 41-42].', a),
        Lezione.controllo('La compagnia olandese delle Indie orientali ebbe il monopolio delle spezie [p. 210]. Il trattato di Tordesillas divise le terre [p. 210].', s),
        Lezione.controllo('Testo senza pagina citata.', a)]""", [pagine(ANAT, 41), pagine(STORIA, 210)])
    ok(c is not None, 'Lezione.controllo esiste')
    if c:
        ok(c[0] == [{'esito': '✅'}], 'anatomia: parole sulla pagina citata → ✅ (%s)' % c[0])
        ok(c[1] == [{'esito': '↔', 'a': '43'}], 'anatomia: parole sulla pagina accanto → ↔ verso la p. 43 (%s)' % c[1])
        ok(len(c[2]) == 1 and c[2][0]['esito'] in ('⚠', '✗'), 'anatomia: parole lontane dalla pagina citata → da controllare (%s)' % c[2])
        ok(c[3] == [{'esito': '✅'}], 'frase di contorno in testa: contano le parole presenti nelle pagine della lezione → ✅ (%s)' % c[3])
        ok(c[4] == [{'esito': '✅'}], 'intervallo [pp. 41-42]: le due pagine contano come una (%s)' % c[4])
        ok(c[5] == [{'esito': '↔', 'a': '211'}, {'esito': '✅'}], 'storia: una citazione per frase, ognuna col suo pezzo di testo (%s)' % c[5])
        ok(c[6] == [], 'nessuna citazione: nessun esito')
    # 3. libro inglese: spiegazione in italiano, contano i termini originali tra parentesi
    e = pg.evaluate("""s => typeof Lezione.controllo !== 'function' ? null : [
        Lezione.controllo('La distribuzione campionaria (sampling distribution) descrive una statistica su tutti i campioni (samples) [p. 1].', s),
        Lezione.controllo('Il teorema del limite centrale (central limit theorem) porta alla normale [p. 3].', s),
        Lezione.controllo('La media dei campioni tende a una forma a campana quando cresce la dimensione [p. 2].', s)]""", pagine(STAT, 1))
    if e:
        ok(e[0] == [{'esito': '✅'}], 'inglese: termini originali sulla pagina citata → ✅ (%s)' % e[0])
        ok(e[1] == [{'esito': '↔', 'a': '2'}], 'inglese: termini originali sulla pagina accanto → ↔ verso la p. 2 (%s)' % e[1])
        ok(e[2] == [{'esito': '❓'}], 'inglese senza termini originali: non verificabile, nessun allarme (%s)' % e[2])

    # 4. nella schermata: pagina accanto corretta, pagina sbagliata detta a parole, 360 px
    pg.evaluate("""a => Promise.all([Stato.salva({ id: 'lp-anat', type: 'libro', updatedAt: 0, nome: 'Anatomia di prova', materia: 'Anatomia', fonte: 'auto',
        mappa: { fonte: 'mano', affidabilita: 'esatta', tratti: [{ pdfDa: 1, pdfA: 4, stampDa: 41 }] }, pdf: [{ nome: 'anat.pdf', id: 'locale-lpanat', versione: 'v1', pagine: 4 }] }),
      TestoPdf.inCache('bib:locale-lpanat', 'eol', a)])""", ANAT)
    pg.evaluate("async () => { await caricaChunk('lettore.js', () => typeof Lettore !== 'undefined'); window.__aperte = []; Lettore.apri = (l, p, n) => { window.__aperte.push(n); }; }")
    pg.evaluate("() => { Lezione.apri('lp-anat', [1, 2, 3, 4], { titolo: 'Plesso', concetti: ['plesso brachiale e nervo mediano'] }); }")
    pg.wait_for_selector('.lz-testo .linguetta')
    ling = pg.evaluate("[...document.querySelectorAll('.lz-testo .linguetta')].map(x => [x.tagName, x.textContent, x.classList.contains('dubbia'), x.getAttribute('aria-label') || ''])")
    ok(len(ling) == 4, 'quattro linguette (%s)' % ling)
    if len(ling) == 4:
        ok(ling[0] == ['BUTTON', 'p. 41', False, 'Apri la pagina 41 del libro'], 'citazione giusta: linguetta normale (%s)' % ling[0])
        ok(ling[1] == ['BUTTON', 'p. 43', False, 'Apri la pagina 43 del libro'], 'pagina accanto: la linguetta dice e apre la p. 43 (%s)' % ling[1])
        ok(ling[2][0] == 'BUTTON' and ling[2][1] == 'p. 41?' and ling[2][2] and 'le parole del paragrafo non sono a pagina 41' in ling[2][3],
           'parole non sulla pagina: «p. 41?» toccabile, il motivo detto a parole (%s)' % ling[2])
        ok(ling[3] == ['BUTTON', 'p. 43', False, 'Apri la pagina 43 del libro'], 'paragrafo con poche parole del libro: nessun allarme (%s)' % ling[3])
        pg.locator('.lz-testo .linguetta').nth(1).click(); pg.locator('.lz-testo .linguetta').nth(2).click()
        pg.wait_for_function("() => window.__aperte.length === 2")
        ok(pg.evaluate("window.__aperte") == [3, 1], 'il tocco apre il libro alla p. 43 corretta (PDF 3) e alla p. 41 da controllare (PDF 1) (%s)' % pg.evaluate("window.__aperte"))
        pg.evaluate("() => document.querySelectorAll('.visore').forEach(v => { if (!v.querySelector('.lz')) v.remove(); })")
        pg.evaluate("() => document.querySelectorAll('.lz-testo .linguetta')[2].focus()"); pg.keyboard.press('Shift+Tab'); pg.keyboard.press('Tab')
        st = pg.evaluate("() => { const e = document.activeElement, c = getComputedStyle(e); return [e.textContent, c.outlineStyle, c.outlineWidth]; }")
        ok(st == ['p. 41?', 'solid', '2px'], '«p. 41?» da tastiera: anello di focus pieno, non il tratteggio (%s)' % st)
    f = pg.locator('.lz-fonti').inner_text()
    ok('4 citazioni su 4 trovate nelle pagine' in f and '1 spostata alla pagina accanto' in f and '1 da controllare sul libro: le parole non sono sulla pagina' in f,
       'riga delle fonti: correzione e controllo detti a parole (%r)' % f)
    ok(pg.evaluate("[...document.querySelectorAll('.visore-corpo')].every(x => x.scrollWidth <= x.clientWidth + 1)"), 'niente scorrimento orizzontale a 360 px')
    os.makedirs(os.path.join(RAD, 'test', 'artifacts'), exist_ok=True)
    pg.screenshot(path=os.path.join(RAD, 'test', 'artifacts', 'lezione_l6.png'))
    ok(not perr, 'nessun errore di pagina (%s)' % perr[:2])
    b.close()

print('LEZIONE PAROLE: %d controlli falliti' % len(err) if err else 'TUTTO OK lezione parole')
raise SystemExit(1 if err else 0)
