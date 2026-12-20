"""Tetto analitico per persona (18/12, scouting docs/scouting/2026-12-18-tetto-analitico-persona.md, strada B scelta dall'utente).
Ogni piano rispetta il suo tetto di studio analitico (L1 lezione + L3 quiz elaborativi, 230 min al livello 3), ma la persona no:
con più materie la somma del giorno lo supera (dati veri: ~490 min con 3 materie). Si AVVISA, non si taglia; decide l'utente.
Tre materie di aree diverse, indici in italiano e in inglese (nessuna fonte reale), stessa data, gradino 3 «giornata intera»:
1) PianiAI.carico(): soglia = tetto analitico del livello più alto dei piani (150 al livello 2, 230 al 3); giorni oltre soglia = somma L1+L3 dei piani attivi per giorno (stesso conto del test);
2) nessun minuto tolto: lo studio dei piani resta quello creato (l'avviso non cambia i piani);
3) Studio › Piano: riga «Studio impegnativo oltre … in N giorni … il più pesante …», «È un riferimento, non un limite», «dormire 7–9 ore»;
4) «Tieni così» la nasconde e resta nascosta al ridisegno; se il carico cambia torna;
5) «Ore e livello» apre il foglio delle ore del piano;
6) una materia sola con poche ore: nessun avviso. 7) 360 px senza scorrimento laterale, nessun errore JS.
8) 19/12 (allineamento b): in Oggi, dentro il riepilogo sotto le tessere (Oggi a 3 elementi, 19/12), una riga solo se OGGI è oltre soglia («Vedi il piano» porta all'avviso);
   «Tieni così» la nasconde anche lì; con una materia sola niente riga.
9) 19/12 (allineamento a): appena creati i piani si arriva sul giorno di oggi e l'avviso resta sopra lo schermo: l'avviso di «Piani creati»
   dice lo studio impegnativo oltre soglia e «Vedi l'avviso» lo porta sullo schermo; con una materia sola niente."""
import os, sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, attesa

srv, BASE = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', 'dist')))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

INDICE = lambda n, t, passo: '\n'.join('%d %s %d ..... %d' % (i + 1, t, i + 1, 1 + i * passo) for i in range(n))
TRE = [('Biologia TP', INDICE(30, 'Cellula e tessuti', 14)),
       ('Chimica TP', INDICE(45, 'Legame e reazioni', 12)),
       ('Physics TP', INDICE(40, 'Mechanics and waves chapter', 12))]
UNA = [('Storia TP', INDICE(6, 'Età moderna e rivoluzioni', 10))]
PROFILO = "() => localStorage.setItem('imc-profilo-bio', JSON.stringify({ cronotipo: 'intermedio', oreSonnoMedie: '7-9', bloccoMin: 45 }))"
# lo stesso conto di PianiAI.carico(), scritto qui a parte: somma per giorno di L1+L3 (non ripassi, non offloading) dei piani AI attivi
SOMMA = """() => { const oggi = ymd(new Date()), m = {};
  for (const p of Studio.pianiAttivi().filter(p => p.origine === 'ai_neuro')) for (const g of p.giorni) for (const v of g.voci)
    if ((v.livelloCognitivo === 1 || v.livelloCognitivo === 3) && !v.isRipassoFSRS && !v.isOffloading && v.min) { const d = Studio.dataVoce(v, g, p.id); if (d >= oggi) m[d] = (m[d] || 0) + v.min; }
  return m; }"""
MINUTI = "() => Studio.pkPiani().filter(p => p.origine === 'ai_neuro').map(p => p.giorni.reduce((s, g) => s + g.voci.reduce((t, v) => t + (v.min || 0), 0), 0))"

