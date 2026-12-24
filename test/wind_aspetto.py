"""Aspetto di Wind scelto dallo studente (23/12/2026, wind-aspetto.js). Chromium su dist/, nessun servizio esterno.
- A chi non sceglie nulla: Wind è quello di sempre (stesso disegno, stessa immagine) e il file dell'aspetto non si scarica;
- B «Il tuo Wind» a 360, 390 e 1180 px: sette righe, niente scorrimento laterale, testi interi, bersagli ≥ 44 px, anteprima sempre in vista;
- C si salva solo ciò che è diverso dallo standard; Wind già in pagina cambia subito, con lo stesso elemento; dopo una ricarica resta;
- D ogni stile con ogni voce si disegna, e nessun disegno sborda dall'immagine di Wind (testa e lati);
- E valori sconosciuti o rovinati = standard, senza errori; un colore libero troppo scuro si schiarisce;
- F «Torna allo standard» toglie il campo e rimette il disegno di prima;
- H dal primo fotogramma del tasto mai lo standard al posto del tuo, anche a rete lenta o senza vento.js; file mancante o fermo: torna lo standard; con lo standard nessuna attesa;
- I il saluto della chat ha lo stesso aspetto;
- G percorso vero: «wind» e «vista iniziale» in Cerca portano ad Aspetto; la riga «Il tuo Wind» apre il foglio e poi dice «Personale»; la vista iniziale si cambia da «Barra e vista iniziale»."""
import time
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete
srv, base = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
CARICA = "() => caricaChunk('wind-aspetto.js', () => typeof WindAspetto !== 'undefined').then(() => 1)"
VISORE = """() => { const d = document.createElement('dialog'); d.className = 'visore con-wind'; document.body.append(d); d.showModal(); }"""
WIND = "() => document.querySelector('.masc-tasto .masc').innerHTML"
VESTITO = "() => document.querySelector('.masc-tasto .m-anello')?.src.startsWith('data:image/svg+xml')"
CAMPO = "() => imp().aspettoWind ? JSON.stringify(imp().aspettoWind) : null"

