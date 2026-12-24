"""P3 «Biblioteca a cartelle» (23/12/2026, gesto provato dall'utente sull'iPad): tieni premuto e trascina, con tocchi veri (CDP), a 360, 390, 402, 412, 430, 1024×768 e testo 1,25.
A premuto e lasciato senza muoversi = il menu; tocco breve = apre; B trascinato su una cartella, «Annulla»; C fermo sopra si apre: il rilascio subito dopo vale per lei, si scende in una
sottocartella e si risale dal percorso; D una cartella dentro una sua sottocartella: rifiutata; E muoversi prima di 450 ms scorre la pagina e non solleva; F un ridisegno a metà (sync) non
interrompe; G tocco annullato dal sistema ed Esc: tutto com'era; H tastiera: stesso menu, «Sposta in…»; I (D) dove non si vedono
cartelle (Recenti, ricerca, filtro) un tremolio del dito non sposta niente; L lasciato sulla barra in basso o sulla ricerca, anche dopo aver aperto una cartella: rinuncia. Dati inventati."""
import os, subprocess, sys
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url
QUI = os.path.dirname(os.path.abspath(__file__)); srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(QUI, '..', 'dist')); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
LARGHEZZE = [tuple(float(y) if '.' in y else int(y) for y in x.split('x')) for x in os.environ.get('LARGHEZZE', '').split()]   # es. 360x780x1.25: solo quelle
DATI = """async z => { imp().scala = z; applicaTema(); const l = (id, nome, m) => Stato.salva({ id, type: 'libro', updatedAt: 0, nome, materia: m, pdf: [{ id: 'drv-' + id, nome: nome + '.pdf', pagine: 90 }], fonte: 'auto', mappa: null });
  await l('l1', 'Cell biology', 'Biologia'); await l('l2', 'Storia romana', 'Storia'); await l('l3', 'Sciolto', 'Fisica'); await caricaBibliotecaUI();
  const p = await Cartelle.crea('Prof', Cartelle.di('l1')); await Cartelle.crea('Slide', p); await Cartelle.sposta(['l3'], ''); for (let i = 0; i < 12; i++) { await l('x' + i, 'Libro ' + (10 + i), 'Fisica'); await Cartelle.sposta(['x' + i], ''); }
  vai('biblioteca'); await caricaChunk('trascina.js', () => typeof Trascina !== 'undefined'); document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove()); }"""
class Dito:
    """Un dito vero: gli eventi passano dal browser, che decide se scorrere."""
    def __init__(s, pg): s.pg, s.c = pg, pg.context.new_cdp_session(pg)
    def manda(s, tipo, *p): s.c.send('Input.dispatchTouchEvent', {'type': tipo, 'touchPoints': [{'x': x, 'y': y} for x, y in p]})
    def giu(s, p): s.p = p; s.manda('touchStart', p)
    def solleva(s, p): s.giu(p); s.pg.locator('.bc-su').wait_for(state='attached', timeout=3000)
    def va(s, q, passi=6):
        x, y = s.p
        for i in range(1, passi + 1): s.manda('touchMove', (x + (q[0] - x) * i / passi, y + (q[1] - y) * i / passi))
        s.p = q
    def su(s): s.manda('touchEnd')
    def via(s): s.manda('touchCancel')
def centro(pg, sel, testo=None, dy=.5):
    l = pg.locator(sel, has_text=testo) if testo else pg.locator(sel); l.first.evaluate("e => { const r = e.getBoundingClientRect(); if (r.top < 90 || r.bottom > innerHeight - 110) e.scrollIntoView({ block: 'center' }); }"); b = l.first.bounding_box(); return (b['x'] + b['width'] / 2, b['y'] + b['height'] * dy)
def attende(pg, js):
    try: pg.wait_for_function(js, timeout=2000); return True
    except Exception: return False
