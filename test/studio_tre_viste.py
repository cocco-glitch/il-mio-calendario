"""19/12/2026 · Fase 1 punto 4 della critica: Studio a 3 viste (Ripassa · Piano · Progressi), nessuna seconda fila, «Altro» con 4 azioni.
Prima: 7 viste, 4 nascoste (Schede, Esami, Syllabus in «Altro»; Errori nella seconda fila di Progressi).
A) 360 px, proprietario, rete chiusa: 3 schede, nessuna `.sotto-viste`, «Altro» = I miei quiz, Sposta quiz importati, Centro (avanzato), + Nuovo corso.
B) i nomi vecchi portano dove la funzione vive ora: errori → Ripassa › «Da rifare» a schermo; esami → Progressi › «Esami e simulazioni»;
   schede → Progressi › materie; syllabus → Piano + Preparazione (il Syllabus di Studio era un doppione di «Copertura del syllabus»).
C) argomenti per materia (ex Schede) da un corso proprio con una materia in italiano e una in inglese: ogni materia ha i suoi argomenti,
   il tocco apre l'argomento, «Modifica corso» c'è.
D) Ripassa: le due azioni su una riga a 360 px, niente emoji nei titoli; tocco prolungato su Studio: al massimo 6 voci, con le 3 viste.
Uso: PYTHONPATH=test python3 test/studio_tre_viste.py   (stampa «TUTTO OK» se verde)"""
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url, classico

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

CORSO = """() => {
  const sub = (k, n, titolo) => ({ k, n, titolo, posizione: '', microstep: [{ n: n + '.1', schede: [{ id: k + '-1-1', tipo: 'P', titolo: titolo, pag: '1' }] }] });
  salvaPacchetto({ tipo: 'step', id: 'corso-tre', step: 1900, titolo: 'Corso bilingue', aggiornato: '2026-12-19', proprio: true, risorse: { libri: {}, quiz: {} },
    materie: [{ m: 'CIT', nome: 'Citologia', libro: '', sottostep: [sub('CIT1', '1', 'La membrana plasmatica e il trasporto attivo')] },
              { m: 'ECO', nome: 'Economics', libro: '', sottostep: [sub('ECO1', '1', 'Price elasticity of demand'), sub('ECO2', '2', 'Market equilibrium and surplus')] }] });
  disegna(); }"""

