"""N59 (26/12/2026, sì dell'utente: «mi piace molto», «perfetto»): Wind come pagina (07-rami9wind.ts), dietro l'interruttore. Risposte di Wind finte, dati finti. Tabella: docs/scouting/un-solo-cervello/22-wind.md
- W1 spento: niente pagina e niente pezzo nuovo; W2 cima: campo, rami, quattro radici, sole parole senza rettangolo scuro; W3 l'esempio si scrive nel campo e non si crea niente da solo;
- W4 domanda, risposta, azione da confermare; si salva da sola; dalla mappa la domanda dopo comincia una chat nuova; W5 «Riprendi» dopo il riavvio: a Wind vanno i messaggi di prima, entro 6.000 caratteri, e la domanda intera;
- W6 ciò che scrivi e la risposta in arrivo restano ai ridisegni; una risposta lenta va nella sua chat; W7 il foglio di Wind sopra un'altra schermata scrive nella stessa chat;
- W8 elenco: cerca, cancella una e tutte con conferma; W9 carattere, novità, guida, aspetto; W10 senza chiave; dentro Claude tre rami e niente chat; memoria piena: lo dice una volta e continua;
- W11 schermo largo: campo a sinistra con l'elenco a destra, poi in fondo alla conversazione; «Nuova chat» lo riporta; girando lo schermo non si perde niente; W12 esce l'account: la chat sparisce dallo schermo; W13 misure; W14 chat lunga: si segue il fondo solo se ci si è già, il primo messaggio si raggiunge."""
import time
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, chiudi_rete, attesa, dito
from comune_rami import Raccolta, con_lato, di_lato
srv, BASE = servi(); err = []
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else ' -> %s' % (d,)))
    if not c: err.append(m)
FINTA = """() => { Object.defineProperty(IA, 'unaChiave', { get: () => !window.__senza, configurable: true }); window.__inv = [];
  IA.chiedi = async m => { __inv.push(m.slice(1)); if (window.__attendi) await new Promise(r => { window.__via = r; }); const u = JSON.stringify(m[m.length - 1].content).split('RICHIESTA')[1] || '';
    return { j: /quiz/i.test(u) ? { risposta: 'Posso prepararlo.', azioni: [{ tipo: 'quiz', argomento: 'Ciclo di Krebs' }] } : { risposta: 'Risposta a ' + u.slice(2, 40).replace(/["\\\\]/g, '') }, modello: 'finto', prov: 'claude' }; }; }"""
MALE = con_lato("""() => { const o = [], v = e => { const b = e.getBoundingClientRect(); return b.width && b.height ? b : null; }, m = document.querySelector('main');
  for (const e of document.querySelectorAll('.rm-w :is(button, summary, label), .testata button')) { const b = v(e); if (b && (b.width < 43.5 || b.height < 43.5)) o.push('piccolo ' + (e.innerText || e.ariaLabel || '').slice(0, 24) + ' ' + Math.round(b.width) + 'x' + Math.round(b.height)); }
  for (const e of document.querySelectorAll('.rm-w *, .testata *')) { const b = v(e); if (b && (b.right > innerWidth + 1 || b.left < -1)) o.push('fuori ' + e.className + ' ' + e.textContent.slice(0, 20)); }
  for (const e of document.querySelectorAll('.rm-w :is(b, small, h2, .masc-msg)')) if (e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).display !== 'inline') o.push('tagliato ' + e.textContent.slice(0, 24));
  const c = document.querySelector('.rm-ch .rm-cam')?.getBoundingClientRect(), t = document.querySelector('.tabbar').getBoundingClientRect(); if (c && innerWidth < 900 && (c.bottom > t.top || t.top - c.bottom > 100)) o.push('campo lontano o coperto dalla barra ' + Math.round(t.top - c.bottom));
  return o; }""")
