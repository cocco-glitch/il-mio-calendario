"""31/12/2026, soglie 85-1 e 85-2 di D (N85): mentre la voce dice una riga, sullo schermo non si muove NIENTE di ciò che N85 ha aggiunto.
La voce è quella di Claude pilotata da `PILOTA` di figure_pause.py: ogni riga dura 500 ms, poi il silenzio chiesto, poi la riga dopo da sola.
- Z1 (85-1) su almeno 100 passaggi di riga, sommati su quattro letture (italiano e inglese, telefono e iPad, una con due concetti e una coi ritagli in ritardo):
  zero cambiamenti mentre `__parla` è vero. Si guardano, a ogni fotogramma e a ogni mutazione: riquadro e velo (presenza, rettangolo, opacità, testo, animazioni in corso),
  nome della figura acceso, scorrimento della frase e della colonna del testo. Fuori dal perimetro (precisazione di D del 31/12): evidenziatore delle parole e barra della voce, che si muovevano già prima di N85.
- Z2 (85-2) l'ultimo cambiamento prima dell'inizio di una riga finisce almeno 50 ms prima di quella riga.
- Z3 controprova: un cambiamento messo apposta a metà riga deve far fallire Z1. Senza questo, uno zero non dimostra che la prova veda.
Uso: python3 test/figura_silenzi.py"""
import os, sys, textwrap
QUI = os.path.dirname(os.path.abspath(__file__)); _s = open(os.path.join(QUI, 'figura_voce.py'), encoding='utf8').read()
exec(compile(_s[_s.index('import os, re'):_s.index('with sync_playwright() as pw:')], os.path.join(QUI, 'figura_voce.py'), 'exec'))
sys.path.insert(0, QUI)
from comune import attesa
APRI = textwrap.dedent(_s[_s.index('    def apri(L, w, hh'):_s.index('    def avanti_fino(')])
_p = open(os.path.join(QUI, 'figure_pause.py'), encoding='utf8').read()
PILOTA = _p[_p.index('PILOTA = """') + len('PILOTA = """'):_p.index('"""\nNIENTE = ')]

# guarda tutto ciò che N85 disegna, a ogni fotogramma e a ogni mutazione del dialogo
GUARDA = """() => { const W = window.__W = { cambi: [], righe: [], aperte: 0, ultimo: 0 }, q = s => document.querySelector(s);
  const foto = () => { const a = q('.lz-apre'), v = q('.lz-velo'), d = q('.lz-dice'), c = q('.lz-testo'), r = e => { if (!e) return 0; const b = e.getBoundingClientRect(), g = getComputedStyle(e); return [Math.round(b.x), Math.round(b.y), Math.round(b.width), Math.round(b.height), g.opacity, g.transform, g.filter].join('|'); };
    return [r(a), r(v), d ? d.textContent + '/' + Math.round(d.scrollTop) : 0, c ? Math.round(c.scrollTop) : 0, q('.lz-accesa') ? 1 : 0, a && [a, ...a.querySelectorAll('*')].some(x => x.getAnimations().some(z => z.playState === 'running')) ? 'anim' : ''].join('§'); };
  const segna = (che, d) => { const t = performance.now(); W.ultimo = t; W.cambi.push({ t, p: !!window.__parla, che, d: d || '', riga: (window.__riga || '').slice(0, 24) }); };
  const dentro = m => { const n = m.target.nodeType === 1 ? m.target : m.target.parentElement;
    return (n && n.closest && n.closest('.lz-apre, .lz-velo')) || [...m.addedNodes, ...m.removedNodes].some(x => x.classList && (x.classList.contains('lz-apre') || x.classList.contains('lz-velo') || x.classList.contains('lz-accesa'))); };
  new MutationObserver(ms => { for (const m of ms) if (dentro(m)) { segna('dom:' + m.type); break; } }).observe(q('dialog') || document.body, { childList: true, subtree: true, attributes: true, characterData: true });
  const NOMI = ['riquadro', 'velo', 'frase', 'colonna', 'nomi', 'animazione'];
  let prec = foto(); const giro = () => { requestAnimationFrame(giro); const s = foto(); if (s !== prec) { const a = prec.split('§'), c = s.split('§');
    segna('vista', NOMI.map((x, i) => a[i] !== c[i] ? x + ' ' + String(a[i]).slice(0, 36) + ' → ' + String(c[i]).slice(0, 36) : '').filter(Boolean).join(' | ').slice(0, 150)); prec = s; } }; giro();
  __tts.onLine(() => { W.righe.push({ t: performance.now(), aperta: !!q('.lz-apre') }); if (q('.lz-apre')) W.aperte++; });
}"""
SPORCA = """() => { const v = __tts.onLine; let n = 0; __tts.onLine(() => { if (++n !== 3) return; setTimeout(() => { const a = document.querySelector('.lz-apre'); if (a) a.style.marginTop = '3px'; else document.querySelector('.lz-dice, .lz-testo').scrollTop += 7; }, 250); }); }"""

