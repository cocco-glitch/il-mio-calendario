"""Lezione ad alta voce, due cose insieme (24/12/2026, revisione 3.3: le ultime voci mai provate degli elenchi di F e D).
- B7 voce cambiata mentre si sente la rispiegazione di un errore: a foglio aperto tace; chiuso, riparte dallo stesso paragrafo della rispiegazione con la voce nuova;
  poi il concetto riprende da dove era, con la voce nuova, e la rispiegazione non si rilegge. In pausa resta in pausa.
- 17 × 30 figura del libro aperta grande mentre la voce legge, telefono e iPad girati e rigirati: la lettura non si interrompe, figura e «chiudi» restano nello schermo,
  chiusa la figura il paragrafo che si sente si vede.
- 30 girato mentre legge, senza figura: il paragrafo che si sente torna subito nello schermo (prima restava sotto fino al paragrafo dopo); in pausa la pagina non si muove da sé.
- D8 aspetto di Wind cambiato da un altro dispositivo mentre legge: Wind al leggio si veste, la voce non si interrompe.
- 33 solo tastiera: Tab raggiunge ogni comando della voce, il fuoco si vede e non si perde dopo l'uso; Invio, Spazio, frecce, Home e Fine.
- 34 300 paragrafi di fila: memoria, nodi, ascoltatori e timer non crescono; chiusa la lezione i timer della voce non ci sono più.
- 17 × 12 voce cambiata, poi figura aperta e chiusa mentre legge quella nuova: nessuna lettura in più. Con la figura aperta il tasto della voce non si raggiunge.
Voce e AI simulate (i finti di lezione_rispiega_voce.py: la voce avanza solo con __passo), Chromium 360×780 su dist-artefatto."""
import os, re
_p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lezione_rispiega_voce.py')
exec(open(_p, encoding='utf-8').read().split('with sync_playwright() as pw:')[0].replace('__file__', '_p'))
PAUSA = '.lz-voce [data-az="pausa"]'
def fermo(pg): pg.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
def arriva(pg, js, m):
    try: aspetta(pg, js, 5000); ok(pg.evaluate(js), m)
    except Exception: ok(False, m + ' — ' + str(pg.evaluate("() => [document.querySelector('.lz-voce [data-az=pausa]')?.textContent, __s.letture.map(l => l.r.map(x => x.id + ':' + x.voice + ':' + x.text.slice(0, 14)))]")))
def lezione(b, wind=False, prima='0'):
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    for x in (SAMPLE, TTS, prima, "localStorage.setItem('imc-mascotte', '1')" if wind else MASCOTTE_SPENTA): ctx.add_init_script(x)
    pg = ctx.new_page(); pg.errori = []; pg.on('pageerror', lambda e: pg.errori.append(str(e)))
    pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar'); pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
    pg.evaluate(LIBRO, ['lz-bio', 'Fisiologia', 'Fisiologia', BIO])
    pg.evaluate("() => caricaChunk('lezione.js', () => typeof Lezione !== 'undefined').then(() => { localStorage.setItem('imc-ascolta', '1'); Lezione.apri('lz-bio', [1, 2, 3], { titolo: 'Membrana', concetti: ['potenziale di membrana', 'pompa sodio potassio'] }); })")
    pg.wait_for_selector('.lz-dom .lz-q', timeout=15000); aspetta(pg, "() => !!document.querySelector('.lz-voce')"); pg.evaluate("() => __accendi()"); aspetta(pg, "() => __s.letture.length === 1 && __tts.active()")
    pg.evaluate("() => __passo()"); aspetta(pg, "() => (document.querySelector('.lz-testo p.ora') || {}).textContent?.startsWith('Il potenziale')"); return ctx, pg
_f = open(os.path.join(os.path.dirname(_p), 'lezione_ferma.py'), encoding='utf-8').read(); _q = os.path.join(os.path.dirname(_p), 'lezione_figure.py')
ns = {}; exec(re.search(r"^def pdf\(.*?(?=^SAMPLE = )", open(_q, encoding='utf-8').read(), re.S | re.M).group(0), ns)
FIG = eval(re.search(r'^FIG = (""".*?""")', _f, re.S | re.M).group(1))
LIBRO_FIG = eval(re.search(r'^LIBRO_FIG = (""".*?""")', _f, re.S | re.M).group(1))
def foglio(pg):
    pg.locator('[data-az="ascolta"]').click(button='right'); voce = pg.locator('.lungo-menu').get_by_text('Scegli la voce')
    pg.wait_for_function("() => performance.now() - lungoAppena > 600"); voce.click(); s = pg.get_by_label('Voce per Ascolta'); s.wait_for(timeout=8000); return s
