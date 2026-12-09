"""U-109 + U-111 (WCAG 1.4.11, contrasto non testuale ≥ 3:1), misurati nel browser nei 4 temi
(chiaro, scuro, Vivace chiaro, Vivace scuro) con l'accento predefinito e con uno chiaro scelto dall'utente:
- U-111: il bordo dei campi di testo e dei select si distingue dal riempimento del campo, dalla scheda e dallo sfondo (prima trasparente, 1,14:1);
- U-109: l'indicatore di fuoco (outline dei pulsanti, bordo dei campi) si distingue dallo sfondo (prima l'accento puro: 2,89:1 nel tema scuro).
"""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

# colore calcolato → rgb (il browser risolve color-mix e le variabili); contrasto WCAG del colore visto sopra l'altro (un bordo trasparente vale 1:1)
MISURA = """() => {
  const rgb = (s, sotto) => { const c = document.createElement('canvas').getContext('2d'); c.fillStyle = sotto || '#000'; c.fillRect(0, 0, 1, 1); c.fillStyle = s; c.fillRect(0, 0, 1, 1); return [...c.getImageData(0, 0, 1, 1).data].slice(0, 3); };
  const lum = c => { const v = c.map(x => { x /= 255; return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); }); return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]; };
  const cr = (a, b) => { const x = lum(rgb(a, b)), y = lum(rgb(b)); return Math.round((Math.max(x, y) + .05) / (Math.min(x, y) + .05) * 100) / 100; };
  const v = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
  const card = document.createElement('section'); card.className = 'card'; const inp = document.createElement('input'); inp.type = 'text'; const sel = document.createElement('select');
  const btn = document.createElement('button'); btn.className = 'btn neutro'; btn.textContent = 'x'; card.append(inp, sel, btn); document.querySelector('main').prepend(card);
  const bordo = getComputedStyle(inp).borderTopColor, bordoSel = getComputedStyle(sel).borderTopColor;
  inp.focus(); const fuocoCampo = getComputedStyle(inp).borderTopColor, fs = getComputedStyle(inp), spesso = fs.outlineStyle !== 'none' && fs.outlineColor === fuocoCampo && parseFloat(fs.outlineWidth) + parseFloat(fs.borderTopWidth) >= 2;
  const out = { bordoCampo: cr(bordo, v('--sup2')), bordoScheda: cr(bordo, getComputedStyle(card).backgroundColor), bordoSfondo: cr(bordo, v('--bg')),
    bordoSelect: cr(bordoSel, getComputedStyle(card).backgroundColor), fuocoCampoScheda: cr(fuocoCampo, getComputedStyle(card).backgroundColor),
    fuocoCampoSpesso: spesso };
  card.remove(); return out; }"""
# l'outline di :focus-visible: si accende con la tastiera (Tab), non col clic
FUOCO = """() => { const b = document.activeElement; if (!b || b === document.body) return null;
  const rgb = (s, sotto) => { const c = document.createElement('canvas').getContext('2d'); c.fillStyle = sotto || '#000'; c.fillRect(0, 0, 1, 1); c.fillStyle = s; c.fillRect(0, 0, 1, 1); return [...c.getImageData(0, 0, 1, 1).data].slice(0, 3); };
  const lum = c => { const v = c.map(x => { x /= 255; return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); }); return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]; };
  const cr = (a, b) => { const x = lum(rgb(a, b)), y = lum(rgb(b)); return Math.round((Math.max(x, y) + .05) / (Math.min(x, y) + .05) * 100) / 100; };
  const s = getComputedStyle(b), v = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
  return { stile: s.outlineStyle, spessore: s.outlineWidth, bg: cr(s.outlineColor, v('--bg')), sup: cr(s.outlineColor, v('--sup')) }; }"""

TEMI = [('chiaro', 'chiaro', ''), ('scuro', 'scuro', ''), ('Vivace chiaro', 'chiaro', 'vivace'), ('Vivace scuro', 'scuro', 'vivace')]
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    for accento in ('', '#7dd3fc'):
        for nome, tema, stile in TEMI:
            et = nome + (' · accento ' + accento if accento else '')
            # 09/12 (CI 48261301067: outline None): si aspetta il salvataggio, così il suo ridisegno arriva prima delle misure e non tra Tab e Maiusc+Tab
            pg.evaluate("async ([t, s, a]) => { const i = imp(); i.tema = t; i.stile = s; if (a) i.accento = a; else delete i.accento; await Stato.salva(i); applicaTema(); vai('oggi'); }", [tema, stile, accento])
            pg.wait_for_function("t => document.documentElement.dataset.tema === t", arg=tema)
            m = pg.evaluate(MISURA)
            ok(min(m['bordoCampo'], m['bordoScheda'], m['bordoSfondo'], m['bordoSelect']) >= 3,
               '%s: bordo dei campi ≥ 3:1 su campo, scheda, sfondo e select (%s)' % (et, {k: m[k] for k in ('bordoCampo', 'bordoScheda', 'bordoSfondo', 'bordoSelect')}))
            ok(m['fuocoCampoScheda'] >= 3 and m['fuocoCampoSpesso'], '%s: campo a fuoco con bordo ≥ 3:1 e 2 px (%s)' % (et, m['fuocoCampoScheda']))
            pg.evaluate("() => { document.activeElement && document.activeElement.blur(); document.querySelector('.tabbar button').focus({ focusVisible: true }); }")
            pg.keyboard.press('Tab'); pg.keyboard.press('Shift+Tab')
            f = pg.evaluate(FUOCO)
            ok(f and f['stile'] != 'none' and min(f['bg'], f['sup']) >= 3, '%s: outline del fuoco da tastiera ≥ 3:1 su sfondo e scheda (%s)' % (et, f))
            if not accento and not stile:   # 09/12: un ridisegno in sottofondo (salvataggio, sync) non toglie il fuoco da tastiera alla barra
                fr = pg.evaluate("() => { const prima = document.activeElement; disegna(); const b = document.activeElement; return [prima.closest('.tabbar') ? (prima.textContent || '').trim() : null, b && b.closest('.tabbar') ? (b.textContent || '').trim() : b && b.tagName, b && b.matches(':focus-visible')]; }")
                ok(fr[0] and fr[0] == fr[1] and fr[2], '%s: dopo un ridisegno il fuoco da tastiera resta sulla stessa scheda della barra, visibile (%s)' % (et, fr))
    ok(not pagina_err, 'nessun errore in pagina (%s)' % pagina_err[:2])
    b.close()

srv.shutdown()
if err:
    print('\nFALLITI %d' % len(err)); sys.exit(1)
print('\nTUTTO OK')
