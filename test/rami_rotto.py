"""N59 (27/12/2026, soglia C4 di D): se il layout nuovo si rompe all'avvio, l'app torna da sola a quello di prima, senza cancellare niente.
Il guasto è messo apposta in fondo a un pezzo vero. Errore: si torna subito. Blocco o pagina vuota: non danno errori, quindi al terzo avvio.
Il contrario conta uguale: chi apre e chiude in fretta, o non sblocca l'app, non deve ritrovarsi il layout spento."""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, chiudi_rete, attesa
srv, BASE = servi(); err = []
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else ' -> %s' % (d,)))
    if not c: err.append(m)
VECCHIE, NUOVE = 'Oggi,Calendario,Studio,Biblioteca,Appunti,Altro', 'Home,Calendario,Studio,Biblioteca,Wind'
VOCI = "() => [...document.querySelectorAll('.tabbar .tab-eti')].map(e => e.textContent).join()"
CHIAVI = "() => ['imc-rami', 'imc-rami-su'].map(k => localStorage.getItem(k))"
CADE, GIRA = "() => { throw new Error('guasto messo apposta'); }", '() => { for (;;); }'
# (nome, pezzo, che cosa si aggiunge in fondo, avvii prima di tornare al layout di prima)
GUASTI = [('la schermata dà errore', 'rami.js', 'Rami.vista = ' + CADE, 1), ('la barra dà errore', 'rami.js', 'Rami.barra = ' + CADE, 1), ('la testata dà errore', 'rami.js', 'Rami.dopo = ' + CADE, 1), ('il percorso dà errore', 'rami.js', 'Rami.dove = ' + CADE, 1),
          ('i disegni comuni danno errore', 'rami.js', 'RamiPezzi.testa = ' + CADE, 1), ('gli stili danno errore', 'rami.js', 'RamiPezzi.stili = ' + CADE, 1),
          ('si blocca caricandosi', 'rami.js', 'for (;;);', 3), ('la schermata si blocca', 'rami.js', 'Rami.vista = ' + GIRA, 3), ('la Home si blocca', 'home-nuova.js', 'RamiHome.radice = ' + GIRA, 3), ('la pagina resta vuota', 'rami.js', "Rami.dopo = a => a.replaceChildren()", 3)]
with sync_playwright() as p:
    b = p.chromium.launch(); cdp = b.new_browser_cdp_session()
    def butta(g):   # come chi chiude a mano un'app bloccata: g.close() aspetta la pagina, che non risponde più
        for x in cdp.send('Target.getTargets')['targetInfos']:
            if x['type'] == 'page' and BASE in x['url']: cdp.send('Target.closeTarget', {'targetId': x['targetId']})
        ok(g.is_closed() or attesa(g.wait_for_event, 'close', timeout=9000) is not None, 'la pagina ferma si chiude')
    def nuovo():
        c = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce'); chiudi_rete(c, forza=True); g = apri(c); g.wait_for_selector('.tabbar')
        g.evaluate("async () => { Stato.salva({ id: 'ev-1', type: 'evento', updatedAt: 0, titolo: 'Visita', inizio: ymd(oggi()) + 'T10:00', fine: ymd(oggi()) + 'T11:00', tuttoIlGiorno: false, categoriaId: '' }, true); await Stato.scritto(); localStorage.setItem('imc-rami', '1'); }"); g.close(); return c
    def apri(c): g = c.new_page(); g.goto(ruolo_url(BASE + 'index.html', 'ospite'), wait_until='commit'); return g
    def guasta(codice):
        def fai(rotta): r = rotta.fetch(); rotta.fulfill(response=r, body=r.text() + '\n;' + codice + ';')
        return fai
    n = 0
    for nome, pezzo, codice, avvii in GUASTI:
        c = nuovo(); c.route('**/%s*' % pezzo, guasta(codice)); visti = []
        for i in range(avvii - 1):   # avvii a vuoto: una pagina bloccata non risponde nemmeno a Playwright, si aspetta e si chiude da fuori
            g = apri(c); visti.append(attesa(g.wait_for_event, 'close', timeout=4000)); butta(g)
        g = apri(c); su = attesa(g.wait_for_function, "v => [...document.querySelectorAll('.tabbar .tab-eti')].map(e => e.textContent).join() === v", arg=VECCHIE, timeout=15000); visti.append(su)
        if su: r = [g.evaluate(CHIAVI), g.locator('#avvisi', has_text='Il nuovo layout si è fermato').count(), g.evaluate("() => !!Stato.prendi('ev-1')"), 'Visita' in g.inner_text('main')]
        else: r = None
        giusto = visti == [False] * (avvii - 1) + [True] and r == [[None, None], 1, True, True]; n += giusto; ok(giusto, 'C4 %s: al %s torna quello di prima, lo dice, i dati ci sono' % (nome, 'primo avvio' if avvii == 1 else 'terzo avvio'), [visti, r])
        if giusto:   # e a pezzo riparato si riaccende
            c.unroute('**/%s*' % pezzo); g.evaluate("localStorage.setItem('imc-rami', '1')"); g.reload(); ok(attesa(g.wait_for_selector, '.rm-ing', timeout=15000) and g.evaluate(VOCI) == NUOVE, 'C4 %s: riparato, si riaccende' % nome)
        c.close()
    ok(n == 10, 'C4 in tutto %d su 10' % n)
    # falsi scatti: 20 avvii interrotti da chi usa l'app, quattro di fila per ogni momento. La pagina che se ne va prima si nasconde, come sul telefono
    BLOCCATA = "addEventListener('DOMContentLoaded', () => { Blocco.ferma = () => true; })"
    for momento, fermo in (('appena aperta', None), ('mentre arriva il layout', 'rami.js'), ('mentre arriva la Home', 'home-nuova.js'), ('durante un aggiornamento', None), ('senza sbloccarla', None)):
        c = nuovo(); conti = []
        if fermo: c.route('**/%s*' % fermo, lambda rotta: None)   # la rete lenta: la richiesta resta aperta
        for i in range(4):
            g = c.new_page(); g.add_init_script(BLOCCATA if 'sblocc' in momento else ''); g.goto(ruolo_url(BASE + 'index.html', 'ospite'), wait_until='commit')
            if momento != 'appena aperta': g.wait_for_function("() => localStorage.getItem('imc-rami-su')")
            if 'Home' in momento or 'aggiorn' in momento: g.wait_for_selector('.rm-ing')
            if 'aggiorn' in momento: g.reload(wait_until='commit'); g.wait_for_function("() => typeof Rami !== 'undefined'")
            if 'sblocc' in momento: g.wait_for_function("() => typeof Rami !== 'undefined'"); conti.append(g.locator('.tabbar').count())
            g.goto('about:blank'); g.close()
        if fermo: c.unroute('**/%s*' % fermo)
        g = apri(c); ok(attesa(g.wait_for_selector, '.rm-ing', timeout=15000) and g.evaluate(CHIAVI)[0] == '1' and not any(conti), 'C4 quattro avvii di fila chiusi %s: il layout nuovo resta' % momento, [g.evaluate(CHIAVI), conti])
        if fermo is None and not conti: ok(attesa(g.wait_for_function, "() => localStorage.getItem('imc-rami-su') === null", timeout=9000), 'C4 e ad app viva il conto si azzera')
        c.close()
    b.close()
srv.shutdown(); print('TUTTO OK rami_rotto' if not err else 'FALLITI: %d' % len(err)); sys.exit(1 if err else 0)