with sync_playwright() as p:
    b = p.chromium.launch()
    def contesto(w=360, hh=780, acceso=True):
        c = b.new_context(bypass_csp=True, viewport={'width': w, 'height': hh}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce'); chiudi_rete(c, forza=True)
        if acceso: c.add_init_script("localStorage.setItem('imc-rami', '1')")
        return c
    def apri(c, wind=True):
        g = c.new_page(); g.set_default_timeout(9000); g.chiesti = []; g.on('request', lambda r: g.chiesti.append(r.url.split('/')[-1].split('?')[0])); g.on('pageerror', lambda e: ok(False, 'nessun errore di pagina', str(e)))
        g.goto(ruolo_url(BASE + 'index.html', 'ospite')); g.wait_for_selector('.tabbar'); g.evaluate(FINTA)
        if wind: g.wait_for_selector('.rm-wind'); g.click('.rm-wind'); g.wait_for_selector('.rm-w .rm-radici')
        return g
    campo = '.rm-cam input'
    def chiedi(g, t, n=None): g.fill(campo, t); g.keyboard.press('Enter'); g.wait_for_function("t => [...document.querySelectorAll('.rm-w .masc-msg.lei')].pop()?.textContent.includes(t)", arg=n or 'Risposta a ' + t[:12])
    msg = lambda g: g.locator('.rm-w .masc-msg').all_inner_texts()
    su = lambda g: (g.click('.testata .indietro'), g.wait_for_selector('.rm-radici'))
    rad = lambda g, t: g.locator('.rm-radici button', has_text=t).click()
    def salvate(g): return g.evaluate("async () => { let p = ''; for (let i = 0; i < 40; i++) { const l = (await ChatWind.elenco()).map(c => c.m.length + ' ' + c.t), k = l.join(); if (k === p && k) return l; p = k; await new Promise(r => setTimeout(r, 60)); } return []; }")
    c = contesto(acceso=False); g = apri(c, False); ok(not g.locator('.rm-wind').count() and 'wind-rami.js' not in g.chiesti and g.evaluate("() => typeof RamiWind") == 'undefined', 'W1 spento: nessuna voce Wind e il pezzo non si chiede', [x for x in g.chiesti if 'wind' in x]); c.close()
    c = contesto(); g = apri(c); k = g.locator('.rm-w .rm-k').all_inner_texts(); r = g.locator('.rm-radici button').all_inner_texts()
    ok(k == ['Studia ora', 'Aggiungi', 'Guida'] and [x.strip() for x in r] == ['Chat', 'Carattere', 'Aspetto', 'Novità'] and g.evaluate('() => UI.scheda') == 'wind' and g.locator('.tabbar [aria-current]').all_inner_texts() == ['Wind'], 'W2 la mappa: tre rami, «Riprendi» solo se c’è una chat, quattro radici', [k, r])
    ok(g.locator('.rm-w .rm-tronco').count() == 0 and g.evaluate("() => { const a = getComputedStyle(document.querySelector('.rm-wt h2')).color, e = document.createElement('i'); e.style.color = 'var(--tenue)'; document.body.append(e); const t = getComputedStyle(e).color; e.remove(); return a === t; }") and g.locator('.rm-wt .m-anello').count() == 1, 'W2 sole parole, nel grigio delle scritte secondarie; Wind a colori')
    g.locator('.rm-apri', has_text='Aggiungi').click(); a = [g.input_value(campo), g.inner_text('.masc-anteprima'), g.evaluate("() => [document.activeElement === document.querySelector('.rm-cam input'), getSelection().toString().length, Stato.tutti('evento').length]")]; ok(a[0] == 'Dentista martedì alle 16' and 'Evento' in a[1] and a[2][0] and a[2][2] == 0, 'W3 «Aggiungi» scrive l’esempio, dice che cosa creerebbe e non crea niente', a)
    g.keyboard.press('Enter'); g.wait_for_selector('.masc-msg.lei .bottoni'); ok(g.evaluate("() => Stato.tutti('evento').length") == 1 and [x.strip() for x in g.locator('.masc-msg.lei button').all_inner_texts()] == ['Annulla', 'Modifica'], 'W3 con Invio l’evento c’è, con Annulla e Modifica'); g.locator('.masc-msg.lei button', has_text='Annulla').click(); ok(g.evaluate("() => Stato.tutti('evento').filter(e => !e.deleted).length") == 0, 'W3 «Annulla» lo toglie')
    # W4
    chiedi(g, 'Che cos’è il ciclo di Krebs?'); chiedi(g, 'Fammi un quiz su questo', 'Posso prepararlo'); ok(g.locator('.masc-azione .btn', has_text='Avvia').count() == 1 and g.evaluate("() => !document.querySelector('dialog[open]')"), 'W4 il quiz aspetta il tuo sì'); s = salvate(g); ok(s == ['4 Che cos’è il ciclo di Krebs?'], 'W4 la chat si salva da sola', s)
    su(g); ok(g.locator('.rm-w .rm-k').all_inner_texts()[-1] == 'Riprendi', 'W4 in cima compare «Riprendi»'); chiedi(g, 'Seconda domanda'); ok(len(msg(g)) == 2, 'W4 dalla mappa comincia una chat nuova', msg(g)); s = salvate(g); ok(sorted(s) == ['2 Seconda domanda', '4 Che cos’è il ciclo di Krebs?'], 'W4 e quella di prima resta', s)
    # W5
    g.close(); g = apri(c); g.wait_for_selector('.rm-apri:has-text("Riprendi")'); g.locator('.rm-apri', has_text='Riprendi').click(); g.wait_for_selector('.masc-msg'); ok(msg(g)[0] == 'Seconda domanda' and len(msg(g)) == 2, 'W5 dopo il riavvio «Riprendi» riapre l’ultima', msg(g))
    lunga = 'Terza ' + 'x' * 5000; chiedi(g, lunga, 'Risposta a Terza'); m = g.evaluate("() => __inv.pop().map(x => typeof x.content === 'string' ? x.content : '')"); ok(len(m) == 3 and m[0] == 'Seconda domanda' and lunga in m[-1], 'W5 a Wind vanno i messaggi di prima e la domanda intera', [len(x) for x in m])
    for i in range(4): chiedi(g, 'Giro %d ' % i + 'y' * 1500, 'Risposta a Giro %d' % i)
    m = g.evaluate("() => __inv.pop().map(x => x.content)"); n = sum(len(x) for x in m[:-1]); ok(n <= 6000 and len(m) <= 13, 'W5 della conversazione passano al più 6.000 caratteri (%d, %d messaggi)' % (n, len(m) - 1), n); s = salvate(g); ok(len(s) == 2 and '12 Seconda domanda' in s, 'W5 continua nella stessa chat salvata', s)
    # W6
    g.fill(campo, 'a metà'); g.evaluate('() => disegna()'); ok(g.input_value(campo) == 'a metà' and len(msg(g)) == 12, 'W6 un ridisegno non tocca né il campo né la conversazione'); g.evaluate("() => { window.__attendi = true; }"); g.fill(campo, 'Lenta'); g.keyboard.press('Enter'); g.wait_for_function('() => !!window.__via'); g.click('.rm-nuo'); g.wait_for_selector('.rm-radici'); g.evaluate("() => { window.__attendi = false; const v = __via; __via = null; v(); }")
    chiedi(g, 'Altra cosa'); a = msg(g); s = salvate(g); ok(a == ['Altra cosa', 'Risposta a Altra cosa'] and sorted(s) == ['14 Seconda domanda', '2 Altra cosa', '4 Che cos’è il ciclo di Krebs?'], 'W6 la risposta lenta finisce nella sua chat, non in quella nuova', [a, s])
    # W7
    g.locator('.tabbar button', has_text='Home').click(); g.wait_for_function("() => UI.scheda === 'oggi'"); g.evaluate("() => Rami.wind('Le cellule')()"); g.wait_for_selector('.masc-corpo'); f = g.input_value('.masc-corpo input'); g.fill('.masc-corpo input', 'Dal foglio'); g.keyboard.press('Enter'); g.wait_for_function("() => /Risposta a Dal foglio/.test(document.querySelector('.masc-corpo').innerText)"); g.keyboard.press('Escape'); g.wait_for_selector('.masc-corpo', state='detached')
    ok(f == 'Su «Le cellule»: ' and g.evaluate('() => UI.scheda') == 'oggi', 'W7 «Chiedi a Wind» da un argomento: il foglio, e poi si è ancora lì', f); g.click('.rm-wind'); g.wait_for_selector('.rm-radici'); s = salvate(g); g.locator('.rm-apri', has_text='Riprendi').click(); g.wait_for_selector('.masc-msg'); ok(msg(g) == ['Altra cosa', 'Risposta a Altra cosa', 'Dal foglio', 'Risposta a Dal foglio'] and '4 Altra cosa' in s, 'W7 e nella pagina c’è anche ciò che hai scritto nel foglio', [msg(g), s])
    # W14
    DISEGNA = "() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r())))"
    for w, hh in ((360, 780), (820, 1180)):
        c2 = contesto(w, hh); g2 = apri(c2)
        for i in range(12): chiedi(g2, 'Riga %d' % i, 'Risposta a Riga %d' % i)
        g2.evaluate("() => { IA.chiedi = async (m, l, o) => { let t = ''; for (let i = 0; i < 400 && !window.__basta; i++) { t += 'Parola numero ' + i + ' della risposta. '; o.onText({ text: '{\"risposta\":\"' + t }); await new Promise(r => setTimeout(r, 25)); } return { j: { risposta: t + 'Fine.' }, modello: 'finto', prov: 'claude' }; }; }")
        L = "document.querySelector('.rm-w .masc-chat')"; ALTA = "h => %s.lastElementChild.getBoundingClientRect().height > h" % L; FONDO = "() => { const l = %s; return l.scrollHeight - l.clientHeight - l.scrollTop <= 40 && l.scrollHeight > l.clientHeight; }" % L; pos = lambda: g2.evaluate("() => Math.round(%s.scrollTop)" % L)
        g2.fill(campo, 'Con calma'); g2.keyboard.press('Enter'); g2.wait_for_function(ALTA, arg=150); a = attesa(g2.wait_for_function, FONDO, timeout=3000)
        y = g2.evaluate("() => { const l = %s; l.scrollTop -= 250; return Math.round(l.scrollTop); }" % L); g2.evaluate(DISEGNA); n = g2.evaluate("() => %s.lastElementChild.getBoundingClientRect().height" % L); g2.wait_for_function(ALTA, arg=n + 60); y1 = pos()
        g2.evaluate("() => { window.__basta = true; }"); g2.wait_for_function("() => %s.lastElementChild.textContent.endsWith('Fine.')" % L); salvate(g2); g2.evaluate('() => disegna()'); g2.evaluate(DISEGNA); y2 = pos()
        ok(a and abs(y1 - y) <= 2 and abs(y2 - y) <= 2, 'W14 a %d px si segue il fondo; chi legge più in alto resta dov’è, anche quando la risposta finisce e la pagina si ridisegna' % w, [a, y, y1, y2])
        # difetto trovato da C (26/12): tornati in fondo mentre arriva un pezzo alto più di 40 px, si deve continuare a seguire
        r = g2.evaluate("""async () => { const l = %s, due = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))), m = Mascotte.messaggio('lei', 'Inizio. '), o = []; await due();
          const cresce = async () => { m.textContent += 'Una riga della risposta che arriva tutta insieme. '.repeat(24); await due(); return l.scrollHeight - l.clientHeight - l.scrollTop; };
          l.scrollTop = 1e6; await due(); o.push(await cresce()); l.scrollTop -= 300; await due(); const y = l.scrollTop; await cresce(); o.push(l.scrollTop - y); l.scrollTop = 1e6; await due(); o.push(await cresce(), await cresce()); return o.map(Math.round); }""" % L)
        ok(all(abs(x) <= 2 for x in r), 'W14 a %d px pezzi alti: chi è in fondo li segue, chi è salito resta, chi torna in fondo ricomincia a seguire' % w, r)
        # la corsa trovata curando il caso di D: il testo cresce fra il gesto e il suo evento. Tornato in fondo, o scritto un messaggio, si deve seguire lo stesso
        r = g2.evaluate("""async () => { const l = %s, due = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))), giu = () => Math.round(l.scrollHeight - l.clientHeight - l.scrollTop), su = async () => { l.scrollTop -= 300; await due(); }, o = [];
          await su(); l.scrollTop = 1e6; l.lastElementChild.textContent += 'Intanto arriva altro testo. '.repeat(30); await due(); await due(); o.push(giu()); await su(); l.scrollTop -= 50; Mascotte.messaggio('io', 'Scrivo subito'); await due(); await due(); o.push(giu()); return o; }""" % L); ok(all(abs(x) <= 2 for x in r), 'W14 a %d px il testo cresce nello stesso istante del gesto: chi è tornato in fondo, o ha scritto, segue' % w, r)
        g2.evaluate("() => { %s.scrollTop = 0; }" % L); ok(g2.evaluate("() => { const m = %s.querySelector('.masc-msg'), r = m.getBoundingClientRect(); return document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2) === m; }" % L), 'W14 a %d px il primo messaggio si raggiunge' % w); c2.close()
    # difetto trovato da D (26/12): chi sale PIANO col dito mentre Wind scrive tornava in fondo a ogni riga nuova. Tocchi veri a 100 px/s (il gesto pronto di Chromium, synthesizeScrollGesture, qui non trascina), nel foglio e a pagina intera; poi la tastiera
    SCRIVE = "() => { window.__basta = false; IA.chiedi = async (m, l, o) => { let t = ''; const t0 = performance.now(); while (!window.__basta) { while (t.length < (performance.now() - t0) * .175 + 900) t += 'parola ' + t.length % 97 + ' '; o.onText({ text: '{\"risposta\":\"' + t }); await new Promise(r => setTimeout(r, 40)); } return { j: { risposta: t + 'Fine.' }, modello: 'finto', prov: 'claude' }; }; }"
    c3 = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, has_touch=True, is_mobile=True, locale='it-IT', service_workers='block', reduced_motion='reduce'); chiudi_rete(c3, forza=True); c3.add_init_script("localStorage.setItem('imc-rami', '1')"); g3 = apri(c3); VERO = b.browser_type.name == 'chromium'
    if not VERO: print('  --  W14 dito: serve un tocco vero, che qui solo Chromium sa fare; in questo motore si prova la tastiera')
    GIU = "() => __l.scrollHeight - __l.clientHeight - __l.scrollTop"; CRESCE = "h => __l.scrollHeight > h + 70"
    for dove, cm in (('a pagina intera', campo), ('nel foglio', '.masc-corpo input')):
        if dove == 'nel foglio': g3.evaluate("() => { vai('oggi'); Mascotte.apri(); }")
        g3.evaluate(SCRIVE); g3.fill(cm, 'Con calma'); g3.keyboard.press('Enter'); g3.wait_for_function("() => { const l = window.__l = Mascotte.lista; return l.isConnected && l.scrollHeight - l.clientHeight > 260; }"); g3.evaluate(DISEGNA); giu0 = g3.evaluate(GIU)
        for come in ('dito', 'tastiera') if VERO else ('tastiera',):
            if come == 'dito':
                x, y, t0, dy = *g3.evaluate("() => { const r = __l.getBoundingClientRect(); return [r.x + r.width / 2, r.y + 60]; }"), time.time(), 0; punto = dito(g3); punto('touchStart', x, y)
                while dy < 120: dy = min(120, (time.time() - t0) * 100); punto('touchMove', x, y + dy); g3.evaluate(DISEGNA)
                punto('touchEnd', x, y + dy)
            else:
                g3.evaluate("() => { __l.tabIndex = 0; __l.focus(); }"); g3.keyboard.press('ArrowUp'); attesa(g3.wait_for_function, "() => __l.su", timeout=2000)
            g3.evaluate(DISEGNA); y0 = g3.evaluate("() => __l.scrollTop"); g3.wait_for_function(CRESCE, arg=g3.evaluate("() => __l.scrollHeight")); y1 = g3.evaluate("() => __l.scrollTop")
            g3.evaluate("() => { __l.scrollTop = 1e6; }"); g3.evaluate(DISEGNA); g3.wait_for_function(CRESCE, arg=g3.evaluate("() => __l.scrollHeight")); g3.evaluate(DISEGNA); giu = g3.evaluate(GIU)
            ok(abs(giu0) <= 2 and abs(y1 - y0) <= 2 + 40 * (come == 'tastiera') and giu <= 30, 'W14 %s, %s: chi sale piano mentre Wind scrive resta lì; tornato in fondo, lo segue di nuovo' % (dove, come), [giu0, y0, y1, giu])
        g3.evaluate("() => { window.__basta = true; }"); g3.wait_for_function("() => __l.lastElementChild.textContent.endsWith('Fine.')")
    c3.close()
    # W8
    for i in range(4): su(g); chiedi(g, 'Tema %d' % i)
    salvate(g); su(g); rad(g, 'Chat'); g.wait_for_selector('.rm-rc'); g.wait_for_function("() => document.querySelectorAll('.rm-rc').length === 7"); g.fill('.rm-w input[type=search]', 'giro 2'); n = g.locator('.rm-rc').count(); t = g.locator('.rm-rc b').all_inner_texts(); g.fill('.rm-w input[type=search]', 'zzz'); v = g.locator('.rm-rc').count(); g.fill('.rm-w input[type=search]', ''); ok(n == 1 and t == ['Seconda domanda'] and v == 0, 'W8 cerca anche dentro i messaggi', [n, t, v])
    g.locator('.rm-rc', has_text='Tema 1').locator('.btn-ico').click(); g.wait_for_selector('dialog[open], .velo'); g.keyboard.press('Escape'); g.wait_for_selector('dialog[open]', state='detached'); n0 = g.locator('.rm-rc').count(); g.locator('.rm-rc', has_text='Tema 1').locator('.btn-ico').click(); g.get_by_role('button', name='Cancella', exact=True).click(); g.wait_for_function("() => document.querySelectorAll('.rm-rc').length === 6"); ok(n0 == 7 and 'Tema 1' not in ' '.join(salvate(g)), 'W8 una si cancella solo dopo la conferma', n0)
    g.locator('.rm-w button', has_text='Cancella tutte').click(); g.get_by_role('button', name='Cancella tutte', exact=True).click(); g.wait_for_function("() => !document.querySelector('.rm-rc')"); ok(g.evaluate('() => ChatWind.elenco().then(l => l.length)') == 0, 'W8 tutte insieme, con conferma'); su(g); ok('Riprendi' not in g.locator('.rm-w .rm-k').all_inner_texts(), 'W8 e «Riprendi» non c’è più')
    # W9
    rad(g, 'Carattere'); g.wait_for_selector('.rm-w input[type=radio]'); n = g.locator('.rm-w label').count(); es = [x for x in g.locator('.rm-w label small').all_inner_texts() if x.startswith('«')]; g.locator('.rm-w label', has_text='Coach').click(); g.wait_for_function("() => imp().carattereWind === 'coach'"); ok(n == 5 and len(es) == 5 and g.inner_text('.rm-wt h2') == 'Coach' and g.evaluate("() => /Coach/.test(JSON.stringify(imp())) || imp().carattereWind") == 'coach', 'W9 carattere: cinque, ognuno con una sua frase vera', [n, es]); su(g)
    rad(g, 'Novità'); g.wait_for_selector('.rm-w details'); q = len(g.evaluate('() => __inv')); g.locator('.rm-w summary').first.click(); x = ' '.join(g.locator('.rm-w details[open] p').all_inner_texts()); ok(g.locator('.rm-w details').count() == g.evaluate('() => Aiuti.NOVITA.length') and len(x) > 40 and len(g.evaluate('() => __inv')) == q, 'W9 novità: toccandola si legge la guida, senza chiedere all’AI', x[:60]); su(g)
    g.locator('.rm-apri', has_text='Guida').click(); g.wait_for_selector('.rm-w details'); t = [x.split('\n')[0] for x in g.locator('.rm-w summary').all_inner_texts()]; g.locator('.rm-w summary', has_text='Calendario').click(); n = g.locator('.rm-w details[open] p').count(); ok(t == ['Home', 'Calendario', 'Studio', 'Biblioteca'] and n == g.evaluate("() => Aiuti.voci().filter(x => x.dove.includes('cal')).length") > 0 and len(g.evaluate('() => __inv')) == q, 'W9 guida: toccata una schermata, i suoi %d consigli, senza chiedere all’AI' % n, [t, n]); su(g)
    rad(g, 'Aspetto'); g.wait_for_selector('dialog[open]'); ok('Il tuo Wind' in g.inner_text('dialog[open]'), 'W9 aspetto: il foglio di sempre'); g.keyboard.press('Escape'); g.wait_for_selector('dialog[open]', state='detached')
    # W10
    g.evaluate('() => { window.__senza = true; disegna(); }'); ok(g.locator('.rm-w .rm-k').all_inner_texts()[-1] == 'Risposte complete' and 'Senza chiave AI' in g.inner_text('.rm-wt'), 'W10 senza chiave lo dice, con il ramo per aggiungerla'); chiedi(g, 'come faccio un quiz?', 'chiave AI'); g.evaluate('() => { window.__senza = false; }'); su(g)
    g.evaluate("() => { ChatWind.attiva = () => false; ChatWind.salva = async () => true; disegna(); }"); r = [x.strip() for x in g.locator('.rm-radici button').all_inner_texts()]; x = g.evaluate("() => { const l = [...document.querySelectorAll('.rm-radici button')].map(e => e.getBoundingClientRect().width); return Math.max(...l) - Math.min(...l) < 1 && l[0] > 90; }"); ok(r == ['Carattere', 'Aspetto', 'Novità'] and x and g.locator('.rm-w .rm-k').all_inner_texts() == ['Studia ora', 'Aggiungi', 'Guida'], 'W10 dentro Claude: tre rami e tre radici, larghe uguali', r); chiedi(g, 'Prima'); su(g); chiedi(g, 'Poi'); ok('Prima' in msg(g) and 'Poi' in msg(g), 'W10 dove non si salva, tornando alla mappa la conversazione continua', msg(g)); c.close()
    c = contesto(); g = apri(c); g.evaluate("() => { ChatWind.salva = async () => false; }"); g.fill(campo, 'Uno'); g.keyboard.press('Enter'); g.wait_for_selector('.masc-msg:has-text("memoria del dispositivo è piena")'); g.fill(campo, 'Due'); g.keyboard.press('Enter'); g.wait_for_selector('.masc-msg:has-text("Risposta a Due")'); ok(g.locator('.masc-msg', has_text='memoria del dispositivo').count() == 1, 'W10 memoria piena: lo dice una volta e la chat continua'); c.close()
    # W11
    c = contesto(820, 1180); g = apri(c); dove = "() => { const c = document.querySelector('.rm-cam').getBoundingClientRect(), d = document.querySelector('.rm-des').getBoundingClientRect(); return [document.querySelectorAll('.rm-cam').length, c.left >= d.left, d.bottom - c.bottom < 40]; }"
    a = g.evaluate(dove); chiedi(g, 'Dal tablet'); b1 = g.evaluate(dove); salvate(g); h1 = g.locator('.rm-des .rm-wt').first.inner_text(); g.click('.rm-nuo'); g.wait_for_selector('.rm-des .rm-rc'); c1 = g.evaluate(dove); ok(a[:2] == [1, False] and b1 == [1, True, True] and c1[:2] == [1, False] and 'Dal tablet' in h1, 'W11 un campo solo: a sinistra, poi in fondo alla conversazione, poi di nuovo a sinistra', [a, b1, c1, h1]); g.locator('.rm-rc .rm-rg').click(); ok(msg(g) == ['Dal tablet', 'Risposta a Dal tablet'], 'W11 dall’elenco di destra si riapre', msg(g)); rad(g, 'Carattere'); g.wait_for_selector('.rm-w input[type=radio]'); ok(len(msg(g)) == 2, 'W11 a sinistra si cambia livello, a destra la chat resta'); su(g)
    g.fill(campo, 'in sospeso'); g.set_viewport_size({'width': 1180, 'height': 820}); g.wait_for_function("() => !document.querySelector('.rm-ch').closest('[hidden]')"); ok(g.input_value(campo) == 'in sospeso' and len(msg(g)) == 2, 'W11 girando lo schermo restano campo e chat'); g.set_viewport_size({'width': 390, 'height': 800}); g.wait_for_selector('.rm-w:not(.rm-du) .rm-radici'); ok(g.input_value(campo) == 'in sospeso', 'W11 anche stringendo la finestra')
    # W12 (27/12, R73: si entra aprendo la finestra con quell'account e si esce con «Esci», non cambiandolo sotto una finestra aperta)
    def entra(e): g.evaluate("e => { localStorage.setItem('imc-accLocale', JSON.stringify(e)); localStorage.setItem('imc-email', JSON.stringify(e)); }", e); g.reload(); g.wait_for_selector('.tabbar'); g.evaluate(FINTA); g.click('.rm-wind'); g.wait_for_selector('.rm-w .rm-radici')
    entra('uno@example.com'); chiedi(g, 'Di UNO'); salvate(g); g.evaluate("() => { Drive.logout(); disegna(); }"); a = msg(g); g.evaluate("() => { RamiPezzi.vaiA([]); }"); x = [a, g.locator('.rm-w .rm-k').all_inner_texts()]; ok(a == [] and 'Riprendi' not in x[1], 'W12 uscito l’account: niente a schermo', x)
    entra('uno@example.com'); ok(attesa(g.wait_for_selector, '.rm-apri:has-text("Di UNO")'), 'W12 rientrato lo stesso: la ritrova'); c.close()
    # trovato da E (26/12): a testo 125% il titolo lungo di una lezione si spezzava senza trattino. Si guarda la regola, non il trattino: il dizionario italiano non c'è in ogni browser
    c2 = contesto(360, 780); g2 = apri(c2); ok(g2.evaluate("() => { const l = [...document.querySelectorAll('.rm-w .rm-tx b')]; return l.length > 2 && document.documentElement.lang === 'it' && l.every(e => getComputedStyle(e).hyphens === 'auto'); }"), 'W13 nella mappa le parole lunghe vanno a capo per sillabe'); c2.close()
    # W13
    c = contesto(); g = apri(c); chiedi(g, 'Otorinolaringoiatricamente parlando, che cos’è l’elettroencefalografia?'); chiedi(g, 'Dentista martedì alle 16', 'Fatto'); chiedi(g, 'Fammi un quiz', 'Posso'); salvate(g); rac = Raccolta(MALE)
    for w, hh in ((320, 640), (360, 780), (820, 1180), (1180, 820)):
        g.set_viewport_size({'width': w, 'height': hh})
        for tema, sc in (('chiaro', 1), ('scuro', 1), ('chiaro', 1.5)):
            g.evaluate("([t, s]) => { Stato.salva({ ...imp(), tema: t, scala: s }); applicaTema(); }", [tema, sc])
            for liv in ([], ['chat'], ['chats'], ['car'], ['nov'], ['guida']): g.evaluate("l => { UI.scheda = 'wind'; RamiPezzi.vaiA(l); }", liv); g.wait_for_selector('.rm-w'); rac.guarda(g, '%d %s %s %s' % (w, tema, sc, liv))
    def apri_wind(l): g.evaluate("l => { UI.scheda = 'wind'; RamiPezzi.vaiA(l); }", l); g.wait_for_selector('.rm-w')
    d = di_lato(g, [(l[0] if l else 'mappa', lambda l=l: apri_wind(l)) for l in ([], ['chat'], ['chats'], ['car'], ['nov'], ['guida'])]); ok(d[0], 'W13 la pagina non si sposta di lato; con un elemento di 2 o 20 px in più il controllo lo vede', d[1])
    g.set_viewport_size({'width': 360, 'height': 780}); g.evaluate("() => { Stato.salva({ ...imp(), tema: 'chiaro', scala: 1 }); applicaTema(); RamiPezzi.vaiA([]); }"); e = rac.esito(g, 72, '.rm-w .rm-radici button'); ok(e[0], 'W13 44 px, niente fuori né tagliato: 4 schermi, 2 temi, testo normale e grande, 6 livelli', e[1]); c.close(); b.close()
srv.shutdown(); print('\nTUTTO OK' if not err else '\nFALLITI: %d %s' % (len(err), err)); raise SystemExit(1 if err else 0)