def lunga(L, n=22):
    p = L['tx'].split('\n\n'); frase = 'Una frase di ogni giorno numero %d, che allunga la lezione e non nomina niente [p. 42].' if L is IT else 'An everyday sentence number %d, which makes the lesson longer and names nothing [p. 42].'
    return dict(L, tx='\n\n'.join([p[0], p[1]] + [frase % i for i in range(n)] + [p[2]]))

with sync_playwright() as pw:
    b = pw.chromium.launch(); exec(compile(APRI, 'apri', 'exec'))
    def leggi(L, w, hh, due=False, lente=False, sporca=False, righe=6):
        ctx, pg = apri(lunga(L), w, hh, altro=('(%s)()' % PILOTA,), due=due, lente=lente)
        pg.evaluate(GUARDA)
        if sporca: pg.evaluate(SPORCA)
        if lente: pg.evaluate("() => setTimeout(() => window.__via && window.__via(), 1500)")
        attesa(aspetta, pg, "() => window.__W.righe.length >= %d || !__tts.active()" % righe, 60000)
        x = pg.evaluate("() => ({ cambi: __W.cambi, righe: __W.righe, aperte: __W.aperte, perr: window.__perr })")
        ctx.close(); return x, pg.perr

    tot = apertel = 0; male = []; z2 = []; perr = []
    CONF = (('it telefono', IT, 360, 780, False, False), ('it iPad', IT, 1180, 820, True, False),
            ('en telefono', EN, 414, 800, False, False), ('en iPad', EN, 1180, 740, False, False))
    for g in range(5):   # la lezione è corta: la stessa quattro volte, finché i passaggi non arrivano a 100
      if tot >= 100: break
      for nome, L, w, hh, due, lente in CONF:
          x, e = leggi(L, w, hh, due=due, lente=lente); perr += e
          n = len(x['righe']); tot += n; apertel += x['aperte']
          brutti = [c for c in x['cambi'] if c['p']]
          male += [(nome, c) for c in brutti]
          for r in x['righe'][1:]:
              prima = [c['t'] for c in x['cambi'] if c['t'] < r['t']]
              if prima: z2.append((nome, round(r['t'] - prima[-1])))
          print('   %s %d: %d passaggi (%d a figura aperta), %d cambi in tutto, %d mentre la voce parla%s'
                % (nome, g + 1, n, x['aperte'], len(x['cambi']), len(brutti), '' if not due and not lente else ', con ' + ('due concetti' if due else 'ritagli in ritardo')), flush=True)

    ok(tot >= 100, 'Z1 passaggi di riga in tutto: %d (chiesti 100), di cui %d a figura aperta' % (tot, apertel))
    ok(not male and not perr, 'Z1 niente si muove mentre la voce parla: %d cambi su %d passaggi %s %s' % (len(male), tot, male[:3], perr[:1]))
    stretti = [z for z in z2 if z[1] < 50]
    ok(not stretti, 'Z2 l ultimo cambio finisce almeno 50 ms prima della riga dopo: %d casi su %d sotto i 50 ms (il più stretto %s)'
       % (len(stretti), len(z2), min(z2, key=lambda z: z[1]) if z2 else '-'))
    x, e = leggi(IT, 360, 780, sporca=True)
    visti = [c for c in x['cambi'] if c['p']]
    ok(bool(visti), 'Z3 controprova: il cambio messo a metà riga si vede (%d cambi mentre la voce parla, primo %s)' % (len(visti), visti[:1]))
    b.close()
print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); raise SystemExit(1 if err else 0)
