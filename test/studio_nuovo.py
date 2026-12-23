"""«Studio unico», pezzo 2 (22/12/2026, progetto in diario/progetti, via B): interruttore, barra e pagina Progressi.
- N1 spento: barra, Studio e Appunti di sempre; N2 l'interruttore sta in Altro › Studio e AI, la barra cambia e torna com'era;
- N3 Ora: il punto più debole con i numeri veri, «Allenati su queste» apre un quiz di sole domande di quel tipo, prima le sbagliate, e la risposta conta;
- N4 materia: ricordo, % del piano, punti deboli; sotto 8 risposte niente «debole»; N5 Memoria: argomenti dal più debole, tempo per strumento e totale (timer e lezioni);
- N6 ogni ingresso vecchio (esami, errori, statistiche, schede) arriva nella pagina giusta; N7 niente fuori schermo a 360 px, barra stretta in orizzontale."""
from playwright.sync_api import sync_playwright
import os
from comune import servi, ruolo_url, chiudi_rete
QUI = os.path.dirname(os.path.abspath(__file__)); srv, BASE = servi(); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
BARRA = "() => [...document.querySelectorAll('.tabbar .tab-eti')].map(e => e.textContent)"
VECCHIA = ['Oggi', 'Calendario', 'Studio', 'Biblioteca', 'Appunti', 'Altro']; NUOVA = ['Oggi', 'Calendario', 'Studio', 'Biblioteca', 'Progressi', 'Altro']
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); pg.goto(ruolo_url(BASE + 'index.html', 'ospite')); pg.wait_for_selector('.tabbar')
    pg.evaluate(open(os.path.join(QUI, 'semina_studio.js'), encoding='utf-8').read()); pg.evaluate("() => disegna()")
    testo = lambda s: ' '.join(pg.inner_text(s).split())
    ok(pg.evaluate(BARRA) == VECCHIA and pg.evaluate("() => [document.documentElement.dataset.studio, typeof StudioNuovo]") == ['', 'undefined'], 'N1 spento: barra di sempre, chunk non caricato')
    pg.evaluate("() => { UI.altroSez = 'studio'; vai('altro'); }"); sel = pg.locator('main select', has=pg.locator('option', has_text='In prova')); sel.select_option('si'); pg.evaluate("() => disegna()")
    ok(pg.evaluate(BARRA) == NUOVA and pg.evaluate("() => imp().strutturaNuova") is True, 'N2 acceso da Altro › Studio e AI: Progressi al posto di Appunti')
    pg.locator('.tabbar button', has_text='Progressi').click(); pg.wait_for_selector('.sn-grande')
    d = testo('.sn-debole'); ok('Domande applicative' in d and 'Fisiologia: ne hai sbagliate 7 su 10, contro 3 su 14 degli altri tipi.' in d, 'N3 il punto più debole con i numeri veri (%s)' % d)
    ok(pg.evaluate("() => { const c = [.7, .84, .85, .96, 1].map(coloreRicordo); return c[0] === c[1] && c[2] === c[3] && c[3] === c[4] && c[1] !== c[2] && coloreRicordo(.5) !== c[0]; }"), 'N4 il colore del ricordo ha tre fasce, come la parola')
    m = testo('[data-sez=schede]'); ok(all(x in m for x in ('Fisiologia', 'esame tra 20 giorni', 'ricordo oggi', '17% del piano', '1 punto debole', '3 giuste su 10')) and '8 giuste su 10' not in m, 'N4 la materia: ricordo, piano, punti deboli (%s)' % m)
    eco = ' '.join(pg.locator('.sn > .card', has_text='Economics').inner_text().split()); ok('0 punti deboli' in eco and 'giuste su' not in eco and 'trabocchetto' not in m, 'N4 con meno di 8 risposte nessun «debole» (%s)' % eco)
    pg.click('.sn-debole .btn'); pg.wait_for_selector('.visore .qz-q, .visore [data-k]')
    q = pg.evaluate("() => tipiDeboli()[0].tipo"); v = testo('.visore'); ok(q == 'Applicativo' and 'Domande applicative' in v and '10 domande' in v, 'N3 «Allenati» apre il quiz di quel tipo (%s)' % v[:120])
    prima = pg.evaluate("() => Stato.tutti('statq').filter(s => s.n > 1).length"); testoQ = v
    ordine = pg.evaluate("""() => new Promise(r => { const f = QuizRifare.apriLista; QuizRifare.apriLista = x => { QuizRifare.apriLista = f; r(x.domande.map(d => [d.lv, (Stato.prendi('sq-' + d.id) || {}).esito])); }; StudioNuovo.allenati('FIS', 'Applicativo'); })""")
    ok(len(ordine) == 10 and all(x[0] == 'Applicativo' for x in ordine) and [x[1] for x in ordine] == [False] * 7 + [None] + [True] * 2, 'N3 solo quel tipo, prima le sbagliate, poi la mai vista, poi le giuste (%s)' % ordine)
    eco = pg.evaluate("""() => new Promise(r => { const f = QuizRifare.apriLista; QuizRifare.apriLista = x => { QuizRifare.apriLista = f; r(x.domande.map(d => d.id).sort()); }; StudioNuovo.allenati('ECO', 'Applicativo'); })""")
    ok(eco == ['qc-e1-2', 'qc-e1-3'], 'N3 solo le domande di quella materia (%s)' % eco)
    sog = pg.evaluate("""() => { const t = () => tipiDeboli().map(x => x.tipo), g = Stato.prendi('prog-qc-f1'), con = (k, n) => { Stato.salva({ ...g, deboli: g.deboli.map(x => x[0] === 'Sbarramento' ? [x[0], k, n] : x) }, true); return t(); }, r = [t(), con(9, 15), con(10, 15)]; Stato.salva(g, true); return [...r, t()]; }""")
    ok(sog == [['Applicativo'], ['Applicativo', 'Sbarramento'], ['Applicativo'], ['Applicativo']], 'N3 debole solo se è certo: 8 su 10 e 14 su 20 no, 13 su 20 sì (%s)' % sog)
    pg.locator('.visore .qz-cert button').first.click(); pg.locator('.visore [data-k]').first.click(); dopo = pg.wait_for_function("n => { const x = Stato.tutti('statq').filter(s => s.n > 1).length; return x > n && x; }", arg=prima).json_value(); ok(dopo == prima + 1, 'N3 la risposta aggiorna la domanda, e solo quella (%s)' % [prima, dopo])
    pg.evaluate("() => { document.querySelectorAll('dialog[open]').forEach(d => d.close()); document.querySelectorAll('.visore').forEach(v => v.remove()); UI.progVista = 'memoria'; vai('progressi'); }")
    pg.wait_for_function("() => document.querySelectorAll('.sn .sn-punto').length > 2 && document.querySelector('.sn .debole-riga')")
    r = pg.evaluate("() => [[...document.querySelectorAll('.sn .voce-titolo')].map(e => e.textContent), Esito.argomenti({ chiave: '', chiavi: [], nome: '', data: ymd(oggi()), materie: [], pianoId: 'ai-fis' }).filter(a => a[2] != null).sort((a, b) => a[2] - b[2]).map(a => a[1])]")
    ok(r[1] and [x for x in r[0] if x in r[1]] == r[1] and 'Market equilibrium' in r[0], 'N5 argomenti dei due piani, dal più debole (%s)' % r)
    t = testo('.sn'); ok('Lezioni 1 h 30 min' in t and 'Libro 45 min' in t and '5 h 15 min ultimi 7 giorni' in t and 'gli stessi minuti contano una volta' in t, 'N5 tempo per strumento e totale: timer 3 h 45 + lezioni 1 h 30')
    dove = {}
    for v in ('esami', 'errori', 'statistiche', 'schede', 'piano'):
        pg.evaluate("v => vaiStudio(v)", v); dove[v] = pg.evaluate("() => [UI.scheda, UI.scheda === 'progressi' ? UI.progVista : '', document.querySelector('.tabbar .attivo .tab-eti').textContent]")
    ok(dove == {'esami': ['progressi', 'esami', 'Progressi'], 'errori': ['progressi', 'ora', 'Progressi'], 'statistiche': ['progressi', 'ora', 'Progressi'], 'schede': ['progressi', 'ora', 'Progressi'], 'piano': ['studio', '', 'Studio']}, 'N6 gli ingressi di prima arrivano alla pagina giusta (%s)' % dove)
    largo = []
    for v in ('ora', 'memoria', 'esami'): pg.evaluate("v => { UI.progVista = v; vai('progressi'); }", v); largo += pg.evaluate("() => [...document.querySelectorAll('main *, .tabbar *')].filter(e => e.getBoundingClientRect().right > innerWidth + 1 || e.matches('main button, .voce-titolo, .tab-eti') && e.scrollWidth > e.clientWidth + 1).map(e => e.className + ' ' + e.textContent.slice(0, 30))")
    basso = pg.evaluate("() => [...document.querySelectorAll('main button, main summary')].filter(e => e.offsetHeight && e.offsetHeight < 36).map(e => e.textContent.slice(0, 30))")
    ok(not largo and not basso, 'N7 a 360 px niente fuori schermo o tagliato (%s %s)' % (largo[:4], basso[:4]))
    pg.set_viewport_size({'width': 1180, 'height': 820}); w = pg.evaluate("() => document.querySelector('.tabbar').getBoundingClientRect().width"); pg.set_viewport_size({'width': 360, 'height': 780}); ok(w == 92, 'N7 in orizzontale la barra è larga 92 px (%s)' % w)
    pg.evaluate("() => { const i = imp(); i.strutturaNuova = false; Stato.salva(i); }"); pg.wait_for_function("() => document.querySelector('.tabbar').textContent.includes('Appunti')")
    ok(pg.evaluate(BARRA) == VECCHIA and pg.evaluate("() => [UI.scheda, UI.studioVista]") == ['studio', 'statistiche'], 'N2 spento mentre sei in Progressi: torni a Studio › Progressi, barra di prima')
    b.close()
print('\n' + ('TUTTO OK' if not err else '%d FALLITI: %s' % (len(err), err)))
raise SystemExit(1 if err else 0)
