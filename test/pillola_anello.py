"""Pillola della generazione (21/12/2026, ruolo C, voce assegnata da B). «Prepara la giornata» → «Genera»: il foglio mostra l'anello
(caricatore a passi). Se lo si chiude a generazione avviata, la coda continua da sola e compare la pillola «Coda in corso». Toccarla
deve riaprire lo stesso foglio con l'anello, non la schermata della coda («Genera nella coda», scelta di piano e libro): prima
pillolaCoda chiamava apri() senza le opzioni dell'apertura (07-codaquizui.ts). Senza un'apertura precedente la pillola apre la coda
come prima (allineamento_0751).
Servizi simulati: gli stessi di genera_giornata.py (IA.chiedi → mockCervello, Drive.scaricaBlob, creaPianoDaFileConId), con 700 ms
di latenza per chiamata: la generazione è ancora in corso quando si chiude il foglio. Rete esterna bloccata. Chromium 360 px."""
import os, subprocess, sys
from playwright.sync_api import sync_playwright
from comune import servi, attesa, attendi_async, FERMO
from mock_cervello import MOCK_CERVELLO

QUI = os.path.dirname(os.path.abspath(__file__))
# stesse costanti di genera_giornata.py (piano di 12 argomenti, apertura, lettura dell'HUD): solo le definizioni, senza eseguire il test
src = open(os.path.join(QUI, 'genera_giornata.py'), encoding='utf-8').read()
exec(src[src.index('INDICE = '):src.index('SEL = ')])
exec(src[src.index('HUD = '):src.index('FUORI = ')])
root = os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', 'dist'))
srv, _ = servi(root)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + (os.environ.get('PILLOLA_ORA') or '') + ' ' + m)
    if not c: err.append(m)
LENTO = "() => { const c = IA.chiedi; IA.chiedi = async (...a) => { await new Promise(z => setTimeout(z, 700)); return c(...a); }; }"

