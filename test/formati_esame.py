"""A163–A165. Simulazioni native su una banca sintetica, senza provider."""
import functools
import http.server
import os
import re
import threading

from playwright.sync_api import sync_playwright
from comune import ruolo_url   # K-12: proprietario locale esplicito (?ruolo=owner)


root = os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')
handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=root)
server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler)
server.RequestHandlerClass.log_message = lambda *_: None
threading.Thread(target=server.serve_forever, daemon=True).start()


def configura(pg, formato):
    pg.evaluate("ComponiQuiz.apri({tipo:'cumulativo', esame:true, minuti:0, n:3, titolo:'Prova formati'})")
    pg.get_by_role('button', name=formato, exact=True).click()
    pg.get_by_role('button', name='Inizia il quiz').click()
    pg.locator('.qz-domanda').wait_for()


def prepara(pg):
    pg.wait_for_function("() => (!!trovaScheda('C-3.1.1-1'))")
    pg.evaluate("""async () => {
      const sk = 'C-3.1.1-1';
      Studio.segna(sk, {fatta:true});
      const genera = (concetto, i) => [1, 2].flatMap(n => [
        {id:`orale-${i}-${n}`, sk, t:'risposta_aperta_rubrica', lv:'Applicativo', concetto,
          q:`Orale ${concetto} ${n}`, rubricaPunti:[concetto], show:concetto, e:concetto},
        {id:`scritta-${i}-${n}`, sk, t:'fill', lv:'Problema', concetto,
          q:`Scritta ${concetto} ${n}`, a:['42'], show:'42', e:'Calcolo di prova'}]);
      Banca.scheda = async (pk, m, micro, s) => ({domande:s.id===sk ? ['Orbitali','Legami','Ioni'].flatMap(genera) : [], focus:'Orbitali, Legami, Ioni', immagini:{}, fonte:'prova'});
      await caricaMotoreStudio();
    }""")


try:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={'width': 360, 'height': 800}, bypass_csp=True, service_workers='block')
        richieste, errori = [], []
        ctx.route(re.compile(r'https://(drive\.googleapis\.com|api\.groq\.com|generativelanguage\.googleapis\.com|api\.cohere\.com|api\.xkiro\.com|router\.requesty\.ai)/'),
                  lambda r: (richieste.append(r.request.url), r.abort()))
        pg = ctx.new_page()
        pg.on('pageerror', lambda e: errori.append(str(e)))
        pg.goto(ruolo_url('http://127.0.0.1:%s/index.html' % server.server_port, 'owner'))
        prepara(pg)

        configura(pg, 'Orale')
        assert pg.locator('.qz-domanda').inner_text().startswith('Orale')
        pg.get_by_text('Rubrica alla consegna.', exact=False).wait_for()
        pg.locator('#qz-ans').fill('Orbitali, legami e ioni')
        assert pg.locator('.qz-voto').count() == 0
        pg.locator('[data-az=avanti]').click()
        pg.locator('[data-az=avanti]').click()
        pg.locator('[data-az=avanti]').click()
        pg.get_by_role('button', name='Vedi il risultato', exact=True).last.click()
        pg.get_by_role('group', name='Conferma il voto').wait_for()
        pg.locator('[data-voto="1"]').click()
        pg.locator('.qz-punti').wait_for()
        assert '1' == pg.locator('.qz-punti').evaluate('(e)=>e.firstChild.textContent')
        print('  ok  A164 orale con autovalutazione dopo la consegna')

        prima = pg.evaluate("Stato.tutti('quizsessione').find(r=>r.info?.misto?.formato==='orale').dati.domande.map(d=>d.id)")
        pg.get_by_role('button', name='Nuova combinazione').click()
        pg.wait_for_function("prima => Stato.tutti('quizsessione').some(r=>r.info?.misto?.formato==='orale' && !r.stato.finito && r.dati.domande.every(d=>!prima.includes(d.id)))", arg=prima)
        assert pg.locator('.qz-punti').count() == 0
        print('  ok  A163 nuova combinazione con tre domande diverse')
        pg.locator('.visore-testa').get_by_role('button', name='Chiudi', exact=True).click()

        configura(pg, 'Scritta')
        assert pg.locator('.qz-domanda').inner_text().startswith('Scritta')
        pg.get_by_role('button', name='Svolgimento', exact=True).click()
        pg.get_by_label('Passaggi dello svolgimento').fill('6 × 7 = 42')
        pg.get_by_role('button', name='Chiudi pannello').click()
        pg.locator('#qz-ans').fill('42')
        pg.evaluate('Stato.scritto()')
        pg.reload()
        pg.get_by_role('button', name='Riprendi quiz', exact=False).click()
        pg.get_by_role('button', name='Svolgimento', exact=True).click()
        assert pg.get_by_label('Passaggi dello svolgimento').input_value() == '6 × 7 = 42'
        pg.get_by_role('button', name='Chiudi pannello').click()
        assert pg.locator('#qz-ans').input_value() == '42'
        for larghezza in (360, 768, 1280):
            pg.set_viewport_size({'width': larghezza, 'height': 800})
            assert pg.evaluate('document.documentElement.scrollWidth <= innerWidth')
        pg.locator('.visore-testa').get_by_role('button', name='Chiudi', exact=True).click()
        prepara(pg)
        pg.evaluate("ComponiQuiz.apri({tipo:'cumulativo', n:5})")
        pg.get_by_label('Step del quiz', exact=True).select_option('C3.1')
        pg.get_by_label('Micro-step del quiz', exact=True).select_option('3.1.1')
        assert not pg.get_by_text('Una domanda per concetto', exact=False).is_visible()
        pg.get_by_role('button', name='Inizia il quiz').click()
        pg.locator('.qz-domanda').wait_for()
        assert pg.locator('.qz-metro span').count() == 5, 'B533: quantità esatta richiesta dal micro-step'
        pg.wait_for_function("() => (Stato.tutti('quizsessione').some(r=>!r.stato.finito && r.dati.domande.length===5 && r.dati.domande.every(d=>d.sk.startsWith('C-3.1.1-'))))")
        print('  ok  B533: step e micro-step scelti manualmente, esattamente 5 domande nello stesso ambito')
        pg.locator('.visore-testa').get_by_role('button', name='Chiudi', exact=True).click()
        pg.evaluate("ComponiQuiz.apri({tipo:'cumulativo', step:'C3.1', micro:'3.1.1', n:13})")
        pg.get_by_role('button', name='Inizia il quiz').click()
        pg.get_by_text('Disponibili 12 domande su 13.', exact=False).wait_for()
        pg.locator('.qz-metro span').last.wait_for()
        assert pg.locator('.qz-metro span').count() == 12
        print('  ok  B533: carenza dichiarata e nessuna domanda inventata')
        assert not richieste and not errori, (richieste, errori)
        browser.close()
        print('  ok  A165 svolgimento e risposta separati, ripresi a 360/768/1280 px')
finally:
    server.shutdown()
print('TUTTO OK formati_esame')
