"""L-C (21/12/2026, ruolo C; utente via B: «approva tutto»). Biblioteca › Vista › «Lezioni»: le lezioni create in Claude e arrivate
con la sync, nella PWA e nell'artefatto. Per ognuna libro, pagine, concetto, «schermata x di y» e data; un tocco la riprende
(Lezione.apri, come «Riprendi la lezione»); tieni premuto = Riprendi / Dall'inizio / Ascolta / Apri il libro (⭐ tasti multifunzione).
Una lezione con parti vuote dice «Da completare in Claude» (regola L-B) e la PWA non chiama l'AI. Vuoto: dove si creano.
Il Cestino è uscito da biblioteca-pagina.js nello stesso chunk (biblioteca-viste.js): deve restare identico (apri, ripristina).
4b (21/12, allineamento): Panoramica → «Lezioni di questo libro (n)» → vista filtrata; «Cerca…» filtra anche le lezioni.
Chromium 360 px, nessuna rete (chiudi_rete), IA contata; due lezioni di due materie e due lingue (statistica EN, anatomia IT)."""
import os, subprocess, time
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url, MASCOTTE_SPENTA, attesa

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True)
srv, BASE = servi()
srvA, BASE_A = servi(os.path.join(RAD, 'dist-artefatto'))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

T = int(time.time() * 1000)
D = lambda q, g: dict(q=q, opts=[g, 'altro', 'nessuno', 'tutti'], giusta=g, spieg='[p. 1].', esiti=[])
LZ_EN = dict(id='lz-bib-en', type='lezione', v=1, fileId='lib-lc-en', pagine=[1, 2, 3], titolo='Distribuzioni', livello='media', pos=1, updatedAt=T - 86_400_000,
  schermate=[dict(concetto='Sampling distribution', pagine=[1], testo='Una statistica varia tra i campioni [p. 1].', livello='media', domande=[D('Che cosa varia?', 'La statistica')]),
             dict(concetto='Central limit theorem', pagine=[2], testo='La media tende a una normale [p. 2].', livello='media', domande=[]),
             dict(concetto='Standard error', pagine=[3], testo='', livello='media', domande=[])])
LZ_IT = dict(id='lz-bib-it', type='lezione', v=1, fileId='lib-lc-it', pagine=[40, 41], titolo='Plesso brachiale', livello='media', pos=0, updatedAt=T - 3_600_000,
  schermate=[dict(concetto='Origine del plesso', pagine=[40], testo='Nasce dalle radici da C5 a T1 [p. 40].', livello='media', domande=[D('Da quali radici?', 'C5-T1')]),
             dict(concetto='Fasci', pagine=[41], testo='Tre fasci attorno all\'arteria ascellare [p. 41].', livello='media', domande=[])])
LIBRI = """() => { document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove());
  Stato.salva({ id: 'lib-lc-en', type: 'libro', updatedAt: 0, nome: 'Statistics sample', materia: 'Statistics', fonte: 'auto', mappa: null, pdf: [{ nome: 'stat.pdf', id: 'drv-lc-en', pagine: 3 }] }, true);
  Stato.salva({ id: 'lib-lc-it', type: 'libro', updatedAt: 0, nome: 'Anatomia', materia: 'Anatomia', fonte: 'auto', mappa: null, pdf: [{ nome: 'anat.pdf', id: 'drv-lc-it', pagine: 60 },
    { nome: 'anat-2.pdf', id: 'drv-lc-it2', pagine: 20 }] }, true); }"""
# id come in Claude (Lezione.idDi: fonte + pagine), così Lezione.apri trova la lezione arrivata con la sync
METTI = """async rs => { await caricaChunk('lezione.js', () => typeof Lezione !== 'undefined');
  rs.forEach(r => { r = JSON.parse(JSON.stringify(r)); r.id = Lezione.idDi(r.fileId, r.pagine); const t = r.updatedAt; Stato.salva(r, true); Stato.rec.get(r.id).updatedAt = t; }); }"""
CONTA = """() => { window.__ia = 0; const t = IA.testo, c = IA.chiedi; IA.testo = (...a) => { window.__ia++; return t(...a); }; IA.chiedi = (...a) => { window.__ia++; return c(...a); }; }"""

def vista(pg, nome):
    # dal dettaglio di un libro si torna all'elenco (a 360 px il dettaglio copre il menu «Vista»)
    pg.evaluate("() => { document.querySelectorAll('dialog[open]').forEach(d => d.close()); if (typeof BibliotecaPagina !== 'undefined') BibliotecaPagina.stato.libro = ''; vai('biblioteca'); }")
    pg.wait_for_selector('.bv-viste'); pg.locator('.bv-viste').click()
    voci = [v.strip() for v in pg.locator('.tendina-menu button').all_inner_texts()]
    pg.locator('.tendina-menu button', has_text=nome).click()
    pg.wait_for_selector('section.bib-centro[aria-label="%s"]' % nome)
    return voci
