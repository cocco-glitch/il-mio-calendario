"""25/12/2026 (revisione 3.3, metodo dei guasti): voce e Wind nella lezione, ciò che nessun altro test vedeva. Ogni gruppo nasce da una riga rotta apposta con tutti i test della voce verdi.
- A lezione in inglese, errore: la rispiegazione, sempre in italiano, si sente in italiano; poi il concetto riprende in inglese;
- B voce del dispositivo senza voci in elenco (Android, primo avvio): la lingua chiesta è quella della lezione;
- C la voce di Claude arriva mentre legge quella del dispositivo, a suo audio spento: «Paragrafo dopo» e «Riascolta» si sentono lo stesso, con quella del dispositivo;
- D in pausa si passa al concetto dopo: la barra non resta quella del concetto di prima, «Riprendi» parte dal concetto a schermo, e il concetto di prima riprende da dove era;
- E concetto dopo ancora da scrivere, o non arrivato per la rete: la barra non dice «Finito» né un paragrafo, i suoi tasti non toccano il concetto di prima; senza testo non c'è «Pausa», c'è «Prova di nuovo»;
- F un paragrafo fatto della sola citazione: «Paragrafo k di n», barra e voce indicano lo stesso paragrafo, e dalla barra si raggiungono tutti. D, E, F con le due voci;
- G Wind al leggio: audio spento dall'app Claude mentre legge, in un attimo è fermo e a bocca chiusa; con «riduci movimento» non si muove mai; «Riascolta» subito dopo la fine, mentre legge non si volge alle domande, e nemmeno finita una rispiegazione;
- H il paragrafo che si sente è sempre nello schermo, anche in uno basso (360×520): entra da sé quando la voce ci arriva. Con le due voci.
Simulati: Claude, voci, PDF. Uso: python3 test/voce_blindata.py [gruppi, per esempio AC]"""
import os, sys
QUI = os.path.dirname(os.path.abspath(__file__)); _s = open(os.path.join(QUI, 'voce_host.py'), encoding='utf8').read()
exec(compile(_s[_s.index('import '):_s.index('\nwith sync_playwright() as pw:')], 'voce_host.py', 'exec'))   # libro, lezione, voce di Claude finta e pagina: le stesse di voce_host.py
GRUPPI = sys.argv[1] if len(sys.argv) > 1 else 'ABCDEFGH'
RIP = 'Immagina due stanze con la gente tutta da una parte: è la differenza che crea la carica [p. 1].\n\nSe gli ioni fossero uguali ai due lati non ci sarebbe potenziale [p. 2].'
SAMPLE = SAMPLE.replace("if (p.includes('domande di verifica'))", "if (p.includes('ha sbagliato')) t = %s; else if (p.includes('domande di verifica'))" % json.dumps(RIP)); assert 'ha sbagliato' in SAMPLE
# la voce finta tiene anche testo e lingua di ogni riga
TTS = TTS.replace("S.letture.push(r.map(x => x.id));", "S.letture.push(r.map(x => x.id)); (S.righe ??= []).push(r.map(x => ({ ...x })));"); assert 'S.righe' in TTS
TTS = TTS.replace("window.__ferma = ferma;", "window.__ferma = ferma; window.__fine = () => { const x = L; L = null; x.ok({}); };"); assert '__fine' in TTS
IT_SAMPLE = SAMPLE
def inglese(si):
    global SAMPLE
    SAMPLE = IT_SAMPLE.replace('Il potenziale a riposo nasce dai gradienti degli ioni [p. 1].', 'The resting potential comes from the gradients of the ions that are on the two sides [p. 1].').replace('I canali del potassio lo rendono negativo [p. 2].', 'The channels of the cell make it negative and it is stable in time [p. 2].') if si else IT_SAMPLE
    assert not si or SAMPLE.count('The ') == 3   # i due paragrafi e la «prova» della domanda (N79)
