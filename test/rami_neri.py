"""N59.20 (27/12/2026, utente: «negli screenshot ho visto molti rettangoli neri… attira troppo l'attenzione»): nel layout nuovo nessun riquadro nero pieno, e nello scuro nessuno bianco. I titoli sono sole lettere, nel grigio di Wind.
Si guarda ogni fondo che si vede, div e disegni SVG, dai 24 px in su: se è senza colore (grigio, nero, bianco) e contro la pagina supera 7 a 1, è un riquadro pieno. I tasti colorati non c'entrano: hanno un colore, e dicono dove toccare.
N1 tutte le sezioni e i livelli, col giorno d'esame, a 360 e 1180 px, chiaro e scuro; N2 avvisi, suggerimenti, timer e barra della selezione, con le lettere leggibili; N3 il giorno d'esame si riconosce lo stesso; N4 il titolo del mese resta un tasto; N5 spento: avvisi come oggi; N6 il titolo è al centro del suo filo."""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, chiudi_rete
from comune_ricalcola import CREA
srv, BASE = servi(); err = []
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else ' -> %s' % (d,)))
    if not c: err.append(m)
AIUTI = """(() => { const t = document.createElement('canvas').getContext('2d', { willReadFrequently: true });
  const rgb = c => { t.clearRect(0, 0, 1, 1); t.fillStyle = '#000'; t.fillStyle = c; t.fillRect(0, 0, 1, 1); return [...t.getImageData(0, 0, 1, 1).data]; };
  const lum = c => { const f = x => (x /= 255) <= .04045 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4; return .2126 * f(c[0]) + .7152 * f(c[1]) + .0722 * f(c[2]); };
  window.contro = (a, b) => { const x = lum(rgb(a)), y = lum(rgb(b)); return (Math.max(x, y) + .05) / (Math.min(x, y) + .05); };
  window.neri = () => { const o = [], bg = getComputedStyle(document.body).backgroundColor; let n = 0;
    for (const e of document.body.querySelectorAll('*')) { const r = e.getBoundingClientRect(); if (r.width < 24 || r.height < 24 || !e.checkVisibility({ opacityProperty: true })) continue;
      const s = getComputedStyle(e), c = e instanceof SVGElement ? (/^(rect|circle|path)$/.test(e.tagName) ? s.fill : 'none') : s.backgroundColor; if (c === 'none') continue;
      const p = rgb(c); if (p[3] < 128) continue; n++; if (Math.max(p[0], p[1], p[2]) - Math.min(p[0], p[1], p[2]) < 40 && contro(c, bg) > 7) o.push((e.getAttribute('class') || e.id || e.tagName) + ' «' + e.textContent.trim().slice(0, 24) + '» ' + Math.round(r.width) + 'x' + Math.round(r.height)); }
    return { o, n }; }; })()"""
FERMI = "async () => { for (let i = 0; i < 4; i++) await new Promise(requestAnimationFrame); }"
VAI = "async ([s, v, m]) => { s === 'cal' ? vai('cal', m || 'mese', daYmd('2027-01-25')) : vai(s); RamiPezzi.metti(s, v); disegna(); for (let i = 0; i < 4; i++) await new Promise(requestAnimationFrame); return !!document.querySelector('main .rm'); }"
LIV = [('oggi', []), ('oggi', ['oggi']), ('cal', []), ('cal', [], 'settimana'), ('cal', [], 'agenda'), ('cal', ['giornata']), ('studio', []), ('studio', ['gestisci']), ('studio', ['gestisci', 'gp|ai-r1']), ('studio', ['materie']), ('studio', ['materie', 'mt|BIO']), ('studio', ['crea']), ('studio', ['ricalcola']), ('studio', ['tutto']), ('biblioteca', []), ('wind', []), ('altro', []), ('altro', ['asp']), ('altro', ['dati'])]
def apri(b, acceso=True):
    c = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce'); chiudi_rete(c, forza=True)
    if acceso: c.add_init_script("localStorage.setItem('imc-rami', '1')")
    g = c.new_page(); g.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); g.clock.install(time='2027-01-11T09:20:00+01:00'); g.goto(ruolo_url(BASE + 'index.html', 'ospite')); g.wait_for_selector('.rm-ing' if acceso else '.tabbar')
    g.evaluate(CREA, ['BIO', 'Biologia', 6, 14, {'gradino': 1}, 'ai-r1']); g.evaluate("async () => { Stato.salva({ id: 'es-1', type: 'esame', updatedAt: 0, nome: 'Esame di Biologia', data: '2027-01-25' }); await Stato.salva({ id: 'bl', type: 'libro', updatedAt: 1, nome: 'Atlante', materia: 'Biologia', pdf: [{ id: 'drv-bl', nome: 'b.pdf', pagine: 9 }], fonte: 'auto', mappa: null }); await Studio.pronto(); disegna(); }"); g.evaluate(AIUTI); return g
