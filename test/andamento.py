"""I7 (23/12/2026, scelta dell'utente): «Andamento» delle simulazioni come linea, con date in italiano, al posto dell'elenco di barre.
- A le simulazioni di un piano stanno in un grafico solo, dalla prima all'ultima; le altre per nome; con una prova sola niente grafico;
- B ogni punto sta all'altezza del suo punteggio (0% in fondo, 100% in cima), anche con una penalità sotto zero;
- C toccando o arrivando con il Tab su un punto si legge la prova; all'inizio c'è l'ultima; D tutti i numeri nell'elenco; E solo le ultime 12 nel grafico;
- F date in italiano, niente fuori dallo schermo a 360 px e testo 1,25, punti larghi almeno 24 px e mai sovrapposti.
Uso: python3 test/andamento.py (IMC_TEST_DIST = un'altra build)"""
import os, re
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, chiudi_rete, FERMO
srv, BASE = servi(); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
def sim(i, data, nome, pct, **k): return {'id': 'sim-' + str(i), 'type': 'simulazione', 'updatedAt': 1, 'data': data, 'ora': '10:00', 'fileId': 'app', 'nome': nome, 'pct': pct, 'giuste': round(max(0, pct) / 10), 'totale': 10, 'minuti': 30, 'limite': 50, **k}
PIANO = {'id': 'pk-p1', 'type': 'pacchetto', 'updatedAt': 1, 'contenuto': {'tipo': 'piano', 'id': 'p1', 'titolo': 'Esame di Economics', 'aggiornato': '', 'giorniTeoria': 1, 'giorni': []}}
DATI = [PIANO, sim(1, '2026-10-02', 'Simulazione 1', 0, piano='p1'), sim(2, '2026-11-14', 'Simulazione 2', 55, piano='p1'), sim(3, '2026-12-20', 'Simulazione 3', 100, piano='p1'), sim(4, '2026-12-01', 'Statistics', 70)] \
    + [sim(20 + i, '2026-12-%02d' % (i + 1), 'Tutte le materie', -5 if i == 13 else 40 + i) for i in range(14)]
