"""23/12/2026 (scelta dell'utente): blocco facoltativo dopo 14 giorni senza un accesso a Google (06-blocco.ts). Drive finto, orologio finto, dati inventati.
- Spento all'inizio: anche dopo mesi non succede niente. Acceso: 13 giorni no (con preavviso negli ultimi 3, una volta al giorno), 14 sì.
- Bloccato: nella pagina non resta nessun dato, nemmeno da avvisi, fogli o Wind arrivati dopo; dice le modifiche non inviate; non cancella niente; entrando torna tutto.
- Orologio: indietro non allunga i 14 giorni; indietro di oltre un giorno chiede di entrare. Ospite e senza account: mai.
- Il preavviso è uno al giorno di calendario: due aperture lo stesso giorno, uno solo; passata la mezzanotte torna. Gli orari si scelgono perché le due
  aperture cadano nello stesso giorno: con +12,1 e +12,2 fissi, fra le 19:12 e le 21:36 di Roma in mezzo c'era la mezzanotte e il test falliva.
Uso: python3 test/blocco_accesso.py   (PARTENZA=19:30 fa partire l'orologio del dispositivo da quell'ora di Roma)"""
import datetime, http.server, os, socketserver, sys, threading, zoneinfo
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from drive_finto import Drive, dispositivo, a_mano, sync, tutto_su, crea, vede
DIST = os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist'); FOTO = os.environ.get('FOTO'); err = []
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s, *a, **k): super().__init__(*a, directory=DIST, **k)
    def log_message(s, *a): pass
srv = socketserver.ThreadingTCPServer(('127.0.0.1', 0), H); srv.daemon_threads = True; threading.Thread(target=srv.serve_forever, daemon=True).start(); base = 'http://127.0.0.1:%d/' % srv.server_address[1]
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
G = 86400000
def partenza():   # quanto spostare l'orologio per cominciare all'ora chiesta, oggi
    if not os.environ.get('PARTENZA'): return 0
    o = datetime.datetime.now(zoneinfo.ZoneInfo('Europe/Rome')); h, m = map(int, os.environ['PARTENZA'].split(':')); return int((o.replace(hour=h, minute=m, second=0) - o).total_seconds() * 1000)
