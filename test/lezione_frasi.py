"""22/12/2026 (utente: «il fatto che appaia già tutto evidenziato non mi piace»; ok a «per frase», in prova e spento all'inizio): su iPhone e iPad
l'evidenziatore della lezione può andare frase per frase. La pagina cambia una volta sola a frase, nel silenzio tra due frasi, perché lì ogni ridisegno
interrompe la voce (test/lezione_ferma.py).
- A divisione in frasi, italiano e inglese, più materie: sigle, numeri, iniziali e pezzi corti non fanno una pausa in mezzo;
- B spento (com'è all'inizio): le righe mandate alla voce sono quelle di prima, una per paragrafo, e lo sfondo è del paragrafo;
- C acceso dal 🔊 tenuto premuto: una riga per frase; dentro la frase la pagina è ferma; nel silenzio cambia una volta e onLine non la ricambia;
- D senza il segnale di silenzio decide onLine; in pausa non avanza; velocità, salto e fine come prima;
- E oltre 90 righe si torna ai paragrafi; voce del sistema: una frase alla volta; spento a metà: si riparte dallo stesso paragrafo;
- F Altro › Aspetto ha la stessa scelta; sul computer la scelta non c'è.
Simulati: window.claude (lezione e voce), iPad = CSS.supports('-webkit-touch-callout'). Come suona si giudica solo su un iPad."""
import os
QUI = os.path.dirname(os.path.abspath(__file__)); src = open(os.path.join(QUI, 'lezione_lettore.py'), encoding='utf8').read()
exec(compile(src[src.index('import json'):src.index('with sync_playwright()')], 'lezione_lettore.py', 'exec'))
P1 = ['Il potenziale a riposo nasce dai gradienti degli ioni [p. 1].', 'Il *potassio* esce dai canali aperti, come si vede in Fig. 3 del libro.', 'Per questo l\'interno resta negativo rispetto all\'esterno [p. 2].']
P2 = ['I canali del potassio lo rendono negativo [p. 2].', 'Quando si chiudono, la cellula si depolarizza un poco.']
VECCHIO = "'Il potenziale a riposo nasce dai gradienti degli ioni [p. 1].\\n\\nI canali del potassio lo rendono negativo [p. 2].'"
assert VECCHIO in SAMPLE
SAMPLE = SAMPLE.replace(VECCHIO, json.dumps(' '.join(P1) + '\n\n' + ' '.join(P2)))
IPAD = "(() => { const s = CSS.supports.bind(CSS); CSS.supports = (...a) => a[0] === '-webkit-touch-callout' || s(...a); })()"
# contatore: cambi del documento ed evidenziature da quando si azzera
CONTA = """() => { const c = window.__c = { cambi: 0, hl: 0 }, set = CSS.highlights.set; CSS.highlights.set = function (...a) { c.hl++; return set.apply(this, a); };
  new MutationObserver(l => c.cambi += l.length).observe(document.querySelector('dialog[open]'), { subtree: true, childList: true, attributes: true, characterData: true }); }"""
AZZERA = "() => new Promise(r => setTimeout(() => { __c.cambi = __c.hl = 0; r(); }, 0))"
VOCE = """async ([da, a]) => { for (let ms = da; ms <= a; ms += 100) { __pos(ms); await new Promise(r => setTimeout(r, 40)); } }"""
HL = "() => { const h = CSS.highlights.get('lz-detto'); return h ? [...h].map(r => r.toString()).join('|') : ''; }"
piatto = lambda t: re.sub(r'\s+', ' ', re.sub(r'\s*\[p\. \d\]\.?|\*', '', t)).strip(' .')
CASI = [
    ('La cellula usa ATP come moneta energetica. La pompa sposta tre ioni sodio alla volta.', 2),
    ('Lo schema completo della pompa si trova in Fig. 3 e nella Tab. A del capitolo sul trasporto.', 1),
    ('Molti batteri, per es. E. coli e S. Typhi, crescono bene a pH 7.4 con 1,5 g di glucosio, vedi p. 12.', 1),
    ('Il trattato fu firmato dopo ca. 30 anni di guerra, cfr. Rossi, vol. II. Le potenze europee ne uscirono indebolite.', 2),
    ('Perché il prezzo sale quando la domanda cresce? Perché chi vende trova più compratori disposti a pagare!', 2),
    ('La derivata misura la pendenza… Ma vale solo dove la funzione è continua e liscia.', 2),
    ('Il giudice decide secondo la legge. No. Decide anche secondo equità quando la legge lo permette.', 1),
    ('The enzyme lowers the activation energy, as Dr. Smith showed. Its shape does not change at the end.', 2),
    ('Supply shifts to the right, e.g. after a good harvest, vs. Fig. 2 in the text above.', 1),
    ('Kant writes: «Dare to know.» This motto sums up the whole Enlightenment for many readers.', 1),
    ('He asked "Who governs the city when the king is away?" The answer took three hundred years.', 2),
]

