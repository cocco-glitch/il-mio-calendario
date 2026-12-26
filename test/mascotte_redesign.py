"""15/12/2026 (utente): redesign della mascotte Wind con unslop, interventi 1–6 di docs/REDESIGN-MASCOTTE.md.
Direzione confermata: Wind è un segnalibro di stoffa sulla scrivania d'esame; l'unico momento a colori è la figura;
la firma è il «quando» dell'anteprima sottolineato a evidenziatore. In Chromium a 360 px, chiaro e scuro, nessuna chiamata AI.
1 campo in fondo al foglio (a portata di pollice), messaggi sopra;
2 titolo «Wind», una sola riga in testa, nessun punto esclamativo;
3 campo, microfono e «Invia» alti 44 px sulla stessa riga;
4 anteprima in testo tenue (non accento, non grassetto) col «quando» a evidenziatore;
5 tasto da 52 px; dal 18/12 (Fase 1) Wind non sta più su Oggi, quindi non copre la vista: compare nel visore (lettore, quiz, lezione);
6 stile della mascotte in style.css (niente <style> iniettato dal chunk).
7 (26/12) chat lunga: con 40 messaggi il primo si raggiunge (con «justify-content: flex-end» usciva in alto, fuori dallo scorrimento); la chat resta e si riapre in fondo, anche se la risposta cresce; un messaggio solo sta in basso.
"""
import re
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url

srv, base = servi()
err = []
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c or not d else ' -> %s' % (d,)))
    if not c: err.append(m)

