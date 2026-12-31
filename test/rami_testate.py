"""N59 (26/12/2026): testata del layout a rami con un titolo lungo. A testo «Molto grande» una parola lunga spingeva l'ingranaggio fuori dallo schermo e, in «I tuoi piani», usciva dal riquadro.
Ogni livello di Home, Calendario e Studio che ha una testata, a 320 e 360 px, con il testo normale e molto grande e nomi di materia e di piano di quattro discipline, in italiano e in inglese:
niente scorre di lato, l'ingranaggio è tutto nello schermo e non sta sul titolo, nessuna scritta esce dal suo riquadro, i tasti restano di 44 px."""
from playwright.sync_api import sync_playwright
import sys
from comune import servi, ruolo_url, chiudi_rete
from comune_ricalcola import CREA
srv, BASE = servi(); err = []
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else ' -> %s' % (d,)))
    if not c: err.append(m)
NOMI = ['Storia contemporanea', 'Elettroencefalografia', 'Electromagnetism', 'Dirittocostituzionalecomparato']
ACCENDI = "async () => { await caricaChunk('rami.js', () => typeof Rami !== 'undefined'); localStorage.setItem('imc-rami', '1'); vai('studio'); }"
VAI = "async ([s, v]) => { s === 'cal' ? vai('cal', 'mese', oggi()) : vai(s); RamiPezzi.metti(s, v); disegna(); for (let i = 0; i < 4; i++) await new Promise(requestAnimationFrame); return document.querySelector('.testata h1').textContent; }"
GUARDA = """() => { const o = [], q = document.querySelector('.rm-ing').getBoundingClientRect(), h = document.querySelector('.testata h1'), t = h.getBoundingClientRect();
  if (document.documentElement.scrollWidth > innerWidth) o.push('scorre di lato ' + document.documentElement.scrollWidth);
  if (q.right > innerWidth + .5 || q.left < 0 || q.width < 43.5) o.push('ingranaggio da ' + Math.round(q.left) + ' a ' + Math.round(q.right));
  if (h.scrollWidth > h.clientWidth + 1) o.push('titolo tagliato'); if (t.right > q.left + .5 && t.bottom > q.top + .5 && t.top < q.bottom - .5) o.push('titolo sotto i tasti');
  for (const e of document.querySelectorAll('main .rm b, main .rm small, main .rm h2, main .rm .rm-k')) { const b = e.getBoundingClientRect(), r = e.closest('.rm-b, .rm-tronco')?.getBoundingClientRect(); if (b.width && r && (b.right > r.right + 1 || e.scrollWidth > e.clientWidth + 1) && getComputedStyle(e).display !== 'inline') o.push('esce dal riquadro: ' + e.textContent.slice(0, 24)); }
  return [...new Set(o)]; }"""
