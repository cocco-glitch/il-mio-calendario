"""Scout D (19/12, SCOUT - 2026-12-19 2, novità 2): gli avvisi coprivano il pulsante principale a 360×780.
«Salva 3 domande e apri» coperto 3,9 s da «Non vedo JSON…» e «Avanti» del quiz coperto 7,9 s da «Risposta registrata · Annulla»
(misura sul ramo prima della correzione, elementFromPoint al centro del pulsante). Le durate erano scelte chiamata per chiamata
(da 2,5 a 20 s). Ora: (1) la zona degli avvisi sale sopra un pulsante pieno visibile, anche quando il pulsante arriva scorrendo;
(2) una regola sola per la durata: 3–6 s senza pulsanti (secondo la lunghezza), 8 s con un pulsante, fisso solo se chiesto;
(21/12) si ricalcola anche quando la pagina ridisegna i pulsanti dopo l'avviso e mentre la zona si sta spostando;
(3) niente più «Non vedo JSON»: l'anteprima dice già «N domande dal testo, senza AI»."""
import json, os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, FERMO

QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.join(QUI, '..', 'dist'))
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
# il pulsante `sel` riceve il tocco al suo centro? (e c'è davvero un avviso a schermo)
COLPITO = """(sel) => { const b = document.querySelector(sel), r = b.getBoundingClientRect();
  const e = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
  return { pulsante: !!e && b.contains(e), avviso: !!document.querySelector('#avvisi .avviso'), top: Math.round(r.top), bottom: Math.round(r.bottom),
    av: [...document.querySelectorAll('#avvisi .avviso')].map(a => { const q = a.getBoundingClientRect(); return [Math.round(q.top), Math.round(q.bottom)]; }) }; }"""
IN_FONDO = """(s) => { const b = document.querySelector(s); if (!b) return false; b.scrollIntoView({ block: 'end' });
  const tb = document.querySelector('.tabbar'), f = tb && tb.getBoundingClientRect().height > 0 && !b.closest('dialog') ? tb.getBoundingClientRect().top : innerHeight;   // sopra la barra delle schede, che è fissa
  let r = b.getBoundingClientRect(); if (r.bottom > f) { let c = b.parentElement; while (c && !(c.scrollHeight > c.clientHeight && /auto|scroll/.test(getComputedStyle(c).overflowY))) c = c.parentElement; (c || document.scrollingElement).scrollTop += r.bottom - f + 2; r = b.getBoundingClientRect(); }
  return r.bottom <= f + 1 && r.top > f - 160; }"""   # riprova se la vista si ridisegna dopo lo scroll
