"""N59 (26/12): il Calendario a mappa cambia solo il modo di arrivarci. Lo stesso gesto fatto dal Calendario di oggi (interruttore spento) e da quello a mappa deve
lasciare gli stessi record. Ogni azione 10 volte, su giorni diversi (sabati, fine mese, fine anno, cambio dell'ora). Il confronto toglie solo ciò che cambia da sé: id nuovi e updatedAt.
- A1 modifica, elimina, elimina e annulla, duplica, spunta, promemoria nuovo, evento nuovo, trascina e allunga in «Vedi a ore»;
- A2 di una serie: «Solo questo evento» e «Tutta la serie», per modifica, eliminazione e trascinamento;
- A3 aprire e girare non scrive niente;
- A4 un impegno lontano fino a due anni si trova da «Vai a una data», dalle frecce del mese e da Cerca, 20 su 20."""
import os, sys
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, chiudi_rete
srv, BASE = servi(os.environ.get('IMC_TEST_DIST', os.path.abspath('dist')))
err = []
def ok(c, m, x=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else ' -> ' + str(x)[:1500]), flush=True)
    if not c: err.append(m)
GIORNI = ['2027-01-14', '2027-01-16', '2027-01-31', '2027-02-01', '2027-02-28', '2027-03-27', '2027-03-28', '2027-03-29', '2027-04-30', '2027-12-31']
SEMINA = """d => { for (const t of ['evento', 'task']) Stato.tutti(t).forEach(r => Stato.elimina(r.id)); document.querySelectorAll('#avvisi > *').forEach(x => x.remove());
  const g = daYmd(d), s = (id, r) => Stato.salva({ id, updatedAt: 0, ...r }, true);
  s('sin', { type: 'evento', titolo: 'Singolo', inizio: d + 'T10:00', fine: d + 'T11:00', tuttoIlGiorno: false, categoriaId: 'cat-salute' });
  s('ser', { type: 'evento', titolo: 'Ripetuto', inizio: ymd(piuGiorni(g, -14)) + 'T15:00', fine: ymd(piuGiorni(g, -14)) + 'T16:00', tuttoIlGiorno: false, categoriaId: 'cat-salute', rrule: { freq: 'W', interval: 1 } });
  s('pro', { type: 'task', titolo: 'Da spuntare', scadenza: d, priorita: 0, fatto: false }); }"""
