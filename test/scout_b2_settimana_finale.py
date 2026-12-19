"""Scout B2 (19/12, SCOUT - 2026-12-19 1): esame vicino → settimana finale proporzionale ai giorni rimasti.
Caso dello scout, a 360 px con l'orologio fermo a sabato 19/12/2026 21:30: wizard «Crea piano», esame lunedì 28/12 (9 giorni),
3 h, lun–sab 15–19 (i valori di partenza del wizard), 4 capitoli, senza AI.
Prima: settimana finale fissa a 7 giorni → gradino 1 con 0 h, scala al posto del piano e nessuna lezione prima della settimana finale.
Ora: giorniFinale = round(30 % di 9) = 3 salvato nei vincoli; il piano nasce subito, con le lezioni prima della settimana finale."""
import os, sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete

srv, BASE = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', 'dist')))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
INDICE = '\n'.join('%d Capitolo %d ..... %d' % (i + 1, i + 1, 1 + i * 12) for i in range(4))
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, service_workers='block')
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.clock.install(time='2026-12-19T21:30:00')   # il tempo parte da sabato 19/12 21:30 e scorre normalmente
    pg.goto(BASE + 'index.html'); pg.wait_for_function("() => typeof PianiAI !== 'undefined'")
    pg.evaluate("() => localStorage.setItem('imc-profilo-bio', JSON.stringify({ cronotipo: 'intermedio', oreSonnoMedie: '7-9', bloccoMin: 45 }))")
    pg.evaluate("() => { document.querySelectorAll('dialog, .visore, .foglio-sfondo').forEach(x => x.remove()); PianiAI.apri(false); }")
    pg.wait_for_selector('.pai-base .prof-riga')
    blk = pg.locator('.pai-materia').nth(0); sel = blk.locator('.campo-materia select')
    ok(sel.count() == 0, 'utente nuovo: nessuna materia da scegliere, solo il campo libero')
    blk.locator('input.campo-materia-nuova').fill('Neuroscienze B2')
    blk.locator('textarea[aria-label="Indice del libro"]').fill(INDICE)
    pg.locator('.pai-base input[type=date]').fill('2026-12-28')
    ai = pg.locator('details.pai-avanzate label:has-text("Mappa gli argomenti") input[type=checkbox]')
    ok(ai.count() == 1 and not ai.is_checked() and not ai.is_enabled(), 'senza chiave: «Mappa gli argomenti» spenta (piano senza AI)')
    ok(pg.evaluate("() => document.scrollingElement.scrollWidth <= 360 && document.querySelector('.foglio').scrollWidth <= 360"), '360 px: niente scorrimento orizzontale nel wizard')
    pg.locator('.foglio-testa button.forte', has_text='Crea').last.click()
    pg.wait_for_function("() => (!document.querySelector('.pai-base') && UI.studioPiano) || !!document.querySelector('.pai-scala')", timeout=60000)
    ok(not pg.locator('.pai-scala').count(), 'esame a 9 giorni: il piano nasce senza la scala dei gradini')
    pa = pg.evaluate("""() => { const p = Studio.pkPiani().find(p => p.id === UI.studioPiano); if (!p) return null;
        const fin = Pianificatore.finestraFinale(p.vincoliAI.dataTarget, p.vincoliAI.giorniFinale);
        return { gf: p.vincoliAI.giorniFinale, inizio: fin.inizio, g: p.gradino && p.gradino.g,
          lezioni: p.giorni.filter(g => g.data < fin.inizio).flatMap(g => g.voci.filter(v => / · L1 /.test(v.t)).map(v => g.data + ' ' + v.t)) }; }""")
    ok(pa is not None and pa['gf'] == 3, 'settimana finale di 3 giorni salvata nei vincoli del piano (%s)' % (pa and pa['gf']))
    ok(pa is not None and len(pa['lezioni']) >= 4, 'lezioni prima della settimana finale (dal %s): %s' % (pa and pa['inizio'], pa and pa['lezioni'][:4]))
    # il valore non si ricalcola: un giorno dopo il piano tiene i suoi 3 giorni (la regola darebbe round(2,4) = 2)
    pg.screenshot(path=os.path.join(os.environ.get('TMPDIR', '/tmp'), 'scout-b2-360.png'))
    # il valore non si ricalcola: riaperta il giorno dopo (all'avvio l'app ricalcola i piani) tiene i suoi 3 giorni; la regola darebbe round(2,4) = 2
    pid = pg.evaluate("() => UI.studioPiano")
    pg.clock.set_fixed_time('2026-12-20T10:00:00'); pg.reload(); pg.wait_for_function("() => typeof Studio !== 'undefined' && Studio.pkPiani().length > 0", timeout=30000)
    ok(pg.evaluate("(id) => Studio.pkPiani().find(p => p.id === id).vincoliAI.giorniFinale", pid) == 3, 'riaperta il giorno dopo: il valore salvato resta 3 (mai ricalcolato)')
    ok(not errors, 'nessun errore di pagina (%s)' % errors[:2])
    b.close()
srv.shutdown()
if err: print('\n'.join('FAIL ' + e for e in err)); sys.exit(1)
print('TUTTO OK')
