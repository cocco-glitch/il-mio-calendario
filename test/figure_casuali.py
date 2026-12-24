"""24/12/2026: figure e voce su lezioni a caso (4.3, proprietà scelte da D). Ogni caso inventa pagine, numeri simili (2.1, 12.1, 2.11, 1, 11; figure e tabelle con lo stesso
numero), paragrafi, elenchi, intervalli, nomi che non esistono, schermo, lettura per paragrafo o per frase, e lungo la lettura pause, salti e scorrimenti.
A ogni riga detta:
- P0 ogni figura delle pagine si apre da un nome, nel testo o in «Altre figure»;
- P1 la figura aperta (o accesa) è quella nominata, secondo un conto fatto qui e non nell'app;
- P2 mai due insieme;
- P3 mai un riquadro senza immagine o con meno di 100 px;
- P4 a lettura finita, o a voce spenta, non resta niente;
- P5 mentre la voce parla niente si muove.
Le frasi portano una parola unica: dal testo detto si risale alla frase. Un caso si ripete con il suo numero: SEME=12. Un giro largo: SEME=1000 CASI=120 (circa 12 minuti).
Semi fissi: 130, 182 e 217 erano rossi il 24/12 (due paragrafi di fila sulla stessa figura: nel secondo il segno si spegneva); 1–5 coprono il resto.
Simulati come in figura_voce.py (lezione, voce di Claude, PDF vero di pdf.js). Uso: python3 test/figure_casuali.py"""
import os, random
FISSI = [130, 182, 217, 1, 2, 3, 4, 5]
QUI = os.path.dirname(os.path.abspath(__file__)); _s = open(os.path.join(QUI, 'figura_voce.py'), encoding='utf8').read()
exec(compile(_s[_s.index('import os, re'):_s.index('with sync_playwright() as pw:')], os.path.join(QUI, 'figura_voce.py'), 'exec'))
# lezione già scritta, con tutte le pagine nel concetto (la divisione in concetti ne sceglierebbe solo alcune)
APRI_N = LIBRO_FIG.replace("'Anatomia'", "'Prova'").replace('pdfA: 3', 'pdfA: 9').replace('pagine: 3', 'pagine: a.length').replace('[2], {', "a.map((_, i) => i + 1).slice(1), {")
APRI_N = APRI_N.replace("([a, pa])", "([a, pa, tx])").replace("Lezione.apri('ft',", "const nn = a.map((_, i) => i + 1).slice(1); await Stato.salva({ id: Lezione.idDi('ft', nn), type: 'lezione', v: 1, updatedAt: 0, fileId: 'ft', pagine: nn, titolo: 'Prova', materia: 'Prova', livello: 'media', pos: 0, schermate: [{ concetto: 'Le parti', pagine: nn, testo: tx, livello: 'media', domande: [{ q: 'Che cosa?', opts: ['A', 'B'], giusta: 'A' }] }] }); Lezione.apri('ft',")
assert 'pagine: nn, testo: tx' in APRI_N and 'pagine: a.length' in APRI_N
LINGUE = {'it': ('Figura', 'Tabella', 'Figure', 'Tabelle', 'e'), 'en': ('Figure', 'Table', 'Figures', 'Tables', 'and')}
def parola(n): return 'zk' + chr(97 + n // 26) + chr(97 + n % 26) + 'o'
def inventa(seme):
    r = random.Random(seme); li = r.choice(['it', 'en']); F, T, FF, TT, e = LINGUE[li]; num = r.sample(['2.1', '12.1', '2.11', '1', '11', '21', '3', '13', 'A.4', '4'], r.randint(2, 5))
    ci = [(r.choice([0, 1]), x) for x in num]; r.random() < .4 and ci.append((1 - ci[0][0], ci[0][1]))   # stesso numero, tipo diverso
    pag = [['Prima pagina del capitolo']] + [['Il testo della pagina parla di altro e continua qui.', '%s %s Schema numero %s del capitolo' % ((F, T)[t], x, 'abcdefg'[i])] for i, (t, x) in enumerate(ci)]
    par, atteso, n = [], {}, 0
    for _ in range(r.randint(2, 4)):
        ff, viva = [], None
        for _ in range(r.randint(1, 4)):
            w = parola(n); n += 1; q = r.random(); t, x = r.choice(ci); nomi = []
            if q < .35: f = 'Il fatto si ripete in molti casi diversi e porta al segno %s' % w
            elif q < .75: f = r.choice(['La %s %s mostra come le parti si uniscono nel segno %s', 'Come si vede nella %s %s, le parti si uniscono nel segno %s']) % ((F, T)[t], x, w); nomi = [(t, x)]
            elif q < .87:
                y = r.choice([z for z in ci if z != (t, x)]); stessi = y[0] == t
                f = ('Le %s %s %s %s mostrano le due parti del segno %s' % ((FF, TT)[t], x, e, y[1], w)) if stessi else ('La %s %s e la %s %s mostrano le due parti del segno %s' % ((F, T)[t], x, (F, T)[y[0]], y[1], w)); nomi = [(t, x), y]
            elif q < .94: f = 'La %s 9.9 di un altro libro mostra il segno %s' % ((F, T)[t], w)
            else: f = 'Le %s 7.1–7.3 di un altro capitolo mostrano il segno %s' % ((FF, TT)[t], w)
            viva = nomi[0] if nomi else viva; atteso[w] = viva; ff.append(f + '.')
        par.append(' '.join(ff)[:-1] + ' [p. 42].')
    return dict(pag=pag, tx='\n\n'.join(par), nome='Prova'), atteso, r, (F, T), r.choice([(360, 780), (360, 780), (360, 640), (1180, 820), (820, 1180)]), r.random() < .4
ORA = """() => { const r = __s.letture.at(-1)?.r.find(x => x.id === window.__ora), el = document.querySelectorAll('.lz-apre'), ac = document.querySelectorAll('.lz-accesa'), i = el[0]?.querySelector('img');
  return { viva: __tts.active(), t: r?.text || '', n: el.length + ac.length, alta: i ? i.naturalWidth && i.clientHeight : null, dida: (el[0]?.querySelector('.lz-dida') || ac[0]?.fig.d)?.textContent || '', posto: document.querySelectorAll('.lz-rim[aria-label*=chiudi]').length }; }"""
PASSA = "ms => new Promise(ok => { const t = performance.now(); (function f() { performance.now() - t < ms ? requestAnimationFrame(f) : ok(); })(); })"
with sync_playwright() as pw:
    b = pw.chromium.launch(); primo, casi, righe, viste, scorse = int(os.environ.get('SEME', 0)), int(os.environ.get('CASI', 1)), 0, 0, 0
    semi = range(primo, primo + casi) if primo else FISSI; casi = len(semi)
    for seme in semi:
        L, atteso, r, FT, (w, hh), frasi = inventa(seme); guai = []
        ctx = b.new_context(viewport={'width': w, 'height': hh}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
        for x in [IPAD, SAMPLE, TTS, '(%s)(%s)' % (RISP, json.dumps(L['tx'])), MASCOTTE_SPENTA] + (["localStorage.setItem('imc-voce-frasi', '1')"] if frasi else []): ctx.add_init_script(x)
        pg = ctx.new_page(); pg.perr = []; pg.on('pageerror', lambda e: pg.perr.append(str(e))); pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar'); pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
        pg.evaluate(APRI_N, [['\n'.join(x) for x in L['pag']], ns['pdf'](L['pag']), L['tx']]); pg.wait_for_function("n => new Set([...document.querySelectorAll('.lz-rim')].map(r => r.fig)).size === n", arg=len(L['pag']) - 1, timeout=20000); aspetta(pg, "() => __s.sb > 0")
        pg.evaluate("() => { __tts.onLine(e => { window.__ora = e.id; }); __accendi(); }"); aspetta(pg, "() => __s.letture.length > 0 && __tts.active()"); via, passi, storia = None, 0, []
        def guarda():
            """Confronta quello che si vede con la frase detta."""
            global righe, viste
            x = pg.evaluate(ORA); parole = [k for k in atteso if k in x['t']]; exp = atteso[parole[0]] if parole else None; righe += 1; viste += x['n'] > 0; storia.append((x['t'][:60], x['dida'][:14], exp))
            if x['n'] > 1: guai.append(('P2', storia[-1], x))
            if x['alta'] is not None and x['alta'] < 100: guai.append(('P3', storia[-1], x))
            nome = '%s %s ' % (FT[exp[0]], exp[1]) if exp else ''
            if x['n'] and not (exp and x['dida'].startswith(nome)) or not x['n'] and exp and via != exp: guai.append(('P1', storia[-1], x))
            return exp
        while pg.evaluate("() => __tts.active()") and passi < 40:
            passi += 1; aspetta(pg, FERME); exp = guarda(); aperta = pg.evaluate(ORA)['alta'] is not None; via = via if via == exp else None; q = r.random()
            if q < .15: m = pg.evaluate(MISURA); (m['cambi'] or m['anim']) and guai.append(('P5', storia[-1], m))
            elif q < .25: pg.evaluate(TASTO, 'Pausa'); pg.evaluate(PASSA, 100); pg.evaluate(TASTO, 'Riprendi'); pg.evaluate(PASSA, 100)
            elif q < .32 and aperta: scorse += 1; pg.mouse.move(w / 2, hh / 2); pg.mouse.wheel(0, -120); pg.evaluate(PASSA, 150); via = exp
            elif q < .38 and passi > 1: pg.locator('.lz-voce [data-az=avanti]').click(); pg.evaluate(PASSA, 150); via = None; continue
            pg.evaluate(SILENZIO); pg.evaluate(PASSA, 230); pg.evaluate("() => __passo()"); pg.evaluate(PASSA, 60)
        aspetta(pg, FERME); pg.evaluate(PASSA, 400); x = pg.evaluate(ORA); (x['n'] or x['posto']) and guai.append(('P4', storia[-1], x))
        ok(not guai and not pg.perr and passi < 40, 'caso %d, %d×%d, %s, %d righe %s' % (seme, w, hh, 'per frase' if frasi else 'per paragrafo', passi, (guai[:2], pg.perr[:1]) if guai or pg.perr else '')); ctx.close()
    ok(scorse > 0 or bool(primo), 'nei semi fissi si scorre via almeno una figura (%d)' % scorse)
    ok(viste >= casi / 2, 'figure viste in %d righe su %d: la prova non è a vuoto' % (viste, righe)); b.close()
print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); raise SystemExit(1 if err else 0)