def apri(b, w=360, h=780, chiesti=None, **k):
    ctx = b.new_context(viewport={'width': w, 'height': h}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', **k); chiudi_rete(ctx); ctx.add_init_script("try { localStorage.setItem('imc-mascotte', '1'); } catch (e) {}")
    pg = ctx.new_page(); pg.errori = []; pg.on('pageerror', lambda e: pg.errori.append(str(e))); pg.set_default_timeout(10000)
    if chiesti is not None: pg.on('request', lambda r: chiesti.append(r.url.split('/')[-1]))
    pronta(pg); return ctx, pg
def pronta(pg):
    pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar'); pg.wait_for_function("() => typeof Mascotte !== 'undefined'")
    pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
def scegli(pg, riga, voce):
    d = pg.locator('details.personalizza', has=pg.locator('summary > span:first-child', has_text=riga))
    if d.get_attribute('open') is None: d.locator('summary').click()
    d.locator('.acc-scelta', has_text=voce).first.click()

with sync_playwright() as pw:
    b = pw.chromium.launch(); chiesti = []
    ctx, pg = apri(b, chiesti=chiesti); pg.evaluate(VISORE); pg.wait_for_selector('.masc-tasto .masc'); prima = pg.evaluate(WIND)
    ok(any(x.startswith('mascotte') for x in chiesti) and not any(x.startswith('wind-aspetto') for x in chiesti), 'A standard: il file dell’aspetto non si scarica')
    ok('wind-anello.png' in prima and 'class="wa"' not in prima, 'A standard: disegno di sempre')

    # C, sullo stesso Wind già in pagina
    pg.evaluate("() => { window.__img = document.querySelector('.masc-tasto .m-anello'); }"); pg.evaluate(CARICA); pg.evaluate("() => WindAspetto.apri()")
    scegli(pg, 'Stile', 'Pixel'); scegli(pg, 'In testa', 'Laurea'); scegli(pg, 'Sul viso', 'Occhiali tondi'); scegli(pg, 'Sul viso', 'Baffi')
    ok(pg.evaluate(CAMPO) == '{"stile":"Pixel","testa":"Laurea","viso":["Occhiali tondi","Baffi"]}', 'C salvate solo le differenze (%s)' % pg.evaluate(CAMPO))
    pg.wait_for_function(VESTITO); ok(pg.evaluate("() => __img === document.querySelector('.masc-tasto .m-anello')"), 'C Wind cambia subito, l’immagine è lo stesso elemento')
    scegli(pg, 'In testa', 'Stella'); ok('testa' not in pg.evaluate(CAMPO), 'C tornare a una voce standard la toglie dai dati')
    for f in ('ascolto', 'pensa', 'felice', 'confusa', 'errore', 'legge'):
        n = pg.evaluate("f => { const m = document.querySelector('.masc-tasto .masc'); m.dataset.s = f; const v = [...m.querySelectorAll('.m-o [data-v]')].filter(e => getComputedStyle(e).display !== 'none').length; m.dataset.s = 'neutra'; return v; }", f)
        ok(n == 1, 'C Pixel, faccia «%s»: una sola in vista (%d)' % (f, n))
    # L (D, 23/12): l'aspetto scelto su un altro dispositivo veste il Wind già aperto; e il ritorno allo standard anche
    DA = "r => { const i = { ...structuredClone(imp()), updatedAt: Date.now() + 60000 }; if (r) i.aspettoWind = r; else delete i.aspettoWind; Stato.unisci([i]); }"
    ctx2, p2 = apri(b); p2.evaluate(VISORE); p2.wait_for_selector('.masc-tasto .masc'); std = p2.evaluate(WIND)
    for x, m in (({'stile': 'Pixel', 'testa': 'Laurea'}, 'L aspetto da un altro dispositivo: il Wind aperto si veste'), ({'anello': '#3b5fc0'}, 'L un secondo aspetto sostituisce il primo'), (None, 'L tornato standard altrove: standard anche qui')):
        era = p2.evaluate(WIND); p2.evaluate(DA, x)
        try: p2.wait_for_function("([p, v]) => { const m = document.querySelector('.masc-tasto .masc'); return m.innerHTML !== p && m.style.opacity === '' && (%s)() === v; }" % VESTITO, arg=[era, bool(x)], timeout=5000); si = True
        except Exception as e: si = False; print('      ', str(e)[:80])
        ok(si, m)
    ok(p2.evaluate(WIND) == std and not p2.errori, 'L lo standard è identico a prima, nessun errore %s' % p2.errori[:2]); ctx2.close()
    # F
    pg.get_by_role('button', name='Torna allo standard').click()
    ok(pg.evaluate(CAMPO) is None and pg.evaluate("() => !('aspettoWind' in imp())"), 'F torna allo standard: il campo sparisce')
    ok(pg.evaluate(WIND) == prima, 'F e il disegno è quello di prima, uguale carattere per carattere')
    scegli(pg, 'Al collo', 'Sciarpa'); pg.wait_for_function(VESTITO)
    # ricarica: la scelta resta e il file si scarica da solo
    pg.evaluate("() => Stato.salva(imp())"); chiesti.clear(); pronta(pg); pg.evaluate(VISORE); pg.wait_for_selector('.masc-tasto .masc'); pg.wait_for_function(VESTITO)
    ok(pg.evaluate(CAMPO) == '{"collo":"Sciarpa"}', 'C dopo la ricarica Wind ha ancora la sciarpa (%s)' % pg.evaluate(CAMPO))
    ok(any(x.startswith('wind-aspetto') for x in chiesti), 'C e il file si è scaricato da solo %s' % [x for x in chiesti if 'wind' in x or 'vento' in x])
    ok(not pg.errori, 'C 0 errori di pagina %s' % pg.errori[:2]); ctx.close()

    # B
    for w, h, scala in ((360, 780, 1), (360, 780, 1.25), (390, 844, 1), (1180, 820, 1)):   # 1,25: il testo più grande dell'app (D, 23/12: «Torna allo standard» era tagliato)
        ctx, pg = apri(b, w, h, color_scheme='dark' if w == 390 else 'light'); pg.evaluate("x => { const i = imp(); i.scala = x; Stato.salva(i, true); document.documentElement.style.setProperty('--scala', x); }", scala)
        pg.evaluate(CARICA); pg.evaluate("() => WindAspetto.apri()"); n = '%dx%d testo %s' % (w, h, scala)
        righe = pg.locator('.foglio details.personalizza'); ok(righe.count() == 7, 'B %s: sette righe (%d)' % (n, righe.count())); male = pg.evaluate("() => [...document.querySelectorAll('.wind-palco button')].filter(e => e.scrollWidth > e.clientWidth || e.getBoundingClientRect().height < 43.5).map(e => 'taglia ' + e.textContent + ' ' + e.clientWidth + '/' + e.scrollWidth)")
        for i in range(7):
            righe.nth(i).locator('summary').click(); pg.wait_for_function("i => document.querySelectorAll('.foglio details.personalizza')[i].open", arg=i)
            male += pg.evaluate("""i => { const d = document.querySelectorAll('.foglio details.personalizza')[i], c = d.closest('.foglio'), x = [];
              for (const e of d.querySelectorAll('button, input, summary')) { const r = e.getBoundingClientRect(); if (r.height < 43.5 || r.width < 43.5) x.push(e.textContent + e.ariaLabel + ' ' + Math.round(r.width) + 'x' + Math.round(r.height)); if (e.scrollWidth > e.clientWidth + 1) x.push('taglia ' + e.textContent); }
              for (const e of [c, ...c.querySelectorAll('*')]) if (/auto|scroll/.test(getComputedStyle(e).overflowX) && e.scrollWidth > e.clientWidth + 1) x.push('scorre ' + e.className); return x; }""", i)
        ok(not male, 'B %s: testi interi, bersagli ≥ 44 px, niente scorrimento laterale %s' % (n, male[:4]))
        righe.nth(6).locator('.acc-scelta').last.scroll_into_view_if_needed()
        ok(pg.evaluate("() => { const p = document.querySelector('.wind-palco').getBoundingClientRect(), f = document.querySelector('.foglio').getBoundingClientRect(); return p.top >= f.top && p.bottom <= f.bottom; }"), 'B %s: in fondo l’anteprima è ancora in vista' % n)
        ok(not pg.errori, 'B %s: 0 errori %s' % (n, pg.errori[:2])); ctx.close()

    # H: nessun fotogramma con lo standard, dal primo in cui il tasto esiste; rete lenta, file mancante, file che non arriva mai
    SCIARPA = "() => { imp().aspettoWind = { collo: 'Sciarpa' }; return Stato.salva(imp()); }"
    CONTA = """(v) => { eval('(' + v + ')()'); return new Promise(si => { let std = 0, vuoti = 0; const t = performance.now(), f = () => { const i = document.querySelector('.masc-tasto .m-anello');
      if (i) { const si_vede = getComputedStyle(i.closest('.masc')).opacity !== '0', mio = i.src.startsWith('data:'), r = i.closest('button').getBoundingClientRect(); if (r.width < 44 || r.height < 44) return si(['tasto stretto', r.width]);
        if (si_vede && mio) return si([std, Math.round(performance.now() - t)]); if (si_vede) std++; } performance.now() - t > 9000 ? si([std, 'mai']) : requestAnimationFrame(f); }; f(); }); }"""
    def lento(r): time.sleep(1.5); r.continue_()
    ctx, pg = apri(b); pg.evaluate(SCIARPA); F = '**/wind-aspetto.js*'
    for nome, file, come in (('rete normale', None, None), ('vento.js mancante', '**/vento.js*', lambda r: r.abort()), ('rete lenta, 1,5 s', F, lento)):
        if file: pg.route(file, come)
        pronta(pg); n = pg.evaluate(CONTA, VISORE); ok(n[0] == 0 and n[1] != 'mai' and (file != F or n[1] >= 1400), 'H %s: 0 fotogrammi con lo standard, poi il tuo Wind [standard, ms]: %s' % (nome, n))
        pg.unroute_all()
    appese = []; SI_VEDE = "() => { const m = document.querySelector('.masc-tasto .masc'); return m && getComputedStyle(m).opacity === '1'; }"
    for nome, come, limite in (('file mancante', lambda r: r.abort(), 1500), ('file che non arriva mai', lambda r: appese.append(r), 5000)):
        pg.route(F, come); pronta(pg); pg.evaluate(VISORE); pg.wait_for_selector('.masc-tasto .masc', state='attached')
        try: pg.wait_for_function(SI_VEDE, timeout=limite); visto = True
        except Exception: visto = False
        ok(visto and 'wind-anello.png' in pg.evaluate(WIND), 'H %s: entro %d ms torna il Wind di sempre' % (nome, limite))
        for r in appese: r.abort()
        pg.unroute_all()
    ctx.close(); ctx, pg = apri(b)
    pg.evaluate(VISORE); ok(pg.evaluate("() => new Promise(si => { const f = () => { const m = document.querySelector('.masc-tasto .masc'); m ? si(m.style.opacity) : requestAnimationFrame(f); }; f(); })") == '', 'H standard: nessuna attesa')
    # I: anche il saluto della chat è il tuo Wind
    pg.evaluate(SCIARPA); pg.evaluate("() => { document.querySelector('dialog.visore').remove(); Mascotte.apri(); }")
    try: pg.wait_for_function("() => document.querySelector('.masc-saluto .m-anello')?.src.startsWith('data:') && getComputedStyle(document.querySelector('.masc-saluto .masc')).opacity === '1'"); vestito = True
    except Exception: vestito = False
    ok(vestito, 'I il saluto nella chat ha la sciarpa'); ok(not pg.errori, 'I 0 errori %s' % pg.errori[:2]); ctx.close()

    # G
    ctx, pg = apri(b)
    for parola in ('wind', 'vista iniziale'):
        pg.evaluate("q => { UI.q = q; vai('cerca'); }", parola); v = pg.locator('.voce-lista', has_text='Altro › Aspetto')
        try: v.first.wait_for(timeout=5000); trovata = True
        except Exception: trovata = False
        ok(trovata, 'G Cerca «%s» porta ad Aspetto' % parola)
    v.first.click(); r = pg.get_by_role('button', name='Il tuo Wind: Standard'); r.click()
    pg.wait_for_selector('.wind-palco'); scegli(pg, 'In testa', 'Corona'); pg.keyboard.press('Escape'); pg.wait_for_selector('.foglio-sfondo', state='detached')
    ok(pg.get_by_role('button', name='Il tuo Wind: Personale').count() == 1, 'G scelta la corona, la riga dice «Personale»')
    r = pg.get_by_role('button', name='Il tuo Wind: Personale'); r.click(); pg.locator('summary', has_text='Espressione').click(); i = pg.get_by_label('Occhi che leggono, in lezione'); prima_i = i.is_checked(); i.click(); pg.keyboard.press('Escape'); pg.wait_for_selector('.foglio-sfondo', state='detached')
    ok(prima_i and pg.evaluate("() => localStorage.getItem('imc-wind-occhi') + ' ' + JSON.stringify(imp().aspettoWind)") == '0 {"testa":"Corona"}', 'G «Occhi che leggono» si spegne su questo dispositivo, senza toccare i dati sincronizzati')
    pg.get_by_role('button', name='Barra e vista iniziale: ').click(); pg.locator('.foglio .riga', has_text='Vista iniziale').locator('select').select_option('mese')
    ok(pg.evaluate("() => imp().vistaIniziale + ' ' + imp().aspettoWind.testa") == 'mese Corona', 'G la vista iniziale si cambia dal foglio della barra e non tocca Wind')
    ok(not pg.errori, 'G 0 errori %s' % pg.errori[:2]); ctx.close()

    # D, E
    ctx, pg = apri(b, 400, 400); pg.evaluate(CARICA)
    fuori = pg.evaluate("""async () => { const x = [], W = WindAspetto, box = document.createElement('div'); box.style.cssText = 'position:fixed;left:200px;top:200px;width:104px'; document.body.append(box); let n = 0;
      for (const stile of W.STILI) for (const k of ['testa', 'lati']) for (const v of Object.keys(W.VOCI[k])) { n++; box.innerHTML = W.disegno({ stile, [k]: v }); const s = box.firstChild, V = s.getBoundingClientRect();
        for (const e of s.querySelectorAll('path')) { const r = e.getBoundingClientRect(); if (r.width && (r.left < V.left - .6 || r.right > V.right + .6 || r.top < V.top - .6)) { x.push(stile + ' ' + v); break; } } }
      box.remove(); return [n, x]; }""")
    ok(fuori[0] == 57 and not fuori[1], 'D testa e lati, tre stili: %d disegni dentro l’immagine %s' % (fuori[0], fuori[1][:6]))
    rotti = pg.evaluate("() => ['ciao', 7, null, [], { stile: 'Linea', testa: 'Elmo', viso: 'x', anello: 'red' }, { viso: [1, 'Boh'], collo: {} }, { stile: 'constructor', faccia: '__proto__' }].map(x => JSON.stringify(WindAspetto.pieno(x)) === JSON.stringify(WindAspetto.pieno({})))")
    ok(all(rotti), 'E valori rovinati o sconosciuti = standard (%s)' % rotti)
    ok(pg.evaluate("() => WindAspetto.pieno({ anello: '#000000' }).anello") != '#000000', 'E un nero diventa leggibile nel tema scuro (%s)' % pg.evaluate("() => WindAspetto.pieno({ anello: '#000000' }).anello"))
    ok(not pg.errori, 'E 0 errori %s' % pg.errori[:2]); ctx.close(); b.close()
print('TUTTO OK' if not err else '%d FALLITI' % len(err)); raise SystemExit(1 if err else 0)
