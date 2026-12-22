"""«Studio unico», correzioni prima dell'accensione (22/12/2026, regressione di D, via B). Interruttore acceso, 360 px, dati sintetici (semina_studio.js).
- A1 titoli lunghissimi (piano da 115 caratteri, parola senza spazi): niente fuori schermo in Oggi, Materiali e foglio della voce;
- A2 carte: «da ripassare» e «nuove» separate, come in Oggi; il prossimo passo e Progressi contano quelle che si aprono davvero (tetto delle nuove);
- A4 Appunti da un ingresso vecchio riparte senza la ricerca di prima; B2 accesa da un altro dispositivo mentre sei in Appunti → Materiali;
- B1 «Flashcard da creare»: la carta finisce nel mazzo dell'argomento sotto quello del piano; se annulli non resta un mazzo vuoto;
- B3 «?» in Progressi ha i suoi suggerimenti; C1 una domanda sbagliata oggi torna alla sua scadenza, come in Oggi, ma il quiz non risulta a posto.
Uso: python3 test/studio_accensione.py"""
from playwright.sync_api import sync_playwright
import os
from comune import servi, ruolo_url, chiudi_rete
QUI = os.path.dirname(os.path.abspath(__file__)); srv, BASE = servi(os.environ.get('IMC_TEST_DIST')) if os.environ.get('IMC_TEST_DIST') else servi(); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
FUORI = """s => [...document.querySelectorAll(s)].filter(e => e.getClientRects().length && (e.getBoundingClientRect().right > innerWidth + 1 || e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).overflow === 'visible' && getComputedStyle(e).display !== 'inline')).map(e => e.className + ' ' + e.textContent.slice(0, 20)).slice(0, 4)"""
VOCE = """uid => { const p = Studio.pkPiani().find(x => x.id === 'ai-fis'); for (const g of p.giorni) for (const v of g.voci) if (v.uid === uid && !v.isRipassoFSRS) { StudioNuovo.voce(v, p, g).apri(); return v.k; } }"""
CHIUDI = "() => document.querySelectorAll('dialog[open]').forEach(d => d.close())"
with sync_playwright() as p:
    b = p.chromium.launch()
    def pagina(acceso=True):
        ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); chiudi_rete(ctx, forza=True)
        g = ctx.new_page(); g.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); g.goto(ruolo_url(BASE + 'index.html', 'ospite')); g.wait_for_selector('.tabbar')
        g.evaluate(open(os.path.join(QUI, 'semina_studio.js'), encoding='utf-8').read())
        if acceso: g.evaluate("() => { const i = imp(); i.strutturaNuova = true; Stato.salva(i); }")
        return g
    def materiali(g): g.evaluate("() => { UI.studioVista = 'materiali'; UI.matTipo = ''; UI.matCerca = ''; vai('studio'); }"); g.wait_for_selector('.sn-elenco .voce-lista')
    # B2 si parte spenti, in Appunti; l'altro dispositivo accende
    pg = pagina(False); pg.evaluate("() => vai('appunti')"); pg.evaluate("() => { const i = imp(); i.strutturaNuova = true; Stato.salva(i); disegna(); }")
    ok(pg.evaluate("() => [UI.scheda, UI.studioVista, UI.matTipo]") == ['studio', 'materiali', 'app'], 'B2 accesa da un altro dispositivo mentre sei in Appunti: passi a Materiali › Appunti (%s)' % pg.evaluate("() => [UI.scheda, UI.studioVista, UI.matTipo]"))
    # A2
    materiali(pg); sotto = pg.evaluate("() => Materiali.tutto().l.filter(m => m.t === 'carte').map(m => [m.sotto, m.n])")
    d = pg.evaluate("() => { const g = ymd(new Date()), o = {}; for (const m of Carte.mazzi()) { const v = Carte.voci([m.id]).filter(x => x.c.mazzo === m.id).map(Carte.mem); if (v.length) o[m.nome] = [v.filter(x => x && x.due <= g && x.ultimo !== g).length, v.filter(x => !x).length]; } return Object.values(o); }")
    att = sorted((('%d da ripassare' % r if r else '') + (' · ' if r and n else '') + (('%d nuov%s' % (n, 'a' if n == 1 else 'e')) if n else '') or 'a posto') for r, n in d)
    ok(sorted(x[0].split(' · ', 1)[1] for x in sotto) == att and any('nuov' in x for x in att) and any('ripassare' in x for x in att), 'A2 carte da ripassare e nuove contate a parte (%s)' % sotto)
    r = pg.evaluate("""() => { const i = imp(), prima = i.carteNuove; i.carteNuove = 2; Stato.salva(i); for (const m of Stato.tutti('statq')) Stato.elimina(m.id); const p = Studio.pkPiani().find(x => x.id === 'ai-fis'); let v, g; for (g of p.giorni) if (v = g.voci.find(x => x.uid === 'U3')) break;
      StudioNuovo.voce(v, p, g).apri(); const t = document.querySelector('dialog[open] .card .sn-grande').textContent, n = Carte.coda([mazzoPiano('ai-fis', 'U3')], undefined, true).length; i.carteNuove = prima; Stato.salva(i); return [t, n, Carte.voci([mazzoPiano('ai-fis', 'U3')]).length]; }"""); pg.evaluate(CHIUDI)
    ok(r[1] == 2 < r[2] and r[0] == 'Ripassa 2 carte', 'A2 prossimo passo: le carte che si aprono davvero, col tetto delle nuove (%s)' % r)
    # A4
    pg.evaluate("() => { UI.matCerca = 'zzz'; vai('oggi'); vai('appunti'); }"); pg.wait_for_selector('.sn-elenco')
    ok(pg.evaluate("() => UI.matCerca") == '' and pg.locator('.sn-elenco .voce-lista').count() > 0, 'A4 Appunti da un ingresso vecchio: la ricerca di prima è azzerata')
    # B3
    pg.evaluate("() => { UI.progVista = 'ora'; vai('progressi'); }"); pg.wait_for_selector('.sn [role=tablist]'); pg.evaluate("() => conAiuti(() => Aiuti.mostra(), true)")
    pg.wait_for_selector('.aiuto, #avvisi .avviso'); t = pg.evaluate("() => document.querySelector('.aiuto')?.textContent || ''"); ok('punto più debole' in t and 'Esami' in t, 'B3 «?» in Progressi spiega Ora, Memoria ed Esami (%s)' % t[:60]); pg.keyboard.press('Escape')
    # B3b (CI 51079306598): un ridisegno (un chunk arrivato tardi, una sync) toglieva il suggerimento aperto dal «?» e nessuno lo riapriva
    AI = "() => document.querySelector('.aiuto')?.dataset.aiuto || ''"
    pg.evaluate("() => { vai('oggi'); Aiuti.mostra(); }"); pg.locator('.aiuto .btn', has_text='Avanti').click(); sec = pg.evaluate(AI); subito = pg.evaluate("() => { disegna(); return document.querySelectorAll('.aiuto').length; }")
    pg.wait_for_selector('.aiuto'); ok(sec and subito == 0 and pg.evaluate(AI) == sec and pg.locator('.aiuto').count() == 1, 'B3b la pagina si ridisegna: torna lo stesso suggerimento, il secondo (%s)' % pg.evaluate(AI))
    FERMO = "() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => setTimeout(() => r(document.querySelectorAll('.aiuto').length), 60))))"
    pg.evaluate("() => { Aiuti.mostra(); vai('studio'); }"); a = pg.evaluate(FERMO); pg.evaluate("() => { vai('oggi'); Aiuti.mostra(); }"); pg.keyboard.press('Escape'); pg.evaluate("() => disegna()"); z = pg.evaluate(FERMO)
    ok(a == 0 and z == 0, 'B3b cambiata schermata, o chiuso con Esc: non torna (%s, %s)' % (a, z))
    # B1
    pg = pagina(); ha = "() => [!!Stato.prendi(mazzoPiano('ai-fis', 'U4')), Carte.voci([mazzoPiano('ai-fis', 'U4')]).length]"
    pg.evaluate("() => vaiStudio('piano', { piano: 'ai-fis' })"); pg.wait_for_selector('.sn-pal', state='attached'); prima = pg.evaluate(ha)
    def editor():
        """Apre «Flashcard» dalla voce; False se arriva il foglio Crea generico (il difetto)."""
        pg.evaluate(VOCE, 'U4'); pg.locator('dialog[open] .sn-foglio .voce-lista', has_text='Flashcard').click()
        pg.wait_for_function("() => document.querySelectorAll('.foglio textarea').length === 2 || /Da dove parto/.test(document.body.textContent)"); return pg.evaluate("() => document.querySelectorAll('.foglio textarea').length === 2")
    e1 = editor(); pg.evaluate(CHIUDI); a = pg.evaluate(ha); e2 = e1 and editor()
    if e2:
        pg.locator('.foglio textarea').nth(0).fill('Quale ione lega la troponina C?'); pg.locator('.foglio textarea').nth(1).fill('Il calcio'); pg.get_by_role('button', name='Salva').click(); pg.wait_for_function("() => Carte.voci([mazzoPiano('ai-fis', 'U4')]).length")
    pg.evaluate("() => new Promise(r => setTimeout(r, 120))"); pg.evaluate(CHIUDI); z = pg.evaluate(ha)
    g = pg.evaluate("() => { const m = Stato.prendi(mazzoPiano('ai-fis', 'U4')); return m && [m.nome, m.padre === mazzoPiano('ai-fis'), !!Stato.prendi(m.padre), Materiali.stato(Materiali.di('ai-fis', 'U4')).carte]; }")
    ok(prima == a == [False, 0] and z == [True, 1] and g == ['Contrazione muscolare', True, True, 1], 'B1 la carta scritta dalla voce sta nel mazzo dell’argomento; annullando non nasce niente (%s, %s, %s)' % (a, z, g))
    # C1
    c1 = pg.evaluate("""() => { const q = CreaQuiz.tutti().find(r => r.id === 'qc-f1'), dom = ymd(piuGiorni(oggi(), 1)); for (const d of q.domande) { const s = Stato.prendi('sq-' + d.id); Stato.salva({ ...(s || {}), id: 'sq-' + d.id, type: 'statq', sk: q.id, n: 1, ok: 0, ultima: ymd(oggi()), esito: false, neuro: { due: dom, s: 1, d: 5, ultimo: ymd(oggi()), tag: [] } }, true); }
      const m = Materiali.tutto().l.find(x => x.id === q.id), ieri = Stato.prendi('sq-' + q.domande[0].id); const fuori = [m.n, m.st, QuizRifare.dovute().filter(s => s.sk === q.id).length];
      Stato.salva({ ...ieri, neuro: { ...ieri.neuro, due: ymd(oggi()) } }, true); return [fuori, Materiali.tutto().l.find(x => x.id === q.id).n]; }""")
    ok(c1 == [[0, 1, 0], 1], 'C1 sbagliate oggi: tornano alla scadenza come in Oggi, il quiz resta «da riprendere» (%s)' % c1)
    tit = pg.evaluate("""() => { const p = Studio.pkPiani().find(x => x.id === 'ai-fis'); let v, g; for (g of p.giorni) if (v = g.voci.find(x => x.uid === 'U1')) break; Stato.elimina('sq-qc-f1-0'); for (const d of CreaQuiz.tutti().find(r => r.id === 'qc-f1').domande) { const s = Stato.prendi('sq-' + d.id); if (s) Stato.salva({ ...s, n: 1, esito: false, neuro: { ...s.neuro, due: ymd(piuGiorni(oggi(), 1)) } }, true); else Stato.salva({ id: 'sq-' + d.id, type: 'statq', sk: 'qc-f1', n: 1, ok: 0, ultima: ymd(oggi()), esito: false, neuro: { due: ymd(piuGiorni(oggi(), 1)), s: 1, d: 5, ultimo: ymd(oggi()), tag: [] } }, true); }
      for (const c of Carte.carteDi(mazzoPiano('ai-fis', 'U1'))) Stato.salva({ id: 'mem-cr-' + c.id, type: 'memoria', er: 'carta:' + c.id, s: 9, d: 5, reps: 1, ultimo: ymd(oggi()), due: ymd(piuGiorni(oggi(), 9)) }, true);
      StudioNuovo.voce(v, p, g).apri(); return document.querySelector('dialog[open] .card .sn-grande').textContent; }"""); pg.evaluate(CHIUDI)
    ok(not tit.startswith('Rifai') and tit != 'Fai il quiz', 'C1 prossimo passo: né «Rifai» né «Fai il quiz» per domande che tornano domani (%s)' % tit)
    # A1
    pg.evaluate("""() => { const r = Stato.prendi('pk-ai-fis'), c = structuredClone(r.contenuto); c.titolo = 'Fisiologia umana e neurofisiologia clinica con elementi di biofisica delle membrane e della contrazione muscolare avanzata'; c.unita[0].titolo = 'Elettroencefalograficamenteindistinguibilissimoipopotassiemicamente'; Stato.salva({ ...r, contenuto: c });
      }"""); materiali(pg)
    f1 = pg.evaluate(FUORI, 'main .card, main .card-testa > *, main .voce-titolo'); w1 = pg.evaluate("() => document.querySelector('main').scrollWidth <= document.querySelector('main').clientWidth")
    pg.evaluate("() => vaiStudio('piano', { piano: 'ai-fis' })"); pg.evaluate(VOCE, 'U1'); pg.wait_for_selector('dialog[open] .sn-foglio'); f2 = pg.evaluate(FUORI, 'dialog[open] .sn-foglio, dialog[open] .sn-foglio h2, dialog[open] .sn-foglio .card'); pg.evaluate(CHIUDI)
    f3 = pg.evaluate("""() => { vai('oggi'); const e = document.querySelector('.og-stato') || document.querySelector('main').appendChild(h('button.btn-testo.og-stato', { type: 'button' })); e.textContent = 'Elettroencefalograficamenteindistinguibilissimoipopotassiemicamente, esame tra 20 giorni'; const r = e.getBoundingClientRect(); return e.scrollWidth <= e.clientWidth + 1 && r.right <= innerWidth; }""")
    ok(not f1 and w1 and not f2 and f3, 'A1 titoli lunghissimi: niente fuori schermo in Materiali, foglio e Oggi (%s, %s, %s, %s)' % (f1, w1, f2, f3))
    b.close()
print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