# 22/12: orologio fisso, due orari. Le finestre di studio sono 15-19: alle 14:30 «oggi» tiene 3 argomenti, alle 16:50 solo 2, che la coda lavora
# insieme in sottofondo. Con 2 il foglio riaperto non trovava nulla da avviare e l'anello restava fermo (con l'ora reale: rosso solo dalle 16:30 circa)
ORA = os.environ.get('PILLOLA_ORA')
if not ORA: sys.exit(max(p.wait() for p in [subprocess.Popen([sys.executable, '-u', os.path.abspath(__file__)], env={**os.environ, 'PILLOLA_ORA': o}) for o in ('14:30', '16:50')]))
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx.add_init_script(MOCK_CERVELLO)
    ctx.route('https://**/*', lambda r: r.abort())
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.clock.install(time='2026-12-22T%s:00+01:00' % ORA)
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_function("() => (typeof Stato !== 'undefined' && !!document.querySelector('.tabbar'))")
    r = pg.evaluate(CREA)
    ok('id' in r, 'piano AI di prova (%s)' % r)
    pg.evaluate(LENTO)
    pg.evaluate(APRI, r['id']); pg.wait_for_selector('.piano-testa', timeout=20000)
    pg.evaluate("document.querySelectorAll('.aiuto').forEach(x => x.remove())")
    pg.get_by_role('button', name='Prepara la giornata').click()
    pg.wait_for_selector('[data-giornata-piede] button:has-text("Genera")', timeout=20000)
    pg.locator('[data-giornata-piede] button', has_text='Genera').click()
    pg.wait_for_selector('[data-avanzamento]:not([hidden]) svg.anello', timeout=30000)
    ok(pg.evaluate(HUD) and not pg.evaluate(HUD)['fatto'], 'Genera: l\'anello, generazione in corso')

    # «Chiudi» a generazione avviata: la coda continua da sola e lo dice la pillola
    pg.locator('.foglio-testa button', has_text='Chiudi').click()
    pg.wait_for_selector('[data-coda-aperta]', state='detached', timeout=10000)
    pill = pg.locator('[data-coda-sottofondo]')
    ok(attesa(lambda: pill.wait_for(timeout=15000)), 'chiuso il foglio, la pillola «Coda in corso» (%s)' % (pill.inner_text() if pill.count() else ''))
    pg.wait_for_function(FERMO)
    pg.evaluate("() => { window.__pill = document.querySelector('[data-coda-sottofondo]'); }")   # per il tocco «a fine corsa» qui sotto
    pill.click()
    ok(attesa(lambda: pg.wait_for_selector('[data-avanzamento]:not([hidden]) svg.anello', timeout=15000)), 'tocco sulla pillola: torna l\'anello')
    h = pg.evaluate(HUD)
    ok(h and len(h['fasi']) >= 4 and h['anello'], 'stesso caricatore a passi: fasi e conteggio (%s)' % (h and {k: h[k] for k in ('anello', 'fasi')}))
    ok(pg.get_by_role('button', name='Genera nella coda').count() == 0 and pg.locator('.foglio [data-unita-piano]:visible').count() == 0,
       'non la schermata della coda: niente «Genera nella coda» né scelta delle unità')
    ok(pg.locator('.foglio-testa').filter(has_text='Prepara la giornata').count() == 1, 'stesso titolo, «Prepara la giornata»')
    ok(pg.locator('[data-coda-sottofondo]').count() == 0, 'la pillola sparisce mentre il foglio è aperto')
    ok(not pg.evaluate("() => document.documentElement.scrollWidth > innerWidth + 1"), 'a 360 px niente scorrimento laterale')
    pg.wait_for_function(FERMO); pg.screenshot(path=os.path.join(QUI, 'pillola-anello-360.png'))
    fine = attesa(lambda: pg.wait_for_function("() => document.querySelector('[data-avanzamento]')?.classList.contains('fatto')", timeout=45000))
    ok(fine, 'la corsa arriva in fondo nel foglio riaperto (%s)' % ((pg.evaluate(HUD) or {}).get('msg')))
    # B (21/12): a generazione finita il tocco sulla pillola apre il risultato, non l'anello in corsa. A coda finita la pillola sparisce
    # (allineamento_0751): qui un tocco arrivato proprio alla fine, sulla stessa pillola, con il foglio chiuso
    pg.locator('.foglio-testa button', has_text='Chiudi').click(); pg.wait_for_selector('[data-coda-aperta]', state='detached', timeout=10000)
    ok(pg.locator('[data-coda-sottofondo]').count() == 0, 'a corsa finita nessuna pillola a schermo')
    pg.evaluate("() => window.__pill.click()")
    ok(attesa(lambda: pg.wait_for_selector('[data-avanzamento].fatto:not([hidden])', timeout=15000)), 'tocco a fine corsa: si apre il risultato')
    h = pg.evaluate(HUD)
    ok(h and h['fatto'] and h['msg'].startswith('Pronti') and h['stati'][-1] == 'ora', 'il risultato, non l\'anello in corsa: «Pronti», fase finale (%s)' % (h and h['msg']))
    ok(pg.locator('[data-coda-sottofondo]').count() == 0, 'nessuna pillola nuova')

    # 21/12 (controllo del blocco): due piani, coda in corso sul secondo, «Chiudi», secondo piano eliminato
    LAV = "async () => (await CodaQuiz.lista(CodaQuiz.accountAttuale())).map(l => l.specifica.pianoId + '|' + l.specifica.microstep + '|' + l.stato)"
    r2 = pg.evaluate("(id) => { const a = JSON.parse(JSON.stringify(Stato.prendi('pk-' + id))); a.id = 'pk-ai-due'; a.contenuto.id = 'ai-due'; a.contenuto.titolo = 'Secondo piano'; if (a.titolo) a.titolo = 'Secondo piano'; Stato.salva(a); return Studio.pkPiani().map(p => p.id); }", r['id'])
    ok('ai-due' in r2, 'secondo piano AI (%s)' % r2)
    primaL = [x for x in pg.evaluate(LAV) if x.startswith(r['id'] + '|')]
    pg.locator('.foglio-testa button', has_text='Chiudi').click(); pg.wait_for_selector('[data-coda-aperta]', state='detached', timeout=10000)
    # solo 3 argomenti: gli altri del primo piano mancano, quindi il ripiego sbagliato li farebbe partire
    uu = pg.evaluate("() => CodaQuizUI && Stato.prendi('pk-ai-due').contenuto.giorni.flatMap(g => g.voci).map(v => v.uid).filter((u, i, a) => u && a.indexOf(u) === i).slice(-9)")
    # il cancello tiene ferme le chiamate AI finché il piano non è eliminato: così i lotti in volo finiscono dopo
    pg.evaluate("() => { const c = IA.chiedi; window.__via = false; IA.chiedi = async (...a) => { while (!window.__via) await new Promise(z => setTimeout(z, 50)); return c(...a); }; }")
    pg.evaluate("(u) => CodaQuizUI.apri({ pianoId: 'ai-due', unita: u, carte: true })", uu)
    ok(attesa(lambda: attendi_async(pg, "async () => (await CodaQuiz.lista(CodaQuiz.accountAttuale())).some(l => l.specifica.pianoId === 'ai-due')", timeout=30000)), 'coda del secondo piano avviata (%s)' % uu)
    pg.locator('.foglio-testa button', has_text='Chiudi').click(); pg.wait_for_selector('[data-coda-aperta]', state='detached', timeout=10000)
    ok(attesa(lambda: pill.wait_for(timeout=15000)), 'pillola del secondo piano')
    pg.evaluate("() => { window.__pill = document.querySelector('[data-coda-sottofondo]'); Stato.elimina('pk-ai-due'); window.__via = true; }")
    ok(attesa(lambda: pill.wait_for(state='detached', timeout=30000)), 'piano eliminato: la coda si ferma e la pillola sparisce')
    fermi = [x for x in pg.evaluate(LAV) if x.startswith('ai-due|')]
    ok(any(x.endswith('in_coda') for x in fermi), 'i lavori del piano eliminato restano in coda, fermi (%s)' % fermi)
    ok(pg.evaluate("() => !Stato.tutti('mazzo').some(m => !m.deleted && m.id.startsWith('mz-pg-ai-due'))"), 'nessun mazzo ricreato per il piano eliminato')
    pg.evaluate("() => window.__pill.click()"); pg.wait_for_selector('[data-coda-aperta]', state='attached', timeout=15000)
    ok(pg.locator('.foglio-testa').filter(has_text='Prepara la giornata').count() == 0, 'tocco sulla pillola: non «Prepara la giornata» di un altro piano')
    pg.wait_for_function(FERMO)
    dopoL = [x for x in pg.evaluate(LAV) if x.startswith(r['id'] + '|')]
    ok(dopoL == primaL, 'nessun lavoro nuovo sul primo piano (%d prima, %d dopo)' % (len(primaL), len(dopoL)))
    pg.locator('.foglio-testa button', has_text='Chiudi').click(); pg.wait_for_selector('[data-coda-aperta]', state='detached', timeout=10000)
    # dal foglio, un'unità di un altro piano: i lavori del piano eliminato restano fermi
    unaU = pg.evaluate("([id, fatte]) => Stato.prendi('pk-' + id).contenuto.giorni.flatMap(g => g.voci).map(v => v.uid).find(u => u && !fatte.includes(u))", [r['id'], [x.split('|')[1] for x in primaL]])   # mai generata: se no non parte nessuna corsa
    pg.evaluate("([id, u]) => CodaQuizUI.apri({ pianoId: id, unita: [u] })", [r['id'], unaU])
    ok(attesa(lambda: attendi_async(pg, "async ([id, u]) => (await CodaQuiz.lista(CodaQuiz.accountAttuale())).some(l => l.specifica.pianoId === id && l.specifica.microstep === u && l.stato === 'completato')", arg=[r['id'], unaU], timeout=60000)), 'dal foglio, l\'unità %s del primo piano finisce' % unaU)
    pg.wait_for_function("() => document.querySelector('[data-avanzamento]')?.classList.contains('fatto')", timeout=30000)
    ok([x for x in pg.evaluate(LAV) if x.startswith('ai-due|')] == fermi, 'la corsa del foglio non prende i lavori del piano eliminato')
    pg.locator('.foglio-testa button', has_text='Chiudi').click(); pg.wait_for_selector('[data-coda-aperta]', state='detached', timeout=10000)
    # piano rimesso: la coda riparte da dove era e le unità finite nel frattempo hanno le loro carte
    pg.evaluate("() => { const x = { ...Stato.rec.get('pk-ai-due') }; delete x.deleted; Stato.salva(x, true); return CreaQuiz.proseguiPiani(); }")
    ok(attesa(lambda: attendi_async(pg, "async () => { const L = (await CodaQuiz.lista(CodaQuiz.accountAttuale())).filter(l => l.specifica.pianoId === 'ai-due'); return L.length === 9 && L.every(l => l.stato === 'completato'); }", timeout=60000)), 'piano ripristinato: i suoi lavori finiscono')
    MZ = "(u) => u.filter(x => { const m = Stato.rec.get(mazzoPiano('ai-due', x)); return !m || m.deleted; })"
    ok(attesa(lambda: pg.wait_for_function("(u) => u.every(x => { const m = Stato.rec.get(mazzoPiano('ai-due', x)); return m && !m.deleted; })", arg=uu, timeout=10000)), 'ogni unità ha il suo mazzo, anche quelle finite a piano eliminato (senza: %s)' % pg.evaluate(MZ, uu))
    b.close()
srv.shutdown()
print('ERRORI: %d' % len(err) if err else 'TUTTO OK')
raise SystemExit(1 if err else 0)
