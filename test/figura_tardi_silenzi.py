"""31/12/2026, soglia 85-1 di D per il caso che mancava (N85): i ritagli del libro arrivano a lettura già partita e NIENTE deve muoversi mentre la voce dice una riga.
Impalcatura di figura_voce_tardi.py (il PDF si apre a comando con __pdf(), il testo entra subito) più il pilota della voce di figure_pause.py (riga di 500 ms, poi il silenzio, poi la riga dopo da sola).
Quattro momenti, italiano e inglese, cinque giri per momento (40 letture):
- T1 i ritagli arrivano a metà della PRIMA riga, con due righe ancora da leggere («lunga», chiesto da D il 31/12), oppure a metà della riga DOPO quella che nomina la figura («prima»: lì la figura entra a lettura finita);
- T2 a metà della riga che la nomina;
- T3 dentro un silenzio.
Pretese, per tutti e tre: zero cambiamenti mentre la voce parla (riquadro, velo, nome acceso o toccabile, «Altre figure», scorrimento della frase e della colonna, animazioni);
l'ultimo cambiamento finisce almeno 50 ms prima della riga dopo (85-2); nessuna riga saltata o ripetuta.
- T6 nel caso «prima» la voce non deve ripartire da sola a lettura finita, perché la cura N90 la ferma e la riprende dopo 80 ms.
- T4 controprova: i ritagli infilati a forza a metà riga devono far fallire T1, se no lo zero non dimostra che la prova veda.
Due parole, da non confondere (precisazione di D, 31/12): la figura «ENTRA» quando il suo nome diventa toccabile nel testo (`.lz-rim`, «Altre figure»),
e «SI APRE» quando compare il riquadro grande (`.lz-apre`). Il riquadro si apre solo all'inizio di un paragrafo che nomina la figura; se quel momento e
gia passato, il nome entra lo stesso ma il riquadro no. 85-1 e 85-2 misurano l'INGRESSO (e ogni altro movimento a schermo), perche e quello che puo
interrompere la voce; T7 misura l'APERTURA.
Uso: python3 test/figura_tardi_silenzi.py"""
import os, sys, textwrap, statistics
# Giri per caso e per lingua. In CI e nel pre-push tre (scelta di B del 31/12, con l'accordo di D): restano tutti i casi, tutte e due le lingue e
# tutte e due le velocita, e T5 pretende i suoi campioni anche cosi. L'accettazione a dieci giri si fa una volta sulla testa unita, prima di pubblicare:
#   GIRI=5 python3 test/figura_tardi_silenzi.py   (cinque giri per caso e per lingua fanno dieci letture per caso, come chiesto da D)
GIRI = int(os.environ.get('GIRI', '3'))
QUI = os.path.dirname(os.path.abspath(__file__)); _s = open(os.path.join(QUI, 'figura_voce.py'), encoding='utf8').read()
exec(compile(_s[_s.index('import os, re'):_s.index('with sync_playwright() as pw:')], os.path.join(QUI, 'figura_voce.py'), 'exec'))
sys.path.insert(0, QUI)
from comune import attesa
APRI = textwrap.dedent(_s[_s.index('    def apri(L, w, hh'):_s.index('    def avanti_fino(')])
# come in figura_voce_tardi.py: il PDF si apre solo a comando (__pdf), perClaude non lo aspetta, il testo entra subito
A = "        if mute:"; assert APRI.count(A[4:]) == 1
APRI = APRI.replace(A[4:], """    pg.evaluate("async () => { await caricaFigure(); FigureLibro.perClaude = async () => ({ img: [], nota: '' }); const v = TestoPdf.apri, a = new Promise(ok => { window.__pdf = ok; }); TestoPdf.apri = async (...x) => { await a; return v(...x); }; }")
""" + A[4:]).replace("pg.wait_for_selector('.lz-testo .lz-rim', timeout=20000)", "pg.wait_for_selector('.lz-testo p:not(.scheletro)', timeout=20000)")
_p = open(os.path.join(QUI, 'figure_pause.py'), encoding='utf8').read()
PILOTA = _p[_p.index('PILOTA = """') + len('PILOTA = """'):_p.index('"""\nNIENTE = ')]
_g = open(os.path.join(QUI, 'figura_silenzi.py'), encoding='utf8').read()
GUARDA = _g[_g.index('GUARDA = """') + len('GUARDA = """'):_g.index('"""\nSPORCA = ')]
# nel perimetro entra anche il nome della figura che diventa toccabile (precisazione di D, 31/12)
GUARDA = GUARDA.replace("q('.lz-accesa') ? 1 : 0", "document.querySelectorAll('.lz-accesa, .lz-testo .lz-rim, .lz-altre').length")
# ogni passaggio di riga porta con se le prime trenta lettere, se no non si vede un paragrafo riletto (pretesa di D, 31/12)
GUARDA = GUARDA.replace("W.righe.push({ t: performance.now(), aperta: !!q('.lz-apre') })",
                        "W.righe.push({ t: performance.now(), aperta: !!q('.lz-apre'), testo: (window.__riga || '').slice(0, 30) })")
