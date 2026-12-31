"""24/12/2026: figura aperta dalla voce, coi tocchi. N85 (31/12): sopra la lezione sfocata.
- T1 mentre cresce e mentre rientra il riquadro non copre mai la barra di Wind: «Pausa» si tocca in ogni istante. Fino a N85 qui si guardavano le parole della frase: ora stanno nel riquadro;
- T2 ogni tasto della barra di Wind risponde al primo tocco: Pausa, frecce, barra, «Chiedi a Wind», altoparlante. «Chiudi» della lezione è sotto la sfocatura: il primo tocco toglie la figura, il secondo chiude la lezione, come Esc;
- T3 un tocco sullo sfondo, dove non c'è un tasto, chiude la figura e non fa partire altro (N49, 24/12: prima non faceva niente);
- T4 schermo bloccato (o telefonata) a figura aperta: figura chiusa, sfondo normale, «Riprendi» sullo stesso paragrafo, niente riparte da sé (voce_sospesa.py ha gli altri casi).
- T5 iPhone (24/12, video e prova dell'utente): Safari può spostare la pagina da sé appena la figura si apre, e la figura si toglieva subito. Spostata di 120 px al
  fotogramma dopo, la pagina torna al suo posto e la figura resta; se intanto c'è un dito che scorre, vince il dito.
- T6 la pagina che si sposta di pochi pixel non toglie la figura, oltre 24 px sì; T7 frase che comincia col nome della figura: si apre lì; T8 la barra del browser che va e viene non la toglie; T9 senza ritaglio (PDF illeggibile) niente riquadro vuoto.
- T10 testo lungo, telefono e tablet in orizzontale: la figura si apre senza spostare il testo, con la frase sotto; T11 nel riquadro il disegno è intero, non tagliato ai lati; T12 figura alta e stretta aperta grande: tutta sullo schermo, sopra la didascalia;
  T13 lezione salvata senza pagine valide per il concetto: le figure ci sono lo stesso;
- T14 a voce accesa, «Avanti» o un altro livello con la figura aperta, da Wind o dallo studente: non resta niente, la voce legge solo il testo nuovo e la figura si riapre al suo paragrafo.
Tocchi veri (touchscreen), voce simulata come in figura_voce.py. Uso: python3 test/figura_voce_tocchi.py"""
import base64, io, os, textwrap
from PIL import Image
from comune import attesa
QUI = os.path.dirname(os.path.abspath(__file__)); _s = open(os.path.join(QUI, 'figura_voce.py'), encoding='utf8').read()
exec(compile(_s[_s.index('import os, re'):_s.index('with sync_playwright() as pw:')], os.path.join(QUI, 'figura_voce.py'), 'exec'))
A = "service_workers='block',"; APRI = textwrap.dedent(_s[_s.index('    def apri(L, w, hh'):_s.index('    for nome, L, w, hh in')]); assert APRI.count(A) == 1; APRI = APRI.replace(A, A + ' has_touch=True,')
# a ogni istante del movimento: quante volte «Pausa» non era toccabile
COPRE = """() => { const el = document.querySelector('.lz-apre'), an = [el, ...document.querySelectorAll('.lz, .lz *')].flatMap(e => e.getAnimations()).filter(a => a.effect.getTiming().iterations !== Infinity); an.forEach(a => a.pause());
  const q = document.querySelector('[data-az=pausa]').getBoundingClientRect(), f = () => document.elementFromPoint(q.x + q.width / 2, q.y + q.height / 2)?.closest('[data-az=pausa]') ? 0 : 1, fine = Math.max(...an.map(a => a.effect.getComputedTiming().endTime));
  let max = 0, viste = 0; for (let t = 0; t < fine; t += 10) { an.forEach(a => { a.currentTime = Math.min(t, a.effect.getComputedTiming().endTime - 1); }); if (+getComputedStyle(el).opacity) { viste++; max += f(); } } an.forEach(a => a.finish()); return [viste, Math.round(max)]; }"""
