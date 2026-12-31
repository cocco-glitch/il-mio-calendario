"""Un file dell'app che non arriva (22/12/2026, fase (c) ridotta): il tocco lo dice, invece di non fare niente. Prima 16 caricamenti su 102 non gestivano l'errore.
- M1 avvio e giro delle schermate con tutti i moduli bloccati: nessun avviso, perché nessuno ha chiesto niente (i caricamenti in secondo piano restano muti);
- M2 il tocco vero (Appunti › ⋯ › Seleziona) con il modulo bloccato: un avviso che dice cosa fare; tornata la rete lo stesso tocco funziona;
- M3 lo stesso se al posto del file arriva una pagina HTML (rete con accesso da confermare); M4 più moduli insieme: un avviso solo;
- M5 dove l'errore era già gestito resta solo il suo messaggio; M6 un modulo chiesto due volte, una gestita e una no; M7 un altro errore non dà questo avviso;
- M9 «Quiz su più pagine» di Wind, confermato col suo pezzo che non arriva (rete ferma, pagina HTML): lo dice; tornata la rete il quiz parte. Finti: il libro aperto e il generatore;
- M8 l'interruttore di Wind torna com'era, così ritoccarlo riprova. Simulato: solo il blocco dei file."""
import re
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, chiudi_rete
srv, BASE = servi(); err = []; TESTO = 'non si è caricata'
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
with sync_playwright() as p:
    b = p.chromium.launch(); c = b.new_context(service_workers='block', viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome'); chiudi_rete(c, forza=True); c.add_init_script('window.__mascotteAuto = true'); pg = c.new_page()
    stato = {'blocca': None, 'html': False, 'fermi': []}
    def filtro(r):
        n = r.request.url.split('/')[-1].split('?')[0]
        if n == 'app.js' or not stato['blocca'] or not re.search(stato['blocca'], n): return r.fallback()
        stato['fermi'].append(n); return r.fulfill(status=200, content_type='text/html', body='<!DOCTYPE html><title>Accedi alla rete</title>') if stato['html'] else r.abort()
    c.route(re.compile(r'\.js\?v='), filtro)
    avvisi = lambda: pg.evaluate("() => Array.from(document.querySelectorAll('#avvisi > *'), x => x.innerText.replace(/\\s+/g, ' ').trim())"); pulisci = lambda: pg.evaluate("() => document.querySelectorAll('#avvisi > *').forEach(x => x.remove())")
    generici = lambda: [x for x in avvisi() if TESTO in x]
    def fermo(n): pg.wait_for_function("n => JSON.parse(localStorage['imc-errori'] || '[]').some(v => v.c === 'modulo' && v.m.startsWith(n))", arg=n); pg.evaluate("() => new Promise(r => requestAnimationFrame(() => setTimeout(r)))")

    stato['blocca'] = '.'; pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar'); fermo('mascotte.js'); visti = generici()
    for i in range(pg.locator('.tabbar button').count()): pg.locator('.tabbar button').nth(i).click(); pg.evaluate("() => new Promise(r => requestAnimationFrame(() => setTimeout(r)))"); pg.wait_for_load_state('networkidle'); visti += generici()
    ok(len(set(stato['fermi'])) >= 3 and not visti, 'M1 avvio e schermate con %d moduli bloccati: nessun avviso (%s)' % (len(set(stato['fermi'])), visti))

    stato['blocca'] = '^aiuti'; pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar'); pg.evaluate("() => { localStorage['imc-errori'] = '[]'; }"); pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_function("() => typeof Mascotte !== 'undefined'"); fermo('aiuti.js')
    ok(not generici(), 'M1 Wind acceso senza la guida, chiesta in secondo piano: nessun avviso (%s)' % generici())

    def seleziona():
        pg.locator('.tabbar button', has_text='Appunti').click(); pg.get_by_role('button', name='Altro degli appunti').click(); pg.get_by_text('Seleziona', exact=False).last.click()
    for n, html in (('M2 modulo bloccato', False), ('M3 una pagina HTML al posto del modulo', True)):
        stato.update(blocca=None); pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar'); pg.evaluate("() => { localStorage['imc-errori'] = '[]'; }"); stato.update(blocca='^carte-ripasso', html=html); pulisci()
        seleziona(); fermo('carte-ripasso.js'); a = avvisi()
        ok(len(a) == 1 and TESTO in a[0] and 'connessione' in a[0] and 'tocca di nuovo' in a[0], '%s: il tocco lo dice e dice cosa fare (%s)' % (n, a))
        stato['blocca'] = None; pulisci(); seleziona()
        try: pg.wait_for_function("() => typeof RipassoCarte !== 'undefined' && !!document.querySelector('.foglio')", timeout=5000); fatto = True
        except Exception: fatto = False
        ok(fatto and not generici(), '%s: tornata la rete, lo stesso tocco apre la selezione' % n)

    stato.update(html=False); pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar'); stato['blocca'] = '^(carte-ripasso|quiz-piano|backup|mappe)'; pulisci()
    CHIEDI = "l => { for (const f of l) void caricaChunk(f, () => false).then(() => 0); }"
    pg.evaluate("() => { localStorage['imc-errori'] = '[]'; }"); pg.evaluate(CHIEDI, ['carte-ripasso.js', 'quiz-piano.js', 'backup.js'])
    for n in ('carte-ripasso.js', 'quiz-piano.js', 'backup.js'): fermo(n)
    ok(len(avvisi()) == 1 and len(generici()) == 1, 'M4 tre moduli mancanti insieme: un avviso solo (%s)' % avvisi())
    pulisci(); pg.evaluate("() => { localStorage['imc-errori'] = '[]'; }"); pg.locator('.tabbar button', has_text='Appunti').click(); pg.get_by_role('button', name='Nuova mappa').first.click(); fermo('mappe.js')
    ok(len(avvisi()) == 1 and not generici(), 'M5 errore già gestito: solo il suo messaggio (%s)' % avvisi())
    pulisci(); pg.evaluate("() => { localStorage['imc-errori'] = '[]'; window.__preso = 0; caricaChunk('backup.js', () => false).then(() => 0, () => { window.__preso++; }); void caricaChunk('backup.js', () => false).then(() => 0); }"); fermo('backup.js')
    ok(pg.evaluate('() => window.__preso') == 1 and len(generici()) == 1, 'M6 stesso modulo chiesto due volte: chi gestisce l’errore lo riceve, per l’altro un avviso')
    pulisci(); pg.evaluate("() => { void Promise.reject(new Error('altro guasto')); void Promise.reject(null); }"); pg.wait_for_function("() => localStorage['imc-errori'].includes('altro guasto')")
    ok(not avvisi(), 'M7 un errore diverso non dà questo avviso (%s)' % avvisi())

    # trovato da D (27/12): il pezzo chiesto solo con «typeof», senza caricarlo: si confermava e non succedeva niente
    LIBRO = """() => { localStorage['imc-errori'] = '[]'; window.__cq = []; window.Lettore = { ora: () => ({ libro: 'Libro di prova', fine: 40, pagina: () => 3, testo: async i => 'Pagina ' + i + ' con abbastanza testo per farne un quiz di prova, senza figure.' }) }; CreaQuiz.daTesto = x => __cq.push(x);
      document.body.append(h('dialog.visore')); document.querySelector('dialog.visore').show(); Mascotte.apri(); }"""
    for n, html in (('rete ferma', False), ('una pagina HTML al posto del pezzo', True)):
        stato.update(blocca=None, html=False); pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_function("() => typeof Mascotte !== 'undefined'"); stato.update(blocca='^lettore', html=html); pulisci()
        pg.evaluate(LIBRO); via = lambda: (pg.get_by_role('button', name='Quiz su più pagine…').click(), pg.locator('.masc-azione button', has_text='Crea quiz').last.click()); via(); fermo('lettore.js'); a = (avvisi(), pg.evaluate('() => __cq.length'))
        ok(len(a[0]) == 1 and TESTO in a[0][0] and a[1] == 0, 'M9 «Quiz su più pagine», %s: lo dice (%s)' % (n, a)); stato['blocca'] = None; pulisci(); via(); pg.wait_for_function('() => __cq.length === 1')
        ok(not generici() and pg.evaluate('() => __cq[0].argomento') == 'Libro di prova, pp. 3–7', 'M9 %s: tornata la rete il quiz parte con le sue pagine' % n)

    stato['blocca'] = '^mascotte'; pg.evaluate("() => localStorage.setItem('imc-mascotte', '0')"); pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    pg.evaluate("async () => { localStorage['imc-errori'] = '[]'; await caricaChunk('ai-claude.js', () => typeof AiClaude !== 'undefined'); foglio({ titolo: 'Prova', corpo: AiClaude.campo('https://api.anthropic.com/v1/messages') }); }")
    leva = pg.locator('[aria-label="Mascotte assistente"]'); leva.dispatch_event('click'); fermo('mascotte.js'); a = (leva.is_checked(), len(generici()))
    stato['blocca'] = None; pulisci(); leva.dispatch_event('click'); pg.wait_for_function("() => typeof Mascotte !== 'undefined' && localStorage.getItem('imc-mascotte') === '1'", timeout=5000) if not a[0] else None
    ok(a == (False, 1) and leva.is_checked(), 'M8 Wind non si carica: avviso e interruttore di nuovo spento; ritoccato con la rete, si accende (%s)' % (a,))
    b.close()
print('\n' + ('TUTTO OK' if not err else '%d FALLITI: %s' % (len(err), err)))
raise SystemExit(1 if err else 0)
