"""15/12/2026 (utente): redesign della mascotte Wind con unslop, interventi 1–6 di docs/REDESIGN-MASCOTTE.md.
Direzione confermata: Wind è un segnalibro di stoffa sulla scrivania d'esame; l'unico momento a colori è la figura;
la firma è il «quando» dell'anteprima sottolineato a evidenziatore. In Chromium a 360 px, chiaro e scuro, nessuna chiamata AI.
1 campo in fondo al foglio (a portata di pollice), messaggi sopra;
2 titolo «Wind», una sola riga in testa, nessun punto esclamativo;
3 campo, microfono e «Invia» alti 44 px sulla stessa riga;
4 anteprima in testo tenue (non accento, non grassetto) col «quando» a evidenziatore;
5 tasto da 52 px che non copre l'ultima riga della vista;
6 stile della mascotte in style.css (niente <style> iniettato dal chunk).
"""
import re
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url

srv, base = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

with sync_playwright() as p:
    b = p.chromium.launch(); pagina_err = []
    for tema in ('light', 'dark'):
        ctx = b.new_context(viewport={'width': 360, 'height': 740}, color_scheme=tema, bypass_csp=True)
        ctx.add_init_script("window.__mascotteAuto = true; window.SpeechRecognition = class { start() {} stop() {} };")
        pg = ctx.new_page(); pg.on('pageerror', lambda e: pagina_err.append(str(e)))
        pg.goto(ruolo_url(base + 'index.html', 'owner')); pg.wait_for_selector('body > .masc-tasto')
        pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
        t = '[%s] ' % tema
        # 6 stile in style.css
        ok(pg.evaluate("!document.querySelector('style[data-mascotte]')"), t + '6 nessuno stile iniettato dal chunk')
        # 5 tasto da 52 px; scorrendo in fondo, l'ultima riga della vista resta sopra il tasto
        box = pg.locator('body > .masc-tasto').bounding_box()
        ok(round(box['width']) == 52 and round(box['height']) == 52, t + '5 tasto da 52 px (%dx%d)' % (box['width'], box['height']))
        # 15/12 (CI 49528233852 e 49534893553, intermittente): Oggi carica i riquadri dopo il primo disegno e lo scorrimento ne fa
        # arrivare altri; a ogni controllo si riscorre in fondo e si misura solo con l'altezza ferma da 500 ms e la vista in fondo
        pg.wait_for_function("""() => { const m = document.querySelector('main'), w = window, ora = performance.now();
            m.scrollTop = m.scrollHeight;
            if (m.scrollHeight !== w.__hFondo) { w.__hFondo = m.scrollHeight; w.__tFondo = ora; return false; }
            return ora - w.__tFondo >= 500 && m.scrollTop + m.clientHeight >= m.scrollHeight - 1; }""", timeout=20000)
        ultimo = pg.evaluate("""() => { const p = document.querySelector('main .pagina'); const figli = [...p.children].filter(c => c.getBoundingClientRect().height > 0);
            return figli[figli.length - 1].getBoundingClientRect().bottom; }""")
        tasto = pg.evaluate("document.querySelector('body > .masc-tasto').getBoundingClientRect().top")
        ok(ultimo <= tasto, t + '5 in fondo alla vista l\'ultimo blocco finisce sopra il tasto (%d ≤ %d)' % (ultimo, tasto))
        # apertura
        pg.locator('body > .masc-tasto').click(); pg.wait_for_selector('.masc-chat')
        pg.wait_for_function("() => document.getAnimations().every(a => a.playState !== 'running' || a.effect?.getTiming().iterations === Infinity)")
        titolo = pg.evaluate("[...document.querySelectorAll('.foglio-sfondo[open] .foglio h2, .foglio-sfondo[open] .foglio-testa *')].map(e => e.textContent.trim()).find(x => x === 'Wind' || x === 'Mascotte') || ''")
        ok(titolo == 'Wind', t + '2 titolo del foglio «Wind» (%s)' % titolo)
        testo = pg.evaluate("document.querySelector('.foglio-sfondo[open] .foglio').innerText")
        ok('!' not in testo, t + '2 nessun punto esclamativo nel foglio')
        ok(pg.locator('.masc-msg').count() == 0 and pg.locator('.masc-testa').count() == 1, t + '2 una sola riga in testa, nessun saluto ripetuto')
        # 1 campo in fondo al foglio
        f = pg.evaluate("document.querySelector('.foglio-sfondo[open] .foglio').getBoundingClientRect().bottom")
        r = pg.evaluate("document.querySelector('.masc-riga').getBoundingClientRect().bottom")
        ok(f - r <= 72, t + '1 campo in fondo al foglio (%d px dal fondo)' % (f - r))
        # 3 altezze
        alt = pg.evaluate("[...document.querySelector('.masc-riga').children].map(e => [Math.round(e.getBoundingClientRect().height), Math.round(e.getBoundingClientRect().top)])")
        ok(len(alt) == 3 and all(a[0] == 44 for a in alt) and len({a[1] for a in alt}) == 1, t + '3 campo, microfono e Invia a 44 px, allineati (%s)' % alt)
        # 4 anteprima: tenue, senza grassetto, «quando» a evidenziatore
        pg.get_by_label('Messaggio per la mascotte').press_sequentially('dentista domani alle 15')
        st = pg.evaluate("""() => { const a = document.querySelector('.masc-anteprima'), q = a.querySelector('.masc-quando'), s = getComputedStyle(a), r = document.documentElement;
            const col = v => { const d = document.createElement('span'); d.style.color = 'var(' + v + ')'; document.body.append(d); const c = getComputedStyle(d).color; d.remove(); return c; };
            const dom = new Date(); dom.setDate(dom.getDate() + 1);   // 16/12: «domani» calcolato nel browser (prima «16 dicembre» fisso, rosso dal 16/12)
            return { domani: dom.getDate() + ' ' + dom.toLocaleDateString('it-IT', { month: 'long' }), colore: s.color, tenue: col('--tenue'), accento: col('--accento-testo'), peso: +s.fontWeight, quando: q ? q.textContent : '',
                     sotto: q ? getComputedStyle(q).backgroundImage + ' ' + getComputedStyle(q).backgroundColor : '' }; }""")
        ok(st['colore'] == st['tenue'] and st['colore'] != st['accento'] and st['peso'] <= 500, t + '4 anteprima in testo tenue, senza grassetto (%s, %d)' % (st['colore'], st['peso']))
        ok(st['domani'] in st['quando'] and '15:00' in st['quando'], t + '4 il «quando» è un pezzo a sé (%s, domani = %s)' % (st['quando'], st['domani']))
        ok(st['sotto'].strip() not in ('none rgba(0, 0, 0, 0)', ''), t + '4 il «quando» è sottolineato a evidenziatore (%s)' % st['sotto'])
        # 18/12 (109-3a, utente: la striscia gialla «oscura» l'orario): il segno parte sotto la linea di base, non copre le cifre
        pc = [float(x) for x in re.findall(r'([\d.]+)%', st['sotto'])]
        ok(pc and min(pc) >= 80, t + '4 il segno giallo sta sotto le lettere (dal %s%%)' % (min(pc) if pc else '?'))
        ok(pg.evaluate("document.documentElement.scrollWidth <= 360"), t + '360 px senza scorrimento laterale')
        ctx.close()
    ok(not pagina_err, 'nessun errore di pagina (%s)' % pagina_err[:2])
    b.close()
srv.shutdown()
print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
