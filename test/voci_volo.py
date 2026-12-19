"""Cinque sintesi locali vere senza rete e lancio touch di Wind."""
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url, wind, chiudi_fogli
import re, time

server, base = servi()
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    ctx = browser.new_context(viewport={'width': 360, 'height': 740}, has_touch=True, is_mobile=True)
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page()
    pg.set_default_timeout(12000)
    errori = []
    pg.on('pageerror', lambda e: errori.append(str(e)))
    pg.add_init_script("""window.__mascotteAuto = true;
        localStorage.setItem('imc-onboarding-saltato','1');
        window.__audio = []; window.__cloud = 0;
        window.claude = {use: async c => c === 'tts' ? {speak:async()=>__cloud++,stop:()=>{}} : null};
        const start = AudioBufferSourceNode.prototype.start;
        AudioBufferSourceNode.prototype.start = function(...args) {
          if (this.buffer?.sampleRate === 22050 && this.buffer.length > 2000) {
            const pcm = this.buffer.getChannelData(0);
            __audio.push([pcm.reduce((n,x,i)=>n+(x>0 && pcm[i-1]<0),0),pcm.some(x=>Math.abs(x)>.01)]);
          }
          return start.apply(this,args);
        };""")
    pg.goto(ruolo_url(base + 'index.html', 'ospite'))
    pg.wait_for_selector('.tabbar')
    pg.evaluate("async () => {await navigator.serviceWorker.register('sw.js'); await navigator.serviceWorker.ready}")
    pg.wait_for_function("() => !!navigator.serviceWorker.controller")
    ctx.set_offline(True)
    pg.reload()
    pg.wait_for_selector('.tabbar')
    pg.evaluate("UI.altroSez = 'aspetto'; vai('altro')")
    pg.get_by_role('button', name=re.compile('^Suoni e voce: ')).tap(); pg.locator('.foglio button', has_text='Scegli e prova').tap()   # 19/12: dentro il foglio «Suoni e voce»
    scelta = pg.get_by_label('Voce per Ascolta')
    scelta.wait_for()
    # 19/12 (instabile in CI): la tendina ha Automatica + le voci del dispositivo + le 5 eSpeak e si ridisegna a «voiceschanged»,
    # che Chrome manda dopo (07-vocilocali.ts). Contare tutte le opzioni (== 6) dipendeva dalle voci del runner e dal momento:
    # si contano le due parti che non dipendono dalla macchina.
    espeak = scelta.locator('optgroup[label="eSpeak, sempre senza rete"] option')
    assert scelta.locator('option[value=""]').count() == 1 and espeak.count() == 5, (scelta.locator('option[value=""]').count(), espeak.all_inner_texts())
    for i, v in enumerate(['f2', 'f3', 'f5', 'm1', 'm3']):
        scelta.select_option(v)
        pg.get_by_text('Prova la voce', exact=True).tap()
        pg.wait_for_function('n => __audio.length > n', arg=i)
        pg.get_by_text('Ferma', exact=True).tap()
    dati = pg.evaluate('__audio')
    assert len(set(n for n, ok in dati if ok)) == 5, dati
    chiudi_fogli(pg)   # 19/12: la voce si apre sopra il foglio «Suoni e voce»
    assert pg.evaluate("localStorage.getItem('imc-voce-locale')") == 'm3'
    pg.evaluate("""async () => {
        await caricaChunk('voce-studio.js',()=>typeof VoceStudio!=='undefined');
        void VoceStudio.dici(['What is the name of the book?']); }""")
    pg.wait_for_function('() => __audio.length === 6')
    pg.evaluate('VoceStudio.ferma()')
    assert pg.evaluate('__cloud') == 0
    # 18/12 (Fase 1): Wind sta nei visori (lettore, quiz, lezione); lì restano lancio e urto. Vento e Rimbalzo arrivano col tasto
    wind = wind(pg)
    pg.wait_for_function("() => typeof Rimbalzo !== 'undefined'")
    pg.evaluate("""async () => {
        await caricaChunk('suoni.js',()=>typeof Suoni!=='undefined');
        window.__toni=0; const c=Tocco.contesto(), nota=c.createOscillator.bind(c);
        c.createOscillator=()=>{__toni++;return nota()};
    }""")
    cdp = ctx.new_cdp_session(pg)

    def lancia():
        box = wind.bounding_box()
        x, y = box['x']+26, box['y']+26
        verso = -1 if x > 180 else 1
        t = time.time()-.1
        for i in range(5):
            cdp.send('Input.dispatchTouchEvent', {'type': 'touchMove' if i else 'touchStart',
                     'touchPoints': [{'x': x+verso*i*27, 'y': y}], 'timestamp': t+i*.012})
        cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': [], 'timestamp': t+.05})
        return x + verso*108 - 26

    lancia()
    wind.locator('.scintille').first.wait_for(state='attached')
    assert wind.locator('.uccello').count() == 3 and wind.locator('.stordito .m-l').count() == 2
    assert pg.evaluate('__toni') >= 2
    wind.locator('.stordito').wait_for(state='detached')
    assert not wind.locator('.scintille').count()
    box = wind.bounding_box()
    assert 8 <= box['x'] <= 300 and 8 <= box['y'] <= 680, box
    assert abs(pg.evaluate("JSON.parse(localStorage.getItem('imc-wind-lettore'))[0]") * 292 + 8 - box['x']) < 1
    pg.evaluate("imp().suono='no';window.__toni=0")
    lancia()
    wind.locator('.stordito').wait_for(state='attached')
    assert pg.evaluate('__toni') == 0
    pg.emulate_media(reduced_motion='reduce')
    wind.locator('.stordito').wait_for(state='detached')
    x = lancia()
    assert abs(wind.bounding_box()['x'] - x) < 2 and not wind.locator('.stordito').count()
    assert not pg.locator('.masc-chat,.lungo-menu').count() and not errori, errori
    browser.close()
server.shutdown()
print('TUTTO OK — 5 voci offline, Ascolta, lancio, urto, suono, posizione e movimento ridotto')