def tema(g, t): g.evaluate("t => { Stato.salva({ ...imp(), tema: t }); applicaTema(); }", t); g.evaluate(FERMI); return g.evaluate("() => document.documentElement.dataset.tema")
LETTERE = """s => { const e = document.querySelector(s), c = getComputedStyle(e), t = document.createElement('canvas').getContext('2d'); t.fillStyle = c.backgroundColor; t.fillRect(0, 0, 1, 1); const dentro = [...e.querySelectorAll('button')].filter(b => b.innerText.trim() && !b.classList.contains('btn')).map(b => contro(getComputedStyle(b).color, c.backgroundColor));
  return [neri().o, Math.min(contro(c.color, c.backgroundColor), ...dentro), t.getImageData(0, 0, 1, 1).data[3], contro(c.outlineColor, getComputedStyle(document.body).backgroundColor), c.outlineStyle, c.position]; }"""
VIA = "() => document.querySelectorAll('.avviso').forEach(a => a.remove())"
SOPRA = (('avviso', '.avviso', "() => avviso('Segnato come fatto.', 60000, undefined, [{ testo: 'Annulla', fn() {} }])", VIA), ('perdita', '.avviso', "() => avviso('⚠ 3 modifiche non salvate su questo dispositivo', 0, () => {})", VIA),
         ('suggerimento', '.aiuto', "async () => { await new Promise(r => conAiuti(r)); Aiuti.mostra(); }", "() => document.querySelector('.aiuto')?.remove()"),
         ('timer', '#timer-barra', "() => Timer.avvia({ durata: 25 })", "() => Timer.ferma()"), ('selezione', '.rm-sl', "() => { const S = BibliotecaPagina.stato; Object.assign(S, { vista: 'libri', seleziona: true }); S.scelti.add('bl'); disegna(); }", "() => { const S = BibliotecaPagina.stato; S.scelti.clear(); Object.assign(S, { vista: 'tutti', seleziona: false }); disegna(); }"))
