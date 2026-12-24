"""24/12/2026: gesti durante i silenzi di 900 ms in cui la figura si apre e rientra (4.3, coppia 17×18 dell'elenco di D).
Ogni gesto (pausa, doppio tocco su pausa, paragrafo prima e dopo, velocità, «Per frase», voce spenta e riaccesa, lettura interrotta da fuori, tocco sulla figura, concetto dopo,
chiusura) cade in ogni momento (prima che si apra, mentre cresce, aperta in silenzio, mentre la voce ne parla, mentre rientra, rientrata in silenzio), con la voce del sistema e di Claude:
- K1 mai due figure, mai un movimento mentre la voce parla;
- K2 in pausa, a voce spenta o a lettura interrotta niente si muove e la voce non riparte da sola;
- K3 ripresa la lettura si arriva in fondo, e la figura non ancora detta si rivede;
- K4 alla fine non resta niente: né riquadro, né nome acceso o che dice «chiudi»; 0 errori di pagina.
Di norma una scelta fissa di coppie; TUTTE=1 le prova tutte (132, circa 15 minuti), COPPIA=claude,rientra,pausa una sola. Simulati come in figura_voce.py. Uso: python3 test/figure_pause.py"""
import os, sys, textwrap
QUI = os.path.dirname(os.path.abspath(__file__)); _s = open(os.path.join(QUI, 'figura_voce.py'), encoding='utf8').read()
_a, _w = _s.index('import os, re'), _s.index('with sync_playwright() as pw:')
exec(compile(_s[_a:_w], os.path.join(QUI, 'figura_voce.py'), 'exec'))
sys.path.insert(0, QUI)
from comune import attesa
APRI = textwrap.dedent(_s[_s.index('    def apri(L, w, hh'):_s.index('    def avanti_fino(')])
# guarda a ogni fotogramma e fa il gesto nel momento chiesto. `parla` = la voce sta dicendo una riga
GUARDA = """([quando, gesto, claude]) => { const W = window.__w = { guai: [], fatto: false, vista: 0, dopo: 0, fermo: 0 }, q = s => document.querySelector(s), tasto = az => q('.lz-voce [data-az=' + az + ']');
  const parla = () => claude ? !!window.__parla : __dice.length > 0 && !__dice.at(-1).giu && speechSynthesis.speaking, riga = () => claude ? window.__riga || '' : (__dice.at(-1)?.t || '');
  const mostra = () => /mostra come i tronchi/.test(riga()), muove = () => { const e = q('.lz-apre'); return !!e && [e, ...e.children].some(x => x.getAnimations().some(a => a.playState === 'running')); };
  const f = { pausa: () => tasto('pausa').click(), doppia: () => { tasto('pausa').click(); setTimeout(() => tasto('pausa').click(), 50); }, indietro: () => tasto('indietro').click(), avanti: () => tasto('avanti').click(), ritmo: () => tasto('ritmo').click(),
    frasi: () => Ascolta.mettiFrasi(!Ascolta.frasi()), spenta: () => { q('[data-az=ascolta]').click(); }, fuori: () => claude ? __tts.stop() : speechSynthesis.cancel(), tocco: () => (q('.lz-apre') || q('.lz-rim')).click(),
    concetto: () => [...document.querySelectorAll('.lz-nav button')].find(b => b.textContent === 'Avanti').click(), chiudi: () => q('dialog[open] .visore-testa button').click() }[gesto];
  let da = 0, era = 0, rientra = 0; const t = () => performance.now(), giro = () => { requestAnimationFrame(giro); const n = document.querySelectorAll('.lz-apre').length, p = parla();
    if (n > 1) W.guai.push('due figure'); if (p && muove()) W.guai.push('si muove mentre parla: ' + riga().slice(0, 30)); if (p && mostra() && (n || q('.lz-accesa'))) { if (W.fatto) W.dopo++; else W.vista++; }
    if (n && !era) da = t(); era = n; if (W.vista && !p && muove() && !rientra) rientra = t(); if (W.fatto) return;
    const ora = { prima: claude ? !!window.__tace && /Ogni tronco/.test(riga()) && t() - __tace > 60 && !n : __dice.at(-1)?.t.startsWith('Ogni tronco') && !__dice.at(-1).giu && t() - __dice.at(-1).su > __lento - 60, cresce: n && !W.vista && t() - da > 60, aperta: n && !W.vista && t() - da > 480,
      voce: W.vista > 6, rientra: rientra && t() - rientra > 60, dopo: rientra && t() - rientra > 480 }[quando];
    if (ora) { W.fatto = true; W.stato = [n, muove(), p]; f(); W.quando = t(); } }; giro(); }"""
# la voce di Claude che va da sola: riga, silenzio lungo quanto chiesto, riga dopo; in pausa sta ferma
PILOTA = """() => { const P = __tts.pause, R = __tts.resume, sp = __tts.speak; let fermo = false, L = null; __tts.pause = async () => { fermo = true; return P(); }; __tts.resume = async () => { fermo = false; return R(); };
  __tts.onLine(e => { L.id = e.id; L.t = 0; window.__riga = L.r.find(x => x.id === e.id)?.text || ''; window.__parla = true; window.__tace = 0; });
  __tts.speak = function (r, o) { fermo = false; window.__parla = false; window.__tace = 0; L = { r, id: '', t: 0 }; return sp.call(__tts, r, o); };
  let u = performance.now(); setInterval(() => { const n = performance.now(), d = n - u; u = n; if (!L?.id || fermo) return; if (!__tts.active()) { window.__parla = false; return; } L.t += d;
    const gap = L.r[L.r.findIndex(x => x.id === L.id) + 1]?.gapBeforeMs || 0; if (window.__parla && L.t > 500) { window.__parla = false; window.__tace = n; __pos(60000); } if (!window.__parla && L.t > 500 + gap) { L.t = -1e9; __passo(); } }, 10); }"""
