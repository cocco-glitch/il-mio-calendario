"""15/12/2026 (utente): la mascotte diventa predefinita e resta solo la dettatura, senza voci né conversazioni a voce.
«Lasciamo stare, lascia solo la dettatura vocale, senza voci né conversazioni a voce.» (scheda
docs/scouting/2026-12-15-mascotte-chat-vocale.md, decisioni in fondo). In Chromium a 360 px, nessuna chiamata AI.
Nei test automatici (navigator.webdriver) la mascotte parte solo se chiesta: qui __mascotteAuto la tratta come un uso vero.
- A predefinita: profilo nuovo (nessuna preferenza) → tasto della mascotte presente e «Chiedi o aggiungi…» di Oggi nascosto;
  l'interruttore si chiama «Mascotte assistente» (non più «(prova)») ed è acceso.
- B spenta: l'interruttore la spegne, la scelta resta dopo il ricaricamento (imc-mascotte = '0') e il campo di Oggi torna.
- C niente voce: nella chat non c'è «Leggi le risposte» e, dopo una risposta, speechSynthesis.speak non è mai chiamato.
- D senza riconoscimento vocale (né SpeechRecognition né dictation di Claude): il microfono non c'è e il tenuto premuto
  non offre «Detta» (la dettatura della tastiera del telefono resta), niente avvisi d'errore.
- E artefatto (dist-artefatto, window.claude finto con la capacità `dictation`): il microfono usa la dettatura di Claude,
  start() parte dal tocco, il testo provvisorio e quello definitivo si aggiungono al campo senza inviare, ritoccare ferma.
"""
import os, subprocess
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
srv, base = servi()
if not os.environ.get('IMC_TEST_DIST'):
    subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True)
    subprocess.run(['git', 'checkout', '-q', 'studio/pacchetti'], cwd=RAD, capture_output=True)
srv2, base2 = servi(os.path.join(RAD, 'dist-artefatto'))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

SENZA_SR = "delete window.SpeechRecognition; delete window.webkitSpeechRecognition; Object.defineProperty(window, 'webkitSpeechRecognition', { value: undefined }); Object.defineProperty(window, 'SpeechRecognition', { value: undefined });"
SPIA_VOCE = "window.__mascotteAuto = true; window.__parlato = 0; if (window.speechSynthesis) speechSynthesis.speak = () => { window.__parlato++; };"
# capacità `dictation` del contratto degli artefatti (0.2.110): start/stop, onPartial, onFinal, onState
CLAUDE = """window.__d = { avvii: 0, fermate: 0, p: null, f: null, s: null, chiesta: false };
window.claude = { use: async nome => nome !== 'dictation' ? null : (__d.chiesta = true, Object.freeze({
  start: async () => { __d.avvii++; __d.s && __d.s({ state: 'listening' }); },
  stop: async () => { __d.fermate++; __d.s && __d.s({ state: 'idle', reason: 'stopped' }); },
  onPartial: f => { __d.p = f; }, onFinal: f => { __d.f = f; }, onState: f => { __d.s = f; } })) };"""

def pulisci(pg):
    pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")