def chiudi(pg): pg.locator('.foglio').get_by_role('button', name=re.compile('^(Chiudi|Annulla)$')).first.click(); pg.wait_for_selector('.foglio-sfondo', state='detached')

def grande(pg):
    """Il nome della figura la apre sotto la frase (a schermo girato quella aperta dalla voce si è chiusa); toccata lì, si apre grande."""
    pg.locator('.lz-rim').first.click(); pg.wait_for_selector('.lz-apre').click(); pg.wait_for_selector('.fig-zoom img')
with sync_playwright() as pw:
    b = pw.chromium.launch()
    for pausa in (False, True):
        n = 'B7 in pausa' if pausa else 'B7'
        ctx, pg = lezione(b); pg.locator('.lz-dom .lz-q').nth(0).locator('.qz-opz-b', has_text='Dal colore').click(); aspetta(pg, "() => __s.letture.length === 2 && __tts.active()", 15000)
        aspetta(pg, ORA + ".startsWith('Immagina')"); pg.evaluate("() => __passo()"); aspetta(pg, ORA + ".startsWith('Se gli ioni')")
        if pausa: pg.locator(PAUSA).click(); aspetta(pg, "() => __s.ev.includes('pause')")
        foglio(pg).select_option('airy'); ok(pg.evaluate("() => !__tts.active() && __s.letture.length === 2"), n + ' a foglio aperto tace'); chiudi(pg)
        if pausa:
            fermo(pg); ok(nlet(pg) == 2 and pg.locator(PAUSA).inner_text() == 'Riprendi', n + ' chiuso il foglio resta in pausa'); pg.locator(PAUSA).click()
        arriva(pg, "() => __s.letture.length === 3 && __tts.active()", n + ' riparte con una lettura sola'); r = ult(pg)
        ok(r[0]['text'].startswith('Se gli ioni') and all(x['voice'] == 'airy' for x in r), n + ' dallo stesso paragrafo della rispiegazione, con la voce nuova (%s)' % [(x['id'], x['voice'], x['text'][:20]) for x in r])
        arriva(pg, ORA + ".startsWith('Se gli ioni')", n + ' a schermo è evidenziato quel paragrafo'); pg.evaluate("() => __passo()")
        arriva(pg, "() => __s.letture.length === 4 && __tts.active()", n + ' finita la rispiegazione riprende il concetto'); r = ult(pg)
        ok(r[0]['text'].startswith('Il potenziale a riposo') and all(x['voice'] == 'airy' for x in r) and not any('stanze' in x['text'] or 'Se gli ioni' in x['text'] for x in r), n + ' dal paragrafo interrotto, voce nuova, senza rileggere la rispiegazione (%s)' % [(x['id'], x['voice'], x['text'][:20]) for x in r])
        ok(pg.locator(PAUSA).inner_text() == 'Pausa' and pg.evaluate("() => __rip") == 1 and not pg.errori, n + ' il tasto dice «Pausa», una sola rispiegazione chiesta, nessun errore %s' % pg.errori[:2]); ctx.close()
    # 30 senza figure: il paragrafo che si sente, a schermo girato e raddrizzato; in pausa la pagina non si muove
    VEDE = "() => { const r = document.querySelector('.lz-testo p.ora')?.getBoundingClientRect(); return !!r && r.top >= 0 && r.bottom <= innerHeight + 1; }"
    CONTA = "() => { window.__sc = 0; const f = Element.prototype.scrollIntoView; Element.prototype.scrollIntoView = function (...a) { __sc++; return f.apply(this, a); }; }"
    FERMA = "() => [__s.letture.length, __s.ev.length]"; P0, P1 = ("() => !!document.querySelector('.lz-testo p.ora')?.textContent.startsWith('%s')" % x for x in ('Il potenziale', 'I canali'))
    def gira(pg, w, h): pg.set_viewport_size({'width': w, 'height': h}); pg.wait_for_function("w => innerWidth === w", arg=w); fermo(pg)
    ctx, pg = lezione(b)
    for k in ('primo', 'secondo'):
        gira(pg, 780, 360); ok(pg.evaluate(VEDE), '30 senza figure, %s paragrafo: girato resta nello schermo' % k); gira(pg, 360, 780); ok(pg.evaluate(VEDE), '30 senza figure, %s paragrafo: raddrizzato anche' % k)
        if k == 'primo': pg.evaluate("() => __passo()"); aspetta(pg, P1)
    pg.locator(PAUSA).click(); fermo(pg); pg.evaluate(CONTA); gira(pg, 780, 360); ok(pg.evaluate("() => __sc") == 0, '30 senza figure, in pausa: la pagina non si muove da sé')
    ok(nlet(pg) == 1 and not pg.errori, '30 senza figure: una lettura sola, nessun errore %s' % pg.errori[:2]); ctx.close()
    # D8
    ctx, pg = lezione(b, wind=True); aspetta(pg, "() => !!document.querySelector('.lz-voce > .masc-tasto .lg')"); n = pg.evaluate(FERMA); prima = pg.evaluate("() => document.querySelector('.lz-voce .masc').innerHTML")
    pg.evaluate("() => { Stato.unisci([{ ...structuredClone(imp()), updatedAt: Date.now() + 60000, aspettoWind: { stile: 'Pixel', testa: 'Laurea' } }]); }")
    pg.wait_for_function("x => typeof WindAspetto !== 'undefined' && document.querySelector('.lz-voce .masc').innerHTML !== x", arg=prima, timeout=8000); ok(pg.locator('.lz-voce .lg').count() == 1, 'D8 aspetto da un altro dispositivo: Wind si veste e resta un leggio solo')
    ok(pg.evaluate(FERMA) == n and pg.evaluate("() => __tts.active()") and pg.evaluate(P0), 'D8 la voce non si interrompe e resta sul suo paragrafo')
    pg.evaluate("() => __passo()"); arriva(pg, P1, 'D8 la lettura va avanti'); ok(not pg.errori, 'D8 nessun errore %s' % pg.errori[:2]); ctx.close()
    # 33
    ctx, pg = lezione(b); CHI = "() => { const e = document.activeElement, c = getComputedStyle(e); return [e.dataset.az || e.getAttribute('role') || '', c.outlineStyle !== 'none' && parseFloat(c.outlineWidth) >= 2]; }"; giro = []
    pg.evaluate("() => document.querySelector('.lz').closest('dialog').focus()")
    for _ in range(12): pg.keyboard.press('Tab'); giro.append(pg.evaluate(CHI))
    voluti = ['indietro', 'pausa', 'avanti', 'ritmo', 'slider', 'ascolta']; ok([x for x, _ in giro if x in voluti] == voluti and all(v for x, v in giro if x in voluti), '33 Tab raggiunge tutti i comandi in ordine, col fuoco visibile (%s)' % [x for x, _ in giro if x])
    def su(az): pg.locator('.lz-traccia' if az == 'slider' else '[data-az="%s"]' % az).focus()
    def resta(az): return pg.evaluate(CHI) == [az, True]
    su('pausa'); pg.keyboard.press('Space'); fermo(pg); ok(pg.locator(PAUSA).inner_text() == 'Riprendi' and resta('pausa'), '33 Spazio mette in pausa, il fuoco resta'); pg.keyboard.press('Enter'); fermo(pg); ok(pg.locator(PAUSA).inner_text() == 'Pausa' and resta('pausa'), '33 Invio riprende')
    for az, tasto, js, m in (('avanti', 'Enter', P1, '«avanti»'), ('indietro', 'Space', P0, '«indietro»'), ('slider', 'ArrowRight', P1, 'freccia destra'), ('slider', 'ArrowLeft', P0, 'freccia sinistra'), ('slider', 'End', P1, 'Fine'), ('slider', 'Home', P0, 'Home')):
        su(az); pg.keyboard.press(tasto); arriva(pg, js, '33 %s sposta la lettura' % m); ok(resta(az), '33 %s: il fuoco resta' % m)
    v = pg.locator('[data-az="ritmo"]').inner_text(); su('ritmo'); pg.keyboard.press('Enter'); fermo(pg); ok(pg.locator('[data-az="ritmo"]').inner_text() != v and resta('ritmo'), '33 la velocità cambia, il fuoco resta')
    su('ascolta'); pg.keyboard.press('Enter'); fermo(pg); ok(pg.locator('.lz-voce').count() == 0 and resta('ascolta') and not pg.evaluate("() => __tts.active()"), '33 la voce si spegne, il fuoco resta'); pg.keyboard.press('Enter'); arriva(pg, P0, '33 si riaccende dallo stesso paragrafo'); ok(not pg.errori, '33 nessun errore %s' % pg.errori[:2]); ctx.close()
    # 34
    b2 = pw.chromium.launch(args=['--js-flags=--expose-gc']); VIVI = "(() => { const V = window.__vivi = new Set(), si = setInterval, ci = clearInterval; window.setInterval = (...a) => { const k = si(...a); V.add(k); return k; }; window.clearInterval = k => { V.delete(k); ci(k); }; })()"
    ctx, pg = lezione(b2, prima=VIVI); cdp = ctx.new_cdp_session(pg); cdp.send('Performance.enable')
    def misura(): pg.evaluate("() => { gc(); gc(); }"); m = {x['name']: x['value'] for x in cdp.send('Performance.getMetrics')['metrics']}; return round(m['JSHeapUsedSize'] / 1024), int(m['Nodes']), int(m['JSEventListeners']), pg.evaluate("() => __vivi.size")
    def cento():
        for _ in range(100): pg.evaluate("s => { if (!__passo()) document.querySelector(s).click(); return new Promise(r => setTimeout(r, 15)); }", PAUSA)
        return misura()
    m1 = cento(); m2 = cento(); m3 = cento(); ok(m3[0] - m2[0] < 150 and m3[1] - m1[1] < 40 and m3[2] - m1[2] < 20 and m3[3] <= m1[3] + 1, '34 dal 100° al 300° paragrafo (KB, nodi, ascoltatori, timer): %s → %s, %d letture' % (m1, m3, nlet(pg)))
    pg.locator('dialog:has(.lz)').get_by_role('button', name='Chiudi', exact=True).click(); pg.wait_for_selector('.lz', state='detached'); fermo(pg); x = misura(); ok(x[3] < max(m1[3], m3[3]) and not pg.evaluate("() => __tts.active()") and not pg.errori, '34 chiusa la lezione: la voce tace, timer %d → %d, nessun errore %s' % (max(m1[3], m3[3]), x[3], pg.errori[:2])); b2.close()
    # figura aperta grande: rotazione, poi voce cambiata
    DENTRO = """() => { const z = document.querySelector('.fig-zoom'), i = z?.querySelector('img')?.getBoundingClientRect(), c = z?.querySelector('.fig-zoom-chiudi')?.getBoundingClientRect(), W = innerWidth, H = innerHeight;
      if (!i || !c) return 'manca'; const su = document.elementFromPoint(c.x + c.width / 2, c.y + c.height / 2);
      return { figura: i.width > 40 && i.height > 40 && i.x < W && i.y < H && i.right > 0 && i.bottom > 0, chiudi: c.x >= 0 && c.y >= 0 && c.right <= W && c.bottom <= H && !!su?.closest('.fig-zoom-chiudi'), largo: document.documentElement.scrollWidth <= W }; }"""
    BUONA = {'figura': True, 'chiudi': True, 'largo': True}
    for nome, w, h in (('telefono', 360, 780), ('iPad', 820, 1180)):
        ctx = b.new_context(viewport={'width': w, 'height': h}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', has_touch=True)
        for x in (SAMPLE, TTS, FIG, MASCOTTE_SPENTA): ctx.add_init_script(x)
        pg = ctx.new_page(); pg.errori = []; pg.on('pageerror', lambda e: pg.errori.append(str(e))); pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar'); pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
        pg.evaluate(LIBRO_FIG, [['\n'.join(r) for r in ns['ANAT']], ns['pdf'](ns['ANAT'])]); pg.wait_for_selector('.lz-rim', timeout=15000); aspetta(pg, "() => !!document.querySelector('.lz-voce')"); pg.evaluate("() => __accendi()"); aspetta(pg, "() => __s.letture.length === 1 && __tts.active()")
        pg.evaluate("() => __passo()"); aspetta(pg, "() => (document.querySelector('.lz-testo p.ora') || {}).textContent?.startsWith('Come mostra')")
        VEDE = "() => { const r = document.querySelector('.lz-testo p.ora')?.getBoundingClientRect(); return !!r && r.top >= 0 && r.bottom <= innerHeight + 1; }"
        # girato e raddrizzato nello stesso fotogramma il browser manda un solo `resize`, a larghezza già tornata: `gira` aspetta che la pagina abbia visto ogni rotazione
        ok(pg.locator('.lz-apre').count() == 1, '17×30 %s: la voce ha aperto la figura' % nome); gira(pg, h, w); ok(pg.locator('.lz-apre').count() == 0, '17×30 %s girato: la figura aperta dalla voce si chiude' % nome); arriva(pg, VEDE, '30 %s girato mentre legge: il paragrafo che si sente è nello schermo' % nome)
        gira(pg, w, h); ok(pg.locator('.lz-apre').count() == 0, '17×30 %s raddrizzato: resta chiusa' % nome); arriva(pg, VEDE, '30 %s raddrizzato: anche' % nome)
        n = pg.evaluate("() => [__s.letture.length, __s.ev.length]"); FERMA = "() => [__s.letture.length, __s.ev.length]"
        grande(pg); fermo(pg); x = pg.evaluate(DENTRO); ok(x == BUONA, '17×30 %s: figura aperta dentro lo schermo (%s)' % (nome, x))
        for lato, (W, H) in (('girato', (h, w)), ('raddrizzato', (w, h))):
            pg.set_viewport_size({'width': W, 'height': H}); pg.wait_for_function("w => innerWidth === w", arg=W); fermo(pg); x = pg.evaluate(DENTRO)
            ok(x == BUONA, '17×30 %s %s: figura e «chiudi» restano nello schermo (%s)' % (nome, lato, x)); ok(pg.evaluate(FERMA) == n and pg.evaluate("() => __tts.active()"), '17×30 %s %s: la voce non si è interrotta' % (nome, lato))
        pg.evaluate("() => __passo()"); aspetta(pg, "() => (document.querySelector('.lz-testo p.ora') || {}).textContent?.startsWith('I fasci')")   # la voce va avanti sotto la figura
        pg.set_viewport_size({'width': h, 'height': w}); pg.wait_for_function("w => innerWidth === w", arg=h); pg.locator('.fig-zoom-chiudi').click(); pg.wait_for_selector('.fig-zoom', state='detached')
        arriva(pg, VEDE, '17×30 %s: chiusa la figura il paragrafo che si sente si vede' % nome)
        ok(pg.evaluate(FERMA) == n, '17×30 %s: una lettura sola dall’inizio' % nome); pg.set_viewport_size({'width': w, 'height': h}); pg.wait_for_function("w => innerWidth === w", arg=w)
        grande(pg); fermo(pg)
        ok(pg.evaluate("() => { const r = document.querySelector('[data-az=ascolta]').getBoundingClientRect(); return !!document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2)?.closest('.fig-zoom') || !document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2)?.closest('[data-az=ascolta]'); }"), '17×12 %s: con la figura aperta il tasto della voce è coperto' % nome)
        pg.locator('.fig-zoom-chiudi').click(); pg.wait_for_selector('.fig-zoom', state='detached'); foglio(pg).select_option('airy'); chiudi(pg)
        arriva(pg, "() => __s.letture.length === %d && __tts.active() && __s.letture.at(-1).r.every(x => x.voice === 'airy') && __s.letture.at(-1).r[0].text.startsWith('I fasci')" % (n[0] + 1), '17×12 %s: voce cambiata, riparte dallo stesso paragrafo' % nome); m = pg.evaluate(FERMA)
        grande(pg); fermo(pg); pg.locator('.fig-zoom-chiudi').click(); pg.wait_for_selector('.fig-zoom', state='detached'); fermo(pg)
        ok(pg.evaluate(FERMA) == m and pg.evaluate("() => __tts.active()") and pg.locator(PAUSA).inner_text() == 'Pausa' and not pg.errori, '17×12 %s: figura aperta e chiusa con la voce nuova, la lettura continua, nessun errore %s' % (nome, pg.errori[:2]))
        pg.locator(PAUSA).click(); fermo(pg); SCORRE = "() => { window.__sc = 0; const f = Element.prototype.scrollIntoView; Element.prototype.scrollIntoView = function (...a) { __sc++; return f.apply(this, a); }; }"
        pg.evaluate(SCORRE); pg.set_viewport_size({'width': h, 'height': w}); pg.wait_for_function("w => innerWidth === w", arg=h); fermo(pg); ok(pg.evaluate("() => __sc") == 0, '30 %s girato in pausa: la pagina resta dove l’ha messa lo studente' % nome); ctx.close()
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else '%d FALLITI' % len(err)); raise SystemExit(1 if err else 0)
