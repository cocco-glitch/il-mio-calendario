"""N59 (26/12/2026, sì dell'utente: «il libro si apre sul posto», «sì, va bene la lista»): la Biblioteca a mappa (07-rami7biblioteca.ts), dietro l'interruttore. Dati finti.
Ogni riga della tabella di docs/scouting/un-solo-cervello/21-biblioteca.md si raggiunge toccando i tasti, come farebbe chi usa l'app:
- L1 spento: la pagina di sempre, il pezzo nuovo non si chiede; L2 cima: cartelle, senza cartella, quattro radici; oltre cinque cartelle le altre in «Altre»;
- L3 cartelle fino al quarto livello e ritorno; crea, rinomina, sposta, elimina; L4 ricerca di libri, cartelle e argomenti, che si aprono alla pagina;
- L5 fino a otto riquadri, poi la lista; il libro si apre sul posto, il tasto toccato non si sposta, titolo e «Leggi» in vista; L6 i sei rami e ciò che c'è dentro;
- L7 selezione: tutti, sposta, prepara, cestino, scelti non visibili; L8 preparazione per Claude, «Pronto»; L9 cestino, ripristino, «Annulla»;
- L10 stesse azioni con l'interruttore spento e acceso: stessi dati; L11 un salvataggio in sottofondo non sposta la pagina; L12 «Riprendi»; L13 trascinamento;
- L14 misure: 320 e 360 px, testo grande, due temi, iPad col pannello fermo e la riga evidenziata; L15 azioni della selezione mai sotto la barra, cestino leggibile, tasti da 44 px, nomi senza spazi a capo."""
import sys, json
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, chiudi_rete, attesa
from comune_rami import con_lato, di_lato
srv, BASE = servi(); err = []; LUNGO = 'Introduzione alla psicologia dello sviluppo e dell’elettroencefalografia applicata, seconda edizione'
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else ' -> %s' % (d,)))
    if not c: err.append(m)
DATI = """async ([acceso, lungo]) => { if (acceso) localStorage.setItem('imc-rami', '1'); else localStorage.removeItem('imc-rami');
  const L = (id, nome, materia, x = {}) => Stato.salva({ id, type: 'libro', updatedAt: 0, nome, materia, pdf: [{ id: 'drv-' + id, nome: nome + '.pdf', pagine: 120 }], fonte: 'auto', mappa: null, ...x }, true);
  L('a1', 'Atkinson e Hilgard', 'Psicologia', { indice: [{ capitolo: 'La memoria di lavoro', pagina: 12 }, { capitolo: 'Attenzione', pagina: 30 }], pdf: [{ id: 'drv-a1', nome: 'parte1.pdf', pagine: 60 }, { id: 'drv-a1b', nome: 'parte2.pdf', pagine: 60, segmentoDa: 61 }] });
  L('a2', 'Neuroscienze', 'Psicologia'); L('a3', lungo, 'Psicologia'); L('s1', 'Dispensa sparsa', '');
  for (let i = 1; i <= 12; i++) L('f' + i, 'Lecture ' + i, 'Fisica'); await Stato.scritto(); }"""
MALE = con_lato("""() => { const o = [], v = e => { const b = e.getBoundingClientRect(); return b.width && b.height ? b : null; }, m = document.querySelector('main');
  for (const e of m.querySelectorAll('.rm-bi button')) { const b = v(e); if (b && !e.closest('.bib-lista, .bib-scheda, .bib-intesta') && (b.width < 43.5 || b.height < 43.5)) o.push('piccolo ' + e.innerText.slice(0, 24) + ' ' + Math.round(b.width) + 'x' + Math.round(b.height)); }
  for (const e of m.querySelectorAll('.rm-bi *')) { const b = v(e); if (b && (b.right > innerWidth + 1 || b.left < -1)) o.push('fuori ' + e.className + ' ' + e.textContent.slice(0, 20)); }
  for (const e of m.querySelectorAll('.rm-bi :is(b, small, h2)')) if (e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).display !== 'inline') o.push('tagliato ' + e.textContent.slice(0, 24));
  const i = document.querySelector('.rm-ing').getBoundingClientRect(); if (i.right > innerWidth + 1) o.push('ingranaggio fuori'); return o; }""")
