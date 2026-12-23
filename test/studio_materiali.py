"""«Studio unico», pezzo 3 (22/12/2026, via B): Studio › Materiali, un elenco solo per quiz, flashcard, lezioni, appunti e mappe.
- M1 spento: Studio ha le viste di prima e Appunti la sua sezione; M2 Tutto: gruppi per argomento del piano, «Senza argomento» in fondo;
- M3 filtri: elenco unico, l'argomento nella riga; M4 ricerca nel titolo, nell'argomento e dentro appunti e mappe, il campo tiene il fuoco;
- M5 il tocco apre il quiz, il mazzo (con ritorno), l'appunto, la mappa, la lezione; M6 tocco prolungato: le azioni del tipo giusto;
- M7 domande AI da approvare qui e non più in «Da rifare»; M8 ingressi vecchi (Appunti, Flashcard) e menu ⋯; M9 niente fuori schermo a 360 px; M10 archivio vuoto."""
from playwright.sync_api import sync_playwright
import os
from comune import servi, ruolo_url, chiudi_rete
QUI = os.path.dirname(os.path.abspath(__file__)); srv, BASE = servi(); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
RIGHE = "() => [...document.querySelectorAll('.sn-elenco .voce-titolo')].map(e => e.textContent)"
GRUPPI = "() => [...document.querySelectorAll('.sn-elenco .card')].map(c => [c.querySelector('h2')?.textContent || '', c.querySelectorAll('.voce-lista').length])"
with sync_playwright() as p:
    b = p.chromium.launch()
    def pagina(semina):
        ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); chiudi_rete(ctx, forza=True)
        g = ctx.new_page(); g.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); g.goto(ruolo_url(BASE + 'index.html', 'ospite')); g.wait_for_selector('.tabbar')
        if semina: g.evaluate(open(os.path.join(QUI, 'semina_studio.js'), encoding='utf-8').read())
        return g
    accendi = "() => { const i = imp(); i.strutturaNuova = true; Stato.salva(i); }"
    pg = pagina(True); testo = lambda s: ' '.join(pg.inner_text(s).split())
    pg.evaluate("() => vai('appunti')"); a = pg.evaluate("() => UI.scheda"); pg.evaluate("() => vai('studio')")
    ok(a == 'appunti' and 'Materiali' not in testo('main'), 'M1 spento: Appunti è una sezione, in Studio niente Materiali')
    pg.evaluate(accendi); pg.evaluate("() => vai('studio')"); pg.locator('main .segmenti button', has_text='Materiali').click(); pg.wait_for_selector('.sn-elenco .voce-lista')
    tutti = pg.evaluate("() => Materiali.tutto().l.length"); gr = pg.evaluate(GRUPPI)
    ok(sum(x[1] for x in gr) == tutti == 13 and gr[-1] == ['Senza argomento', 1] and ['Membrana e trasporto', 4] in gr and len(gr) == 5, 'M2 tutti i 13 materiali, per argomento, «Senza argomento» in fondo (%s)' % gr)
    pg.evaluate("() => { const a = Stato.prendi('ap-2'); Stato.salva({ ...a, testo: 'x aggiornato' }); UI.matTipo = ''; disegna(); }"); g2 = pg.evaluate(GRUPPI); ok(pg.evaluate("() => Materiali.tutto().l[0].id") == 'ap-2' and g2[-1] == ['Senza argomento', 1], 'M2 «Senza argomento» resta in fondo anche se è il più recente (%s)' % g2)
    sp = pg.evaluate("""() => [...document.querySelectorAll('.sn-elenco > .card')].map(c => { const r = c.getBoundingClientRect(), v = c.querySelectorAll('.voce-lista'); return Math.round(r.bottom - v[v.length - 1].querySelector('.voce-corpo').getBoundingClientRect().bottom); })""")
    ok(max(sp) <= 20, 'M2 sotto l’ultima riga lo stesso margine degli altri lati della scheda (%s px)' % sp)
    n = {}
    for f, t in (('Quiz', 'quiz'), ('Carte', 'carte'), ('Lezioni', 'lez'), ('Appunti', 'app')):
        pg.locator('.sn-filtri .chip', has_text=f).click(); n[t] = pg.evaluate("t => [document.querySelectorAll('.sn-elenco > .card:not([data-mazzi-interi]) .voce-lista').length, Materiali.tutto().l.filter(m => m.t === t).length, document.querySelectorAll('.sn-elenco .card').length - document.querySelectorAll('[data-mazzi-interi]').length, document.querySelectorAll('[data-mazzi-interi]').length, document.querySelector('.sn-filtri [aria-pressed=true]').textContent]", t)
    ok(n == {'quiz': [4, 4, 1, 0, 'Quiz'], 'carte': [4, 4, 1, 1, 'Carte'], 'lez': [2, 2, 1, 0, 'Lezioni'], 'app': [3, 3, 1, 0, 'Appunti']} and 'appunto · Membrana e trasporto' in testo('.sn-elenco'), 'M3 ogni filtro mostra solo il suo tipo, in un elenco unico con l’argomento; i mazzi interi a parte, solo in Carte (%s)' % n)
    pg.locator('.sn-filtri .chip', has_text='Tutto').click(); campo = pg.locator('.sn-cerca input')
    def cerca(q, atteso):
        campo.fill(q); pg.wait_for_function("n => document.querySelectorAll('.sn-elenco .voce-lista').length === n", arg=len(atteso)); return sorted(pg.evaluate(RIGHE)) == sorted(atteso)
    r = [cerca('voltaggio', ['Potenziale d’azione'] * 3 + ['Canali ionici']), cerca('due dentro', ['Pompa sodio-potassio']), cerca('SINAPSI', ['Sinapsi', 'Sinapsi']), cerca('zzz', [])]
    ok(all(r) and pg.evaluate("() => document.activeElement === document.querySelector('.sn-cerca input')") and 'Niente con questo nome' in testo('.sn-elenco'), 'M4 cerca per argomento, dentro l’appunto, senza maiuscole; il campo tiene il fuoco (%s)' % r)
    pg.get_by_role('button', name='Cancella la ricerca').click(); ok(len(pg.evaluate(RIGHE)) == 13, 'M4 «Cancella la ricerca» rimette tutto')
    # M5: che cosa si apre
    riga = lambda t, tit: (pg.locator('.sn-filtri .chip', has_text=t).click(), pg.locator('.sn-elenco .voce-lista', has=pg.locator('.voce-titolo', has_text=tit)).first)[1]
    riga('Quiz', 'Sinapsi').click(); pg.wait_for_selector('.visore'); q = testo('.visore'); pg.keyboard.press('Escape'); pg.wait_for_function("() => !document.querySelector('dialog[open]')"); torna = pg.evaluate("() => [UI.scheda, UI.studioVista, UI.matTipo]")
    pg.evaluate("() => vaiStudio('carte')"); pg.wait_for_selector('.sn-elenco'); conto = testo('main > .pagina > .btn'); riga('Carte', 'Sinapsi').click(); pg.wait_for_function("() => document.querySelector('main').textContent.includes('‹ Materiali')"); mz = testo('main'); pg.get_by_role('button', name='‹ Materiali').click(); pg.wait_for_selector('.sn-elenco')
    ok('Sinapsi' in q and torna == ['studio', 'materiali', 'quiz'] and '6 carte' in mz and 'Ripassa 6 carte' in mz and pg.evaluate("() => UI.matTipo") == 'carte' and conto == 'Ripassa 20 carte', 'M5 il quiz si apre e chiudendolo torni all’elenco; il mazzo si apre, «‹ Materiali» torna al filtro Carte; il pulsante conta tutte le carte di oggi (%s)' % conto)
    apre = pg.evaluate("""async () => { const out = []; for (const f of ['apriMappa', 'apriAppunto']) { const v = window[f]; window[f] = x => out.push([f, x.id || x]); }
        for (const id of ['mp-1', 'ap-1']) { UI.matTipo = 'app'; disegna(); const i = Materiali.tutto().l.filter(m => m.t === 'app').findIndex(m => m.id === id); document.querySelectorAll('.sn-elenco .voce-lista')[i].click(); } return out; }""")
    ok(apre == [['apriMappa', 'mp-1'], ['apriAppunto', 'ap-1']], 'M5 mappa e appunto si aprono con il loro editor (%s)' % apre)
    pg.evaluate("() => { window.__lz = []; const f = caricaChunk; caricaChunk = (n, c) => n === 'lezione.js' ? (window.Lezione = { apri: (...a) => { window.__lz = a.slice(0, 2).concat((z => [z?.voce ?? null, z?.piano ?? null])(Stato.prendi(a[2].id)));   /* 23/12: si passa l'id, voce e passo sono della lezione */ } }, Promise.resolve()) : f(n, c); }")
    riga('Lezioni', 'Potenziale').click(); lz = pg.wait_for_function("() => window.__lz.length && window.__lz").json_value(); ok(lz == ['lib-f', [21, 22], None, 'FIS~fis~U2~L1-1'], 'M5 la lezione si apre sulle sue pagine e sul suo passo (%s)' % lz)
    # M6: tocco prolungato (contextmenu, come tasto destro)
    voci = {}
    for f, t in (('Quiz', 'Sinapsi'), ('Carte', 'Sinapsi'), ('Lezioni', 'Membrana'), ('Appunti', 'Pompa')):
        if f == 'Quiz': pg.wait_for_function("() => typeof Crea !== 'undefined'")
        riga(f, t).dispatch_event('contextmenu'); m = pg.wait_for_selector('.lungo-menu'); voci[f] = m.inner_text(); pg.keyboard.press('Escape'); pg.wait_for_function("() => !document.querySelector('.lungo-menu') && performance.now() - lungoAppena > 650")
    ok('Rinomina' in voci['Quiz'] and 'Elimina' in voci['Quiz'] and 'Ripassa' in voci['Carte'] and 'Ascolta' in voci['Lezioni'] and 'Cornell' in voci['Appunti'] and all(v.count('\n') < 14 for v in voci.values()), 'M6 tocco prolungato: le azioni di ogni tipo (%s)' % {k: v.replace('\n', ' | ')[:90] for k, v in voci.items()})
    # M7: domande AI
    pg.evaluate("() => { AIGen.proposte = () => [{}, {}]; window.__coda = 0; AIGen.coda = () => { window.__coda++; }; UI.matTipo = ''; disegna(); }"); pg.locator('main .voce-lista', has_text='2 domande da approvare').click()
    dove = [pg.evaluate("() => window.__coda")]
    for f in ('Quiz', 'Carte', 'Appunti'): pg.locator('.sn-filtri .chip', has_text=f).click(); dove.append('da approvare' in testo('main').lower())
    pg.evaluate("() => vaiStudio('errori')"); pg.wait_for_selector('.sn-grande'); dove.append('Domande nuove dall' in testo('main'))
    ok(dove == [1, True, False, False, False], 'M7 domande AI da approvare in Tutto e Quiz, non in Carte, Appunti né in Progressi (%s)' % dove)
    # M8: ingressi vecchi e menu
    pg.locator('.tabbar button', has_text='Oggi').click(); pg.wait_for_function("() => UI.scheda === 'oggi'"); pg.evaluate("() => { UI.mazzoAperto = mazzoPiano('ai-fis', 'U1'); vai('appunti'); }"); pg.wait_for_selector('.sn-elenco'); ing = [pg.evaluate("() => [UI.scheda, UI.studioVista, UI.matTipo]")]
    pg.evaluate("() => vaiStudio('carte')"); ing.append(pg.evaluate("() => [UI.scheda, UI.studioVista, UI.matTipo]")); pg.click('.sn-cerca .tendina-btn'); menu = testo('.tendina-menu'); pg.keyboard.press('Escape')
    ok(ing == [['studio', 'materiali', 'app'], ['studio', 'materiali', 'carte']] and all(x in menu for x in ('I miei quiz', 'Importa', 'Nuovo mazzo', 'Nuovo corso a schede')), 'M8 Appunti e Flashcard arrivano in Materiali; importa e crea nel menu (%s)' % ing)
    largo = []
    for t in ('', 'quiz', 'carte', 'lez', 'app'): largo += pg.evaluate("t => { UI.matTipo = t; disegna(); return [...document.querySelectorAll('main *')].filter(e => e.getBoundingClientRect().right > innerWidth + 1 || e.matches('button') && !e.matches('.voce-lista') && e.offsetHeight && (e.scrollWidth > e.clientWidth + 1 || e.offsetHeight < 36)).map(e => t + ':' + e.className + ':' + e.textContent.slice(0, 20)); }", t)
    ok(not largo, 'M9 a 360 px niente fuori schermo, tagliato o troppo basso (%s)' % largo[:4])
    pg = pagina(False); pg.evaluate(accendi); pg.evaluate("() => { UI.studioVista = 'materiali'; vai('studio'); }"); pg.wait_for_selector('.sn-elenco')
    ok('Ancora niente' in testo('.sn-elenco') and pg.locator('.sn-elenco .btn', has_text='Crea').count() == 1, 'M10 senza materiali: che cosa arriva qui e «Crea»')
    b.close()
print('\n' + ('TUTTO OK' if not err else '%d FALLITI: %s' % (len(err), err)))
raise SystemExit(1 if err else 0)
