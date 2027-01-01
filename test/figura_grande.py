"""31/12/2026 (N85, richiesta dell'utente: figura grande sopra la lezione sfocata, «mi piace molto la versione sottotitolata»): ciò che c'è di nuovo nel riquadro.
- D1 «Didascalia» mette la didascalia al posto della frase e la toglie; resta anche quando la voce passa alla frase dopo, e tornando si legge la frase di adesso, non quella di prima;
- D2 figura aperta dallo studente: subito la didascalia, solo «Chiudi»;
- D3 frase molto lunga: figura e tasti restano fermi e dentro lo schermo; se la frase non ci sta scorre col dito, senza chiudere la figura, e sfuma in fondo invece di tagliarsi;
- D4 tastiera: Tab gira fra figura e tasti, «Pausa» ed Esc rispondono; lo screen reader ha un nome per il riquadro e non legge due volte la frase;
- D5 contrasto di frase, «p. N» e tasti misurato sui pixel nei due temi, con sotto la parte più chiara o più scura della lezione: almeno 4,5;
- D6 a tutto schermo «Apri nel libro» sta a sinistra accanto a «p. N»;
- D7 didascalia spezzata a fine riga nel PDF: «te- trossido» torna una parola, «cis- trans» tiene il trattino se il libro lo usa, se il libro non lo dice non si tocca, «pre- e post-» neanche
  e nemmeno un prefisso davanti a una congiunzione («bi- o tridimensionali»), anche quando la fusione («bio») è una parola che il libro usa. Cinque materie, italiano e inglese;
- D8 formule con pedici e apici: nella frase sotto la figura restano pedici e apici.
Impalcatura di figura_voce.py. Uso: python3 test/figura_grande.py"""
import io, os
from PIL import Image
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
QUI = os.path.dirname(os.path.abspath(__file__)); _s = open(os.path.join(QUI, 'figura_voce.py'), encoding='utf8').read()
exec(compile(_s[_s.index('import os, re'):_s.index('with sync_playwright() as pw:')], os.path.join(QUI, 'figura_voce.py'), 'exec'))
import textwrap
A = "service_workers='block',"; APRI = textwrap.dedent(_s[_s.index('    def apri(L, w, hh'):_s.index('    for nome, L, w, hh in')]); assert APRI.count(A) == 1; APRI = APRI.replace(A, A + ' has_touch=True,')
VEDE = """() => { const a = document.querySelector('.lz-apre'), s = a.querySelector('.lz-dice'), v = [...s.children].filter(x => !x.hidden), R = e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.width, r.height].map(Math.round).join(); };
  return { testi: v.map(x => x.textContent.slice(0, 14)), dida: v.map(x => x.matches('.lz-dida')), tasti: [...a.querySelectorAll('.lz-tasti button')].map(b => b.textContent), giu: a.querySelector('[aria-pressed]')?.ariaPressed, misure: [a, ...a.querySelectorAll('img, .lz-dice, .lz-tasti')].map(R).join(' '), scorre: s.matches('.scorre'), su: s.scrollTop,
    dentro: a.getBoundingClientRect().top >= 0 && a.getBoundingClientRect().bottom <= innerHeight, img: Math.round(a.querySelector('img').getBoundingClientRect().width) }; }"""
LUNGA = ' '.join(['Il fascio che sta dietro raccoglie i rami posteriori e li porta verso la spalla, il gomito e la mano,'] * 9) + ' e lì finisce [p. 42].'
def lungo(L): p = L['tx'].split('\n\n'); q = p[1].split('. ') if L is IT else None; return dict(L, tx='\n\n'.join([p[0], '. '.join(q[:2]) + '. ' + LUNGA, p[2]]))
def libro(pag):   # l'interlinea di un libro vero: la didascalia su due righe è una didascalia sola
    u = io.BytesIO(); c = canvas.Canvas(u, pagesize=A4)
    for rr in pag:
        c.setFont('Helvetica', 10); c.drawString(60, 780, rr[0])
        if rr[1:]:
            c.setFillColorRGB(.2, .3, .7)
            for j in range(8): c.rect(60 + 45 * j, 560, 30, 60 + 12 * j, fill=1, stroke=0)
            c.setFillColorRGB(0, 0, 0)
            for k, x in enumerate(rr[1:]): c.drawString(60, 540 - 12 * k, x)
        c.showPage()
    c.save(); return list(u.getvalue())
