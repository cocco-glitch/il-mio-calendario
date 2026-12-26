"""U-175 (09/12) e I1 (23/12/2026, scelte dell'utente): nessun testo visibile sotto 13 px a 360 px, tranne le etichette in basso (12), e le viste del calendario restano senza
scorrimento orizzontale. Misura in Chromium la dimensione calcolata di ogni elemento con testo proprio, nelle schede principali
(Oggi, Calendario in Mese/Settimana/Giorno/Agenda, Studio, Biblioteca, Appunti, Altro), in un quiz e in «Nuovo evento». In più:
- in style.css nessuna misura in px sotto 13, tranne --fs-tab;
- nel Mese i titoli lunghi si tagliano senza «…»: si leggono almeno 5,5 lettere in media;
- i codici degli argomenti («Chi 4.3») si leggono interi, anche con «Molto grande»; uno più lungo della cella mostra «…»;
- le etichette in basso non si toccano, neppure con il testo «Molto grande» (1,25), e lì si vedono di almeno 13 px.
Servizi simulati: nessuno."""
import os, re
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, chiudi_rete, giorno_con_piano, MASCOTTE_SPENTA, FERMO

QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', 'dist'))))
URL = ruolo_url('http://127.0.0.1:%d/index.html' % srv.server_address[1], 'owner')   # i codici degli argomenti ci sono solo con i corsi
err, js = [], []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

MINIMI = r"""() => {
  const piccoli = [];
  for (const el of document.querySelectorAll('body *')) {
    if (!el.childNodes.length || ['SCRIPT', 'STYLE', 'SVG', 'svg', 'TEXT', 'text'].includes(el.tagName)) continue;
    if (![...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) continue;
    const r = el.getBoundingClientRect(); if (!r.width || !r.height) continue;
    const cs = getComputedStyle(el); if (cs.visibility === 'hidden' || el.closest('[hidden], details:not([open]) > :not(summary)')) continue;
    const z = parseFloat(getComputedStyle(document.getElementById('app') || document.body).zoom) || 1;
    const px = parseFloat(cs.fontSize);
    if (px * z < (el.classList.contains('tab-eti') ? 12 : 13) - .01) piccoli.push(px + 'px «' + el.textContent.trim().slice(0, 18) + '» .' + [...el.classList].join('.'));
  }
  return [...new Set(piccoli)].slice(0, 8);
}"""
EVENTI = """() => { const g = new Date(), iso = d => new Date(g.getFullYear(), g.getMonth(), d, 12).toISOString().slice(0, 10);
  ['Neuroanatomia', 'Tirocinio in reparto', 'Biochimica'].forEach((t, i) => [3, 8, 13, 18, 23].forEach(d => Stato.salva({ id: 'ev-' + i + d, type: 'evento', updatedAt: Date.now(), titolo: t, inizio: iso(d) + 'T0' + (7 + i) + ':00:00', fine: iso(d) + 'T0' + (8 + i) + ':00:00' }, true))); Stato.notifica(); }"""
LETTERE = """() => { const l = [...document.querySelectorAll('.mese-chip')].filter(x => x.offsetWidth && x.textContent.trim().length > 8); let n = 0;
  for (const e of l) { const fine = e.getBoundingClientRect().right, w = document.createTreeWalker(e, 4), g = document.createRange(); let t; while (t = w.nextNode()) for (let i = 0; i < t.length; i++) { g.setStart(t, i); g.setEnd(t, i + 1); if (g.getBoundingClientRect().right <= fine + .5) n++; } }
  return [l.length, l.length ? Math.round(100 * n / l.length) / 100 : 0, l.some(e => getComputedStyle(e).textOverflow === 'ellipsis' && !/^\\S{1,5} \\d/.test(e.textContent))]; }"""
CODICI = """() => { const l = [...document.querySelectorAll('.mese-chip')].filter(x => x.offsetWidth && /^\\S+ \\d+\\.\\d+$/.test(x.textContent.trim()));
  return [l.length, l.filter(e => getComputedStyle(e).textOverflow !== 'ellipsis' && e.scrollWidth > e.clientWidth).concat(l.filter(e => { const g = document.createRange(); g.selectNodeContents(e); return g.getBoundingClientRect().right > e.getBoundingClientRect().right + .3; })).map(e => e.textContent.trim())]; }"""
