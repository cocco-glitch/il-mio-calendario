"""Foto degli appunti uscite dalla coda senza essere su Drive (difetto di prima del 25/12/2026, foto_in_coda.py): tornano su Drive da sole.
- A 500 foto in 50 appunti, 200 mai arrivate su Drive, la rete che ne rifiuta una ogni sette: alla fine ci sono tutte, nessuna due volte, gli appunti non cambiano; intanto passano anche le modifiche
  agli appunti; la seconda apertura non rifà il lavoro;
- B senza rete: prima ancora di sincronizzare, «solo su questo dispositivo» le conta; C coda rovinata; D l'archivio delle foto non si legge alla prima: si riprova; E una foto che nessun appunto cita non parte;
- F gli appunti non sono ancora letti: il recupero non si dà per fatto; G memoria del dispositivo piena: 500 foto in coda non ci stanno, salgono e si contano lo stesso; una foto nuova pure;
- H foto di un altro account rimaste nell'archivio: chi entra dopo non le manda sul suo Drive;
- I l'archivio delle foto non si legge proprio mentre si cancella: ci si ferma, su tre strade.
Drive finto, foto inventate. Uso: python3 test/foto_recupero.py"""
import json, os
from playwright.sync_api import sync_playwright
from comune import servi
from drive_finto import Drive, dispositivo

srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); err = []
def ok(c, m, dato=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → %s' % (dato,)))
    if not c: err.append(m)
su = lambda d: sorted(x['name'] for x in d.f.values() if x.get('name', '').endswith('.img'))
coda = lambda pg: pg.evaluate('() => Allegati.attesa().length')
solo_qui = lambda pg: pg.evaluate("async () => { await Privacy.conProteggi(); return (await Proteggi.soloQui()).img; }")
def entra(pg): pg.evaluate("() => { void Drive.sincronizza(true); }"); pg.wait_for_function("() => Drive.stato.sync === 'ok'", timeout=60000)
def riapri(pg): pg.reload(); pg.wait_for_selector('.tabbar')
GUASTO = """{ const k = IDBObjectStore.prototype.getAllKeys; IDBObjectStore.prototype.getAllKeys = function (...a) { if (this.name === 'img' && sessionStorage.getItem('__g') === 'elenco') throw new DOMException('Attempt to get a record', 'UnknownError'); return k.apply(this, a); }; }"""
# `n` foto in appunti da 10, tutte su Drive tranne le `perse` (una ogni tanto), come le lasciava l'app di prima: coda vuota e niente segno del recupero
CREA = """async ([n, passo]) => { Drive.programma = () => {}; const rif = [], perse = [];
  for (let i = 0; i < n; i++) { const r = await Allegati.metti('data:image/jpeg;base64,' + btoa('foto inventata ' + i)); rif.push(r); if (i % 5 < passo) perse.push(r); }
  for (let i = 0; i < n; i += 10) await Stato.salva({ id: 'ap-' + i / 10, type: 'appunto', updatedAt: 0, titolo: 'Appunto ' + i / 10, testo: '', mano: { t: [], h: 900, im: rif.slice(i, i + 10).map(s => ({ x: 0, y: 0, w: 9, h: 9, s })) } });
  await Stato.scritto(); localStorage.setItem('imc-allegati-attesa', JSON.stringify(rif.filter(r => !perse.includes(r)))); localStorage.setItem('imc-allegati-contate', '1'); return perse.length; }"""
DIMENTICA = "() => { localStorage.setItem('imc-allegati-attesa', '[]'); localStorage.removeItem('imc-allegati-contate'); }"

with sync_playwright() as p:
    b = p.chromium.launch()
    def app(n=10, passo=2):
        d = Drive(); pg = dispositivo(b, BASE, d); pg.context.add_init_script(GUASTO); riapri(pg); entra(pg); perse = pg.evaluate(CREA, [n, passo]); entra(pg); ok(len(su(d)) == n - perse and coda(pg) == 0, 'preparazione: %d foto, %d mai su Drive e fuori dalla coda' % (n, perse), [len(su(d)), coda(pg)]); pg.evaluate(DIMENTICA); return d, pg

    # A: la sincronizzazione parte da sola; Date.now corre di 1 s a foto, così scatta la pausa di un minuto
    d, pg = app(500, 2); prima = {k: v['mano'] for k, v in d.record().items() if k.startswith('ap-')}; n = [0]; scritti = []
    def rete(m, u, c):
        if u.startswith('/upload/') and '.img' in c[:300]:
            n[0] += 1; pg_ora[0] += 1000
            if n[0] % 7 == 0: return (503, '503 backendError')
        elif u.startswith('/upload/'): scritti.append(len(su(d)))
    pg_ora = [0]; d.prima = rete; pg.context.expose_function('__ora', lambda: pg_ora[0]); riapri(pg)
    pg.evaluate("() => { window.__piu = 0; const D = Date.now; Date.now = () => D() + __piu; const v = window.fetch; window.fetch = async (...a) => { const r = await v(...a); __piu = await __ora(); return r; }; }")
    pg.evaluate("async () => { await Stato.salva({ id: 'nuovo', type: 'task', updatedAt: 0, titolo: 'scritto intanto' }); void Drive.sincronizza(true); }")
    pg.wait_for_function("() => localStorage.getItem('imc-allegati-contate')", timeout=30000)
    for _ in range(12):   # la rete rifiuta: si riprova alla sincronizzazione dopo, come nell'app
        pg.wait_for_function("() => Drive.stato.sync === 'ok'", timeout=90000)
        if not coda(pg): break
        pg.evaluate("() => { void Drive.sincronizza(false); }")
    ok(len(su(d)) == 500 and len(set(su(d))) == 500 and coda(pg) == 0, 'A 500 foto su Drive, nessuna due volte', [len(su(d)), len(set(su(d))), coda(pg)])
    ok(any(300 < x < 500 for x in scritti), 'A intanto passano anche gli appunti: non si aspetta l’ultima foto', scritti); ok({k: v['mano'] for k, v in d.record().items() if k.startswith('ap-')} == prima, 'A gli appunti non cambiano')
    d.prima = None; riapri(pg); k = len(d.log); pg.evaluate("() => { window.__chiede = []; const v = window.fetch; window.fetch = (u, ...a) => { __chiede.push(decodeURIComponent(String(u))); return v(u, ...a); }; }"); entra(pg)
    ok(len(d.log) > k and not pg.evaluate("() => __chiede.filter(u => /\\.img|Allegati app/.test(u)).length"), 'A la seconda apertura non rifà il lavoro', pg.evaluate("() => __chiede.filter(u => /\\.img|Allegati app/.test(u)).slice(0, 3)")); pg.context.close()

    # B, C, D
    d, pg = app(); pg.evaluate("() => { window.__senzaRete = true; }"); ok(solo_qui(pg) == 10, 'B senza rete: si contano finché Drive non le conferma', solo_qui(pg)); pg.evaluate("() => { window.__senzaRete = false; }"); entra(pg); pg.evaluate("async () => { await Drive.sincronizza(false); }")
    ok(solo_qui(pg) == 0 and len(set(su(d))) == len(su(d)) == 10, 'B con la rete: tutte su Drive, e non si contano più', [solo_qui(pg), len(su(d))])
    pg.evaluate("() => { localStorage.setItem('imc-allegati-attesa', '[\"imc-im'); }"); ok(solo_qui(pg) == 10, 'C coda rovinata: si riconta', solo_qui(pg)); pg.context.close()
    d, pg = app(); pg.evaluate("() => sessionStorage.setItem('__g', 'elenco')"); riapri(pg); entra(pg); ok(len(su(d)) == 6 and not pg.evaluate("() => localStorage.getItem('imc-allegati-contate')"), 'D l’archivio non si legge: il recupero non si dà per fatto', len(su(d)))
    pg.evaluate("() => sessionStorage.removeItem('__g')"); pg.evaluate("async () => { await Drive.sincronizza(false); }"); pg.wait_for_function("() => Drive.stato.sync === 'ok'"); ok(len(su(d)) == 10, 'D appena si legge, tornano', len(su(d))); pg.context.close()

    # E, F
    d, pg = app(); pg.evaluate("async () => { await Allegati.metti('data:image/jpeg;base64,b3JmYW5h'); }"); pg.evaluate(DIMENTICA); entra(pg); pg.evaluate("async () => { await Drive.sincronizza(false); }"); ok(len(su(d)) == 10 and coda(pg) == 0, 'E la foto che nessun appunto cita non parte', [len(su(d)), coda(pg)]); pg.context.close()
    d, pg = app(); r = pg.evaluate("async () => { const v = Stato.tutti; Stato.tutti = () => []; await Allegati.riconta(); const a = [Allegati.attesa().length, localStorage.getItem('imc-allegati-contate')]; Stato.tutti = v; await Allegati.riconta(); return [...a, Allegati.attesa().length]; }"); ok(r == [0, None, 10], 'F appunti non ancora letti: si riconta la volta dopo', r); pg.context.close()

    # G: ogni altra scrittura riesce, la coda può tenere poco più di quello che ha
    d, pg = app(500, 2); pg.evaluate("() => { const v = Storage.prototype.setItem; Storage.prototype.setItem = function (k, x) { if (k === 'imc-allegati-attesa' && x.length > 300) { window.__colpi = 1; throw new DOMException('piena', 'QuotaExceededError'); } return v.call(this, k, x); }; }")
    pg.evaluate("() => { window.__senzaRete = true; }"); n = solo_qui(pg); ok(n == 500 and pg.evaluate('() => window.__colpi === 1'), 'G memoria piena: si contano tutte', n); pg.evaluate("async () => { window.__senzaRete = false; await Allegati.metti('data:image/jpeg;base64,bnVvdmE='); }")
    pg.evaluate("() => { void Drive.sincronizza(false); }"); pg.wait_for_function("() => !Allegati.attesa().length && Drive.stato.sync === 'ok'", timeout=90000); ok(len(su(d)) == len(set(su(d))) == 501, 'G memoria piena: 500 foto e una nuova su Drive, nessuna due volte', [len(su(d)), len(set(su(d)))]); pg.context.close()

    # H: l'archivio di UNO non si è svuotato; entra DUE, che ha un appunto con una foto sua
    d, pg = app(); pg.evaluate("async () => { for (const a of Stato.tutti('appunto')) await Stato.togliLocale([a.id]); await Stato.salva({ id: 'ap-due', type: 'appunto', updatedAt: 0, titolo: 'Di DUE', testo: '', mano: { t: [], h: 900, im: [{ x: 0, y: 0, w: 9, h: 9, s: await Allegati.metti('data:image/jpeg;base64,ZHVl') }] } }); localStorage.removeItem('imc-allegati-attesa'); localStorage.removeItem('imc-allegati-contate'); }")
    d.f.clear(); d.f.update(Drive().f); pg.evaluate("async () => { await Allegati.riconta(); }"); r = pg.evaluate('() => Allegati.attesa()'); mia = pg.evaluate("() => Stato.prendi('ap-due').mano.im[0].s"); ok(r == [mia], 'H riparte solo la foto di chi è entrato, non le 10 di prima', r); pg.context.close()

    # I (27/12, trovato da D): foto già uscite dalla coda e archivio che non si legge proprio quando si cancella: «non lo so» non è «nessuna foto»
    for nome, js in {'«Esci e cancella»': "() => Privacy.esci(true)", 'cambio di account': "() => Privacy.primaDiUnire('altra@prova.it')", '«Salva e scollega»': "async () => { await Privacy.conAltrui(); return Altrui.scollega('', ''); }"}.items():
        d, pg = app(); pg.evaluate("() => { sessionStorage.setItem('__g', 'elenco'); window.__detto = ''; new MutationObserver(l => l.forEach(m => m.addedNodes.forEach(n => { __detto += n.dataset?.testo || ''; }))).observe(document.body, { childList: true, subtree: true }); }")
        pg.evaluate("() => { const f = %s; window.__fine = 0; f().then(x => { __detto += x || ''; }, e => { __detto += e.message; }).finally(() => { __fine = 1; }); }" % js); pg.wait_for_function("() => window.__fine !== 0 && !!document.querySelector('.tabbar')", timeout=30000)
        n = pg.evaluate("async () => { const d = await new Promise((ok, ko) => { const q = indexedDB.open('imc-allegati'); q.onsuccess = () => ok(q.result); q.onerror = ko; }); if (!d.objectStoreNames.length) return 0; return new Promise(ok => { const q = d.transaction('img').objectStore('img').count(); q.onsuccess = () => { d.close(); ok(q.result); }; }); }"); t = pg.evaluate("() => window.__detto || ''")
        ok(n == 10 and 'Non riesco a leggere' in t, 'I %s con l’archivio delle foto che non si legge: non si cancella e lo si dice (%d su Drive, 10 qui)' % (nome, len(su(d))), [n, t[:200]]); pg.context.close()
    b.close()
srv.shutdown()
print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK')
raise SystemExit(bool(err))
