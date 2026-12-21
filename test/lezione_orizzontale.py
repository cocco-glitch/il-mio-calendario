"""Lezione in orizzontale (20/12/2026, voce 2 di B, direzione approvata dall'utente). Su tablet o computer in orizzontale
(≥ 900 px e landscape) la lezione va su due colonne: a sinistra barra della voce, concetto, livelli, testo e Avanti/Indietro;
a destra fonti, modello e Verifica con la rispiegazione, ognuna con il suo scorrimento. In verticale e a 360 px nulla cambia.
- A 1024×768 e 1366×1024: colonne affiancate senza sovrapposizione, testo a sinistra e Verifica a destra.
- B barra della voce su una riga (alta ≤ 64 px) e Avanti/Indietro dentro lo schermo senza scorrere.
- C righe del testo ≤ ~72 caratteri (larghezza della colonna ≤ 68ch del suo carattere), nessuno scorrimento laterale.
- D a fine scorrimento della colonna destra nessun controllo ha il centro sotto Wind (accesa).
- E 360×780: una colonna sola, nell'ordine di sempre (testo sopra la Verifica, Avanti in fondo), nessuno scorrimento laterale.
- F 0 errori di pagina.
- G (21/12) Wind si posa nello spazio vuoto: nessun testo, opzione o tasto della lezione sotto di lui.
Servizi simulati: window.claude (sample della lezione e delle rispiegazioni, tts) da test/lezione_rispiega_voce.py.
Chromium sulla build artefatto."""
import os, re, sys, subprocess
RAD = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); sys.path.insert(0, os.path.join(RAD, 'test'))
from playwright.sync_api import sync_playwright
from comune import servi
subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True)
srv, base = servi(os.path.join(RAD, 'dist-artefatto'))
OUT = os.environ.get('IMC_FOTO')
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
src = open(os.path.join(RAD, 'test', 'lezione_rispiega_voce.py')).read()
ns = {'json': __import__('json')}; exec(re.search(r"^BIO = .*?(?=^aspetta = )", src, re.S | re.M).group(0), ns)
R = """() => { const r = s => { const e = document.querySelector(s); if (!e) return null; const q = e.getBoundingClientRect(); return [q.left, q.top, q.right, q.bottom]; };
  const t = document.querySelector('.lz > .lz-testo'), cs = t && getComputedStyle(t), c = document.createElement('span');
  c.textContent = '0'.repeat(10); c.style.font = cs.font; document.body.append(c); const ch = c.getBoundingClientRect().width / 10; c.remove();
  return { testo: r('.lz > .lz-testo'), dom: r('.lz-dom'), voce: r('.lz-voce'), nav: r('.lz-nav'), lz: r('.lz'), ch, vw: innerWidth, vh: innerHeight,
    sw: Math.max(document.documentElement.scrollWidth, document.querySelector('dialog[open] .visore-corpo').scrollWidth) }; }"""
COPERTI = """() => { const w = document.querySelector('dialog[open] .masc-tasto'); if (!w) return null; const dlg = w.closest('dialog');
  dlg.querySelectorAll('*').forEach(e => { if (e.scrollHeight > e.clientHeight + 4 && /auto|scroll/.test(getComputedStyle(e).overflowY)) e.scrollTop = e.scrollHeight; });
  return [...dlg.querySelectorAll('button, a[href], input, select, textarea, summary, [role=button]')].filter(e => !w.contains(e) && e.getClientRects().length)
    .filter(e => { const q = e.getBoundingClientRect(), c = document.elementFromPoint(q.left + q.width / 2, q.top + q.height / 2); return !!c && w.contains(c); })
    .map(e => (e.getAttribute('aria-label') || e.textContent).trim().slice(0, 30)); }"""
