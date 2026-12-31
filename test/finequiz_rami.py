"""N59 (27/12/2026, sì dell'utente: «sì a tutte e tre»): la fine del quiz a rami (07-rami10fine.ts), dietro l'interruttore. Schizzo: docs/scouting/un-solo-cervello/prototipo/finequiz/
- F1 spento: la schermata di oggi, il pezzo nuovo non si chiede; F2 la mappa: esito, quattro rami, al massimo 5 pulsanti sotto la testata; F3 ogni comando di oggi c'è ancora, uno per uno, e i dati salvati sono gli stessi;
- F4 un livello per volta: Indietro, Esc e il gesto del telefono tornano alla mappa, dalla mappa si chiude; F5 Consolida crea le carte e il ramo lo dice; F6 «Rifai i 2 errori» rimette la testata del quiz, poi tutto giusto: «Fine» chiude;
- F7 esame: punti, argomenti, «Nuova combinazione»; F8 misto: solo le illusioni sono segnate; F9 «⋯» apre gli strumenti di oggi; F10 misure: 360, 414, 820, 1180, chiaro e scuro, testo 1 e 1,3; F11 su schermo largo mappa e livello insieme, girando non si perde il posto. I casi difficili e il confronto dei dati stanno in finequiz_casi."""
import sys
from playwright.sync_api import sync_playwright
from comune import servi
from comune_finequiz import QUIZ, DATI, apri as apri_, rispondi, fai, ramo, rami, tit, esi, via_avvisi
srv, BASE = servi(); err = []
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else ' -> %s' % (d,)))
    if not c: err.append(m)
# ciò che di oggi si può toccare o leggere: i comandi per nome e le domande da rivedere
COMANDI = "() => [...document.querySelectorAll('.qz-carta :is([data-az], [data-exp], [data-fine])')].map(b => (b.dataset.az || '') + '|' + (b.dataset.exp || '') + '|' + (b.dataset.fine || '')).concat([...document.querySelectorAll('.qz-carta details.qz-altre > summary')].map(e => e.textContent.trim()).filter(t => /\\?/.test(t)), [...document.querySelectorAll('.qz-carta button')].filter(b => /Nuova combinazione/.test(b.textContent)).map(() => 'combinazione')).sort()"
MALE = """() => { const o = [], r = document.querySelector('.visore.fq-v'), v = e => { const b = e.getBoundingClientRect(); return b.width && b.height ? b : null; }, z = r.querySelector('.visore-corpo'), k = r.querySelector('.fq-esi, .fq-des').getBoundingClientRect().width / r.querySelector('.fq-esi, .fq-des').offsetWidth || 1;
  for (const e of r.querySelectorAll('button, summary')) { const b = v(e); if (b && (b.width < 43.5 || b.height < 43.5)) o.push('piccolo ' + (e.ariaLabel || e.innerText).slice(0, 24) + ' ' + Math.round(b.width) + 'x' + Math.round(b.height)); }
  for (const e of r.querySelectorAll('.visore-testa *, .rm-fq *')) { const b = v(e); if (b && (b.right > innerWidth + 1 || b.left < -1)) o.push('fuori ' + (e.getAttribute('class') || e.tagName) + ' ' + e.textContent.slice(0, 20)); }
  for (const e of r.querySelectorAll('.visore-titolo, .rm-fq :is(b, small, p, h3, .btn, summary)')) if (v(e) && e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).display !== 'inline') o.push('tagliato ' + e.textContent.slice(0, 24));
  z.scrollTo({ left: 9999, behavior: 'instant' }); if (z.scrollLeft >= .5) o.push('scorre di lato'); z.scrollTo({ left: 0, behavior: 'instant' });
  const t = r.querySelector('.visore-testa').getBoundingClientRect(); if (t.height > 130) o.push('testata alta ' + Math.round(t.height)); return o; }"""