FOTO = """() => JSON.stringify([...Stato.tutti('evento'), ...Stato.tutti('task')].map(r => { const x = JSON.parse(JSON.stringify(r)); delete x.updatedAt; if (!['sin', 'ser', 'pro'].includes(x.id)) x.id = 'nuovo'; if (x.fattoIl) x.fattoIl = x.fattoIl.slice(0, 13); return x; })
  .sort((a, b) => JSON.stringify(a) < JSON.stringify(b) ? -1 : 1).map(x => Object.fromEntries(Object.entries(x).sort((a, b) => a[0] < b[0] ? -1 : 1))))"""
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(bypass_csp=True, viewport={'width': 414, 'height': 896}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce'); chiudi_rete(ctx, forza=True)
    g = ctx.new_page(); g.set_default_timeout(8000); g.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); g.clock.install(time='2027-01-13T09:20:00+01:00')
    g.goto(ruolo_url(BASE + 'index.html', 'ospite')); g.wait_for_selector('.tabbar')
    riposo = lambda: g.wait_for_function("() => performance.now() - Math.max(toccato.t, lungoAppena) > 520")
    def layout(nuovo): g.evaluate("async n => { if (n) { await caricaChunk('rami.js', () => typeof Rami !== 'undefined'); localStorage.setItem('imc-rami', '1'); } else localStorage.removeItem('imc-rami'); }", nuovo)
    NOMI = {'sin': 'Singolo', 'ser': 'Ripetuto', 'pro': 'Da spuntare'}
    def voce(nuovo, d, id):
        """L'impegno `id` del giorno `d`, come lo si vede: nella mappa del giorno, o nell'Agenda di oggi."""
        if nuovo: g.evaluate("d => vai('cal', 'mese', daYmd(d))", d); q = g.locator('.rm-gi[data-giorno="%s"] .rm-apri[data-v="%s"]' % (d, id))
        else: g.evaluate("d => vai('cal', 'agenda', daYmd(d))", d); q = g.locator('.agenda ' + ('.task .voce-corpo' if id == 'pro' else '.voce-lista'), has_text=NOMI[id]).first
        q.wait_for(); return q
    def griglia(nuovo, d, id):
        if nuovo: g.evaluate("d => vai('cal', 'mese', daYmd(d))", d); riposo(); g.click('.rm-gi [data-v=ore]')
        else: g.evaluate("d => vai('cal', 'giorno', daYmd(d))", d)
        q = g.locator('.gr-ev', has_text=NOMI[id]).first; q.wait_for(); q.scroll_into_view_if_needed(); return q
    menu = lambda q: (q.dispatch_event('contextmenu'), g.wait_for_selector('.lungo-menu'), riposo())
    foglio = lambda: g.locator('dialog[open]').last
    tasto = lambda t: (riposo(), g.get_by_role('button', name=t, exact=True).last.click())
    chiuso = lambda: g.wait_for_function("() => !document.querySelector('dialog[open]')")
    def trascina(q, giu, maniglia=False):
        r = (q.locator('.gr-maniglia') if maniglia else q).bounding_box(); x, y = r['x'] + r['width'] / 2, r['y'] + (r['height'] / 2 if maniglia else 12); g.mouse.move(x, y); g.mouse.down(); g.mouse.move(x, y + giu / 2); g.mouse.move(x, y + giu); g.mouse.up()
    ORA = 0
    def scrivi(q, t): riposo(); q.click(); foglio().locator('input[type=text]').first.wait_for(); foglio().locator('input[type=text]').first.fill(t); tasto('Salva')
    def nuovo_da(n, d, che, t):
        if n: g.evaluate("d => vai('cal', 'mese', daYmd(d))", d); riposo(); g.click('.rm-gi .rm-tg .btn-ico'); foglio().locator('button', has_text=che).last.wait_for(); riposo(); foglio().locator('button', has_text=che).last.click()
        else: g.evaluate("d => vai('cal', 'mese', daYmd(d))", d); g.evaluate("([d, c]) => MenuLungo.giorno(daYmd(d)).find(x => x.t === 'Nuovo ' + c.toLowerCase()).f()", [d, che])
        i = foglio().locator('input[type=text]').first; i.wait_for(); i.fill(t); tasto('Salva'); chiuso()
    AZIONI = {
        'modifica': lambda n, d: (scrivi(voce(n, d, 'sin'), 'Cambiato'), chiuso()),
        'elimina': lambda n, d: (menu(voce(n, d, 'sin')), g.locator('.lungo-menu button', has_text='Elimina').click(), tasto('Elimina evento'), g.wait_for_function("() => !Stato.prendi('sin')")),
        'elimina e annulla': lambda n, d: (menu(voce(n, d, 'sin')), g.locator('.lungo-menu button', has_text='Elimina').click(), tasto('Elimina evento'), g.wait_for_function("() => !Stato.prendi('sin')"), tasto('Annulla'), g.wait_for_function("() => !!Stato.prendi('sin')")),
        'duplica': lambda n, d: (menu(voce(n, d, 'sin')), g.locator('.lungo-menu button', has_text='Duplica').click(), foglio().locator('input[type=text]').first.wait_for(), foglio().locator('input[type=text]').first.fill('Copia'), tasto('Salva'), chiuso()),
        'spunta': lambda n, d: (menu(voce(n, d, 'pro')), g.locator('.lungo-menu button', has_text='Segna fatto').click(), g.wait_for_function("() => Stato.prendi('pro').fatto")),
        'evento nuovo': lambda n, d: nuovo_da(n, d, 'Evento', 'Appena creato'), 'promemoria nuovo': lambda n, d: nuovo_da(n, d, 'Promemoria', 'Appena creato'),
        'trascina a ore': lambda n, d: (trascina(griglia(n, d, 'sin'), 60), g.wait_for_function("d => Stato.prendi('sin').inizio !== d + 'T10:00'", arg=d)),
        'allunga a ore': lambda n, d: (trascina(griglia(n, d, 'sin'), 60, True), g.wait_for_function("d => Stato.prendi('sin').fine !== d + 'T11:00'", arg=d)) }
    for s in ('Solo questo evento', 'Tutta la serie'):
        AZIONI['serie, modifica: ' + s] = lambda n, d, s=s: (scrivi(voce(n, d, 'ser'), 'Cambiato'), tasto(s), chiuso())
        AZIONI['serie, elimina: ' + s] = lambda n, d, s=s: (menu(voce(n, d, 'ser')), g.locator('.lungo-menu button', has_text='Elimina').click(), tasto(s), g.wait_for_function("() => !Stato.prendi('ser') || (Stato.prendi('ser').exdate || []).length"))
        AZIONI['serie, trascina: ' + s] = lambda n, d, s=s: (trascina(griglia(n, d, 'ser'), 60), tasto(s), chiuso())
    sola = os.environ.get('SOLA', '')
    for nome, fai in AZIONI.items():
        if sola and sola not in nome: continue
        diversi, fermi, giri = [], [], 0
        for d in GIORNI:
            r = []
            for nuovo in (False, True):
                g.evaluate("() => document.querySelectorAll('dialog[open]').forEach(x => x.close())"); layout(nuovo); g.evaluate(SEMINA, d); prima = g.evaluate(FOTO)
                try: fai(nuovo, d)
                except Exception as e: diversi.append('%s %s: %s' % (d, 'mappa' if nuovo else 'oggi', str(e).split('\n')[0])); break
                dopo = g.evaluate(FOTO); r.append(dopo)
                if (dopo == prima) != (nome == 'elimina e annulla'): fermi.append(d + (' mappa' if nuovo else ' oggi'))
            if len(r) == 2:
                giri += 1
                if r[0] != r[1]: diversi.append([d, r])
        ok(giri == 10 and not diversi and not fermi, 'A%d %s: record uguali %d su 10' % (2 if 'serie' in nome else 1, nome, giri - len([x for x in diversi if isinstance(x, list)])), [fermi, diversi[:2]])
    if sola: b.close(); sys.exit(1 if err else 0)
    # A3: aprire e girare. Si guarda ogni record, non solo eventi e promemoria
    layout(True); g.evaluate(SEMINA, '2027-01-14'); tutto = "() => [Stato.ver, imp().vistaIniziale, JSON.stringify([...Stato.tutti('evento'), ...Stato.tutti('task'), ...Stato.tutti('categoria'), ...Stato.tutti('esame'), imp()])]"
    g.evaluate("() => vai('cal', 'mese', oggi())"); g.wait_for_selector('.rm-me'); prima = g.evaluate(tutto); giri = 0
    for _ in range(10):
        for v in ('Mese', 'Settimana', 'Da fare'): riposo(); g.locator('.rm-ca > .segmenti button', has_text=v).click(); g.wait_for_function("v => document.querySelector('.rm-ca > .segmenti .attivo, .rm-ca > .segmenti [aria-selected=true], .rm-ca > .segmenti [aria-pressed=true]').textContent === v", arg=v)
        g.locator('.rm-ca > .segmenti button', has_text='Mese').click(); g.wait_for_selector('.rm-me'); m = g.inner_text('.rm-tes b'); riposo(); g.click('.rm-tes [aria-label$=dopo]'); g.wait_for_function("m => document.querySelector('.rm-tes b').innerText !== m", arg=m); riposo(); g.locator('.rm-q').nth(10).click(); riposo(); g.click('.rm-gi [data-v=ore]'); g.wait_for_selector('.gr-testa, .griglia, .gr-ev'); riposo(); g.click('.testata .indietro'); g.wait_for_selector('.rm-me'); giri += 1
    ok(giri == 10 and g.evaluate(tutto) == prima, 'A3 dieci giri fra viste, mesi, giorni e «Vedi a ore»: nessun record scritto')
    # A4: venti impegni da 20 giorni a due anni, mai due nello stesso giorno
    lont = g.evaluate("() => { for (const t of ['evento', 'task']) Stato.tutti(t).forEach(r => Stato.elimina(r.id)); return Array.from({ length: 20 }, (_, i) => { const d = ymd(piuGiorni(oggi(), 20 + i * 37)); Stato.salva({ id: 'lon' + i, type: 'evento', updatedAt: 0, titolo: 'Lontano numero ' + (i + 1) + ' qui', inizio: d + 'T09:00', fine: d + 'T10:00', tuttoIlGiorno: false, categoriaId: 'cat-salute' }, true); return d; }); }")
    visto = "([d, i]) => document.querySelector('.rm-gi')?.dataset.giorno === d && !!document.querySelector('.rm-gi .rm-apri[data-v=lon' + i + ']')"; da_data = da_frecce = da_cerca = 0
    for i, d in enumerate(lont):
        g.evaluate("() => vai('cal', 'mese', oggi())"); riposo(); g.click('.rm-tes .rm-tronco'); foglio().locator('input[type=date]').fill(d); tasto('Vai'); chiuso(); da_data += g.evaluate(visto, [d, i])
    g.evaluate("() => vai('cal', 'mese', oggi())"); mesi = 0
    for i, d in enumerate(lont):
        while not g.locator('.rm-q[data-g="%s"]:not(.fuori)' % d).count() and mesi < 30: riposo(); m = g.inner_text('.rm-tes b'); g.click('.rm-tes [aria-label$=dopo]'); g.wait_for_function("m => document.querySelector('.rm-tes b').innerText !== m", arg=m); mesi += 1
        riposo(); q = g.locator('.rm-q[data-g="%s"]' % d); punti = q.locator('.rm-pu i').count(); q.click(); da_frecce += punti == 1 and g.evaluate(visto, [d, i])
    for i, d in enumerate(lont):
        g.evaluate("() => vai('cal', 'mese', oggi())"); riposo(); g.click('.testata [aria-label=Cerca]'); c = g.locator('main input').first; c.wait_for(); c.fill('Lontano numero %d qui' % (i + 1)); r = g.locator('main button', has_text='Lontano numero %d qui' % (i + 1)).first; r.wait_for(); riposo(); r.click(); t = foglio().locator('input[type=text]').first; t.wait_for(); da_cerca += t.input_value() == 'Lontano numero %d qui' % (i + 1); g.evaluate("() => document.querySelectorAll('dialog[open]').forEach(x => x.close())")
    ok([da_data, da_frecce, da_cerca] == [20, 20, 20], 'A4 venti impegni lontani: da «Vai a una data» %d, dalle frecce del mese %d (%d tocchi in tutto), da Cerca %d' % (da_data, da_frecce, mesi, da_cerca))
    b.close()
print('\nTUTTO OK' if not err else '\n%d FALLITI: %s' % (len(err), err)); srv.shutdown(); sys.exit(1 if err else 0)