def crea(pg, materie, ore, gradino=None):
    pg.evaluate("() => { PianiAI.apri(false); }"); pg.wait_for_selector('.pai-base .prof-riga')
    for _ in range(len(materie) - 1): pg.locator('button.pai-piu').click()
    for i, (nome, ind) in enumerate(materie):
        blk = pg.locator('.pai-materia').nth(i); sel = blk.locator('.campo-materia select')
        if sel.count(): sel.select_option('__nuova__')
        blk.locator('input.campo-materia-nuova').fill(nome)
        blk.locator('textarea[aria-label="Indice del libro"]').fill(ind)
    pg.locator('.pai-base input[aria-label="Ore al giorno"]').fill(str(ore))
    pg.locator('details.pai-avanzate > summary').click()
    ai = pg.locator('details.pai-avanzate label:has-text("Mappa gli argomenti") input[type=checkbox]')
    if ai.count() and ai.is_enabled() and ai.is_checked(): ai.uncheck()
    pg.locator('details.pai-avanzate > summary').click()
    pg.locator('.foglio-testa button.forte', has_text='Crea').last.click()
    pg.wait_for_function("() => document.querySelector('.pai-scala') || (!document.querySelector('.pai-base') && UI.studioPiano)", timeout=120000)
    if pg.locator('.pai-scala').count():
        g = pg.locator('.pai-gradino').filter(has=pg.locator('.pai-g-num', has_text=str(gradino))) if gradino else pg.locator('.pai-gradino')
        g.first.click()
    pg.wait_for_function("() => !document.querySelector('.pai-base') && UI.studioPiano", timeout=120000)

def apri_piano(pg):
    pg.evaluate("() => { document.querySelectorAll('.foglio-sfondo[open], .visore').forEach(x => x.close ? x.close() : x.remove()); vaiStudio('piano'); }")
    pg.wait_for_selector('button[aria-label="Prepara la giornata"]', timeout=10000)   # la riga del piano AI, dove sta l'avviso