with sync_playwright() as p:
    b = p.chromium.launch()
    pagina_err = []
    # ---------- A, B, C, D: PWA ----------
    ctx = b.new_context(viewport={'width': 360, 'height': 740}, bypass_csp=True)
    ctx.add_init_script(SENZA_SR + SPIA_VOCE)
    pg = ctx.new_page(); pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(ruolo_url(base + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    pulisci(pg)
    ok(pg.evaluate("localStorage.getItem('imc-mascotte')") is None, 'A profilo nuovo: nessuna preferenza salvata')
    pg.wait_for_selector('body > .masc-tasto', timeout=10000)
    pg.evaluate("vai('oggi')"); pg.wait_for_function("() => UI.scheda === 'oggi' && !!document.querySelector('main .card')")
    ok(pg.evaluate("(e => !e || getComputedStyle(e).display === 'none')(document.querySelector('.rapido-box'))"), 'A predefinita: tasto presente e «Chiedi o aggiungi…» di Oggi nascosto')
    ok(pg.evaluate("document.documentElement.scrollWidth <= 360"), 'A 360 px senza scorrimento laterale')

    # C: chat senza voce
    pulisci(pg); pg.locator('body > .masc-tasto').click(); pg.wait_for_selector('.masc-chat', timeout=5000)
    ok(pg.locator('text=Leggi le risposte').count() == 0 and pg.locator('[aria-label="Voce della mascotte"]').count() == 0, 'C nessuna scelta della voce nella chat')
    pg.get_by_label('Messaggio per la mascotte').fill('Come si usa l\'app?'); pg.get_by_label('Invia', exact=True).click()
    pg.wait_for_function("() => document.querySelectorAll('.masc-msg.lei').length >= 2", timeout=10000)
    ok(pg.evaluate("window.__parlato") == 0, 'C la risposta non viene letta ad alta voce')
    # D: niente riconoscimento → niente microfono
    ok(pg.locator('[aria-label="Detta il messaggio"]').count() == 0, 'D senza riconoscimento vocale il microfono non c\'è')
    ok(pg.evaluate("!/dettatura non disponibile/i.test(document.getElementById('avvisi').textContent)"), 'D nessun avviso d\'errore')
    pg.keyboard.press('Escape'); pg.wait_for_selector('.masc-chat', state='detached', timeout=5000)
    pg.locator('body > .masc-tasto').dispatch_event('contextmenu'); pg.wait_for_selector('.lungo-menu button')
    voci = pg.evaluate("[...document.querySelectorAll('.lungo-menu button')].map(b => b.textContent.trim())")
    ok(not any(v in ('Parla', 'Detta') for v in voci) and 2 <= len(voci) <= 6, 'D tenuto premuto senza «Detta» né «Parla» (%s)' % voci)
    pg.keyboard.press('Escape')

    # G (15/12, allineamento col campo di Oggi): promemoria senza data scritto in Oggi = per oggi; anteprima sotto il campo
    pg.evaluate("vai('oggi')"); pg.wait_for_function("() => UI.scheda === 'oggi'")
    # lungo() scarta i tocchi entro 500 ms dal tenuto premuto di D: si aspetta quella finestra, a menu chiuso
    pg.wait_for_function("() => !document.querySelector('.lungo-menu') && performance.now() - lungoAppena >= 500")
    pulisci(pg); pg.locator('body > .masc-tasto').click(); pg.wait_for_selector('.masc-chat', timeout=5000)
    campo = pg.get_by_label('Messaggio per la mascotte'); ant = pg.locator('.masc-anteprima')
    ok(ant.count() == 1 and ant.get_attribute('aria-live') == 'polite', 'G anteprima sotto il campo della chat, letta dai lettori di schermo')
    campo.fill(''); campo.press_sequentially('ricordami di comprare il latte')
    t = ant.inner_text()
    ok('Promemoria' in t and 'latte' in t and 'senza data' not in t and pg.evaluate("dataLunga(oggi())") in t, 'G anteprima: promemoria per oggi (%s)' % t)
    campo.fill(''); campo.press_sequentially('dentista domani alle 15')
    t = ant.inner_text(); ok(t.startswith('Evento') and '15:00' in t, 'G anteprima: evento con data e ora (%s)' % t)
    campo.fill(''); campo.press_sequentially('spiegami la mitosi')
    t = ant.inner_text(); ok('Invio' in t and 'Evento' not in t and 'Promemoria' not in t, 'G anteprima: il resto va alla mascotte (%s)' % t)
    campo.fill(''); campo.press_sequentially('ricordami di comprare il latte'); campo.press('Enter')
    pg.wait_for_function("() => Stato.tutti('task').some(t => /latte/.test(t.titolo))", timeout=5000)
    ok(pg.evaluate("Stato.tutti('task').find(t => /latte/.test(t.titolo)).scadenza === ymd(oggi())"), 'G dalla chat aperta in Oggi il promemoria scade oggi, come dal campo')
    ok(ant.inner_text() == '', 'G dopo l\'invio l\'anteprima si svuota')
    pg.keyboard.press('Escape'); pg.wait_for_selector('.masc-chat', state='detached', timeout=5000)

    # B: l'interruttore la spegne e la scelta resta
    pg.evaluate("() => { UI.altroSez = 'studio'; vai('altro'); }")
    pg.wait_for_selector('[aria-label="Mascotte assistente"]', state='attached', timeout=10000)
    ok(pg.locator('[aria-label="Mascotte assistente (prova)"]').count() == 0, 'B l\'interruttore non dice più «(prova)»')
    ok(pg.evaluate("document.querySelector('[aria-label=\"Mascotte assistente\"]').checked"), 'B interruttore acceso di predefinito')
    pg.evaluate("() => { const i = document.querySelector('[aria-label=\"Mascotte assistente\"]'); i.checked = false; i.dispatchEvent(new Event('change', { bubbles: true })); }")
    pg.wait_for_function("() => !document.querySelector('.masc-tasto')", timeout=8000)
    ok(pg.evaluate("localStorage.getItem('imc-mascotte')") == '0', 'B spenta: scelta salvata')
    pg.reload(); pg.wait_for_selector('.tabbar'); pulisci(pg)
    pg.evaluate("vai('oggi')"); pg.wait_for_function("() => UI.scheda === 'oggi' && !!document.querySelector('.rapido-box')")
    pg.wait_for_function("() => document.readyState === 'complete'")
    ok(pg.evaluate("typeof Mascotte === 'undefined'"), 'B spenta: il codice della mascotte non si carica nemmeno')
    ok(pg.locator('.masc-tasto').count() == 0 and pg.evaluate("getComputedStyle(document.querySelector('.rapido-box')).display !== 'none'"), 'B dopo il ricaricamento resta spenta e il campo di Oggi c\'è')
    ctx.close()

    # ---------- F: test automatici senza richiesta: la mascotte non parte (come i fumetti dei tutorial) ----------
    ctx = b.new_context(viewport={'width': 360, 'height': 740}, bypass_csp=True)
    pg = ctx.new_page(); pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(ruolo_url(base + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    pg.wait_for_function("() => document.readyState === 'complete' && !!document.querySelector('.rapido-box')")
    ok(pg.evaluate("typeof Mascotte === 'undefined'") and pg.locator('.masc-tasto').count() == 0, 'F sotto automazione, senza richiesta, la mascotte non parte e il campo di Oggi c\'è')
    # stessa lettura nel campo: in Oggi l'anteprima del promemoria senza data dice oggi (prima diceva «senza data» e poi lo creava per oggi)
    pg.locator('.rapido-box .rapido').press_sequentially('ricordami di comprare il latte')
    t = pg.locator('.rapido-box .rapido-anteprima').inner_text()
    ok('senza data' not in t and pg.evaluate("dataLunga(oggi())") in t, 'F campo di Oggi: anteprima del promemoria per oggi, come la conferma (%s)' % t)
    ctx.close()

    # ---------- E: artefatto con la dettatura di Claude ----------
    ctx = b.new_context(viewport={'width': 360, 'height': 740}, bypass_csp=True)
    ctx.add_init_script(SENZA_SR + SPIA_VOCE + CLAUDE)
    pg = ctx.new_page(); pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(ruolo_url(base2 + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    ok(pg.evaluate("() => IN_ARTEFATTO"), 'E build dell\'artefatto')
    pulisci(pg); pg.wait_for_selector('body > .masc-tasto', timeout=10000)
    pg.wait_for_function("() => __d.chiesta")   # use('dictation') risponde dopo l'avvio (contratto: mai nel primo giro dello script)
    pg.locator('body > .masc-tasto').click(); pg.wait_for_selector('.masc-chat', timeout=5000)
    mic = pg.locator('[aria-label="Detta il messaggio"]')
    ok(mic.count() == 1, 'E con la dettatura di Claude il microfono c\'è')
    pg.get_by_label('Messaggio per la mascotte').fill('Ciao')
    n_io = pg.evaluate("document.querySelectorAll('.masc-msg.io').length")
    mic.click(); pg.wait_for_function("() => __d.avvii === 1", timeout=5000)
    ok(mic.get_attribute('aria-pressed') == 'true', 'E tocco: start() della dettatura di Claude, microfono premuto')
    pg.evaluate("__d.p({ text: 'come' })")
    ok(pg.get_by_label('Messaggio per la mascotte').input_value() == 'Ciao come', 'E testo provvisorio aggiunto al campo')
    pg.evaluate("__d.f({ text: 'come stai' }); __d.p({ text: 'oggi' })")
    ok(pg.get_by_label('Messaggio per la mascotte').input_value() == 'Ciao come stai oggi', 'E frase definitiva tenuta, provvisorio dopo (%s)' % pg.get_by_label('Messaggio per la mascotte').input_value())
    mic.click(); pg.wait_for_function("() => __d.fermate === 1", timeout=5000)
    pg.wait_for_function("() => document.querySelector('[aria-label=\"Detta il messaggio\"]').getAttribute('aria-pressed') === 'false'", timeout=5000)
    ok(pg.evaluate("document.querySelectorAll('.masc-msg.io').length") == n_io, 'E ritoccare ferma la dettatura e non invia da solo')
    ok(pg.evaluate("window.__parlato") == 0, 'E nessuna lettura ad alta voce')
    ok(not pagina_err, 'nessun errore di pagina (%s)' % pagina_err[:2])
    ctx.close(); b.close()
srv.shutdown(); srv2.shutdown()
print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