SCORRE = "() => { let e = document.querySelector('.pagina.bib'); while (e.parentElement && !(e.scrollHeight > e.clientHeight + 1 && /auto|scroll/.test(getComputedStyle(e).overflowY))) e = e.parentElement; return e; }"
Y = "() => (%s)().scrollTop" % SCORRE
QUI_JS, DOVE = "() => BibliotecaPagina.stato.qui && Cartelle.nome(BibliotecaPagina.stato.qui)", "id => Cartelle.percorso(Cartelle.di(id)).map(c => c.nome).join('/')"
PULITO = "() => !Trascina.attivo && !document.querySelector('.bc-fant, .bc-angolo, .bc-via, .bc-su, .bc-sopra, .premendo')"
TUTTE = '360x780x1 360x780x1.25 390x844x1 402x874x1 412x915x1 430x932x1 1024x768x1'.split()
if not LARGHEZZE:   # ogni schermo in un processo suo, tre alla volta: uno dopo l'altro superavano i 120 s del pre-push
    from concurrent.futures import ThreadPoolExecutor
    prova = lambda l: subprocess.run([sys.executable, os.path.abspath(__file__)], env=dict(os.environ, LARGHEZZE=l), capture_output=True, text=True, encoding='utf-8')
    with ThreadPoolExecutor(3) as e: giri = list(e.map(prova, TUTTE))
    for l, r in zip(TUTTE, giri): print('== ' + l + '\n' + r.stdout.strip() + ('\n' + r.stderr.strip()[-1500:] if r.returncode else ''))
    rossi = [l for l, r in zip(TUTTE, giri) if r.returncode or 'TUTTO OK' not in r.stdout]; print('\n' + ('TUTTO OK' if not rossi else ' FAIL schermi: ' + ', '.join(rossi))); raise SystemExit(1 if rossi else 0)
