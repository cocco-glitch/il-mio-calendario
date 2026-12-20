"""Mappe concettuali, blocco 4 (14/12/2026): revisione della mascotte, in Chromium a 360 px.
Scelte dell'utente: voto in trentesimi calcolato in locale dai giudizi dell'AI sui pezzi (pesi 35/30/15/20), note sui rettangoli con la
pagina da accettare o scartare, ingressi dal ⋯ e dal tenuto premuto («Chiedi alla mascotte» al posto di «Aggiungi ramo»), direzione unslop
«il compito corretto a penna». Esempi da due materie e due lingue (fisiologia IT, economics EN).
- A ⋯ › «Revisione della mascotte»: una chiamata col ruolo «revisiona», prompt coi brani [p. N] del libro; foglio con voto 26/30 (calcolato
    in locale: concetti .7, legami .9, gerarchia 1, trasversali 1), quattro criteri detti a parole, 4 note; la revisione è salvata nella mappa.
- B note: linguetta «p. 42» apre il libro a quella pagina; Accetta corregge il rettangolo e manda la correzione nel ripasso (mazzo della mappa);
    Scarta lascia com'è; toccare il concetto chiude il foglio e lo sceglie nella mappa; segno a margine (detto a parole) solo sulle note aperte.
- C ⋯ › «Revisione · 26/30» rivede la revisione salvata senza nuove chiamate; l'elenco di Crea quiz dice «revisionata 26/30».
- D tenuto premuto su un rettangolo: «Chiedi alla mascotte» (al posto di «Aggiungi ramo»), al massimo 6 voci; la revisione del ramo manda
    solo quel ramo e senza trasversali, il foglio dice «Ramo «…»».
- E inglese: «wrong» senza citazione → «Da verificare», non pesa; una mappa senza libro chiede il libro (Biblioteca) e senza scelta non spende;
    una mappa con meno di 5 concetti non parte; un errore del fornitore è detto a parole nel foglio.
- A bis il sistema inviato chiude con il carattere di Wind scelto (20/12, voce 3b).
- F nessun errore JS, niente scorrimento orizzontale a 360 px, Accetta e Scarta su una riga; foto in chiaro e in scuro (IMC_FOTO=cartella).
Servizi simulati: IA.chiedi (risposta JSON fissa, nessun token), testoLibro (pagine del libro in memoria), Lettore.apri (spia)."""
import os, json
from playwright.sync_api import sync_playwright
from comune import servi, attesa

QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', 'dist'))))
FOTO = os.environ.get('IMC_FOTO', '')
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
def aspetta(pg, cond, ms=5000):
    attesa(lambda: pg.wait_for_function(cond, timeout=ms))
def premi(pg, sel):
    """Tasto destro = tenuto premuto; lungo() ignora un secondo menu entro 600 ms dal primo (08-lungo.ts)."""
    pg.wait_for_function("() => !document.querySelector('.lungo-sfondo') && performance.now() - lungoAppena > 620")
    pg.dispatch_event(sel, 'contextmenu'); pg.wait_for_selector('.lungo-voce')
    pg.wait_for_function("() => performance.now() - lungoAppena > 520")
def menu(pg, voce):
    pg.click('dialog.mp-sfondo button.tendina-btn'); pg.wait_for_selector('.tendina-menu button')
    pg.locator('.tendina-menu button', has_text=voce).first.click()

PAGINE_IT = ['Prefazione del libro.', 'Il potenziale di riposo della membrana è di circa -70 mV. La pompa sodio-potassio porta tre ioni sodio fuori e due ioni potassio dentro la cellula.',
  'La digestione inizia nella bocca.', 'Durante il potenziale d\'azione la depolarizzazione inizia con l\'apertura dei canali del sodio voltaggio-dipendenti.']
PAGINE_EN = ['Preface.', 'Market equilibrium occurs where the demand curve intersects the supply curve. Price elasticity of demand measures how quantity demanded responds to price.',
  'The supply curve reflects the marginal cost of firms. Consumer surplus is the area below the demand curve and above the price.']