def righe(pg):
    return pg.evaluate("() => [...document.querySelectorAll('section[aria-label=\"Lezioni\"] .bib-apri')].map(b => b.innerText.replace(/\\s+/g, ' ').trim())")
def menu(pg, loc):
    pg.wait_for_function("() => performance.now() - lungoAppena > 650")
    loc.click(button='right'); pg.wait_for_selector('.lungo-menu .lungo-voce')
    pg.wait_for_function("() => performance.now() - lungoAppena > 520")
    return pg.evaluate("() => [...document.querySelectorAll('.lungo-menu .lungo-voce')].map(b => [b.querySelector('.lungo-t').textContent, b.classList.contains('pericolo')])")
def chiudi(pg):
    pg.evaluate("() => [...document.querySelectorAll('dialog.visore')].forEach(d => d.querySelector('.visore-testa .btn-testo')?.click())")
    pg.evaluate("() => document.querySelectorAll('dialog[open]').forEach(d => d.close())")
    pg.wait_for_function("() => !document.querySelector('dialog.visore[open]')")

with sync_playwright() as p:
    br = p.chromium.launch()
    ctx = br.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    chiudi_rete(ctx, forza=True); ctx.add_init_script(MASCOTTE_SPENTA)
    pg = ctx.new_page(); perr = []; pg.on('pageerror', lambda e: perr.append(str(e)))
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => { ['imc-groq-chiave', 'imc-gemini-chiave'].forEach(k => localStorage.removeItem(k)); }")
    pg.evaluate(LIBRI); pg.evaluate(CONTA)

    # ---- 1. vuoto: la vista c'è con 0 e dice dove si creano ----
    voci = vista(pg, 'Lezioni')
    i = voci.index('Lezioni · 0') if 'Lezioni · 0' in voci else -9; ok(i > 0 and voci[i + 1].startswith('Nel cestino') and len(voci) == i + 2, '1 menu Vista: «Lezioni · 0» subito prima di «Nel cestino», in fondo (%s)' % voci)
    ok('Le lezioni si creano in Claude, dal libro' in pg.locator('section[aria-label="Lezioni"]').inner_text(), '1 vuoto: una riga dice dove si creano')

    # ---- 2. due lezioni arrivate con la sync: righe, ordine, avanzamento, «Da completare in Claude» ----
    pg.evaluate(METTI, [LZ_EN, LZ_IT])
    voci = vista(pg, 'Lezioni')
    ok('Lezioni · 2' in voci, '2 il menu conta 2 lezioni')
    r = righe(pg)
    ok(len(r) == 2 and r[0].startswith('Plesso brachiale') and r[1].startswith('Distribuzioni'), '2 le più recenti prima (%s)' % r)
    ok('Origine del plesso' in r[0] and 'Anatomia' in r[0] and 'pp. 40–41' in r[0] and 'schermata 1 di 2' in r[0] and 'Da completare' not in r[0], '2 riga IT: concetto, libro, pagine, schermata 1 di 2 (%s)' % r[0])
    ok('Central limit theorem' in r[1] and 'Statistics sample' in r[1] and 'pp. 1–3' in r[1] and 'schermata 2 di 3' in r[1] and 'Da completare in Claude' in r[1], '2 riga EN: schermata 2 di 3, parte vuota → «Da completare in Claude» (%s)' % r[1])
    data = pg.evaluate("t => new Date(t).toLocaleDateString('it')", LZ_IT['updatedAt'])   # la data della lezione (un'ora fa), non oggi: tra le 00:00 e le 01:00 è ieri
    ok(data in r[0], '2 la data dell\'ultimo aggiornamento (%s)' % data)
    sw = "() => { const e = document.querySelector('.pagina.bib'); return e.scrollWidth > e.clientWidth + 1; }"
    ok(not pg.evaluate(sw), '2 a 360 px la pagina non scorre di lato')
    ok(pg.evaluate("() => [...document.querySelectorAll('section[aria-label=\"Lezioni\"] .bib-apri')].every(b => b.getBoundingClientRect().height >= 44)"), '2 righe toccabili (≥ 44 px)')
    pg.screenshot(path=os.path.join(RAD, 'test', 'lezioni-biblioteca-360.png'))

    # ---- 3. tocco = riprende dove era (schermata 2), senza AI ----
    pg.locator('section[aria-label="Lezioni"] .bib-apri', has_text='Distribuzioni').click()
    ok(attesa(lambda: pg.wait_for_function("() => /Concetto 2 di 3/.test(document.querySelector('.lz-pos')?.textContent || '')", timeout=10000)), '3 il tocco riprende la lezione alla schermata 2 di 3')
    ok(pg.evaluate("() => window.__ia") == 0, '3 nessuna chiamata AI nella PWA (%d)' % pg.evaluate("() => window.__ia"))
    chiudi(pg)

    # ---- 4. tieni premuto: 4 voci; «Dall'inizio» riparte da 1; «Apri il libro» apre il dettaglio ----
    vista(pg, 'Lezioni')
    v = menu(pg, pg.locator('section[aria-label="Lezioni"] .bib-apri', has_text='Distribuzioni'))
    ok([x[0] for x in v] == ['Riprendi', 'Dall\'inizio', 'Ascolta', 'Apri il libro'] and not any(x[1] for x in v), '4 tieni premuto: Riprendi · Dall\'inizio · Ascolta · Apri il libro (%s)' % v)
    pg.locator('.lungo-menu .lungo-voce', has_text='Dall\'inizio').click()
    ok(attesa(lambda: pg.wait_for_function("() => /Concetto 1 di 3/.test(document.querySelector('.lz-pos')?.textContent || '')", timeout=10000)), '4 «Dall\'inizio» riparte dalla schermata 1')
    chiudi(pg)
    vista(pg, 'Lezioni')
    menu(pg, pg.locator('section[aria-label="Lezioni"] .bib-apri', has_text='Plesso'))
    pg.locator('.lungo-menu .lungo-voce', has_text='Apri il libro').click()
    ok(attesa(lambda: pg.wait_for_selector('section.bib-dettaglio[aria-label="Dettaglio di Anatomia"]', timeout=5000)), '4 «Apri il libro» apre il dettaglio del libro')
    ok(pg.evaluate("() => window.__ia") == 0, '4 sempre 0 chiamate AI')

    # ---- 4b. allineamento (21/12, ok utente): Panoramica → «Lezioni di questo libro (n)» → vista filtrata; «Cerca…» filtra le lezioni ----
    ok(pg.locator('.bib-scheda', has_text='1 lezione creata in Claude').locator('button', has_text='Lezioni di questo libro (1)').count() == 1, '4b Panoramica di Anatomia: scheda Lezioni con «Lezioni di questo libro (1)»')
    ok(pg.evaluate("() => BibliotecaUI.lezioniDi({ id: 'lib-senza-lezioni' }, () => 0)") is None, '4b un libro senza lezioni non ha la riga')
    pg.locator('.bib-scheda button', has_text='Lezioni di questo libro').click()
    pg.wait_for_selector('section.bib-centro[aria-label="Lezioni"] .bib-apri')
    r = righe(pg); sez = pg.locator('section[aria-label="Lezioni"]').inner_text()
    ok(len(r) == 1 and r[0].startswith('Plesso brachiale') and 'Solo «Anatomia»' in sez and '1 lezione' in sez, '4b la riga apre la vista Lezioni filtrata sul libro (%s)' % r)
    pg.locator('input.bib-cerca[aria-label^="Cerca nella Biblioteca"]').fill('central limit')
    ok(attesa(lambda: pg.wait_for_function("() => document.querySelector('section[aria-label=\"Lezioni\"]').innerText.includes('Nessuna lezione trovata in questo libro per «central limit»')", timeout=4000)), '4b col filtro sul libro, «Cerca…» dice che manca in questo libro, non ovunque')
    pg.locator('input.bib-cerca[aria-label^="Cerca nella Biblioteca"]').fill('')
    attesa(lambda: pg.wait_for_function("() => document.querySelectorAll('section[aria-label=\"Lezioni\"] .bib-apri').length === 1", timeout=4000))
    pg.locator('section[aria-label="Lezioni"] button', has_text='Tutte le lezioni').click()
    ok(attesa(lambda: pg.wait_for_function("() => document.querySelectorAll('section[aria-label=\"Lezioni\"] .bib-apri').length === 2", timeout=4000)), '4b «Tutte le lezioni» toglie il filtro')
    cerca = pg.locator('input.bib-cerca[aria-label^="Cerca nella Biblioteca"]')
    def cerca_righe(t, n):   # il centro si ridisegna dopo il caricamento del chunk: si aspetta il numero di righe, non un tempo fisso
        cerca.fill(t); attesa(lambda: pg.wait_for_function("n => document.querySelectorAll('section[aria-label=\"Lezioni\"] .bib-apri').length === n", arg=n, timeout=4000)); return righe(pg)
    r = cerca_righe('central limit', 1)
    ok(len(r) == 1 and r[0].startswith('Distribuzioni'), '4b «Cerca…» trova per concetto (EN) (%s)' % r)
    r = cerca_righe('anatomia', 1)
    ok(len(r) == 1 and r[0].startswith('Plesso'), '4b «Cerca…» trova per libro (IT) (%s)' % r)
    r = cerca_righe('plesso brachiale', 1)
    ok(len(r) == 1 and r[0].startswith('Plesso'), '4b «Cerca…» trova per titolo (%s)' % r)
    r = cerca_righe('zzzz', 0)
    ok(not r and 'Nessuna lezione trovata per «zzzz»' in pg.locator('section[aria-label="Lezioni"]').inner_text(), '4b «Cerca…» senza risultati lo dice')
    r = cerca_righe('', 2)
    ok(len(r) == 2, '4b «Cerca…» vuoto: di nuovo tutte')
    ok(not pg.evaluate(sw), '4b a 360 px la pagina non scorre di lato')

    # ---- 5. Cestino identico: aprirlo, ripristinare un PDF e un libro intero ----
    pg.evaluate("""() => { const l = Stato.prendi('lib-lc-it'); const p = l.pdf[1]; Stato.salva({ ...l, pdf: [l.pdf[0]], pdfCestino: [{ ...p, via: Date.now() }] }, true);
      Stato.salva({ id: 'lib-lc-via', type: 'libro', updatedAt: 0, nome: 'Vecchio atlante', materia: 'Anatomia', fonte: 'auto', mappa: null, deleted: true, pdf: [{ nome: 'atl.pdf', id: 'drv-lc-v', pagine: 9 }] }, true); }""")
    voci = vista(pg, 'Nel cestino')
    ok('Nel cestino · 2' in voci, '5 il menu conta 2 elementi nel cestino (%s)' % voci)
    c = pg.locator('section[aria-label="Nel cestino"]').inner_text()
    ok('Vecchio atlante' in c and 'Libro intero' in c and 'anat-2.pdf' in c and 'su Drive' in c and 'Elimina per sempre' in c, '5 il Cestino elenca libro intero e PDF come prima')
    pg.locator('section[aria-label="Nel cestino"] button[aria-label="Ripristina anat-2.pdf"]').click()
    ok(attesa(lambda: pg.wait_for_function("() => Stato.prendi('lib-lc-it').pdf.length === 2 && !(Stato.prendi('lib-lc-it').pdfCestino || []).length", timeout=4000)), '5 «Ripristina» rimette il PDF nel suo libro')
    pg.wait_for_selector('section[aria-label="Nel cestino"]')
    pg.locator('section[aria-label="Nel cestino"] button[aria-label="Ripristina il libro Vecchio atlante"]').click()
    ok(attesa(lambda: pg.wait_for_function("() => !Stato.prendi('lib-lc-via').deleted", timeout=4000)), '5 «Ripristina» rimette il libro intero')
    ok(attesa(lambda: pg.wait_for_function("() => /Il cestino è vuoto/.test(document.querySelector('section[aria-label=\"Nel cestino\"]')?.innerText || '')", timeout=4000)), '5 il cestino si svuota e lo dice')
    ok(not perr, 'PWA: nessun errore JS (%s)' % perr[:2])
    ctx.close()

    # ---- 6. artefatto (Claude): stessa vista, stesse righe ----
    ctx = br.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    chiudi_rete(ctx, forza=True); ctx.add_init_script(MASCOTTE_SPENTA)
    pg = ctx.new_page(); perr = []; pg.on('pageerror', lambda e: perr.append(str(e)))
    pg.goto(BASE_A + 'index.html'); pg.wait_for_selector('.tabbar'); pg.wait_for_function("() => IN_ARTEFATTO")
    pg.evaluate(LIBRI); pg.evaluate(METTI, [LZ_EN, LZ_IT])
    vista(pg, 'Lezioni')
    r = righe(pg)
    ok(len(r) == 2 and 'schermata 2 di 3' in r[1] and 'Da completare' in r[1] and 'in Claude' not in r[1], '6 artefatto: le stesse 2 righe, e qui «Da completare» senza «in Claude»: ci sei già (%s)' % r)
    ok(not perr, 'artefatto: nessun errore JS (%s)' % perr[:2])
    br.close()

print('ERRORI: %d' % len(err) if err else 'TUTTO OK')
raise SystemExit(1 if err else 0)
