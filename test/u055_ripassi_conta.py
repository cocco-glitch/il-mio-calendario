# U-055: «Ripassa» conta le stesse cose in Oggi, in Studio › Ripassa e nella notifica del mattino.
# Prima la notifica contava solo i ripassi degli step (Ripassi.delGiorno) e Studio › Ripassa mostrava solo le flashcard:
# con 3 carte, 2 quiz da rifare e 1 appunto la notifica diceva «1 ripasso» mentre Oggi diceva «Ripassa (8)».
import os, re
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, classico
QUI = os.path.dirname(os.path.abspath(__file__))
RADICE = os.environ.get('IMC_TEST_DIST') or os.path.join(QUI, '..', 'dist')
srv, _ = servi(RADICE)
URL = ruolo_url('http://127.0.0.1:%d/index.html' % srv.server_address[1], 'owner')
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

G = '2026-11-12'
# Una cosa dovuta per sorgente, di materie diverse (chimica nello step, biologia negli appunti, storia nelle carte).
DATI = """(() => {
  Studio.schedeDi(Studio.trovaSotto('C2.1').sub).filter(x => x.tipo === 'P').forEach((x, i) => Studio.segna(x.id, { fatta: true, data: '2026-11-11', punteggio: i ? 80 : 50 }));
  const mz = Carte.nuovoMazzo('Storia moderna'); Carte.riempi(mz.id, [{ f: 'Anno della pace di Vestfalia', r: '1648' }, { f: 'Congresso di Vienna', r: '1814-1815' }, { f: 'Unità d\\'Italia', r: '1861' }]);
  const sk = Studio.schedeDi(Studio.trovaSotto('C2.1').sub)[0].id;
  Stato.salva({ id: 'sq-u055a', type: 'statq', updatedAt: 0, sk, n: 2, ok: 1, ultima: '', esito: true, neuro: { due: '2026-11-10' } });
  Stato.salva({ id: 'sq-u055b', type: 'statq', updatedAt: 0, sk, n: 2, ok: 0, ultima: '', esito: false, neuro: { due: '2026-11-12' } });
  Stato.salva(Appunti.nuovo({ id: 'ap-u055', titolo: 'Membrana cellulare', testo: '# Doppio strato\\nI fosfolipidi formano un doppio strato.\\n# Trasporto\\nIl trasporto attivo consuma ATP.', creato: '2026-11-11' }));
})()"""

with sync_playwright() as p:
    b = p.chromium.launch()
    for nome, vp in (('telefono', {'width': 360, 'height': 780}), ('desktop', {'width': 1280, 'height': 800})):
        ctx = classico(b.new_context(bypass_csp=True, viewport=vp, locale='it-IT', timezone_id='Europe/Rome'))
        ctx.route('**/cdnjs.cloudflare.com/**', lambda r: r.abort())
        pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
        pg.clock.install(time=G + 'T05:00:00+01:00')
        pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.wait_for_function("!!Studio.pkPiano() && Studio.pkStep().length >= 3")
        pg.evaluate(DATI); pg.wait_for_function("CodaRipasso.conta('%s') >= 5" % G)
        n = pg.evaluate("CodaRipasso.conta('%s')" % G)
        sorg = pg.evaluate("[...new Set(CodaRipasso.dovuti('%s').map(e => e.sorgente))].sort()" % G)
        ok(n >= 5 and {'carte', 'quiz', 'appunti'} <= set(sorg), '%s: dati di prova dovuti in più sorgenti (%d: %s)' % (nome, n, sorg))

        # Oggi
        # 19/12 (Oggi a 3 elementi): in Oggi la coda è la tessera dei ripassi; il riquadro «Ripassa (N)» sta in Studio › Ripassa (sotto)
        pg.evaluate("vai('oggi')"); pg.wait_for_selector('.og-riepilogo')
        t = pg.locator('.og-tessera', has_text='ripass')
        ok(t.count() == 1 and t.locator('b').inner_text().strip() == str(n), '%s: Oggi, tessera dei ripassi «%d»' % (nome, n))

        # Notifica del mattino: stesso numero e minuti della coda
        st = pg.evaluate("Notifiche.calcola().filter(x => x.chiave === 'studio:%s').map(x => x.testo)" % G)
        m = re.search(r'🧠 (\d+) ripass[oi] \(~(\d+) min\)', st[0]) if st else None
        mins = pg.evaluate("Math.round(CodaRipasso.dovuti('%s').reduce((t, e) => t + e.min, 0))" % G)
        ok(bool(m) and int(m.group(1)) == n, '%s: notifica del mattino conta %s come Oggi (%d) — «%s»' % (nome, m.group(1) if m else '?', n, st[0] if st else ''))
        ok(bool(m) and int(m.group(2)) == mins, '%s: notifica con i minuti della coda (%s = %d)' % (nome, m.group(2) if m else '?', mins))

        # Studio › Ripassa: la stessa coda in cima, poi le flashcard
        pg.evaluate("UI.studioVista = 'carte'; vai('studio')"); pg.wait_for_selector('[aria-label="Sezioni di Studio"]')
        rip = pg.locator('.pagina .card.ripassa')
        ok(rip.count() == 1 and ('Ripassa (%d)' % n) in rip.inner_text(), '%s: Studio › Ripassa mostra la stessa coda di Oggi (%d)' % (nome, n))
        ok(pg.get_by_role('tab', name='Ripassa').get_attribute('aria-selected') == 'true', '%s: scheda «Ripassa» selezionata' % nome)
        ok(pg.locator('.pagina').get_by_text('Storia moderna').count() >= 1, '%s: sotto la coda restano i mazzi di flashcard' % nome)
        ok(pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), '%s: niente scorrimento orizzontale' % nome)
        # Toccare una voce apre la cosa da ripassare (stesso comportamento di Oggi)
        voce = pg.locator('.pagina .card.ripassa .voce-lista')
        if voce.count():
            prima = pg.evaluate("location.hash + '|' + (UI.studioVista || '') + '|' + document.querySelectorAll('.visore, .foglio, .modale').length")
            voce.first.click()
            try: pg.wait_for_function("p => location.hash + '|' + (UI.studioVista || '') + '|' + document.querySelectorAll('.visore, .foglio, .modale').length !== p", arg=prima, timeout=4000)
            except Exception: pass
            dopo = pg.evaluate("location.hash + '|' + (UI.studioVista || '') + '|' + document.querySelectorAll('.visore, .foglio, .modale').length")
            ok(dopo != prima, '%s: la voce della coda apre la cosa da ripassare (%s → %s)' % (nome, prima, dopo))
        else: ok(False, '%s: la voce della coda apre la cosa da ripassare (nessuna voce)' % nome)
        ctx.close()
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
raise SystemExit(1 if err else 0)