with sync_playwright() as pw:
    b = pw.chromium.launch(); exec(APRI)
    def aperta(L, w, hh, id='p1.1', **k):
        ctx, pg = apri(L, w, hh, **k); avanti_fino(pg, id); aspetta(pg, APERTA); pg.evaluate('() => __passo()'); aspetta(pg, FERME); return ctx, pg
    # D1
    for L, w, hh in ((IT, 360, 780), (IT, 1180, 820)):
        ctx, pg = aperta(L, w, hh); a = pg.evaluate(VEDE); pg.get_by_role('button', name='Didascalia').click(); c = pg.evaluate(VEDE); pg.evaluate(SILENZIO); pg.evaluate("() => new Promise(ok => setTimeout(ok, 400))"); pg.evaluate('() => __passo()'); e = pg.evaluate(VEDE); pg.get_by_role('button', name='Didascalia').click(); f = pg.evaluate(VEDE)
        ok(a['testi'] == ['La Figura 2.1 '] and c['testi'] == e['testi'] == ['Figura 2.1 I t'] and c['giu'] == e['giu'] == 'true' and f['testi'] == ['Il fascio che '] and f['giu'] == 'false' and len({x['misure'] for x in (a, c, e, f)}) == 1 and pg.evaluate("() => __tts.active()") and not pg.perr, 'D1 %d×%d: frase %s, didascalia %s, resta alla frase dopo %s, poi la frase di adesso %s; niente si sposta e la voce continua %s' % (w, hh, a['testi'], c['testi'], e['testi'], f['testi'], pg.perr[:1])); ctx.close()
    # D2
    ctx, pg = apri(EN, 414, 800); pg.evaluate("() => document.querySelector('.lz-testo .lz-rim').click()"); x = pg.evaluate(VEDE); ok(x['dida'] == [True] and x['tasti'] == ['Chiudi'], 'D2 aperta dallo studente: didascalia e solo «Chiudi» (%s, %s)' % (x['testi'], x['tasti'])); ctx.close()
    # D3
    for w, hh, sc, deve in ((360, 780, 1, True), (360, 780, 1.3, True), (1180, 820, 1, False), (1180, 740, 1.3, None)):
        ctx, pg = apri(lungo(IT), w, hh); pg.evaluate("s => document.documentElement.style.setProperty('--scala', String(s))", sc); avanti_fino(pg, 'p1.1'); aspetta(pg, APERTA); pg.evaluate('() => __passo()'); aspetta(pg, FERME); a = pg.evaluate(VEDE); pg.evaluate(SILENZIO); aspetta(pg, "() => document.querySelector('.lz-dice > p').textContent.startsWith('Il fascio')"); pg.evaluate('() => __passo()'); c = pg.evaluate(VEDE)
        ok(a['misure'] == c['misure'] and a['dentro'] and a['img'] >= 140 and (deve is None or c['scorre'] == deve) and not a['scorre'] and not pg.perr, 'D3 %d×%d, testo %s: frase di %d lettere, figura larga %d px, niente si sposta%s %s' % (w, hh, sc, len(LUNGA), a['img'], ', la frase scorre' if c['scorre'] else ', la frase ci sta', pg.perr[:1]))
        if c['scorre']:
            d = ctx.new_cdp_session(pg); x, y, su = pg.evaluate("() => { const r = document.querySelector('.lz-dice').getBoundingClientRect(); return [r.left + r.width / 2, r.bottom - 8, r.height - 16]; }")
            for n in range(20):   # 20 volte: su, poi giù, e in fondo di nuovo su
                su = -abs(su) if n % 2 and n < 13 else abs(su)
                d.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': x, 'y': y if su > 0 else y + su}]})
                for k in range(1, 9): d.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [{'x': x, 'y': (y if su > 0 else y + su) - su * k / 8}]}); pg.evaluate("() => new Promise(requestAnimationFrame)")
                d.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []}); pg.evaluate("async () => { for (let i = 0; i < 4; i++) await new Promise(requestAnimationFrame); }")
            aspetta(pg, "() => { const s = document.querySelector('.lz-dice'); return !s || s.scrollTop + s.clientHeight >= s.scrollHeight - 1; }")
            z = pg.evaluate("() => { const s = document.querySelector('.lz-dice'), a = document.querySelector('.lz-apre'); if (!s) return null; const r = document.createRange(), p = s.querySelector('p:not([hidden])'); r.selectNodeContents(p); const u = [...r.getClientRects()].at(-1), q = s.getBoundingClientRect(), g = getComputedStyle(s); return [s.scrollTop > 20, s.scrollTop + s.clientHeight >= s.scrollHeight - 1, u.bottom <= q.bottom - parseFloat(g.paddingBottom) + 3, /gradient/.test(g.maskImage)]; }"); ok(z == [True] * 4, 'D3 %d×%d, testo %s: 20 scorrimenti sulla frase, la figura resta aperta, si arriva in fondo e l ultima riga esce dalla sfumatura (%s)' % (w, hh, sc, z))
        ctx.close()
    for w, hh in ((360, 780), (1180, 820)):   # sulla figura invece chiude, ogni volta, e per quel nome non si riapre da sola
        ctx, pg = aperta(IT, w, hh); d = ctx.new_cdp_session(pg); chiuse = 0
        for n in range(20):
            if n: pg.evaluate("() => document.querySelector('.lz-testo .lz-rim').click()")
            x, y = pg.evaluate("() => { const r = document.querySelector('.lz-foto').getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }"); d.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': x, 'y': y}]})
            for k in range(1, 6): d.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [{'x': x, 'y': y - 10 * k}]}); pg.evaluate("() => new Promise(requestAnimationFrame)")
            d.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []}); chiuse += pg.evaluate("() => !document.querySelector('.lz-apre')")
        pg.evaluate(SILENZIO); pg.evaluate("() => new Promise(ok => setTimeout(ok, 400))"); pg.evaluate('() => __passo()'); r = pg.evaluate("() => !!document.querySelector('.lz-apre')")
        ok(chiuse == 20 and not r and pg.evaluate("() => __tts.active()") and not pg.perr, 'D3 %d×%d: scorrere sulla figura la chiude %d volte su 20, alla frase dopo non si riapre (%s) e la voce continua %s' % (w, hh, chiuse, r, pg.perr[:1])); ctx.close()
    # D4
    ctx, pg = aperta(IT, 1180, 820, ipad=False); giro = []; pg.evaluate("() => document.querySelector('.lz-foto').focus()")
    for _ in range(3): giro.append(pg.evaluate("() => { const a = document.activeElement; return a.ariaLabel?.slice(0, 14) || a.textContent; }")); pg.keyboard.press('Tab')
    x = pg.evaluate("() => { const a = document.querySelector('.lz-apre'); return [a.getAttribute('role'), a.ariaLabel.slice(0, 10), a.querySelector('p').ariaHidden, document.querySelectorAll('.lz-apre button').length, getComputedStyle(a.querySelector('img')).cursor && a.querySelector('img').alt]; }"); ok(giro[:3] == ['Mostra grande:', 'Chiudi', 'Didascalia'] and x == ['group', 'Figura 2.1', 'true', 3, ''], 'D4 tastiera %s, nomi %s' % (giro, x))
    pg.evaluate("() => document.querySelector('[data-az=pausa]').focus()"); pg.keyboard.press('Enter'); aspetta(pg, "() => document.querySelector('[data-az=pausa]').textContent === 'Riprendi'"); ok(pg.locator('.lz-apre').count() == 1, 'D4 «Pausa» da tastiera: la figura resta'); pg.keyboard.press('Escape'); ok(pg.locator('.lz-apre').count() == 0 and pg.locator('.lz').count() == 1 and pg.evaluate("() => document.activeElement.className") == 'lz-rim', 'D4 Esc: figura chiusa, fuoco sul nome'); ctx.close()
    # D5: il testo si nasconde, si leggono i pixel del fondo dietro ogni elemento e si confronta il colore del testo col pixel peggiore
    lum = lambda c: sum(k * ((v / 255) / 12.92 if v / 255 <= .04045 else ((v / 255 + .055) / 1.055) ** 2.4) for k, v in zip((.2126, .7152, .0722), c)); rap = lambda a, c: (max(lum(a), lum(c)) + .05) / (min(lum(a), lum(c)) + .05)
    for tema in ('light', 'dark'):
        for w, hh in ((360, 780), (1180, 820)):
            ctx, pg = apri(IT, w, hh); pg.emulate_media(color_scheme=tema); pg.wait_for_function("t => document.documentElement.dataset.tema === t", arg='scuro' if tema == 'dark' else 'chiaro'); avanti_fino(pg, 'p1.1'); aspetta(pg, APERTA); pg.evaluate('() => __passo()'); aspetta(pg, FERME); pg.evaluate(SILENZIO); aspetta(pg, "() => document.querySelector('.lz-dice > p').textContent.startsWith('Il fascio')"); peggio = {}
            for estremo in ('#fff', '#000'):
                cc = pg.evaluate("""k => { document.querySelector('.lz').parentElement.style.background = k; const px = c => { const x = document.createElement('canvas').getContext('2d'); x.fillStyle = c; x.fillRect(0, 0, 1, 1); return [...x.getImageData(0, 0, 1, 1).data].slice(0, 3); };
                  return [...document.querySelectorAll('.lz-dice > p, .lz-dice p .linguetta, .lz-tasti button')].map(e => { const r = e.getBoundingClientRect(), o = [e.matches('p') ? 'frase' : e.matches('.linguetta') ? 'p. N' : e.textContent, px(getComputedStyle(e).color), r.left, r.top, r.right, r.bottom]; return o; }); }""", estremo)
                pg.add_style_tag(content='.lz-apre * { color: transparent !important; }'); im = Image.open(io.BytesIO(pg.screenshot())).convert('RGB')
                for nome, col, l, t, r, z in cc:
                    m = 16 if nome in ('Chiudi', 'Didascalia') else 2; zona = im.crop((int(l + m), int(t + m), int(r - m), int(z - m))); fondi = [c for n, c in zona.getcolors(1 << 20) if n > 3]; peggio[nome] = min([peggio.get(nome, 99)] + [rap(col, c) for c in fondi if nome != 'frase' or max(abs(p - q) for p, q in zip(c, zona.getpixel((3, 3)))) < 40])
                pg.evaluate("() => document.head.lastElementChild.remove()")
            ok(len(peggio) == 4 and min(peggio.values()) >= 4.5, 'D5 tema %s, %d×%d: contrasto minimo %s' % (tema, w, hh, {k: round(v, 1) for k, v in peggio.items()})); ctx.close()
    # D6
    for w, hh in ((360, 780), (1180, 820)):
        ctx, pg = aperta(IT, w, hh); pg.locator('.lz-foto').click(); pg.wait_for_selector('.fig-zoom img'); x = pg.evaluate("() => { const B = document.querySelector('.fig-zoom-barra'), b = [...B.querySelectorAll('button')].find(x => /libro/.test(x.textContent)).getBoundingClientRect(), p = B.querySelector('.linguetta').getBoundingClientRect(); return [Math.round(p.left), Math.round(p.right), Math.round(b.left), Math.round(b.right), Math.round(Math.abs(p.top + p.height / 2 - b.top - b.height / 2))]; }")
        ok(x[0] < 40 and 0 <= x[2] - x[1] <= 24 and x[4] <= 2 and x[3] <= w, 'D6 %d×%d: «p. N» e subito dopo «Apri nel libro», a sinistra (%s)' % (w, hh, x)); ctx.close()
    # D7: il PDF vero, con la didascalia spezzata su due righe
    CASI = (('Chimica', 'Figura 2.1 La struttura del te-', 'trossido di osmio nel reticolo', 'Il tetrossido si usa come fissativo.', 'La struttura del tetrossido di osmio nel reticolo'),
      ('Chimica', 'Figura 2.1 La forma cis-', 'trans del composto in soluzione', 'Il passaggio cis-trans avviene con la luce.', 'La forma cis-trans del composto in soluzione'),
      ('Chimica', 'Figura 2.1 La forma cis-', 'trans del composto in soluzione', 'Il passaggio avviene con la luce.', 'La forma cis- trans del composto in soluzione'),   # il libro non lo dice: non si tocca
      ('Storia', 'Figura 2.1 I trattati franco-', 'prussiani del secolo', 'I patti franco-prussiani e quelli dopo.', 'I trattati franco-prussiani del secolo'),
      ('Economics', 'Figure 2.1 The long-', 'run supply curve of the market', 'The long-run curve is flatter than the other.', 'The long-run supply curve of the market'),
      ('Economics', 'Figure 2.1 The equi-', 'librium of the market', 'Prices move to an equilibrium.', 'The equilibrium of the market'),
      ('Statistica', 'Figura 2.1 Punteggi pre-', 'e post-intervento nel campione', 'I punteggi salgono in tutti i gruppi.', 'Punteggi pre- e post-intervento nel campione'),
      ('Biology', 'Figure 2.1 Pre-', 'and post-synaptic cells of the junction', 'The two cells never touch each other.', 'Pre- and post-synaptic cells of the junction'),
      # (31/12, trovato da D) il prefisso sospeso davanti a una congiunzione non si unisce, nemmeno se la fusione è una parola del libro
      ('Radiologia', 'Figura 2.1 Immagini bi-', 'o tridimensionali del distretto', 'Nel bio di laboratorio si vedono le immagini tridimensionali.', 'Immagini bi- o tridimensionali del distretto'),
      ('Chimica', 'Figura 2.1 Il di-', 'o trisolfuro nel campione', 'Il dio antico e il trisolfuro non c’entrano fra loro.', 'Il di- o trisolfuro nel campione'),
      ('Physics', 'Figure 2.1 The ultra-', 'and infrared bands of the source', 'The ultraand bands are not a thing; infrared is.', 'The ultra- and infrared bands of the source'),
      # al contrario: la congiunzione dev'essere una parola intera, se no una parola vera spezzata non si cuce più
      ('Microbiologia', 'Figura 2.1 Il micro-', 'organismo nel terreno di coltura', 'Il microorganismo cresce lentamente.', 'Il microorganismo nel terreno di coltura'),
      ('Biochimica', 'Figura 2.1 Il co-', 'enzima della reazione descritta', 'Il coenzima si lega al sito.', 'Il coenzima della reazione descritta'),
      ('Biology', 'Figure 2.1 The inter-', 'ordinal relations of the groups', 'The interordinal relations are unclear.', 'The interordinal relations of the groups'),
      # (31/12, chiesto da B) la parola dopo il trattino comincia per «o» e continua con una lettera accentata: non è una congiunzione, si cuce lo stesso
      ('Medicina', 'Figura 2.1 Il micro-', 'oèdema del tessuto osservato', 'Il microoèdema si vede al microscopio.', 'Il microoèdema del tessuto osservato'))
    buono = ns['pdf']; ns['pdf'] = libro
    for mat, r1, r2, testo, att in CASI:
        F = 'Figura' if r1.startswith('Figura') else 'Figure'; L = dict(IT if F == 'Figura' else EN, nome=mat, pag=[['Inizio'], [testo, r1, r2], ['Fine']], tx="Prima una cosa semplice [p. 42].\n\nEcco un punto da guardare. La %s 2.1 mostra il caso [p. 42].\n\nPoi si va avanti [p. 42]." % F)
        ctx, pg = apri(L, 414, 800); x = pg.evaluate("() => document.querySelector('.lz-testo .lz-rim').fig.d.textContent"); ok(att in x and not pg.perr, 'D7 %s: «%s» + «%s» → «%s» %s' % (mat, r1[-8:], r2[:12], x, pg.perr[:1])); ctx.close()
    ns['pdf'] = lambda pag: buono(pag)
    # D8
    ctx, pg = apri(IT, 414, 800); pg.evaluate("() => { const p = document.querySelectorAll('.lz-testo > p')[1], w = document.createTreeWalker(p, 4); let n; while ((n = w.nextNode())) { const k = n.data.indexOf('fasci attorno'); if (k >= 0) { const c = n.splitText(k); c.splitText(5); const s = document.createElement('sub'); c.replaceWith(s); s.append(c); break; } } }"); avanti_fino(pg, 'p1.1'); aspetta(pg, APERTA); x = pg.evaluate("() => [document.querySelector('.lz-dice > p sub')?.textContent, document.querySelector('.lz-dice > p u')?.textContent, document.querySelectorAll('.lz-dice button').length]"); ok(x == ['fasci', 'Figura 2.1', 0], 'D8 pedici e nome sottolineato nella frase, nessun tasto doppio (%s)' % x); ctx.close()
    b.close()
print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); raise SystemExit(1 if err else 0)
