# R3 (07/12/2026) — U-022: nel quiz l'esito della risposta va annunciato ai lettori di schermo e i puntini
# dell'avanzamento non devono distinguersi solo per colore (WCAG 4.1.3 e 1.4.1).
# U-110: le voci dell'Agenda devono avere un nome nell'albero di accessibilità (content-visibility:auto lo toglieva; tolto in v0.80.2).
# U-171: in Altro › Studio › Avanzate › Regole dei quiz, cambiare una tendina aggiorna «Regole predefinite» e mostra «Ripristina».
# Prima della correzione: nessuna zona role=status nel quiz (l'unico annuncio era «Risposta registrata»),
# puntini senza testo, «sbagliata» diversa da «corretta» solo per colore.
import sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

srv, BASE = servi()
errori, fail = [], []
def ok(c, m):
    print(('  ok  ' if c else 'FAIL  ') + m)
    if not c: fail.append(m)

try:
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page(viewport={'width': 360, 'height': 780}); chiudi_rete(pg.context)
        pg.add_init_script("try { localStorage.setItem('imc-quiz-modo','neuro') } catch (e) {}")
        pg.on('pageerror', lambda e: errori.append(str(e)))
        pg.goto(ruolo_url(BASE + 'index.html', 'owner'))
        pg.wait_for_function("() => typeof trovaScheda === 'function' && !!trovaScheda('C-3.1.1-1')")
        pg.evaluate("() => { const t = trovaScheda('C-3.1.1-1'); QuizApp.apri(t.pk, t.m, t.micro, t.s); }")
        pg.wait_for_selector('.qz-domanda', timeout=8000)
        zona = pg.locator('.qz [role=status].solo-lettori')
        ok(zona.count() == 1, 'una zona role=status nel quiz')
        n = pg.locator('.qz-metro span').count()
        ok(pg.get_attribute('.qz-metro', 'aria-label') == '0 corrette, 0 sbagliate, %d da fare' % n, 'puntini con testo all\'inizio: ' + str(pg.get_attribute('.qz-metro', 'aria-label')))
        pg.evaluate("() => { window.__zona = document.querySelector('.qz [role=status].solo-lettori'); }")

        giusta = pg.evaluate("async () => { const B = await Banca.carica(3); return B.domande.filter(d => d.sk==='C-3.1.1-1')[0].o[0]; }")
        pg.click('[data-cert="2"]')
        bott = pg.locator('.qz-opz-b')
        for i in range(bott.count()):
            if giusta not in bott.nth(i).inner_text(): bott.nth(i).click(); break
        pg.wait_for_selector('#qz-why')
        verd = pg.inner_text('.qz-verdetto').strip()
        ok(verd.startswith('Non corretto'), 'risposta sbagliata di proposito: ' + verd)
        ok(zona.inner_text().strip() == verd, 'esito annunciato = verdetto: ' + repr(zona.inner_text()))
        ok(pg.evaluate("() => window.__zona === document.querySelector('.qz [role=status].solo-lettori') && window.__zona.isConnected"),
           'la zona sopravvive al ridisegno (stesso nodo: altrimenti il lettore non annuncia)')
        ok(pg.get_attribute('.qz-metro', 'aria-label') == '0 corrette, 1 sbagliate, %d da fare' % (n - 1), 'puntini con testo dopo l\'errore')
        # R13 A, allineamento 4 (14/12): righello a tacche; la forma resta: sbagliata = tacca vuota con bordo interno
        st = pg.evaluate("""() => { const ko = getComputedStyle(document.querySelector('.qz-metro .ko'), '::before');
            return { sfondo: ko.backgroundColor, bordo: ko.boxShadow }; }""")
        ok(st['sfondo'] in ('rgba(0, 0, 0, 0)', 'transparent') and 'inset' in st['bordo'], 'sbagliata = tacca vuota con bordo interno (non solo colore): ' + str(st))
        # la zona è invisibile ma non display:none (altrimenti non viene letta)
        r = pg.evaluate("() => { const z = document.querySelector('.qz [role=status].solo-lettori'), s = getComputedStyle(z), q = z.getBoundingClientRect(); return [s.display, s.visibility, q.width, q.height]; }")
        ok(r[0] != 'none' and r[1] != 'hidden' and r[2] <= 1 and r[3] <= 1, 'zona nascosta alla vista ma leggibile: ' + str(r))

        # seconda domanda: l'annuncio cambia di nuovo
        pg.click('[data-az=avanti]'); pg.wait_for_selector('.qz-domanda')
        ok(pg.evaluate("() => !!document.querySelector('.qz-metro .ora')"), 'puntino attuale presente')
        st2 = pg.evaluate("() => { const o = getComputedStyle(document.querySelector('.qz-metro .ora'), '::before'), v = getComputedStyle(document.querySelector('.qz-metro span:not(.ora):not(.ok):not(.ko)') || document.querySelector('.qz-metro span'), '::before'); return [parseFloat(o.height), parseFloat(v.height)]; }")
        ok(st2[0] > st2[1], 'tacca attuale più alta delle altre (forma, non solo colore): %s' % st2)
        pg.click('[data-cert="2"]')
        if pg.locator('.qz-opz-b').count():
            pg.locator('.qz-opz-b').first.click()
        else:
            pg.fill('#qz-ans', 'prova'); pg.keyboard.press('Enter')
        pg.wait_for_selector('#qz-why')
        verd2 = pg.inner_text('.qz-verdetto').strip()
        ok(zona.inner_text().strip() == verd2, 'secondo esito annunciato: ' + repr(zona.inner_text()))
        cor = 1 if verd2.startswith('Corretto') else 0
        ok(pg.get_attribute('.qz-metro', 'aria-label') == '%d corrette, %d sbagliate, %d da fare' % (cor, 2 - cor, n - 2), 'conteggio dopo due risposte: ' + str(pg.get_attribute('.qz-metro', 'aria-label')))
        pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_function("() => typeof Stato === 'object' && typeof disegna === 'function' && typeof categorie === 'function'")

        # U-110: Agenda con 120 eventi, nessun pulsante senza nome nell'albero di accessibilità
        pg.evaluate("""() => { const oggi = new Date(); for (let i = 0; i < 120; i++) { const d = new Date(oggi.getTime() + (i % 60) * 864e5);
            Stato.salva({ id: 'ev-ax-' + i, type: 'evento', updatedAt: Date.now(), titolo: 'Evento prova ' + i, inizio: d.toISOString(), fine: new Date(d.getTime() + 36e5).toISOString(),
              tuttoIlGiorno: false, categoriaId: (categorie()[0] || {}).id, promemoria: [], checklist: [] }); } UI.scheda = 'cal'; UI.vista = 'agenda'; disegna(); }""")
        # v0.87.1: il primo blocco si ferma a 40 voci (resto di U-020) e il seguito arriva scorrendo: la sentinella torna
        # in vista a ogni controllo finché le voci non bastano
        pg.wait_for_function("""() => { if (document.querySelectorAll('main .voce-lista').length >= 50) return true;
            const s = document.querySelector('.agenda-altro'); if (s) s.scrollIntoView(); return false; }""", polling=100)
        cdp = pg.context.new_cdp_session(pg)
        ax = cdp.send('Accessibility.getFullAXTree')['nodes']
        bott = [n for n in ax if (n.get('role') or {}).get('value') == 'button' and not n.get('ignored')]
        vuoti = [n for n in bott if not (n.get('name') or {}).get('value')]
        voci = pg.evaluate("() => document.querySelectorAll('main .voce-lista').length")
        ok(len(bott) >= voci and not vuoti, 'Agenda: %d voci, %d pulsanti nell\'albero, %d senza nome' % (voci, len(bott), len(vuoti)))
        cv = pg.evaluate("() => [...document.querySelectorAll('main *')].filter(e => getComputedStyle(e).contentVisibility === 'auto').length")
        ok(cv == 0, 'nessun content-visibility:auto nella pagina: ' + str(cv))

        # U-171: la tendina salva e lo stato si aggiorna senza ridisegnare (il fuoco resta sulla tendina)
        pg.evaluate("() => { Stato.elimina('regole-quiz'); UI.scheda = 'altro'; UI.altroSez = 'studio'; disegna(); }")
        pg.wait_for_function("() => [...document.querySelectorAll('main details.personalizza summary')].some(s => s.textContent.trim() === 'Avanzate')")
        pg.locator('main details.personalizza summary', has_text='Avanzate').first.click()
        sezione = pg.locator('main section.card', has_text='Regole dei quiz').first
        ok('Regole predefinite.' in sezione.inner_text(), 'stato iniziale: predefinite')
        ripr = sezione.locator('button', has_text='Ripristina predefinite')
        ok(ripr.count() == 1 and ripr.evaluate('b => b.hidden'), '«Ripristina» nascosto con le predefinite')
        tendina = sezione.locator('select').first
        tendina.focus(); tendina.select_option('5')
        pg.wait_for_function("() => (Stato.prendi('regole-quiz') || {}).json && JSON.parse(Stato.prendi('regole-quiz').json).avvisoDopo === 5")
        ok('Stai usando regole modificate.' in sezione.inner_text(), 'stato aggiornato dopo la tendina: ' + sezione.inner_text()[:90])
        ok(not ripr.evaluate('b => b.hidden'), '«Ripristina» non più nascosto dopo la modifica')
        ok('"avvisoDopo": 5' in sezione.locator('textarea.regole-json').input_value(), 'il JSON avanzato segue la tendina')
        ok(pg.evaluate("() => document.activeElement && document.activeElement.tagName === 'SELECT'"), 'il fuoco resta sulla tendina')
        sezione.get_by_role('button', name='Modifica avanzata (JSON)').click(); ripr.click()
        pg.wait_for_function("() => [...document.querySelectorAll('main section.card')].some(s => s.textContent.includes('Regole predefinite.'))")
        ok(pg.locator('main section.card', has_text='Regole dei quiz').first.locator('button', has_text='Ripristina predefinite').evaluate('b => b.hidden'), 'dopo «Ripristina» torna predefinite e il pulsante si nasconde')
        ok(not errori, 'nessun errore di pagina ' + str(errori[:2]))
        b.close()
finally:
    srv.shutdown()
print('TUTTO OK' if not fail else '%d FAIL' % len(fail))
sys.exit(1 if fail else 0)