TOAST = "() => [...document.querySelectorAll('.avviso')].map(a => a.innerText.replace(/\\u00a0/g, ' ')).join(' | ')"
OGGI = "() => { vai('oggi'); const r = document.querySelector('.pai-carico-oggi'); return r ? r.innerText.replace(/\u00a0/g, ' ') : ''; }"
with sync_playwright() as p:
    b = p.chromium.launch()
    for caso in ('tre', 'una'):
        ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block')
        chiudi_rete(ctx, forza=True)
        pg = ctx.new_page(); errors = []
        pg.on('pageerror', lambda e: errors.append(str(e)))
        pg.goto(BASE + 'index.html'); pg.wait_for_function("() => typeof PianiAI !== 'undefined'")
        pg.evaluate(PROFILO)
        if caso == 'tre':
            crea(pg, TRE, 3, gradino=3)   # come il caso dell'utente: dal gradino 3 ogni materia usa la giornata intera
            t9 = pg.evaluate(TOAST); sog9 = pg.evaluate("() => durata(PianiAI.carico().soglia).trim()")
            ok('studio impegnativo oltre ' + sog9 in t9 and 'Vedi l’avviso' in t9, '9 l’avviso di creazione dice il carico oltre soglia (%r)' % t9[-160:])
            pg.locator('.avviso button', has_text='Vedi l’avviso').first.click()
            ok(attesa(lambda: pg.wait_for_function("() => { const e = document.querySelector('.pai-carico'); if (!e) return false; const b = e.getBoundingClientRect(); return b.top >= 0 && b.bottom <= innerHeight; }", timeout=5000)), '9 «Vedi l’avviso» porta l’avviso del carico sullo schermo')
            c = pg.evaluate("() => PianiAI.carico()"); somma = pg.evaluate(SOMMA)
            oltre = sorted((d, x) for d, x in somma.items() if x > c['soglia'])
            print('     soglia %d, giorni oltre %d, massimo %s' % (c['soglia'], len(c['giorni']), c['max']))
            tetto = pg.evaluate("() => Math.max(...Studio.pkPiani().filter(p => p.origine === 'ai_neuro').map(p => Pianificatore.configLivello(p.livelloIntensita).capSforzoAnaliticoMin))")
            ok(c['soglia'] == tetto and [list(x) for x in c['giorni']] == [list(x) for x in oltre] and len(oltre) >= 1,
               '1 carico per persona: soglia = tetto del livello dei piani (%d), giorni oltre = somma L1+L3 dei piani (%d giorni)' % (tetto, len(oltre)))
            ok(max(somma.values()) <= 3 * tetto and max(somma.values()) > tetto, '1 ogni piano resta al suo tetto, la somma no (max %d, tetto %d)' % (max(somma.values()), tetto))
            ok(c['max'] and c['max'][1] == max(x for _, x in oltre), '1 il più pesante è il massimo della somma (%s)' % c['max'])
            minuti = pg.evaluate(MINUTI)
            apri_piano(pg)
            ok(pg.evaluate(MINUTI) == minuti, '2 l’avviso non toglie minuti ai piani (%s)' % minuti)
            riga = pg.locator('.pai-carico').first
            ok(riga.count() == 1, '3 c’è l’avviso in Studio › Piano')
            t = riga.inner_text() if riga.count() else ''
            gg = c['max'][0] if c['max'] else '0000-00-00'
            sog = pg.evaluate("s => durata(s)", c['soglia'])
            ok(('oltre ' + sog) in t and ('in %d giorn' % len(oltre)) in t and (gg[8:10] + '/' + gg[5:7]) in t and 'riferimento, non un limite' in t and '7–9 ore' in t,
               '3 testo: soglia, giorni, il più pesante, riferimento, sonno (%r)' % t[:160])
            larga = pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth")
            ok(larga, '7 360 px senza scorrimento laterale')
            # 5) «Ore e livello» apre il foglio delle ore
            riga.locator('button', has_text='Ricalcola').click()   # voce 4c: il chip «Ore e livello» è «↻ Ricalcola…»
            pg.wait_for_selector('.foglio-sfondo[open]', timeout=10000)
            ok(pg.locator('.foglio-sfondo[open]').count() >= 1, '5 «Ore e livello» apre il foglio del piano')
            pg.keyboard.press('Escape'); pg.wait_for_function("() => !document.querySelector('.foglio-sfondo[open]')", timeout=5000)
            # 8) Oggi: la riga c'è solo se oggi è oltre soglia
            oggi = pg.evaluate("() => ymd(new Date())"); t8 = pg.evaluate(OGGI); di_oggi = dict(oltre).get(oggi)
            if di_oggi:
                ok(('Oggi ' + pg.evaluate("s => durata(s)", di_oggi)) in t8 and ('oltre ' + sog) in t8 and 'riferimento, non un limite' in t8,
                   '8 Oggi oltre soglia: riga nel riepilogo con minuti, soglia e «riferimento» (%r)' % t8)
                ok(pg.locator('.pai-carico-oggi').is_visible() and pg.evaluate("() => { const r = document.querySelector('.og-riepilogo > .pai-carico-oggi'), t = document.querySelector('.og-riepilogo .og-tessera'); return !!r && !!t && r.getBoundingClientRect().top > t.getBoundingClientRect().bottom && r.getBoundingClientRect().width > 3 * t.getBoundingClientRect().width; }"),
                   '8 la riga si vede subito, sotto il riepilogo (niente riquadro nuovo, niente riquadro piegato da aprire)')
                ok(pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth"), '8 Oggi a 360 px senza scorrimento laterale')
                pg.locator('.pai-carico-oggi button', has_text='Vedi il piano').click()
                pg.wait_for_selector('.pai-carico', timeout=5000)
                ok(pg.locator('.pai-carico').count() == 1, '8 «Vedi il piano» porta all\'avviso con le scelte')
            else:
                ok(t8 == '', '8 oggi non è oltre soglia: niente riga in Oggi (%r)' % t8)
            # 4) «Tieni così»
            apri_piano(pg)
            pg.locator('.pai-carico button', has_text='Tieni così').first.click()
            pg.wait_for_function("() => !document.querySelector('.pai-carico')", timeout=5000)
            apri_piano(pg); pg.evaluate("() => disegna()")
            ok(pg.locator('.pai-carico').count() == 0, '4 «Tieni così» la nasconde anche al ridisegno')
            ok(pg.evaluate(OGGI) == '', '8 «Tieni così» nasconde anche la riga in Oggi')
            apri_piano(pg)
            pg.evaluate("() => { localStorage.setItem('imc-carico-ok', 'carico-di-prima'); disegna(); }")
            pg.wait_for_function("() => !!document.querySelector('.pai-carico')", timeout=5000)
            ok(pg.locator('.pai-carico').count() == 1, '4 con un carico diverso l’avviso torna')
        else:
            crea(pg, UNA, 2)
            ok('studio impegnativo' not in pg.evaluate(TOAST), '9 una materia, 2 h: l’avviso di creazione non parla di carico')
            c = pg.evaluate("() => PianiAI.carico()")
            apri_piano(pg)
            ok(not c['giorni'] and pg.locator('.pai-carico').count() == 0, '6 una materia, 2 h: nessun avviso (%s)' % c)
            ok(pg.evaluate(OGGI) == '', '8 una materia, 2 h: niente riga in Oggi')
        ok(not errors, '7 nessun errore di pagina [%s] (%s)' % (caso, errors[:2]))
        ctx.close()
    b.close()
srv.shutdown()
print('tetto per persona: %d controlli falliti' % len(err) if err else 'TUTTO OK tetto per persona')
sys.exit(1 if err else 0)
