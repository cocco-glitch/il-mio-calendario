"""23/12/2026: la spiegazione non dipende dalle figure. In Claude un PDF oltre i 10 MB arriva a blocchi da Drive, senza tempo massimo: se un blocco non
risponde mai, o viene rifiutato, la lezione restava su «Wind scrive…».
Build vera dell'artefatto a 360 px, pdf.js vero. Simulati: `sample` (nessuna AI vera) e il connettore Drive (indice e blocchi del PDF).
- A blocco che non risponde mai, blocco rifiutato, indice che non risponde: la spiegazione arriva;
- F pagine senza didascalie: 2 secondi, non 15;
- E senza il testo salvato (lo dà solo il PDF): blocco rifiutato → l'errore con «Prova di nuovo», non un'attesa senza fine;
- B blocco pronto: a Claude arriva la figura, come prima;
- C file in blocchi piccoli, ognuno rifiutato a turno: la spiegazione arriva subito, senza aspettare i 15 secondi, e dopo un rifiuto la figura si può riavere;
- G «Prova di nuovo» dopo un blocco muto o rifiutato: la seconda volta si chiede davvero, e la lezione si apre;
- H voce accesa, figura lenta: mentre la voce parla la pagina sta ferma; la figura entra da sé alla pausa, a fine lettura o spegnendo la voce. Voce di Claude;
- I matrice blocco lento, muto, rifiutato × voce accesa e spenta × testo salvato o no: mai un'attesa senza fine, mai una figura persa;
- M Drive torna a rispondere: basta riaprire la lezione, senza riavviare l'app;
- L Wind nel lettore: se la figura della pagina non arriva, la domanda parte lo stesso;
- D figura arrivata tardi: il testo che si legge non si sposta; un avviso con «Mostra» la fa entrare quando lo decide lo studente.
Uso: python3 test/lezione_figure_lente.py"""
import os, re
QUI = os.path.dirname(os.path.abspath(__file__)); leggi = lambda n: open(os.path.join(QUI, n), encoding='utf8').read(); src = leggi('lezione_lettore.py')
exec(compile(src[src.index('import json'):src.index('with sync_playwright()')], 'lezione_lettore.py', 'exec'))
ns = {}; exec(re.search(r"^def pdf\(.*?(?=^SAMPLE = )", leggi('lezione_figure.py'), re.S | re.M).group(0).replace("('Figura', 'Table')", "('Figur', 'Tab')"), ns)
import base64, time
IT = ('Anatomia', 'fasci e figura', [['Il plesso brachiale'], ['I tronchi si dividono e formano i fasci.', 'Figura 2.1 I tronchi diventano fasci'], ['Il braccio']], 'La Figura 2.1 mostra i fasci [p. 2].\\n\\nIl nervo mediano nasce da due fasci [p. 2].')
EN = ('Economia', 'demand and price', [['Demand'], ['When price rises buyers purchase less.', 'Figure 2.1 The demand curve slopes down'], ['Supply']], 'La Figure 2.1 scende: a prezzi alti si compra meno [p. 2].\\n\\nIl prezzo guida la scelta [p. 2].')
CLAUDE = """([modo, ms, pdf, tx]) => { window.__chieste = []; window.__img = null; window.__rif = modo === 'turno' ? ms : 0; let nB = 0; const BL = modo === 'turno' ? 1024 : 9e6, via = new Promise(ok => { window.__via = ok; }), mai = new Promise(() => {}), pausa = t => new Promise(r => setTimeout(r, t));
  window.claude = { use: async c => c === 'sample' ? async (t, o) => { const p = t.map(x => typeof x.content === 'string' ? x.content : JSON.stringify(x.content)).join('\\n'); if (!p.includes('domande di verifica')) __img ??= (o.images || []).length;
      return { text: p.includes('domande di verifica') ? JSON.stringify({ domande: [], perche: { q: 'Perché?', attesa: 'Perché sì [p. 2].' } }) : tx, modelTierApplied: o.modelTier, modelApplied: null }; }
    : c === 'tts' ? window.__tts || null : c === 'mcp' ? { callTool: async (s, tool, a) => { __chieste.push(tool + ' ' + (a.fileId || a.query || '')); const b64 = x => btoa(x); if (window.__poi) modo = 'ok'; if (modo === 'muto') await mai;
      if (tool === 'get_file_metadata') return { payload: { id: a.fileId, modifiedTime: 'v1' } };
      if (tool === 'search_files') { const q = /title contains '([^']+)'/.exec(a.query); return { payload: { files: q && q[1].startsWith('pezzi-') ? [{ id: 'indice', title: q[1] }] : a.query.includes('dispensa') ? [{ id: 'drv1', title: 'dispensa.pdf', mimeType: 'application/pdf', modifiedTime: 'v1' }] : [] } }; }
      if (a.fileId === 'indice') { if (modo === 'indice') await mai; return { payload: { content: b64(JSON.stringify({ formato: 'imc-blocchi-1', id: 'drv1', modificato: 'v1', byte: atob(pdf).length, blocco: BL, blocchi: Array.from({ length: Math.ceil(atob(pdf).length / BL) }, (_, j) => 'b' + (j + 1)), completo: true, pagine: 3 })), mimeType: 'application/json' } }; }
      if (modo === 'turno') { if (++nB === __rif) throw Object.assign(Error('request failed'), { code: 'x' }); const j = (+a.fileId.slice(1) - 1) * BL; return { payload: { content: btoa(atob(pdf).slice(j, j + BL)), mimeType: 'application/octet-stream' } }; }
      if (a.fileId === 'b1') { if (modo === 'tardi') await via; if (modo === 'mai') await mai; await pausa(ms); if (modo === 'rifiuta') throw Object.assign(Error('request failed'), { code: 'x' }); return { payload: { content: pdf, mimeType: 'application/octet-stream' } }; }
      throw Error('non previsto ' + tool); } } : null }; }"""
