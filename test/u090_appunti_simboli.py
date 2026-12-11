"""U-090: nell'editor degli appunti ogni azione ha un posto per modo e ogni simbolo un solo significato.
Prima: «Lezione audio» stava nella barra del testo (🎙), nella barra della penna (🎙) e anche nel menu ⋯ «Azioni dell'appunto»;
✨ voleva dire «Domande con l'AI» nella barra del testo e «Leggi la mia scrittura» nella barra della penna, visibili
insieme a tutto schermo con «Aa». Ora il ⋯ non ripete la lezione audio e «Leggi la mia scrittura» ha ⌨ (da scritto a testo).
"""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url, classico

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

APRI = """modo => { document.querySelectorAll('.visore, .foglio-sfondo, .aiuto').forEach(x => x.remove());
  const i = imp(); i.modoAppunti = modo; Stato.salva(i, true);
  Stato.salva({ id: 'ap-u090', type: 'appunto', updatedAt: 1, titolo: 'Mitocondri', testo: '# Mitocondri\\n- ATP', creato: '2026-12-01' }, true);
  vai('appunti'); apriAppunto(Stato.prendi('ap-u090')); }"""
# pulsanti «Lezione audio» raggiungibili davvero: portati in vista, non coperti da altro (a tutto schermo la barra del testo resta sotto il foglio)
# 11/12 (riordino appunti): 🎙 e ✨ sono nella ▾ della barra del testo (5 tasti), quindi si conta la ▾ raggiungibile
AUDIO = """() => [...document.querySelectorAll('.appunto-barra > .tendina-btn')].filter(b => { if (!b.getClientRects().length) return false;
  b.scrollIntoView({ block: 'nearest', inline: 'nearest' }); const r = b.getBoundingClientRect();
  return r.bottom > 0 && r.top < innerHeight && b.contains(document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2)); }).length"""
# confronta l'SVG di un pulsante con l'icona del registro (i simboli emoji diventano SVG in 04-simboli.ts)
ICONA = "([sel, nome]) => { const b = document.querySelector(sel); return !!b && b.querySelector('.ico')?.innerHTML === icona(nome, 18).innerHTML; }"

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = classico(b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome'))
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')

    VOCE = """([testo, nome]) => { const b = [...document.querySelectorAll('.tendina-menu button')].find(x => x.textContent.includes(testo)); if (!b) return null;
      const d = e => e && e.querySelector('path') ? e.querySelector('path').getAttribute('d') : null, i = b.querySelector('.ico');
      return { tastiera: b.textContent.includes('⌨') || (!!i && d(i) === d(icona('tastiera', 18))), ai: b.textContent.includes('✨') || (!!i && d(i) === d(icona('ai', 18))) }; }"""
    # modo testo: 🎙 nella ▾ della barra, non nel ⋯
    pg.evaluate(APRI, 'testo'); pg.wait_for_selector('.appunto-barra')
    pg.locator('.appunto-barra > .tendina-btn').click(); pg.wait_for_selector('.tendina-menu button')
    v_testo = [v.strip() for v in pg.locator('.tendina-menu button').all_inner_texts()]
    ok(pg.locator('.appunto-barra button[aria-label="Lezione audio"]').count() == 0 and pg.evaluate(AUDIO) == 1 and sum('Lezione audio' in v for v in v_testo) == 1,
       'testo: «Lezione audio» una volta, nella ▾ della barra (%s)' % v_testo[:3])
    r_ai = pg.evaluate(VOCE, ['Domande con l', ''])
    ok(r_ai and r_ai['ai'], 'testo: ✨ resta «Domande con l\'AI» (nella ▾)')
    pg.keyboard.press('Escape')
    pg.get_by_role('button', name="Azioni dell'appunto").click(); pg.wait_for_selector('.tendina-menu button')
    voci = [v.strip() for v in pg.locator('.tendina-menu button').all_inner_texts()]
    ok(not any('Lezione audio' in v for v in voci), 'testo: il menu ⋯ non ripete «Lezione audio» (%s)' % voci)
    ok(any('Riscontro AI' in v for v in voci) and any('Elimina' in v for v in voci), 'testo: le altre azioni del ⋯ restano')
    pg.keyboard.press('Escape')

    # modo a mano: «Leggi la mia scrittura» con ⌨, non con ✨ (F 09/12: sta nel ⋯ della barra della penna)
    def menu_penna():
        pg.locator('.mano-barra > .tendina-btn').click(); pg.wait_for_selector('.tendina-menu button')
        return [v.strip() for v in pg.locator('.tendina-menu button').all_inner_texts()]
    pg.evaluate(APRI, 'mano'); pg.wait_for_selector('.mano-barra > .tendina-btn')
    menu_penna(); r = pg.evaluate(VOCE, ['Leggi la mia scrittura', ''])
    ok(r and r['tastiera'], 'mano: «Leggi la mia scrittura» ha la tastiera (%s)' % r)
    ok(r and not r['ai'], 'mano: «Leggi la mia scrittura» non usa più ✨')
    pg.keyboard.press('Escape')
    ok(pg.evaluate(AUDIO) == 1, 'mano: «Lezione audio» raggiungibile una volta (%d)' % pg.evaluate(AUDIO))
    ok('⌨' in pg.evaluate("() => document.querySelector('.appunto-testo').placeholder"), 'mano: il suggerimento nel testo indica ⌨')
    menu_penna(); pg.locator('.tendina-menu button', has_text='Tutto schermo').click(); pg.wait_for_selector('.mano-zona.pieno')
    voci = menu_penna()
    ok(any('Esci dal tutto schermo' in v for v in voci), 'a tutto schermo il ⋯ della penna offre l\'uscita')
    ok(sum('Lezione audio' in v for v in voci) == 1 and pg.evaluate(AUDIO) == 0, 'mano a tutto schermo: «Lezione audio» una volta, nel ⋯ della penna (%d pulsanti)' % pg.evaluate(AUDIO))
    pg.keyboard.press('Escape')
    ok(not pagina_err, 'nessun errore in pagina (%s)' % pagina_err[:2])
    b.close()

srv.shutdown()
if err:
    print('\nFALLITI %d' % len(err)); sys.exit(1)
print('\nTUTTO OK')
