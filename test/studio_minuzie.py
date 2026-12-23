"""Tre correzioni piccole di Studio e dei dati (22/12/2026, trovate da C dopo il voto d'esame), build vera a 360 px:
- M1 finiti tutti i piani, «Piano» apre l'ultimo finito, non il primo (con un piano ancora in corso, apre quello);
- M2 «Crea piano» con una data d'esame passata, o di oggi, lo dice: prima rispondeva «Le ore non bastano» e proponeva di togliere unità;
- M3 «I miei dati»: mai più di 5 azioni, anche quando compare «Chiedi protezione»; «Prendi da Claude» sta nel menu «Importa backup ▾». Rete chiusa, dati sintetici."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, chiudi_rete
srv, BASE = servi(); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
PIANO = """([id, titolo, da, a]) => { const o = oggi(), k = 'B~' + id + '~U1~L1', gg = [da, a].map((n, i) => ({ data: ymd(piuGiorni(o, n)), voci: [{ k: k + '-' + (i + 1), t: titolo + ' · L1 Comprensione (' + (i + 1) + '/2)', uid: 'U1', livelloCognitivo: 1, min: 40 }] }));
  PianiAI.salvaPiano({ formato: 'pacchetto-studio', tipo: 'piano', id: 'ai-' + id, titolo, giorni: gg, unita: [{ uid: 'U1', titolo, prereq: [], densita: 3, minutiBase: 80, concettiChiave: [] }],
    vincoliAI: { materiaCodice: 'B', archetipo: 'scienze_sperimentali', sorgentiDriveIds: [], dataTarget: ymd(piuGiorni(o, a + 1)), livelloPartenza: 'da_zero', livelloObiettivo: 4, finestreSettimanali: [], maxOreGiorno: 3 } }); }"""
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); chiudi_rete(ctx, forza=True)
    ctx.add_init_script("Object.defineProperty(navigator, 'storage', { value: { estimate: async () => ({ usage: 1e6, quota: 1e9 }), persisted: async () => false, persist: async () => true } });")
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); pg.goto(ruolo_url(BASE + 'index.html', 'ospite')); pg.wait_for_selector('.tabbar'); pg.evaluate("() => Studio.pronto()")
    def nome():
        pg.evaluate("() => { UI.studioPiano = ''; vaiStudio('piano'); }"); pg.wait_for_selector('.piano-testa'); return pg.locator('.piano-nome').first.inner_text().split('\n')[0].strip()
    for x in (['vecchio', 'Istologia', -90, -60], ['ultimo', 'Microeconomics', -50, -10], ['medio', 'Storia moderna', -80, -30]): pg.evaluate(PIANO, x)
    n = nome(); ok(n == 'Microeconomics', 'M1 tutti finiti: si apre l’ultimo finito (%s)' % n)
    pg.evaluate(PIANO, ['vivo', 'Fisiologia', -5, 20]); n = nome(); ok(n == 'Fisiologia', 'M1 con un piano in corso si apre quello (%s)' % n)

    pg.evaluate("() => localStorage.setItem('imc-profilo-bio', JSON.stringify({ cronotipo: 'intermedio', oreSonnoMedie: '7-9', bloccoMin: 45 }))")
    def crea(giorni):
        pg.evaluate("() => { document.querySelectorAll('dialog, .visore, .foglio-sfondo').forEach(x => x.remove()); document.querySelectorAll('#avvisi .avviso').forEach(x => x.remove()); PianiAI.apri(false); }")
        d = pg.locator('dialog[open] input[type=date]').last; d.wait_for(); d.fill(pg.evaluate("n => ymd(piuGiorni(oggi(), n))", giorni))
        blk = pg.locator('.pai-materia').first; sel = blk.locator('.campo-materia select'); sel.select_option('__nuova__') if sel.count() else None; blk.locator('input.campo-materia-nuova').fill('Farmacologia')
        pg.evaluate("() => document.querySelectorAll('dialog[open] details').forEach(d => { d.open = true; })"); blk.locator('textarea[aria-label="Indice del libro"]').fill('Capitolo 1. Farmacocinetica 1\nCapitolo 2. Farmacodinamica 20\nCapitolo 3. Antibiotici 40')
        pg.locator('.foglio-testa button.forte', has_text='Crea').last.click(); pg.wait_for_selector('#avvisi .avviso, dialog[open] .pai-scala, dialog[open] .prof-passo')
        return pg.evaluate("() => [[...document.querySelectorAll('#avvisi .avviso')].map(x => x.textContent).join(' '), document.querySelectorAll('.pai-scala').length]")
    for g, parola in ((-3, 'già passata'), (0, 'è oggi'), (1, 'è domani'), (2, 'è fra 2 giorni')):
        r = crea(g); ok(parola in r[0] and 'fra almeno 3 giorni' in r[0] and not r[1], 'M2 data a %d giorni: lo dice, senza la scala delle ore (%s)' % (g, r)); ok(('Vai al ripasso' in r[0]) == (g >= 0), 'M2 data a %d giorni: %s' % (g, 'offre «Vai al ripasso»' if g >= 0 else 'nessun ripasso per un esame passato'))
    pg.locator('.avviso-azione', has_text='Vai al ripasso').click(); pg.wait_for_function("() => !document.querySelector('.pai-materia') && UI.scheda === (studioNuovo() ? 'oggi' : 'studio') && (studioNuovo() || UI.studioVista === 'carte')"); ok(pg.locator('.pai-materia').count() == 0, 'M2 «Vai al ripasso» chiude il modulo e porta al ripasso')
    pg.evaluate("() => document.querySelectorAll('dialog, .visore, .foglio-sfondo').forEach(x => x.remove())")

    pg.evaluate("UI.altroSez = 'dati'; vai('altro'); 0"); pg.wait_for_selector('.spazio button:has-text("Chiedi protezione")')
    SEZ = "[...document.querySelectorAll('section.card')].find(s => /Esporta backup/.test(s.textContent))"
    r = pg.evaluate("() => { const s = " + SEZ + "; return [...s.querySelectorAll('.bottoni button')].map(b => b.textContent.trim()); }"); ok(len(r) <= 5 and 'Chiedi protezione' in r, 'M3 con «Chiedi protezione» le azioni sono %d: %s' % (len(r), r))
    m = pg.get_by_role('button', name='Importa backup'); m.click(); v = pg.locator('.tendina-menu [role=menuitem]').all_inner_texts(); ok(v == ['Da un backup', 'Prendi da Claude'], 'M3 «Importa backup ▾» ha i due modi (%s)' % v)
    q = pg.evaluate("() => { const s = " + SEZ + ", r = [...s.querySelectorAll('.bottoni button')].map(b => b.getBoundingClientRect()); return [document.documentElement.scrollWidth <= innerWidth, Math.min(...r.map(x => x.height)), r.every(x => x.right <= innerWidth)]; }"); ok(q[0] and q[1] >= 40 and q[2], 'M3 a 360 px niente scorrimento laterale, tasti ≥ 40 px (%s)' % q)
    q = m.evaluate("b => { const f = b.querySelector('svg').getBoundingClientRect(), r = b.getBoundingClientRect(); return f.top >= r.top && f.bottom <= r.bottom && Math.abs((f.top + f.bottom) - (r.top + r.bottom)) < 4; }"); ok(q, 'M3 la freccia del menu sta dentro il tasto, sulla riga del testo')
    if os.environ.get('IMC_FOTO'): m.scroll_into_view_if_needed(); pg.screenshot(path=os.environ['IMC_FOTO'])
    b.close()
print('\n' + ('TUTTO OK' if not err else '%d FALLITI: %s' % (len(err), err)))
raise SystemExit(1 if err else 0)
