"""22/12/2026 (video dell'utente, iPad, app Claude): la voce della lezione taceva ~80 ms ogni 120,8 ms, il passo del timer che ridisegnava evidenziatore,
barra e bocca di Wind. Su iPhone e iPad, mentre la voce parla, la pagina deve stare ferma.
- F1 per 1,5 s di voce, con onPosition 10 volte al secondo come nell'app Claude: nessun nodo o attributo cambiato, nessun evidenziatore a parole, nessuna animazione in corso;
- F2 il paragrafo che si sente è evidenziato intero e si passa al successivo; il tratto della barra si riempie a paragrafo finito; Wind sta al leggio;
- F3 altrove (computer) l'evidenziatore a parole e la bocca di Wind restano: la stessa misura lì trova dei cambi (il controllo può fallire);
- F5 (23/12) iPad con gli «Occhi che leggono» accesi a mano: si muove solo quel livello, la pagina resta ferma (0 cambi, 0 ricalcoli di stile: li muove il compositore); in pausa fermi;
- F4 pausa, ripresa e fine della lettura funzionano, nessun errore di pagina.
- F5 (23/12, figure toccabili) toccare «Figura 2.1» mentre la voce parla (24/12, N49: prima il riquadro, poi il visore): su iPad si aprono e si chiudono in un colpo solo
  (nessuna animazione), nella lezione sotto cambia solo l'etichetta del nome e la voce non si ferma; ad ascolto spento, e sul computer, il volo c'è (il controllo può fallire).
Simulati: window.claude (lezione e voce) da test/lezione_lettore.py; PDF di prova da test/lezione_figure.py; iPad = CSS.supports('-webkit-touch-callout'). Il suono vero si prova solo su un iPad."""
import os, re
QUI = os.path.dirname(os.path.abspath(__file__)); src = open(os.path.join(QUI, 'lezione_lettore.py'), encoding='utf8').read()
exec(compile(src[src.index('import json'):src.index('with sync_playwright()')], 'lezione_lettore.py', 'exec'))
IPAD = "(() => { const s = CSS.supports.bind(CSS); CSS.supports = (...a) => a[0] === '-webkit-touch-callout' || s(...a); })()"
MISURA = """async () => { const D = document.querySelector('dialog[open]') || document.body, chi = {}; let hl = 0, anim = 0; const set = CSS.highlights.set;
  CSS.highlights.set = function (...a) { hl++; return set.apply(this, a); };
  const mo = new MutationObserver(l => l.forEach(m => { const k = (m.target.className?.baseVal ?? m.target.className ?? m.target.nodeName) + ':' + (m.attributeName || m.type); chi[k] = (chi[k] || 0) + 1; }));
  mo.observe(document.body, { subtree: true, childList: true, attributes: true, characterData: true });
  const t0 = performance.now(); while (performance.now() - t0 < 1500) { __pos(performance.now() - t0); await new Promise(r => setTimeout(r, 100)); anim = Math.max(anim, D.getAnimations({ subtree: true }).filter(a => a.playState === 'running').length); }
  mo.disconnect(); delete CSS.highlights.set; return { cambi: Object.values(chi).reduce((a, x) => a + x, 0), chi, hl, anim }; }"""
FERME = "() => !document.querySelector('dialog[open]').getAnimations({ subtree: true }).some(a => a.playState === 'running' && a.effect.getTiming().iterations !== Infinity)"
ns = {}; exec(re.search(r"^def pdf\(.*?(?=^SAMPLE = )", open(os.path.join(QUI, 'lezione_figure.py'), encoding='utf-8').read(), re.S | re.M).group(0), ns)
FIG = """(() => { const u = window.claude.use; window.claude.use = async c => c !== 'sample' ? u(c) : async (t, o) => ({ text: t.map(x => x.content).join('').includes('domande di verifica')
  ? JSON.stringify({ domande: [], perche: { q: 'Perché?', attesa: 'Perché sì [p. 42].' } }) : 'Come mostra la Figura 2.1, i tronchi diventano fasci [p. 42].\\n\\nI fasci stanno attorno all\\'arteria [p. 42].', modelTierApplied: o.modelTier, modelApplied: null }); })()"""
LIBRO_FIG = """async ([a, pa]) => { localStorage.setItem('imc-ascolta', '1'); await caricaFontiStudio(); await PdfCache.conserva('locale-ft', new Uint8Array(pa), 'v1');
  await Promise.all([Stato.salva({ id: 'ft', type: 'libro', updatedAt: 0, nome: 'Anatomia', materia: 'Anatomia', fonte: 'auto', mappa: { fonte: 'mano', affidabilita: 'esatta', tratti: [{ pdfDa: 1, pdfA: 3, stampDa: 41 }] },
    pdf: [{ nome: 'a.pdf', id: 'locale-ft', versione: 'v1', pagine: 3 }] }), TestoPdf.inCache('bib:locale-ft', 'eol', a)]);
  await caricaChunk('lezione.js', () => typeof Lezione !== 'undefined'); Lezione.apri('ft', [2], { titolo: 'Plesso', concetti: ['fasci e figura'] }); }"""
