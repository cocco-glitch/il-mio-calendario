"""Notte 13→14/12/2026 (utente): prototipo della mascotte assistente, dietro l'interruttore «Mascotte assistente (prova)».
API di Anthropic simulata (pg.route): nessuna chiamata vera, nessuna spesa.
- interruttore in Altro › Studio e AI › Claude: acceso → tasto della mascotte in ogni schermata, «Chiedi o aggiungi…» di Oggi nascosto;
- tocco → chat; senza chiave risponde con la guida dell'app (ELENCO) e dice dove mettere la chiave;
- con la chiave: la richiesta porta guida e schermata, la risposta compare, le azioni innocue partono (apri), quelle che
  creano o spendono chiedono «Avvia» (scheda-azione), e «Annulla» non fa nulla;
- un evento con data si crea subito come dal campo di Oggi (annullabile);
- tenuto premuto (contextmenu): scorciatoie, al massimo 6, nessuna pericolosa;
- nel lettore (dialog.visore) il tasto c'è anche dentro il dialog; microfono assente → avviso, niente errori;
- spento: tasto via e campo di Oggi di nuovo visibile; 360 px senza scorrimento laterale; tutorial «mascotte» in ELENCO."""
import json, os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url

srv, _ = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

viste = []
risposta = {'j': {'risposta': 'Apro la Biblioteca.', 'azioni': [{'tipo': 'apri', 'vista': 'biblioteca'}]}}
def anthropic(route):
    r = route.request
    cors = {'access-control-allow-origin': '*', 'access-control-allow-headers': '*', 'content-type': 'application/json'}
    if r.method == 'OPTIONS': route.fulfill(status=204, headers=cors); return
    corpo = json.loads(r.post_data or '{}'); viste.append(corpo)
    route.fulfill(status=200, headers=cors, body=json.dumps({'model': corpo['model'], 'stop_reason': 'end_turn',
        'content': [{'type': 'text', 'text': json.dumps(risposta['j'])}], 'usage': {'input_tokens': 2000, 'output_tokens': 120}}))

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, service_workers='block', locale='it-IT')
    ctx.route('https://api.anthropic.com/**', anthropic)
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(ruolo_url('http://127.0.0.1:%d/index.html' % srv.server_address[1], 'owner')); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => { document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove()); Object.keys(IA.tutteChiavi()).forEach(k => IA.impostaChiave(k, '')); localStorage.removeItem('imc-claude-chiave'); }")

    # --- interruttore nel riquadro Claude ---
    pg.evaluate("() => { UI.altroSez = 'studio'; vai('altro'); }")
    pg.wait_for_selector('[aria-label="Mascotte assistente (prova)"]', state='attached', timeout=10000)
    # percorso vero: si apre la sezione piegata. All'avvio la vista Altro può ridisegnarsi (moduli caricati dopo)
    # e richiudere la sezione: si riapre e si riprova, con un'attesa su condizione invece di un tempo fisso
    APRI = """() => { const i = document.querySelector('[aria-label="Mascotte assistente (prova)"]'); if (!i) return false; for (let d = i.closest('details'); d; d = d.parentElement && d.parentElement.closest('details')) d.open = true; return i.getBoundingClientRect().width > 0; }"""
    sw = pg.get_by_label('Mascotte assistente (prova)', exact=True)
    pg.wait_for_function(APRI, timeout=10000)
    ok(not sw.is_checked(), 'interruttore spento di predefinito')
    for prova in range(4):
        pg.wait_for_function(APRI, timeout=10000)
        try:
            sw.check(timeout=3000); break
        except Exception:
            if prova == 3: raise
    pg.wait_for_selector('body > .masc-tasto', timeout=8000)
    ok(pg.evaluate("localStorage.getItem('imc-mascotte')") == '1', 'acceso: preferenza salvata sul dispositivo')
    pg.evaluate("vai('oggi')"); pg.wait_for_function("() => UI.scheda === 'oggi' && !!document.querySelector('main .card')")
    ok(pg.evaluate("(e => !e || getComputedStyle(e).display === 'none')(document.querySelector('.rapido-box'))"), 'Oggi: «Chiedi o aggiungi…» lascia il posto alla mascotte')
    t = pg.locator('body > .masc-tasto')
    bb = t.bounding_box()
    ok(bb and bb['width'] >= 44 and bb['height'] >= 44 and bb['x'] + bb['width'] <= 360, 'tasto della mascotte ≥ 44 px, dentro i 360 px (%s)' % bb)
    ok(pg.evaluate("innerWidth >= document.documentElement.scrollWidth"), 'Oggi a 360 px: nessuno scorrimento laterale')

    # --- tenuto premuto: scorciatoie ---
    t.dispatch_event('contextmenu'); pg.wait_for_selector('.lungo-menu button')
    voci = pg.evaluate("[...document.querySelectorAll('.menu-lungo button, [role=menu] button, .lungo-menu button')].map(b => b.textContent.trim()).filter(Boolean)")
    ok(2 <= len(voci) <= 6 and any('Parla' in v for v in voci), 'tenuto premuto: scorciatoie (≤ 6) con «Parla» (%s)' % voci)
    pg.keyboard.press('Escape')
    pg.evaluate("document.querySelectorAll('.foglio-sfondo, dialog[open]').forEach(d => d.close ? d.close() : d.remove())")
    # lungo() scarta i clic che arrivano entro 500 ms da un tocco prolungato: si aspetta quella finestra
    pg.wait_for_function("() => !document.querySelector('.lungo-sfondo') && performance.now() - lungoAppena >= 500")

    # --- senza chiave: guida locale ---
    t.click(); pg.wait_for_selector('.masc-chat', timeout=5000)
    pg.get_by_label('Messaggio per la mascotte').fill('come aggiungo una chiave?'); pg.keyboard.press('Enter'); pg.wait_for_function("() => document.querySelectorAll('.masc-msg.lei').length >= 2")
    ultimo = pg.evaluate("[...document.querySelectorAll('.masc-msg.lei')].pop().textContent")
    ok('chiave' in ultimo.lower() and 'Claude' in ultimo, 'senza chiave: risposta dalla guida e dove mettere la chiave (%s)' % ultimo[:80])
    ok(not viste, 'senza chiave nessuna chiamata all\'API')
    # microfono: in Chromium di prova il riconoscimento non c'è → avviso
    pg.get_by_label('Parla alla mascotte').click(); pg.wait_for_function("() => !!document.querySelector('.masc.ascolto') || /microfono|sentito/i.test(document.getElementById('avvisi').textContent)", timeout=8000)   # il tocco ha un effetto: faccia «in ascolto» o avviso
    av = pg.evaluate("document.getElementById('avvisi').textContent")
    ok('microfono' in av.lower() or pg.evaluate("!!(window.SpeechRecognition || window.webkitSpeechRecognition)"), 'microfono assente: avviso chiaro (%s)' % av[-80:])
    # evento con data: come il campo di Oggi, subito e annullabile
    n0 = pg.evaluate("Stato.tutti('evento').length")
    pg.get_by_label('Messaggio per la mascotte').fill('dentista domani alle 15'); pg.keyboard.press('Enter'); pg.wait_for_function("n => Stato.tutti('evento').length > n", arg=n0, timeout=5000)
    ok(pg.evaluate("Stato.tutti('evento').length") == n0 + 1 and not viste, 'evento con data: creato subito, in locale (%d → %d)' % (n0, pg.evaluate("Stato.tutti('evento').length")))

    # --- con la chiave Claude (simulata) ---
    pg.evaluate("localStorage.setItem('imc-claude-chiave', 'sk-ant-prova')")
    pg.get_by_label('Messaggio per la mascotte').fill('dove sono i miei libri?'); pg.keyboard.press('Enter')
    pg.wait_for_function("() => UI.scheda === 'biblioteca'", timeout=15000)
    c = viste[-1]
    ok('GUIDA DELL\'APP' in c.get('system', '') and 'Tieni premuto' in c.get('system', '') and 'Schermata' not in c.get('system', ''), 'system = istruzioni + guida dell\'app (ELENCO), uguale a ogni messaggio (cache dei prompt)')
    ok(c['messages'][-1]['content'].startswith('Oggi è') and 'Schermata: oggi' in c['messages'][-1]['content'] and c['messages'][-1]['content'].endswith('RICHIESTA: dove sono i miei libri?'), 'schermata e richiesta nell\'ultimo messaggio')
    ok(c.get('cache_control') == {'type': 'ephemeral'}, 'cache dei prompt accesa (cache_control)')
    ok('Apro la Biblioteca.' in pg.evaluate("[...document.querySelectorAll('.masc-msg.lei')].map(x => x.textContent).join(' | ')"), 'risposta mostrata nella chat')
    ok(True, 'azione innocua «apri biblioteca» eseguita senza conferma')
    # azione che spende token → scheda «Avvia / Annulla»
    risposta['j'] = {'risposta': 'Posso farlo.', 'azioni': [{'tipo': 'quiz_pagina', 'n': 10}]}
    pg.get_by_label('Messaggio per la mascotte').fill('fammi un quiz su questa pagina'); pg.keyboard.press('Enter')
    pg.wait_for_selector('.masc-azione', timeout=15000)
    sch = pg.locator('.masc-azione').last
    ok('10 domande' in sch.inner_text() and sch.get_by_role('button', name='Avvia').count() == 1, 'quiz sulla pagina: chiede conferma con «Avvia» (%s)' % sch.inner_text()[:80])
    sch.get_by_role('button', name='Annulla').click(); pg.wait_for_function("() => /Annullato/.test([...document.querySelectorAll('.masc-azione')][0].textContent)")
    ok('Annullato' in sch.inner_text() and sch.get_by_role('button', name='Avvia').count() == 0, '«Annulla»: niente parte')
    risposta['j'] = {'risposta': 'Ecco.', 'azioni': [{'tipo': 'quiz_pagina', 'n': 5}]}
    pg.get_by_label('Messaggio per la mascotte').fill('quiz su questa pagina'); pg.keyboard.press('Enter')
    pg.wait_for_function("() => document.querySelectorAll('.masc-azione').length >= 2", timeout=15000)
    pg.locator('.masc-azione').last.get_by_role('button', name='Avvia').click(); pg.wait_for_function("() => /Apri prima/.test([...document.querySelectorAll('.masc-msg.lei')].pop().textContent)", timeout=5000)
    ok('Apri prima una pagina' in pg.evaluate("[...document.querySelectorAll('.masc-msg.lei')].pop().textContent"), 'senza PDF aperto: dice di aprire una pagina')
    pg.keyboard.press('Escape')

    # --- dentro il lettore (dialog modale) ---
    pg.evaluate("() => { document.querySelectorAll('dialog[open]').forEach(d => d.close()); visore('Libro di prova'); }"); pg.wait_for_selector('dialog.visore[open] .masc-tasto', timeout=5000)
    ok(pg.locator('dialog.visore[open] .masc-tasto').count() == 1, 'lettore/visore aperto: la mascotte c\'è anche lì')
    pg.evaluate("document.querySelectorAll('dialog[open]').forEach(d => d.close())")

    ok(pg.evaluate("Aiuti.ELENCO.some(a => a.id === 'mascotte' && /Tieni premuto/.test(a.testo))"), 'tutorial «mascotte» in ELENCO (tasti multifunzione)')

    # --- spento ---
    pg.evaluate("Mascotte.imposta(false); vai('oggi')"); pg.wait_for_function("() => !document.querySelector('.masc-tasto') && !!document.querySelector('.rapido-box')")
    ok(pg.locator('.masc-tasto').count() == 0 and pg.evaluate("(e => !!e && getComputedStyle(e).display !== 'none')(document.querySelector('.rapido-box'))"), 'spento: tasto via, campo di Oggi di nuovo visibile')
    ok(not pagina_err, 'nessun errore di pagina (%s)' % pagina_err[:2])
    b.close()
srv.shutdown()
print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
