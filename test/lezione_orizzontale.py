"""Lezione in orizzontale (20/12/2026, voce 2 di B, direzione approvata dall'utente). Su tablet o computer in orizzontale
(≥ 900 px e landscape) la lezione va su due colonne: a sinistra barra della voce, concetto, livelli, testo e Avanti/Indietro;
a destra fonti, modello e Verifica con la rispiegazione, ognuna con il suo scorrimento. In verticale e a 360 px nulla cambia.
- A 1024×768 e 1366×1024: colonne affiancate senza sovrapposizione, testo a sinistra e Verifica a destra.
- B barra della voce con una forma sola a ogni larghezza (21/12, punto 3 di B: nome e «Paragrafo k di n» sopra, tasti, tratti sotto)
  e Avanti/Indietro dentro lo schermo senza scorrere.
- C righe del testo ≤ ~72 caratteri (larghezza della colonna ≤ 68ch del suo carattere), nessuno scorrimento laterale.
- D a fine scorrimento della colonna destra nessun controllo ha il centro sotto Wind (accesa).
- E 360×780: una colonna sola, nell'ordine di sempre (testo sopra la Verifica, Avanti in fondo), nessuno scorrimento laterale.
- F 0 errori di pagina.
- H (21/12) il tocco su una linguetta si vede entro 150 ms (punto 1 di B).
- G (21/12) Wind si posa nello spazio vuoto: nessun testo, opzione o tasto della lezione sotto di lui.
  Conta solo ciò che si vede (22/12), con la controprova che il controllo morde ancora.
- G2 (21/12, SCOUT 17 p. 2) lezione appena aperta con la voce spenta, 360×780 e 390×844: nessun controllo sotto Wind (a 360 non c'è
  posto vuoto: può coprire testo, mai un tasto).
Servizi simulati: window.claude (sample della lezione e delle rispiegazioni, tts) da test/lezione_rispiega_voce.py.
Chromium sulla build artefatto."""
import os, re, sys, subprocess
RAD = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); sys.path.insert(0, os.path.join(RAD, 'test'))
from playwright.sync_api import sync_playwright
from comune import servi, FERMO, FERMA, fermo, attesa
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
# 22/12: solo la parte che si vede, tagliata dagli antenati che scorrono (come limiti() in 07-posto.ts). Una riga scorsa via da .lz-lato
# (754–775 con il riquadro fino a 752) risultava «sotto Wind»: test instabile, con Wind al posto giusto
VISTO = """const visto = (e, r) => { let a = Math.max(0, r.top), z = Math.min(innerHeight, r.bottom);
    for (let p = e.parentElement; p; p = p.parentElement) if (getComputedStyle(p).overflowY !== 'visible') { const c = p.getBoundingClientRect(); a = Math.max(a, c.top); z = Math.min(z, c.bottom); }
    return { left: r.left, right: r.right, top: a, bottom: z }; };
  const sotto = (w, e, r) => { const v = visto(e, r); return v.right > v.left && v.bottom > v.top && w.left < v.right && w.right > v.left && w.top < v.bottom && w.bottom > v.top; };"""