def apri(b, larg=1180, alt=820, ipad=True, frasi=None, claude=True):
    ctx = b.new_context(viewport={'width': larg, 'height': alt}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    if ipad: ctx.add_init_script(IPAD)
    ctx.add_init_script(SAMPLE); ctx.add_init_script(TTS if claude else 'window.__tts = null;'); ctx.add_init_script("try { localStorage.setItem('imc-mascotte', '1'); } catch (e) {}")
    pg = ctx.new_page(); perr = []; pg.on('pageerror', lambda e: perr.append(str(e))); pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())"); pg.evaluate(LIBRO, ['lz-bio', 'Fisiologia', 'Fisiologia', BIO])
    if frasi: pg.evaluate("() => localStorage.setItem('imc-voce-frasi', '1')")
    pg.evaluate("() => Promise.all([caricaChunk('lezione.js', () => typeof Lezione !== 'undefined'), caricaChunk('voce-studio.js', () => typeof VoceStudio !== 'undefined'), Ascolta.pronuncia()])")
    if not claude: pg.evaluate("() => { window.__dette = []; VoceStudio.dici = t => new Promise(ok => { __dette.push(t[0]); window.__fine = ok; }); }")
    pg.evaluate("() => { localStorage.setItem('imc-ascolta', '1'); Lezione.apri('lz-bio', [1, 2, 3], { titolo: 'Membrana', concetti: ['potenziale di membrana', 'pompa sodio potassio'] }); }")
    pg.wait_for_selector('.lz-dom .lz-q', timeout=15000)
    if claude:
        aspetta(pg, "() => __s.sb > 0 && !!document.querySelector('.lz-voce .masc-tasto')"); pg.evaluate('() => __accendi()'); aspetta(pg, '() => __s.letture.length === 1')
    return ctx, pg, perr
ORA = lambda t: "() => (document.querySelector('.lz-testo p.ora') || {}).textContent?.startsWith('%s')" % t
SFONDO = "() => !/^(rgba\\(0, 0, 0, 0\\)|transparent)$/.test(getComputedStyle(document.querySelector('.lz-testo p.ora')).backgroundColor)"

