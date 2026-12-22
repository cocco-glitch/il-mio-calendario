"""Notte 13→14/12/2026 (utente): prototipo della mascotte assistente, dietro l'interruttore «Mascotte assistente».
API di Anthropic simulata (pg.route): nessuna chiamata vera, nessuna spesa.
- interruttore in Altro › Studio e AI › Claude: acceso → tasto della mascotte in ogni schermata, «Chiedi o aggiungi…» di Oggi nascosto;
- tocco → chat; senza chiave risponde con la guida dell'app (ELENCO) e dice dove mettere la chiave;
- con la chiave: la richiesta porta guida e schermata, la risposta compare, le azioni innocue partono (apri), quelle che
  creano o spendono chiedono «Avvia» (scheda-azione), e «Annulla» non fa nulla;
- un evento con data si crea subito come dal campo di Oggi (annullabile);
- tenuto premuto (contextmenu): scorciatoie, al massimo 6, nessuna pericolosa;
- nel lettore (dialog.visore) il tasto c'è anche dentro il dialog; microfono assente → avviso, niente errori;
- spento: tasto via e campo di Oggi di nuovo visibile; 360 px senza scorrimento laterale; tutorial «mascotte» in ELENCO.
14/12 (utente): forma «Segnalibro» (nastro) con gli stati; il microfono DETTA (continuous, interimResults) e aggiunge al
campo senza inviare (SpeechRecognition finto iniettato con add_init_script); «Detta» (ex «Parla») apre la chat con la dettatura accesa;
chatbot su qualsiasi argomento con la conversazione nel contesto; nel lettore (PDF vero di 6 pagine) la mascotte reagisce
al cambio pagina (stato «legge»), la chat usa la pagina attuale, «Quiz su più pagine…» (menu e chat) apre la scheda
Da p. / A p. / Domande e «Crea quiz» passa a CreaQuiz.daTesto (spia; 18/12 il modulo libero è tolto) il testo delle pagine scelte con i marcatori
«[[libro, p. N]]»; l'azione AI quiz_pagine apre la stessa scheda già compilata."""
import json, os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, wind, attesa

srv, _ = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

viste = []
risposta = {'j': {'risposta': 'Apro la Biblioteca.', 'azioni': [{'tipo': 'apri', 'vista': 'biblioteca'}]}}
def pdf(testi):
    """PDF minimo, una pagina per testo (Helvetica), come in test/u164_lettore_vai.py."""
    n = len(testi); kids = ' '.join('%d 0 R' % (3 + 2 * i) for i in range(n))
    ogg = ['<< /Type /Catalog /Pages 2 0 R >>', '<< /Type /Pages /Kids [%s] /Count %d >>' % (kids, n)]
    for i, t in enumerate(testi):
        flusso = 'BT /F1 12 Tf 40 700 Td (%s) Tj ET' % t
        ogg += ['<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 %d 0 R >> >> /Contents %d 0 R >>' % (3 + 2 * n, 4 + 2 * i),
                '<< /Length %d >>\nstream\n%s\nendstream' % (len(flusso), flusso)]
    ogg.append('<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>')
    d = bytearray(b'%PDF-1.4\n'); off = []
    for i, o in enumerate(ogg, 1): off.append(len(d)); d.extend(('%d 0 obj\n%s\nendobj\n' % (i, o)).encode('latin-1'))
    x = len(d); d.extend(('xref\n0 %d\n0000000000 65535 f \n' % (len(ogg) + 1)).encode())
    for o in off: d.extend(('%010d 00000 n \n' % o).encode())
    d.extend(('trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n' % (len(ogg) + 1, x)).encode())
    return list(d)
TESTI = ['Pagina uno: frontespizio del libro di prova per la mascotte', 'Pagina due: la cellula e la membrana plasmatica',
         'Pagina tre: il nucleo contiene il DNA della cellula', 'Pagina quattro: i mitocondri producono energia',
         'Pagina cinque: la mitosi divide la cellula in due', 'Pagina sei: la meiosi produce i gameti']