# lezione finta piu lunga: due paragrafi in coda, per il caso «nomina lunga» (dopo la riga che nomina la figura ne restano due)
CODA = {'Anatomia': "\n\nIl fascio laterale e quello mediale accompagnano l arteria fino all ascella [p. 43].\n\nI rami terminali prendono nomi diversi secondo il muscolo che raggiungono [p. 43].",
        'Economia': "\n\nQuando i due grafici si sovrappongono, il punto d incontro si legge sull asse dei prezzi [p. 44].\n\nUno spostamento della curva sposta anche il punto d equilibrio [p. 44]."}
FRASE = {'Anatomia': 'mostra come i tronchi', 'Economia': 'scende, perché'}
# fa arrivare i ritagli nel momento chiesto: a metà della riga che nomina la figura, a metà di quella prima, o in un silenzio
QUANDO = """f => { const giro = () => { setTimeout(giro, 10); if (window.__fatto) return; const r = window.__riga || '', nomina = r.includes(f);
    const meta = window.__parla && !window.__tace, quiete = !window.__parla && window.__tace;
    const ok = window.__caso === 'nomina' ? nomina && meta && performance.now() - window.__da > 200
      : window.__caso === 'prima' ? !nomina && meta && performance.now() - window.__da > 200 && window.__vista
      : window.__caso === 'lunga' ? !nomina && meta && performance.now() - window.__da > 200 && !window.__vista
      : window.__caso === 'nomina lunga' ? nomina && meta && performance.now() - window.__da > 200 : quiete;
    if (ok) { window.__fatto = performance.now(); __pdf(); FigureLibro.pronte(); if (window.__sporca === 'parla') setTimeout(sporca, 250);
      if (window.__sporca === 'ripresa') { let k = 0; const t = setInterval(() => { sporca(); if (++k > 90) clearInterval(t); }, 15); }
      /* 31/12: la sporcatura non si può più ancorare al silenzio chiesto, perché la cura ferma la voce e la ripresa non arriva più dopo quel silenzio.
         Si sporca ogni 15 ms per 1,4 s a cavallo della ripresa (misurato: dopo la cura la prima parola arriva circa 900 ms dopo l'ingresso): basta che un cambiamento cada nei 50 ms prima di una riga perché 85-2 debba scattare. */ } };
  const sporca = () => { const b = document.createElement('button'); b.className = 'lz-rim'; b.textContent = 'finta'; (document.querySelector('.lz-testo p') || document.body).append(b); };
  __tts.onLine(() => { window.__da = performance.now(); if ((window.__riga || '').includes(f)) window.__vista = 1; }); giro(); }"""