with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx, pg, perr = apri(b)
    for t, n in CASI:
        f = pg.evaluate('t => Pronuncia.frasi(t)', t); ok(len(f) == n and ' '.join(f) == t, 'A %d fras%s: %s' % (n, 'e' if n == 1 else 'i', f))

    r = pg.evaluate('() => __s.letture[0].r')
    ok([(x['id'], x.get('gapBeforeMs'), x['text']) for x in r] == [('t', None, 'Concetto 1 di 2: potenziale di membrana.'),
        ('p0', 600, 'Il potenziale a riposo nasce dai gradienti degli ioni. Il potassio esce dai canali aperti, come si vede in Fig. 3 del libro. Per questo l\'interno resta negativo rispetto all\'esterno.'),
        ('p1', 600, 'I canali del potassio lo rendono negativo. Quando si chiudono, la cellula si depolarizza un poco.'), ('q', 600, 'Ora le domande sullo schermo.')], 'B spento: una riga per paragrafo, come prima (%s)' % [x['id'] for x in r])
    pg.evaluate('() => __passo()'); aspetta(pg, ORA('Il potenziale'))
    ok(pg.evaluate(SFONDO) and pg.evaluate(HL) == '', 'B spento: evidenziato il paragrafo intero')

    # C. si accende dal 🔊 tenuto premuto, mentre legge p0
    pg.locator('dialog[open] [data-az="ascolta"]').click(button='right'); voce = pg.locator('.lungo-voce', has_text='Evidenzia per frase'); voce.wait_for()
    ok(pg.locator('.lungo-voce').count() <= 6, 'C il menu del 🔊 resta entro 6 voci (%d)' % pg.locator('.lungo-voce').count())
    aspetta(pg, '() => performance.now() - lungoAppena > 520')   # lungo(): il clic subito dopo il tocco prolungato è ignorato
    voce.click(); aspetta(pg, '() => __s.letture.length === 2'); r = pg.evaluate('() => __s.letture[1].r')
    ok([(x['id'], x.get('gapBeforeMs')) for x in r] == [('p0', None), ('p0.1', 300), ('p0.2', 300), ('p1', 600), ('p1.1', 300), ('q', 600)], 'C acceso: una riga per frase, dal paragrafo che si sentiva (%s)' % [(x['id'], x.get('gapBeforeMs')) for x in r])
    ok(all(x.get('language') == 'it' for x in r) and '*' not in ''.join(x['text'] for x in r) and '[p' not in ''.join(x['text'] for x in r), 'C lingua su ogni riga, niente asterischi né pagine a voce')
    aspetta(pg, ORA('Il potenziale')); aspetta(pg, "() => CSS.highlights.has('lz-detto')"); h1 = pg.evaluate(HL)
    ok(piatto(h1) == piatto(P1[0]) and not pg.evaluate(SFONDO), 'C evidenziata solo la prima frase (%r)' % h1)
    pg.evaluate("() => document.querySelectorAll('.lungo-sfondo').forEach(x => x.remove())"); aspetta(pg, "() => !document.querySelector('dialog[open]').getAnimations({ subtree: true }).some(a => a.playState === 'running' && a.effect.getTiming().iterations !== Infinity)")
    pg.evaluate(CONTA); pg.evaluate(AZZERA); pg.evaluate(VOCE, [0, 3300]); c = pg.evaluate('() => ({ ...__c })')
    ok(c == {'cambi': 0, 'hl': 0}, 'C mentre la frase suona la pagina è ferma (%s)' % c)
    aspetta(pg, '() => __c.hl === 1'); c = pg.evaluate('() => ({ ...__c })'); h2 = pg.evaluate(HL)
    ok(c == {'cambi': 0, 'hl': 1} and piatto(h2) == piatto(P1[1]), 'C nel silenzio passa alla seconda frase, un solo cambio (%s, %r)' % (c, h2))
    pg.evaluate('() => __passo()'); pg.evaluate("() => new Promise(r => setTimeout(r, 0))"); c = pg.evaluate('() => ({ ...__c })')
    ok(c == {'cambi': 0, 'hl': 1}, 'C il primo suono della seconda frase non ridisegna (%s)' % c)

    # D. all'inizio della frase un vuoto non la fa avanzare; senza segnale decide onLine; in pausa resta ferma
    pg.evaluate(VOCE, [0, 600]); pg.evaluate("() => new Promise(r => setTimeout(r, 400))")
    ok(pg.evaluate('() => __c.hl') == 1, 'D un vuoto a inizio frase non fa avanzare')
    pg.evaluate(VOCE, [3000, 3600]); pg.get_by_role('button', name='Pausa').first.click(); pg.evaluate("() => new Promise(r => setTimeout(r, 400))")
    ok(pg.evaluate('() => __c.hl') == 1 and piatto(pg.evaluate(HL)) == piatto(P1[1]), 'D in pausa resta sulla frase che si sente')
    pg.get_by_role('button', name='Riprendi').first.click(); aspetta(pg, "() => __s.ev.includes('resume')")
    pg.evaluate('() => __passo()'); h3 = pg.evaluate(HL)
    ok(piatto(h3) == piatto(P1[2]), 'D senza segnale di silenzio decide il primo suono (%r)' % h3)
    ok(pg.evaluate(TRATTI)[0] == [True, 'scaleX(0)'], 'D barra a paragrafi: il primo non è ancora «letto»')
    pg.locator('[data-az="ritmo"]').first.click(); aspetta(pg, "() => __s.ev.some(e => e === 'rate:1.25')")
    ok(pg.evaluate('() => __s.letture.length') == 2 and piatto(pg.evaluate(HL)) == piatto(P1[2]), 'D la velocità cambia dal vivo, senza ripartire')
    pg.evaluate(VOCE, [2600, 3200]); aspetta(pg, ORA('I canali'))
    x = [pg.evaluate(TRATTI), piatto(pg.evaluate(HL))]; ok(x == [[[False, 'scaleX(1)'], [True, 'scaleX(0)']], piatto(P2[0])], 'D nel silenzio tra i paragrafi: primo tratto pieno, prima frase del secondo (%s)' % x)
    pg.get_by_role('button', name='Paragrafo prima').click(); aspetta(pg, '() => __s.letture.length === 3'); r = pg.evaluate('() => __s.letture[2].r.map(x => x.id)')
    ok(r[0] == 'p0', 'D ‹ torna all\'inizio del paragrafo prima (%s)' % r); aspetta(pg, ORA('Il potenziale'))
    pg.evaluate('() => { __passo(); __passo(); }')
    pg.evaluate('() => { document.querySelectorAll(".lungo-sfondo").forEach(x => x.remove()); Ascolta.mettiFrasi(false); }'); aspetta(pg, '() => __s.letture.length === 4'); aspetta(pg, ORA('Il potenziale'))
    ok(pg.evaluate('() => __s.letture[3].r.map(x => x.id)') == ['p0', 'p1', 'q'] and pg.evaluate(SFONDO) and pg.evaluate(HL) == '', 'E spento a metà: riparte dallo stesso paragrafo, intero')
    pg.evaluate('() => { while (__passo()); }'); aspetta(pg, "() => !document.querySelector('.lz-testo p.ora')")
    ok(pg.evaluate(TRATTI) == [[False, 'scaleX(1)']] * 2 and pg.evaluate(HL) == '', 'D fine: tratti pieni, niente di evidenziato')
    ok(not perr, 'nessun errore di pagina (%s)' % perr[:2]); ctx.close()

    # E. 360 px, acceso da prima; oltre 90 righe
    ctx, pg, perr = apri(b, 360, 780, frasi=True); pg.evaluate('() => __passo()'); aspetta(pg, ORA('Il potenziale'))
    ok(piatto(pg.evaluate(HL)) == piatto(P1[0]) and pg.evaluate('() => document.documentElement.scrollWidth <= 360'), 'E 360 px: prima frase evidenziata, niente scorrimento laterale')
    pg.evaluate("() => { Pronuncia.frasi = t => t.split(' ').flatMap(x => [x, x, x, x]); const n = __s.letture.length; Ascolta.mettiFrasi(false); Ascolta.mettiFrasi(true); }")
    aspetta(pg, ORA('Il potenziale')); r = pg.evaluate('() => __s.letture.at(-1).r.map(x => x.id)')
    ok(r == ['p0', 'p1', 'q'] and pg.evaluate(SFONDO), 'E oltre 90 righe: paragrafi interi (%s)' % r[:5]); ok(not perr, 'nessun errore di pagina (%s)' % perr[:2]); ctx.close()

    ctx, pg, perr = apri(b, frasi=True, claude=False); aspetta(pg, '() => __dette.length === 1')
    for n in (2, 3): pg.evaluate('() => __fine()'); aspetta(pg, '() => __dette.length === %d' % n)
    ok(piatto(pg.evaluate('() => __dette[2]')) == piatto(P1[1]) and piatto(pg.evaluate(HL)) == piatto(P1[1]), 'E voce del sistema: una frase alla volta (%r)' % pg.evaluate(HL)); ok(not perr, 'nessun errore di pagina (%s)' % perr[:2]); ctx.close()

    # F. Aspetto e computer
    for ipad in (True, False):
        ctx, pg, perr = apri(b, ipad=ipad, frasi=not ipad)
        if not ipad:
            ok(pg.evaluate('() => __s.letture[0].r.map(x => x.id)') == ['t', 'p0', 'p1', 'q'], 'F computer: righe a paragrafi anche con la scelta salvata')
            pg.locator('dialog[open] [data-az="ascolta"]').click(button='right'); pg.locator('.lungo-voce', has_text='Scegli la voce').wait_for(); ok(pg.locator('.lungo-voce', has_text='Evidenzia').count() == 0, 'F computer: la scelta non c\'è nel menu')
        pg.reload(); pg.wait_for_selector('.tabbar'); pg.click('.tabbar >> text=Altro'); pg.click('.riga-gruppo >> text=Aspetto'); pg.get_by_role('button', name=re.compile('^Suoni e voce: ')).click(); pg.locator('.foglio .riga', has_text='Velocità della voce').wait_for()
        riga = pg.locator('.foglio .riga', has_text='Evidenziatore della lezione')
        if ipad:
            ok(riga.count() == 1 and riga.locator('select').input_value() == '', 'F Aspetto su iPad: «Per paragrafo» all\'inizio'); riga.locator('select').select_option('1'); ok(pg.evaluate('() => Ascolta.frasi()'), 'F Aspetto: «Per frase» si salva')
        else: ok(riga.count() == 0, 'F computer: la scelta non c\'è in Aspetto')
        ok(not perr, 'nessun errore di pagina (%s)' % perr[:2]); ctx.close()
    b.close()
print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); raise SystemExit(1 if err else 0)