NIENTE = "() => document.querySelectorAll('.lz-apre, .lz-rim[aria-label*=chiudi], .lz-accesa, .lz-velo').length"
FINITA = "c => c ? !__tts.active() && !__parla && document.querySelector('.lz-voce-n')?.textContent === 'Finito' : document.querySelector('.lz-voce-n')?.textContent === 'Finito' && __dice.at(-1).giu"
DUEC = "() => { let gia = 0; const u = window.claude.use; window.claude.use = async c => { const f = await u(c); return c !== 'sample' ? f : async (t, o) => { const r = await f(t, o); if (!r.text.startsWith('{') && gia++) r.text = 'Il nervo mediano nasce da due fasci diversi [p. 42].'; return r; }; }; }"
QUANDO = ['prima', 'cresce', 'aperta', 'voce', 'rientra', 'dopo']; GESTI = ['pausa', 'doppia', 'indietro', 'avanti', 'ritmo', 'frasi', 'spenta', 'fuori', 'tocco', 'concetto', 'chiudi']
# «rientra» con «indietro» e «concetto», voce di Claude: rossi il 24/12, il movimento continuava sulla voce appena ripartita
FISSE = [('cresce', 'spenta'), ('rientra', 'indietro'), ('cresce', 'chiudi'), ('rientra', 'concetto'), ('aperta', 'doppia'), ('cresce', 'pausa')]
def passa(pg, ms): pg.evaluate("ms => new Promise(ok => { const t = performance.now(), g = () => performance.now() - t < ms ? requestAnimationFrame(g) : ok(); g(); })", ms)
with sync_playwright() as pw:
    b = pw.chromium.launch(); exec(compile(APRI, 'apri', 'exec'))
    coppie = [(c, q, g) for c in (False, True) for q in QUANDO for g in GESTI] if os.environ.get('TUTTE') else [(i % 2 == 0, q, g) for i, (q, g) in enumerate(FISSE)]
    if os.environ.get('COPPIA'): coppie = [(x[0] == 'claude', x[1], x[2]) for x in [os.environ['COPPIA'].split(',')]]
    for claude, quando, gesto in coppie:
        nome = '%s, %s: %s' % ('Claude' if claude else 'sistema', quando, gesto); altro = ('(%s)()' % DUEC,) if gesto == 'concetto' else ()
        if claude: altro += ("(%s)()" % PILOTA,)
        ctx, pg = apri(IT, 360, 780, sistema=not claude, altro=altro, due=gesto == 'concetto')
        if not claude: pg.evaluate("() => { window.__lento = 500; }")
        pg.evaluate(GUARDA, [quando, gesto, claude])
        fatto = attesa(lambda: aspetta(pg, "() => __w.fatto", 20000)); note = []
        if gesto in ('pausa', 'spenta', 'fuori', 'tocco'):
            # K2: fermo davvero (la voce del sistema interrotta da fuori può ripartire dalla riga dopo: si guarda solo che si arrivi in fondo)
            if gesto in ('pausa', 'spenta'):
                passa(pg, 350); k = "() => [document.querySelectorAll('.lz-apre').length, document.querySelectorAll('.lz-rim[aria-label*=chiudi]').length, window.__s ? __s.letture.length + (__riga || '') : __dice.length]"; a = pg.evaluate(k); passa(pg, 1300); c = pg.evaluate(k)
                if a != c: note.append(('K2', a, c))
                if gesto == 'spenta' and pg.evaluate(NIENTE): note.append(('K2 spenta', pg.evaluate(NIENTE)))
                pg.evaluate("g => document.querySelector(g === 'pausa' ? '.lz-voce [data-az=pausa]' : '[data-az=ascolta]').click()", gesto)
            else: passa(pg, 700); pg.evaluate("() => { const p = document.querySelector('.lz-voce [data-az=pausa]'); if (p && p.textContent === 'Riprendi') p.click(); }")
        if gesto == 'chiudi': passa(pg, 700)
        else: attesa(lambda: aspetta(pg, FINITA.replace('c =>', '() =>', 1).replace('c ?', 'true ?' if claude else 'false ?', 1), 25000)) or note.append(('K3 non arriva in fondo', pg.evaluate("() => [document.querySelector('.lz-voce [data-az=pausa]')?.textContent, document.querySelector('.lz-voce-n')?.textContent, window.__riga || __dice.at(-1)?.t]"))); passa(pg, 500)
        w = pg.evaluate("() => __w"); n = pg.evaluate(NIENTE)
        if n: note.append(('K4 resta', n, pg.evaluate("() => [...document.querySelectorAll('.lz-apre, .lz-rim[aria-label*=chiudi], .lz-accesa, .lz-velo')].map(x => x.className)")))
        if quando in ('prima', 'cresce', 'aperta') and gesto in ('pausa', 'doppia', 'indietro', 'ritmo', 'frasi', 'spenta') and not w['dopo']: note.append('K3 la figura non si rivede')
        ok(fatto and not w['guai'] and not note and not pg.perr, '%s %s' % (nome, (w.get('stato'), sorted(set(w['guai']))[:3], note, pg.perr[:1]))); ctx.close()
    b.close()
print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); raise SystemExit(1 if err else 0)
