"""U-188 (regola ⭐ menu): nel wizard «✨ Crea Piano Intelligente» la riga «Avanzate», aperta, mostrava 8 impostazioni insieme
(9 con l'indice del libro) e nessun tutorial diceva cosa c'era dentro.
Ora: «Avanzate» mostra intensità, partenza, obiettivo e orari (6); indice, profondità e mappa con l'AI stanno in una riga piegata
«Indice e AI · …» che dice già se l'AI è accesa; al primo uso un tutorial (voce «paiavanzate» in ELENCO) spiega la riga.
L'altra metà della scheda (domande del questionario fuori dal foglio a 360 px) è già risolta dal questionario a schede (D19, 06/12):
qui si controlla che resti dentro lo schermo.
"""
import os, sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url, attesa

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

# impostazioni visibili dentro «Avanzate»: campi che si vedono, esclusi quelli dentro un details chiuso
VISIBILI = """() => { const d = document.querySelector('details.pai-avanzate'); const vis = e => e.getClientRects().length > 0;
  return [...d.querySelectorAll('select, input:not([type=hidden]), textarea')].filter(e => vis(e) && !e.closest('details:not([open]) > :not(summary)'))
    .map(e => e.getAttribute('aria-label') || e.type); }"""
SOMMARIO = "() => document.querySelector('details.pai-indice > summary')?.textContent || ''"
OGGI = "['adesso', 'oggipiega', 'pianoazioni', 'barra', 'modoesame', 'ripianifica', 'claude-legge']"

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    chiudi_rete(ctx, forza=True)
    ctx.add_init_script("window.__aiutiAuto = true")
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => { imp().aiutiVisti = %s; document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(a => a.remove()); PianiAI.apri(); }" % OGGI)
    pg.wait_for_selector('.pai-base .prof-riga')
    pg.locator('details.pai-avanzate > summary').scroll_into_view_if_needed()   # 156: il fumetto nasce quando la riga entra in vista

    # 1. tutorial al primo uso, ancorato alla riga «Avanzate»
    try:
        ok(attesa(lambda: pg.wait_for_function("() => [...document.querySelectorAll('.aiuto')].some(a => /Intensità, orari, indice e AI/.test(a.textContent))", timeout=10000)), 'al primo uso il tutorial spiega cosa c’è in «Avanzate»')
    except Exception:
        ok(False, 'al primo uso il tutorial spiega cosa c’è in «Avanzate» (nessun fumetto)')
    pg.locator('.aiuto[data-aiuto="paiavanzate"] button', has_text='Ho capito').click()
    ok(pg.evaluate("() => (imp().aiutiVisti || []).includes('paiavanzate')"), 'chiuso con «Ho capito», il tutorial risulta visto (non torna alla prossima apertura)')

    # 1b (21/12, SCOUT 15 punto 4): «Ordine» fuori da Avanzate, subito sotto «Data esame», visibile senza aprire nulla, a 360 px
    o = pg.evaluate("""() => { const d = document.querySelector('.pai-riga-data'), r = d && d.nextElementSibling, s = r && r.querySelector('select');
      const b = s && s.getBoundingClientRect(); return { eti: r ? r.textContent.slice(0, 6) : '', fuori: !!s && !!s.closest('details'), vis: !!s && s.getClientRects().length > 0,
        dentro: !!b && b.left >= 0 && b.right <= 360, aperta: !!document.querySelector('details.pai-avanzate[open]') }; }""")
    ok(o['eti'] == 'Ordine' and not o['fuori'] and o['vis'] and o['dentro'] and not o['aperta'], '«Ordine» sotto «Data esame», visibile con Avanzate chiusa, dentro i 360 px (%s)' % o)
    if os.environ.get('IMC_FOTO'): pg.locator('.pai-riga-data').scroll_into_view_if_needed(); pg.screenshot(path=os.path.join(os.environ['IMC_FOTO'], 'ordine_fuori_360.png'))
    # 2. «Avanzate» aperta: al massimo 7 impostazioni visibili insieme
    pg.locator('details.pai-avanzate > summary').click()
    vis = pg.evaluate(VISIBILI)
    ok(len(vis) <= 7, '«Avanzate» aperta mostra %d impostazioni (tetto 7): %s' % (len(vis), vis))
    ok('Profondità dell’indice' not in vis, 'profondità dell’indice piegata nella riga «Indice e AI»')

    # 3. la riga piegata dice lo stato dell'AI e lo segue
    ai = pg.locator('details.pai-indice label:has-text("Mappa gli argomenti") input[type=checkbox]')
    som = pg.evaluate(SOMMARIO)
    acceso = ai.is_checked()
    ok(som.startswith('Indice e AI · ') and (('mappa con l’AI' in som) == acceso), 'la riga chiusa dice lo stato dell’AI: «%s» (casella %s)' % (som, 'accesa' if acceso else 'spenta'))
    pg.locator('details.pai-indice > summary').click()
    vis2 = pg.evaluate(VISIBILI)
    ok('Profondità dell’indice' in vis2 and 'checkbox' in vis2, 'aperta la riga: profondità e casella AI raggiungibili (%s)' % vis2)
    if ai.is_enabled():
        ai.click(); som2 = pg.evaluate(SOMMARIO)
        ok(som2 != som and (('mappa con l’AI' in som2) == ai.is_checked()), 'cambiata la casella la riga si aggiorna: «%s»' % som2)
    else:
        ok('senza AI' in som, 'senza fornitore AI la riga dice «senza AI»: «%s»' % som)

    # 4. niente scorrimento orizzontale nel foglio a 360 px
    fuori = pg.evaluate("() => [...document.querySelectorAll('.foglio *')].filter(e => e.getClientRects().length && e.getBoundingClientRect().right > innerWidth + 0.5).length")
    ok(fuori == 0, 'nessun elemento del foglio oltre il bordo destro a 360 px (%d)' % fuori)

    # 5. il questionario del profilo resta dentro lo schermo (prima metà della scheda U-188)
    pg.evaluate("() => { PianiAI.chiediProfilo(true); }")
    pg.wait_for_function("() => /Domanda 1 di/.test(document.body.textContent)", timeout=10000)
    q = pg.evaluate("""() => { const f = [...document.querySelectorAll('.foglio')].pop();
      return [...f.querySelectorAll('button, select, input')].filter(e => e.getClientRects().length).map(e => { const r = e.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.right)]; }); }""")
    ok(q and all(l >= 0 and r <= 360 for l, r in q), 'questionario: %d comandi, tutti tra x = 0 e 360' % len(q))

    ok(not pagina_err, 'nessun errore di pagina %s' % pagina_err[:2])
    b.close()

srv.shutdown()
print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK')
sys.exit(1 if err else 0)