CORTI = "{ const v = window.setTimeout; window.setTimeout = (f, ms, ...x) => v(f, ms === 15000 ? 300 : ms, ...x); }"   # i 15 s di attesa della voce di Claude
SIS = "window.__sis = []; Object.defineProperty(window, 'speechSynthesis', { configurable: true, value: { speak(u) { if (!u.text.trim()) return; __sis.push([u.text, u.lang]); const c = this; c.u = u; setTimeout(() => { if (c.u === u) { c.u = null; u.onend && u.onend(); } }, window.__lungo || 900); }, cancel() { const u = this.u; this.u = null; u && u.onerror && u.onerror({ error: 'interrupted' }); }, getVoices: () => [], get speaking() { return !!this.u; } } });"
TTS = TTS.replace("window.__fine =", "window.__riga = id => fuori('line', { line: 0, id }); window.__fine ="); assert '__riga' in TTS
ORA = "() => ({ n: document.querySelector('.lz-voce-n').textContent, tratti: document.querySelectorAll('.lz-traccia span').length, ora: [...document.querySelectorAll('.lz-traccia span')].findIndex(s => s.classList.contains('ora')) + 1, p: document.querySelector('.lz-testo p.ora')?.textContent || '' })"
NAV = "t => [...document.querySelectorAll('.lz-nav .btn')].find(x => x.textContent.includes(t)).click()"
# il concetto 2 aspetta che il test dica «scritto» o «rete caduta»
LENTO = SAMPLE.replace("  else t = 'La pompa", "  else { await new Promise((r, n) => { window.__scrivi = r; window.__cade = () => { window.__scrivi = null; n(Object.assign(new Error('rete'), { code: 'network' })); }; }); t = 'La pompa").replace("si ferma [p. 3].';", "si ferma [p. 3].'; }"); assert LENTO.count('__scrivi') == 2 and "si ferma [p. 3].'; }" in LENTO
def con(sample, modo, extra=''):
    """Pagina con un altro sample; poi si torna a quello di sempre."""
    global SAMPLE
    prima, SAMPLE = SAMPLE, sample
    try: return pagina(b, modo, extra)
    finally: SAMPLE = prima
def parla(sample):
    ctx, pg = con(sample, {'evento': 1}); pg.evaluate(APRI); aspetta(pg, "() => !!__s.slot && !!document.querySelector('.lz-dom .lz-q')", 15000); pg.evaluate("() => __accendi()"); aspetta(pg, "() => __s.letture.length === 1")
    pg.locator('.lz-dom .lz-q').nth(0).locator('.qz-opz-b', has_text='Dalla concentrazione').click(); aspetta(pg, "() => Lezione.tutte()[0].schermate[0].domande[0].esiti?.length === 1"); return ctx, pg
AZ = "az => document.querySelector('.lz-voce [data-az=' + az + ']').click()"

