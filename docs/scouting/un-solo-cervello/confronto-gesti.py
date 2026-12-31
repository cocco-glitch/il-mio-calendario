"""N59, soglie A1, A3, A4 e C3 di D (27/12/2026): a layout nuovo SPENTO l'app fa le stesse cose di quella di riferimento.
Uso: PYTHONPATH=test python3 docs/scouting/un-solo-cervello/confronto-gesti.py <dist di riferimento> <dist nuova>
- A1: 20 dispositivi mai visti partono tutti col layout di oggi, senza chiedere pezzi di quello nuovo;
- A3: 30 gesti uguali sulle due versioni, con una sincronizzazione dopo ognuno, stessa ora ferma e stesso caso: record uguali campo per campo, stesse richieste a Drive nello stesso ordine, stessi pezzi scaricati (in più solo set-pilota.js);
- C3: dalla versione di riferimento alla nuova, layout acceso, modifiche, e ritorno alla versione di prima: nessun record perso, l'app di prima parte;
- A4: tempo fino alla barra, mediane di avvii alternati. Drive finto, dati inventati, niente rete."""
import http.server, json, socketserver, statistics, sys, threading, time
from playwright.sync_api import sync_playwright
from comune import attendi_async, ruolo_url
from comune_finequiz import QUIZ, rispondi, via_avvisi
from drive_finto import Drive, GIS, a_mano, sync, tutto_su
VECCHIA, NUOVA = sys.argv[1:3]; err = []
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else ' -> %s' % (d,)), flush=True)
    if not c: err.append(m)
class Sito:   # un indirizzo solo, la cartella si cambia: come una versione nuova messa online
    def __init__(s, d):
        s.d = d
        class H(http.server.SimpleHTTPRequestHandler):
            def __init__(h, *a, **k): super().__init__(*a, directory=s.d, **k)
            def log_message(h, *a): pass
            def end_headers(h): h.send_header('Cache-Control', 'no-store'); super().end_headers()
        t = socketserver.ThreadingTCPServer(('127.0.0.1', 0), H); t.daemon_threads = True; threading.Thread(target=t.serve_forever, daemon=True).start(); s.url = 'http://127.0.0.1:%d/' % t.server_address[1]
# il rumore del tocco (src/04-tocco.ts) pesca migliaia di numeri da Math.random quando l'audio del browser è pronto, cioè in un momento che cambia da un giro all'altro: senza audio la sequenza è sempre la stessa (27/12: la versione di prima era diversa da sé stessa 3 volte su 4)
CASO = """(() => { delete window.AudioContext; delete window.webkitAudioContext; let s = 7; const r = () => (s = (s * 16807) % 2147483647) / 2147483647; Math.random = r; crypto.getRandomValues = a => { for (let i = 0; i < a.length; i++) a[i] = Math.floor(r() * 4294967296); return a; };
  crypto.randomUUID = () => 'xxxxxxxx-xxxx-4xxx-8xxx-xxxxxxxxxxxx'.replace(/x/g, () => Math.floor(r() * 16).toString(16)); })()"""
