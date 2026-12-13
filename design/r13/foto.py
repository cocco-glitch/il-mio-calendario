"""Foto e controlli dei prototipi R13 a 360 x 780 (Chromium).

Uso:  python3 design/r13/foto.py [cartella_uscita]
Per ogni combinazione (a, b, c), tema (chiaro, scuro) e schermata (oggi, quiz, premio) salva una foto
e misura: sbordo oltre 360 px, contrasto minimo del testo (WCAG), risposte del quiz visibili sopra la piega,
animazioni con movimento ridotto. Esce con codice 1 se un controllo fallisce.
"""
import json
import pathlib
import sys

from playwright.sync_api import sync_playwright

QUI = pathlib.Path(__file__).resolve().parent
OUT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else QUI.parents[1] / "test" / "artifacts" / "r13")
OUT.mkdir(parents=True, exist_ok=True)

MISURA = r"""() => {
  const lum = (c) => { const m = c.match(/[\d.]+/g).map(Number); const [r, g, b] = m.slice(0, 3).map(v => { v /= 255; return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; }); return [.2126 * r + .7152 * g + .0722 * b, m[3] ?? 1]; };
  const mix = (top, bot) => { const a = top.match(/[\d.]+/g).map(Number), b = bot.match(/[\d.]+/g).map(Number), al = a[3] ?? 1;
    return 'rgb(' + [0, 1, 2].map(i => a[i] * al + b[i] * (1 - al)).join(',') + ')'; };
  const fondo = (el) => { let stack = []; for (let e = el; e; e = e.parentElement) { const c = getComputedStyle(e).backgroundColor; if (c && c !== 'rgba(0, 0, 0, 0)' && c !== 'transparent') { stack.push(c); if ((c.match(/[\d.]+/g)[3] ?? 1) == 1) break; } }
    let c = stack.pop() || 'rgb(255,255,255)'; while (stack.length) c = mix(stack.pop(), c); return c; };
  const tel = document.getElementById('tel'), R = tel.getBoundingClientRect();
  let peggiore = { r: 99 }, falliti = [], sborda = [];
  for (const el of tel.querySelectorAll('*')) {
    const st = getComputedStyle(el), b = el.getBoundingClientRect();
    if (st.visibility === 'hidden' || st.display === 'none' || b.width === 0) continue;
    if (b.right > R.right + .5 && !el.closest('.verdetto:not(.su), .premio:not(.su)')) sborda.push(el.className || el.tagName);
    const testo = [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim());
    if (!testo || el.closest('.verdetto:not(.su), .premio:not(.su)')) continue;
    let op = 1; for (let e = el; e && e !== tel; e = e.parentElement) op *= +getComputedStyle(e).opacity;
    if (op < .9) continue;  // risposte spente dopo il verdetto: controllate a parte
    const [l1] = lum(st.color.startsWith('rgba') ? mix(st.color, fondo(el)) : st.color), [l2] = lum(fondo(el));
    const r = (Math.max(l1, l2) + .05) / (Math.min(l1, l2) + .05), grande = parseFloat(st.fontSize) >= 24 || (parseFloat(st.fontSize) >= 18.66 && +st.fontWeight >= 600);
    const soglia = grande ? 3 : 4.5, nome = (el.textContent.trim().slice(0, 28)) + ' [' + st.fontSize + ']';
    if (r < peggiore.r) peggiore = { r: +r.toFixed(2), nome };
    if (r < soglia) falliti.push(nome + ' ' + r.toFixed(2));
  }
  const risp = [...tel.querySelectorAll('.risp')], ultima = risp.length ? risp[risp.length - 1].getBoundingClientRect().bottom - R.top : null;
  const cert = tel.querySelector('.certezza .seg'), certB = cert ? cert.getBoundingClientRect().bottom - R.top : null;
  return { peggiore, falliti, sborda: [...new Set(sborda)].slice(0, 6), ultimaRisposta: ultima && Math.round(ultima), certezza: certB && Math.round(certB),
    scrollV: Math.round(tel.querySelector('.vista').scrollHeight - tel.querySelector('.vista').clientHeight) };
}"""

COMBO_TEMA = {"a": "chiaro", "b": "chiaro", "c": "scuro"}
righe, errori = [], 0
with sync_playwright() as p:
    br = p.chromium.launch()
    for ridotto in (False, True):
        ctx = br.new_context(viewport={"width": 360, "height": 780}, device_scale_factor=1, reduced_motion="reduce" if ridotto else "no-preference")
        pg = ctx.new_page()
        casi = [(c, t, s, "", "lontano") for c in "abc" for t in ("chiaro", "scuro") for s in ("oggi", "quiz", "premio")]
        casi += [(c, t, "quiz", "giusta", "lontano") for c in "abc" for t in ("chiaro", "scuro")]
        casi += [(c, COMBO_TEMA[c], "oggi", "", f) for c in "abc" for f in ("finale", "vigilia")]
        if ridotto:
            casi = [("a", "chiaro", "quiz", "sbagliata", "lontano"), ("b", "chiaro", "premio", "", "lontano"), ("c", "scuro", "oggi", "", "lontano")]
        for c, t, s, stato, fase in casi:
            url = QUI.joinpath("index.html").as_uri() + f"?foto=1&c={c}&t={t}&s={s}&stato={stato}&f={fase}"
            pg.goto(url)
            pg.evaluate("document.fonts.ready")
            pg.wait_for_timeout(450)
            m = pg.evaluate(MISURA)
            if ridotto:
                anim = pg.evaluate("() => document.getAnimations().filter(a => (a.effect?.getTiming?.().duration || 0) > 5).length")
                m["animazioni_lunghe"] = anim
            nome = f"{c}-{t}-{s}{'-' + stato if stato else ''}{'-' + fase if fase != 'lontano' else ''}{'-ridotto' if ridotto else ''}"
            pg.screenshot(path=str(OUT / f"{nome}.png"))
            ko = bool(m["falliti"] or m["sborda"] or (s == "quiz" and m["certezza"] and m["certezza"] > 780 and not stato) or m.get("animazioni_lunghe"))
            errori += ko
            righe.append((nome, m, ko))
        ctx.close()
    br.close()

for nome, m, ko in righe:
    extra = f" risposte fino a {m['ultimaRisposta']} px, certezza a {m['certezza']} px" if m["ultimaRisposta"] else ""
    print(f"{'KO' if ko else 'ok'} {nome:34} contrasto min {m['peggiore']['r']} ({m['peggiore'].get('nome', '')}){extra}"
          f"{' scorre ' + str(m['scrollV']) + ' px' if m['scrollV'] > 0 else ''}"
          f"{' FALLITI ' + json.dumps(m['falliti'], ensure_ascii=False) if m['falliti'] else ''}{' SBORDA ' + str(m['sborda']) if m['sborda'] else ''}"
          f"{' animazioni ' + str(m['animazioni_lunghe']) if m.get('animazioni_lunghe') else ''}")
print(f"\n{len(righe)} foto in {OUT} · {errori} con problemi")
sys.exit(1 if errori else 0)
