"""U-058 (R9): andare a Studio da fuori non azzerava la sotto-vista. Con uno step aperto (Studio › Progressi › un argomento; prima Altro › Schede),
«In ritardo» / «In pari con il piano» di Oggi riapriva quello step invece del Piano; la tessera «step di oggi» del pilota
di Oggi riapriva l'ultima vista guardata (per esempio Flashcard); lo stesso per l'assistente («apri piano», «carte»)
e per «Apri il piano» della coda. Ora ogni ingresso passa da `vaiStudio(vista)`: sceglie la vista, chiude lo step aperto
e rimette lo scorrimento del piano sul giorno di oggi.
A) proprietario, 360 px, rete chiusa, 16/11: step aperto o Flashcard → Oggi › tessera «step di oggi» → Piano; riga di uno step
   (Calendario › Agenda dal 19/12) → quello step.
B) pilota di Oggi: step aperto o Flashcard → tessera «step di oggi» → Piano; tessera dell'esame → Preparazione (dal 19/12).
C) assistente: step aperto → «apri piano» → Piano; «carte» → Flashcard. Coda: apriPianoDi(id) → Piano di quel piano.
D) controllo: il tasto Studio della barra chiude lo step e resta sull'ultima vista, come prima."""
import os, sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url, classico

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

STATO = """() => { const s = document.querySelector('main .segmenti button.attivo');
  return { scheda: UI.scheda, vista: UI.studioVista, sub: UI.studioSub, step: !!document.querySelector('main .sub-titolo'),
           seg: s ? s.textContent.trim() : '', chip: (document.querySelector('main .sotto-viste button.attivo') || {}).textContent || '' }; }"""

def stato(pg): return pg.evaluate(STATO)

def tab(pg, nome):
    pg.locator('.tabbar').get_by_text(nome, exact=True).click()
    pg.wait_for_function('(n) => UI.scheda === n', arg={'Oggi': 'oggi', 'Studio': 'studio'}[nome])

def apri_step(pg):
    """Percorso vero (19/12, Studio a 3 viste): Studio › Progressi › una materia › argomenti › primo argomento → pagina dello step."""
    tab(pg, 'Studio')
    if pg.locator('main .sub-titolo').count(): pg.locator('main .btn-testo.indietro').first.click()
    pg.locator('main .segmenti').get_by_role('tab', name='Progressi').click()
    d = pg.locator('main details.st-argomenti').first
    if not d.evaluate('d => d.open'): d.locator('summary').click()
    d.locator('.voce-lista.sotto').first.click()
    pg.wait_for_selector('main .sub-titolo')

def apri_flashcard(pg):
    tab(pg, 'Studio')
    if pg.locator('main .sub-titolo').count(): pg.locator('main .btn-testo.indietro').first.click()
    pg.locator('main .segmenti').get_by_role('tab', name='Ripassa').click()
    pg.wait_for_function("() => UI.studioVista === 'carte'")

def in_studio(pg):
    pg.wait_for_function("() => UI.scheda === 'studio'", timeout=5000)
    pg.wait_for_function("() => !!document.querySelector('main .segmenti, main .sub-titolo')", timeout=5000)
    return stato(pg)