# apre la figura dal testo e la chiude con la voce che parla: animazioni viste nel visore a ogni fotogramma, cambi nella lezione, letture ed eventi della voce
TOCCO = """async () => { const lz = document.querySelector('.lz'), v0 = [__s.letture.length, __s.ev.length]; let cambi = 0, anim = 0, t0;
  const mo = new MutationObserver(l => cambi += l.filter(m => m.type !== 'attributes' || m.attributeName !== 'aria-label' && m.oldValue !== m.target.getAttribute(m.attributeName)).length); mo.observe(lz, { attributeOldValue: true, subtree: true, childList: true, attributes: true, characterData: true });
  const conta = async ms => { t0 = performance.now(); while (performance.now() - t0 < ms) { for (const z of document.querySelectorAll('.fig-zoom, .lz-apre')) anim += z.getAnimations({ subtree: true }).filter(a => a.playState === 'running').length; await new Promise(requestAnimationFrame); } };
  const r = document.querySelector('.lz-rim'), giu = () => document.querySelector('.lz-apre'); if (giu()) { r.click(); await conta(300); } const via = !giu();
  r.click(); await conta(500); const sotto = !!giu(); giu()?.querySelector('.lz-foto').click(); await conta(500); const aperta = via && sotto && !giu() && !!document.querySelector('.fig-zoom img');
  document.querySelector('.fig-zoom-chiudi').click(); await conta(400); mo.disconnect();
  return { aperta, chiusa: !document.querySelector('.fig-zoom'), fuoco: document.activeElement.className, anim, cambi, voce: __s.letture.length === v0[0] && __s.ev.length === v0[1] && __tts.active() }; }"""