APRI = """async ([nome, conc, pag, salvato, scritta]) => { await caricaFontiStudio(); await Promise.all([Stato.salva({ id: 'ft', type: 'libro', updatedAt: 0, nome, materia: nome, fonte: 'auto', pdf: [{ nome: 'dispensa.pdf', id: 'drv1', versione: 'v1', pagine: 3 }] }), salvato && TestoPdf.inCache('drv:drv1@v1', 'eol', pag)]);
  await caricaChunk('lezione.js', () => typeof Lezione !== 'undefined'); window.__t0 = performance.now(); if (scritta) await Stato.salva({ id: Lezione.idDi('ft', [2]), type: 'lezione', v: 1, updatedAt: 0, fileId: 'ft', pagine: [2], titolo: 'Prova', materia: nome, livello: 'media', pos: 0, schermate: [conc, conc + ' 2'].map(c => ({ concetto: c, pagine: [2], testo: scritta, livello: 'media', domande: [{ q: 'Che cosa?', opts: ['a', 'b'], giusta: 'a' }] })) });
  Lezione.apri('ft', [2], { titolo: 'Prova', concetti: [conc] });
  new MutationObserver(() => { if (!window.__t1 && document.querySelector('.lz-testo p')) window.__t1 = performance.now(); }).observe(document.body, { subtree: true, childList: true }); }"""
