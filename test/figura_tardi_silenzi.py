"""31/12/2026, soglia 85-1 di D per il caso che mancava (N85): i ritagli del libro arrivano a lettura già partita e NIENTE deve muoversi mentre la voce dice una riga.
Impalcatura di figura_voce_tardi.py (il PDF si apre a comando con __pdf(), il testo entra subito) più il pilota della voce di figure_pause.py (riga di 500 ms, poi il silenzio, poi la riga dopo da sola).
Tre momenti, italiano e inglese, cinque giri per momento (30 letture):
- T1 i ritagli arrivano a metà della riga PRIMA del paragrafo che nomina la figura;
- T2 a metà della riga che la nomina;
- T3 dentro un silenzio.
Pretese, per tutti e tre: zero cambiamenti mentre la voce parla (riquadro, velo, nome acceso o toccabile, «Altre figure», scorrimento della frase e della colonna, animazioni);
l'ultimo cambiamento finisce almeno 50 ms prima della riga dopo (85-2); nessuna riga saltata o ripetuta.
- T4 controprova: i ritagli infilati a forza a metà riga devono far fallire T1, se no lo zero non dimostra che la prova veda.
Uso: python3 test/figura_tardi_silenzi.py"""
import os, sys, textwrap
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
FRASE = {'Anatomia': 'mostra come i tronchi', 'Economia': 'scende, perché'}
# fa arrivare i ritagli nel momento chiesto: a metà della riga che nomina la figura, a metà di quella prima, o in un silenzio
QUANDO = """f => { const giro = () => { setTimeout(giro, 10); if (window.__fatto) return; const r = window.__riga || '', nomina = r.includes(f);
    const meta = window.__parla && !window.__tace, quiete = !window.__parla && window.__tace;
    const ok = window.__caso === 'nomina' ? nomina && meta && performance.now() - window.__da > 200 : window.__caso === 'prima' ? !nomina && meta && performance.now() - window.__da > 200 && window.__vista : quiete;
    if (ok) { window.__fatto = performance.now(); __pdf(); FigureLibro.pronte(); if (window.__sporca === 'parla') setTimeout(sporca, 250);
      if (window.__sporca === 'ripresa') { const v = window.__pos; window.__pos = ms => { const y = v(ms); if (ms >= 60000) { const L = (__s.letture.at(-1) || { r: [] }).r, i = L.findIndex(x => x.text === window.__riga);
        setTimeout(sporca, Math.max(0, ((L[i + 1] || {}).gapBeforeMs || 600) - 10)); } return y; }; } } };
  const sporca = () => { const b = document.createElement('button'); b.className = 'lz-rim'; b.textContent = 'finta'; (document.querySelector('.lz-testo p') || document.body).append(b); };
  __tts.onLine(() => { window.__da = performance.now(); if ((window.__riga || '').includes(f)) window.__vista = 1; }); giro(); }"""

with sync_playwright() as pw:
    b = pw.chromium.launch(); exec(compile(APRI, 'apri', 'exec'))
    def giro(L, w, hh, caso, sporca=False, cpu=1):
        f = FRASE[L['nome']]
        ctx, pg = apri(L, w, hh, altro=('(%s)()' % PILOTA,))
        if cpu > 1: ctx.new_cdp_session(pg).send('Emulation.setCPUThrottlingRate', {'rate': cpu})
        pg.evaluate(GUARDA); pg.evaluate("c => { window.__caso = c[0]; window.__sporca = c[1]; window.__da = performance.now(); window.__vista = c[0] === 'prima' ? 0 : 1; }", [caso, sporca])
        pg.evaluate(QUANDO, f)
        attesa(aspetta, pg, "() => window.__fatto", 30000)
        attesa(aspetta, pg, "() => !__tts.active() || window.__W.righe.length > 10", 40000)
        x = pg.evaluate("() => ({ cambi: __W.cambi, righe: __W.righe, fatto: window.__fatto, dette: (__s.letture.at(-1) || { r: [] }).r.map(r => r.id), gap: (__s.letture.at(-1) || { r: [] }).r.map(r => r.gapBeforeMs || 0) })")
        e = pg.perr; ctx.close(); return x, e

    # le stesse trenta letture a processore normale e rallentato 4×: sull'iPad i tempi non sono quelli di questa macchina (pretesa di D)
    for CPU in (1, 4):
        tot = 0; male = []; stretti = []; perr = []; doppie = []
        for caso in ('prima', 'nomina', 'quiete'):
            n = 0; cambi = 0; gapvisti = []; tempi = []
            for k in range(5):
                for L, w, hh in ((IT, 360, 780), (EN, 1180, 740)):
                    x, e = giro(L, w, hh, caso, cpu=CPU); perr += e; n += len(x['righe']); tot += len(x['righe'])
                    brutti = [c for c in x['cambi'] if c['p']]; cambi += len(brutti); male += [(caso, L['nome'], c) for c in brutti]
                    for r in x['righe'][1:]:
                        pr = [c for c in x['cambi'] if c['t'] < r['t']]
                        if pr and r['t'] - pr[-1]['t'] < 50: stretti.append((caso, L['nome'], round(r['t'] - pr[-1]['t']), pr[-1]['che'], pr[-1]['d']))
                    if len(x['dette']) != len(set(x['dette'])): doppie.append((caso, L['nome'], x['dette']))
                    gapvisti += x['gap'][1:3]
                    tempi.append([round(x['fatto'] - r['t']) for r in x['righe'] if abs(r['t'] - x['fatto']) < 2000])
            print('   processore %dx, ritagli %s: 10 letture, %d passaggi di riga, %d cambi mentre la voce parla; silenzi chiesti %s; arrivati rispetto alla riga: %s'
                  % (CPU, caso, n, cambi, gapvisti[:4], tempi[:4]), flush=True)
        ok(tot >= 30 and not perr, 'T1-T3 processore %dx: trenta letture, %d passaggi di riga in tutto %s' % (CPU, tot, perr[:1]))
        ok(not male, 'T1-T3 processore %dx: coi ritagli in ritardo niente si muove mentre la voce parla: %d cambi %s' % (CPU, len(male), male[:3]))
        ok(not stretti, 'T2 processore %dx (85-2): l ultimo cambio finisce almeno 50 ms prima della riga dopo: %d casi sotto %s' % (CPU, len(stretti), stretti[:2]))
        ok(not doppie, 'T3 processore %dx: nessuna riga saltata o ripetuta %s' % (CPU, doppie[:2]))
    x, e = giro(IT, 360, 780, 'nomina', sporca='parla')
    visti = [c for c in x['cambi'] if c['p']]
    ok(bool(visti), 'T4a controprova: un nome messo nel testo mentre la voce parla si vede (%d cambi mentre la voce parla)' % len(visti))
    x, e = giro(IT, 360, 780, 'nomina', sporca='ripresa')
    corti = []
    for r in x['righe'][1:]:
        pr = [c for c in x['cambi'] if c['t'] < r['t']]
        if pr and r['t'] - pr[-1]['t'] < 50: corti.append(round(r['t'] - pr[-1]['t']))
    ok(bool(corti), 'T4b controprova: un nome messo 10 ms prima della ripresa fa scattare 85-2 (%s)' % corti[:3])
    b.close()
print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); raise SystemExit(1 if err else 0)