MARGINE = r"""() => Math.round(100 * Math.min(...[...document.querySelectorAll('.mese-chip')].filter(x => x.offsetWidth && /^\S+ \d+\.\d+$/.test(x.textContent.trim())).map(e => { const g = document.createRange(); g.selectNodeContents(e); return e.getBoundingClientRect().right - g.getBoundingClientRect().right; }))) / 100"""
ETICHETTE = """() => { const l = [...document.querySelectorAll('.tabbar .tab-eti')].filter(x => x.offsetWidth).map(x => { const g = document.createRange(); g.selectNodeContents(x); return g.getBoundingClientRect(); }).sort((a, b) => a.left - b.left);
  return [l.length, Math.round(10 * Math.min(...l.slice(1).map((r, i) => r.left - l[i].right))) / 10]; }"""
QUIZ = "async () => { void QuizApp.apri({ id: 'x' }, 'Prova', 'x', { id: 'ch', titolo: 'P', k: 1, n: 2 }, () => [{ id: 'd1', t: 'mcq', lv: 'Base', q: 'Quale nervo innerva il deltoide?', o: ['Ascellare', 'Radiale', 'Ulnare', 'Mediano'], e: ['Perché sì.'], ew: ['', '', ''], r: 'Libro' }], { occh: 'P', titolo: 'P', modo: 'studio', statiche: true }); }"
LARGO = "() => document.documentElement.scrollWidth - innerWidth"