COSA = "() => [__s.letture.length, document.querySelector('.lz-voce-n').textContent, document.querySelector('[data-az=pausa]')?.textContent, document.querySelectorAll('dialog[open], .foglio-sfondo').length, document.activeElement?.tagName, !!document.querySelector('.lz-apre')]"
with sync_playwright() as pw:
    b = pw.chromium.launch(); exec(APRI)
    def aperta(L, w, hh):
        ctx, pg = apri(L, w, hh); avanti_fino(pg, 'p1.1'); aspetta(pg, APERTA); return ctx, pg
    for L, w, hh in ((IT, 360, 780), (IT, 414, 800), (EN, 820, 1180), (EN, 1180, 740)):
        ctx, pg = aperta(L, w, hh); x = pg.evaluate(COPRE); ok(x[0] > 15 and x[1] == 0, 'T1 %d×%d, cresce: «Pausa» sempre toccabile (%s)' % (w, hh, x))
        aspetta(pg, FERME); pg.evaluate("() => FiguraVoce.chiudi(true)"); x = pg.evaluate(COPRE); ok(x[0] > 15 and x[1] == 0, 'T1 %d×%d, rientra: «Pausa» sempre toccabile (%s)' % (w, hh, x)); ctx.close()
    CASI = {'Pausa': ("document.querySelector('[data-az=pausa]')", "p => document.querySelector('[data-az=pausa]').textContent !== p[2]"),
      'paragrafo dopo': ("document.querySelector('[data-az=avanti]')", "p => __s.letture.length > p[0]"), 'paragrafo prima': ("document.querySelector('[data-az=indietro]')", "p => __s.letture.length > p[0]"),
      'barra': ("document.querySelector('.lz-traccia').lastElementChild", "p => __s.letture.length > p[0]"), 'Chiedi a Wind': ("document.querySelector('.lz input, .lz textarea')", "() => /INPUT|TEXTAREA/.test(document.activeElement.tagName)"),
      'altoparlante': ("document.querySelector('[data-az=ascolta]')", "() => document.querySelector('[data-az=ascolta]').getAttribute('aria-pressed') === 'false'"),
      'Chiudi': ("[...document.querySelectorAll('dialog button')].find(b => b.textContent.trim() === 'Chiudi')", "() => !document.querySelector('.lz-testo')")}
    for w, hh in ((414, 800), (1180, 740)):
        for nome, (el, fatto) in CASI.items():
            ctx, pg = aperta(IT, w, hh); aspetta(pg, FERME); p = pg.evaluate(COSA); r = pg.evaluate("() => { const r = (%s).getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; }" % el); pg.touchscreen.tap(*r)
            if nome == 'Chiudi': x = pg.evaluate(COSA); ok(not x[5] and pg.locator('.lz-testo').count() == 1, 'T2 %d×%d, «Chiudi» della lezione: il primo tocco toglie la figura e la lezione resta' % (w, hh)); pg.touchscreen.tap(*r)
            try: aspetta(pg, '() => (%s)(%s)' % (fatto, json.dumps(p)), 4000); si = True
            except Exception: si = False
            ok(si and not pg.perr, 'T2 %d×%d, «%s» risponde al %s tocco %s' % (w, hh, nome, 'secondo' if nome == 'Chiudi' else 'primo', '' if si else pg.evaluate(COSA))); ctx.close()
        ctx, pg = aperta(IT, w, hh); aspetta(pg, FERME); p = pg.evaluate(COSA)
        # a meno di 24 px da un tasto il browser dà il tocco al tasto (il dito è largo): lì si parla di T2
        punti = pg.evaluate("""() => { const T = 'button, a, input, textarea, [role=slider], [role=button], label, summary, .lz-rim, .lz-apre', rr = [...document.querySelectorAll(T)].map(e => e.getBoundingClientRect()).filter(r => r.width), out = [];
          for (let y = 6; y < innerHeight; y += 14) for (let x = 6; x < innerWidth; x += 34) if (!rr.some(r => x > r.left - 24 && x < r.right + 24 && y > r.top - 24 && y < r.bottom + 24)) out.push([x, y]); return out; }""")
        pg.touchscreen.tap(*punti[len(punti) // 2]); y = pg.evaluate(COSA)
        for q in punti[::max(1, len(punti) // 25)]: pg.touchscreen.tap(*q)
        x = pg.evaluate(COSA); x[4] = y[4] = p[4]; ok(len(punti) > 25 and p[5] and x == y == p[:5] + [False] and not pg.perr, 'T3 %d×%d: %d punti dello sfondo, la figura si chiude e niente parte (%s → %s)' % (w, hh, len(punti), p, x)); ctx.close()
    ctx, pg = apri(IT, 414, 800, sistema=True); pg.evaluate("() => { __lento = 3000; const s = speechSynthesis, v = s.speak; s.speak = u => { v(u); window.__u = u; }; }"); aspetta(pg, APERTA, 30000); aspetta(pg, "() => speechSynthesis.speaking"); n = pg.evaluate("() => __dice.length")
    pg.evaluate("() => { __u.onend = __u.onerror = null; speechSynthesis.cancel(); }")   # WebKit svuota la coda senza dire niente
    chiusa = attesa(aspetta, pg, CHIUSA, 5000)
    pg.wait_for_function("t => performance.now() > t", arg=pg.evaluate("() => performance.now() + 1500")); x = pg.evaluate("() => [document.querySelector('.lz-voce-n').textContent, document.querySelector('[data-az=pausa]').textContent, document.querySelectorAll('.lz-apre, .lz-velo, .lz-rim[aria-label*=chiudi]').length, __dice.length]"); ok(chiusa and x == ['Paragrafo 2 di 3', 'Riprendi', 0, n] and not pg.perr, 'T4 schermo bloccato a figura aperta: %s, frasi %d %s' % (x, n, pg.perr[:1])); ctx.close()
    # T5: un fotogramma dopo l'apertura la pagina si sposta da sé di 120 px
    DOPPIO = "dito => { const v = FiguraVoce.apri, sc = () => [...document.querySelectorAll('dialog, dialog *')].find(e => e.scrollHeight > e.clientHeight + 1 && /auto|scroll/.test(getComputedStyle(e).overflowY)); FiguraVoce.apri = (...x) => { const e = sc(), a = e.scrollTop; v(...x); const b = e.scrollTop; window.__salto = [a, b]; if (dito) document.dispatchEvent(new Event('touchmove', { bubbles: true })); requestAnimationFrame(() => { e.scrollTop += 120; __salto.push(e.scrollTop); }); }; window.__su = () => sc().scrollTop; }"
    for L, w, hh in ((IT, 414, 720), (EN, 360, 640)):
        for dito in (False, True):
            ctx, pg = apri(L, w, hh); pg.evaluate(DOPPIO, dito); avanti_fino(pg, 'p1.1'); aspetta(pg, "() => window.__salto?.length === 3"); pg.wait_for_function("t => performance.now() > t", arg=pg.evaluate("() => performance.now() + 700"))
            x = pg.evaluate("() => [...__salto, __su(), document.querySelectorAll('.lz-apre').length]"); giusto = x[4] == 0 if dito else abs(x[3] - x[1]) < 2 and x[4] == 1
            ok(x[0] == x[1] and x[2] - x[1] > 24 and giusto and not pg.perr, 'T5 %d×%d, la pagina si sposta da sé%s: da %d a %d, poi %d → resta a %d, figure %d %s' % (w, hh, ' col dito che scorre' if dito else '', *x, pg.perr[:1])); ctx.close()
    # T6 (guasti N49.d): la pagina si sposta di pochi pixel (dito appoggiato, rimbalzo): la figura resta; oltre 24 px si toglie. Passati i 300 ms in cui si corregge Safari
    for L, w, hh in ((IT, 414, 720), (EN, 360, 640)):
        ctx, pg = aperta(L, w, hh); aspetta(pg, FERME); pg.wait_for_function("t => performance.now() > t", arg=pg.evaluate("() => performance.now() + 400"))
        x = pg.evaluate("""async () => { const sc = [...document.querySelectorAll('dialog, dialog *')].find(e => e.scrollHeight > e.clientHeight + 1 && /auto|scroll/.test(getComputedStyle(e).overflowY)), a = sc.scrollTop, out = [], v = a > 50 ? -1 : 1;
          const sposta = d => new Promise(ok => { sc.addEventListener('scroll', () => requestAnimationFrame(() => { out.push([Math.abs(Math.round(sc.scrollTop - a)), document.querySelectorAll('.lz-apre').length]); ok(); }), { once: true }); sc.scrollTop = a + v * d; });
          await sposta(12); await sposta(24); await sposta(40); return out; }""")
        ok(x == [[12, 1], [24, 1], [40, 0]] and not pg.perr, 'T6 %d×%d: spostata di 12 e di 24 px resta, di 40 si toglie (%s) %s' % (w, hh, x, pg.perr[:1])); ctx.close()
    # T7 (guasti N49.d): la frase comincia col nome della figura, senza articolo: la voce la apre lo stesso, lì
    for L, da, a in ((IT, 'La Figura 2.1 mostra', 'Figura 2.1 mostra'), (EN, 'La Figure 2.1 scende', 'Figure 2.1 scende')):
        assert da in L['tx']; ctx, pg = apri(dict(L, tx=L['tx'].replace(da, a)), 414, 800); r = {x['id']: x.get('gapBeforeMs') for x in pg.evaluate("() => __s.letture[0].r")}; si = r.get('p1.1') == 900
        if si: avanti_fino(pg, 'p1.1'); si = attesa(aspetta, pg, APERTA, 5000)
        ok(si and not pg.perr, 'T7 %s: «%s…» a inizio frase apre la sua figura (%s)' % (L['nome'], a, r)); ctx.close()
    # T8 (guasti N49.d): la barra del browser che va e viene cambia solo l'altezza: la figura resta; col telefono girato cambia la larghezza: si toglie
    for L, w, hh in ((IT, 414, 720), (EN, 820, 1180)):
        ctx, pg = aperta(L, w, hh); aspetta(pg, FERME); pg.evaluate("() => { window.__giri = 0; addEventListener('resize', () => requestAnimationFrame(() => { __giri++; })); }"); n = []
        for ww, hhh in ((w, hh + 60), (w, hh), (hh, w)):
            k = pg.evaluate("() => __giri"); pg.set_viewport_size({'width': ww, 'height': hhh}); aspetta(pg, "() => __giri > %d && innerWidth === %d" % (k, ww)); n.append(pg.evaluate("() => document.querySelectorAll('.lz-apre').length"))
        ok(n == [1, 1, 0] and not pg.perr, 'T8 %d×%d: altezza +60 e −60 resta, girato si toglie (%s) %s' % (w, hh, n, pg.perr[:1])); ctx.close()
    # T9 (guasti N49.d): PDF illeggibile sul dispositivo, quindi nessun ritaglio: la voce legge fino in fondo senza spezzare il paragrafo e senza un riquadro vuoto; il nome resta un tasto
    buono = ns['pdf']; ns['pdf'] = lambda pag: list(b'%PDF-1.4 rovinato')
    for L, w, hh in ((IT, 414, 800), (EN, 1180, 740)):
        ctx, pg = apri(L, w, hh); r = [x['id'] for x in pg.evaluate("() => __s.letture[0].r")]; visti = 0
        if r != ['t', 'p0', 'p1', 'p2']: ok(False, 'T9 %d×%d: senza ritaglio il paragrafo non si spezza (%s)' % (w, hh, r)); ctx.close(); continue
        for _ in r[1:]: pg.evaluate("() => __passo()"); aspetta(pg, FERME); visti += pg.evaluate("() => document.querySelectorAll('.lz-apre, .lz-velo').length")
        x = pg.evaluate("() => [document.querySelectorAll('.lz-testo .lz-rim').length, [...document.querySelectorAll('.lz-testo .lz-rim')].filter(r => r.fig.i).length]")
        ok(r == ['t', 'p0', 'p1', 'p2'] and not visti and x[0] > 0 and x[1] == 0 and not pg.perr, 'T9 %d×%d: senza ritaglio nessun riquadro vuoto (righe %s, riquadri %d, nomi %s) %s' % (w, hh, r, visti, x, pg.perr[:1])); ctx.close()
    ns['pdf'] = buono
    # T10 (guasti N49.d): testo lungo. In orizzontale scorre la colonna del testo, se no tutta la lezione: la frase si legge sotto la figura e il testo resta dov'era
    INK = "() => { const i = document.querySelector('.lz-apre img'), c = document.createElement('canvas'); c.width = i.naturalWidth; c.height = i.naturalHeight; c.getContext('2d').drawImage(i, 0, 0); return c.toDataURL('image/png').split(',')[1]; }"
    def bordi(dati, orlo=0):   # il disegno senza il bianco intorno: larghezza / altezza. `orlo`: pixel da buttare sui lati, dove la foto prende il bordo del riquadro dietro
        im = Image.open(io.BytesIO(dati)); im = im.crop((orlo, orlo, im.width - orlo, im.height - orlo))
        q = im.convert('L').point(lambda v: 255 if v < 140 else 0).getbbox(); return (q[2] - q[0]) / (q[3] - q[1])
    for L, w, hh in ((IT, 414, 800), (IT, 1180, 740), (EN, 1024, 768)):
        lungo = 'Una frase di ogni giorno, che allunga il testo della lezione e non nomina niente. ' * 6; ctx, pg = apri(dict(L, tx='\n\n'.join([lungo + '[p. 42].'] * 3 + [L['tx']] + [lungo + '[p. 42].'] * 2)), w, hh)
        id = next(x['id'] for x in pg.evaluate("() => __s.letture[0].r") if x['id'].endswith('.1')); pg.evaluate("() => { const v = FiguraVoce.apri, su = () => [...document.querySelectorAll('dialog, dialog *')].map(e => e.scrollTop).filter(Boolean).join(); FiguraVoce.apri = (...x) => { const a = su(), r = v(...x); window.__fermo = a === su(); return r; }; }"); avanti_fino(pg, id)
        if not attesa(aspetta, pg, APERTA, 5000): ok(False, 'T10 %d×%d, testo lungo: la figura si apre' % (w, hh)); ctx.close(); continue
        aspetta(pg, FERME)
        x = pg.evaluate("""() => { const f = [...CSS.highlights.get('lz-detto')][0].getBoundingClientRect(), e = document.querySelector('.lz-apre').getBoundingClientRect(), z = document.querySelector('.lz > .lz-testo'), sua = getComputedStyle(z).overflowY === 'auto', c = (sua ? z : document.querySelector('.lz').parentElement).getBoundingClientRect();
          return { sua, scorsa: z.scrollTop > 100, fermo: __fermo, frase: document.querySelector('.lz-dice > p').textContent.slice(0, 13), sotto: Math.round(document.querySelector('.lz-dice > p').getBoundingClientRect().top - document.querySelector('.lz-apre img').getBoundingClientRect().bottom), figura: Math.round(e.height), dentro: e.bottom <= innerHeight }; }""")
        ok(x['sua'] == (w > hh) and x['fermo'] and x['frase'].startswith('La Figur') and 0 <= x['sotto'] <= 16 and x['figura'] >= 200 and x['dentro'] and not pg.perr, 'T10 %d×%d, testo lungo: il testo non si sposta, sotto la figura c’è la frase (%s) %s' % (w, hh, x, pg.perr[:1]))
        # T11: ciò che si vede nel riquadro ha le proporzioni del disegno vero
        vero = bordi(base64.b64decode(pg.evaluate(INK))); visto = bordi(pg.locator('.lz-apre img').screenshot(), 2); ok(abs(visto / vero - 1) < .04, 'T11 %d×%d: il disegno nel riquadro è intero (largo/alto %.2f, vero %.2f)' % (w, hh, visto, vero)); ctx.close()
    # T12: un'immagine 300×2400 aperta grande dal nome
    for L, w, hh in ((IT, 360, 640), (EN, 1180, 740)):
        ctx, pg = apri(L, w, hh); x = pg.evaluate("""async () => { const c = document.createElement('canvas'); c.width = 300; c.height = 2400; c.getContext('2d').fillRect(20, 20, 260, 2360); FigureLibro.zoom(document.querySelector('.lz-rim'), c.toDataURL('image/png'), { dida: 'Figura 2.1 ' + 'Una didascalia lunga. '.repeat(4), s: '42', apri: () => 0 });
          const z = document.querySelector('.fig-zoom'), i = z.querySelector('.fig-zoom-tela img'); await i.decode(); z.getAnimations({ subtree: true }).forEach(a => a.finish()); await new Promise(requestAnimationFrame); const r = i.getBoundingClientRect(), d = z.querySelector('.fig-zoom-dida').getBoundingClientRect(), a = z.querySelector('.fig-zoom-area').getBoundingClientRect();
          return { su: Math.round(r.top - a.top), giu: Math.round(d.top - r.bottom), forma: +(r.height / r.width).toFixed(1), alta: Math.round(r.height) }; }""")
        ok(x['su'] >= 0 and x['giu'] >= 0 and x['alta'] > 200 and not pg.perr, 'T12 %d×%d: figura alta tutta sullo schermo, sopra la didascalia (%s) %s' % (w, hh, x, pg.perr[:1])); ctx.close()
    # T13: una lezione salvata con pagine che non ci sono (libro cambiato, dati di prima): si guardano tutte le pagine della lezione
    for L in (IT, EN):
        ctx, pg = apri(L, 414, 800); pg.evaluate("""async () => { const l = structuredClone(Stato.tutti('lezione')[0]); l.updatedAt = Date.now() + 60000; l.schermate.forEach(s => { s.pagine = [99]; }); await Stato.salva(l); await Stato.scritto(); localStorage.setItem('imc-ascolta', '0'); }"""); pg.reload(); pg.wait_for_selector('.tabbar')
        pg.evaluate("async () => { await caricaFontiStudio(); await caricaChunk('lezione.js', () => typeof Lezione !== 'undefined'); const l = Stato.tutti('lezione')[0]; Lezione.apri(l.fileId, l.pagine, { id: l.id }); }"); si = attesa(aspetta, pg, "() => !!document.querySelector('.lz-testo .lz-rim')?.fig?.i", 10000)
        ok(si and pg.evaluate("() => Stato.tutti('lezione')[0].schermate[0].pagine.join()") == '99' and not pg.perr, 'T13 %s: concetto senza pagine valide, la figura c’è lo stesso %s' % (L['nome'], pg.perr[:1])); ctx.close()
    # T14: cambia il testo sotto la figura aperta
    NIENTE = "() => [document.querySelectorAll('.lz-apre, .lz-velo, .lz-accesa').length, __s.letture.length]"
    for L, w, hh in ((IT, 414, 800), (EN, 1180, 742)):
        for chi in ('Wind', 'studente'):
            for come, tasto in (('Avanti', "[...document.querySelectorAll('.lz-nav button')].find(b => b.textContent === 'Avanti')"), ('Dettagliato', "[...document.querySelectorAll('.lz-livelli button')].find(b => b.textContent.includes('Dettagliato'))")):
                ctx, pg = apri(L, w, hh, due=True); avanti_fino(pg, 'p1.1'); si = attesa(aspetta, pg, APERTA, 5000)
                if chi == 'studente': aspetta(pg, FERME); pg.locator('.lz-tasti button').first.click(); si = si and attesa(aspetta, pg, CHIUSA, 5000); pg.locator('.lz-testo .lz-rim').first.click(); si = si and attesa(aspetta, pg, APERTA, 5000)
                prima = pg.evaluate("() => __s.letture.length"); pg.evaluate("() => { %s.click(); }" % tasto); resta, _ = pg.evaluate(NIENTE)
                nuova = attesa(aspetta, pg, "() => __s.letture.length > %d && __tts.active()" % prima, 15000); dopo, n = pg.evaluate(NIENTE); torna = False
                if nuova and come == 'Dettagliato': avanti_fino(pg, 'p1.1'); torna = attesa(aspetta, pg, APERTA, 5000) and pg.locator('.lz-apre').count() == 1
                ok(si and resta == dopo == 0 and nuova and n == prima + 1 and (torna or come == 'Avanti') and not pg.perr, 'T14 %d×%d, aperta da %s, «%s»: non resta niente (%d, %d), una lettura nuova (%d → %d)%s %s' % (w, hh, chi, come, resta, dopo, prima, n, ', la figura torna: %s' % torna if come == 'Dettagliato' else '', pg.perr[:1])); ctx.close()
    b.close()
print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); raise SystemExit(1 if err else 0)