with sync_playwright() as pw:
    b = pw.chromium.launch()
    if 'A' in GRUPPI:
        inglese(True); ctx, pg = pagina(b, {'evento': 1}); inglese(False); pg.evaluate(APRI); aspetta(pg, "() => !!__s.slot && !!document.querySelector('.lz-dom .lz-q')", 15000); pg.evaluate("() => __accendi()"); aspetta(pg, "() => __s.letture.length === 1")
        ok(pg.evaluate("() => __s.righe[0].every(r => r.language === 'en')"), 'A la lezione in inglese si sente in inglese')
        pg.locator('.lz-dom .lz-q').nth(0).locator('.qz-opz-b', has_text='Dal colore').click(); aspetta(pg, "() => __s.letture.length === 2", 15000); r = pg.evaluate("() => __s.righe[1]")
        ok(r[0]['text'].startswith('Immagina') and all(x['language'] == 'it' for x in r), 'A la rispiegazione in italiano si sente in italiano (%s)' % [(x['language'], x['text'][:20]) for x in r])
        pg.evaluate("() => __fine()"); ok(prova(pg, "() => __s.letture.length === 3") and pg.evaluate("() => __s.righe[2].every(r => r.language === 'en')"), 'A poi il concetto riprende, in inglese'); ctx.close()
    if 'B' in GRUPPI:
        for en, l in ((True, 'en-US'), (False, 'it-IT')):
            inglese(en); ctx, pg = pagina(b, {'use': 9e6}, CORTI + SIS); inglese(False); pg.evaluate(APRI); prova(pg, "() => __sis.length >= 2"); u = pg.evaluate("() => __sis")
            ok(len(u) >= 2 and {x[1] for x in u} == {l}, 'B voce del dispositivo, nessuna voce in elenco: lingua %s (%s)' % (l, [(x[1], x[0][:18]) for x in u])); ctx.close()
    if 'C' in GRUPPI:
        ctx, pg = pagina(b, {'evento': 1, 'use': 1200}, "window.__lungo = 2500;" + CORTI + SIS); pg.evaluate(APRI); aspetta(pg, "() => __sis.length >= 1 && !!__s.slot", 15000)
        pg.evaluate(AZ, 'avanti'); ok(prova(pg, "() => __sis.at(-1)[0].startsWith('Il potenziale')"), 'C «Paragrafo dopo»: si sente il primo paragrafo (%s)' % pg.evaluate(BARRA))
        pg.evaluate(AZ, 'avanti'); ok(prova(pg, "() => __sis.at(-1)[0].startsWith('I canali')"), 'C ancora «Paragrafo dopo»: il secondo (%s)' % pg.evaluate(BARRA))
        ok(prova(pg, "() => document.querySelector('.lz-voce-n').textContent === 'Finito'"), 'C in fondo «Finito» (%s)' % pg.evaluate(BARRA)); n = pg.evaluate("() => __sis.length")
        pg.evaluate(AZ, 'pausa'); ok(prova(pg, "() => __sis.length > %d && __sis.at(-1)[0].startsWith('Concetto 1')" % n), 'C «Riascolta»: si sente dal titolo (%s)' % pg.evaluate(BARRA))
        ok(pg.evaluate("() => !__s.rifiuti.length && !__s.letture.length"), 'C e a Claude, con l\'audio spento, non si chiede niente'); ctx.close()
    CONC = "n => document.querySelector('.lz-pos').textContent.startsWith('Concetto ' + n)"; N = "() => document.querySelector('.lz-voce-n').textContent"; TASTO = "() => { const t = document.querySelector('.lz-voce [data-az=pausa]'); return getComputedStyle(t).visibility === 'hidden' ? '' : t.textContent; }"
    def leggendo(voce, sample):
        """Lezione aperta e ferma sul primo paragrafo del concetto 1, con una delle due voci; `dette(da)` = l'inizio di ciò che si è sentito dopo."""
        if voce == 'Claude': ctx, pg = parla(sample); pg.evaluate("() => __riga('p0')"); dette = lambda da=0: pg.evaluate("n => (__s.righe || []).flat().slice(n).map(x => x.text)", da)
        else:
            ctx, pg = con(sample, {'use': 9e6}, 'window.__lungo = 1e6;' + CORTI + SIS); pg.evaluate(APRI); aspetta(pg, "() => __sis.length === 1 && !!document.querySelector('.lz-dom .lz-q')", 15000); pg.evaluate(AZ, 'avanti'); aspetta(pg, "() => __sis.at(-1)[0].startsWith('Il potenziale')")
            pg.locator('.lz-dom .lz-q').nth(0).locator('.qz-opz-b', has_text='Dalla concentrazione').click(); aspetta(pg, "() => Lezione.tutte()[0].schermate[0].domande[0].esiti?.length === 1"); dette = lambda da=0: pg.evaluate("n => __sis.slice(n).map(x => x[0])", da)
        return ctx, pg, dette
    def sentita(pg, dette, n, t):
        """Aspetta la prima riga detta dopo le prime `n` e dice se comincia con `t`."""
        prova(pg, "() => (window.__sis || (__s.righe || []).flat()).length > %d" % n); d = dette(n); return bool(d) and d[0].startswith(t)
    def finisci(pg, voce):
        """Tutto il concetto detto fino in fondo."""
        if voce == 'Claude': pg.evaluate("() => __fine()")
        else: pg.evaluate("() => { window.__lungo = 30; speechSynthesis.u?.onend(); }")
        aspetta(pg, "() => document.querySelector('.lz-voce-n').textContent === 'Finito'"); pg.evaluate("() => { if (window.__lungo) window.__lungo = 1e6; }")
    vai = lambda pg, t, n: (pg.evaluate(NAV, t), pg.wait_for_function(CONC, arg=n, timeout=8000))
    for voce in ('Claude', 'dispositivo'):
        if 'D' in GRUPPI:
            ctx, pg, dette = leggendo(voce, SAMPLE); pg.evaluate(AZ, 'pausa'); vai(pg, 'Avanti', 2); aspetta(pg, "() => document.querySelector('.lz-testo').querySelectorAll('p').length === 3"); x = pg.evaluate(ORA); n = len(dette())
            ok('di 2' not in x['n'] and x['tratti'] != 2 and pg.evaluate(TASTO) == 'Riprendi', 'D %s, in pausa sul concetto 2 (3 paragrafi): non c\'è la barra del concetto 1, «Riprendi» sì (%s)' % (voce, x))
            if os.environ.get('IMC_FOTO'): pg.set_viewport_size({'width': 360, 'height': 780}); pg.evaluate("() => Promise.all(document.getAnimations().filter(a => a.effect.getTiming().iterations !== Infinity).map(a => a.finished.catch(() => 0)))"); pg.screenshot(path=os.path.join(os.environ['IMC_FOTO'], 'voce_pausa_%s.png' % voce))
            pg.evaluate(AZ, 'avanti'); pg.evaluate("() => new Promise(r => setTimeout(r, 300))"); ok(pg.evaluate(TASTO) == 'Riprendi' and len(dette()) == n, 'D %s: a barra vuota la freccia non fa partire niente' % voce)
            pg.evaluate(AZ, 'pausa'); ok(prova(pg, "() => document.querySelectorAll('.lz-traccia span').length === 3") and sentita(pg, dette, n, 'Concetto 2'), 'D %s: «Riprendi» parte dal concetto a schermo (%s, %s)' % (voce, dette(n)[:1], pg.evaluate(BARRA)))
            n = len(dette()); vai(pg, 'Indietro', 1); prova(pg, "() => document.querySelectorAll('.lz-traccia span').length === 2"); prova(pg, "() => document.querySelector('.lz-voce-n').textContent === 'Paragrafo 1 di 2'"); ok(sentita(pg, dette, n, 'Il potenziale'), 'D %s: tornando, il concetto 1 riprende dal paragrafo lasciato (%s)' % (voce, dette(n)[:1])); ctx.close()
        if 'E' in GRUPPI:
            ctx, pg, dette = leggendo(voce, LENTO); finisci(pg, voce); vai(pg, 'Avanti', 2); x = pg.evaluate(ORA); n = len(dette())
            ok(not x['tratti'] and 'Finito' not in x['n'] and 'Paragrafo' not in x['n'], 'E %s, il concetto 2 si sta scrivendo: la barra non dice «Finito» (%s)' % (voce, x))
            pg.evaluate(AZ, 'indietro'); pg.evaluate("() => __scrivi()"); ok(prova(pg, "() => document.querySelectorAll('.lz-traccia span').length === 3") and prova(pg, "() => (window.__sis ? __sis.at(-1)[0] : __s.righe.at(-1)[0].text).startsWith('Concetto 2')"), 'E %s: arrivato il testo, si legge dal titolo (%s)' % (voce, dette(n)[:1])); finisci(pg, voce)
            n = len(dette()); vai(pg, 'Indietro', 1); ok(prova(pg, "() => document.querySelector('.lz-voce-n').textContent === 'Finito'") and len(dette()) == n, 'E %s, «Paragrafo prima» toccato intanto: il concetto 1 non si rilegge (%s)' % (voce, pg.evaluate(BARRA))); ctx.close()
            ctx, pg, dette = leggendo(voce, LENTO); vai(pg, 'Avanti', 2); pg.evaluate("() => __cade()"); aspetta(pg, "() => document.querySelector('.lz-testo').textContent.includes('non è riuscito')"); x = pg.evaluate(ORA); n = len(dette())
            ok('Paragrafo' not in x['n'] and not x['tratti'] and pg.evaluate(TASTO) == '', 'E %s, il testo non arriva: né «Paragrafo 1 di 2» né «Pausa» a voce muta (%s, tasto «%s»)' % (voce, x, pg.evaluate(TASTO)))
            if os.environ.get('IMC_FOTO'): pg.set_viewport_size({'width': 360, 'height': 780}); pg.evaluate("() => Promise.all(document.getAnimations().filter(a => a.effect.getTiming().iterations !== Infinity).map(a => a.finished.catch(() => 0)))"); pg.screenshot(path=os.path.join(os.environ['IMC_FOTO'], 'voce_rete_%s.png' % voce))
            pg.locator('.lz-testo .btn', has_text='Prova di nuovo').click(); ok(prova(pg, "() => window.__scrivi && !document.querySelector('.lz-no')") and pg.evaluate(TASTO) == 'Pausa', 'E %s, «Prova di nuovo»: torna «Pausa»' % voce); pg.evaluate("() => __scrivi()"); ok(prova(pg, "() => document.querySelectorAll('.lz-traccia span').length === 3") and sentita(pg, dette, n, 'Concetto 2'), 'E %s: e il concetto si legge da sé' % voce); ctx.close()
    if 'F' in GRUPPI:
        SOLA = SAMPLE.replace('Il potenziale a riposo nasce dai gradienti degli ioni [p. 1].\\n\\nI canali del potassio lo rendono negativo [p. 2].', 'Il potenziale nasce dai gradienti.\\n\\n[p. 1]\\n\\nI canali lo rendono negativo [p. 2].\\n\\nLa pompa lo mantiene [p. 3].').replace('"Il potenziale a riposo nasce dai gradienti degli ioni [p. 1]."', '"Il potenziale nasce dai gradienti."'); assert SOLA != SAMPLE; DETTI = ['Il potenziale', 'I canali', 'La pompa']
        ctx, pg = parla(SOLA); r = [x for x in pg.evaluate("() => __s.righe[0].map(x => [x.id, x.text])") if x[0] != 't']; ok(len(r) == 3, 'F si dicono i 3 paragrafi con del testo (%s)' % r)
        for k, (i, t) in enumerate(r, 1): pg.evaluate("i => __riga(i)", i); x = pg.evaluate(ORA); ok(x['n'] == 'Paragrafo %d di 3' % k and x['ora'] == k and x['p'].startswith(DETTI[k - 1]), 'F Claude, paragrafo %d: conteggio, barra ed evidenziatore (%s)' % (k, x))
        for k in range(3):
            n = pg.evaluate("() => __s.letture.length"); q = pg.locator('.lz-traccia span').nth(k).bounding_box(); pg.mouse.click(q['x'] + q['width'] / 2, q['y'] + q['height'] / 2); y = prova(pg, "() => __s.letture.length === %d" % (n + 1)) and pg.evaluate("() => __s.righe.at(-1)[0].text")
            ok(y and y.startswith(DETTI[k]), 'F toccato il tratto %d si sente il paragrafo %d (%s)' % (k + 1, k + 1, y))
        ctx.close()
        ctx, pg = con(SOLA, {'use': 9e6}, CORTI + SIS); pg.evaluate(APRI)
        for k in (1, 2, 3): y = prova(pg, "() => __sis.at(-1)?.[0].startsWith('%s')" % DETTI[k - 1]); x = pg.evaluate(ORA); ok(y and x['n'] == 'Paragrafo %d di 3' % k and x['p'].startswith(DETTI[k - 1]), 'F voce del dispositivo, paragrafo %d (%s)' % (k, x))
        ctx.close()
    if 'G' in GRUPPI:
        VIVE = "() => [...document.querySelector('.lg').getAnimations({ subtree: true }), ...document.querySelector('.lgo').getAnimations({ subtree: true })].filter(a => a.playState === 'running').length"; BOCCA = "() => document.querySelector('.lg').dataset.b"; FACCE = "() => { window.__facce = []; new MutationObserver(() => __facce.push(document.querySelector('.lg').dataset.f)).observe(document.querySelector('.lg'), { attributes: true, attributeFilter: ['data-f'] }); }"
        def con_wind(fermo=False):
            global MASCOTTE_SPENTA
            prima, MASCOTTE_SPENTA = MASCOTTE_SPENTA, "localStorage.setItem('imc-mascotte', '1')"
            try: ctx, pg = pagina(b, {'evento': 1})
            finally: MASCOTTE_SPENTA = prima
            if fermo: pg.emulate_media(reduced_motion='reduce')
            pg.evaluate(APRI); aspetta(pg, "() => !!__s.slot && !!document.querySelector('.lg')", 15000); pg.evaluate("() => __accendi()"); aspetta(pg, "() => __s.letture.length === 1"); pg.evaluate("() => __riga('p0')"); return ctx, pg
        ctx, pg = con_wind(); ok(prova(pg, "() => (%s)() !== undefined && (%s)() > 0" % (BOCCA, VIVE)), 'G mentre la voce legge Wind muove bocca e corpo')
        pg.evaluate("() => __s.spegni()"); ok(prova(pg, "() => document.querySelector('.lz-voce-n').textContent === 'Accendi l’audio'") and prova(pg, "() => (%s)() === undefined && (%s)() === 0" % (BOCCA, VIVE)), 'G audio spento: Wind è fermo, a bocca chiusa (bocca %s, %d movimenti)' % (pg.evaluate(BOCCA), pg.evaluate(VIVE))); ctx.close()
        ctx, pg = con_wind(True); q = "() => document.querySelector('.lz-traccia .ora i')?.style.transform.match(/[\\d.]+/)?.[0] > .3"; letto = prova(pg, q)
        ok(letto and pg.evaluate(BOCCA) is None and pg.evaluate(VIVE) == 0, 'G «riduci movimento»: la barra avanza, Wind resta fermo (barra %s, bocca %s, %d movimenti)' % (letto, pg.evaluate(BOCCA), pg.evaluate(VIVE))); ctx.close()
        ctx, pg = con_wind(); pg.evaluate(FACCE); pg.evaluate("() => __fine()"); aspetta(pg, "() => document.querySelector('.lz-voce-n').textContent === 'Finito'"); pg.evaluate(AZ, 'pausa'); aspetta(pg, "() => __s.letture.length === 2"); pg.evaluate("() => __riga('p0')")
        pg.evaluate("() => new Promise(r => setTimeout(r, 1500))"); f = pg.evaluate("() => __facce"); ok('chiede' not in f and pg.evaluate("() => LezioneVoce.parla"), 'G «Riascolta» subito dopo la fine: Wind legge, non guarda le domande (%s)' % f)   # 1,1 s dopo la fine si volgerebbe
        ctx.close()
        ctx, pg = con_wind(); pg.evaluate(FACCE); pg.evaluate("() => __fine()"); ok(prova(pg, "() => __facce.includes('chiede')"), 'G finito e basta: alle domande si volge')
        pg.locator('.lz-dom .lz-q').nth(0).locator('.qz-opz-b', has_text='Dal colore').click(); aspetta(pg, "() => __s.letture.length === 2 && __s.righe[1][0].text.startsWith('Immagina')", 15000); pg.evaluate("() => __riga('p0')"); pg.evaluate("() => { __facce.length = 0; __fine(); }"); aspetta(pg, "() => document.querySelector('.lz-voce-n').textContent === 'Finito'")
        pg.evaluate("() => new Promise(r => setTimeout(r, 1500))"); f = pg.evaluate("() => __facce"); ok('chiede' not in f, 'G finita una rispiegazione non si volge alle domande (%s)' % f); ctx.close()
    if 'H' in GRUPPI:
        LUNGO = SAMPLE.replace('Il potenziale a riposo nasce dai gradienti degli ioni [p. 1].\\n\\nI canali del potassio lo rendono negativo [p. 2].', '\\n\\n'.join('Paragrafo %s. ' % x + 'La membrana separa le cariche e i gradienti spingono gli ioni in una direzione precisa. ' * 3 + '[p. 1].' for x in ('uno', 'due', 'tre', 'quattro'))).replace('"Il potenziale a riposo nasce dai gradienti degli ioni [p. 1]."', '"La membrana separa le cariche e i gradienti spingono gli ioni"'); assert 'Paragrafo tre' in LUNGO
        DENTRO = "() => { const p = document.querySelector('.lz-testo p.ora'), r = p.getBoundingClientRect(), v = p.closest('.visore-corpo').getBoundingClientRect(); return [p.textContent.slice(0, 14), Math.round(r.top - v.top), Math.round(v.bottom - r.bottom)]; }"
        for voce in ('Claude', 'dispositivo'):
            ctx, pg = con(LUNGO, {'evento': 1}) if voce == 'Claude' else con(LUNGO, {'use': 9e6}, 'window.__lungo = 1e6;' + CORTI + SIS); pg.set_viewport_size({'width': 360, 'height': 520}); pg.evaluate(APRI); aspetta(pg, "() => !!document.querySelector('.lz-dom .lz-q')", 15000)
            if voce == 'Claude': aspetta(pg, "() => !!__s.slot"); pg.evaluate("() => __accendi()"); aspetta(pg, "() => __s.letture.length === 1")
            else: aspetta(pg, "() => __sis.length === 1")
            for k, x in enumerate(('uno', 'due', 'tre', 'quattro')):
                if voce == 'Claude': pg.evaluate("i => __riga('p' + i)", k)
                else: aspetta(pg, "() => !!speechSynthesis.u"); pg.evaluate("() => { const s = speechSynthesis, u = s.u; s.u = null; u.onend(); }")
                y = prova(pg, "() => document.querySelector('.lz-testo p.ora')?.textContent.startsWith('Paragrafo %s')" % x) and prova(pg, "() => { const [, su, giu] = (%s)(); return su >= 0 && giu >= 0; }" % DENTRO); ok(y, 'H %s, paragrafo %s: nello schermo (%s)' % (voce, x, pg.evaluate(DENTRO)))
            ctx.close()
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'ERRORI: %d' % len(err)); raise SystemExit(1 if err else 0)