# spostamento dell'orologio in localStorage: vale dalla riapertura, come cambiarlo nelle impostazioni del telefono
OROLOGIO = "{ const D = Date, k = Number(localStorage.getItem('prova-orologio') || 0); if (k) window.Date = class extends D { constructor(...a) { a.length ? super(...a) : super(D.now() + k); } static now() { return D.now() + k; } }; window.__senzaRete = localStorage.getItem('prova-senzarete') === '1'; }"
with sync_playwright() as p:
    b = p.chromium.launch()
    def nuovo():
        d = Drive(); a = dispositivo(b, base, d, off=partenza()); a.context.add_init_script(OROLOGIO); a_mano(a); sync(a); crea(a, 'seg', 'Visita segreta'); tutto_su(a); return d, a
    def dopo(a, giorni, rete=False):
        a.evaluate("([k, r]) => { localStorage.setItem('prova-orologio', k); localStorage.setItem('prova-senzarete', r ? '0' : '1'); }", [int(giorni * G), rete]); a.reload(); a.wait_for_selector('.tabbar, h1:text-is("Entra con Google")'); return a.locator('h1:text-is("Entra con Google")').count() == 1
    # con internet e la sessione Google aperta la sync d'avvio può riuscire prima del tocco (è un accesso riuscito): allora il pulsante non c'è già più
    def entra(a): a.evaluate("() => [...document.querySelectorAll('button')].find(b => b.textContent === 'Entra con Google')?.click()")
    def torna(a):
        try: a.get_by_text('l’app ti chiederà di entrare').wait_for(timeout=8000); return True
        except Exception: return False
    d, a = nuovo(); ok(not dopo(a, 90), 'spento all\'inizio: dopo 90 giorni si apre come sempre'); dopo(a, 0, True)
    a.set_viewport_size({'width': 360, 'height': 780}); a.evaluate("() => { void Stato.salva({ ...imp(), scala: 1.25 }); applicaTema(); UI.altroSez = 'dati'; vai('altro'); }"); s = a.locator('[data-blocco]'); s.wait_for(); a.evaluate("() => document.querySelector('[data-blocco]').scrollIntoView({ block: 'center' })"); t = s.inner_text()
    ok(not a.locator('[data-blocco] input').is_checked() and 'non una cifratura' in t and 'Senza internet resti fuori anche tu' in t and a.evaluate('() => document.documentElement.scrollWidth') <= 360, 'interruttore spento, con i limiti scritti, intero a 360 px con testo 1,25')
    if FOTO: a.screenshot(path=FOTO + '/b14-interruttore.png')
    a.locator('[data-blocco] input').check(); a.wait_for_function('() => imp().blocco14 === true'); tutto_su(a); crea(a, 'nuovo', 'solo qui')
    ok(not dopo(a, 10) and 'ti chiederà di entrare' not in a.inner_text('body'), 'dopo 10 giorni niente')
    # stesso giorno di calendario, con 2 minuti di margine; se fra +12,1 e +12,2 cade la mezzanotte, fra +12,3 e +12,4 non può
    ORA = "const ora = Date.now() - Number(localStorage.getItem('prova-orologio') || 0)"
    uno, due = next((x, y) for x, y in ((12.1, 12.2), (12.3, 12.4)) if a.evaluate("([x, y]) => { " + ORA + "; return ymd(new Date(ora + x)) === ymd(new Date(ora + y + 12e4)); }", [x * G, y * G]))
    ok(not dopo(a, uno), 'dopo 12 si apre'); a.get_by_text('Fra 2 giorni l’app ti chiederà di entrare').wait_for()
    ok(not dopo(a, due) and 'ti chiederà di entrare' not in a.inner_text('body'), 'il preavviso esce una volta al giorno (+%s e +%s)' % (uno, due))
    domani = a.evaluate("() => { " + ORA + ", d = new Date(Date.now()); d.setHours(24, 1, 0, 0); return (d.getTime() - ora) / 864e5; }")
    ok(not dopo(a, domani), 'passata la mezzanotte si apre ancora (+%.2f)' % domani); ok(torna(a), 'e il preavviso torna'); ok(dopo(a, 14.1), 'dopo 14 chiede di entrare')
    a.evaluate("() => { avviso('Visita segreta fra un’ora'); foglio({ titolo: 'Visita segreta', corpo: h('p', null, 'x') }); disegna(); vai('cal', 'agenda'); }"); a.evaluate('() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))')
    x = a.evaluate('() => document.body.outerHTML'); ok('segreta' not in x and a.evaluate("() => [...document.body.children].filter(x => !/^(LINK|STYLE|SCRIPT)$/.test(x.tagName)).length") == 1 and a.evaluate("() => getComputedStyle(document.querySelector('.btn')).minHeight") != '0px', 'nella pagina non resta nessun dato, nemmeno da avvisi e fogli'); ok('1 modifica non è ancora su Drive' in a.inner_text('body'), 'dice le modifiche non inviate')
    if FOTO: a.screenshot(path=FOTO + '/b14-bloccato.png')
    ok(a.evaluate("async () => (await DB.apri()).some(r => r.id === 'seg')"), 'non cancella niente'); ok(dopo(a, 2), 'orologio riportato indietro: resta chiuso')
    ok(dopo(a, 14.5, True), 'torna internet: resta chiuso finché non si entra'); entra(a); a.wait_for_selector('.tabbar', timeout=15000); ok(vede(a, 'seg') == 'Visita segreta' and 'nuovo' in d.record(), 'si entra: torna tutto e la modifica parte'); ok(not dopo(a, 20), 'i 14 giorni ripartono da qui')
    ok(not a.errori, 'nessun errore di pagina %s' % a.errori[:2]); a.context.close()
    d, a = nuovo(); a.evaluate('() => Blocco.accendi(true)'); a.wait_for_function('() => imp().blocco14 === true'); tutto_su(a); idc = a.evaluate('() => Privacy.idDispositivo()'); k = dispositivo(b, base, d); a_mano(k); sync(k); k.evaluate("async i => { const r = Stato.prendi(i); r.revocato = 'subito'; await Stato.salva(r); }", idc); tutto_su(k)
    ok(dopo(a, 15, True) and a.evaluate("() => document.activeElement?.tagName") == 'H1', 'bloccato: il fuoco è sul titolo'); d.prima = lambda m, u, x: (503, 'non ora') if u.startswith('/upload/') else None; entra(a); a.locator('h1:text-is("Dispositivo scollegato")').wait_for(timeout=15000); ok(a.evaluate('() => !!Drive.stato.email'), 'lo dice appena i dati non ci sono più, anche mentre riprova la conferma'); d.prima = None; t = a.inner_text('body')
    ok('non cancellati' not in t and 'sono stati cancellati' in t and a.evaluate("() => document.activeElement?.tagName") == 'H1' and a.evaluate("async () => !(await DB.apri()).some(r => r.id === 'seg')"), 'scollegato mentre era bloccato: dice che i dati sono stati cancellati, ed è vero')
    a.get_by_role('button', name='Riapri l’app').click(); a.wait_for_selector('.tabbar'); ok(vede(a, 'seg') is None and not a.errori, 'e si riapre vuota'); a.context.close(); k.context.close()
    c = b.new_context(service_workers='block', locale='it-IT', timezone_id='Europe/Rome'); c.route('https://**/*', lambda r: r.abort()); c.add_init_script(OROLOGIO); g = c.new_page(); g.goto(base + 'index.html'); g.wait_for_selector('.tabbar'); g.evaluate('() => Blocco.accendi(true)'); ok(not dopo(g, 60), 'senza account collegato non si chiude mai'); b.close()
print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); sys.exit(1 if err else 0)