# FERMO da comune.py
DUE_FOTOGRAMMI = "() => new Promise(ok => requestAnimationFrame(() => requestAnimationFrame(() => ok(1))))"   # il ricalcolo dopo lo scroll va al fotogramma dopo
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_context(viewport={'width': 360, 'height': 780}, is_mobile=True, has_touch=True).new_page()
    pg.on('pageerror', lambda e: err.append(str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar')

    # 1. Crea quiz dal testo: «Salva N domande e apri» in fondo allo schermo, con un avviso aperto
    pg.evaluate("() => conCrea(() => CreaQuiz.leggero({ titolo: 'Prova avvisi' }))")
    pg.get_by_label('Domande in JSON o testo').wait_for(timeout=15000)
    pg.get_by_placeholder("Nome della materia o dell'esame").fill('Neuroscienze')
    pg.get_by_label('Domande in JSON o testo').fill('Il neurone è la cellula che trasmette i segnali nervosi. La sinapsi è la giunzione tra due neuroni. '
        'Il dendrite riceve i segnali da altri neuroni. La mielina isola gli assoni.')
    pg.locator('.cql-leggi').click()
    pg.wait_for_function("() => /Salva \\d+ domand/.test(document.querySelector('.cql-salva').textContent)", timeout=15000)
    corpo = pg.evaluate("() => document.body.innerText")
    ok('JSON' not in corpo.split('Domande in JSON o testo')[-1] and 'dal testo, senza AI' in corpo, '1. niente «Non vedo JSON»; resta «N domande dal testo, senza AI»')
    pg.evaluate("() => document.querySelector('.cql-salva').scrollIntoView({ block: 'end' })")
    pg.evaluate("() => avviso('Avviso di prova abbastanza lungo da andare su due righe a 360 px di larghezza.')")
    pg.evaluate(DUE_FOTOGRAMMI); pg.wait_for_function(FERMO)
    r = pg.evaluate(COLPITO, '.cql-salva')
    ok(r['avviso'] and r['pulsante'], '1. «Salva … e apri» riceve il tocco con l\'avviso a schermo %s' % r)
    pg.screenshot(path=os.path.join(os.environ.get('IMC_FOTO', '/tmp'), 'avvisi_liberi_salva.png'))

    # 2. Quiz: un avviso con «Annulla» dopo «Verifica»; «Avanti» arriva scorrendo (22/12: l'avviso vero, «Risposta registrata», non c'è più)
    pg.evaluate("() => document.querySelectorAll('#avvisi .avviso').forEach(a => a.remove())")
    pg.locator('.cql-salva').click()
    pg.wait_for_selector('dialog.visore #qz-ans', timeout=15000)
    pg.locator('#qz-ans').fill('neurone')
    pg.get_by_role('button', name='Sicuro').click(); pg.get_by_role('button', name='Verifica').click()
    pg.wait_for_selector('.qz-verdetto'); pg.evaluate("() => avviso('Avviso di prova', 8000, undefined, [{ testo: 'Annulla', fn: () => {} }])")
    AVANTI = 'dialog.visore .qz-nav .btn:not(.neutro)'   # «Avanti» pieno dopo la risposta; il quiz ridisegna la barra, quindi niente segnaposto
    pg.wait_for_function("(s) => (document.querySelector(s) || {}).textContent?.includes('Avanti')", arg=AVANTI)
    # 21/12 (rosso 5 volte su 54 sotto carico): dopo il primo scorrimento arriva la spiegazione e la pagina cresce; si scorre di nuovo e si
    # misura solo a zona ferma, non nei 280 ms in cui l'avviso sta salendo
    for _ in range(3): pg.wait_for_function(IN_FONDO, arg=AVANTI); pg.evaluate(DUE_FOTOGRAMMI); pg.wait_for_function(FERMO)
    r = pg.evaluate(COLPITO, AVANTI)
    ok(r['avviso'] and r['pulsante'], '2. «Avanti» riceve il tocco con un avviso «Annulla» a schermo %s' % r)
    pg.screenshot(path=os.path.join(os.environ.get('IMC_FOTO', '/tmp'), 'avvisi_liberi_quiz.png'))
    ann = pg.locator('#avvisi .avviso-azione', has_text='Annulla')
    ok(ann.count() == 1 and ann.bounding_box()['y'] >= 0, '2. «Annulla» resta toccabile, sopra il pulsante')

    # 3. Una regola per la durata, qualunque valore chieda il chiamante
    pg.evaluate("() => { document.querySelectorAll('.visore, .foglio-sfondo, dialog').forEach(x => x.remove()); document.querySelectorAll('#avvisi .avviso').forEach(a => a.remove()); }")
    d = pg.evaluate("""async () => {
      const vita = (testo, ms, az) => new Promise(ok => { const t0 = performance.now(); avviso(testo, ms, undefined, az);
        const el = [...document.querySelectorAll('#avvisi .avviso')].find(a => a.dataset.testo === testo);
        new MutationObserver((m, o) => { if (!el.isConnected) { o.disconnect(); ok(Math.round(performance.now() - t0)); } }).observe(document.getElementById('avvisi'), { childList: true }); });
      const corto = await vita('Fatto', 20000);   // uno dopo l'altro: dal 20/12 un avviso nuovo chiude il precedente
      return [corto, await vita('Piano creato: 3 materie, 24 giorni, ripassi già distribuiti nel calendario fino all\\'esame.', 15000)]; }""")
    ok(2900 <= d[0] <= 3300 and 5800 <= d[1] <= 6300, '3. senza pulsanti 3–6 s secondo il testo, anche se il chiamante chiede 15–20 s: %s ms' % d)
    d = pg.evaluate("""() => new Promise(ok => { const t0 = performance.now(); avviso('Creato: Promemoria', 12000, undefined, [{ testo: 'Apri', fn: () => {} }]);
      const el = document.querySelector('#avvisi .avviso:last-child');
      new MutationObserver((m, o) => { if (!el.isConnected) { o.disconnect(); ok(Math.round(performance.now() - t0)); } }).observe(document.getElementById('avvisi'), { childList: true }); })""")
    ok(7800 <= d <= 8300, '3. con un pulsante 8 s: %s ms' % d)
    pg.evaluate("() => avviso('Avviso fisso di prova', 0)")
    ok(pg.locator('#avvisi .avviso.fisso').count() == 1, '3. un avviso fisso (durata 0) resta finché non si tocca')

    # 4. Oggi: «Studia ora» (pulsante principale della card Adesso) portato in fondo allo schermo, con un avviso aperto
    # (orologio fisso a piano demo aperto, come aiuti.py: dopo la chiusura del piano Oggi non ha la card «Adesso»)
    pg = b.new_context(viewport={'width': 360, 'height': 780}, is_mobile=True, has_touch=True).new_page()
    pg.on('pageerror', lambda e: err.append(str(e)))
    pg.clock.install(time='2026-11-14T09:00:00+01:00')
    pg.goto(ruolo_url(URL, 'owner')); pg.wait_for_selector('.tabbar'); pg.wait_for_function("() => (Studio.pkPiani().length > 0)")   # K-12: il piano demo c'è solo da proprietario
    pg.wait_for_selector('.card.adesso .studia-ora', timeout=15000)
    pg.evaluate("() => document.querySelectorAll('.aiuto').forEach(a => a.remove())")
    # spessore sotto la card, perché «Studia ora» possa scendere in fondo allo schermo (in Oggi sta in alto)
    pg.evaluate("() => { const d = document.createElement('div'); d.style.height = '1200px'; const ad = document.querySelector('.card.adesso'); ad.parentNode.insertBefore(d, ad); }")
    pg.wait_for_function(IN_FONDO, arg='.card.adesso .studia-ora')
    pg.evaluate("() => avviso('Avviso di prova in Oggi, abbastanza lungo da andare su due righe a 360 px.')")
    pg.evaluate(DUE_FOTOGRAMMI); pg.wait_for_function(FERMO)
    r = pg.evaluate(COLPITO, '.card.adesso .studia-ora')
    ok(r['avviso'] and r['pulsante'], '4. in Oggi «Studia ora» riceve il tocco con l\'avviso a schermo %s' % r)

    # 5. Scout 4 (20/12): in Calendario › Mese due avvisi impilati coprivano 14 celle (21 dic – 3 gen, 187 px) per ~7 s.
    #    Un avviso alla volta: il nuovo chiude i precedenti; uno con pulsanti lo chiude solo un altro con pulsanti (U-067: niente
    #    «Annulla» perso per un avviso informativo); gli avvisi fissi restano
    pg.evaluate("() => { document.querySelectorAll('#avvisi .avviso, .spinta-prova').forEach(x => x.remove()); vai('cal', 'mese'); }")
    pg.wait_for_selector('.mese-cella')
    pg.evaluate("""() => new Promise(ok => { avviso('✓ Fatto: 1 elemento creato', 5000, () => {});   // due creazioni a qualche secondo di distanza, come nello scout
      setTimeout(() => { avviso('Creato: Promemoria «chiamare il tutor» mar 22 dic', 7000, () => {}, [{ testo: 'Annulla', fn: () => {} }, { testo: 'Modifica', fn: () => {} }]); ok(1); }, 1600); })""")
    pg.evaluate(DUE_FOTOGRAMMI); pg.wait_for_function(FERMO)
    r = pg.evaluate("""() => { const av = [...document.querySelectorAll('#avvisi .avviso')], q = av.map(a => a.getBoundingClientRect());
      const top = Math.min(...q.map(a => a.top)), bot = Math.max(...q.map(a => a.bottom));
      return { testi: av.map(a => a.dataset.testo.slice(0, 30)), px: Math.round(bot - top),
        celle: [...document.querySelectorAll('.mese-cella')].filter(c => { const y = c.getBoundingClientRect().top + 20; return y > top && y < bot; }).length }; }""")   # celle col numero del giorno coperto
    ok(len(r['testi']) == 1 and 'Creato' in r['testi'][0] and r['celle'] <= 7, '5. in Mese due avvisi di seguito: ne resta uno, il nuovo, e nasconde il numero di al più una settimana · %s' % r)
    if os.environ.get('IMC_FOTO'): pg.screenshot(path=os.path.join(os.environ['IMC_FOTO'], 'avvisi_mese.png'))
    pg.evaluate("() => { document.querySelectorAll('#avvisi .avviso').forEach(x => x.remove()); avviso('Fine sessione di prova', 0); avviso('Nuovo avviso dopo un fisso'); }")
    ok(pg.locator('#avvisi .avviso').count() == 2 and pg.locator('#avvisi .avviso.fisso').count() == 1, '5. un avviso fisso resta quando ne arriva uno nuovo')
    pg.evaluate("() => { document.querySelectorAll('#avvisi .avviso').forEach(x => x.remove()); avviso('Dalla PWA: 3 cambiati.'); avviso('Mandati alla PWA: 2 elementi.'); }")
    ok(pg.locator('#avvisi .avviso').count() == 2, '5. due avvisi nati insieme (lettura e invio del ponte) restano entrambi')

    # 6. (21/12) «Avanti» disegnato DOPO l'avviso, senza scorrere: domanda a due opzioni, pagina già scorsa, 360×780. L'avviso nasce
    #    prima che il quiz ridisegni la barra e nessuno ricalcolava: «Avanti» restava sotto fino a 8 s
    pg = b.new_context(viewport={'width': 360, 'height': 780}, is_mobile=True, has_touch=True, locale='it-IT').new_page()
    pg.on('pageerror', lambda e: err.append(str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => conCrea(() => CreaQuiz.leggero({ titolo: 'Prova Avanti' }))")
    pg.get_by_label('Domande in JSON o testo').wait_for(timeout=15000)
    pg.get_by_placeholder("Nome della materia o dell'esame").fill('Neuroscienze')
    pg.get_by_label('Domande in JSON o testo').fill(json.dumps([{'t': 'mcq', 'q': 'Domanda %d: quale cellula conduce i segnali?' % i, 'o': ['Neurone', 'Astrocita']} for i in range(3)]))
    pg.locator('.cql-leggi').click()
    pg.wait_for_function("() => /Salva \\d+ domand/.test(document.querySelector('.cql-salva').textContent)", timeout=15000)
    pg.locator('.cql-salva').click(); pg.wait_for_selector('.qz-cert [data-cert="2"]', timeout=15000)
    pg.evaluate("() => document.querySelectorAll('#avvisi .avviso').forEach(a => a.remove())")
    pg.click('.qz-cert [data-cert="2"]')
    pg.wait_for_function(FERMO); pg.evaluate("() => document.fonts.ready")
    # spazio in fondo: lo scorrimento a 90 px è raggiungibile sempre, anche se prima della risposta la pagina è corta
    pg.evaluate("() => { const c = document.querySelector('.visore-corpo.qz'); c.style.paddingBottom = '400px'; c.scrollTop = 90; }"); pg.evaluate(DUE_FOTOGRAMMI); pg.evaluate(DUE_FOTOGRAMMI)
    prima = pg.evaluate("() => document.querySelector('.visore-corpo.qz').scrollTop")
    # avviso e risposta nello stesso istante, come faceva «Risposta registrata» (tolto il 22/12); click in pagina: nessuno scorrimento
    pg.evaluate("() => { avviso('Avviso di prova', 8000, undefined, [{ testo: 'Annulla', fn: () => {} }]); [...document.querySelectorAll('.qz-opz-b')].find(b => b.textContent.includes('Astrocita')).click(); }")
    pg.wait_for_function("(s) => (document.querySelector(s) || {}).textContent?.includes('Avanti')", arg=AVANTI)
    pg.evaluate(DUE_FOTOGRAMMI); pg.wait_for_function(FERMO)
    r = pg.evaluate(COLPITO, AVANTI)
    ok(700 < (r['top'] + r['bottom']) / 2 < 780, '6. «Avanti» è a schermo, nella fascia degli avvisi, senza scorrere (%d–%d; scorso %d, poi %d)' % (r['top'], r['bottom'], prima, pg.evaluate("() => document.querySelector('.visore-corpo.qz').scrollTop")))
    ok(r['avviso'] and r['pulsante'], '6. «Avanti» disegnato dopo l\'avviso riceve il tocco %s' % r)
    pg.screenshot(path=os.path.join(os.environ.get('IMC_FOTO', '/tmp'), 'avvisi_liberi_dopo.png'))

    # 10. (scout D, 21/12) dopo un errore «Motivo dell'errore» si sceglie subito: un avviso con «Annulla» copriva il menu
    MOTIVO = 'select[aria-label="Motivo dell’errore"]'; coperti = []; visti = 0
    pg.wait_for_selector(MOTIVO)
    for st in range(0, 400, 40):
        pg.evaluate("s => { document.querySelector('.visore-corpo.qz').scrollTop = s; if (!document.querySelector('#avvisi .avviso')) avviso('Avviso di prova', 8000, undefined, [{ testo: 'Annulla', fn: () => {} }]); }", st)
        pg.evaluate(DUE_FOTOGRAMMI); pg.wait_for_function(FERMO); r = pg.evaluate(COLPITO, MOTIVO)
        if 0 < (r['top'] + r['bottom']) / 2 < 780:
            visti += 1
            if not (r['avviso'] and r['pulsante']): coperti.append((st, r['top'], r['av']))
    ok(visti >= 3 and not coperti, '10. «Motivo dell’errore» riceve il tocco con l\'avviso a schermo, a ogni scorrimento (%d posizioni, coperto in %s)' % (visti, coperti))
    pg.evaluate("() => { document.querySelector('.visore-corpo.qz').scrollTop = 120; }"); pg.evaluate(DUE_FOTOGRAMMI); pg.wait_for_function(FERMO)

    # 7. (21/12) ricalcolo mentre la zona si sta spostando (transizione ferma al 2%): si misurava la posizione a metà strada e si sommava
    #    lo spostamento finale. Il pulsante esce, la zona scende, il pulsante torna
    pg.evaluate("() => { document.querySelectorAll('#avvisi .avviso').forEach(a => a.remove()); liberaPrincipali(); }"); pg.wait_for_function(FERMO)
    r = pg.evaluate("""async (s) => { const z = document.getElementById('avvisi'), btn = document.querySelector(s), due = () => new Promise(o => requestAnimationFrame(() => requestAnimationFrame(o)));
      const calma = async e => { while (e.getAnimations().some(a => a.playState === 'running')) await due(); };   // un ricalcolo può sostituire la transizione: non si aspetta «finished»
      avviso('Avviso uno', 8000, undefined, [{ testo: 'Annulla', fn: () => {} }]); await due(); await calma(z);
      const su = z.getBoundingClientRect().bottom; btn.classList.add('neutro'); liberaPrincipali(); getComputedStyle(z).transform;
      const an = z.getAnimations()[0]; if (!an) return { su, ferma: false }; an.pause(); an.currentTime = 6;
      btn.classList.remove('neutro'); liberaPrincipali(); z.getAnimations().forEach(a => a.play()); await due(); await calma(z);
      return { su, ferma: true, poi: z.getBoundingClientRect().bottom, top: btn.getBoundingClientRect().top }; }""", AVANTI)
    ok(r['ferma'] and r['poi'] <= r['top'] and abs(r['poi'] - r['su']) <= 2, '7. ricalcolo a transizione in corso: la zona torna sopra «Avanti», alla stessa altezza %s' % r)

    # 9. (21/12, il rosso intermittente visto da A) il pulsante che sporge dal bordo anche di 0,3 px non contava come visibile: due avvisi lo coprivano
    pg.evaluate("() => { const b = document.createElement('button'); b.className = 'btn prova-bordo'; b.textContent = 'Avanti'; b.style.cssText = 'position:fixed;left:20px;width:300px;height:47px;margin:0;z-index:1'; document.querySelector('.visore-corpo.qz').append(b); document.querySelector('dialog.visore .qz-nav .btn:not(.neutro)').classList.add('neutro'); }")   # quello vero non conta: qui decide solo il pulsante di prova
    for fondo in (779.5, 780.3, 790):
        pg.evaluate("f => { document.querySelectorAll('#avvisi .avviso').forEach(a => a.remove()); liberaPrincipali(); document.querySelector('.prova-bordo').style.top = (f - 47) + 'px'; avviso('Uno'); avviso('Due'); }", fondo)
        pg.evaluate(DUE_FOTOGRAMMI); pg.wait_for_function(FERMO); r = pg.evaluate(COLPITO, '.prova-bordo')
        ok(len(r['av']) == 2 and r['pulsante'], '9. pulsante con il fondo a %.1f px su 780: riceve il tocco con due avvisi (%s)' % (fondo, r['av']))
    pg.evaluate("() => document.querySelector('.prova-bordo').remove()")

    # 8. l'osservatore della pagina gira solo mentre c'è un avviso a schermo
    r = pg.evaluate("""async () => { const due = () => new Promise(o => requestAnimationFrame(() => requestAnimationFrame(o))), o0 = MutationObserver.prototype.observe, d0 = MutationObserver.prototype.disconnect; let vivi = 0;
      document.querySelectorAll('#avvisi .avviso').forEach(a => a.remove()); await due(); await due();
      MutationObserver.prototype.observe = function (n, o) { if (n === document.body) vivi++; return o0.call(this, n, o); };
      MutationObserver.prototype.disconnect = function () { vivi--; return d0.call(this); };
      avviso('Primo'); avviso('Secondo'); const con = vivi; document.querySelectorAll('#avvisi .avviso').forEach(a => a.remove()); await due(); await due(); const senza = vivi;
      MutationObserver.prototype.observe = o0; MutationObserver.prototype.disconnect = d0; return [con, senza]; }""")
    ok(r == [1, 0], '8. un solo osservatore con due avvisi, nessuno quando spariscono (%s)' % r)
    b.close()
srv.shutdown()
if err: print('\n'.join('FAIL ' + e for e in err)); raise SystemExit(1)
print('TUTTO OK')
