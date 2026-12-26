# Test v0.23: editor delle domande (Quiz Studio Q2).
import json, subprocess, sys, time
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url   # U-121 (R15): porta scelta dal sistema (prima 8767 fissa), rete esterna chiudibile con IMC_RETE_CHIUSA=1
srv, BASE = servi()
errori = []
try:
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page(bypass_csp=True, viewport={'width': 390, 'height': 844}); chiudi_rete(pg.context)
        pg.add_init_script("try { localStorage.setItem('imc-quiz-modo','neuro') } catch (e) {}")   # Blocco 3: correzione immediata nel percorso Allenamento; certezza scelta prima della risposta.
        pg.on('pageerror', lambda e: errori.append(str(e)))
        pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_timeout(1500)
        apri = "() => { const t = trovaScheda('C-3.1.1-1'); QuizApp.apri(t.pk, t.m, t.micro, t.s); }"
        pg.evaluate(apri); pg.wait_for_selector('.qz-domanda')
        orig = pg.inner_text('.qz-domanda')
        # modifica testo e risposta corretta. 22/12 (sì dell'utente): l'editor mostra la risposta, quindi prima di rispondere avvisa e annulla la domanda
        pg.click('[data-az=modifica]'); pg.wait_for_selector('.qz-chiede'); assert pg.locator('.foglio').count() == 0, 'editor aperto senza avviso'
        pg.click('.qz-chiede [data-az=fontisi]'); pg.wait_for_selector('.foglio')
        pg.fill('.foglio textarea >> nth=0', 'Domanda modificata da me?')
        pg.fill('.ed-opz input >> nth=0', 'Corretta nuova')
        pg.click('.foglio .btn-testo.forte'); pg.wait_for_timeout(300)
        assert pg.inner_text('.qz-domanda') == 'Domanda modificata da me?'
        assert 'modificata' in pg.inner_text('.qz-carta').lower()
        assert pg.locator('.qz-nulla').count() == 1, 'modificata prima di rispondere: la domanda è annullata'
        r = pg.evaluate("Stato.tutti('modq')")
        assert len(r) == 1 and r[0]['campi']['q'] == 'Domanda modificata da me?' and r[0]['originale']['q'] == orig, r
        # riapro: la modifica resta
        pg.click('.visore-testa button:has-text("Chiudi")'); pg.wait_for_timeout(200)
        pg.evaluate("document.querySelectorAll('.foglio-sfondo').forEach(x=>x.remove())")
        pg.evaluate(apri); pg.wait_for_selector('.qz-domanda')
        assert pg.inner_text('.qz-domanda') == 'Domanda modificata da me?'
        assert pg.locator('.qz-nulla').count() == 1, 'ripresa: resta annullata'
        # in un quiz nuovo la domanda modificata si risponde, e vale la risposta corretta nuova
        pg.click('.visore-testa button:has-text("Chiudi")'); pg.wait_for_function("() => !document.querySelector('.qz-domanda')")
        pg.evaluate("() => { document.querySelectorAll('.foglio-sfondo').forEach(x => x.remove()); Stato.tutti('quizsessione').forEach(s => Stato.elimina(s.id)); }")
        pg.evaluate(apri); pg.wait_for_selector('[data-cert="2"]'); assert pg.inner_text('.qz-domanda') == 'Domanda modificata da me?'
        pg.click('[data-cert="2"]')
        pg.evaluate("""() => { const b=[...document.querySelectorAll('.qz-opz-b')].find(x=>x.textContent.includes('Corretta nuova')); b.click(); }""")
        assert 'Corretto.' in pg.inner_text('#qz-why')
        # validazione: opzioni uguali
        pg.click('[data-az=modifica]'); pg.wait_for_selector('.foglio')
        pg.fill('.ed-opz input >> nth=1', 'Corretta nuova')
        assert 'uguali' in pg.inner_text('.foglio')
        pg.click('.foglio .btn-testo.forte'); pg.wait_for_timeout(200)
        assert pg.locator('.foglio').count() == 1, 'non doveva salvare'
        # ripristina originale
        pg.click('text=Ripristina originale'); pg.wait_for_timeout(300)
        assert pg.inner_text('.qz-domanda') == orig, pg.inner_text('.qz-domanda')
        assert all(x.get('deleted') for x in pg.evaluate("Stato.tutti('modq')")) or pg.evaluate("Stato.tutti('modq').length") == 0
        # nascondi
        n0 = pg.locator('.qz-metro span').count()
        pg.click('[data-az=modifica]'); pg.click('text=Nascondi domanda'); pg.wait_for_timeout(200)
        pg.click('.dialogo-sfondo button:has-text("Nascondi")'); pg.wait_for_timeout(300)
        assert pg.locator('.qz-metro span').count() == n0 - 1
        # risultato: ripristina nascoste + nuova domanda
        pg.evaluate("""() => { for (let i=0;i<30;i++){ const a=document.querySelector('[data-az=avanti]'); if(!a) break; if(a.textContent.includes('risultato')){a.click();break} a.click(); } }""")
        pg.wait_for_timeout(300)
        if pg.locator('.dialogo-sfondo').count(): pg.click('.dialogo-sfondo button:has-text("Vedi il risultato")')
        pg.wait_for_selector('.qz-punti')
        assert 'Ripristina le domande nascoste (1)' in pg.inner_text('.qz-carta')
        pg.click('[data-az=nuova]'); pg.wait_for_selector('.foglio')
        pg.select_option('.foglio select >> nth=0', 'fill')
        pg.fill('.foglio textarea >> nth=0', 'Il simbolo della mole è ……')
        pg.fill('.foglio input[placeholder^="Risposte"]', 'mol')
        pg.click('.foglio .btn-testo.forte'); pg.wait_for_timeout(300)
        pg.click('[data-az=ripristina]'); pg.wait_for_timeout(200)
        pg.click('[data-az=tutto]'); pg.wait_for_timeout(300)
        assert pg.locator('.qz-metro span').count() == n0 + 1, pg.locator('.qz-metro span').count()   # 17 + nuova + ripristinata: l'avviso dice «rifai il quiz per vederle» (25/12)
        pg.click('.visore-testa button:has-text("Chiudi")'); pg.wait_for_timeout(200); pg.evaluate("document.querySelectorAll('.foglio-sfondo').forEach(x=>x.remove())")
        pg.evaluate(apri); pg.wait_for_selector('.qz-domanda')
        assert pg.locator('.qz-metro span').count() == n0 + 1      # + ripristinata
        assert not errori, errori
        print('TUTTO OK editor: modifica, validazione, ripristino, nascondi, nuova domanda')
        b.close()
finally:
    srv.shutdown()