with sync_playwright() as p:
    for resa in ('', '--font-render-hinting=full'):   # 23/12: la CI (e qualche telefono) disegna i caratteri qualche decimo di pixel più larghi: le misure devono reggere in tutt'e due i modi
        b = p.chromium.launch(args=[resa] if resa else [])
        pg = b.new_page(viewport={'width': 360, 'height': 800}); pg.on('pageerror', lambda e: js.append(str(e)))
        chiudi_rete(pg.context, forza=True); giorno_con_piano(pg.context); pg.add_init_script(MASCOTTE_SPENTA); pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.evaluate(EVENTI)
        nome = 'caratteri larghi' if resa else 'normale'
        for scheda, vista in [('oggi', None), ('cal', 'mese'), ('cal', 'settimana'), ('cal', 'giorno'), ('cal', 'agenda'), ('studio', None), ('biblioteca', None), ('appunti', None), ('altro', None)]:
            pg.evaluate("([s, v]) => vai(s, v || undefined)", [scheda, vista])
            pg.wait_for_function("([s, v]) => UI.scheda === s && (!v || UI.vista === v) && document.querySelector('main > *')", arg=[scheda, vista])
            dove = scheda + ('/' + vista if vista else '')
            ok(not pg.evaluate(MINIMI) , '%s · %s: nessun testo sotto 13 px (%s)' % (nome, dove, pg.evaluate(MINIMI)))
            ok(pg.evaluate(LARGO) <= 1, '%s · %s: niente scorrimento orizzontale a 360 px (+%d px)' % (nome, dove, pg.evaluate(LARGO)))
        pg.evaluate("vai('cal', 'mese')"); pg.wait_for_selector('.mese-chip'); pg.wait_for_function(FERMO)
        n, media, punti = pg.evaluate(LETTERE); ok(n >= 10 and media >= 5.5 and not punti, 'Mese: %s lettere leggibili in media su %d titoli lunghi, senza «…»' % (media, n))
        pg.evaluate(open(os.path.join(QUI, 'semina_studio.js'), encoding='utf8').read()); pg.evaluate("vai('cal', 'mese')"); pg.wait_for_selector('.mese-chip.studio'); pg.wait_for_function(FERMO)
        n, tagliati = pg.evaluate(CODICI); ok(n >= 10 and not tagliati, 'Mese: %d codici degli argomenti, nessuno tagliato (%s)' % (n, tagliati[:6]))
        for largo, scala in [(l, s) for l in (360, 390, 402, 412, 430) for s in ('1', '1.1', '1.25')]:   # 23/12 (D): gli spazi stretti finivano a 400 px e sui telefoni da 402 a 414 i codici si tagliavano
            pg.set_viewport_size({'width': largo, 'height': 800}); pg.evaluate("s => document.documentElement.style.setProperty('--scala', s)", scala); pg.wait_for_function(FERMO); n, gap = pg.evaluate(ETICHETTE)
            n2, tagliati = pg.evaluate(CODICI); ok(n2 >= 10 and not tagliati and pg.evaluate(MARGINE) >= .5, '%s, %d px, Mese con testo ×%s: %d codici, tutti interi, %s px di margine (%s)' % (nome, largo, scala, n2, pg.evaluate(MARGINE), tagliati[:6]))
            ok(n >= 4 and gap >= 2, '%s, %d px, etichette in basso con testo ×%s: %s px fra una e l’altra' % (nome, largo, scala, gap)); ok(not pg.evaluate(MINIMI), 'testo ×%s: nessuno sotto il minimo (%s)' % (scala, pg.evaluate(MINIMI)))
        pg.evaluate("vai('studio', 'piano')"); pg.wait_for_selector('.voce-pagine', state='attached')   # 23/12, rilievo di D: le pagine uscivano dalla riga di 7 px (di 24-50 px con «Molto grande»)
        for largo, scala in [(l, s) for l in (360, 390, 402, 412, 430) for s in ('1', '1.25')]:
            pg.set_viewport_size({'width': largo, 'height': 800}); pg.evaluate("s => document.documentElement.style.setProperty('--scala', s)", scala); pg.evaluate("() => document.querySelectorAll('main details:not([open]) > summary').forEach(s => s.click())"); pg.wait_for_function(FERMO)
            n3, fuori = pg.evaluate("() => { const l = [...document.querySelectorAll('.voce-pagine')].filter(e => e.offsetHeight); return [l.length, l.filter(e => e.scrollWidth > e.clientWidth).map(e => e.textContent)]; }")
            ok(n3 >= 3 and not fuori, '%s, %d px, Piano con testo ×%s: %d righe con le pagine, nessuna esce (%s)' % (nome, largo, scala, n3, fuori[:3]))
        pg.evaluate("vai('cal', 'mese')"); pg.wait_for_selector('.mese-chip')
        pg.set_viewport_size({'width': 360, 'height': 800}); pg.evaluate("document.documentElement.style.setProperty('--scala', '1')")
        # un codice più lungo della cella («Genet 12.14») non si taglia mai a metà senza dirlo: «Genet 12.1» sarebbe un altro argomento
        pg.evaluate("() => { Stato.salva({ id: 'ev-lungo', type: 'evento', updatedAt: Date.now(), titolo: 'Genet 12.14', inizio: ymd(oggi()) + 'T06:00:00', fine: ymd(oggi()) + 'T07:00:00' }, true); vai('cal', 'mese'); }")
        pg.wait_for_function("() => [...document.querySelectorAll('.mese-cella .mese-chip')].some(e => e.textContent === 'Genet 12.14')")
        x = pg.evaluate("() => { const e = [...document.querySelectorAll('.mese-cella .mese-chip')].find(e => e.textContent === 'Genet 12.14'); return [e.scrollWidth > e.clientWidth, getComputedStyle(e).textOverflow]; }")
        ok(x == [True, 'ellipsis'], 'Mese: un codice che non sta mostra «…» (%s)' % x)
        for che, apri, sel in (('Nuovo evento', '() => { apriNuovo(); }', 'dialog[open]'), ('quiz', QUIZ, '.qz-domanda')):
            pg.evaluate(apri); pg.wait_for_selector(sel); pg.wait_for_function(FERMO); ok(not pg.evaluate(MINIMI), '%s: nessun testo sotto 13 px (%s)' % (che, pg.evaluate(MINIMI)))
            pg.keyboard.press('Escape'); pg.wait_for_function("() => !document.querySelector('dialog[open]')")
        pg.close()
    css = re.sub(r'/\*.*?\*/', '', open(os.path.join(QUI, '..', 'public', 'style.css'), encoding='utf8').read(), flags=re.S)
    piccole = [x for x in re.findall(r'(?:font-size:|font:[^;}]*?)\s*(\d+(?:\.\d+)?)px', css) if float(x) < 13]; ok(not piccole, 'style.css: nessuna misura sotto 13 px (%s)' % piccole[:5])
    ok(not js, 'nessun errore JS: %s' % js[:2])
    b.close()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
raise SystemExit(1 if err else 0)
