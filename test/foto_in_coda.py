"""Foto e pagine degli appunti: nessuna resta fuori da Drive in silenzio (25/12/2026, perdita trovata nella ricerca «lettura fallita = vuoto»).
La coda si leggeva all'inizio dell'invio e alla fine si riscriveva com'era: una foto aggiunta intanto ne usciva per sempre. Cinque scelte insieme, rete normale: 3 su Drive,
«Sincronizzato», un riquadro grigio vuoto sugli altri dispositivi, e «Esci e cancella» buttava l'unica copia senza chiedere.
- A due foto dal pulsante 📎, la seconda mentre la prima sale; A2 la seconda da un'altra finestra; B la lettura dal dispositivo fallisce, o l'archivio non si apre: la foto resta in coda, «Esci» la conta, e sale appena si può;
- C memoria del dispositivo piena: la foto non risulta mai «in coda» se non c'è, resta nell'appunto e va su Drive con lui; D la rete cade a metà: le altre partono dopo, nessun doppione;
- G il browser rifiuta il lucchetto fra le finestre: si invia lo stesso, una volta sola;
- H (26/12) senza i file per leggere il testo la foto entra lo stesso; I una foto che qui non c'è lo dice nel riquadro, mai mentre arriva; L nell'app dentro Claude chi aggiunge una foto sa che resta lì;
- E dati cancellati durante l'invio: la coda dell'account di prima non torna; F una foto che sul dispositivo non c'è più esce dalla coda.
360 px, Drive finto, foto inventate, lettura del testo finta. Uso: python3 test/foto_in_coda.py"""
import base64, io, os
from playwright.sync_api import sync_playwright
from PIL import Image
from comune import artefatto, attesa, chiudi_rete, servi
from drive_finto import Drive, dispositivo

srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); err = []
def ok(c, m, dato=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → %s' % (dato,)))
    if not c: err.append(m)
def foto(colore):
    b = io.BytesIO(); Image.new('RGB', (400, 300), colore).save(b, 'PNG'); return {'name': colore + '.png', 'mimeType': 'image/png', 'buffer': b.getvalue()}
FINTA = lambda k: 'data:image/png;base64,Zm90bw' + str(k)
# guasti a comando (`__g` in sessionStorage: vale anche dopo la ricarica); ogni invio di una foto può restare fermo (`__tieni`) finché non si dice `__va()`
PRIMA = """{ const g = () => sessionStorage.getItem('__g') || '', K = 'imc-allegati-attesa';
  const get = IDBObjectStore.prototype.get; IDBObjectStore.prototype.get = function (...a) { if (this.name === 'img' && g() === 'lettura') { window.__colpi = (window.__colpi || 0) + 1; throw new DOMException('Attempt to get a record', 'UnknownError'); } return get.apply(this, a); };
  const op = IDBFactory.prototype.open; IDBFactory.prototype.open = function (n, ...a) { if (n === 'imc-allegati' && g() === 'apertura') { window.__colpi = (window.__colpi || 0) + 1; throw new DOMException('Internal error', 'UnknownError'); } return op.call(this, n, ...a); };
  const set = Storage.prototype.setItem; Storage.prototype.setItem = function (k, v) { if (k === K && g() === 'piena' && v.length > (this.getItem(k) || '').length) { window.__colpi = (window.__colpi || 0) + 1; throw new DOMException('piena', 'QuotaExceededError'); } return set.call(this, k, v); }; }"""
TIENI = """() => { const v = window.fetch; window.__tieni = true; window.fetch = async (u, o = {}) => { const mia = window.__tieni && o.body instanceof FormData && JSON.parse(await o.body.get('metadata').text()).name.endsWith('.img');
  if (mia) { window.__tieni = false; await new Promise(r => { window.__va = r; }); } return v(u, o); }; }"""
FERMA = "() => { Drive.programma = () => {}; }"
su = lambda d: sorted(x['name'] for x in d.f.values() if x.get('name', '').endswith('.img'))
coda = lambda pg: pg.evaluate('() => Allegati.attesa().length')
g = lambda pg, v: pg.evaluate("v => sessionStorage.setItem('__g', v)", v)
def pronto(pg): pg.wait_for_function("() => Drive.stato.sync === 'ok'", timeout=30000)
def entra(pg): pg.evaluate("() => { void Drive.sincronizza(true); }"); pg.wait_for_function("() => Drive.stato.sync === 'ok'", timeout=30000)
def sync(pg): pg.evaluate("async () => { await Drive.sincronizza(false); }"); pronto(pg)
def riapri(pg): pg.reload(); pg.wait_for_selector('.tabbar'); pg.evaluate("async () => { await Privacy.conProteggi(); }")
solo_qui = lambda pg: pg.evaluate("async () => { await Privacy.conProteggi(); return (await Proteggi.soloQui()).img; }")

with sync_playwright() as p:
    b = p.chromium.launch()
    def app():
        d = Drive(); pg = dispositivo(b, BASE, d); pg.set_viewport_size({'width': 360, 'height': 780}); pg.context.add_init_script(PRIMA); riapri(pg); entra(pg); return d, pg

    # A: dal pulsante; la sincronizzazione è quella che parte da sola
    d, pg = app(); pg.evaluate("""async () => { await editorMano(); await caricaChunk('lettore-file.js', () => typeof LettoreFile !== 'undefined'); LettoreFile.testo = async () => '';
      await Stato.salva({ id: 'ap-1', type: 'appunto', updatedAt: 0, titolo: 'Cellula', testo: 'Prima riga.', creato: '2026-12-25', mano: { t: [], h: 1400, sf: 'righe' } }); apriAppunto(Stato.prendi('ap-1')); }""")
    pg.evaluate(TIENI); casella = pg.locator('.appunto input[type=file]'); casella.set_input_files([foto('red')]); pg.wait_for_function('() => window.__va', timeout=30000)
    casella.set_input_files([foto('blue')]); pg.wait_for_function("() => Allegati.attesa().length === 2 && Stato.prendi('ap-1').mano.im.every(x => Allegati.eRif(x.s))", timeout=30000); pg.evaluate('() => __va()')
    attesa(lambda: pg.wait_for_function("() => !Allegati.attesa().length && Drive.stato.sync === 'ok'", timeout=30000)); ok(len(su(d)) == 2, 'A due foto, la seconda mentre la prima sale: tutte e due su Drive, senza toccare altro', su(d))
    due = dispositivo(b, BASE, d); entra(due); r = due.evaluate("async () => { const o = []; for (const x of Stato.prendi('ap-1').mano.im) o.push((await Allegati.risolvi(x.s)).length > 100); return o; }"); ok(r == [True, True], 'A sull’altro dispositivo si vedono tutte e due', r); due.context.close(); pg.context.close()

    # A2: la seconda foto arriva da un'altra finestra dello stesso dispositivo
    d, pg = app(); altra = dispositivo(b, BASE, d, ctx=pg.context); altra.evaluate(FERMA); pg.evaluate(FERMA); pg.evaluate(TIENI); pg.evaluate('s => Allegati.metti(s)', FINTA(1)); pg.evaluate("() => { void Drive.sincronizza(false); }"); pg.wait_for_function('() => window.__va', timeout=30000)
    altra.evaluate('s => Allegati.metti(s)', FINTA(2)); pg.wait_for_function('() => Allegati.attesa().length === 2'); pg.evaluate('() => __va()'); pronto(pg); sync(pg); ok(len(su(d)) == 2 and coda(pg) == 0, 'A2 la seconda foto da un’altra finestra: tutte e due su Drive', [su(d), coda(pg)]); pg.context.close()

    # B
    for guasto in ('lettura', 'apertura'):
        d, pg = app(); pg.evaluate("s => { window.__senzaRete = true; return Allegati.metti(s); }", FINTA(3)); g(pg, guasto); riapri(pg); entra(pg)
        ok(pg.evaluate('() => window.__colpi > 0') and not su(d), 'B %s fallita: il caso c’è stato' % guasto, su(d)); ok(coda(pg) == 1 and solo_qui(pg) == 1, 'B %s fallita: la foto resta in coda e «Esci e cancella» la conta' % guasto, [coda(pg), solo_qui(pg)])
        g(pg, ''); sync(pg); ok(len(su(d)) == 1 and coda(pg) == 0, 'B %s: appena si legge, senza riaprire l’app, sale' % guasto, [su(d), coda(pg)]); pg.context.close()

    # C
    d, pg = app(); pg.evaluate(FERMA); g(pg, 'piena'); s = FINTA(4)
    r = pg.evaluate("async s => { await Stato.salva({ id: 'ap-2', type: 'appunto', updatedAt: 0, titolo: 'Nervo', testo: '', mano: { t: [], h: 900, im: [{ x: 0, y: 0, w: 9, h: 9, s }] } }); return [await Allegati.metti(s), await Allegati.alleggerisci('ap-2'), Stato.prendi('ap-2').mano.im[0].s === s, window.__colpi > 0]; }", s)
    ok(r == [None, False, True, True], 'C memoria piena: non dice «fatto», la foto resta dentro l’appunto', r); sync(pg); ok(d.record()['ap-2']['mano']['im'][0]['s'] == s, 'C e va su Drive con l’appunto')
    g(pg, ''); sync(pg); ok(len(su(d)) == 1 and pg.evaluate("() => Allegati.eRif(Stato.prendi('ap-2').mano.im[0].s)"), 'C tornato lo spazio, va nell’archivio delle foto', su(d)); pg.context.close()

    # D: la seconda di tre cade
    d, pg = app(); pg.evaluate(FERMA); [pg.evaluate('s => Allegati.metti(s)', FINTA(k)) for k in (5, 6, 7)]; giri = []
    def cade(m, u, c): 
        if u.startswith('/upload/') and '.img' in c[:300]:
            giri.append(1)
            if len(giri) == 2: return (503, '503 backendError')
    d.prima = cade; sync(pg); ok(len(su(d)) == 2 and coda(pg) == 1, 'D la rete cade su una di tre: resta in coda solo quella', [su(d), coda(pg)]); sync(pg); ok(len(su(d)) == 3 and len(set(su(d))) == 3 and coda(pg) == 0, 'D al giro dopo sale, senza doppioni', [su(d), coda(pg)]); pg.context.close()

    # E
    d, pg = app(); pg.evaluate(FERMA); pg.evaluate(TIENI); [pg.evaluate('s => Allegati.metti(s)', FINTA(k)) for k in (8, 9)]; pg.evaluate("() => { window.__giro = Allegati.caricaInAttesa().catch(() => 0); }"); pg.wait_for_function('() => window.__va', timeout=30000)
    pg.evaluate("async () => { await Allegati.svuota(); __va(); await __giro; }"); ok(coda(pg) == 0 and len(su(d)) <= 1, 'E dati cancellati durante l’invio: la coda di prima non torna e non parte altro', [coda(pg), su(d)]); pg.context.close()

    # F
    d, pg = app(); pg.evaluate(FERMA); pg.evaluate("() => localStorage.setItem('imc-allegati-attesa', JSON.stringify(['imc-img:maivista']))"); sync(pg); ok(coda(pg) == 0 and not su(d), 'F una foto che qui non c’è più esce dalla coda', [coda(pg), su(d)]); pg.context.close()

    # G: il browser ha i lucchetti ma li rifiuta; o il lucchetto cade quando l'invio è già partito
    for che, js, atteso in (('rifiutato subito', "() => Promise.reject(new DOMException('no', 'SecurityError'))", 1), ('caduto a invio partito', "async (n, o, f) => { await f({ name: n }); throw new DOMException('no', 'AbortError'); }", 1)):
        d, pg = app(); pg.evaluate(FERMA); pg.evaluate('s => Allegati.metti(s)', FINTA(20)); pg.evaluate("f => { const v = navigator.locks.request.bind(navigator.locks); window.__giri = 0; navigator.locks.request = (n, ...a) => n === 'imc-allegati' ? (__giri++, eval(f)(n, ...a)) : v(n, ...a); }", '(' + js + ')')
        sync(pg); ok(len(su(d)) == atteso and coda(pg) == 0 and pg.evaluate('() => __giri') == 1, 'G lucchetto %s: la foto sale, una volta sola' % che, [su(d), coda(pg), pg.evaluate('() => __giri')]); pg.context.close()

    # H (26/12): i file per leggere il testo non arrivano (nell'app dentro Claude non ci sono mai; nel browser, la prima volta senza rete): la foto entra lo stesso e subito
    d, pg = app(); pg.evaluate(FERMA); pg.context.route('**/lang/*', lambda r: r.fulfill(status=404, body='')); pg.evaluate("""async () => { await editorMano();
      await Stato.salva({ id: 'ap-3', type: 'appunto', updatedAt: 0, titolo: 'Cellula', testo: 'Prima riga.', creato: '2026-12-25', mano: { t: [], h: 1400, sf: 'righe' } }); apriAppunto(Stato.prendi('ap-3')); }""")
    pg.locator('.appunto input[type=file]').set_input_files([foto('green')]); r = attesa(lambda: pg.wait_for_function("() => (Stato.prendi('ap-3').mano.im || []).length === 1", timeout=20000))
    ok(r and pg.evaluate("() => Stato.prendi('ap-3').testo.trim()") == 'Prima riga.', 'H senza lettura del testo la foto entra entro 20 s, il testo resta quello', pg.evaluate("() => [(Stato.prendi('ap-3').mano.im || []).length, Stato.prendi('ap-3').testo, [...document.querySelectorAll('.avviso')].map(x => x.innerText)]")); pg.context.close()

    # I (26/12): una foto che qui non c'è. Mentre arriva il riquadro resta senza scritte; a ricerca finita lo spiega; arrivata, si vede lei
    d, pg = app(); pg.evaluate(FERMA); SCRITTE = "() => __scritte.join(' ')"; CHIUDI = "() => document.querySelectorAll('.visore .visore-testa button')[0].click()"
    pg.evaluate("""async () => { await editorMano(); window.__scritte = []; const v = CanvasRenderingContext2D.prototype.fillText; CanvasRenderingContext2D.prototype.fillText = function (t, ...a) { __scritte.push(t); return v.call(this, t, ...a); };
      window.__disegni = 0; const r = CanvasRenderingContext2D.prototype.fillRect; CanvasRenderingContext2D.prototype.fillRect = function (...a) { __disegni++; return r.apply(this, a); };
      Allegati.risolvi = () => new Promise(f => { window.__arriva = f; }); await Stato.salva({ id: 'ap-4', type: 'appunto', updatedAt: 0, titolo: 'Cellula', testo: 'Riga.', creato: '2026-12-25', mano: { t: [], h: 1400, sf: 'righe', im: [{ s: 'imc-img:altrove', x: 40, y: 20, w: 720, h: 540 }] } }); apriAppunto(Stato.prendi('ap-4')); }""")
    pg.wait_for_function('() => window.__arriva && __disegni > 0'); r = pg.evaluate(SCRITTE); ok('Foto non ancora qui' not in r, 'I la foto sta arrivando: nessuna scritta', r)
    pg.evaluate("() => { const f = __arriva; Allegati.risolvi = async () => ''; f(''); }"); r = attesa(lambda: pg.wait_for_function("() => __scritte.includes('Foto non ancora qui.') && __scritte.includes('è solo su quel dispositivo.')")); ok(r, 'I cercata e non trovata: il riquadro lo dice', pg.evaluate(SCRITTE))
    pg.evaluate(CHIUDI); pg.evaluate("s => { Allegati.risolvi = async () => s; __scritte.length = 0; window.__foto = 0; const v = CanvasRenderingContext2D.prototype.drawImage; CanvasRenderingContext2D.prototype.drawImage = function (i, ...a) { if (i.src === s) { __foto++; __scritte.length = 0; } return v.call(this, i, ...a); }; apriAppunto(Stato.prendi('ap-4')); }", 'data:image/png;base64,' + base64.b64encode(foto('red')['buffer']).decode())
    r = attesa(lambda: pg.wait_for_function('() => __foto > 0')); ok(r and 'Foto non ancora qui' not in pg.evaluate(SCRITTE), 'I arrivata: si vede la foto, senza scritta', pg.evaluate(SCRITTE)); pg.context.close()

    # L (26/12): nell'app dentro Claude, dove Drive è in sola lettura, chi aggiunge una foto sa che resta lì; nel browser l'avviso non c'è
    s2, B2 = servi(artefatto())
    for dove, url, si in (('app dentro Claude', B2, True), ('browser', BASE, False)):
        c = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', service_workers='block'); chiudi_rete(c, forza=True); c.add_init_script('window.claude = { use: async () => null };'); pg = c.new_page(); pg.goto(url + 'index.html'); pg.wait_for_selector('.tabbar')
        pg.evaluate("async () => { await editorMano(); await caricaChunk('lettore-file.js', () => typeof LettoreFile !== 'undefined'); LettoreFile.testo = async () => ''; await Stato.salva({ id: 'ap-5', type: 'appunto', updatedAt: 0, titolo: 'Cellula', testo: 'Riga.', creato: '2026-12-25', mano: { t: [], h: 1400, sf: 'righe' } }); apriAppunto(Stato.prendi('ap-5')); }")
        pg.locator('.appunto input[type=file]').set_input_files([foto('blue')]); pg.wait_for_function("() => /1 pagina inserita/.test(document.body.innerText)", timeout=30000); r = pg.evaluate("() => [...document.querySelectorAll('.avviso')].map(x => x.innerText).join(' / ')")
        ok(('Foto salvata solo su questo dispositivo. Per averla ovunque, aggiungila dall’app sul sito.' in r) == si, 'L %s: l’avviso «solo su questo dispositivo» %s' % (dove, 'c’è' if si else 'non c’è'), r); c.close()
    s2.shutdown()
    b.close()
srv.shutdown()
print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK')
raise SystemExit(bool(err))