def e_piano(s): return s['vista'] == 'piano' and s['sub'] is None and not s['step'] and s['seg'] == 'Piano'

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = classico(b.new_context(viewport={'width': 360, 'height': 800}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'))
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); errori = []
    pg.on('pageerror', lambda e: errori.append(str(e)))
    pg.clock.install(time='2026-11-16T10:00:00+01:00')   # dentro il piano del sito (11/11–09/12): oggi ha 2 step con schede (C3.2, B3.2), quindi #piano-oggi esiste
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    pg.wait_for_function("() => Studio.pkStep().length >= 3 && Studio.pkPiani().length >= 1", timeout=20000)

    # A) 19/12 (Oggi a 3 elementi): «In ritardo»/«In pari» e le righe di «Studio di oggi» sono uscite da Oggi. Il loro ingresso
    #    al Piano è la tessera «step di oggi» (sotto e in B); la riga di uno step di oggi sta nel Calendario › Agenda (stessa rigaStudio)
    TSTEP = lambda: pg.locator('main .og-tessera', has_text='step')
    for prima, fa in (('step aperto', apri_step), ('Flashcard', apri_flashcard)):
        fa(pg); tab(pg, 'Oggi')
        t = TSTEP(); t.wait_for(); eti = t.inner_text().replace('\n', ' ')
        t.click()
        s = in_studio(pg)
        ok(e_piano(s), 'A: da «%s», Oggi › tessera «%s» apre il Piano (%s)' % (prima, eti, s))
    # riga di uno step di oggi (Calendario › Agenda): apre quello step (vaiStudio con sub e step), anche se prima si era su Flashcard
    apri_flashcard(pg); pg.evaluate("vai('cal', 'agenda', oggi())"); pg.wait_for_selector('.agenda-giorno.oggi')
    k = pg.evaluate("Studio.vociDelGiorno(oggi()).filter(x => !x.v.speciale)[0].v.k")
    pg.locator('.agenda-giorno.oggi .voce-lista').first.click()
    s = in_studio(pg)
    ok(s['sub'] == k and s['step'], 'A: da «Flashcard», Calendario › riga di oggi «%s» apre lo step (%s)' % (k, s))
    # scorrimento: rientrando nel piano da fuori si torna sul giorno di oggi (pianoScorso azzerato)
    apri_step(pg); pg.evaluate("UI.pianoScorso = true"); tab(pg, 'Oggi')
    TSTEP().click(); in_studio(pg)
    # vistaPiano scorre su #piano-oggi dopo 30 ms solo se pianoScorso è falso, e allora lo rimette a vero
    pg.wait_for_function("() => !document.getElementById('piano-oggi') || UI.pianoScorso === true", timeout=3000)
    ok(pg.evaluate("(() => { const e = document.getElementById('piano-oggi'); return !!e && e.getBoundingClientRect().top < innerHeight; })()"),
       'A: rientrando da fuori il piano torna sul giorno di oggi (%s)' % pg.evaluate("[UI.pianoScorso, !!document.getElementById('piano-oggi')]"))

    # B) pilota di Oggi: tessere del riepilogo
    pg.evaluate("UI.altroSez='aspetto'; vai('altro')")
    pg.evaluate("localStorage.setItem('imc-quiz-preferenze', JSON.stringify({ ...JSON.parse(localStorage.getItem('imc-quiz-preferenze') || '{}'), pilota: true }))")   # 19/12: «Nuovo aspetto» tolto da Aspetto, resta la preferenza
    TESS = 'main .og-tessera'
    for prima, fa in (('Flashcard', apri_flashcard), ('step aperto', apri_step)):
        fa(pg); tab(pg, 'Oggi')
        pg.wait_for_selector('main .og-riepilogo')
        t = pg.locator(TESS).nth(2); eti = t.inner_text().replace('\n', ' ')
        t.click()
        s = in_studio(pg)
        ok(e_piano(s), 'B: da «%s», tessera «%s» apre il Piano (%s)' % (prima, eti, s))
    apri_step(pg); tab(pg, 'Oggi'); pg.wait_for_selector('main .og-riepilogo')
    pg.locator(TESS).first.click()   # 19/12: con un esame noto la tessera apre «Preparazione» sopra Oggi (tutti gli esami: Studio › Esami)
    try: pg.get_by_role('dialog', name='Preparazione e programma', exact=True).wait_for(timeout=8000); prep = True
    except Exception: prep = False
    ok(prep, 'B: da step aperto, la tessera dell\'esame apre «Preparazione e programma»')
    pg.keyboard.press('Escape'); pg.wait_for_timeout(200)
    pg.evaluate("UI.altroSez='aspetto'; vai('altro')")
    pg.evaluate("localStorage.setItem('imc-quiz-preferenze', JSON.stringify({ ...JSON.parse(localStorage.getItem('imc-quiz-preferenze') || '{}'), pilota: false }))")   # 19/12: «Nuovo aspetto» tolto da Aspetto, resta la preferenza

    # C) assistente e coda
    pg.evaluate("caricaChunk('assistente.js', () => typeof AssistenteAI !== 'undefined')")
    pg.wait_for_function("() => typeof AssistenteAI !== 'undefined'", timeout=10000)
    apri_step(pg); pg.evaluate("AssistenteAI.esegui({ tipo: 'apri', vista: 'piano' }); 0")
    s = in_studio(pg); ok(e_piano(s), 'C: da step aperto, assistente «apri piano» apre il Piano (%s)' % s)
    apri_step(pg); pg.evaluate("AssistenteAI.esegui({ tipo: 'carte' }); 0")
    s = in_studio(pg); ok(s['vista'] == 'carte' and not s['step'] and s['seg'] == 'Ripassa', 'C: da step aperto, assistente «carte» apre le Flashcard (%s)' % s)
    apri_step(pg); pg.evaluate("AssistenteAI.esegui({ tipo: 'apri', vista: 'errori' }); 0")
    s = in_studio(pg); ok(s['vista'] == 'errori' and not s['step'] and s['seg'] == 'Ripassa', 'C: da step aperto, assistente «apri errori» apre Ripassa › Da rifare (%s)' % s)
    pid = pg.evaluate("Studio.pkPiani()[Studio.pkPiani().length - 1].id")
    apri_step(pg); pg.evaluate("(id) => { apriPianoDi(id); }", pid)
    s = in_studio(pg)
    ok(e_piano(s) and pg.evaluate("UI.studioPiano") == pid, 'C: da step aperto, «Apri il piano» della coda apre quel piano (%s)' % s)

    # D) controllo: il tasto Studio della barra chiude lo step e resta sull'ultima vista (09-main.ts:190, com'era)
    apri_step(pg); tab(pg, 'Oggi'); tab(pg, 'Studio')
    s = stato(pg); ok(not s['step'] and s['vista'] == 'statistiche' and s['seg'] == 'Progressi' and pg.locator('main details.st-argomenti').count() >= 1, 'D: il tasto Studio della barra chiude lo step e resta su Progressi, dove si era aperto (%s)' % s)

    ok(pg.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'niente scorrimento orizzontale a 360 px')
    pg.screenshot(path=os.environ.get('FOTO', 'u058-studio.png')) if '--foto' in sys.argv else None
    ok(not errori, 'nessun errore di pagina (%s)' % errori[:2])
    ctx.close(); b.close()

srv.shutdown()
if err:
    print('\nFALLITI %d' % len(err)); sys.exit(1)
print('\nTUTTO OK')