CIT = 'La pompa sodio-potassio porta tre ioni sodio fuori e due ioni potassio dentro la cellula.'
RISP_IT = {'nodi': [{'id': 'n2', 'v': 'giusto'}, {'id': 'n3', 'v': 'giusto'}, {'id': 'n4', 'v': 'sbagliato', 'nota': 'Il riposo lo mantiene la pompa, non i canali del sodio.',
    'proposta': 'Canali del potassio', 'cit': CIT}, {'id': 'n5', 'v': 'giusto'}, {'id': 'n6', 'v': 'impreciso', 'nota': 'Manca da cosa inizia.', 'proposta': 'Depolarizzazione dai canali del sodio'}],
  'legami': [{'id': 'n2', 'vero': 1}, {'id': 'n3', 'vero': 1}, {'id': 'n4', 'vero': 1}, {'id': 'n5', 'vero': 1}, {'id': 'n6', 'vero': 0.5, 'nota': 'Meglio «inizia con».', 'proposta': 'inizia con'}],
  'trasversali': [{'da': 'n2', 'a': 'n5', 'valido': True}], 'mancano': [{'padre': 'n2', 't': 'Ioni sodio e potassio', 'cit': CIT}]}
RISP_EN = {'nodi': [{'id': 'n2', 'v': 'wrong', 'nota': 'Demand alone does not set it.'}, {'id': 'n3', 'v': 'correct'}, {'id': 'n4', 'v': 'correct'}, {'id': 'n5', 'v': 'correct'}, {'id': 'n6', 'v': 'correct'}],
  'legami': [{'id': k, 'vero': 1} for k in ['n2', 'n3', 'n4', 'n5', 'n6']]}
PREPARA = """([pit, pen]) => {
  const out = [], N = (id, t, padre, rel) => ({ id, t, padre, ...(rel ? { rel } : {}) });
  const libro = (id, nome, materia) => Stato.salva({ id, type: 'libro', updatedAt: 0, nome, materia, fonte: 'nessuna', mappa: null, pdf: [{ nome: id + '.pdf', id: 'locale-' + id, versione: 'v1', pagine: 4 }] }, true);
  out.push(libro('lb-rv-it', 'Fisiologia RV', 'Fisiologia'), libro('lb-rv-en', 'Economics RV', 'Economia'));
  out.push(Stato.salva({ id: 'mp-rv-it', type: 'mappa', updatedAt: Date.now(), titolo: 'Potenziale di membrana', creato: '2026-12-14', fonte: { libro: 'lb-rv-it' },
    legami: [{ da: 'n2', a: 'n5' }], nodi: [N('n1', 'Potenziale di membrana', null), N('n2', 'Potenziale di riposo', 'n1', 'a riposo vale'), N('n3', 'Pompa sodio-potassio', 'n2', 'è mantenuto da'),
      N('n4', 'Canali del sodio', 'n2', 'dipende da'), N('n5', 'Potenziale d\\'azione', 'n1', 'si inverte nel'), N('n6', 'Depolarizzazione', 'n5', 'parte')] }, true));
  out.push(Stato.salva({ id: 'mp-rv-en', type: 'mappa', updatedAt: Date.now(), titolo: 'Market equilibrium', creato: '2026-12-14', fonte: { libro: 'lb-rv-en' }, legami: [],
    nodi: [N('n1', 'Market equilibrium', null), N('n2', 'Demand curve', 'n1', 'is set by'), N('n3', 'Supply curve', 'n1', 'is set by'), N('n4', 'Price elasticity', 'n2', 'measures'),
      N('n5', 'Consumer surplus', 'n2', 'creates'), N('n6', 'Marginal cost', 'n3', 'reflects')] }, true));
  out.push(Stato.salva({ id: 'mp-rv-nolib', type: 'mappa', updatedAt: Date.now(), titolo: 'Cellula', creato: '2026-12-14', legami: [],
    nodi: [N('n1', 'Cellula', null), ...['Nucleo', 'Mitocondrio', 'Ribosoma', 'Golgi', 'Lisosoma'].map((t, i) => N('c' + i, t, 'n1'))] }, true));
  out.push(Stato.salva({ id: 'mp-rv-poco', type: 'mappa', updatedAt: Date.now(), titolo: 'Poco', creato: '2026-12-14', legami: [], nodi: [N('n1', 'Poco', null), N('n2', 'Uno', 'n1')] }, true));
  return Promise.all(out); }"""