# riconoscimento vocale finto: il test lo accende (window.SpeechRecognition = FintoSR) e detta con __sr.onresult(...)
FINTO_SR = """window.FintoSR = class { constructor() { window.__sr = this; } start() { this.avviato = true; } stop() { this.fermato = true; if (this.onend) this.onend(); } };"""
# lungo() scarta i clic entro 500 ms da un tocco prolungato: si aspetta quella finestra prima di toccare una voce
FINESTRA = "() => performance.now() - lungoAppena >= 500"

def anthropic(route):
    r = route.request
    cors = {'access-control-allow-origin': '*', 'access-control-allow-headers': '*', 'content-type': 'application/json'}
    if r.method == 'OPTIONS': route.fulfill(status=204, headers=cors); return
    if risposta.get('errore'): route.fulfill(status=401, headers=cors, body=json.dumps({'type': 'error', 'error': {'type': 'authentication_error', 'message': 'invalid x-api-key'}})); return
    corpo = json.loads(r.post_data or '{}'); viste.append(corpo)
    route.fulfill(status=200, headers=cors, body=json.dumps({'model': corpo['model'], 'stop_reason': 'end_turn',
        'content': [{'type': 'text', 'text': json.dumps(risposta['j'])}], 'usage': {'input_tokens': 2000, 'output_tokens': 120}}))

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, service_workers='block', locale='it-IT')
    ctx.route('https://api.anthropic.com/**', anthropic)
    ctx.add_init_script(FINTO_SR + ' window.__mascotteAuto = true;')   # 15/12: nei test automatici la mascotte parte solo se chiesta
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(ruolo_url('http://127.0.0.1:%d/index.html' % srv.server_address[1], 'owner')); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => { document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove()); Object.keys(IA.tutteChiavi()).forEach(k => IA.impostaChiave(k, '')); localStorage.removeItem('imc-claude-chiave'); }")

    # --- interruttore nel riquadro Claude ---
    pg.evaluate("() => { UI.altroSez = 'studio'; vai('altro'); }")
    pg.wait_for_selector('[aria-label="Mascotte assistente"]', state='attached', timeout=10000)
    # percorso vero: si apre la sezione piegata. All'avvio la vista Altro può ridisegnarsi (moduli caricati dopo)
    # e richiudere la sezione: si riapre e si riprova, con un'attesa su condizione invece di un tempo fisso
    APRI = """() => { const i = document.querySelector('[aria-label="Mascotte assistente"]'); if (!i) return false; for (let d = i.closest('details'); d; d = d.parentElement && d.parentElement.closest('details')) d.open = true; return i.getBoundingClientRect().width > 0; }"""
    sw = pg.get_by_label('Mascotte assistente', exact=True)
    pg.wait_for_function(APRI, timeout=10000)
    pg.wait_for_function("() => typeof Mascotte !== 'undefined' && Mascotte.accesa", timeout=10000)
    ok(sw.is_checked() and pg.evaluate("localStorage.getItem('imc-mascotte')") is None, 'interruttore acceso di predefinito (15/12: mascotte predefinita), nessuna preferenza salvata')
    pg.evaluate("vai('oggi')"); pg.wait_for_function("() => UI.scheda === 'oggi' && !!document.querySelector('main .card')")
    ok(pg.locator('body > .masc-tasto').count() == 0 and pg.evaluate("(e => !!e && getComputedStyle(e).display !== 'none')(document.querySelector('.rapido-box'))"), 'Oggi (Fase 1, 18/12): niente Wind sulla pagina, «Chiedi o aggiungi…» c\'è')
    t = wind(pg)
    bb = t.bounding_box()
    ok(bb and bb['width'] >= 44 and bb['height'] >= 44 and bb['x'] + bb['width'] <= 360, 'tasto della mascotte ≥ 44 px, dentro i 360 px (%s)' % bb)
    ok(pg.evaluate("innerWidth >= document.documentElement.scrollWidth"), 'Oggi a 360 px: nessuno scorrimento laterale')
    try: pg.wait_for_function("() => document.querySelector('dialog.con-wind .masc-tasto img.m-anello')?.naturalWidth > 0", timeout=10000)   # il PNG arriva dopo il disegno: se manca davvero, il controllo dei colori qui sotto resta rosso
    except Exception as e: print('      immagine di Wind non arrivata in 10 s:', str(e)[:80])
    forma = pg.evaluate("""() => { const s = document.querySelector('dialog.con-wind .masc-tasto .masc'), n = s && s.querySelector('path[d^="M43 84"]');
      return { stato: s && s.dataset.s, nastro: !!n, giallo: n && getComputedStyle(n).fill, segno: getComputedStyle(document.documentElement).getPropertyValue('--evid-segno').trim(),
        anello: s.querySelector('img.m-anello').naturalWidth,
        dentro: (() => { const f = s.querySelector('.m-a').getBoundingClientRect(), r = n.getBoundingClientRect(); return f.top + f.height / 2 + f.height * 24 / 58 - r.top; })(), accento: getComputedStyle(document.documentElement).getPropertyValue('--accento').trim(),
        visibili: [...s.querySelectorAll('[data-v]')].filter(x => getComputedStyle(x).display !== 'none').length }; }""")
    ok(forma['nastro'] and forma['stato'] == 'neutra', 'forma «Segnalibro»: nastro da libro sotto l\'anello, stato neutra (%s)' % forma)
    ok(forma['dentro'] < 0, 'faccia vuota (22/12): il nastro comincia sotto il bordo interno dell’anello, non dentro la faccia (%.1f px)' % forma['dentro'])
    ok(forma['visibili'] == 2, 'stato neutra: solo i due occhi a mezzaluna, le altre parti nascoste (%d)' % forma['visibili'])
    ok(forma['giallo'] and forma['giallo'] != 'none' and forma['anello'] > 0, 'colori dai token: nastro %s (--evid-segno %s), anello dal PNG %s (--accento %s)' % (forma['giallo'], forma['segno'], forma['anello'], forma['accento']))

    # --- tenuto premuto: scorciatoie ---
    t.dispatch_event('contextmenu'); pg.wait_for_selector('.lungo-menu button')
    voci = pg.evaluate("[...document.querySelectorAll('.menu-lungo button, [role=menu] button, .lungo-menu button')].map(b => b.textContent.trim()).filter(Boolean)")
    ok(2 <= len(voci) <= 6 and any('Detta' in v for v in voci), 'tenuto premuto: scorciatoie (≤ 6) con «Detta» (%s)' % voci)
    # «Detta»: apre la chat con la dettatura già accesa (riconoscimento finto)
    pg.evaluate("() => { window.SpeechRecognition = FintoSR; }"); pg.wait_for_function(FINESTRA)
    pg.locator('.lungo-menu button', has_text='Detta').click(); pg.wait_for_selector('.masc-chat', timeout=5000)
    pg.wait_for_function("() => window.__sr && __sr.avviato && document.querySelector('[aria-label=\"Detta il messaggio\"]').getAttribute('aria-pressed') === 'true'", timeout=5000)
    ok(pg.evaluate("__sr.continuous === true && __sr.interimResults === true && __sr.lang === 'it-IT'"), '«Detta»: chat aperta con la dettatura accesa (continua, risultati provvisori, italiano)')
    pg.get_by_label('Detta il messaggio').click(); pg.wait_for_function("() => document.querySelector('[aria-label=\"Detta il messaggio\"]').getAttribute('aria-pressed') === 'false'")
    pg.evaluate("delete window.SpeechRecognition; delete window.__sr")
    pg.keyboard.press('Escape')
    pg.evaluate("document.querySelectorAll('.foglio-sfondo, dialog[open]').forEach(d => d.close ? d.close() : d.remove())")
    # lungo() scarta i clic che arrivano entro 500 ms da un tocco prolungato: si aspetta quella finestra
    pg.wait_for_function("() => !document.querySelector('.lungo-sfondo') && performance.now() - lungoAppena >= 500")

    # --- senza chiave: guida locale ---
    wind(pg).click(); pg.wait_for_selector('.masc-chat', timeout=5000)
    pg.get_by_label('Messaggio per la mascotte').fill('come aggiungo una chiave?'); pg.keyboard.press('Enter'); pg.wait_for_function("() => document.querySelectorAll('.masc-msg.lei').length >= 1")
    ultimo = pg.evaluate("[...document.querySelectorAll('.masc-msg.lei')].pop().textContent")
    ok('chiave' in ultimo.lower() and 'Claude' in ultimo, 'senza chiave: risposta dalla guida e dove mettere la chiave (%s)' % ultimo[:80])
    ok(not viste, 'senza chiave nessuna chiamata all\'API')
    # 16/12 notte (regola «mascotte aggiornata»): senza chiave, «cosa c'è di nuovo?» → le NOVITÀ di 07-aiuti.ts, la più nuova in testa
    n0 = pg.evaluate("document.querySelectorAll('.masc-msg.lei').length")
    pg.get_by_label('Messaggio per la mascotte').fill('cosa c\'è di nuovo?'); pg.keyboard.press('Enter'); pg.wait_for_function("n => document.querySelectorAll('.masc-msg.lei').length > n", arg=n0)
    nov = pg.evaluate("[...document.querySelectorAll('.masc-msg.lei')].pop().textContent")
    # 18/12: si controlla la riga più nuova di NOVITA e il suo posto, non una riga fissa (con 12 righe mostrate, una riga vecchia esce)
    n1, n2 = pg.evaluate("[Aiuti.NOVITA[0][1].slice(0, 40), Aiuti.NOVITA[1][1].slice(0, 40)]")
    ok('novità' in nov.lower() and 0 <= nov.find(n1) < nov.find(n2), 'senza chiave: «cosa c\'è di nuovo?» elenca le novità, la più nuova in testa (%s)' % nov[:90])
    # microfono: in Chromium di prova il riconoscimento non c'è → avviso
    # browser senza riconoscimento vocale (lo si toglie anche se Chromium lo avesse): avviso chiaro, niente errori
    pg.evaluate("() => { window.SpeechRecognition = undefined; window.webkitSpeechRecognition = undefined; }")
    # 15/12: senza riconoscimento il microfono non compare (resta la dettatura della tastiera), niente avviso
    pg.keyboard.press('Escape'); pg.wait_for_selector('.masc-chat', state='detached', timeout=5000)
    wind(pg).click(); pg.wait_for_selector('.masc-chat', timeout=5000)
    ok(pg.locator('[aria-label="Detta il messaggio"]').count() == 0, 'dettatura assente: niente microfono, si scrive o si usa la tastiera')
    # dettatura: il testo si AGGIUNGE al campo, non invia da solo; ritoccare il microfono la ferma
    pg.evaluate("() => { window.SpeechRecognition = FintoSR; }")
    pg.keyboard.press('Escape'); pg.wait_for_selector('.masc-chat', state='detached', timeout=5000)
    wind(pg).click(); pg.wait_for_selector('.masc-chat', timeout=5000)
    n_io = pg.evaluate("document.querySelectorAll('.masc-msg.io').length")
    pg.get_by_label('Messaggio per la mascotte').fill('Ciao')
    mic = pg.get_by_label('Detta il messaggio'); mic.click(); pg.wait_for_function("() => window.__sr && __sr.avviato")
    ok(mic.get_attribute('aria-pressed') == 'true' and pg.locator('.masc[data-s=ascolto]').count() >= 1, 'dettatura accesa: microfono premuto (aria-pressed) e mascotte «in ascolto»')
    pg.evaluate("__sr.onresult({ results: [{ 0: { transcript: 'come' }, isFinal: true }, { 0: { transcript: ' stai' }, isFinal: false }] })")
    v = pg.get_by_label('Messaggio per la mascotte').input_value()
    ok(v == 'Ciao come stai', 'il dettato si aggiunge a ciò che c\'era nel campo (%r)' % v)
    mic.click(); pg.wait_for_function("() => __sr.fermato && document.querySelector('[aria-label=\"Detta il messaggio\"]').getAttribute('aria-pressed') === 'false'")
    ok(pg.evaluate("document.querySelectorAll('.masc-msg.io').length") == n_io and pg.get_by_label('Messaggio per la mascotte').input_value() == 'Ciao come stai' and not viste,
       'ritoccato il microfono la dettatura si ferma e NON invia: il messaggio resta nel campo, nessuna chiamata')
    pg.evaluate("__sr.onerror({ error: 'not-allowed' }); delete window.SpeechRecognition")
    ok('negato' in pg.evaluate("document.getElementById('avvisi').textContent").lower(), 'permesso del microfono negato: avviso chiaro')
    pg.get_by_label('Messaggio per la mascotte').fill('')
    # evento con data: come il campo di Oggi, subito e annullabile
    n0 = pg.evaluate("Stato.tutti('evento').length")
    pg.get_by_label('Messaggio per la mascotte').fill('dentista domani alle 15'); pg.keyboard.press('Enter'); pg.wait_for_function("n => Stato.tutti('evento').length > n", arg=n0, timeout=5000)
    ok(pg.evaluate("Stato.tutti('evento').length") == n0 + 1 and not viste, 'evento con data: creato subito, in locale (%d → %d)' % (n0, pg.evaluate("Stato.tutti('evento').length")))

    # --- con la chiave Claude (simulata) ---
    pg.evaluate("localStorage.setItem('imc-claude-chiave', 'sk-ant-prova')")
    pg.get_by_label('Messaggio per la mascotte').fill('dove sono i miei libri?'); pg.keyboard.press('Enter')
    pg.wait_for_function("() => UI.scheda === 'biblioteca'", timeout=15000)
    c = viste[-1]
    ok('Sei Wind' in c.get('system', '') and 'Bussola' not in c.get('system', ''), 'la mascotte si chiama Wind (system)')
    ok('GUIDA DELL\'APP' in c.get('system', '') and 'Tieni premuto' in c.get('system', '') and 'Schermata' not in c.get('system', ''), 'system = istruzioni + guida dell\'app (ELENCO), uguale a ogni messaggio (cache dei prompt)')
    sc = c.get('system', ''); car = pg.evaluate("() => carattereWind()")
    ok(car in sc and 'punto in cui ci si confonde' in car and sc.index(car) > sc.index('GUIDA DELL\'APP'), 'system: dopo la guida il carattere di Wind (predefinito Amichevole, voce 3 del 20/12)')
    ok(c['messages'][-1]['content'].startswith('Oggi è') and 'Schermata: oggi' in c['messages'][-1]['content'] and c['messages'][-1]['content'].endswith('RICHIESTA: dove sono i miei libri?'), 'schermata e richiesta nell\'ultimo messaggio')
    ok(c.get('cache_control') == {'type': 'ephemeral'}, 'cache dei prompt accesa (cache_control)')
    ok('Apro la Biblioteca.' in pg.evaluate("[...document.querySelectorAll('.masc-msg.lei')].map(x => x.textContent).join(' | ')"), 'risposta mostrata nella chat')
    ok(pg.evaluate("UI.scheda") == 'biblioteca' and pg.locator('.masc-azione').count() == 0, 'azione innocua «apri biblioteca» eseguita senza conferma (scheda %s, richieste di conferma %d)' % (pg.evaluate("UI.scheda"), pg.locator('.masc-azione').count()))
    # azione che crea dati → scheda «Avvia / Annulla»
    np0 = pg.evaluate("Stato.tutti('task').length")
    risposta['j'] = {'risposta': 'Posso farlo.', 'azioni': [{'tipo': 'promemoria', 'titolo': 'Ripassa la mitosi'}]}
    pg.get_by_label('Messaggio per la mascotte').fill('mi aiuti a organizzare il ripasso?'); pg.keyboard.press('Enter')
    pg.wait_for_selector('.masc-azione', timeout=15000)
    sch = pg.locator('.masc-azione').last
    ok('Ripassa la mitosi' in sch.inner_text() and sch.get_by_role('button', name='Avvia').count() == 1, 'azione che crea dati: chiede conferma con «Avvia» (%s)' % sch.inner_text()[:80])
    sch.get_by_role('button', name='Annulla').click(); pg.wait_for_function("() => /Annullato/.test([...document.querySelectorAll('.masc-azione')][0].textContent)")
    ok('Annullato' in sch.inner_text() and sch.get_by_role('button', name='Avvia').count() == 0 and pg.evaluate("Stato.tutti('task').length") == np0, '«Annulla»: niente parte')
    risposta['j'] = {'risposta': 'Ecco.', 'azioni': [{'tipo': 'quiz_pagina', 'n': 5}]}
    pg.get_by_label('Messaggio per la mascotte').fill('quiz su questa pagina'); pg.keyboard.press('Enter')
    pg.wait_for_function("() => /Apri prima/.test([...document.querySelectorAll('.masc-msg.lei')].pop().textContent)", timeout=15000)
    ok('Apri prima un libro' in pg.evaluate("[...document.querySelectorAll('.masc-msg.lei')].pop().textContent"), 'quiz sulla pagina senza PDF aperto: dice di aprire un libro nel lettore')
    # chatbot generale: risponde su qualsiasi argomento e ricorda la conversazione (system stabile, turni precedenti nei messaggi)
    risposta['j'] = {'risposta': 'La mitosi divide una cellula in due cellule figlie identiche.', 'azioni': []}
    n0 = len(viste)
    pg.get_by_label('Messaggio per la mascotte').fill('cos\'è la mitosi?'); pg.keyboard.press('Enter')
    pg.wait_for_function("() => /cellule figlie/.test([...document.querySelectorAll('.masc-msg.lei')].pop().textContent)", timeout=15000)
    c2 = viste[-1]; ruoli = [m['role'] for m in c2['messages']]
    ok(len(viste) == n0 + 1 and 'medicina' in c2.get('system', '') and c2.get('system') == c.get('system'), 'domanda generale: risposta con la chiave, system uguale a prima (cache) e aperto a ogni argomento')
    ok(len(ruoli) >= 3 and ruoli[0] == 'user' and all(ruoli[i] != ruoli[i + 1] for i in range(len(ruoli) - 1)) and 'Apro la Biblioteca.' in json.dumps(c2['messages'], ensure_ascii=False),
       'la conversazione resta nel contesto: turni precedenti alternati, si comincia da una domanda (%s)' % ruoli)
    # errore di rete/chiave: detto a parole e stato «errore»
    pg.evaluate("localStorage.setItem('imc-claude-chiave', 'sk-ant-rotta')")
    risposta['errore'] = True
    pg.get_by_label('Messaggio per la mascotte').fill('e la meiosi?'); pg.keyboard.press('Enter')
    pg.wait_for_function("() => /^Errore/.test([...document.querySelectorAll('.masc-msg.lei')].pop().textContent)", timeout=15000)
    ok(pg.locator('.masc[data-s=errore]').count() >= 1 and 'chiave' in pg.evaluate("[...document.querySelectorAll('.masc-msg.lei')].pop().textContent").lower(), 'chiave rifiutata: «Errore: …» a parole e mascotte nello stato errore')
    risposta['errore'] = False; pg.evaluate("localStorage.setItem('imc-claude-chiave', 'sk-ant-prova')")
    pg.keyboard.press('Escape')

    # --- dentro il lettore (dialog modale), con un PDF vero di 6 pagine ---
    pg.evaluate("""async b => { document.querySelectorAll('dialog[open]').forEach(d => d.close()); await caricaFontiStudio(); await PdfCache.conserva('locale-masc', new Uint8Array(b), 'v1');
      Stato.salva({ id: 'masc', type: 'libro', updatedAt: 0, nome: 'Biologia mascotte', materia: 'Biologia', fonte: 'mano', pdf: [{ nome: 'Biologia mascotte.pdf', id: 'locale-masc', versione: 'v1', pagine: 6 }] }, true);
      await caricaChunk('lettore.js', () => typeof Lettore !== 'undefined'); const l = Stato.prendi('masc'); Lettore.apri(l, l.pdf[0], 1); }""", pdf(TESTI))
    pg.wait_for_function("() => /^1 \\/ 6/.test((document.querySelector('.pdf-num') || {}).textContent || '')", timeout=30000)
    pg.wait_for_selector('dialog.visore[open] .masc-tasto', timeout=5000)
    ok(pg.locator('dialog.visore[open] .masc-tasto').count() == 1, 'lettore aperto: la mascotte c\'è anche lì')
    # cambio pagina: la mascotte «legge con te» (stato legge, poi torna neutra)
    pg.locator('button[aria-label="Pagina successiva"]').click()
    ok(attesa(lambda: pg.wait_for_function("() => !!document.querySelector('dialog.visore .masc[data-s=legge]')", timeout=3000)), 'cambio pagina nel lettore: la mascotte guarda in basso (stato «legge»)')
    pg.wait_for_function("() => !!document.querySelector('dialog.visore .masc[data-s=neutra]')", timeout=5000)
    ok(pg.evaluate("Lettore.ora().pagina()") == 2, 'dopo la reazione torna neutra; il lettore è a pagina 2')
    # tenuto premuto nel lettore: ≤ 6 voci, c'è «Quiz su più pagine…»
    pg.evaluate("() => { window.SpeechRecognition = FintoSR; }")   # con una dettatura disponibile c'è anche «Detta»
    tv = pg.locator('dialog.visore .masc-tasto'); tv.dispatch_event('contextmenu'); pg.wait_for_selector('.lungo-menu button')
    voci = pg.evaluate("[...document.querySelectorAll('.lungo-menu button')].map(b => b.textContent.trim()).filter(Boolean)")
    ok(len(voci) <= 6 and any('Quiz su più pagine' in v for v in voci) and any('Detta' in v for v in voci), 'lettore, tenuto premuto: ≤ 6 scorciatoie con «Quiz su più pagine…» e «Detta» (%s)' % voci)
    pg.evaluate("() => { window.__cq = []; CreaQuiz.daTesto = o => { window.__cq.push(o); }; }")   # spia: niente modulo vero, niente AI
    pg.wait_for_function(FINESTRA); pg.locator('.lungo-menu button', has_text='Quiz su più pagine').click()
    pg.wait_for_selector('.masc-chat .masc-num', timeout=5000)
    val = pg.evaluate("[...document.querySelectorAll('.masc-num input')].map(i => i.value)")
    etich = pg.evaluate("[...document.querySelectorAll('.masc-num label')].map(l => l.textContent.trim())")
    ok(val == ['2', '6', '10'] and etich == ['Da p.', 'A p.', 'Domande'], 'scheda «Quiz su più pagine»: Da p. = pagina attuale, A p. = +4 (fino alla fine del PDF), Domande 10 (%s %s)' % (etich, val))
    ok(pg.locator('.masc-chat ~ * , .modulo > button.btn-testo', has_text='Quiz su più pagine').count() >= 1, 'nella chat del lettore c\'è anche il pulsante «Quiz su più pagine…»')
    ok(pg.evaluate("innerWidth >= document.documentElement.scrollWidth") and pg.evaluate("(() => { const b = [...document.querySelectorAll('.masc-azione .bottoni button')]; return b.length === 2 && b[0].getBoundingClientRect().top === b[1].getBoundingClientRect().top && b.every(x => x.getBoundingClientRect().height >= 44); })()"),
       'scheda a 360 px: niente scorrimento laterale, «Crea quiz» e «Annulla» su una riga, ≥ 44 px')
    campi = pg.locator('.masc-num input'); campi.nth(1).fill('4'); campi.nth(2).fill('7')
    pg.locator('.masc-azione', has_text='Quiz sulle pagine').get_by_role('button', name='Crea quiz').click()
    pg.wait_for_function("() => window.__cq.length === 1", timeout=10000)
    q = pg.evaluate("window.__cq[0]")
    t = q.get('testoIncollato', '')
    ok(q.get('argomento') == 'Biologia mascotte, pp. 2–4' and q.get('nMcq') == 7 and q.get('nFill') == 0, 'Crea quiz → CreaQuiz.daTesto con argomento «libro, pp. 2–4» e 7 domande (%s)' % {k: q.get(k) for k in ('argomento', 'nMcq', 'nFill')})
    ok('[[Biologia mascotte, p. 2]]' in t and '[[Biologia mascotte, p. 4]]' in t and 'membrana plasmatica' in t and 'mitocondri' in t and 'p. 5]]' not in t and 'mitosi' not in t and 'p. 1]]' not in t,
       'il testo è solo quello delle pagine 2–4, con i marcatori «[[libro, p. N]]» (%r)' % t[:120])
    # A p. oltre la fine del PDF: si ferma all'ultima pagina
    pg.locator('.modulo > button.btn-testo', has_text='Quiz su più pagine').click(); pg.wait_for_function("() => document.querySelectorAll('.masc-azione .bottoni').length >= 1")
    campi = pg.locator('.masc-azione').last.locator('.masc-num input'); campi.nth(0).fill('5'); campi.nth(1).fill('99')
    pg.locator('.masc-azione').last.get_by_role('button', name='Crea quiz').click(); pg.wait_for_function("() => window.__cq.length === 2", timeout=10000)
    ok(pg.evaluate("window.__cq[1].argomento") == 'Biologia mascotte, pp. 5–6', 'A p. oltre il PDF: si ferma all\'ultima pagina (%s)' % pg.evaluate("window.__cq[1].argomento"))
    # azione AI quiz_pagine: apre la stessa scheda già compilata; il contesto è la pagina attuale
    risposta['j'] = {'risposta': 'Preparo la scheda: controlla e tocca «Crea quiz».', 'azioni': [{'tipo': 'quiz_pagine', 'da': 3, 'a': 5, 'n': 12}]}
    na = pg.evaluate("document.querySelectorAll('.masc-azione').length")
    pg.get_by_label('Messaggio per la mascotte').fill('fammi un quiz dalle pagine 3 a 5'); pg.keyboard.press('Enter')
    pg.wait_for_function("n => document.querySelectorAll('.masc-azione').length > n", arg=na, timeout=15000)
    val = pg.evaluate("[...[...document.querySelectorAll('.masc-azione')].pop().querySelectorAll('.masc-num input')].map(i => i.value)")
    ok(val == ['3', '5', '12'] and pg.evaluate("window.__cq.length") == 2, 'azione AI quiz_pagine: scheda già compilata (3, 5, 12), parte solo con «Crea quiz» (%s)' % val)
    um = viste[-1]['messages'][-1]['content']
    ok('PAGINA APERTA (Biologia mascotte, p. 2)' in um and 'membrana plasmatica' in um, 'la chat usa la pagina aperta nel lettore (p. 2)')
    pg.keyboard.press('Escape'); pg.wait_for_function("() => !document.querySelector('.masc-chat')")
    pg.locator('button[aria-label="Pagina successiva"]').click(); pg.wait_for_function("() => Lettore.ora().pagina() === 3")
    risposta['j'] = {'risposta': 'Il nucleo.', 'azioni': []}
    pg.locator('dialog.visore .masc-tasto').click(); pg.wait_for_selector('.masc-chat')
    ok('Leggo con te: Biologia mascotte, p. 3' in pg.locator('.masc-testa').inner_text(), 'riaperta la chat dice la pagina nuova (%s)' % pg.locator('.masc-testa').inner_text())
    pg.get_by_label('Messaggio per la mascotte').fill('cosa dice questa pagina?'); pg.keyboard.press('Enter')
    pg.wait_for_function("() => /nucleo/.test([...document.querySelectorAll('.masc-msg.lei')].pop().textContent)", timeout=15000)
    ok('PAGINA APERTA (Biologia mascotte, p. 3)' in viste[-1]['messages'][-1]['content'], 'dopo il cambio pagina il contesto della chat è la pagina 3')
    pg.keyboard.press('Escape')
    pg.evaluate("document.querySelectorAll('dialog[open]').forEach(d => d.close())")

    ok(pg.evaluate("Aiuti.ELENCO.some(a => a.id === 'mascotte' && /Tieni premuto/.test(a.testo) && /detti/.test(a.testo) && /più pagine/.test(a.testo))"), 'tutorial «mascotte» in ELENCO: tieni premuto, dettatura, quiz su più pagine')

    # --- spento ---
    pg.evaluate("Mascotte.imposta(false); vai('oggi')"); pg.wait_for_function("() => !document.querySelector('.masc-tasto') && !!document.querySelector('.rapido-box')")
    ok(pg.locator('.masc-tasto').count() == 0 and pg.evaluate("(e => !!e && getComputedStyle(e).display !== 'none')(document.querySelector('.rapido-box'))"), 'spento: tasto via, campo di Oggi di nuovo visibile')
    ok(not pagina_err, 'nessun errore di pagina (%s)' % pagina_err[:2])
    b.close()
srv.shutdown()
print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