# i dati che contano: tutto tranne gli orari
REC = "() => JSON.stringify([...Stato.rec.values()].filter(r => /^(libro|cartella|posto)$/.test(r.type)).map(r => { const { updatedAt, nomeAt, padreAt, ...x } = r; return x; }).sort((a, b) => a.id < b.id ? -1 : 1), (k, v) => /^(via|dal|quando|al|.*At)$/.test(k) && typeof v === 'number' ? 0 : v)"
with sync_playwright() as p:
    b = p.chromium.launch()
    def apri(acceso=True, w=360, hh=780, **k):
        c = b.new_context(bypass_csp=True, viewport={'width': w, 'height': hh}, locale='it-IT', service_workers='block', reduced_motion='reduce', **k); chiudi_rete(c, forza=True); g = c.new_page(); g.set_default_timeout(9000); g.chiesti = []
        g.on('request', lambda r: g.chiesti.append(r.url.split('/')[-1].split('?')[0])); g.on('pageerror', lambda e: ok(False, 'nessun errore di pagina', str(e))); g.goto(ruolo_url(BASE + 'index.html', 'ospite')); g.wait_for_selector('.tabbar')
        g.evaluate(DATI, [acceso, LUNGO]); g.reload(); g.wait_for_selector('.tabbar'); g.evaluate("() => vai('biblioteca')"); g.wait_for_selector('.bib-cerca'); return g
    tit = lambda g: g.locator('.testata h1').inner_text()
    ids = lambda g, s='.rm-bc': [x for x in g.locator(s + ' [data-ogg]').evaluate_all('e => e.map(x => x.dataset.ogg)')]
    v = lambda g, k: g.locator('.rm-bi [data-v="%s"]' % k)
    # CI su WebKit, 26/12: i dati in memoria cambiano subito, la schermata si ridisegna a scrittura finita. Chi conta sullo schermo aspetta lo schermo, non i dati
    quanti = lambda g, sel, n: attesa(g.wait_for_function, "([s, n]) => document.querySelectorAll(s).length === n", arg=[sel, n])
    su = lambda g: g.locator('.testata .indietro').click()
    cart = lambda g, n: g.locator('.rm-bi [data-dest]', has_text=n).first.click()
    GUARDIA = '() => performance.now() - lungoAppena > 650'   # la guardia del doppio tocco (08-lungo.ts)
    def menu(g, t): g.wait_for_function(GUARDIA); g.locator('.lungo-menu button', has_text=t).first.click()
    voci = lambda g: g.locator('.lungo-menu .lungo-t').all_inner_texts()
    def chiudi_menu(g): g.keyboard.press('Escape'); g.wait_for_selector('.lungo-menu', state='detached'); g.wait_for_function(GUARDIA)

    g = apri(False); ok('biblioteca-rami.js' not in g.chiesti and g.locator('.bv').count() == 1 and g.locator('.rm-bi').count() == 0 and g.locator('.bib-riga, .bc-cart, [data-dest]').count() > 0, 'L1 spento: la pagina di sempre, il pezzo nuovo non si chiede', g.chiesti[-6:]); g.context.close()

    # ---- L2, L3 ----
    g = apri(); rad = g.locator('.rm-radici button').all_inner_texts()
    ok(rad == ['Tutti', 'Recenti', 'Preferiti', 'Cestino'] and g.locator('.rm-bi [data-dest]').count() == 2 and v(g, 'senza').count() == 1, 'L2 in cima: due cartelle, «Senza cartella», quattro radici', rad)
    v(g, 'senza').click(); ok(ids(g) == ['s1'], 'L2 «Senza cartella» ha il libro sparso', ids(g)); su(g)
    for k, n in (('libri', 16), ('recenti', 12), ('preferiti', 0)):
        v(g, 'v|' + k).click(); ok(len(ids(g)) == n, 'L2 «%s»: %d libri' % (k, n), ids(g))
        if k == 'libri':
            v(g, 'f|dispositivo').click(); d = len(ids(g)); v(g, 'f|drive').click(); ok((d, len(ids(g))) == (0, 16), 'L2 «Dove sono i file»: Dispositivo e Drive', d)
        su(g)
    ok(tit(g) == 'Biblioteca' and g.locator('.testata .indietro').count() == 0, 'L2 si torna in cima')
    madre = ''
    for i, n in enumerate(('Uno', 'Due', 'Tre', 'Quattro')):
        v(g, 'nuova').click(); g.locator('dialog[open] input').fill(n); g.locator('dialog[open] button', has_text='Crea').click(); g.wait_for_selector('.rm-bi [data-dest]:has-text("%s"), .rm-tes h2:has-text("%s")' % (n, n))
        if g.locator('.rm-tes h2').inner_text() != n: cart(g, n)
        ok(g.locator('.rm-tes h2').inner_text() == n and tit(g) == (madre or 'Biblioteca'), 'L3 livello %d: «%s» dentro «%s»' % (i + 1, n, madre or 'Biblioteca'), tit(g)); madre = n
    su(g); ok(g.locator('.rm-tes h2').inner_text() == 'Tre', 'L3 si risale di un livello'); cart(g, 'Quattro')
    g.locator('.rm-tes .tendina-btn').click(); g.locator('.tendina-menu button', has_text='Rinomina').click(); g.locator('dialog[open] input').fill('Ultima'); g.locator('dialog[open] button', has_text='Salva').click(); g.wait_for_selector('.rm-tes h2:has-text("Ultima")'); g.wait_for_selector('.bib-msg:has-text("Ultima")')
    # scrittura ferma mentre si elimina: chi intanto tocca «Biblioteca» resta in cima anche quando la scrittura finisce (prima veniva riportato nella cartella madre)
    g.evaluate("() => { const o = DB.salva, porta = new Promise(k => { window.__apri = () => { DB.salva = o; k(); }; }); DB.salva = async function (...a) { const r = await o.apply(DB, a); await porta; return r; }; }")
    g.locator('.rm-tes .tendina-btn').click(); t = g.locator('.tendina-menu button').all_inner_texts(); g.locator('.tendina-menu button', has_text='Elimina').click(); g.wait_for_function("() => document.querySelector('dialog[open]') || !Cartelle.tutte().some(c => c.nome === 'Ultima')")
    for _ in range(1 if g.locator('dialog[open]').count() else 0): g.locator('dialog[open] button', has_text='Elimina').first.click()
    g.wait_for_function("() => !Cartelle.tutte().some(c => c.nome === 'Ultima')"); ok(any('Sposta' in x for x in t), 'L3 «⋯»: rinomina, sposta, elimina', t)
    g.locator('.tabbar button', has_text='Biblioteca').click(); g.wait_for_selector('.rm-radici'); g.evaluate('() => __apri()'); g.wait_for_selector('.bib-msg:has-text("eliminata")'); ok(tit(g) == 'Biblioteca' and g.locator('.rm-radici').count() == 1, 'L3 dalla barra si riparte dalla cima, e ci si resta', tit(g))
    g.evaluate("async () => { for (const n of ['Alfa', 'Beta', 'Gamma', 'Delta']) await Stato.salva({ id: 'c-' + n, type: 'cartella', updatedAt: 1, nome: n }); BibliotecaPagina.monta(document.querySelector('.pagina.bib')); }")
    ok(quanti(g, '.rm-bi [data-dest]', 4) and v(g, 'altre').count() == 1, 'L2 molte cartelle: quattro e «Altre»', g.locator('.rm-bi [data-dest]').count()); v(g, 'altre').click(); ok(g.locator('.rm-bi [data-dest]').count() == 7, 'L2 «Altre» le mostra tutte'); su(g)

    # ---- L4 ricerca ----
    g.fill('.bib-cerca', 'memoria'); ok(ids(g) == ['a1'] and v(g, 'a|0').count() == 1 and g.evaluate("() => document.activeElement.matches('.bib-cerca')"), 'L4 un argomento: il libro, l’argomento, il cursore resta nel campo', ids(g))
    g.evaluate("() => { window.__a = []; window.apriLibroA0 = 1; caricaFontiStudio = () => { __a.push('fonti'); return new Promise(() => {}); }; }"); v(g, 'a|0').click(); ok(g.evaluate('() => __a.length') == 1, 'L4 l’argomento chiede il libro alla sua pagina')
    g.fill('.bib-cerca', 'gamma'); ok(ids(g) == ['c-Gamma'], 'L4 una cartella si trova per nome', ids(g)); g.fill('.bib-cerca', 'zzz'); ok('Niente con questo nome' in g.locator('.rm-bc').inner_text(), 'L4 niente trovato: lo dice'); g.fill('.bib-cerca', ''); ok(v(g, 'v|libri').count() == 1, 'L4 campo vuoto: di nuovo la cima'); g.context.close()

    # ---- L5, L6 ----
    g = apri(); cart(g, 'Psicologia'); ok(g.locator('.rm-gg .rm-b').count() == 3 and g.locator('.rm-ls').count() == 0, 'L5 tre libri: riquadri')
    v(g, 'a1').click(); ok(v(g, 'a1').get_attribute('aria-expanded') == 'true' and g.locator('.rm-pan .rm-nd b').all_inner_texts() == ['Argomenti', 'Crea', 'Mappa', 'Usato da', 'File', 'Gestisci'], 'L6 il libro si apre in sei rami', g.locator('.rm-pan .rm-nd b').all_inner_texts())
    ok('Su Drive' in g.locator('.rm-pan').inner_text() and g.locator('.rm-pan [data-prepara-claude]').count() == 1, 'L6 disponibilità e «Prepara per Claude» nel libro aperto')
    v(g, 'r|indice').click(); ok(tit(g) == 'Argomenti' and g.locator('.rm-bc', has_text='La memoria di lavoro').count() and g.locator('.rm-bc button', has_text='Quiz').count() == 2 and g.locator('.rm-bc .tendina-btn').count() == 1, 'L6 Argomenti: elenco, Quiz e «⋯»', tit(g)); su(g); ok(g.locator('.rm-pan').count() == 1, 'L6 si torna al libro aperto')
    v(g, 'r|file').click(); ok(g.locator('.rm-bc .bib-leggi').count() == 2, 'L6 File: due parti, ognuna si legge'); g.locator('.rm-bc .bib-file input').first.check(); g.locator('.rm-bc .bib-sel button').click(); g.wait_for_selector('.bib-msg'); ok(g.evaluate("() => Stato.prendi('a1').pdf.length") == 1, 'L6 una parte nel cestino, l’altra resta')
    g.locator('.bib-msg button', has_text='Annulla').click(); g.wait_for_function("() => Stato.prendi('a1').pdf.length === 2"); ok(True is g.evaluate("() => !Stato.prendi('a1').pdfCestino?.length"), 'L9 «Annulla» rimette la parte'); su(g)
    v(g, 'r|usato').click(); ok(tit(g) == 'Usato da' and 'Nessun passo usa ancora' in g.locator('.rm-bc').first.inner_text(), 'L6 Usato da'); su(g)
    v(g, 'r|crea').click(); ok(voci(g) == ['Quiz', 'Piano di studio'], 'L6 Crea: quiz o piano', voci(g)); chiudi_menu(g)
    v(g, 'r|mappa').click(); ok(len(voci(g)) == 4 and voci(g)[0] == 'Apri la mappa del libro', 'L6 Mappa e le sue tre varianti', voci(g)); chiudi_menu(g)
    v(g, 'r|gestisci').click(); x = voci(g); ok(len(x) <= 6 and x[-1].startswith('Nel cestino') and 'Aggiungi ai preferiti' in x and 'Sposta in…' in x, 'L6 Gestisci: al più sei voci, il cestino in fondo', x); menu(g, 'Versioni'); g.wait_for_selector('dialog[open]'); ok('Dettagli tecnici' in g.locator('dialog[open]').inner_text(), 'L6 Versioni e dettagli'); g.keyboard.press('Escape'); g.wait_for_selector('dialog[open]', state='detached')
    v(g, 'r|gestisci').click(); menu(g, 'Aggiungi ai preferiti'); g.wait_for_function("() => Stato.prendi('a1').preferito"); v(g, 'a1').click(button='right'); ok('Leggi' in voci(g) and 'Seleziona' in voci(g), 'L6 tenendo premuto il libro: le voci di sempre', voci(g)); chiudi_menu(g)
    g.evaluate("async () => { await Stato.salva({ ...Stato.prendi('a2'), sospesa: { ancore: [{ s: 1, p: 1 }], quando: 1 } }); disegna(); }"); v(g, 'a2').click(); ok('Pagine sospese' in g.locator('.rm-pan').inner_text() and v(g, 'r|mappa').get_attribute('class').endswith('manca'), 'L6 l’avviso in cima al libro aperto; senza argomenti Mappa è tratteggiata', g.locator('.rm-pan').inner_text()[:80])
    g.evaluate("async () => { await Stato.salva({ id: 'lz1', type: 'lezione', updatedAt: 1, titolo: 'Il neurone', fileId: 'a2', pagine: [1, 2], pos: 0, schermate: [{ concetto: 'Neurone', testo: 'x' }] }); disegna(); }"); v(g, 'r|usato').click(); g.locator('.rm-bc button', has_text='Lezioni di questo libro').click(); g.wait_for_selector('.bib-lista'); ok('Il neurone' in g.locator('.rm-bc').inner_text(), 'L6 le lezioni di un libro'); su(g); ok(tit(g) == 'Usato da', 'L6 dalle lezioni si torna al libro', tit(g)); g.context.close()
    g = apri(); cart(g, 'Fisica'); ok(g.locator('.rm-ls .rm-rl').count() == 12 and g.locator('.rm-gg').count() == 0, 'L5 dodici libri: la lista'); male = []
    for i in range(1, 13):
        e = v(g, 'f%d' % i); e.scroll_into_view_if_needed(); y0 = e.bounding_box()['y']; e.click(); r = g.evaluate("() => { const q = s => document.querySelector(s)?.getBoundingClientRect(), t = q('.rm-rl.on'), l = q('.rm-pan [data-v=leggi]'), n = q('.tabbar'), m = q('main'); return [t && t.top >= m.top - 1, l && l.bottom <= n.top + 1, document.querySelectorAll('.rm-pan').length]; }")
        if r != [True, True, 1]: male.append((i, r))
        y1 = e.bounding_box()['y']; e.click(); y2 = e.bounding_box()['y']
        if abs(y2 - y1) > 1 and g.evaluate("() => { const m = document.querySelector('main'); return m.scrollTop < m.scrollHeight - m.clientHeight - 1; }"): male.append((i, 'si sposta', y1, y2))
    ok(not male, 'L5 dodici libri aperti e chiusi: titolo e «Leggi» in vista, il tasto non si sposta', male)

    # ---- L11, L7, L8, L9 ----
    v(g, 'f9').scroll_into_view_if_needed(); y = g.evaluate("() => document.querySelector('main').scrollTop"); g.evaluate("() => { disegna(); }"); g.wait_for_selector('.rm-ls'); y1 = g.evaluate("() => document.querySelector('main').scrollTop"); ok(y > 50 and abs(y1 - y) < 2, 'L11 un ridisegno in sottofondo lascia la pagina dov’era', (y, y1))
    v(g, 'sel').click(); v(g, 'f1').click(); v(g, 'f2').click(); ok(g.locator('.rm-cn [role=status]').inner_text() == '2 scelti' and [x.strip() for x in g.locator('.rm-sl button').all_inner_texts()] == ['Sposta in…', 'Prepara', 'Nel cestino'] and not g.locator('.tabbar').is_visible(), 'L7 due scelti: le tre azioni al posto della barra', g.locator('.rm-cn').inner_text())
    g.locator('.rm-cn button', has_text='Seleziona tutti').click(); ok(g.locator('.rm-cn [role=status]').inner_text() == '12 scelti', 'L7 seleziona tutti'); g.locator('.rm-cn button', has_text='Togli tutti').click(); ok(g.locator('.rm-sl button:disabled').count() == 3, 'L7 nessuno scelto: azioni ferme'); v(g, 'f1').click(); v(g, 'f2').click()
    g.evaluate("async () => { await caricaChunk('prepara-tutti.js', () => typeof PreparaTutti !== 'undefined'); PreparaTutti.avvia = i => { window.__p = [...i]; }; }"); g.locator('.rm-sl button', has_text='Prepara').click(); g.wait_for_function('() => window.__p'); ok(sorted(g.evaluate('() => __p')) == ['f1', 'f2'] and g.locator('.rm-sl').count() == 0, 'L8 «Prepara»: in coda i due scelti, la selezione finisce')
    v(g, 'sel').click(); v(g, 'f3').click(); v(g, 'f4').click(); g.locator('.rm-sl button', has_text='Sposta').click(); g.locator('dialog[open] button', has_text='Psicologia').first.click(); g.wait_for_function("() => Cartelle.di('f3') === Cartelle.di('a1') && Cartelle.di('f4') === Cartelle.di('a1')"); ok(quanti(g, '.rm-bc [data-ogg]', 10) and not {'f3', 'f4'} & set(ids(g)), 'L7 sposta i due scelti', ids(g))
    v(g, 'sel').click(); v(g, 'f5').click(); g.locator('.rm-sl button', has_text='Nel cestino').click(); g.wait_for_selector('.bib-msg:has-text("nel cestino")'); ok('f5' not in ids(g) and g.locator('.tabbar').is_visible(), 'L9 nel cestino, la barra torna'); g.locator('.bib-msg button', has_text='Annulla').click(); g.wait_for_selector('.rm-bi [data-v=f5]'); ok(len(ids(g)) == 10, 'L9 «Annulla» lo rimette')
    v(g, 'sel').click(); v(g, 'f5').click(); g.locator('.rm-sl button', has_text='Nel cestino').click(); g.wait_for_function("() => !document.querySelector('.rm-bi [data-v=f5]')"); su(g); v(g, 'v|cestino').click(); g.locator('.rm-bc button', has_text='Ripristina').first.click(); g.wait_for_function("() => Stato.prendi('f5').pdf.length === 1 && !Stato.prendi('f5').deleted"); ok(g.locator('.rm-bc .bv-viste').count() == 0, 'L9 dal cestino si ripristina, senza il menu di prima')
    su(g); v(g, 'v|libri').click(); v(g, 'sel').click(); g.locator('.rm-cn button', has_text='Seleziona tutti').click(); su(g); g.fill('.bib-cerca', 'neuro') if g.locator('.bib-cerca').count() else None; ok(g.evaluate('() => BibliotecaPagina.stato.scelti.size') == 0, 'L7 uscendo la selezione finisce'); g.context.close()
    g = apri(); g.evaluate("async () => { await caricaFontiDrive(); Object.defineProperty(Drive, 'collegato', { get: () => true }); FontiStudioDrive.leggibili = async ls => { window.__n = (window.__n || 0) + 1; const m = ls.filter(l => l.id !== 'a2'); return { n: ls.length - m.length, di: ls.length, mancano: m }; }; }"); cart(g, 'Psicologia'); g.wait_for_selector('.rm-si'); g.wait_for_selector('[data-prepara-tutti] button')
    ok(g.locator('.rm-si').count() == 1 and v(g, 'a2').inner_text().strip().endswith('Pronto') and 'Prepara tutti per Claude (2)' in g.locator('[data-prepara-tutti]').inner_text(), 'L8 «Pronto» sul libro pronto, «Prepara tutti (2)» per gli altri', g.locator('[data-prepara-tutti]').inner_text())
    v(g, 'a2').click(); n2 = g.locator('.rm-pan [data-prepara-claude]').count(); v(g, 'a1').click(); ok((n2, g.locator('.rm-pan [data-prepara-claude]').count()) == (0, 1), 'L8 il libro già pronto non chiede di prepararlo; rifarlo sta in «Gestisci»', n2); v(g, 'a1').click()
    # E, 26/12: due titoli che cominciano uguale non si distinguono tagliati: lista, che li mostra interi
    t = g.evaluate("""async () => { const m = Stato.prendi('a1').materia, o = [], N = ['Neuropsychopharmacology and its Clinical Applications, volume 1', 'Neuropsychopharmacology and its Clinical Applications, volume 2']; for (const [i, n] of N.entries()) await Stato.salva({ id: 'uguale' + i, type: 'libro', updatedAt: 1, nome: n, materia: m, fonte: 'auto', mappa: null, pdf: [{ id: 'drv-u' + i, nome: n + '.pdf', pagine: 10 }] }); disegna();
      await new Promise(r => setTimeout(r, 100)); const v = [...document.querySelectorAll('.rm-ls [data-v^=uguale] b')].map(b => [b.innerText, b.scrollHeight <= b.clientHeight + 1]); for (const i of [0, 1]) await Stato.elimina('uguale' + i); disegna(); return v; }"""); ok(len(t) == 2 and t[0][0] != t[1][0] and all(x[1] for x in t), 'L4 due titoli che cominciano uguale: righe, tutti e due interi', t)
    # B, 26/12: «Prepara tutti» è una riga (si tocca tutta), una ricerca sola nella schermata, e quella di tutta l'app in fondo ai risultati, anche a vuoto
    r = g.evaluate("() => { const q = document.querySelector('[data-prepara-tutti]').getBoundingClientRect(), b = document.querySelector('[data-prepara-tutti] .btn'); return [q.height, [[8, 8], [q.width - 8, q.height - 8]].every(([x, y]) => b.contains(document.elementFromPoint(q.left + x, q.top + y)))]; }")
    ok(44 <= r[0] <= 72 and r[1], 'L8 «Prepara tutti» è una riga di %d px, toccabile da un angolo all’altro' % r[0], r)
    ok(not g.locator('.testata [aria-label=Cerca]').is_visible(), 'L10 in Biblioteca una ricerca sola: niente lente in testata')
    for q in ('neuro', 'zzzz'):
        v(g, 'cerca').fill(q); v(g, 'ovunque').click(); g.wait_for_selector('.testata h1:has-text("Cerca")'); t = g.input_value('input.rapido'); ok(t == q, 'L10 «Cerca in tutta l’app» porta con sé «%s»' % q, t); g.evaluate("() => { BibliotecaPagina.stato.cerca = ''; vai('biblioteca'); }"); g.wait_for_selector('.rm-bc')

    # ---- L12 ----
    g.evaluate("() => { localStorage.setItem('imc-lettore-libro', JSON.stringify(['a1', 'drv-a1'])); localStorage.setItem('imc-lettore-pagina', JSON.stringify({ 'drv-a1': 23 })); }"); su(g); ok('Atkinson' in v(g, 'riprendi').inner_text() and '23' in v(g, 'riprendi').inner_text(), 'L12 «Riprendi» dice libro e pagina', v(g, 'riprendi').inner_text()); cart(g, 'Psicologia'); v(g, 'a1').click(); ok(v(g, 'leggi').inner_text().strip() == 'Leggi da pagina 23', 'L12 anche nel libro aperto'); g.context.close()

    # ---- L10 ----
    fine = []
    for acceso in (False, True):
        g = apri(acceso); entra = (lambda n: cart(g, n)) if acceso else (lambda n: g.locator('.bib-centro [data-dest]', has_text=n).first.click()); riga = (lambda i: v(g, i)) if acceso else (lambda i: g.locator('[data-ogg="%s"]' % i))
        entra('Psicologia'); riga('a2').click(button='right'); menu(g, 'preferiti'); g.wait_for_function("() => Stato.prendi('a2').preferito"); riga('a1').click(button='right'); menu(g, 'Sposta'); g.locator('dialog[open] button', has_text='Fisica').first.click(); g.wait_for_function("() => Cartelle.di('a1') === Cartelle.di('f1')")
        riga('a3').click(button='right'); menu(g, 'Nel cestino'); g.locator('dialog[open] button', has_text='Nel cestino').click(); g.wait_for_function("() => !Stato.prendi('a3').pdf.length"); g.evaluate('() => Stato.scritto()'); fine.append(g.evaluate(REC)); g.context.close()
    ok(fine[0] == fine[1] and len(json.loads(fine[0])) > 16, 'L10 preferito, sposta, cestino: %d record uguali a interruttore spento e acceso' % len(json.loads(fine[0])), [x for x in zip(json.loads(fine[0]), json.loads(fine[1])) if x[0] != x[1]][:2])

    # ---- L13 trascinamento ----
    g = apri(); g.wait_for_function("() => typeof Trascina !== 'undefined'"); cart(g, 'Psicologia'); v(g, 'nuova').click(); g.locator('dialog[open] input').fill('Meta'); g.locator('dialog[open] button', has_text='Crea').click(); meta = g.locator('.rm-bi [data-dest]', has_text='Meta'); meta.wait_for(); g.wait_for_selector('dialog[open]', state='detached'); da, a = v(g, 'a2').bounding_box(), meta.bounding_box(); idm = meta.get_attribute('data-dest')
    g.mouse.move(da['x'] + 30, da['y'] + 30); g.mouse.down(); g.wait_for_selector('.bc-su'); g.mouse.move(da['x'] + 45, da['y'] + 45); g.mouse.move(a['x'] + 40, a['y'] + 40, steps=5); f = g.locator('.bc-fant').inner_text() if g.locator('.bc-fant').count() else ''; g.mouse.up(); g.wait_for_function("x => Cartelle.di('a2') === x", arg=idm); ok('Neuroscienze' in f, 'L13 trascinato in una cartella, col suo nome sotto il dito', f); g.context.close()

    # ---- L14 misure ----
    male = []; n = 0
    for tema in ('light', 'dark'):
        g = apri(color_scheme=tema)
        for scala in (1, 1.25):
            g.evaluate("s => { Stato.salva({ ...imp(), scala: s }); applicaTema(); }", scala)
            for w in (320, 360):
                g.set_viewport_size({'width': w, 'height': 740}); g.evaluate("() => { Object.assign(BibliotecaPagina.stato, { vista: 'tutti', qui: '', libro: '', cerca: '', tab: 'panoramica', seleziona: false }); disegna(); }"); g.wait_for_selector('.rm-radici')
                def guarda(d): male.extend('%s x%s %d %s: %s' % (tema, scala, w, d, x) for x in g.evaluate(MALE))
                guarda('cima'); cart(g, 'Psicologia'); guarda('riquadri'); v(g, 'a3').click(); guarda('aperto'); piena = g.evaluate("() => { const b = document.querySelector('.rm-b.on b'); return b.scrollHeight <= b.clientHeight + 1; }"); n += 3
                if not piena: male.append('titolo del libro aperto tagliato')
                for k in ('indice', 'file', 'usato'): v(g, 'r|' + k).click(); guarda(k); su(g); n += 1
                su(g); cart(g, 'Fisica'); guarda('lista'); v(g, 'sel').click(); guarda('selezione'); v(g, 'sel').click(); su(g); n += 2
        g.context.close()
    ok(not male, 'L14 %d schermate a 320 e 360 px, testo normale e grande, chiaro e scuro' % n, '%d: %s' % (len(male), male[:12]))
    g = apri()
    def apri_bib(c=''):
        g.evaluate("() => { Object.assign(BibliotecaPagina.stato, { vista: 'tutti', qui: '', libro: '', cerca: '', tab: 'panoramica', seleziona: false }); disegna(); }"); g.wait_for_selector('.rm-radici')
        if c: cart(g, c)
    d = di_lato(g, [('cima', apri_bib), ('riquadri', lambda: apri_bib('Psicologia')), ('lista', lambda: apri_bib('Fisica'))]); ok(d[0], 'L14 la pagina non si sposta di lato; con un elemento di 2 o 20 px in più il controllo lo vede', d[1]); g.context.close()
    for w, hh in ((820, 1180), (1180, 820)):
        g = apri(True, w, hh); cart(g, 'Fisica'); v(g, 'f2').click(); t0 = g.locator('.rm-lato').bounding_box()['y']; g.evaluate("() => { document.querySelector('main').scrollTop = 200; }"); g.wait_for_function("() => document.querySelector('main').scrollTop > 0"); d = g.evaluate("() => { const l = document.querySelector('.rm-lato').getBoundingClientRect(), r = document.querySelector('.rm-ls').getBoundingClientRect(), a = getComputedStyle(document.querySelector('.rm-rl.on')).backgroundColor, z = getComputedStyle(document.querySelector('.rm-rl:not(.on)')).backgroundColor; return [l.left >= r.right, l.top >= 0 && l.top < innerHeight / 2, a !== z, document.querySelectorAll('.rm-pan').length]; }")
        ok(d == [True, True, True, 1] and not g.evaluate(MALE), 'L14 iPad %dx%d: pannello a lato e in vista scorrendo, riga evidenziata' % (w, hh), (d, t0, g.evaluate(MALE))); g.context.close()
    # ---- L15: i quattro difetti trovati il 26/12 con 22 libri veri ----
    SOPRA = "() => [...document.querySelectorAll('.rm-sl button')].map(e => { const r = e.getBoundingClientRect(), x = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); return e.contains(x); })"
    for w, hh, basso in ((360, 780, False), (768, 1024, False), (820, 1180, False), (899, 1100, False), (1180, 820, False), (1180, 820, True)):
        g = apri(True, w, hh); g.evaluate("b => { if (b) document.documentElement.dataset.nav = 'basso'; }", basso); cart(g, 'Fisica'); v(g, 'sel').click(); v(g, 'f1').click(); g.wait_for_selector('.rm-sl'); x = g.evaluate(SOPRA)
        ok(x == [True] * 3, 'L15 selezione a %d px%s: le tre azioni si toccano, la barra non le copre' % (w, ' con la barra in basso' if basso else ''), x); g.context.close()
    for w, sc in ((360, 1), (414, 1.5)):
        g = apri(True, w, 780); g.evaluate("s => { Stato.salva({ ...imp(), scala: s }); applicaTema(); }", sc); cart(g, 'Fisica'); v(g, 'sel').click(); v(g, 'f5').click(); g.locator('.rm-sl button', has_text='Nel cestino').click(); g.wait_for_selector('.bib-msg'); su(g); v(g, 'v|cestino').click(); g.wait_for_selector('.bib-gruppo-file .bib-file')
        x = g.evaluate("() => [...document.querySelectorAll('.bib-gruppo-file .bib-file')].map(e => Math.round(e.querySelector('.bib-testo').getBoundingClientRect().width / e.getBoundingClientRect().width * 100))"); ok(x and min(x) >= 55, 'L15 cestino a %d px, testo %s: il nome ha almeno metà riga' % (w, sc), x); g.context.close()
    g = apri(True, 360, 780); v(g, 'v|libri').click(); g.wait_for_selector('.rm-bc .segmenti button'); x = g.evaluate("() => [...document.querySelectorAll('.rm-bc .segmenti button')].map(e => Math.round(e.getBoundingClientRect().height))"); ok(x and min(x) >= 44, 'L15 «Tutti i libri»: Tutti, Dispositivo, Drive alti 44 px', x); g.context.close()
    g = apri(True, 1180, 820); g.evaluate("() => { Stato.salva({ ...Stato.prendi('f2'), nome: 'Dispensa_elettroencefalografia_applicata_seconda_edizione_2026_definitiva' }); Stato.salva({ ...imp(), scala: 1.5 }); applicaTema(); disegna(); }"); cart(g, 'Fisica'); v(g, 'f2').click(); g.wait_for_selector('.rm-lato h2'); x = g.evaluate("() => { const e = document.querySelector('.rm-lato h2'); return e.scrollWidth - e.clientWidth; }"); ok(x <= 1, 'L15 iPad: un nome di file senza spazi va a capo nel pannello', x); g.context.close()
    b.close()
srv.shutdown(); print('\nTUTTO OK' if not err else '\nFALLITI: %d %s' % (len(err), err)); sys.exit(1 if err else 0)