SIMULA = """([pit, pen, rit, ren]) => {
  window.__chieste = []; window.__risp = { 'lb-rv-it': rit, 'lb-rv-en': ren }; window.__libro = '';
  window.testoLibro = async l => { window.__libro = l.id; return (l.id === 'lb-rv-it' ? pit : pen).map((testo, i) => ({ n: i + 1, testo })); };
  Object.defineProperty(IA, 'unaChiave', { get: () => true, configurable: true });
  IA.chiedi = async (msgs, ruolo, o) => { window.__chieste.push({ msgs, ruolo, o }); if (window.__guasto) throw Error('limite del fornitore raggiunto');
    return { j: JSON.parse(JSON.stringify(window.__risp[window.__libro])), modello: 'finto', prov: 'groq' }; }; }"""
STATO = "() => ({ rev: (Stato.prendi('mp-rv-it') || {}).revisione || null, nodi: (Stato.prendi('mp-rv-it') || {}).nodi || [] })"
CHIUDI_FOGLIO = "() => { const b = [...document.querySelectorAll('dialog.foglio-sfondo[open] .foglio-testa button')].pop(); if (b) b.click(); }"
LARGO = "() => document.documentElement.scrollWidth"

def foto(pg, nome):
    if FOTO:
        os.makedirs(FOTO, exist_ok=True); pg.screenshot(path=os.path.join(FOTO, nome + '.png'))

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', service_workers='block', device_scale_factor=2 if FOTO else 1)
    pg = ctx.new_page(); perr = []
    pg.on('pageerror', lambda e: perr.append(str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
    pg.evaluate(PREPARA, [PAGINE_IT, PAGINE_EN]); pg.reload(); pg.wait_for_selector('.tabbar')
    pg.evaluate(SIMULA, [PAGINE_IT, PAGINE_EN, RISP_IT, RISP_EN])
    pg.evaluate("""async () => { await caricaFontiStudio(); await caricaChunk('lettore.js', () => typeof Lettore !== 'undefined');
      Lettore.apri = (l, f, n) => { window.__letto = [l.id, n]; }; }""")

    # A: ⋯ › Revisione della mascotte
    pg.evaluate("() => apriMappa('mp-rv-it')"); pg.wait_for_selector('.mp-radice')
    menu(pg, 'Revisione della mascotte'); pg.wait_for_selector('.mr-voto', timeout=10000)
    ch = pg.evaluate("() => window.__chieste.map(c => ({ ruolo: c.ruolo, u: c.msgs[1].content, s: c.msgs[0].content }))")
    u = ch[0]['u'] if ch else ''
    ok(len(ch) == 1 and ch[0]['ruolo'] == 'revisiona' and '[p. 2] ' in u and '[p. 4] ' in u and '[p. 3]' not in u and 'n4 | Canali del sodio | n2: «Potenziale di riposo dipende da Canali del sodio»' in u and 'n2 -> n5' in u,
       'A: una chiamata «revisiona», brani BM25 [p. 2] e [p. 4] (non la 3, fuori tema), mappa e trasversale nel prompt (%s)' % u[:200].replace('\n', ' / '))
    ok(bool(ch) and ch[0]['s'].endswith(pg.evaluate("() => carattereWind()")) and 'caldo e incoraggiante' in ch[0]['s'], 'A: il sistema inviato chiude con il carattere di Wind (Amichevole, predefinito; voce 3b)')
    voto = pg.inner_text('.mr-voto'); crit = pg.eval_on_selector_all('.mr-crit li', 'l => l.map(x => x.innerText.replace(/\\s+/g, " "))')
    ok(voto.replace('\n', '') == '26/30' and pg.get_attribute('.mr-voto', 'aria-label') == 'Voto 26 su 30, di prova',
       'A: voto 26/30 calcolato in locale (.35×.7 + .30×.9 + .15 + .20), detto «di prova» (%s)' % voto)
    ok(len(crit) == 4 and '3 su 5 giusti' in crit[0] and 'nessuno al contrario' in crit[2] and 'validi: 1 su 1' in crit[3], 'A: quattro criteri detti anche a parole (%s)' % crit)
    tipi = pg.eval_on_selector_all('.mr-nota', 'l => l.map(x => x.dataset.tipo)')
    ok(tipi == ['sbagliato', 'impreciso', 'legame', 'manca'], 'A: 4 note (sbagliato, impreciso, legame, manca) (%s)' % tipi)
    aspetta(pg, "() => (Stato.prendi('mp-rv-it') || {}).revisione"); rev = pg.evaluate(STATO)['rev']
    ok(bool(rev) and rev['voto'] == 26 and rev['prova'] == 1 and rev['libro'] == 'lb-rv-it' and len(rev['note']) == 4, 'A: la revisione è salvata nella mappa (%s)' % (rev and rev['voto']))
    nota0 = pg.locator('.mr-nota').nth(0)
    ok(nota0.locator('.mr-tipo').inner_text().startswith('Sbagliato') and nota0.locator('blockquote.mr-cit').inner_text() == CIT, 'B: «Sbagliato» detto a parole, con la citazione del libro')
    pg.wait_for_function("() => document.getAnimations().every(a => a.playState !== 'running')"); foto(pg, 'revisione-chiaro')
    r = pg.evaluate("() => { const b = [...document.querySelectorAll('.mr-nota')][0].querySelectorAll('.bottoni button'); return [...b].map(x => [x.textContent, Math.round(x.getBoundingClientRect().top)]); }")
    ok(len(r) == 2 and r[0][1] == r[1][1] and pg.evaluate(LARGO) <= 360, 'F: Accetta e Scarta su una riga, niente scorrimento orizzontale (%s, %s)' % (r, pg.evaluate(LARGO)))

    # B: linguetta, Accetta, Scarta, vai al concetto
    nota0.locator('button.linguetta').click(); aspetta(pg, "() => window.__letto")
    ok(pg.evaluate("() => window.__letto") == ['lb-rv-it', 2], 'B: la linguetta «p. 2» apre il libro a quella pagina (%s)' % pg.evaluate("() => window.__letto"))
    nota0.get_by_role('button', name='Accetta').click(); aspetta(pg, "() => Stato.tutti('mazzo').some(m => m.id.startsWith('mz-mp-')) && Stato.prendi('mp-rv-it').nodi.find(n => n.id === 'n4').t === 'Canali del potassio'")
    st = pg.evaluate(STATO); n4 = next((n for n in st['nodi'] if n['id'] == 'n4'), {})
    ok(n4.get('t') == 'Canali del potassio' and st['rev']['note'][0].get('stato') == 'si' and 'Accettata' in nota0.inner_text(), 'B: Accetta corregge il rettangolo e lo dice (%s)' % n4.get('t'))
    ok(pg.evaluate("() => Stato.tutti('carta').some(c => !c.deleted && /^mz-mp-/.test(c.mazzo) && c.r === 'Canali del potassio')"), 'B: la correzione va nel ripasso (mazzo della mappa sotto «Mappe»)')
    pg.locator('.mr-nota').nth(1).get_by_role('button', name='Scarta').click()
    aspetta(pg, "() => Stato.prendi('mp-rv-it').revisione.note[1].stato === 'no'")
    st = pg.evaluate(STATO)
    ok(st['rev']['note'][1].get('stato') == 'no' and next(n for n in st['nodi'] if n['id'] == 'n6')['t'] == 'Depolarizzazione', 'B: Scarta lascia il rettangolo com’è')
    pg.locator('.mr-nota').nth(2).locator('.mr-dove').click(); aspetta(pg, "() => !document.querySelector('.mr-voto') && document.querySelector('.mp-nodo.scelto')")
    sc = pg.evaluate("() => { const e = document.querySelector('.mp-nodo.scelto'); return e && [e.dataset.id, e.classList.contains('mp-nota'), e.getAttribute('aria-label')]; }")
    ok(sc and sc[0] == 'n6' and sc[1] and 'con una nota della revisione' in sc[2], 'B: il concetto toccato è scelto nella mappa, col segno a margine detto a parole (%s)' % sc)
    segni = pg.eval_on_selector_all('.mp-nodo.mp-nota', 'l => l.map(x => x.dataset.id).sort()')
    ok(segni == ['n2', 'n6'], 'B: segno a margine solo sulle note aperte (legame su n6, manca su n2) (%s)' % segni)
    foto(pg, 'mappa-segni-chiaro')

    # C: rivedere senza nuove chiamate; Crea quiz
    menu(pg, 'Revisione · 26/30'); pg.wait_for_selector('.mr-voto')
    ok(len(pg.evaluate("() => window.__chieste")) == 1 and pg.locator('.mr-nota').nth(0).inner_text().count('Accettata') == 1, 'C: «Revisione · 26/30» la rivede senza nuove chiamate, con lo stato delle note')
    pg.evaluate(CHIUDI_FOGLIO); aspetta(pg, "() => !document.querySelector('.mr-voto')")
    grp = pg.evaluate("() => Stato.tutti('mappa').filter(m => m.id === 'mp-rv-it').map(m => m.titolo + (m.revisione ? ' · revisionata ' + m.revisione.voto + '/30' : ''))")
    ok(grp == ['Potenziale di membrana · revisionata 26/30'], 'C: la mappa porta il voto che Crea quiz mostra nel selettore Fonte (%s)' % grp)

    # D: tenuto premuto → Chiedi alla mascotte (ramo)
    premi(pg, '.mp-nodo[data-id="n5"]'); v = pg.eval_on_selector_all('.lungo-voce', 'v => v.map(x => x.querySelector(".lungo-t").textContent)')
    ok('Chiedi alla mascotte' in v and 'Aggiungi ramo' not in v and len(v) <= 6, 'D: «Chiedi alla mascotte» al posto di «Aggiungi ramo», al massimo 6 voci (%s)' % v)
    pg.locator('.lungo-voce', has_text='Chiedi alla mascotte').click(); pg.wait_for_selector('.mr-voto', timeout=10000)
    u = pg.evaluate("() => window.__chieste[1].msgs[1].content")
    ok('n6 | Depolarizzazione' in u and 'n3 | Pompa' not in u and 'trasversali' not in u and 'Ramo «Potenziale d’azione»' in pg.inner_text('.mr').replace("'", '’'),
       'D: la revisione del ramo manda solo quel ramo, senza trasversali; il foglio lo dice (%s)' % u[:160].replace('\n', ' / '))
    pg.evaluate(CHIUDI_FOGLIO); aspetta(pg, "() => !document.querySelector('.mr-voto')")
    pg.evaluate("() => document.querySelector('dialog.mp-sfondo .foglio-testa .btn-testo').click()"); aspetta(pg, "() => !document.querySelector('dialog.mp-sfondo')")

    # E: inglese, senza libro, troppo poco, guasto
    pg.evaluate("() => apriMappa('mp-rv-en')"); pg.wait_for_selector('.mp-radice')
    menu(pg, 'Revisione della mascotte'); pg.wait_for_selector('.mr-voto', timeout=10000)
    t0 = pg.locator('.mr-nota').nth(0).inner_text()
    ok(t0.startswith('Da verificare') and 'Non trovo la pagina nel libro' in t0 and t0.count('Da verificare') == 1 and pg.inner_text('.mr-voto').replace('\n', '') == '24/30',
       'E (EN): «wrong» senza citazione → «Da verificare», non pesa: concetti 4/4, trasversali 0 → 24/30 (%s / %s)' % (t0[:60], pg.inner_text('.mr-voto')))
    pg.evaluate("() => document.documentElement.dataset.tema = 'scuro'"); pg.wait_for_function("() => document.getAnimations().every(a => a.playState !== 'running')"); foto(pg, 'revisione-scuro')
    pg.evaluate(CHIUDI_FOGLIO); aspetta(pg, "() => !document.querySelector('.mr-voto')")
    pg.wait_for_function("() => document.getAnimations().every(a => a.playState !== 'running')"); foto(pg, 'mappa-segni-scuro'); pg.evaluate("() => document.documentElement.dataset.tema = 'chiaro'")
    pg.evaluate("() => document.querySelector('dialog.mp-sfondo .foglio-testa .btn-testo').click()"); aspetta(pg, "() => !document.querySelector('dialog.mp-sfondo')")
    n = len(pg.evaluate("() => window.__chieste"))
    pg.evaluate("() => apriMappa('mp-rv-nolib')"); pg.wait_for_selector('.mp-radice')
    menu(pg, 'Revisione della mascotte'); aspetta(pg, "() => [...document.querySelectorAll('dialog.foglio-sfondo[open] h2, dialog.foglio-sfondo[open] .foglio-testa')].some(x => /Su quale libro/.test(x.textContent))")
    chiede = pg.evaluate("() => [...document.querySelectorAll('dialog.foglio-sfondo[open]')].some(d => /Su quale libro la correggo/.test(d.textContent))")
    pg.evaluate(CHIUDI_FOGLIO); aspetta(pg, "() => ![...document.querySelectorAll('dialog.foglio-sfondo[open]')].some(d => /Su quale libro/.test(d.textContent))")
    pg.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")   # una chiamata spuria partirebbe qui
    ok(chiede and len(pg.evaluate("() => window.__chieste")) == n and not pg.query_selector('.mr-voto'), 'E: mappa senza libro → chiede il libro; chiuso senza scelta, nessuna chiamata')
    pg.evaluate("() => document.querySelector('dialog.mp-sfondo .foglio-testa .btn-testo').click()"); aspetta(pg, "() => !document.querySelector('dialog.mp-sfondo')")
    pg.evaluate("() => apriMappa('mp-rv-poco')"); pg.wait_for_selector('.mp-radice')
    menu(pg, 'Revisione della mascotte'); aspetta(pg, "() => /almeno 5 concetti/.test(document.body.innerText)")
    ok('almeno 5 concetti' in pg.inner_text('body') and len(pg.evaluate("() => window.__chieste")) == n, 'E: meno di 5 concetti → lo dice, nessuna chiamata')
    pg.evaluate("() => document.querySelector('dialog.mp-sfondo .foglio-testa .btn-testo').click()"); aspetta(pg, "() => !document.querySelector('dialog.mp-sfondo')")
    pg.evaluate("() => { window.__guasto = true; apriMappa('mp-rv-it'); }"); pg.wait_for_selector('.mp-radice')
    menu(pg, 'Nuova revisione'); aspetta(pg, "() => document.querySelector('.mr-stato.mr-errore')")
    e = pg.evaluate("() => { const x = document.querySelector('.mr-stato.mr-errore'); return x && x.textContent; }") or ''
    ok(e.startswith('Revisione non riuscita') and pg.evaluate(STATO)['rev'].get('ramo') == 'n5', 'E: guasto del fornitore detto a parole; l’ultima revisione salvata (quella del ramo) resta (%s)' % e)

    ok(not perr, 'F: nessun errore JS (%s)' % perr[:3])
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
raise SystemExit(1 if err else 0)