def in_vista(pg, sel):
    return pg.evaluate("""s => { const e = document.querySelector(s); if (!e) return false; const r = e.getBoundingClientRect();
      return r.top < innerHeight && r.bottom > 0; }""", sel)

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = classico(b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'))
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); errori_js = []
    pg.on('pageerror', lambda e: errori_js.append(str(e)))
    pg.clock.install(time='2026-11-16T10:00:00+01:00')
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    pg.wait_for_function("() => typeof Studio !== 'undefined' && Studio.pkPiano()")

    # A) tre viste, nessuna seconda fila, Altro con 4 azioni
    pg.locator('.tabbar').get_by_text('Studio', exact=True).click(); pg.wait_for_function("() => UI.scheda === 'studio'")
    schede = pg.evaluate("() => [...document.querySelectorAll('main [role=tablist][aria-label=\"Sezioni di Studio\"] [role=tab]')].map(b => b.textContent.trim())")
    ok(schede == ['Ripassa', 'Piano', 'Progressi'], 'A: 3 schede Ripassa · Piano · Progressi (%s)' % schede)
    for v in ['carte', 'piano', 'statistiche']:
        pg.evaluate("v => vaiStudio(v)", v); pg.wait_for_function("t => (document.querySelector('main [role=tab][aria-selected=true]') || {}).textContent === t", arg={'carte': 'Ripassa', 'piano': 'Piano', 'statistiche': 'Progressi'}[v])
        ok(pg.locator('main .sotto-viste').count() == 0, 'A: nessuna seconda fila in %s' % v)
        ok(pg.evaluate("() => { const s = document.querySelector('main .segmenti'); return s.scrollWidth <= s.clientWidth + 1; }"), 'A: la barra delle sezioni non scorre a 360 px (%s)' % v)
    pg.locator('.studio-altro').click(); pg.wait_for_selector('[role=menuitem]')
    voci = pg.evaluate("() => [...document.querySelectorAll('[role=menuitem]')].map(e => e.textContent.trim())")
    ok(voci == ['I miei quiz', 'Sposta quiz importati', 'Centro di creazione (avanzato)', '+ Nuovo corso'], 'A: Altro ha 4 azioni e nessuna vista (%s)' % voci)
    pg.keyboard.press('Escape'); pg.wait_for_selector('[role=menuitem]', state='detached')

    # B) i nomi vecchi portano dove vive la funzione
    attiva = "() => (document.querySelector('main [role=tab][aria-selected=true]') || {}).textContent"
    pg.evaluate("vaiStudio('errori')"); pg.wait_for_function("s => { const e = document.querySelector(s); if (!e) return false; const r = e.getBoundingClientRect(); return r.top < innerHeight && r.bottom > 0; }", arg='[data-sez=errori]')
    ok(pg.evaluate(attiva) == 'Ripassa' and in_vista(pg, '[data-sez=errori]'), 'B: errori → Ripassa, «Da rifare» a schermo')
    ok(pg.locator('main .mazzo-riga, main .stato-vuoto, main .card-testa').count() > 0, 'B: in Ripassa ci sono anche i mazzi')
    pg.evaluate("vaiStudio('esami')"); pg.wait_for_function("t => (document.querySelector('main [role=tab][aria-selected=true]') || {}).textContent === t", arg='Progressi'); pg.wait_for_function("s => { const e = document.querySelector(s); if (!e) return false; const r = e.getBoundingClientRect(); return r.top < innerHeight && r.bottom > 0; }", arg='[data-sez=esami]')
    ok(pg.evaluate(attiva) == 'Progressi' and in_vista(pg, '[data-sez=esami]'), 'B: esami → Progressi, «Esami e simulazioni» a schermo')
    ok(pg.locator('main [data-sez=esami]').get_by_role('button', name='Nuova simulazione').count() == 1
       and pg.locator('main [data-sez=esami]').get_by_role('button', name='Aggiungi esame o appello').count() == 1, 'B: nella card ci sono simulazione e «Aggiungi esame o appello»')
    pg.evaluate("vaiStudio('schede')"); pg.wait_for_function("s => { const e = document.querySelector(s); if (!e) return false; const r = e.getBoundingClientRect(); return r.top < innerHeight && r.bottom > 0; }", arg='[data-sez=schede]')
    ok(pg.evaluate(attiva) == 'Progressi' and in_vista(pg, '[data-sez=schede]'), 'B: schede → Progressi, materie a schermo')
    pg.evaluate("vaiStudio('syllabus')")
    pg.wait_for_selector('.foglio', timeout=8000)
    ok(pg.evaluate(attiva) == 'Piano' and 'Preparazione' in pg.locator('.foglio').first.inner_text(), 'B: syllabus → Piano + Preparazione')
    pg.keyboard.press('Escape')
    pg.evaluate("document.querySelectorAll('.foglio-sfondo, .visore').forEach(e => e.remove())")

    # C) argomenti per materia, IT ed EN, da un corso proprio
    pg.evaluate(CORSO); pg.evaluate("vaiStudio('statistiche')"); pg.wait_for_selector('main h2.card-titolo:has-text("Economics")')
    for nome, attesi in [('Citologia', ['La membrana plasmatica e il trasporto attivo']), ('Economics', ['Price elasticity of demand', 'Market equilibrium and surplus'])]:
        card = pg.locator('main section.card', has=pg.locator('h2.card-titolo', has_text=nome)).first
        ok(card.count() == 1, 'C: %s ha la sua card in Progressi' % nome)
        card.locator('details.st-argomenti > summary').click(); card.locator('details.st-argomenti[open] .voce-lista.sotto').first.wait_for()
        righe = card.locator('details.st-argomenti .voce-lista.sotto .voce-titolo').all_inner_texts()
        ok([r.split(' · ', 1)[-1].strip() for r in righe] == attesi, 'C: %s elenca i suoi argomenti (%s)' % (nome, righe))
        ok(card.get_by_role('button', name='Modifica corso').count() == 1, 'C: %s: «Modifica corso» nel corso proprio' % nome)
    pg.locator('main details.st-argomenti .voce-lista.sotto', has_text='Price elasticity').click()
    pg.wait_for_selector('main .sub-titolo')
    ok(pg.evaluate("UI.studioSub") == 'ECO1', 'C: il tocco apre l’argomento inglese (ECO1)')
    pg.evaluate("UI.studioSub = null; vaiStudio('carte')"); pg.wait_for_selector('main .carte-azioni')

    # D) Ripassa a 360 px: azioni su una riga, niente emoji nei titoli; tocco prolungato su Studio
    tops = pg.evaluate("() => [...document.querySelectorAll('main .carte-azioni > button')].map(b => Math.round(b.getBoundingClientRect().top))")
    ok(len(tops) == 2 and tops[0] == tops[1], 'D: Importa e Su misura sulla stessa riga (%s)' % tops)
    titoli = pg.evaluate("() => [...document.querySelectorAll('main h2, main summary')].map(e => e.textContent)")
    ok(not any(any(ord(c) > 0x2600 for c in t) for t in titoli), 'D: nessun emoji nei titoli di Ripassa')
    pg.wait_for_function("() => performance.now() - lungoAppena > 650")
    pg.locator('.tabbar').get_by_text('Studio', exact=True).click(button='right')
    pg.wait_for_selector('.lungo-menu .lungo-voce')
    lv = pg.evaluate("() => [...document.querySelectorAll('.lungo-menu .lungo-t')].map(e => e.textContent)")
    ok(len(lv) <= 6 and {'Flashcard', 'Piano', 'Progressi', 'Da rifare', 'Esami e simulazioni'} <= set(lv), 'D: tocco prolungato su Studio, ≤ 6 voci con le 3 viste (%s)' % lv)

    pg.keyboard.press('Escape'); pg.wait_for_selector('.lungo-menu', state='detached')

    # E) da dentro Studio una scorciatoia apre la vista nuova dall'alto; un nome vecchio scorre alla sua sezione
    pg.evaluate("vaiStudio('statistiche')"); pg.wait_for_function("t => (document.querySelector('main [role=tab][aria-selected=true]') || {}).textContent === t", arg='Progressi')
    pg.evaluate("document.querySelector('main').scrollTop = 600")
    giu = pg.evaluate("document.querySelector('main').scrollTop")
    pg.evaluate("vaiStudio('piano')"); pg.wait_for_function("t => (document.querySelector('main [role=tab][aria-selected=true]') || {}).textContent === t", arg='Piano')
    ok(giu > 0 and pg.evaluate("document.querySelector('main').scrollTop") == 0, 'E: Progressi (scorso di %d px) › Piano: si parte dall\'alto' % giu)
    pg.evaluate("vaiStudio('errori')")
    try: pg.wait_for_function("() => document.querySelector('main').scrollTop > 0 && document.querySelector('[data-sez=errori]').getBoundingClientRect().top < 500", timeout=3000)
    except Exception: pass
    top = pg.evaluate("Math.round(document.querySelector('[data-sez=errori]').getBoundingClientRect().top)")
    ok(pg.evaluate("document.querySelector('main').scrollTop") > 0 and top < 500, 'E: «errori» scorre a Da rifare (top %d px)' % top)

    ok(not errori_js, 'nessun errore JavaScript (%s)' % errori_js[:2])
    b.close()

print('ERRORI:', err) if err else print('TUTTO OK studio_tre_viste: 3 viste, nomi vecchi instradati, argomenti per materia IT ed EN, Ripassa a 360 px')