forme = []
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
        pg.wait_for_function(FERMO, timeout=10000)
        # G (21/12, redesign): Wind si posa nello spazio vuoto, mai sopra testo, opzioni o tasti della lezione (posaWind, 200 ms dopo il cambio)
        SOTTO = """posto => { """ + VISTO + """ const w = posto || document.querySelector('dialog[open] .masc-tasto').getBoundingClientRect();
          const rr = e => { if (!e.matches('p,h3,label')) return [e.getBoundingClientRect()]; const g = document.createRange(); g.selectNodeContents(e); return [...g.getClientRects()]; };
          // 22/12 (Wind al leggio): dentro la barra della voce, che è opaca e fissa mentre legge, contano solo i comandi della barra
          const W = document.querySelector('dialog[open] .masc-tasto'), al = !posto && W.closest('.lz-voce');
          return [...(al || document).querySelectorAll(al ? 'span,button,.lz-traccia' : '.lz :is(p,h3,button,img,label)')].filter(e => e !== W && !W.contains(e) && rr(e).some(r => sotto(w, e, r))).map(e => e.textContent.trim().slice(0, 24)); }"""
        try: pg.wait_for_function('() => (' + fermo('dialog[open] .masc-tasto') + ')() && !(' + SOTTO + ')().length', timeout=5000); posato = True
        except Exception as e: posato = False; print('      Wind non si è posato in 5 s:', str(e)[:80])
        sotto = pg.evaluate(SOTTO)
        ok(posato and not sotto, f'G {nome}: Wind posato nello spazio vuoto, nulla sotto di lui ({sotto})')
        # Il controllo morde: con Wind messa a forza su una riga visibile è rosso. Si passa la posizione, non si sposta lei: mentre vola il transform la porta altrove
        morde = pg.evaluate('() => { ' + VISTO + """
          const e = [...document.querySelectorAll('.lz :is(p,button:not(.masc-tasto),label)')].find(e => { const v = visto(e, e.getBoundingClientRect()); return v.right > v.left && v.bottom - v.top > 8; });
          const v = visto(e, e.getBoundingClientRect()); return (""" + SOTTO + ')({ left: v.left, top: v.top, right: v.left + 52, bottom: v.top + 52 }); }')
        ok(len(morde) > 0, f'G {nome}: controprova, con Wind a forza su una riga visibile il controllo è rosso ({morde})')
        m = pg.evaluate(R)
        f = pg.evaluate("""() => { const q = s => document.querySelector('.lz-voce ' + s).getBoundingClientRect();
          const n = q('.lz-voce-n'), p = q('[data-az=pausa]'), t = q('.lz-traccia');
          return { ordine: n.bottom <= p.top + 1 && p.bottom <= t.top + 1, etich: document.querySelector('.lz-voce-n').textContent, alta: Math.round(q('').height) }; }""")
        forme.append((f['ordine'], f['alta']))
        ok(f['ordine'] and re.match(r'Paragrafo \d+ di \d+$', f['etich']), f'B {nome}: barra della voce nella forma unica, tratti con etichetta visibile ({f})')
        if OUT: pg.screenshot(path=os.path.join(OUT, 'lezione_orizzontale_' + nome + '.png'))
        t, d, v, n = m['testo'], m['dom'], m['voce'], m['nav']
        if lw >= 900:
            ok(t[2] <= d[0] and d[0] - t[2] >= 16, f'A {nome}: testo [{t[0]:.0f}–{t[2]:.0f}] a sinistra della Verifica [{d[0]:.0f}–{d[2]:.0f}], senza sovrapposizione')
            ok(v[2] <= d[0] and n[2] <= d[0], f'A {nome}: barra della voce e Avanti/Indietro nella colonna sinistra')
            ok(n[3] <= m['vh'] and n[1] >= 0, f'B {nome}: Avanti/Indietro dentro lo schermo ({n[1]:.0f}–{n[3]:.0f} su {m["vh"]})')
            ok((t[2] - t[0]) / m['ch'] <= 74, f'C {nome}: colonna del testo {(t[2] - t[0]) / m["ch"]:.0f} caratteri (≤ ~72)')
        else:
            ok(t[3] <= d[1] and n[1] >= d[1] and abs(t[0] - d[0]) < 1, f'E {nome}: una colonna, testo sopra la Verifica, Avanti dopo')
        ok(m['sw'] <= m['vw'], f'C {nome}: nessuno scorrimento laterale ({m["sw"]} ≤ {m["vw"]})')
        if lw >= 900:
            cop = pg.evaluate(COPERTI)
            ok(cop is not None, f'D {nome}: Wind accesa nel visore')
            ok(cop == [], f'D {nome}: a fine scorrimento nessun controllo sotto Wind {cop or ""}')
        if lw == 360:
            # H (21/12, R punto 1 di B): il tocco su una linguetta «p. N» si vede entro 150 ms (button:active, solo transform)
            pg.evaluate("() => { document.querySelector('dialog[open] .visore-corpo').scrollTop = 0; }")   # 22/12: non sotto la barra fissa mentre Wind legge
            pg.locator('.lz-testo .linguetta').first.scroll_into_view_if_needed()
            q = pg.locator('.lz-testo .linguetta').first.bounding_box(); pg.mouse.move(q['x'] + q['width'] / 2, q['y'] + q['height'] / 2); pg.mouse.down()
            try: pg.wait_for_function("() => { const m = getComputedStyle(document.querySelector('.lz-testo .linguetta')).transform; return m !== 'none' && new DOMMatrix(m).a < .995; }", timeout=150); premuto = True
            except Exception as e: premuto = False; print('      nessuna pressione in 150 ms:', str(e)[:60])
            pg.mouse.move(0, 0); pg.mouse.up()
            ok(premuto, f'H {nome}: la linguetta «p. N» risponde al tocco entro 150 ms')
        ok(not perr, f'F {nome}: 0 errori di pagina {perr[:2]}')
        if lw == 360:   # I (23/12): testo al massimo (1,25) su un telefono stretto, i comandi della voce si leggono per intero
            pg.evaluate("() => { const i = imp(); i.scala = 1.25; Stato.salva(i, true); document.documentElement.style.setProperty('--scala', '1.25'); }")
            TAGLIATI = "() => [...document.querySelectorAll('.lz-voce button')].filter(e => e.checkVisibility() && e.scrollWidth > e.clientWidth + 1).map(e => e.textContent.trim())"
            for eti in ('Pausa', 'Riprendi', 'Riascolta'):
                c = pg.locator('.lz-voce button', has_text=eti); v = attesa(c.first.wait_for, timeout=4000); r = pg.evaluate(TAGLIATI); ok(v and not r, f'I {nome} a 1,25: «{eti}» per intero (tagliati {r})')
                if eti == 'Pausa': c.first.click()
                elif eti == 'Riprendi':   # fino in fondo: «Finito», «Riascolta»
                    c.first.click(); pg.locator('.lz-traccia').focus()
                    for _ in range(2):   # qui si sente prima una rispiegazione, poi il concetto: ognuno si chiude con la freccia oltre l'ultimo tratto
                        pg.keyboard.press('End'); attesa(pg.wait_for_function, "() => document.querySelector('.lz-traccia span:last-child.ora')", timeout=4000); pg.keyboard.press('ArrowRight'); attesa(pg.wait_for_function, "() => !document.querySelector('.lz-traccia span:last-child.ora')", timeout=4000)
        ctx.close()
    # G2 (21/12, SCOUT 17 p. 2): lezione appena aperta, voce spenta. A 360×780 la lezione riempie lo schermo e non c'è un posto vuoto:
    # Wind restava su «Avanti» (tocco a 15 px dal bordo → Wind). Ora può coprire testo, mai un controllo; a 390×844 nulla sotto
    TOCCA = """() => { """ + VISTO + """ const w = document.querySelector('dialog[open] .masc-tasto'); if (!w) return null; const q = w.getBoundingClientRect();
      return [...w.closest('dialog').querySelectorAll('button, a[href], input, select, summary, [role=button], img')].filter(e => !w.contains(e) && e.getClientRects().length)
        .filter(e => sotto(q, e, e.getBoundingClientRect()))
        .map(e => (e.getAttribute('aria-label') || e.textContent).trim().slice(0, 24)); }"""
    for (lw, lh) in [(360, 780), (390, 844)]:
        ctx = b.new_context(viewport={'width': lw, 'height': lh}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
        ctx.add_init_script(ns['SAMPLE']); ctx.add_init_script(ns['TTS']); ctx.add_init_script("try { localStorage.setItem('imc-mascotte', '1'); } catch (e) {}")
        pg = ctx.new_page(); perr = []; pg.on('pageerror', lambda e: perr.append(str(e)))
        pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar')
        pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
        pg.evaluate(ns['LIBRO'], ['lz-bio', 'Fisiologia', 'Fisiologia', ns['BIO']])
        pg.evaluate("() => caricaChunk('lezione.js', () => typeof Lezione !== 'undefined')")
        pg.evaluate("() => Lezione.apri('lz-bio', [1, 2, 3], { titolo: 'Membrana', concetti: ['potenziale di membrana'] })")
        pg.wait_for_selector('.lz-dom .lz-q', timeout=15000)
        try: pg.wait_for_function('() => { const w = document.querySelector("dialog[open] .masc-tasto"); return w && w.getAnimations().every(' + FERMA + ') && !(' + TOCCA + ')().length; }', timeout=5000); libero = True
        except Exception: libero = False
        sotto = pg.evaluate(TOCCA)
        ok(libero and sotto == [], f'G2 {lw}x{lh}: lezione appena aperta, voce spenta: nessun controllo sotto Wind ({sotto})')
        if OUT: pg.screenshot(path=os.path.join(OUT, f'lezione_apertura_{lw}x{lh}.png'))
        ok(not perr, f'F G2 {lw}x{lh}: 0 errori di pagina {perr[:2]}')
        ctx.close()
    b.close()
# 23/12 (disegno confermato dall'utente): da 1000 px in orizzontale la barra è una colonna, uguale a 1024 e 1366; a 360 px è in cima, col campo «Chiedi a Wind» sotto i tratti
ok(forme[0][1] == forme[1][1] and forme[-1][1] <= 180, f'B la barra è alta uguale a 1024 e 1366 px, e a 360 px resta entro 180 px ({forme})')
srv.shutdown()
print('TUTTO OK' if not err else f'{len(err)} FALLITI')
sys.exit(1 if err else 0)