with sync_playwright() as pw:
    b = pw.chromium.launch(); exec(compile(APRI, 'apri', 'exec'))
    def giro(L, w, hh, caso, sporca=False, cpu=1):
        f = FRASE[L['nome']]
        if caso == 'nomina lunga': L = dict(L, tx=L['tx'] + CODA[L['nome']])
        ctx, pg = apri(L, w, hh, altro=('(%s)()' % PILOTA,))
        if cpu > 1: ctx.new_cdp_session(pg).send('Emulation.setCPUThrottlingRate', {'rate': cpu})
        pg.evaluate(GUARDA); pg.evaluate("c => { window.__caso = c[0]; window.__sporca = c[1]; window.__da = performance.now(); window.__vista = (c[0] === 'prima' || c[0] === 'lunga') ? 0 : 1; }", [caso, sporca])
        pg.evaluate(QUANDO, f)
        attesa(aspetta, pg, "() => window.__fatto", 30000)
        # 31/12: NON basta «!__tts.active()»: la cura N90 ferma la voce per 80 ms prima di far entrare la figura, e la prova usciva lì,
        #   senza vedere la ripresa (i passaggi di riga erano scesi da 110 a 70 e i margini non si raccoglievano). Si aspetta la fine vera.
        #   E si aspetta anche di VEDERE la figura entrare: senza questo, nei casi «prima» e «nomina» la prova chiudeva appena la barra diceva
        #   «Finito», cioè prima dell'ingresso, e quelle venti letture su trenta non provavano niente (misurato il 31/12: zero cambiamenti registrati).
        attesa(aspetta, pg, "() => __W.cambi.some(c => c.t >= window.__fatto) && (document.querySelector('.lz-voce-n')?.textContent === 'Finito' || window.__W.righe.length > 10)", 60000)
        x = pg.evaluate("() => ({ cambi: __W.cambi, righe: __W.righe, fatto: window.__fatto, dette: (__s.letture.at(-1) || { r: [] }).r.map(r => r.id), gap: (__s.letture.at(-1) || { r: [] }).r.map(r => r.gapBeforeMs || 0),"
                        " uscita: document.querySelector('.lz-voce-n')?.textContent === 'Finito' ? 'Finito' : 'tetto dei passaggi' })")
        if caso in ('prima', 'nomina', 'nomina lunga'):   # misurato il 31/12: in tutti e tre i casi la figura entra a lettura finita (il riquadro arriva circa 800 ms dopo il nome toccabile).
            #   La cura ferma la voce e la riprende dopo 80 ms: qui non ci deve essere piu niente da riprendere (pretesa di D).
            import time as _t; _t.sleep(2.0)
            x['dopo'] = pg.evaluate("() => [__W.righe.length, document.querySelector('.lz-voce-n')?.textContent || '', __s.letture.length, !!(typeof LezioneVoce != 'undefined' && LezioneVoce.parla), __W.righe.map(r => r.testo)]")
        e = pg.perr; ctx.close(); return x, e

    # le prime trenta lettere servono a riconoscere un paragrafo riletto: se due paragrafi cominciassero uguali, T6 darebbe un falso rosso (rilievo di D, 31/12)
    for L in (IT, EN):
        pezzi = [x.strip()[:30] for x in (L['tx'] + CODA[L['nome']]).split('\n\n') if x.strip()]
        ok(len(pezzi) == len(set(pezzi)), 'T0 %s: i paragrafi della lezione finta cominciano tutti in modo diverso (%d paragrafi)' % (L['nome'], len(pezzi)))

    # le stesse trenta letture a processore normale e rallentato 4×: sull'iPad i tempi non sono quelli di questa macchina (pretesa di D)
    for CPU in (1, 4):
        tot = 0; male = []; stretti = []; perr = []; doppie = []; margini = []; vuote = []; uscite = {}; tetto = []; vuoti = []; riparte = []
        for caso in ('lunga', 'nomina lunga', 'prima', 'nomina', 'quiete'):
            n = 0; cambi = 0; gapvisti = []; tempi = []; conriga = 0; mcaso = {}
            for k in range(GIRI):
                for L, w, hh in ((IT, 360, 780), (EN, 1180, 740)):
                    x, e = giro(L, w, hh, caso, cpu=CPU); perr += e; n += len(x['righe']); tot += len(x['righe'])
                    brutti = [c for c in x['cambi'] if c['p']]; cambi += len(brutti); male += [(caso, L['nome'], c) for c in brutti]
                    for r in x['righe'][1:]:
                        pr = [c for c in x['cambi'] if c['t'] < r['t']]
                        if not pr: continue
                        m = round(r['t'] - pr[-1]['t'])   # dall'ULTIMO cambiamento visto a schermo, cioè da dopo il ridisegno, alla prima parola della riga
                        margini.append(m); mcaso.setdefault(L['nome'], []).append(m)
                        if m < 50: stretti.append((caso, L['nome'], m, pr[-1]['che'], pr[-1]['d']))
                    if len(x['dette']) != len(set(x['dette'])): doppie.append((caso, L['nome'], x['dette']))
                    # T5, pretesa di D: una lettura che non raccoglie niente è rossa, non verde. Ogni lettura con la figura in ritardo deve
                    #   mostrare la figura entrata DOPO il momento in cui i ritagli erano pronti, una riga detta dopo l'ingresso e almeno un margine.
                    ingr = [c for c in x['cambi'] if c['t'] >= x['fatto']]
                    poi = [r for r in x['righe'] if ingr and r['t'] > ingr[0]['t']]
                    mie = [round(r['t'] - [c for c in x['cambi'] if c['t'] < r['t']][-1]['t']) for r in x['righe'][1:] if [c for c in x['cambi'] if c['t'] < r['t']]]
                    if not ingr: vuote.append((caso, L['nome'], 'la figura non e mai entrata', x['uscita']))
                    if poi and not mie: vuote.append((caso, L['nome'], 'riga dopo l ingresso ma nessun margine', x['uscita']))
                    if poi: conriga += 1
                    if caso in ('prima', 'nomina', 'nomina lunga'):
                        t = x['dopo'][4]; ripetute = [v for v in set(t) if v and t.count(v) > 1]
                        if x['dopo'][0] > len(x['righe']) or x['dopo'][1] != 'Finito' or x['dopo'][3] or ripetute:
                            riparte.append((L['nome'], x['dopo'][:4], 'paragrafi chiesti due volte: %s' % ripetute if ripetute else ''))
                    uscite[x['uscita']] = uscite.get(x['uscita'], 0) + 1
                    if x['uscita'] != 'Finito': tetto.append((caso, L['nome'], len(poi) > 0))
                    gapvisti += x['gap'][1:3]
                    tempi.append([round(x['fatto'] - r['t']) for r in x['righe'] if abs(r['t'] - x['fatto']) < 2000])
            print('   processore %dx, ritagli %s: 10 letture, %d passaggi di riga, %d cambi mentre la voce parla, %d letture con una riga dopo l ingresso; margini per lingua: %s; silenzi chiesti %s'
                  % (CPU, caso, n, cambi, conriga,
                     ' · '.join('%s minimo %d mediana %d su %d' % (k, min(v), round(statistics.median(v)), len(v)) for k, v in sorted(mcaso.items())) or 'nessuno',
                     gapvisti[:4]), flush=True)
            # «prima»: i ritagli arrivano durante l'ultima riga, quindi la figura entra a lettura finita e non c'è una riga dopo: quel caso prova l'ingresso, non la soglia 85-2.
            # «prima» e «nomina»: la figura entra a lettura finita, non c'e una riga dopo, e la pretesa e T6. «lunga» e «quiete» misurano la soglia 85-2.
            # «nomina lunga» (ritagli pronti mentre si legge la riga che nomina la figura, con due paragrafi ancora da leggere): misurato il 31/12,
            #   la figura non SI APRE al paragrafo dopo: il nome entra, il riquadro arriva solo a lettura finita. NON e un difetto di N90: e il comportamento scelto il 24/12 e fissato in
            #   figura_voce_tardi.py, R2 («arrivano mentre se ne parla: la voce non si ferma, la figura entra a fine lettura o in pausa, come prima»),
            #   perche `varco` si usa solo prima di un paragrafo che nomina una figura (07-lezionevoce.ts:161). Quindi il caso va con T6, non con 85-2:
            #   la pretesa della riga dopo l'ingresso era sbagliata sul comportamento voluto, non e una soglia allentata per far tornare verde la prova.
            if caso in ('lunga', 'quiete'): vuoti.append((caso, conriga))
        ok(tot >= 30 and not perr, 'T1-T3 processore %dx: trenta letture, %d passaggi di riga in tutto %s' % (CPU, tot, perr[:1]))
        ok(not male, 'T1-T3 processore %dx: coi ritagli in ritardo niente si muove mentre la voce parla: %d cambi %s' % (CPU, len(male), male[:3]))
        ok(not stretti, 'T2 processore %dx (85-2): l ultimo cambio a schermo, ingresso della figura compreso, finisce almeno 50 ms prima della riga dopo: %d casi sotto %s; margini ingresso→prima parola: minimo %s ms, mediana %s ms su %d'
           % (CPU, len(stretti), stretti[:2], min(margini) if margini else '-', round(statistics.median(margini)) if margini else '-', len(margini)))
        ok(not doppie, 'T3 processore %dx: nessuna riga saltata o ripetuta %s' % (CPU, doppie[:2]))
        ok(not riparte, 'T6 processore %dx: con la figura ENTRATA (nome toccabile) a lettura finita, nei casi «prima», «nomina» e «nomina lunga», la voce non riparte da sola, per almeno 2 s: %d letture ripartite %s' % (CPU, len(riparte), riparte[:2]))
        ok(not vuote and all(c > 0 for _, c in vuoti) and len(margini) >= 6 * GIRI,   # la pretesa cresce coi giri: a tre giri (la CI) sono 18, e se ne raccolgono 48
           'T5 processore %dx: la prova non gira a vuoto (ingresso = il nome diventa toccabile): %d letture senza ingresso o senza margine %s; letture con una riga dopo l ingresso per caso %s; %d margini raccolti (ne servono %d); come sono finite: %s; chiuse dal tetto con la ripresa gia vista: %s'
           % (CPU, len(vuote), vuote[:2], vuoti, len(margini), 6 * GIRI, uscite, [t[1] for t in tetto]))
    # T7 (pretesa di D, 31/12, riscritta su quel che e stato misurato): quando i ritagli diventano pronti mentre si legge il paragrafo che nomina la
    #   figura, il riquadro NON si apre da solo: ne a lettura finita ne in pausa, nemmeno dopo sei secondi (misurato in italiano, 1 e 3 e 6 s).
    #   Questo e coerente con R2 di figura_voce_tardi.py, dove «entra» vuol dire che compaiono i nomi toccabili, non che si apre il riquadro.
    #   Quel che resta allo studente e il nome della figura, che nel testo diventa toccabile: toccandolo la figura si apre. T7 fissa questa via.
    for L, w, hh in ((IT, 360, 780), (EN, 1180, 740)):
        LL = dict(L, tx=L['tx'] + CODA[L['nome']])
        ctx, pg = apri(LL, w, hh, altro=('(%s)()' % PILOTA,))
        pg.evaluate(GUARDA); pg.evaluate("() => { window.__caso = 'nomina lunga'; window.__sporca = false; window.__da = performance.now(); window.__vista = 1; }")
        pg.evaluate(QUANDO, FRASE[L['nome']])
        if attesa(aspetta, pg, "() => window.__fatto", 30000):
            pg.evaluate("() => new Promise(r => setTimeout(r, 900))")            # un paragrafo dopo quello che nomina la figura
            pg.locator('.lz-voce [data-az="pausa"]').click()
            tocca = attesa(aspetta, pg, "() => !!document.querySelector('.lz-testo .lz-rim')", 6000)
            solo = pg.evaluate("() => [!!document.querySelector('.lz-apre'), document.querySelector('.lz-voce-n')?.textContent || '']")
            if tocca: pg.locator('.lz-testo .lz-rim').first.click()
            apre = attesa(aspetta, pg, "() => !!document.querySelector('.lz-apre')", 8000)
            ok(tocca and not solo[0] and apre, 'T7 %s: la figura ENTRA (il nome nel testo diventa toccabile: %s) ma non SI APRE da sola (riquadro %s, barra «%s»); si apre al tocco del nome (%s)'
               % (L['nome'], tocca, solo[0], solo[1], apre))
        else:
            ok(False, 'T7 %s: i ritagli non sono mai diventati pronti' % L['nome'])
        ctx.close()

    x, e = giro(IT, 360, 780, 'nomina', sporca='parla')
    visti = [c for c in x['cambi'] if c['p']]
    ok(bool(visti), 'T4a controprova: un nome messo nel testo mentre la voce parla si vede (%d cambi mentre la voce parla)' % len(visti))
    x, e = giro(IT, 360, 780, 'nomina', sporca='ripresa')
    corti = []
    for r in x['righe'][1:]:
        pr = [c for c in x['cambi'] if c['t'] < r['t']]
        if pr and r['t'] - pr[-1]['t'] < 50: corti.append(round(r['t'] - pr[-1]['t']))
    ok(bool(corti), 'T4b controprova: un nome che compare a cavallo della ripresa fa scattare 85-2, cioe la prova vede ancora gli stretti (%s)' % corti[:3])
    b.close()
print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); raise SystemExit(1 if err else 0)
