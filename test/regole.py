# Test v0.25: regole che imparano (Quiz Studio Q4).
import json, subprocess, sys, time
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url   # U-121 (R15): porta scelta dal sistema (prima 8769 fissa), rete esterna chiudibile con IMC_RETE_CHIUSA=1
srv, BASE = servi()
errori = []
try:
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page(bypass_csp=True, viewport={'width': 390, 'height': 844}); chiudi_rete(pg.context)
        pg.add_init_script("try { localStorage.setItem('imc-quiz-modo','neuro') } catch (e) {}")   # Blocco 3: correzione immediata nel percorso Allenamento; certezza scelta prima della risposta.
        pg.on('pageerror', lambda e: errori.append(str(e)))
        pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_timeout(1500)
        pg.wait_for_function("() => !!trovaScheda('C-2.3.7-1')")
        # 18/12 (Fase 1): esercizi numerici generati tolti; restano avviso sulla domanda sbagliata, ordine «deboli-prima», JSON
        assert pg.evaluate("typeof EserciziGen") == 'undefined' and pg.evaluate("typeof Regole.sezioneTipici") == 'undefined'
        pg.evaluate("""async () => { const B = await Banca.carica(3); const d = B.domande.filter(x => x.sk === 'C-3.1.1-1')[5];
              Stato.salva({ id: 'sq-' + d.id, type: 'statq', updatedAt: 0, sk: d.sk, n: 2, ok: 0, ultima: '', esito: false }, true); window.__d5 = d.q; }""")
        pg.evaluate("Regole.sezioneAltro()")  # si costruisce senza errori
        pg.keyboard.press('Escape')  # chiude il foglio creato dal controllo prima dei clic reali nel quiz
        pg.evaluate("() => { const r = Regole.get(); Stato.salva({ id: 'regole-quiz', type: 'regole', updatedAt: 0, json: JSON.stringify({ ...r, ordineQuiz: 'deboli-prima' }) }, true); }")
        pg.evaluate("() => { const t = trovaScheda('C-3.1.1-1'); QuizApp.apri(t.pk, t.m, t.micro, t.s); }"); pg.wait_for_selector('.qz-domanda')
        assert pg.inner_text('.qz-domanda') == pg.evaluate("window.__d5"), 'la domanda sbagliata doveva venire prima'
        giusta = pg.evaluate("async () => { const B = await Banca.carica(3); return B.domande.filter(x => x.sk === 'C-3.1.1-1')[5].o[0]; }")
        pg.click('[data-cert="2"]')
        pg.evaluate("g => { const b = [...document.querySelectorAll('.qz-opz-b')].find(x => !x.textContent.includes(g)); b.click(); }", giusta)
        assert 'sbagliato questa domanda 3 volte' in pg.inner_text('.qz-avviso')
        # JSON rotto -> predefinite
        pg.evaluate("Stato.salva({ id: 'regole-quiz', type: 'regole', updatedAt: 0, json: '{rotto' }, true)")
        assert pg.evaluate("Regole.get().ordineQuiz") == 'scheda'
        assert not errori, errori
        print('TUTTO OK regole: avviso sulla domanda sbagliata, ordine, JSON; esercizi generati tolti')
        b.close()
finally:
    srv.shutdown()