with sync_playwright() as p:
    b = p.chromium.launch()
    apri = lambda w=360, hh=780, acceso=True: apri_(b, BASE, ok, w, hh, acceso)
    v = apri(acceso=False); fai(v); v.wait_for_selector('.finequiz [data-fine]'); v.wait_for_selector('.qz-traguardi')
    ok(not v.locator('.rm-fq, .fq-v').count() and 'finequiz-rami.js' not in v.chiesti and v.evaluate("() => typeof FineRami") == 'undefined', 'F1 spento: la schermata di oggi, il pezzo nuovo non si chiede')
    g = apri(); fai(g); ramo(g, 'con').wait_for()
    r = rami(g); ok(tit(g) == 'Risultato' and r == ['Da rivedere / 2 domande / Con la spiegazione', 'Consolida / 2 carte, 1 min / Consigliato', 'Rifai / Tutto il quiz / 6 domande', 'Domande / Esporta / O aggiungine una'], 'F2 la mappa: «Risultato» e i quattro rami', [tit(g), r])
    ok(esi(g).startswith('4 su 6 67% giuste 2 illusioni: risposta sicura, ma sbagliata.') and esi(g).endswith('Rifai i 2 errori'), 'F2 esito: numeri, illusioni, «Rifai i 2 errori»', esi(g))
    n = g.evaluate("() => [...document.querySelectorAll('.rm-fq :is(button, summary)')].filter(e => e.checkVisibility()).length"); ok(n == 5, 'F2 cinque pulsanti sotto la testata, non undici', n)
    # 28/12: nei 14 giorni prima di un esame noto l'app tiene la ritenzione a 0,95 e gli intervalli si accorciano (Ripassi.ritenzione): 16 giorni sempre, dal 28/12 era rosso
    rit = g.evaluate("() => Ripassi.ritenzione(ymd(oggi()))"); lontano = {0.9: 16, 0.95: 7}.get(rit)
    s = g.inner_text('.fq-sta'); ok(lontano and 'Punto debole: Sbarramento. 4 giuste e sicure, 4 di fila, ripasso più lontano fra %d giorni.' % lontano in s and g.locator('.qz-traguardi').count() == 0, 'F2 com’è andata: livelli e una riga sola', (rit, s))
    a, z = v.evaluate(COMANDI), g.evaluate(COMANDI); ok(a == z and len(a) >= 11, 'F3 gli stessi comandi di oggi, uno per uno (%d)' % len(a), [set(a) ^ set(z), len(a)])
    a, z = v.evaluate(DATI), g.evaluate(DATI); ok(a == z, 'F3 gli stessi dati salvati', [a[:300], z[:300]]); v.context.close()
    # F4
    ramo(g, 'riv').click(); fuoco = g.evaluate("() => document.activeElement.matches('.visore-titolo')"); g.locator('.fq-lis summary').first.click(); t = g.inner_text('.fq-des'); ok(tit(g) == 'Da rivedere' and 'Tornano già oggi nel ripasso' in t and 'La combustione del metano' in t and 'sostanze nuove' in t and not g.locator('.fq-map').is_visible(), 'F4 «Da rivedere»: solo quel livello, risposta e spiegazione', t)
    ok(fuoco, 'F4 VoiceOver parte dal titolo del livello'); g.click('.fq-su'); ok(tit(g) == 'Risultato' and g.evaluate("() => document.activeElement.dataset.v") == 'riv', 'F4 Indietro: la mappa, sul ramo di prima')
    ramo(g, 'dom').click(); g.keyboard.press('Escape'); x = [tit(g), g.locator('.fq-map').is_visible()]; ramo(g, 'riv').click(); g.evaluate("() => { document.querySelector('.visore').dispatchEvent(new Event('cancel', { cancelable: true })); }"); ok(x == ['Risultato', True] and g.locator('.fq-map').is_visible() and tit(g) == 'Risultato', 'F4 Esc e il gesto Indietro tornano alla mappa', x)
    # F9
    ok(not g.locator('.visore-strumenti').is_visible(), 'F9 gli strumenti stanno dentro «⋯»'); g.click('.qz-menu'); ok(g.locator('.visore-strumenti button', has_text='Rivedi dubbi').is_visible() and g.locator('[aria-label=Calcolo]').is_visible(), 'F9 «⋯» li apre, tutti'); g.click('.qz-menu')
    # F5
    ramo(g, 'con').click(); t = g.locator('.fq-lis:visible .fq-r').all_inner_texts(); ok([x.split('\n')[0] for x in t] == ['Flashcard mirate', 'Blocco note', 'Flashcard e blocco note', 'Lascia decidere all’app'] and 'Consigliato: 2 carte, circa 1 min' in t[0] and 'Circa 6 min' in t[2], 'F5 Consolida: quattro righe, il consiglio in cima', t)
    via_avvisi(g); g.click('[data-fine=carte]'); g.locator('.finequiz button', has_text='Ripassale ora').wait_for(); n = g.evaluate("() => Stato.tutti('carta').length"); g.click('.fq-su'); g.wait_for_function("() => /2 carte create/.test(document.querySelector('.rm-fq [data-v=con]').textContent)"); ok(n == 2, 'F5 crea le 2 carte, e il ramo lo dice', n)
    # F6
    g.locator('.fq-esi .btn').click(); g.wait_for_selector('.qz-domanda'); g.wait_for_selector('.visore:not(.fq-v)'); ok(tit(g) == 'Reazioni chimiche' and g.inner_text('.visore-testa > .btn-testo') == 'Chiudi' and g.locator('.fq-su').count() == 0, 'F6 rifacendo gli errori la testata è quella del quiz', tit(g))
    n = rispondi(g); g.wait_for_selector('.rm-fq'); ok(n == 2 and tit(g) == 'Risultato' and esi(g).startswith('2 su 2 100% giuste') and esi(g).endswith('Fine') and [x.split(' / ')[0] for x in rami(g)] == ['Rifai', 'Domande'] and '6 domande' in rami(g)[0], 'F6 tutto giusto: due rami, e «Rifai tutto» è il quiz intero', [n, esi(g), rami(g)])
    ramo(g, 'dom').click(); ok(g.locator('.fq-esp [data-exp]').count() == 1, 'F6 senza errori si esporta solo Bloom ≥ 3'); g.click('.fq-su'); via_avvisi(g); g.locator('.fq-esi .btn').click(); g.locator('.visore').wait_for(state='detached'); ok(g.locator('.visore').count() == 0, 'F6 «Fine» chiude come «Chiudi»')
    fai(g, 3, ()); g.wait_for_selector('.fq-esi .qz-solido'); ok('Tutto solido.' in esi(g), 'F6 tutto solido sta nell’esito', esi(g)); g.keyboard.press('Escape'); g.locator('.visore').wait_for(state='detached')
    # F8
    fai(g, 6, (0, 1, 2), cert=lambda i: 3 if i == 0 else 2); g.wait_for_selector('.rm-fq'); ramo(g, 'riv').click(); t = g.locator('.fq-lis:visible summary').all_inner_texts(); ok('Con la risposta giusta e la spiegazione' in g.inner_text('.fq-des') and ['ma sbagliata' in x for x in t] == [True, False, False], 'F8 errori misti: segnata solo l’illusione', t); g.click('.fq-su'); ok('1 illusione:' in esi(g), 'F8 al singolare', esi(g)); g.click('.visore-testa > .btn-testo'); g.locator('.visore').wait_for(state='detached')
    # F7
    fai(g, 6, (0, 1), misto=True); g.locator('.fq-sta .misto-riga', has_text='Padronanza').wait_for(); s = g.inner_text('.fq-sta'); ok('3,5 punti su 6. +1 giusta, −0,25 errata, 0 omessa.' in esi(g) and 'Per argomento' in s and '4 giuste, 2 errate, 0 omesse' in s and 'Padronanza aggiornata su' in s and [x.split(' / ')[0] for x in rami(g)] == ['Da rivedere', 'Rifai o cambia', 'Domande'], 'F7 esame: punti nell’esito, argomenti sotto, nessuna riga persa', [esi(g), s, rami(g)])
    ramo(g, 'rif').click(); t = g.locator('.fq-lis:visible .fq-r').all_inner_texts(); g.evaluate("() => { window.__c = 0; ComponiQuiz.avvia = async () => { __c++; }; }"); g.locator('.fq-r', has_text='Nuova combinazione').click(); ok(len(t) == 2 and g.evaluate('() => __c') == 1, 'F7 «Nuova combinazione» fa quello che fa oggi', t); g.context.close()
    # F10, F11
    male, viste = [], 0
    g = apri(); g.evaluate("() => Stato.salva({ ...imp(), aiutiVisti: ['quizstrumenti'] }, true)")
    for caso in (False, True):
        g.set_viewport_size({'width': 360, 'height': 780}); fai(g, 6, (0, 1), misto=caso); g.wait_for_selector('.rm-fq')
        if not caso: ramo(g, 'con').wait_for()
        for w, hh, sc in ((360, 780, 1), (360, 780, 1.3), (414, 896, 1.3), (820, 1180, 1.3), (1180, 820, 1)):
            for tema in ('chiaro', 'scuro'):
                g.set_viewport_size({'width': w, 'height': hh}); g.evaluate("([t, s]) => { Stato.salva({ ...imp(), tema: t, scala: s }); applicaTema(); }", [tema, sc]); via_avvisi(g)
                for k in ['', *(('riv', 'rif', 'dom') if caso else ('riv', 'con', 'dom'))]:
                    if k: ramo(g, k).click(); g.evaluate("() => document.querySelectorAll('.fq-l:not([hidden]) details').forEach(d => { d.open = true; })")
                    viste += 1; male += ['%d x%s %s %s: %s' % (w, sc, tema, k or 'mappa', x) for x in g.evaluate(MALE)]
                    if k and w < 760: g.click('.fq-su')
        if not caso:
            due = [g.locator('.fq-map').is_visible(), g.locator('.fq-des').is_visible(), tit(g), g.locator('.fq-su').is_visible(), g.locator('.rm-fq [aria-current]').get_attribute('data-v')]; ok(due == [True, True, 'Risultato', False, 'dom'], 'F11 schermo largo: mappa e livello insieme, il ramo aperto è segnato', due)
            g.set_viewport_size({'width': 360, 'height': 780}); g.wait_for_selector('.fq-su'); x = tit(g); ok(x == 'Domande' and not g.locator('.fq-map').is_visible(), 'F11 girando resta il livello aperto', x)
        g.click('.visore-testa > .btn-testo'); g.locator('.visore').wait_for(state='detached')
    ok(viste == 80 and not male, 'F10 %d schermate: 44 px, niente fuori, tagliato o che scorre di lato' % viste, [len(male), male[:12]])
    fai(g); g.wait_for_selector('.rm-fq'); g.evaluate("() => document.querySelector('.rm-fq [data-v=rif]').setAttribute('style', 'width:20px;height:20px;min-height:0;flex:none;padding:0')"); ok(any('piccolo' in x for x in g.evaluate(MALE)), 'F10 la misura vede un pulsante piccolo messo apposta')
    g.context.close()
    b.close()
print('TUTTO OK finequiz_rami' if not err else 'FALLITI: %d' % len(err)); sys.exit(1 if err else 0)