APRI = "async () => { document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove()); await caricaMotoreStudio(); await caricaChunk('quiz-configura.js', () => typeof apriStoricoSimulazioni !== 'undefined'); apriStoricoSimulazioni(); }"
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', device_scale_factor=2); chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); pg.goto(ruolo_url(BASE + 'index.html', 'ospite')); pg.wait_for_selector('.tabbar')
    pg.evaluate("l => Stato.unisci(l)", DATI); pg.evaluate(APRI); pg.wait_for_selector('dialog[open] h3'); pg.wait_for_function(FERMO)
    sez = pg.evaluate("() => [...document.querySelectorAll('.an-prova')].map(e => [e.querySelector('b').textContent, e.querySelectorAll('.an-punto').length, e.querySelectorAll('li').length])")
    ok(sez == [['Esame di Economics', 3, 3], ['Tutte le materie', 12, 14], ['Statistics', 0, 0]], 'A, D, E un grafico per piano o nome, 12 punti al massimo, tutti nell’elenco (%s)' % sez)
    if sez:
        alt = pg.evaluate("() => [...document.querySelectorAll('.an-prova')].slice(0, 2).map(e => { const a = e.querySelector('.an-area').getBoundingClientRect(); return [...e.querySelectorAll('.an-punto')].map(b => { const r = b.getBoundingClientRect(); return Math.round((a.bottom - r.top - r.height / 2) / a.height * 100); }); })")
        ok(alt[0] == [0, 55, 100] and alt[1] == [42 + i for i in range(11)] + [0], 'B altezza = punteggio, sotto zero sta in fondo (%s)' % alt)
        lin = pg.evaluate("() => { const e = document.querySelector('.an-prova'), l = e.querySelector('polyline').getBoundingClientRect(), a = e.querySelector('.an-area').getBoundingClientRect(); return [l.left - a.left, l.right - a.right, l.top - a.top, l.bottom - a.bottom].map(x => Math.round(Math.abs(x))); }")
        ok(max(lin) <= 2, 'B la linea passa per i punti (%s)' % lin)
        d = pg.locator('.an-prova').first.locator('.an-detto'); t0 = d.inner_text(); pg.locator('.an-prova').first.locator('.an-punto').nth(1).click(); t1 = d.inner_text(); pg.keyboard.press('Shift+Tab'); t2 = d.inner_text()
        ok(t0 == '20 dicembre 2026 · 100% · 10 giuste su 10' and t1.startswith('14 novembre 2026 · 55%') and t2.startswith('2 ottobre 2026 · 0%'), 'C ultima prova, poi quella toccata, poi col Tab (%s | %s | %s)' % (t0, t1, t2))
        for s in (1, 1.25):
            pg.evaluate("s => document.documentElement.style.setProperty('--scala', String(s))", s); pg.wait_for_function(FERMO)
            f = pg.evaluate("""() => { const D = document.querySelector('dialog[open]') || document.querySelector('.foglio'), P = [...document.querySelectorAll('.an-prova')][1], r = [...P.querySelectorAll('.an-punto')].map(b => b.getBoundingClientRect());
              return [[...D.querySelectorAll('*')].filter(e => e.getClientRects().length && (e.getBoundingClientRect().right > innerWidth + 1 || e.getBoundingClientRect().left < -1)).map(e => e.className + ''), Math.min(...r.map(x => x.width)), Math.min(...r.slice(1).map((x, i) => x.left + x.width / 2 - r[i].left - r[i].width / 2))]; }""")
            ok(not f[0] and f[1] >= 24 and f[2] >= 13, 'F testo %s: niente fuori, punti larghi %d px, a %d px l’uno dall’altro (%s)' % (s, f[1], f[2], f[0][:3]))
            if os.environ.get('FOTO'): pg.screenshot(path='%s/andamento_%s.png' % (os.environ['FOTO'], s))
    # G (23/12, verifica di D): esami diversi non si uniscono: due piani con lo stesso titolo, due eliminati, «Quiz 2026» e «Quiz 2027»; nome lungo
    pg.evaluate("l => { document.querySelectorAll('.foglio-sfondo').forEach(x => x.remove()); for (const r of [...Stato.tutti('simulazione'), ...Stato.tutti('pacchetto')]) Stato.elimina(r.id); return Stato.unisci(l.map(r => ({ ...r, updatedAt: Date.now() + 1000 }))); }",
        [{**PIANO, 'id': 'pk-e%d' % n, 'contenuto': {**PIANO['contenuto'], 'id': 'e%d' % n, 'titolo': 'Economia'}} for n in (1, 2)]
        + [sim('g%d' % n, '2026-12-%02d' % (n + 1), nome, pct, **k) for n, (nome, pct, k) in enumerate([('Simulazione 1', 40, {'piano': 'e1'}), ('Simulazione 1', 90, {'piano': 'e2'}), ('Simulazione 2', 60, {'piano': 'e1'}), ('Simulazione 2', 95, {'piano': 'e2'}),
            ('Economia', 10, {}), ('Simulazione 1', 30, {'piano': 'x1'}), ('Simulazione 1', 80, {'piano': 'x2'}), ('Simulazione 2', 35, {'piano': 'x1'}), ('Quiz 2026', 50, {}), ('Quiz 2027', 70, {}), ('Q' * 70, 55, {})])])
    pg.evaluate(APRI); pg.wait_for_selector('dialog[open] h3'); pg.wait_for_function(FERMO)
    g = pg.evaluate("() => [...document.querySelectorAll('.an-prova')].map(e => [e.querySelector('b').textContent, [...e.querySelectorAll('li')].map(x => +/(\\d+)%/.exec(x.textContent)[1]).reverse()])"); d = dict((k, v) for k, v in g)
    ok(len(d) == len(g) == 8 and sorted(v for v in d.values() if v) == [[30, 35], [40, 60], [90, 95]] and sum('Piano eliminato · ' in k for k in d) == 2 and sum(k.startswith('Economia · ') for k in d) == 3 and 'Quiz 2026' in d and 'Quiz 2027' in d, 'G otto serie separate, le uguali si distinguono dalle date (%s)' % g)
    ok(pg.evaluate("() => Math.max(...[...document.querySelectorAll('.an-prova b')].map(e => e.getBoundingClientRect().right)) <= innerWidth"), 'G un nome lungo senza spazi va a capo')
    ok(not re.search(r'\d{4}-\d\d-\d\d', pg.inner_text('dialog[open]')), 'F nessuna data scritta al contrario')
    b.close()
print('TUTTO OK andamento delle simulazioni' if not err else 'ERRORI: %d' % len(err)); raise SystemExit(1 if err else 0)