with sync_playwright() as pw:
    b = pw.chromium.launch()
    for (lw, lh) in [(1024, 768), (1366, 1024), (360, 780)]:
        nome = f'{lw}x{lh}'
        ctx = b.new_context(viewport={'width': lw, 'height': lh}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
        ctx.add_init_script(ns['SAMPLE']); ctx.add_init_script(ns['TTS']); ctx.add_init_script("try { localStorage.setItem('imc-mascotte', '1'); } catch (e) {}")
        pg = ctx.new_page(); perr = []; pg.on('pageerror', lambda e: perr.append(str(e)))
        pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar')
        pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
        pg.evaluate(ns['LIBRO'], ['lz-bio', 'Fisiologia', 'Fisiologia', ns['BIO']])
        pg.evaluate("() => caricaChunk('lezione.js', () => typeof Lezione !== 'undefined')")
        pg.evaluate("() => { localStorage.setItem('imc-ascolta', '1'); Lezione.apri('lz-bio', [1, 2, 3], { titolo: 'Membrana', concetti: ['potenziale di membrana', 'pompa sodio potassio'] }); }")
        pg.wait_for_selector('.lz-dom .lz-q', timeout=15000); pg.wait_for_function("() => !!document.querySelector('.lz-voce')")
        pg.evaluate("() => __accendi()"); pg.wait_for_function("() => __s.letture.length === 1")
        pg.locator('.lz-dom .lz-q').nth(0).locator('.qz-opz-b', has_text='Dal colore').click()
        pg.wait_for_selector('.lz-ripara p', timeout=15000)
        pg.wait_for_function("() => !document.getAnimations().some(a => a.playState === 'running')", timeout=10000)
        # G (21/12, redesign): Wind si posa nello spazio vuoto, mai sopra testo, opzioni o tasti della lezione (posaWind, 200 ms dopo il cambio)
        SOTTO = """() => { const w = document.querySelector('dialog[open] .masc-tasto').getBoundingClientRect();
          const rr = e => { if (!e.matches('p,h3,label')) return [e.getBoundingClientRect()]; const g = document.createRange(); g.selectNodeContents(e); return [...g.getClientRects()]; };
          return [...document.querySelectorAll('.lz :is(p,h3,button,img,label)')].filter(e => rr(e).some(r =>
            r.width && w.left < r.right && w.right > r.left && w.top < r.bottom && w.bottom > r.top)).map(e => e.textContent.trim().slice(0, 24)); }"""
        try: pg.wait_for_function('() => !document.querySelector("dialog[open] .masc-tasto").getAnimations().length && !(' + SOTTO + ')().length', timeout=5000); posato = True
        except Exception as e: posato = False; print('      Wind non si è posato in 5 s:', str(e)[:80])
        sotto = pg.evaluate(SOTTO)
        ok(posato and not sotto, f'G {nome}: Wind posato nello spazio vuoto, nulla sotto di lui ({sotto})')
        m = pg.evaluate(R)
        if OUT: pg.screenshot(path=os.path.join(OUT, 'lezione_orizzontale_' + nome + '.png'))
        t, d, v, n = m['testo'], m['dom'], m['voce'], m['nav']
        if lw >= 900:
            ok(t[2] <= d[0] and d[0] - t[2] >= 16, f'A {nome}: testo [{t[0]:.0f}–{t[2]:.0f}] a sinistra della Verifica [{d[0]:.0f}–{d[2]:.0f}], senza sovrapposizione')
            ok(v[2] <= d[0] and n[2] <= d[0], f'A {nome}: barra della voce e Avanti/Indietro nella colonna sinistra')
            ok(v[3] - v[1] <= 64, f'B {nome}: barra della voce su una riga ({v[3] - v[1]:.0f} px ≤ 64)')
            ok(n[3] <= m['vh'] and n[1] >= 0, f'B {nome}: Avanti/Indietro dentro lo schermo ({n[1]:.0f}–{n[3]:.0f} su {m["vh"]})')
            ok((t[2] - t[0]) / m['ch'] <= 74, f'C {nome}: colonna del testo {(t[2] - t[0]) / m["ch"]:.0f} caratteri (≤ ~72)')
        else:
            ok(t[3] <= d[1] and n[1] >= d[1] and abs(t[0] - d[0]) < 1, f'E {nome}: una colonna, testo sopra la Verifica, Avanti dopo')
        ok(m['sw'] <= m['vw'], f'C {nome}: nessuno scorrimento laterale ({m["sw"]} ≤ {m["vw"]})')
        if lw >= 900:
            cop = pg.evaluate(COPERTI)
            ok(cop is not None, f'D {nome}: Wind accesa nel visore')
            ok(cop == [], f'D {nome}: a fine scorrimento nessun controllo sotto Wind {cop or ""}')
        ok(not perr, f'F {nome}: 0 errori di pagina {perr[:2]}')
        ctx.close()
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else f'{len(err)} FALLITI')
sys.exit(1 if err else 0)