with sync_playwright() as p:
    b = p.chromium.launch(); g = apri(b); male, fondi, viste = [], 0, 0
    for t in ('chiaro', 'scuro'):
        ok(tema(g, t) == t, 'N1 tema ' + t)
        for w, a in ((360, 780), (1180, 820)):
            g.set_viewport_size({'width': w, 'height': a})
            for l in LIV:
                rm = g.evaluate(VAI, [l[0], l[1], l[2] if len(l) > 2 else '']); x = g.evaluate('neri()'); viste += 1; fondi += x['n']; g.wait_for_selector('main .rm') if not rm else None; male += ['%s %d %s: %s' % (t, w, l, y) for y in x['o']]
        g.set_viewport_size({'width': 360, 'height': 780})
        # il titolo: niente fondo, grigio di Wind, e si legge
        g.evaluate(VAI, ['cal', [], '']); r = g.evaluate("() => { const e = document.querySelector('.rm-tronco'), i = document.createElement('i'); i.style.color = 'var(--tenue)'; document.body.append(i); const s = getComputedStyle(e), t = getComputedStyle(i).color; i.remove(); return [s.backgroundColor, s.color === t, contro(s.color, getComputedStyle(document.body).backgroundColor)]; }")
        ok(r[0] == 'rgba(0, 0, 0, 0)' and r[1] and r[2] >= 4.5, 'N1 %s: il titolo è sole lettere, nel grigio di Wind, %.1f a 1' % (t, r[2]), r)
        r = g.evaluate("() => { const q = document.querySelector('.rm-an .es'), z = q.closest('button'), i = getComputedStyle(q); return [i.fill, contro(i.stroke, getComputedStyle(document.body).backgroundColor), z.ariaLabel, document.querySelectorAll('.rm-me .es').length]; }")
        ok(r[0] == 'none' and r[1] >= 3 and 'esame' in r[2] and r[3] == 1, 'N3 %s: il giorno d’esame è un quadrato a contorno, uno solo, e lo dice a voce' % t, r)
        # ciò che compare sopra la pagina: stesso controllo, lettere leggibili anche sui tasti che ci stanno dentro, fondo pieno (sotto ci sono schede con altro testo)
        for nome, sel, apre, chiude in SOPRA:
            g.evaluate(VAI, ['biblioteca' if nome == 'selezione' else 'studio', [], '']); g.evaluate(apre); g.wait_for_selector(sel); g.evaluate(FERMI); r = g.evaluate(LETTERE, sel)
            ok(not r[0] and r[1] >= 4.5 and r[2] == 255, 'N2 %s, %s: non è nero, lettere %.1f a 1' % (t, nome, r[1]), r)
            if nome == 'perdita': ok(r[3] >= 3 and r[4] == 'solid', 'N2 %s, perdita di dati: bordo d’avvertenza, %.1f a 1' % (t, r[3]), r)
            if nome == 'selezione': ok(r[5] == 'fixed', 'N2 %s, la barra della selezione resta ferma mentre i libri scorrono' % t, r)
            g.evaluate(chiude)
    # N4 il titolo del mese è un tasto e si vede: la freccina, e 44 px
    g.evaluate(VAI, ['cal', [], '']); r = g.evaluate("() => { const e = document.querySelector('button.rm-tronco'), b = e.getBoundingClientRect(); return [b.width, b.height, !!e.querySelector('svg')]; }"); ok(min(r[:2]) >= 44 and r[2], 'N4 il mese resta un tasto, con la freccina', r); g.click('button.rm-tronco'); ok(g.locator('dialog input[type=date]').count() == 1, 'N4 e apre «Vai a una data»'); g.keyboard.press('Escape')
    # N6 il titolo sta sul suo filo, anche in una cartella col tasto «⋯» e col nome lungo, che va a capo senza finirci sotto
    storti, visti = [], 0
    for nome in ('Biologia', 'Dispense del corso integrato di scienze umane', 'Electromagnetism and optics'):
        g.evaluate("async n => { await caricaChunk('cartelle.js', () => typeof Cartelle !== 'undefined'); for (const [i, x] of [['c1', n], ['c2', 'Laboratorio'], ['c3', 'Atlanti']]) await Stato.salva({ id: i, type: 'cartella', updatedAt: 1, nome: x }); for (const i of ['c2', 'c3']) await Stato.salva({ id: 'posto-' + i, type: 'posto', updatedAt: 1, dove: 'c1' }); }", nome)
        for scala in (1, 1.3):
            g.evaluate("s => { Stato.salva({ ...imp(), scala: s }); applicaTema(); }", scala)
            for w, a in ((360, 780), (820, 1180), (1180, 820)):
                g.set_viewport_size({'width': w, 'height': a})
                for s, liv, qui in (('biblioteca', [], ''), ('biblioteca', [], 'c1'), ('cal', [], ''), ('studio', ['tutto'], '')):
                    g.evaluate(VAI, [s, liv, '']); g.evaluate("q => { Object.assign(BibliotecaPagina.stato, { vista: 'tutti', qui: q, libro: '' }); disegna(); }", qui); g.evaluate(FERMI)
                    r = g.evaluate("""() => { const t = document.querySelector('main .rm-tronco'), c = document.createRange(); c.selectNodeContents(t.querySelector('h2, b')); const b = c.getBoundingClientRect(), m = b.left + b.width / 2, z = +getComputedStyle(document.documentElement).getPropertyValue('--scala') || 1, x = t.closest('.rm-tes, .rm-bt')?.querySelector('.tendina-btn')?.getBoundingClientRect(), f = document.querySelector('main .rm-gg, main .rm-lar, main .rm-me, main .rm-wk').getBoundingClientRect();
                      return [Math.abs(m - f.left - f.width / 2), !x || b.right <= x.left, !!x]; }"""); visti += r[2]
                    if r[0] > 2 or not r[1]: storti.append([nome, scala, w, s, qui, r])
    ok(not storti and visti == 18, 'N6 72 titoli al centro del loro filo, 18 col tasto «⋯» accanto', [visti, len(storti), storti[:8]]); g.context.close()
    # N5
    v = apri(b, False); r = [v.evaluate("t => { Stato.salva({ ...imp(), tema: t }); applicaTema(); avviso('Prova ' + t, 60000); const e = [...document.querySelectorAll('.avviso')].pop(); return [...e.querySelectorAll('*')].length + neri().o.filter(x => x.startsWith('avviso')).length; }", t) for t in ('chiaro', 'scuro')]; ok(min(r) >= 1 and not v.locator('#rm-stili').count(), 'N5 spento: gli avvisi sono quelli di oggi', r)
    ok(viste == len(LIV) * 4 and fondi > viste * 5 and not male, 'N1 %d schermate, %d fondi guardati: nessun riquadro nero' % (viste, fondi), '%d: %s' % (len(male), male[:12])); b.close()
srv.shutdown(); print('\nTUTTO OK' if not err else '\nFALLITI: %d %s' % (len(err), err)); sys.exit(1 if err else 0)