with sync_playwright() as pw:
    b = pw.chromium.launch()
    for nome, ipad in (('iPad', True), ('iPad, occhi accesi', True), ('computer', False)):
        ctx = b.new_context(viewport={'width': 1180, 'height': 820}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
        if ipad: ctx.add_init_script(IPAD)
        occhi = 'occhi' in nome
        if occhi: ctx.add_init_script("localStorage.setItem('imc-wind-occhi', '1')")
        ctx.add_init_script(SAMPLE); ctx.add_init_script(TTS); ctx.add_init_script("try { localStorage.setItem('imc-mascotte', '1'); } catch (e) {}")
        pg = ctx.new_page(); perr = []; pg.on('pageerror', lambda e: perr.append(str(e))); pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar')
        pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())"); pg.evaluate(LIBRO, ['lz-bio', 'Fisiologia', 'Fisiologia', BIO])
        pg.evaluate("() => caricaChunk('lezione.js', () => typeof Lezione !== 'undefined')")
        pg.evaluate("() => { localStorage.setItem('imc-ascolta', '1'); Lezione.apri('lz-bio', [1, 2, 3], { titolo: 'Membrana', concetti: ['potenziale di membrana', 'pompa sodio potassio'] }); }")
        pg.wait_for_selector('.lz-dom .lz-q', timeout=15000); aspetta(pg, "() => __s.sb > 0 && !!document.querySelector('.lz-voce .masc-tasto')"); pg.evaluate("() => __accendi()"); aspetta(pg, "() => __s.letture.length === 1")
        pg.evaluate("() => __passo()"); aspetta(pg, "() => (document.querySelector('.lz-testo p.ora') || {}).textContent?.startsWith('Il potenziale')"); aspetta(pg, FERME)
        if occhi: aspetta(pg, FERME); aspetta(pg, "() => document.querySelector('.lgo').getAnimations().length === 1")
        m = pg.evaluate(MISURA)
        if occhi:
            c = ctx.new_cdp_session(pg); c.send('Performance.enable'); stile = lambda: next(x['value'] for x in c.send('Performance.getMetrics')['metrics'] if x['name'] == 'RecalcStyleCount')
            x = "() => document.querySelector('.lgo').getAnimations().map(a => Math.round(a.currentTime))"; a, t0 = stile(), pg.evaluate(x); pg.wait_for_function("t => document.querySelector('.lgo').getAnimations()[0]?.currentTime > t + 1500", arg=t0[0], polling=1500); n = stile() - a; t1 = pg.evaluate(x)
            ok(m['cambi'] == 0 and m['hl'] == 0 and m['anim'] == 1, 'F5 occhi accesi: pagina ferma, una sola animazione (%s)' % m)
            ok(n <= 20 and len(t0) == 1 and t1[0] - t0[0] > 1000, 'F5 gli occhi scorrono senza ridisegnare la pagina: %d ricalcoli di stile in 1,5 s (con composite add: ~90)' % n)
            pg.get_by_role('button', name='Pausa').first.click(); aspetta(pg, "() => __s.ev.includes('pause')"); ok(pg.evaluate(x) == [], 'F5 in pausa gli occhi sono fermi')
            pg.get_by_role('button', name='Riprendi').first.click(); aspetta(pg, "() => document.querySelector('.lgo').getAnimations().length === 1"); pg.evaluate("() => { while (__passo()); }"); aspetta(pg, "() => !document.querySelector('.lgo').getAnimations().length")
        elif ipad:
            ok(m['cambi'] == 0 and m['hl'] == 0 and m['anim'] == 0, 'F1 iPad, 1,5 s di voce: pagina ferma (%s)' % m)
            sfondo = "() => { const p = document.querySelector('.lz-testo p.ora'), a = getComputedStyle(p).backgroundColor; return [a !== 'rgba(0, 0, 0, 0)' && a !== 'transparent', p.textContent.slice(0, 12), document.querySelector('.lz-traccia i').style.transform]; }"
            x = pg.evaluate(sfondo); ok(x == [True, 'Il potenzial', 'scaleX(0)'], 'F2 paragrafo intero evidenziato, tratto ancora vuoto (%s)' % x)
            pg.evaluate("() => __passo()"); aspetta(pg, "() => (document.querySelector('.lz-testo p.ora') || {}).textContent?.startsWith('I canali')"); x = pg.evaluate(sfondo)
            ok(x == [True, 'I canali del', 'scaleX(1)'], 'F2 finito il primo, evidenziato il secondo e tratto pieno (%s)' % x)
            pg.get_by_role('button', name='Pausa').first.click(); aspetta(pg, "() => __s.ev.includes('pause')"); pg.get_by_role('button', name='Riprendi').first.click(); aspetta(pg, "() => __s.ev.includes('resume')")
            pg.evaluate("() => { while (__passo()); }"); aspetta(pg, "() => !document.querySelector('.lz-testo p.ora')")
            ok(pg.evaluate("() => [...document.querySelectorAll('.lz-traccia i')].every(i => i.style.transform === 'scaleX(1)')"), 'F4 pausa, ripresa e fine: tutti i tratti pieni')
        else: ok(m['cambi'] > 5 and m['hl'] > 5, 'F3 computer: evidenziatore a parole e barra si muovono ancora (%d cambi, %d evidenziature, %d animazioni)' % (m['cambi'], m['hl'], m['anim']))
        ok(not perr, 'F4 %s: nessun errore di pagina %s' % (nome, perr[:2])); ctx.close()
        ctx = b.new_context(viewport={'width': 820, 'height': 1180}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
        if ipad: ctx.add_init_script(IPAD)
        for x in (SAMPLE, TTS, FIG, MASCOTTE_SPENTA): ctx.add_init_script(x)
        pg = ctx.new_page(); perr = []; pg.on('pageerror', lambda e: perr.append(str(e))); pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar')
        pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())"); pg.evaluate(LIBRO_FIG, [['\n'.join(r) for r in ns['ANAT']], ns['pdf'](ns['ANAT'])])
        pg.wait_for_selector('.lz-rim', timeout=15000); aspetta(pg, "() => __s.sb > 0"); pg.evaluate("() => __accendi()"); aspetta(pg, "() => __s.letture.length === 1")
        aspetta(pg, "() => __tts.active()"); pg.evaluate("() => __passo()"); aspetta(pg, "() => (document.querySelector('.lz-testo p.ora') || {}).textContent?.startsWith('Come mostra')"); aspetta(pg, FERME)
        x = pg.evaluate(TOCCO); base5 = x['aperta'] and x['chiusa'] and x['fuoco'] == 'lz-rim' and x['voce']
        if ipad:
            ok(base5 and x['anim'] == 0 and x['cambi'] == 0, 'F5 iPad, voce che parla: figura aperta e chiusa in un colpo solo, lezione ferma, voce mai interrotta (%s)' % x)
            pg.evaluate("() => { document.querySelector('.lz.ascolto').classList.remove('ascolto'); }"); y = pg.evaluate(TOCCO)
            ok(y['anim'] > 5, 'F5 iPad, ascolto spento: il volo c\'è (%s)' % y)
        else: ok(base5 and x['anim'] > 5, 'F5 computer: il volo c\'è anche con la voce (%s)' % x)
        ok(not perr, 'F5 %s: nessun errore di pagina %s' % (nome, perr[:2])); ctx.close()
    b.close()
print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); raise SystemExit(1 if err else 0)