with sync_playwright() as p:
    b = p.chromium.launch()
    for w, h, z in LARGHEZZE:
        n = '%d×%d%s' % (w, h, '' if z == 1 else ' testo 1,25'); c = b.new_context(viewport={'width': w, 'height': h}, locale='it-IT', service_workers='block', has_touch=True, is_mobile=True); c.route('https://**/*', lambda r: r.abort())
        pg = c.new_page(); pe = []; pg.on('pageerror', lambda e: pe.append(str(e))); pg.goto(ruolo_url(BASE + 'index.html', 'ospite')); pg.wait_for_selector('.tabbar'); pg.evaluate(DATI, z); pg.locator('.bc-cart').first.wait_for(); d = Dito(pg)
        def apre(nome): pg.evaluate("n => { const c = Cartelle.tutte().find(c => c.nome === n); BibliotecaPagina.stato.qui = c ? c.id : ''; BibliotecaPagina.stato.msg = null; Stato.notifica(); }", nome); pg.wait_for_function("n => (document.querySelector('.bib-centro')?.dataset.qui || '') === (Cartelle.tutte().find(c => c.nome === n)?.id || '')", arg=nome); pg.evaluate("() => { (%s)().scrollTop = 0; }" % SCORRE)
        ok(pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth"), n + ': niente scorre di lato')
        # A
        d.solleva(centro(pg, '.bc-cart', 'Storia')); d.su(); pg.locator('.lungo-menu').wait_for(); v = pg.locator('.lungo-t').all_inner_texts(); ok(v == ['Apri', 'Rinomina', 'Sposta in…', 'Elimina la cartella…'] and attende(pg, PULITO) and not pg.evaluate(QUI_JS), n + ': A premuto e lasciato: il menu, la cartella non si apre (%s)' % v)
        pg.keyboard.press('Escape'); pg.locator('.lungo-sfondo').wait_for(state='detached')
        # B
        d.solleva(centro(pg, '.bib-riga', 'Libro 10')); y0 = pg.evaluate(Y); t = centro(pg, '.bc-cart', 'Storia') if pg.evaluate(Y) == y0 else None
        d.va(t); su = pg.evaluate("() => [document.querySelector('.bc-sopra .bib-tit')?.textContent, document.querySelector('.bc-fant')?.textContent]"); d.su(); pg.locator('.bib-msg', has_text='«Libro 10» è in «Storia»').wait_for(timeout=4000)
        ok(su[0] == 'Storia' and su[1].endswith('Libro 10') and pg.evaluate(DOVE, 'x0') == 'Storia', n + ': B trascinato su «Storia» (%s)' % su); ok(not pg.evaluate("() => !!document.querySelector('.con-dettaglio')"), n + ': B lasciare non apre niente')
        pg.wait_for_function(PULITO); pg.wait_for_function('() => performance.now() - lungoAppena > 500')   # il clic che segue il rilascio non conta (08-lungo.ts)
        pg.get_by_role('button', name='Annulla').first.click(); pg.locator('.bib-msg', has_text='Rimesso').wait_for(); ok(pg.evaluate(DOVE, 'x0') == '', n + ': B «Annulla» lo rimette')
        # C
        apre(''); d.solleva(centro(pg, '.bib-riga', 'Libro 10')); d.va(centro(pg, '.bc-cart', 'Biologia')); pg.wait_for_function("() => (%s)() === 'Biologia'" % QUI_JS, timeout=4000); d.su(); pg.locator('.bib-msg').wait_for(); ok(pg.evaluate(DOVE, 'x0') == 'Biologia', n + ': C fermo sopra si apre; lasciato subito resta in lei, non nella sottocartella nata sotto il dito (%s)' % pg.evaluate(DOVE, 'x0'))
        apre('Biologia'); d.solleva(centro(pg, '.bib-riga', 'Libro 10')); d.va(centro(pg, '.bc-cart', 'Prof')); pg.wait_for_function("() => (%s)() === 'Prof'" % QUI_JS, timeout=4000); d.va((d.p[0] + 30, d.p[1] + 60)); d.va(centro(pg, '.bc-cart', 'Slide')); pg.wait_for_function("() => (%s)() === 'Slide'" % QUI_JS, timeout=4000)
        d.va((d.p[0], d.p[1] + 80)); d.va(centro(pg, '.bc-perc [data-dest=""]')); pg.wait_for_function("() => !(%s)()" % QUI_JS, timeout=4000); d.va(centro(pg, '.bc-cart', 'Storia')); d.su(); pg.locator('.bib-msg', has_text='«Storia»').wait_for(); ok(pg.evaluate(DOVE, 'x0') == 'Storia' and attende(pg, PULITO), n + ': C sceso di due livelli, risalito dal percorso e lasciato altrove, tutto senza alzare il dito')
        # D
        apre(''); d.solleva(centro(pg, '.bc-cart', 'Biologia')); pg.evaluate("() => { BibliotecaPagina.stato.qui = Cartelle.tutte().find(c => c.nome === 'Prof').id; Stato.notifica(); }"); pg.locator('.bc-cart', has_text='Slide').wait_for(); d.va(centro(pg, '.bc-cart', 'Slide')); no = pg.locator('.bc-no').count(); d.su(); ok(no == 1 and pg.evaluate("() => { const c = Cartelle.tutte().find(c => c.nome === 'Biologia'); return c.padre === ''; }") and attende(pg, PULITO), n + ': D una cartella dentro una sua sottocartella: segnata e rifiutata')
        # E
        apre(''); q = centro(pg, '.bib-riga', 'Libro 12'); y0 = pg.evaluate(Y); d.giu(q); d.va((q[0], q[1] - 160), 8); d.su(); pg.wait_for_function("y => (%s)().scrollTop > y + 40" % SCORRE, arg=y0, timeout=3000); ok(attende(pg, PULITO) and not pg.locator('.bc-fant, .lungo-menu').count(), n + ': E chi scorre scorre')
        # E bis: fermo sul bordo in basso, trascinando, la pagina scorre da sé; e poi torna su
        apre(''); d.solleva(centro(pg, '.bib-riga', 'Libro 11')); y0 = pg.evaluate(Y); d.va((w / 2, h - 40)); giu_ = attende(pg, "() => (%s)().scrollTop > %f + 60" % (SCORRE, y0)); d.va((w / 2, 40)); su_ = attende(pg, "() => (%s)().scrollTop < 2" % SCORRE); d.via(); ok(giu_ and su_ and attende(pg, PULITO), n + ': E bis ai bordi la pagina scorre in giù e in su (%s, %s)' % (giu_, su_))
        # F
        apre(''); d.solleva(centro(pg, '.bib-riga', 'Libro 11')); d.va((d.p[0] + 5, d.p[1] - 40)); pg.evaluate("async () => { await Stato.salva({ ...Stato.prendi('l2'), preferito: true }); Stato.notifica(); vai('biblioteca'); }"); d.va(centro(pg, '.bc-cart', 'Storia')); f = pg.locator('.bc-fant').count(); d.su(); pg.wait_for_function("() => Cartelle.nome(Cartelle.di('x1')) === 'Storia'", timeout=4000); ok(f == 1 and attende(pg, PULITO) and attende(pg, "() => /Storia/.test(BibliotecaPagina.stato.msg?.t || '')"), n + ': F ridisegnata a metà: il trascinamento continua, finisce e lo dice')   # il messaggio arriva a salvataggio confermato e sposta la lista: prima di G dev'esserci
        # G
        apre(''); d.solleva(centro(pg, '.bib-riga', 'Libro 13')); d.va(centro(pg, '.bc-cart', 'Storia')); d.via(); pg.wait_for_function(PULITO); ok(pg.evaluate(DOVE, 'x3') == '' and pg.locator('.bib-riga', has_text='Libro 13').count() == 1, n + ': G annullato dal sistema: tutto com’era')
        d.solleva(centro(pg, '.bib-riga', 'Libro 13')); d.va(centro(pg, '.bc-cart', 'Storia')); pg.keyboard.press('Escape'); d.su(); ok(attende(pg, PULITO) and pg.evaluate(DOVE, 'x3') == '', n + ': G Esc a metà: tutto com’era')
        # I
        apre(''); pg.evaluate("async () => { await Cartelle.sposta(['x4'], Cartelle.di('l1')); }"); era = pg.evaluate(DOVE, 'x4'); mosse = []
        for v, st in (('Recenti', {'vista': 'recenti'}), ('ricerca', {'cerca': 'Libro 14'}), ('Tutti i libri', {'vista': 'libri'}), ('filtro', {'vista': 'libri', 'filtro': 'drive'})):
            pg.evaluate("s => { Object.assign(BibliotecaPagina.stato, { vista: 'tutti', cerca: '', filtro: '', qui: '', msg: null }, s); vai('biblioteca'); }", st); pg.locator('.bib-riga', has_text='Libro 14').wait_for(); d.solleva(centro(pg, '.bib-riga', 'Libro 14')); d.va((d.p[0] + 12, d.p[1] + 2)); d.su(); attende(pg, PULITO)
            if pg.evaluate(DOVE, 'x4') != era: mosse.append(v); pg.evaluate("async () => { await Cartelle.sposta(['x4'], Cartelle.di('l1')); }")
        ok(era == 'Biologia' and not mosse, n + ': I in Recenti, ricerca, «Tutti i libri» e filtro un tremolio di 12 px non sposta il libro (spostato in: %s)' % mosse); pg.evaluate("() => { Object.assign(BibliotecaPagina.stato, { vista: 'tutti', cerca: '', filtro: '' }); vai('biblioteca'); }")
        # L
        fuori = []
        for dove, sel in (('barra delle sezioni', 'nav.tabbar button'), ('ricerca', '.bib-cerca')):
            apre(''); d.solleva(centro(pg, '.bib-riga', 'Libro 15')); d.va(centro(pg, '.bc-cart', 'Storia')); pg.wait_for_function("() => (%s)() === 'Storia'" % QUI_JS, timeout=4000); q = pg.locator(sel).nth(1 if 'nav' in sel else 0).bounding_box(); d.va((q['x'] + q['width'] / 2, q['y'] + q['height'] / 2)); d.su(); attende(pg, PULITO)
            if pg.evaluate(DOVE, 'x5'): fuori.append(dove); pg.evaluate("async () => { await Cartelle.sposta(['x5'], ''); }")
        ok(not fuori, n + ': L aperta passando e lasciato fuori: il libro resta dov’era (%s)' % fuori)
        # H
        apre(''); pg.locator('.bc-cart', has_text='Storia').focus(); pg.wait_for_function('() => performance.now() - lungoAppena > 700'); pg.keyboard.press('Shift+F10'); pg.locator('.lungo-menu').wait_for(); pg.wait_for_function('() => performance.now() - lungoAppena > 500'); pg.get_by_role('menuitem', name='Sposta in…').press('Enter'); pg.locator('.foglio .bc-riga', has_text='Biologia').click(); pg.locator('.bib-msg', has_text='«Storia» è in «Biologia»').wait_for(); ok(pg.evaluate("() => Cartelle.nome(Cartelle.tutte().find(c => c.nome === 'Storia').padre)") == 'Biologia', n + ': H da tastiera, «Sposta in…»')
        ok(not pe, n + ': nessun errore di pagina %s' % pe[:2]); c.close()
    b.close()
print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err))); raise SystemExit(1 if err else 0)