# le scadenze lunghe (10 s e oltre) durano un decimo: il resto resta in tempo vero
CORTO = "(() => { const s = window.setTimeout; window.setTimeout = (f, t, ...a) => s(f, t >= 1e4 ? t / 10 : t, ...a); })()"
with sync_playwright() as pw:
    b = pw.chromium.launch()
    def prova(L, modo, ms=0, entro=20, salvato=True, voce=False, scritta=False, corto=False):
        ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); ctx.add_init_script(MASCOTTE_SPENTA); voce and ctx.add_init_script(TTS + "; localStorage.setItem('imc-ascolta', '1')"); corto and ctx.add_init_script(CORTO)
        ctx.add_init_script('(%s)(%s)' % (CLAUDE, json.dumps([modo, ms, base64.b64encode(bytes(ns['pdf'](L[2]))).decode(), L[3].replace('\\n', '\n')])))
        pg = ctx.new_page(); pg.perr = []; pg.on('pageerror', lambda e: pg.perr.append(str(e))); pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar'); pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
        pg.evaluate(APRI, [L[0], L[1], ['\n'.join(r) for r in L[2]], salvato, L[3].replace('\\n', '\n') if scritta else ''])
        if corto: return ctx, pg, None
        try: pg.wait_for_function("() => window.__t1", timeout=entro * 1000)
        except Exception as e:
            if 'Timeout' not in str(e): raise
        return ctx, pg, pg.evaluate("() => [window.__t1 ? Math.round(__t1 - __t0) : null, __img, __chieste.filter(x => x.startsWith('download'))]")
    for nome, L in (('IT, anatomia', IT), ('EN, economia', EN)):
        for modo in ('mai', 'rifiuta', 'indice') if L is IT else ('rifiuta',):
            ctx, pg, x = prova(L, modo); ok(x[0] is not None and not pg.perr, 'A %s, %s: la spiegazione arriva (ms, figure mandate, letture: %s) %s' % (nome, modo, x, pg.perr[:1])); ctx.close()
        ctx, pg, x = prova(L, 'ok'); ok(x[0] is not None and x[1] == 1, 'B %s, blocco pronto: a Claude arriva la figura (%s)' % (nome, x)); ctx.close()
    ctx, pg, x = prova((IT[0], IT[1], [IT[2][0], ['I tronchi si dividono e formano i fasci del plesso brachiale nel cavo ascellare.'], IT[2][2]], 'I fasci nascono dai tronchi [p. 2].'), 'mai'); ok(x[0] is not None and x[0] < 4000, 'F nessuna didascalia: testo dopo %s ms' % x[0]); ctx.close()
    ctx, pg, x = prova(IT, 'rifiuta', entro=1, salvato=False); pg.wait_for_function("() => [...document.querySelectorAll('.visore button')].some(b => b.textContent === 'Prova di nuovo')", timeout=8000); ok(not pg.perr, 'E senza testo salvato, blocco rifiutato: errore con «Prova di nuovo»'); ctx.close()
    k, visti = 1, []
    while k < 12:
        ctx, pg, x = prova(EN, 'turno', k); n = sum(' b' in r for r in x[2])
        if n < k: ctx.close(); break
        visti.append(x[0]); pg.evaluate("() => { __rif = 0; }"); u = pg.evaluate("async () => { const l = Stato.prendi('ft'); return !!await PaginaLibro.immagine(l, 2); }")
        ok(x[0] is not None and x[0] < 8000 and u and not pg.perr, 'C blocco %d rifiutato: testo dopo %s ms, poi la pagina si riapre (%s) %s' % (k, x[0], u, pg.perr[:1])); ctx.close(); k += 1
    ok(len(visti) >= 2, 'C blocchi provati: %d' % len(visti))
    P = "() => [...document.querySelectorAll('.lz-testo > p')].map(p => Math.round(p.getBoundingClientRect().top))"
    ctx, pg, x = prova(IT, 'tardi'); ok(x[0] is not None and 14000 < x[0] < 18000 and x[1] == 0, 'D figura lenta: la spiegazione parte da sola dopo %s ms' % x[0])
    pg.wait_for_function("t => performance.now() > t", arg=pg.evaluate("() => performance.now() + 2200")); p0 = pg.evaluate(P); pg.evaluate("() => __via()"); m = pg.get_by_role('button', name='Mostra', exact=True); m.wait_for(timeout=15000); ok(pg.get_by_role('button', name='Mostra le figure', exact=True).count() == 1, 'D sparito l avviso resta «Mostra le figure» in fondo alla spiegazione')
    p1 = pg.evaluate(P); ok(len(p0) == 2 and p0 == p1 and pg.locator('.lz-fig').count() == 0, 'D arrivata tardi: il testo resta dov è e compare «Mostra» (%s, %s)' % (p0, p1))
    m.click(); pg.wait_for_selector('.lz-testo .lz-fig img', timeout=15000); ok(pg.locator('.lz-rim').count() == 1 and not pg.perr, 'D «Mostra»: figura sotto il suo paragrafo e nome toccabile %s' % pg.perr[:1]); ctx.close()
    # G «Prova di nuovo»: con Drive che torna a rispondere la lezione si apre; con Drive muto l'errore arriva entro il tempo massimo
    ERR = "() => [...document.querySelectorAll('.visore button')].some(b => b.textContent === 'Prova di nuovo')"
    for modo in ('mai', 'muto', 'indice', 'rifiuta'):
        ctx, pg, _ = prova(IT, modo, salvato=False, corto=True); pg.wait_for_function(ERR, timeout=30000); s = pg.evaluate("() => Math.round((performance.now() - __t0) / 100)")
        n = pg.evaluate("() => __chieste.length"); st = pg.evaluate("() => document.querySelector('.visore [role=status]').textContent")
        ok(s <= 95 and (modo == 'rifiuta' or 'Drive non ha risposto in tempo' in st), 'G %s, testo non salvato: errore entro %d s, con la causa giusta (%s)' % (modo, s, st[:90]))
        pg.evaluate("() => { __poi = true; }"); pg.wait_for_function("t => performance.now() > t", arg=pg.evaluate("() => performance.now() + 1100")); pg.get_by_role('button', name='Prova di nuovo', exact=True).click()
        pg.wait_for_selector('.lz-testo p:not(.scheletro)', timeout=20000)
        ok(pg.evaluate("() => __chieste.length") > n and not pg.perr, 'G %s: «Prova di nuovo» chiede davvero e la lezione si apre %s' % (modo, pg.perr[:1])); ctx.close()
    ctx, pg, _ = prova(IT, 'lento', 90000, salvato=False, corto=True); pg.wait_for_function(ERR, timeout=30000); pg.wait_for_function("t => performance.now() > t", arg=pg.evaluate("() => performance.now() + 1100"))
    pg.evaluate("() => { __t0 = performance.now(); }"); pg.get_by_role('button', name='Prova di nuovo', exact=True).click(); pg.wait_for_selector('.lz-testo p:not(.scheletro)', timeout=20000); s = pg.evaluate("() => Math.round((performance.now() - __t0) / 100)")
    ok(s < 60 and not pg.perr, 'G rete lenta (90 s a blocco): al secondo tentativo vale la risposta già in arrivo, lezione dopo %d s e non 90 %s' % (s, pg.perr[:1])); ctx.close()
    # H lezione già scritta, figura in 4 s o su comando, voce accesa: niente si muove mentre parla, poi entra da sola
    FIG = "() => document.querySelectorAll('.lz-fig img').length"
    for come in ('pausa', 'fine', 'spenta', 'avanti'):
        ctx, pg, _ = prova(IT, 'tardi', voce=True, scritta=True); pg.wait_for_function("() => __s.sb > 0"); pg.evaluate("() => __accendi()"); pg.wait_for_function("() => __tts.active()")
        pg.wait_for_function("t => performance.now() > t", arg=pg.evaluate("() => performance.now() + 2300"))
        pg.evaluate("() => { window.__mosso = 0; new MutationObserver(l => { if (LezioneVoce.parla) __mosso += l.filter(m => [...m.addedNodes].some(n => n.nodeType === 1 && (n.matches('.lz-fig, .avviso, .btn') || n.querySelector('.lz-fig')))).length; }).observe(document.body, { childList: true, subtree: true }); __via(); }")
        pg.wait_for_function("t => performance.now() > t", arg=pg.evaluate("() => performance.now() + 2500")); pg.evaluate("() => __passo()"); pg.locator('.lz-voce [data-az=avanti]').click()   # da un paragrafo all'altro, e il salto: non è una pausa
        pg.wait_for_function("t => performance.now() > t", arg=pg.evaluate("() => performance.now() + 700")); prima = pg.evaluate(FIG)
        {'pausa': lambda: pg.locator('.lz-voce [data-az=pausa]').click(), 'spenta': lambda: pg.locator('[data-az=ascolta]').click(), 'avanti': lambda: pg.get_by_role('button', name='Avanti', exact=True).click(),
         'fine': lambda: pg.evaluate("() => { while (__passo()); }")}[come]()
        pg.wait_for_function("() => document.querySelectorAll('.lz-fig img').length === 1", timeout=8000)
        ok(prima == 0 and pg.evaluate("() => __mosso") == 0 and not pg.perr, 'H voce accesa, %s: ferma mentre parla, poi la figura entra da sola %s' % (come, pg.perr[:1])); ctx.close()
    # I matrice: nessuna attesa senza fine e nessuna figura persa
    for modo in ('lento', 'mai', 'rifiuta'):
        for voce in (False, True):
            ctx, pg, _ = prova(EN, 'ok' if modo == 'lento' else modo, 3000 if modo == 'lento' else 0, voce=voce, scritta=True)
            pg.wait_for_selector('.lz-testo p:not(.scheletro)', timeout=20000)
            if voce: pg.wait_for_function("() => __s.sb > 0"); pg.evaluate("() => __accendi()"); pg.wait_for_function("() => __tts.active()", timeout=8000)
            if modo == 'lento':
                pg.wait_for_function("t => performance.now() > t", arg=pg.evaluate("() => performance.now() + 5000"))
                if voce: pg.locator('.lz-voce [data-az=pausa]').click()
                else: pg.get_by_role('button', name='Mostra le figure', exact=True).click()
                pg.wait_for_selector('.lz-testo .lz-fig img', timeout=8000); esito = 'figura entrata'
            else: esito = 'testo leggibile'
            ok(not pg.perr, 'I %s, voce %s: %s %s' % (modo, 'accesa' if voce else 'spenta', esito, pg.perr[:1])); ctx.close()
    # M Drive torna a rispondere: riaperta la lezione le figure ci sono, senza riavviare l'app
    ctx, pg, x = prova(IT, 'rifiuta', scritta=True); pg.wait_for_selector('.lz-fig', timeout=8000); senza = pg.evaluate(FIG)
    pg.evaluate("() => { __poi = true; document.querySelector('dialog.visore[open]').dispatchEvent(new Event('cancel', { cancelable: true })); }"); pg.wait_for_function("() => !document.querySelector('.lz')", timeout=8000)
    pg.evaluate("() => { Lezione.apri('ft', [2], { titolo: 'Prova' }); }"); pg.wait_for_selector('.lz-testo .lz-fig img', timeout=8000)
    ok(senza == 0 and not pg.perr, 'M blocco rifiutato, poi Drive risponde: riaperta la lezione la figura c è %s' % pg.perr[:1]); ctx.close()
    # L Wind nel lettore: testo salvato, blocco muto. Misura quando la domanda arriva a Claude
    ctx, pg, _ = prova(IT, 'mai', corto=True); pg.evaluate("() => document.querySelectorAll('dialog[open]').forEach(d => d.querySelector('button')?.click())")
    pg.evaluate("""async () => { await caricaChunk('lettore.js', () => typeof Lettore !== 'undefined'); await caricaChunk('mascotte.js', () => typeof Mascotte !== 'undefined'); const l = Stato.prendi('ft'), u = window.claude.use; window.__dom = 0;
      window.claude.use = async c => c !== 'sample' ? u(c) : async (t, o) => { if (JSON.stringify(t).includes('mostra la figura di questa pagina')) __dom ||= performance.now(); return { text: '{"risposta":"Ecco."}' }; }; void Lettore.apri(l, l.pdf[0], 2); }""")
    pg.wait_for_function("() => Lettore.ora()", timeout=20000); pg.evaluate("() => { Mascotte.imposta(true); Mascotte.apri(); window.__inv = performance.now(); void Mascotte.invia('Che cosa mostra la figura di questa pagina?'); }")
    try: pg.wait_for_function("() => __dom", timeout=20000); s = pg.evaluate("() => Math.round((__dom - __inv) / 100)")
    except Exception: s = None
    ok(s is not None and s <= 20 and not pg.perr, 'L Wind nel lettore, figura che non arriva: la domanda parte dopo %s s %s' % (s, pg.perr[:1])); ctx.close()
    b.close()
print('TUTTO OK' if not err else '%d FALLITI' % len(err)); raise SystemExit(bool(err))
