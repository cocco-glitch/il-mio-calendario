# Test v0.21: riquadro «✨ Spiegazione AI» nei quiz aperti dall'app (Groq simulato, quiz inventato, orologio finto: l'app accetta una richiesta AI ogni 2 s).
import json, os, sys
from playwright.sync_api import sync_playwright

import comune_quiz
quiz = comune_quiz.crea()   # 26/12: prima un file di una vecchia macchina, e senza si saltava
APP = 'file://' + os.path.abspath('dist/anteprima.html')
chiamate = []
errori = []

def groq(route):
    if route.request.method == 'GET':   # v0.46: elenco modelli (GET /models) → vuoto, si usano i modelli di riserva
        route.fulfill(status=200, body='{"data":[]}', headers={'content-type': 'application/json', 'access-control-allow-origin': '*'}); return
    body = json.loads(route.request.post_data or '{}')
    chiamate.append(body)
    if body['model'] == 'openai/gpt-oss-120b' and len(chiamate) == 3:
        route.fulfill(status=429, body=json.dumps({'error': {'message': 'rate limit'}}), headers={'content-type': 'application/json', 'access-control-allow-origin': '*'})
        return
    route.fulfill(status=200, body=json.dumps({'choices': [{'message': {'content': '**Spiegazione** di prova (' + body['model'] + ')'}}]}),
                  headers={'content-type': 'application/json', 'access-control-allow-origin': '*'})

with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page()
    pg.on('pageerror', lambda e: errori.append(str(e)))
    pg.route('https://api.groq.com/**', groq)
    pg.clock.install(); pg.goto(APP); pg.wait_for_function("() => typeof Spiega !== 'undefined' && typeof Cattura !== 'undefined' && !!document.querySelector('.tabbar')")
    pg.evaluate("localStorage.setItem('imc-groq-chiave','gsk_test')")
    pg.evaluate("""q => { const f=iframeQuiz('iframe.visore-frame', { sandbox: 'allow-scripts allow-popups allow-forms allow-modals' }, Spiega.inietta(Cattura.inietta(q)));   // R6 U-040
      f.style.cssText='width:800px;height:900px'; document.body.appendChild(f); }""", quiz)
    pg.frame_locator('iframe.visore-frame').locator('.opt').first.wait_for(); fr = pg.frames[1]
    def rispondi(giusta):
        d = comune_quiz.di(fr.inner_text('.question')); voluta = d['giusta'] if giusta else d['sbagliate'][0]
        if d['t'] == 'fill': fr.fill('#ans', voluta); fr.click('#fillform button[type=submit]')
        else: fr.locator('.opt').filter(has_text=voluta).click()
        return d
    def chiedi(b, atteso):
        """Tocca un pulsante del riquadro e aspetta il testo. Prima l'orologio va avanti di 2,1 s, come chi legge."""
        pg.clock.fast_forward(2100); fr.click('.ai-box button' + b); fr.wait_for_function("t => { const o = document.querySelector('.ai-box .ai-out'); return !/Genero/.test(o.textContent) && o.textContent.includes(t); }", arg=atteso, timeout=8000)
    assert fr.query_selector('.ai-box') is None, 'riquadro prima della risposta'
    rispondi(False); fr.wait_for_selector('#why')
    assert fr.query_selector('.ai-box'), 'manca il riquadro dopo la risposta'
    chiedi('[data-l=breve]', 'Spiegazione')
    t = fr.inner_text('.ai-box')
    assert 'Spiegazione di prova (openai/gpt-oss-120b)' in t and '**' not in t, t
    u = chiamate[0]['messages'][1]['content']
    assert 'Lo studente ha risposto' in u and 'Testo di riferimento' in u and 'Opzioni:' in u, u
    assert fr.query_selector('#expl') is None, 'il riquadro Spiegazione doveva restare chiuso'
    # seconda volta: dalla memoria, nessuna nuova chiamata
    n = len(chiamate)
    chiedi('[data-l=media]', 'Spiegazione'); chiedi('[data-l=breve]', 'salvata')
    assert len(chiamate) == n + 1, ('cache non usata', len(chiamate))
    assert 'salvata' in fr.inner_text('.ai-box')
    # rigenera con limite raggiunto sul principale -> riserva
    chiedi('[data-f]', 'gpt-oss-20b')
    assert 'openai/gpt-oss-20b' in fr.inner_text('.ai-box'), fr.inner_text('.ai-box')   # v0.46+: riserva Groq = gpt-oss-20b
    rec = pg.evaluate("Stato.tutti('spiegazione').length")
    assert rec == 2, rec
    # domanda successiva: riquadro nuovo e vuoto
    fr.click('#next'); rispondi(True); fr.wait_for_selector('.ai-box')
    assert fr.inner_text('.ai-box .ai-out').strip() == ''
    # completamento (fill): ultima domanda
    for _ in range(30):
        if fr.query_selector('#ans'): break
        fr.click('#next')
    d = rispondi(False); fr.wait_for_selector('.ai-box'); chiedi('[data-l=breve]', 'Spiegazione')
    u = chiamate[-1]['messages'][1]['content']
    assert 'Risposta corretta: ' + d['giusta'] in u and 'Lo studente ha risposto: ' + d['sbagliate'][0] in u, u
    # sezione in Altro
    assert pg.evaluate("Spiega.sezione().textContent.includes('Chiave Groq')")
    assert not errori, errori
    print('TUTTO OK spiegazioni AI: riquadro, cache, riserva, completamento')
    b.close()