with sync_playwright() as p:
    b = p.chromium.launch(); pagina_err = []
    for tema in ('light', 'dark'):
        ctx = b.new_context(viewport={'width': 360, 'height': 740}, color_scheme=tema, bypass_csp=True)
        ctx.add_init_script("window.__mascotteAuto = true; window.SpeechRecognition = class { start() {} stop() {} };")
        pg = ctx.new_page(); pg.on('pageerror', lambda e: pagina_err.append(str(e)))
        pg.goto(ruolo_url(base + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
        pg.wait_for_function("() => typeof Mascotte !== 'undefined' && Mascotte.accesa", timeout=30000)
        pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
        t = '[%s] ' % tema
        # 6 stile in style.css
        ok(pg.evaluate("!document.querySelector('style[data-mascotte]')"), t + '6 nessuno stile iniettato dal chunk')
        # 5 (18/12, Fase 1): su Oggi niente Wind, quindi nessuna riga coperta; nel visore il tasto è da 52 px
        ok(pg.locator('body > .masc-tasto').count() == 0, t + '5 su Oggi Wind non c\'è (non copre la vista)')
        pg.evaluate("() => { conWind(visore('Lettore di prova')); }"); pg.wait_for_selector('dialog.con-wind .masc-tasto')
        box = pg.locator('dialog.con-wind .masc-tasto').bounding_box()
        ok(round(box['width']) == 52 and round(box['height']) == 52, t + '5 tasto da 52 px (%dx%d)' % (box['width'], box['height']))
        # apertura
        pg.locator('dialog.con-wind .masc-tasto').click(); pg.wait_for_selector('.masc-chat')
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
    # 7 chat lunga
    FINTA = """() => { Object.defineProperty(IA, 'unaChiave', { get: () => true, configurable: true });
      IA.chiedi = async m => { await new Promise(r => setTimeout(r, 30)); const l = JSON.stringify(m[m.length - 1].content).includes('Lunga'); return { j: { risposta: l ? 'Una frase che si ripete. '.repeat(16) + 'Fine lunga.' : 'Risposta breve.' }, modello: 'finto', prov: 'claude' }; }; Mascotte.apri(); }"""
    FONDO = """() => { const l = document.querySelector('.masc-chat'), u = [...l.querySelectorAll('.masc-msg')].pop().getBoundingClientRect(), q = l.getBoundingClientRect(); return Math.round(q.bottom - u.bottom); }"""
    INFONDO = "() => { const d = (%s)(); return d >= 0 && d <= 12; }" % FONDO
    DISEGNA = "() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r())))"   # due fotogrammi: qui il browser esegue l'inseguimento del fondo
    PRIMO = """() => { const l = document.querySelector('.masc-chat'), m = l.querySelector('.masc-msg'); l.scrollTop = 0; const r = m.getBoundingClientRect(); return document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2) === m; }"""
    for w, hh in ((360, 740), (820, 1180)):
        for scala in (1, 1.25):
            t = '[%d px, testo %s] 7 ' % (w, scala)
            ctx = b.new_context(viewport={'width': w, 'height': hh}, bypass_csp=True, reduced_motion='reduce'); ctx.add_init_script("window.__mascotteAuto = true;")
            pg = ctx.new_page(); pg.on('pageerror', lambda e: pagina_err.append(str(e)))
            pg.goto(ruolo_url(base + 'index.html', 'ospite')); pg.wait_for_selector('.tabbar'); pg.wait_for_function("() => typeof Mascotte !== 'undefined' && Mascotte.accesa", timeout=30000)
            pg.evaluate("s => document.documentElement.style.setProperty('--scala', s)", scala); pg.evaluate(FINTA); pg.wait_for_selector('.masc-corpo input')
            def in_fondo():
                try: pg.wait_for_function(INFONDO, timeout=3000); return True
                except Exception: return False
            def chiedi(q, risposta, n): pg.fill('.masc-corpo input', q); pg.keyboard.press('Enter'); pg.wait_for_function("([r, n]) => { const m = [...document.querySelectorAll('.masc-chat .masc-msg')]; return m.length === n && m.pop().textContent.endsWith(r); }", arg=[risposta, n])
            chiedi('Prima domanda', 'breve.', 2); ok(in_fondo(), t + 'due messaggi stanno in basso (%d px dal fondo)' % pg.evaluate(FONDO))
            for i in range(2, 20): chiedi('Domanda %d' % i, 'breve.', i * 2)
            chiedi('Lunga', 'Fine lunga.', 40); ok(in_fondo(), t + '40 messaggi: si vede la fine della risposta che è cresciuta (%d px dal fondo)' % pg.evaluate(FONDO))
            pg.set_viewport_size({'width': w, 'height': hh - 280}); ok(in_fondo(), t + 'foglio più basso, come con la tastiera: il fondo resta in vista (%d px)' % pg.evaluate(FONDO)); pg.set_viewport_size({'width': w, 'height': hh})
            ok(pg.evaluate(PRIMO), t + '40 messaggi: scorrendo si raggiunge il primo')
            # chi legge più in alto non viene riportato in fondo; tornato in fondo, o scrivendo, la chat riprende a seguire
            pg.evaluate("() => { document.querySelector('.masc-chat').scrollTop = 1e6; }"); assert in_fondo()
            pg.evaluate("() => { const f = IA.chiedi; window.__f = f; IA.chiedi = async (m, l, o) => { let t = ''; for (let i = 0; i < 400 && !window.__basta; i++) { t += 'Parola numero ' + i + ' della risposta. '; if (i < window.__max) o.onText({ text: '{\"risposta\":\"' + t }); await new Promise(r => setTimeout(r, 25)); } return { j: { risposta: 'Risposta finita.' }, modello: 'finto', prov: 'claude' }; }; window.__max = 400; window.__basta = false; }")
            pg.fill('.masc-corpo input', 'Con calma'); pg.keyboard.press('Enter'); ALTA = "h => document.querySelector('.masc-chat').lastElementChild.getBoundingClientRect().height > h"
            pg.wait_for_function(ALTA, arg=90); ok(in_fondo(), t + 'risposta in arrivo: si segue il fondo (%d px)' % pg.evaluate(FONDO))
            y = pg.evaluate("() => { const l = document.querySelector('.masc-chat'); l.scrollTop -= 300; return Math.round(l.scrollTop); }"); pg.evaluate(DISEGNA); alta = pg.evaluate("() => document.querySelector('.masc-chat').lastElementChild.getBoundingClientRect().height"); pg.wait_for_function(ALTA, arg=alta + 60)
            y1 = pg.evaluate("() => Math.round(document.querySelector('.masc-chat').scrollTop)"); pg.set_viewport_size({'width': w, 'height': hh - 280}); pg.evaluate(DISEGNA); y2 = pg.evaluate("() => Math.round(document.querySelector('.masc-chat').scrollTop)"); pg.set_viewport_size({'width': w, 'height': hh}); pg.evaluate(DISEGNA)
            ok(abs(y1 - y) <= 2 and abs(y2 - y) <= 2, t + 'chi legge più in alto resta dov’è, mentre la risposta cresce e col foglio più basso', (y, y1, y2))
            pg.wait_for_function("y => { const l = document.querySelector('.masc-chat'); return l.scrollHeight - l.clientHeight > y + 420; }", arg=y); pg.evaluate("y => { document.querySelector('.masc-chat').scrollTop = y + 320; }", y); alta = pg.evaluate("() => document.querySelector('.masc-chat').lastElementChild.getBoundingClientRect().height"); pg.wait_for_function(ALTA, arg=alta + 60)
            y3 = pg.evaluate("() => Math.round(document.querySelector('.masc-chat').scrollTop)"); ok(abs(y3 - y - 320) <= 2, t + 'chi rilegge scendendo oltre il vecchio fondo non viene spostato', (y + 320, y3))
            pg.evaluate("() => { document.querySelector('.masc-chat').scrollTop = 1e6; }"); pg.evaluate(DISEGNA); alta = pg.evaluate("() => document.querySelector('.masc-chat').lastElementChild.getBoundingClientRect().height"); pg.wait_for_function(ALTA, arg=alta + 60); ok(in_fondo(), t + 'tornati in fondo, si riprende a seguire (%d px)' % pg.evaluate(FONDO))
            # un pezzo alto più di 40 px arrivato appena tornati in fondo: qui nello stesso istante, sulla macchina lenta capitava da sé
            CRESCE = "px => { const e = document.querySelector('.masc-chat').lastElementChild; e.style.minHeight = e.getBoundingClientRect().height + px + 'px'; }"
            pg.evaluate("() => { window.__max = 0; document.querySelector('.masc-chat').scrollTop -= 300; }"); pg.evaluate(DISEGNA); pg.evaluate(CRESCE, 60); pg.evaluate(DISEGNA); assert not pg.evaluate(INFONDO)
            pg.evaluate("px => { document.querySelector('.masc-chat').scrollTop = 1e6; (%s)(px); }" % CRESCE, 200); ok(in_fondo(), t + 'tornati in fondo mentre arriva un pezzo alto: si riprende a seguire (%d px)' % pg.evaluate(FONDO))
            pg.evaluate("() => { window.__basta = true; }"); pg.wait_for_function("() => document.querySelector('.masc-chat').lastElementChild.textContent === 'Risposta finita.'"); pg.evaluate("() => { IA.chiedi = window.__f; document.querySelector('.masc-chat').scrollTop = 200; }"); pg.evaluate(DISEGNA); chiedi('Ancora', 'breve.', 44); ok(in_fondo(), t + 'chi scrive un messaggio torna in fondo (%d px)' % pg.evaluate(FONDO))
            pg.locator('.foglio-sfondo[open]').get_by_role('button', name='Chiudi').first.click(); pg.wait_for_selector('.masc-chat', state='detached'); pg.evaluate('() => Mascotte.apri()'); pg.wait_for_selector('.masc-msg'); ok(in_fondo(), t + 'riaperta, la chat è in fondo (%d px)' % pg.evaluate(FONDO))
            ctx.close()
    ok(not pagina_err, 'nessun errore di pagina (%s)' % pagina_err[:2])
    b.close()
srv.shutdown()
print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
