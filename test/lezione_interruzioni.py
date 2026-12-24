"""Lezione ad alta voce, interruzioni una per una (24/12/2026, revisione 3.3; quelle in ordine casuale stanno in lezione_caso.py):
- D7 telefono e tablet girati mentre legge: la lettura non si interrompe, niente esce dallo schermo, il paragrafo che si sente si vede.
- E2 domanda a Wind iniziata, poi voce cambiata dal foglio: «Riprendi» dallo stesso paragrafo con la voce nuova.
- C7 la voce si rompe a metà (tre motivi): lo dice, e «Riprendi» riparte dallo stesso paragrafo.
- C8 audio dell'app spento col foglio «Voce» aperto: riacceso, riparte dallo stesso paragrafo con la voce nuova.
- D6 il disegno del leggio non arriva: la lezione legge lo stesso fino a «Finito».
- E7 pagina ricaricata a metà: la lezione riparte dal titolo dello stesso concetto.
- E9 risposte e testo dello stesso libro arrivati da un altro dispositivo mentre legge: la lettura in corso non si interrompe né si ripete.
- E11 dettatura a Wind (tieni premuto Wind › «Detta») mentre la lezione legge: la voce tace prima del microfono e resta in pausa. Anche nel quiz. Nelle flashcard Wind non c'è:
  lì la dettatura si avvia dal codice (Mascotte.apri con la voce) e la carta deve tacere lo stesso.
Voce, dettatura e AI simulate, Chromium su dist-artefatto."""
import os, random, re
_p2 = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lezione_caso.py')
exec(open(_p2, encoding='utf-8').read().split('\nwith sync_playwright() as pw:')[0].replace('__file__', '_p2'))
GUASTO = "(() => { const t = window.__tts, sp = t.speak; let no = null; t.speak = (r, o) => Promise.race([sp(r, o), new Promise((_, n) => { no = n; })]); window.__rompi = c => { no({ code: c }); t.stop(); }; })()"
SR = """(() => { class R { start() { window.__mic = { parlava: __tts.active() && !__pau }; } stop() { this.onend && this.onend(); } } window.SpeechRecognition = window.webkitSpeechRecognition = R; })()"""
def lezione(b, w=360, h=780, extra=(), prima=''):
    ctx = b.new_context(viewport={'width': w, 'height': h}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', has_touch=True)
    for x in (SAMPLE, TTS, SPIA, *extra, "localStorage.setItem('imc-mascotte', '1'); localStorage.setItem('imc-ascolta', '1')"): ctx.add_init_script(x)
    pg = ctx.new_page(); pg.er = []; pg.on('pageerror', lambda e: pg.er.append(str(e))); pronta(pg)
    if prima: pg.evaluate(prima)
    pg.evaluate(LIBRO, ['lz-bio', 'Fisiologia', 'Fisiologia', BIO]); pg.evaluate("() => caricaChunk('lezione.js', () => typeof Lezione !== 'undefined').then(() => Lezione.apri('lz-bio', [1, 2, 3], { titolo: 'Membrana', concetti: ['potenziale di membrana', 'pompa sodio potassio'] }))")
    pg.wait_for_selector('.lz-dom .lz-q', timeout=15000); parte(pg); return ctx, pg
def pronta(pg): pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar'); pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
def parte(pg): pg.wait_for_function("() => !!document.querySelector('.lz-voce')"); pg.evaluate("() => __accendi()"); pg.wait_for_function("() => __tts.active()")
def secondo(pg): pg.evaluate("() => { __passo(); __passo(); }"); pg.wait_for_function("() => document.querySelector('.lz p.ora')?.textContent.startsWith('I canali')")
def dopo(pg, js, m, arg=None):
    try: pg.wait_for_function(js, arg=arg, timeout=6000); si = True
    except Exception as e: si = False; print('      ', str(e)[:60], pg.evaluate("() => [__s.letture.length, __s.letture.at(-1).r[0].id, document.querySelector('.lz-voce-n')?.textContent, document.querySelector('.lz-voce [data-az=pausa]')?.textContent]"))
    ok(si, m)
ULT = "([id, v]) => { const l = __s.letture.at(-1).r; return __tts.active() && !__pau && l[0].id === id && (l[0].voice || '') === v; }"
DICE = "t => document.querySelector('.lz-voce [data-az=pausa]')?.textContent === t"
def riprendi(pg): pg.locator('.lz-voce [data-az=pausa]').click()
def foglio_voce(pg):
    pg.locator('[data-az="ascolta"]').click(button='right'); v = pg.locator('.lungo-menu').get_by_text('Scegli la voce'); pg.wait_for_function("() => performance.now() - lungoAppena > 600"); v.click(); s = pg.get_by_label('Voce per Ascolta'); s.wait_for(); return s
def chiudi_foglio(pg): pg.locator('.foglio').get_by_role('button', name=re.compile('^(Chiudi|Annulla)$')).first.click(); pg.wait_for_selector('.foglio-sfondo', state='detached')
CARTE = """() => { Stato.salva({ id: 'mz-in', type: 'mazzo', updatedAt: 0, nome: 'Mazzo', modoCarte: 'gira' }, true); const i = imp(); i.modoCarte = 'gira'; Stato.salva(i, true);
  Carte.riempi('mz-in', [{ f: 'Che cosa fa la pompa?', r: 'Porta fuori 3 sodio.', tag: 't' }, { f: 'Dove nasce il plesso?', r: 'Dalle radici.', tag: 't' }]); avviaCarte(['mz-in'], 'Mazzo'); }"""
def fine(ctx, pg, n): ok(not pg.er, n + ' nessun errore di pagina %s' % pg.er[:2]); ctx.close()

with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx, pg = lezione(b); pg.evaluate("() => __passo()"); guai = []
    for w, h in ((780, 360), (360, 780), (1180, 820), (820, 1180)):
        pg.set_viewport_size({'width': w, 'height': h})
        try: pg.wait_for_function("""w => { if (innerWidth !== w) return false; const p = document.querySelector('.lz p.ora')?.getBoundingClientRect(); if (!p || p.top < 0 || p.bottom > innerHeight || document.documentElement.scrollWidth > innerWidth) return false;
            return [...document.querySelectorAll('.lz-voce button, .lz-voce input')].filter(e => e.checkVisibility()).every(e => { const r = e.getBoundingClientRect(); return r.right <= innerWidth + 1 && r.left >= -1 && r.bottom <= innerHeight + 1; }); }""", arg=w, timeout=4000)
        except Exception as e: guai.append((w, h, str(e)[:40]))
    ok(not guai, 'D7 girato quattro volte: comandi interi e paragrafo in vista %s' % guai)
    ok(pg.evaluate("() => [__s.letture.length, __s.ev.filter(x => x !== 'stop').length, __tts.active()]") == [1, 0, True], 'D7 la lettura è rimasta una sola, mai interrotta'); fine(ctx, pg, 'D7')

    ctx, pg = lezione(b); secondo(pg); fa(pg, 'scrivi', random); dopo(pg, DICE, 'E2 domanda iniziata: la voce aspetta', 'Riprendi')
    foglio_voce(pg).select_option('airy'); chiudi_foglio(pg); dopo(pg, DICE, 'E2 voce cambiata: aspetta ancora', 'Riprendi'); riprendi(pg); dopo(pg, ULT, 'E2 «Riprendi»: stesso paragrafo, voce nuova', ['p1', 'airy']); fine(ctx, pg, 'E2')

    for c, detto in (('unavailable', 'non risponde'), ('rate_limited', 'al limite'), ('network', 'non risponde')):
        ctx, pg = lezione(b, extra=(GUASTO,)); secondo(pg); pg.evaluate("c => __rompi(c)", c)
        dopo(pg, "t => document.querySelector('.lz-voce [data-az=pausa]')?.textContent === 'Riprendi' && document.querySelector('#avvisi')?.textContent.includes(t)", 'C7 %s: lo dice e c’è «Riprendi»' % c, detto); riprendi(pg); dopo(pg, ULT, 'C7 %s: riparte dallo stesso paragrafo' % c, ['p1', '']); fine(ctx, pg, 'C7')

    ctx, pg = lezione(b); secondo(pg); foglio_voce(pg).select_option('airy'); pg.evaluate("() => __spegni()"); chiudi_foglio(pg); dopo(pg, "() => document.querySelector('.lz-voce-n').textContent === 'Accendi l’audio'", 'C8 audio spento: la barra lo dice')
    pg.evaluate("() => __accendi()"); dopo(pg, ULT, 'C8 riacceso: stesso paragrafo, voce nuova', ['p1', 'airy']); fine(ctx, pg, 'C8')

    ctx, pg = lezione(b, prima="() => { const v = caricaChunk; caricaChunk = (f, ...x) => f === 'leggio.js' ? Promise.reject(Error('rete')) : v(f, ...x); }"); secondo(pg)
    ok(pg.locator('.lg').count() == 0, 'D6 il leggio non c’è davvero'); pg.evaluate("() => __passo()"); dopo(pg, DICE, 'D6 senza leggio legge fino in fondo', 'Riascolta'); fine(ctx, pg, 'D6')

    ctx, pg = lezione(b); secondo(pg); pg.wait_for_function("() => Lezione.tutte()[0]?.schermate[0].testo"); pronta(pg); pg.evaluate("() => caricaChunk('lezione.js', () => typeof Lezione !== 'undefined').then(() => { const l = Lezione.tutte()[0]; return Lezione.apri(l.fileId, l.pagine); })"); parte(pg)
    dopo(pg, "() => { const l = __s.letture.at(-1).r; return l[0].id === 't' && l[0].text.startsWith('Concetto 1 di 2') && l.length === 3; }", 'E7 ricaricata a metà: riparte dal titolo dello stesso concetto'); fine(ctx, pg, 'E7')

    ctx, pg = lezione(b); secondo(pg); pg.wait_for_function("() => Stato.tutti('lezione').some(l => l.schermate[0].testo)")
    pg.evaluate("() => { const l = structuredClone(Stato.tutti('lezione')[0]); l.updatedAt = Date.now() + 60000; const d = l.schermate[0].domande[0]; d.scelta = d.giusta; d.esiti = [1]; Stato.unisci([l]); }"); calma(pg); calma(pg)
    ok(pg.evaluate("() => [__s.letture.length, __tts.active(), document.querySelector('.lz p.ora')?.textContent.startsWith('I canali')]") == [1, True, True], 'E9 risposta arrivata da un altro dispositivo: la lettura continua, una sola')
    pg.evaluate("() => __passo()"); dopo(pg, DICE, 'E9 e finisce', 'Riascolta'); fine(ctx, pg, 'E9')

    ctx, pg = lezione(b, extra=(SR,)); secondo(pg); pg.locator('.lz-voce .masc-tasto').click(button='right'); pg.wait_for_function("() => performance.now() - lungoAppena > 600"); pg.locator('.lungo-menu').get_by_text('Detta').click(); pg.wait_for_function("() => window.__mic")
    ok(pg.evaluate("() => __mic.parlava") is False, 'E11 al via del microfono la voce tace già'); calma(pg); ok(not pg.evaluate("() => LezioneVoce.parla"), 'E11 e resta zitta mentre si detta')
    chiudi_foglio(pg); dopo(pg, DICE, 'E11 chiusa la chat c’è «Riprendi»', 'Riprendi'); riprendi(pg); dopo(pg, ULT, 'E11 «Riprendi»: stesso paragrafo', ['p1', '']); fine(ctx, pg, 'E11')
    ctx, pg = lezione(b, extra=(SR,)); pg.evaluate("() => document.querySelectorAll('dialog.visore').forEach(d => d.close())"); pg.wait_for_function("() => !__tts.active()"); pg.evaluate("() => document.querySelectorAll('.visore').forEach(x => x.remove())")
    pg.evaluate("() => Stato.salva({ id: 'qc-in', type: 'qcreato', updatedAt: 0, titolo: 'Quiz', materia: 'Fisiologia', argomento: 'x', cosa: 'mcq', fonti: [], creato: '2026-12-20', modelli: [], scartate: 0, domande: [{ id: 'in-q1', sk: 'qc-in', t: 'mcq', lv: 'Sbarramento', q: 'Quale ione esce?', o: ['Il potassio', 'Il sodio', 'Il calcio', 'Il cloro'], e: 'Esce il potassio.', cit: [{ t: 'x', f: 'fisio.pdf, p. 11' }] }] }, true)")
    pg.evaluate("async () => { window.__mic = null; await caricaStrumentiQuiz(); CreaQuiz.apri(Stato.prendi('qc-in')); }"); pg.wait_for_selector('.qz-opz-b'); pg.wait_for_function("() => __tts.active()")
    pg.locator('dialog.con-wind:has(.qz-opz-b) .masc-tasto').click(button='right'); pg.wait_for_function("() => performance.now() - lungoAppena > 600"); pg.locator('.lungo-menu').get_by_text('Detta').click(); pg.wait_for_function("() => window.__mic")
    ok(pg.evaluate("() => __mic.parlava") is False, 'E11 anche nel quiz: al via del microfono la voce tace già'); fine(ctx, pg, 'E11 quiz')
    ctx, pg = lezione(b, extra=(SR,)); pg.evaluate("() => document.querySelectorAll('dialog.visore').forEach(d => d.close())"); pg.wait_for_function("() => !__tts.active()"); pg.evaluate("() => document.querySelectorAll('.visore').forEach(x => x.remove())"); pg.evaluate(CARTE); pg.wait_for_selector('.carta'); pg.wait_for_function("() => __tts.active()")
    ok(pg.locator('dialog:has(.carta) .masc-tasto').count() == 0, 'E11 nelle flashcard Wind non c’è'); pg.evaluate("() => { window.__mic = null; Mascotte.apri(undefined, true); }"); pg.wait_for_function("() => window.__mic")
    ok(pg.evaluate("() => __mic.parlava") is False, 'E11 flashcard: al via del microfono la voce tace già'); fine(ctx, pg, 'E11 flashcard')
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else '%d FALLITI' % len(err)); raise SystemExit(1 if err else 0)