def telefono(b, url, drv=None, caso=True):
    c = b.new_context(bypass_csp=True, viewport={'width': 390, 'height': 844}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce')
    c.route('**/*google*/**', lambda r: r.fulfill(status=200, content_type='application/javascript', body='// finto')); d = drv or Drive(); c.expose_function('__drv', lambda m, u, x: d.chiama(m, u, x)); c.add_init_script(GIS)
    if caso: c.add_init_script(CASO)
    g = c.new_page(); g.set_default_timeout(15000); g.chiesti = []; g.on('request', lambda r: g.chiesti.append(r.url.split('/')[-1].split('?')[0])); g.on('pageerror', lambda e: ok(False, 'nessun errore di pagina', str(e)[:300]))
    if caso: g.clock.set_fixed_time('2027-01-13T09:20:00+01:00')
    g.goto(ruolo_url(url + 'index.html', 'owner')); g.wait_for_selector('.tabbar'); return g
RECORD = "() => Stato.scritto().then(() => JSON.stringify([...Stato.rec.values()].map(r => JSON.stringify(Object.fromEntries(Object.entries(r).sort()))).sort()))"
BARRA = "() => [...document.querySelectorAll('.tabbar button')].map(e => e.textContent.trim()).join()"
def trenta(g):
    """30 gesti: quelli con un pulsante si toccano, gli altri chiamano la funzione del pulsante."""
    n = 0; chiudi = "() => { document.querySelectorAll('dialog[open]').forEach(d => d.close()); }"
    def fatto(): nonlocal n; n += 1; sync(g)   # una sincronizzazione dopo ogni gesto
    for i in range(4):   # 1-4 eventi nuovi, dal foglio
        g.evaluate('() => { apriEvento(); }'); g.locator('dialog[open] .modulo input[type=text], dialog[open] .modulo input:not([type])').first.fill('Evento %d' % i); g.locator('dialog[open] button', has_text='Salva').first.click(); g.wait_for_function("t => Stato.tutti('evento').some(e => e.titolo === t)", arg='Evento %d' % i); g.evaluate(chiudi); fatto()
    for i in range(4): g.evaluate("i => Stato.salva({ id: 'pr' + i, type: 'task', updatedAt: 0, titolo: 'Promemoria ' + i, scadenza: ymd(oggi()), priorita: 0, fatto: false })", i); fatto()   # 5-8
    for i in range(2): g.evaluate("i => { const t = Stato.prendi('pr' + i); return Stato.salva({ ...t, fatto: true }); }", i); fatto()   # 9-10
    g.evaluate("() => Stato.elimina('pr3')"); fatto(); g.evaluate("() => { const e = Stato.tutti('evento').find(x => x.titolo === 'Evento 0'); return Stato.elimina(e.id); }"); fatto()   # 11-12
    g.evaluate("() => { const e = Stato.tutti('evento').find(x => x.titolo === 'Evento 1'); return Stato.salva({ ...e, titolo: 'Evento 1 spostato' }); }"); fatto()   # 13
    for i in range(3): g.evaluate("i => Stato.salva({ id: 'l' + i, type: 'libro', updatedAt: 0, nome: 'Libro ' + i, materia: 'BIO', pdf: [{ id: 'drv-' + i, nome: 'Libro ' + i + '.pdf', pagine: 90 }], fonte: 'auto', mappa: null })", i); fatto()   # 14-16
    g.locator('.tabbar button', has_text='Biblioteca').click(); g.locator('.bc-cart', has_text='BIO').first.click(); g.locator('.bib-riga', has_text='Libro 0').first.wait_for(); fatto()   # 17
    g.evaluate("async () => { window.__c = await Cartelle.crea('Semestre'); await Cartelle.sposta(['l0', 'l1'], __c); }"); fatto(); g.evaluate("() => Cartelle.rinomina(__c, 'Primo semestre').then(() => 0)"); fatto()   # 18-19
    g.locator('.bc-perc button', has_text='Biblioteca').click(); g.locator('.bc-cart', has_text='Primo semestre').first.click(); g.get_by_role('button', name='Cartella Primo semestre: altro').click(); g.get_by_role('menuitem', name='Elimina la cartella…').click(); g.get_by_role('button', name='Elimina la cartella', exact=True).click(); g.locator('.bc-cart', has_text='Primo semestre').wait_for(state='detached'); fatto()   # 20
    for s in ('Calendario', 'Studio', 'Oggi', 'Altro'): g.locator('.tabbar button', has_text=s).click(); fatto()   # 21-24
    g.evaluate("() => { UI.altroSez = 'aspetto'; disegna(); }"); fatto(); g.evaluate("() => Stato.salva({ ...imp(), tema: 'scuro' }).then(applicaTema)"); fatto()   # 25-26
    g.evaluate("() => vai('studio')"); g.evaluate("t => { trovaScheda = () => JSON.parse(t); }", SCHEDA); g.evaluate(QUIZ, [3, 'neuro', False]); g.wait_for_selector('.qz-domanda'); fatto(); rispondi(g, sbaglia=(1,)); g.wait_for_selector('.qz-livelli', state='attached'); fatto(); via_avvisi(g); g.click('.visore-testa > .btn-testo'); g.locator('.visore').wait_for(state='detached'); fatto()   # 27-29
    g.evaluate("() => Stato.salva({ id: 'ap1', type: 'appunto', updatedAt: 0, titolo: 'Appunto', testo: 'Una riga.', materia: 'BIO' })"); fatto(); return n
with sync_playwright() as p:
    b = p.chromium.launch(); nuova = Sito(NUOVA); vecchia = Sito(VECCHIA); bene = 0
    for i in range(20):
        g = telefono(b, nuova.url, caso=False); r = [g.evaluate(BARRA).startswith('Oggi'), g.evaluate("() => localStorage.getItem('imc-rami')") is None, not [x for x in g.chiesti if 'rami' in x or 'home-nuova' in x]]; bene += all(r); g.context.close()
    ok(bene == 20, 'A1 dispositivo mai visto: parte col layout di oggi, nessun pezzo del nuovo chiesto, %d su 20' % bene)
    g = telefono(b, vecchia.url); attendi_async(g, "async () => { const B = await Banca.carica(3); return Object.keys(B.schede).some(k => k[0] === 'C' && trovaScheda(k)); }", timeout=15000)   # con l'account finto di Drive le schede di prova non ci sono: si prende da qui quella del quiz
    SCHEDA = g.evaluate("() => { const t = trovaScheda('C-3.1.1-1'); return JSON.stringify({ pk: t.pk, m: t.m, micro: t.micro, s: t.s }); }"); g.context.close(); out = []
    for s in (vecchia, nuova):
        d = Drive(); g = telefono(b, s.url, d); a_mano(g); tutto_su(g); d.log.clear(); n = trenta(g); g.wait_for_timeout(1500); tutto_su(g)   # 1,5 s (D, 27/12): a volte esito.js arriva in ritardo
        out.append(dict(n=n, rec=sorted(json.loads(g.evaluate(RECORD))), log=list(d.log), su=json.dumps(d.record(), sort_keys=True), pezzi=set(x for x in g.chiesti if x.endswith('.js')), spazio=sorted(g.evaluate('() => Object.keys(localStorage)')))); g.context.close()
    a, z = out; diversi = [(x[:300], y[:300]) for x, y in zip(a['rec'], z['rec']) if x != y][:3]
    ok(a['n'] == z['n'] == 30 and a['rec'] == z['rec'], 'A3 30 gesti: gli stessi %d record, campo per campo' % len(z['rec']), [len(a['rec']), len(z['rec']), diversi]); ok(a['log'] == z['log'], 'A3 le stesse %d richieste a Drive, nello stesso ordine' % len(z['log']), [len(a['log']), len(z['log'])]); ok(a['su'] == z['su'], 'A3 su Drive resta lo stesso contenuto')
    ok(z['pezzi'] - a['pezzi'] <= {'set-pilota.js'} and not a['pezzi'] - z['pezzi'], 'A3 stessi pezzi scaricati, in più: %s' % (', '.join(sorted(z['pezzi'] - a['pezzi'])) or 'nessuno'), [z['pezzi'] ^ a['pezzi']]); ok(a['spazio'] == z['spazio'], 'A3 le stesse voci nella memoria del browser', set(a['spazio']) ^ set(z['spazio']))
    # C3
    sito = Sito(VECCHIA); g = telefono(b, sito.url, caso=False); a_mano(g); g.evaluate("async () => { for (let i = 0; i < 40; i++) await Stato.salva({ id: 'c3-' + i, type: 'task', updatedAt: 0, titolo: 'Voce ' + i, scadenza: null, priorita: 0, fatto: false }); await Stato.scritto(); }"); L = "() => JSON.stringify(Stato.tutti('task').filter(t => /^c3-/.test(t.id)).map(t => [t.id, t.titolo, t.fatto]).sort())"; prima = g.evaluate(L)
    sito.d = NUOVA; g.reload(); g.wait_for_selector('.tabbar'); ok(g.evaluate(BARRA).startswith('Oggi') and g.evaluate(L) == prima, 'C3 dalla versione di prima alla nuova: parte spento, 40 record su 40')
    g.evaluate("() => localStorage.setItem('imc-rami', '1')"); g.reload(); g.wait_for_selector('.rm-ing')
    for s in ('Calendario', 'Studio', 'Biblioteca', 'Wind', 'Home'): g.locator('.tabbar button', has_text=s).click()
    g.evaluate("async () => { await Stato.salva({ ...Stato.prendi('c3-1'), fatto: true }); await Stato.salva({ ...Stato.prendi('c3-2'), titolo: 'Cambiata da acceso' }); await Stato.scritto(); }"); ora = g.evaluate(L)
    sito.d = VECCHIA; g.reload(); g.wait_for_selector('.tabbar'); ok(g.evaluate(BARRA).startswith('Oggi') and g.evaluate(L) == ora != prima and g.evaluate("() => { vai('cal'); vai('studio'); vai('oggi'); return !!document.querySelector('main'); }"), 'C3 ritorno alla versione di prima con la scelta accesa: parte com’era, con le modifiche fatte da acceso', g.evaluate(L)[:200]); g.context.close()
    # A4
    t = {'prima': [], 'nuova': []}
    for i in range(24):
        k = ('prima', 'nuova')[(i + i // 2) % 2]; g = telefono(b, (vecchia if k == 'prima' else nuova).url, caso=False); g.reload(); g.wait_for_selector('.tabbar'); t[k].append(g.evaluate("() => performance.getEntriesByName('first-contentful-paint')[0].startTime")); g.context.close()
    m = {k: statistics.median(v) for k, v in t.items()}; print('  misura  primo contenuto, mediana di %d: prima %.0f ms, nuova %.0f ms' % (len(t['nuova']), m['prima'], m['nuova'])); ok(m['nuova'] - m['prima'] <= 50, 'A4 avvio: non oltre 50 ms in più (%+.0f)' % (m['nuova'] - m['prima']), t); b.close()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err)); sys.exit(1 if err else 0)