with sync_playwright() as p:
    b = p.chromium.launch(); c = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 740}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce'); chiudi_rete(c, forza=True)
    g = c.new_page(); g.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); g.clock.install(time='2027-01-11T09:20:00+01:00'); g.goto(ruolo_url(BASE + 'index.html', 'ospite')); g.wait_for_selector('.tabbar')
    for x in (['BIO', 'Biologia', 6, 16, {'gradino': 1}, 'ai-r1'], ['CHI', 'Chimica', 6, 16, {'gradino': 1}, 'ai-r2']): g.evaluate(CREA, x)
    g.evaluate("async () => { await Stato.scritto(); await Studio.pronto(); }"); g.evaluate(ACCENDI); g.wait_for_selector('.rm-radici'); male, visti, titoli = [], 0, set()
    LIV = [('oggi', []), ('oggi', ['oggi']), ('cal', []), ('cal', ['giornata']), ('studio', []), ('studio', ['gestisci']), ('studio', ['gestisci', 'gp|ai-r1']), ('studio', ['materie']), ('studio', ['materie', 'mt|BIO']), ('studio', ['crea']), ('studio', ['crea', 'materiali']), ('studio', ['ricalcola']), ('studio', ['tutto'])]
    for nome in NOMI:
        g.evaluate("async n => { for (const [i, c] of ['BIO', 'CHI'].entries()) Stato.salva({ ...(Stato.tutti('materia').find(m => m.codice === c) || { id: 'mat-' + c, type: 'materia', codice: c }), updatedAt: 0, nome: n }, true); for (const id of ['ai-r1', 'ai-r2']) { const p = JSON.parse(JSON.stringify(Studio.pkPiani().find(x => x.id === id))); p.titolo = n; PianiAI.salvaPiano(p); } await Stato.scritto(); }", nome)
        for scala in (1, 1.25):
            g.evaluate("s => { Stato.salva({ ...imp(), scala: s }); applicaTema(); }", scala)
            for w in (320, 360):
                g.set_viewport_size({'width': w, 'height': 740})
                for s, v in LIV:
                    t = g.evaluate(VAI, [s, v]); titoli.add(t); visti += 1; male += ['%s x%s %d px %s %s: %s' % (nome, scala, w, s, v, x) for x in g.evaluate(GUARDA)]
    # Biblioteca: il titolo in testata è il nome della cartella madre o quello del ramo aperto
    bib, nb = [], 0; g.evaluate("async () => { await caricaChunk('cartelle.js', () => typeof Cartelle !== 'undefined').catch(() => 0); for (const i of ['bm', 'bf']) await Stato.salva({ id: i, type: 'cartella', updatedAt: 1, nome: i }); await Stato.salva({ id: 'bl', type: 'libro', updatedAt: 1, nome: 'bl', materia: '', pdf: [{ id: 'drv-bl', nome: 'b.pdf', pagine: 9 }], fonte: 'auto', mappa: null }); for (const [i, d] of [['bf', 'bm'], ['bl', 'bf']]) await Stato.salva({ id: 'posto-' + i, type: 'posto', updatedAt: 1, dove: d }); vai('biblioteca'); }"); g.wait_for_selector('.rm-bi')
    for nome in NOMI:
        g.evaluate("async n => { for (const i of ['bm', 'bf', 'bl']) await Stato.salva({ ...Stato.prendi(i), nome: n }); }", nome)
        for scala in (1, 1.25):
            g.evaluate("s => { Stato.salva({ ...imp(), scala: s }); applicaTema(); }", scala)
            for w in (320, 360):
                g.set_viewport_size({'width': w, 'height': 740})
                for st in ({'qui': '', 'libro': ''}, {'qui': 'bm', 'libro': ''}, {'qui': 'bf', 'libro': ''}, {'qui': 'bf', 'libro': 'bl', 'tab': 'panoramica'}, {'qui': 'bf', 'libro': 'bl', 'tab': 'file'}):
                    t = g.evaluate("async s => { Object.assign(BibliotecaPagina.stato, { vista: 'tutti', cerca: '', tab: 'panoramica' }, s); disegna(); for (let i = 0; i < 4; i++) await new Promise(requestAnimationFrame); return document.querySelector('.testata h1').textContent; }", st); titoli.add(t); nb += 1; bib += ['%s x%s %d px %s: %s' % (nome, scala, w, st, x) for x in g.evaluate(GUARDA)]
                    if st['qui'] == 'bf' and not st['libro'] and t != nome: bib.append('titolo %s, atteso %s' % (t, nome))
    ok(not bib, 'T3 Biblioteca: %d schermate, ingranaggio e parole lunghe al loro posto' % nb, '%d: %s' % (len(bib), bib[:10]))
    ok(all(n in titoli for n in NOMI) and len(titoli) >= 12, 'T1 i titoli lunghi arrivano in testata (%d titoli diversi)' % len(titoli), titoli)
    ok(visti == len(NOMI) * 4 * len(LIV) and not male, 'T2 %d schermate a 320 e 360 px: ingranaggio e parole lunghe al loro posto' % visti, '%d: %s' % (len(male), male[:14])); b.close()
srv.shutdown(); print('\nTUTTO OK' if not err else '\nFALLITI: %d %s' % (len(err), err)); sys.exit(1 if err else 0)
