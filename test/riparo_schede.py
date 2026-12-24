"""C-5 e C-17 (22/12/2026, caccia ai difetti): due schede della stessa app sullo stesso dispositivo. Dati inventati, Drive spento.
Uso: python3 test/riparo_schede.py"""
import http.server, os, socketserver, sys, threading
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from drive_finto import Drive, dispositivo, crea, cambia, vede
DIST = os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s, *a, **k): super().__init__(*a, directory=DIST, **k)
    def log_message(s, *a): pass
srv = socketserver.ThreadingTCPServer(('127.0.0.1', 0), H); srv.daemon_threads = True; threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = 'http://127.0.0.1:%d/' % srv.server_address[1]
esiti = []
def ok(c, t): esiti.append(bool(c)); print(('  ✓ ' if c else '  ✗ ') + t)
def arriva(pg, id, campo, atteso):
    try: pg.wait_for_function('([i, c, v]) => { const r = Stato.rec.get(i); return (r && !r.deleted ? r[c] ?? null : null) === v; }', arg=[id, campo, atteso], timeout=4000); return True
    except Exception: return False
fermo = lambda pg: pg.evaluate('() => Stato.scritto()')
with sync_playwright() as p:
    b = p.chromium.launch(); d = Drive()
    print('C-5 · due schede, lo stesso evento')
    A = dispositivo(b, BASE, d); crea(A, 's', 'titolo'); fermo(A); B = dispositivo(b, BASE, d, ctx=A.context)
    cambia(B, 's', note='nota scritta nella seconda'); crea(B, 'solo2', 'nato nella seconda'); fermo(B)
    ok(arriva(A, 'solo2', 'titolo', 'nato nella seconda'), 'l\'evento nato in una scheda compare nell\'altra senza riaprire')
    arriva(A, 's', 'note', 'nota scritta nella seconda'); cambia(A, 's', titolo='titolo della prima'); fermo(A)
    ok(arriva(B, 's', 'titolo', 'titolo della prima'), 'la modifica arriva anche nell\'altro verso')
    C = dispositivo(b, BASE, d, ctx=A.context)
    ok((vede(C, 's'), vede(C, 's', 'note')) == ('titolo della prima', 'nota scritta nella seconda'), 'alla riapertura restano titolo e nota: %r %r' % (vede(C, 's'), vede(C, 's', 'note')))
    A.evaluate("() => { const v = DB.salva; window.__scritte = 0; DB.salva = l => { window.__scritte++; return v(l); }; }")
    cambia(B, 's', note='due'); arriva(A, 's', 'note', 'due'); arriva(C, 's', 'note', 'due'); fermo(A); fermo(B); fermo(C)
    n = A.evaluate('() => window.__scritte'); A.evaluate('() => new Promise(ok => { let k = 20; const g = () => --k ? requestAnimationFrame(g) : ok(); g(); })')
    ok(n <= 1 and A.evaluate('() => window.__scritte') == n, 'nessun rimpallo fra tre schede: %d scritture per una modifica' % n)
    # lo stesso appunto cambiato nello stesso istante nelle due schede: si fermano, d'accordo, senza perdere niente
    crea(A, 'ap', 'Lezione', 'appunto', testo='riga comune'); fermo(A); arriva(B, 'ap', 'titolo', 'Lezione'); arriva(C, 'ap', 'titolo', 'Lezione')
    for x, t in ((A, 'scritto in A'), (B, 'scritto in B')): x.evaluate("t => { const r = Stato.prendi('ap'); r.testo += '\\n' + t; void Stato.salva(r); }", t)
    TESTI = "() => JSON.stringify([...Stato.rec.values()].filter(r => r.type === 'appunto' && !r.deleted).map(r => [r.id, r.testo, r.updatedAt]).sort())"
    uguali = False
    for _ in range(40):
        for x in (A, B, C): fermo(x); x.evaluate('() => new Promise(ok => requestAnimationFrame(() => requestAnimationFrame(ok)))')
        v = [x.evaluate(TESTI) for x in (A, B, C)]
        if len(set(v)) == 1 and uguali == v[0]: break
        uguali = v[0] if len(set(v)) == 1 else False
    ok(uguali == v[0] and len(set(v)) == 1 and 'scritto in A' in v[0] and 'scritto in B' in v[0], 'appunto cambiato insieme in due schede: tutte d\'accordo, senza rimpallo, e restano tutti e due i testi (%s)' % v[0][:200])
    B.evaluate("() => Stato.elimina('solo2')"); ok(arriva(A, 'solo2', 'titolo', None), 'un evento eliminato in una scheda sparisce anche nell\'altra')
    ok(not (A.errori + B.errori + C.errori), 'nessun errore: %r' % (A.errori + B.errori + C.errori)); A.context.close()
    print('S-1 · «Cancella i dati» mentre altre schede creano record nuovi')   # 23/12, verifica di D: restavano sul disco 3, 7, 22 record
    LETTI = "async () => (await DB.apri()).filter(r => !['impostazioni', 'categoria'].includes(r.type)).map(r => r.type + ':' + r.id)"
    CREA = "k => { let n = 0; window.__t = setInterval(() => { void Stato.salva({ id: 'nuovo-' + k + '-' + n++, type: 'appunto', updatedAt: 0, titolo: 'privato', testo: 'x' }); }, 4); }"
    for ms, altre in ((0, 1), (60, 1), (200, 1), (60, 2)):
        A = dispositivo(b, BASE, d); crea(A, 'k', 'privato'); fermo(A); V = [dispositivo(b, BASE, d, ctx=A.context) for _ in range(altre)]
        for k, x in enumerate(V): x.evaluate(CREA, k)
        A.evaluate("async ms => { const f = performance.now() + ms; while (performance.now() < f) await new Promise(ok => requestAnimationFrame(ok)); await Privacy.svuotaAccount(); }", ms)
        for x in V: x.wait_for_function("() => !window.__t && document.querySelector('.tabbar')", timeout=9000)
        r = A.evaluate(LETTI); C = dispositivo(b, BASE, d, ctx=A.context); m = C.evaluate("() => Stato.esporta().filter(r => r.type === 'appunto').length")
        ok(not r and not m and C.evaluate("() => !!Stato.rec.get('impostazioni')"), 'dopo %d ms, %d altre schede: sul disco 0 record, impostazioni di partenza presenti (%d %r; riaperta %d)' % (ms, altre, len(r), r[:2], m)); A.context.close()
    print('S-1 · lo svuotamento che fallisce a metà non lascia l\'archivio vuoto')
    A = dispositivo(b, BASE, d); crea(A, 'k', 'resta'); fermo(A)
    r = A.evaluate("async () => { const p = IDBObjectStore.prototype.put; IDBObjectStore.prototype.put = function () { throw new DOMException('pieno', 'QuotaExceededError'); }; let e = ''; try { await Privacy.svuotaAccount(); } catch (x) { e = x.name; } IDBObjectStore.prototype.put = p; return e; }")
    C = dispositivo(b, BASE, d, ctx=A.context); ok(r and vede(A, 'k') == 'resta' and vede(C, 'k') == 'resta' and C.evaluate("() => !!Stato.rec.get('impostazioni')"), 'errore detto (%r), dati e impostazioni ancora qui: %r %r' % (r, vede(A, 'k'), vede(C, 'k'))); A.context.close()
    print('Z-3 · una scheda chiusa subito dopo un salvataggio')   # 23/12, verifica di D: su disco c'era, ma l'altra scheda non riceveva l'annuncio
    A = dispositivo(b, BASE, d); crea(A, 'z', 'v0'); fermo(A); perse = []
    for k in range(1, 4):
        B = dispositivo(b, BASE, d, ctx=A.context)
        # chiusura nel momento peggiore: la scrittura è consegnata a IndexedDB, la conferma non arriva mai a questa scheda
        B.evaluate("v => new Promise(ok => { const p = IDBObjectStore.prototype.put; IDBObjectStore.prototype.put = function (x) { const r = p.call(this, x); if (x.id === 'z') { Object.defineProperty(this.transaction, 'oncomplete', { set() {} }); this.transaction.commit(); ok(); } return r; }; const r = Stato.prendi('z'); r.titolo = v; void Stato.salva(r); })", 'v%d' % k); B.close()
        if not arriva(A, 'z', 'titolo', 'v%d' % k): perse.append(k)
    C = dispositivo(b, BASE, d, ctx=A.context); ok(not perse and vede(C, 'z') == 'v3', '3 chiusure immediate: l\'altra scheda riceve sempre (perse %r; su disco %r)' % (perse, vede(C, 'z'))); A.context.close()
    print('Z-2 · navigator.locks che lancia un errore')
    A = dispositivo(b, BASE, d); A.context.add_init_script("LockManager.prototype.request = () => { throw new DOMException('vietato', 'SecurityError'); };")
    try:
        A.reload(); A.wait_for_selector('.tabbar', timeout=8000); crea(A, 'l', 'privato'); fermo(A); B = dispositivo(b, BASE, d, ctx=A.context)
        B.evaluate('async () => { await Privacy.svuotaAccount(); }'); ok(vede(B, 'l') is None and not (A.errori + B.errori), 'l\'app parte e «Cancella i dati» finisce lo stesso: %r' % (A.errori + B.errori)[:2])
    except Exception as e: ok(False, 'l\'app non parte: %s %r' % (str(e)[:80], A.errori[:1]))
    A.context.close()
    print('C-17 · «Cancella i dati» con un\'altra scheda aperta')
    A = dispositivo(b, BASE, d); crea(A, 'k', 'privato'); fermo(A); B = dispositivo(b, BASE, d, ctx=A.context); A.evaluate('() => { window.__vecchia = 1; }')
    B.evaluate('async () => { await Privacy.svuotaAccount(); }')
    try: A.wait_for_function("() => !window.__vecchia && typeof Stato !== 'undefined' && document.querySelector('.tabbar')", timeout=9000); r = True
    except Exception: r = False
    ok(not A.errori, 'senza errori mentre aspetta di ricaricarsi: %r' % A.errori[:2])   # 23/12: toglieva anche le impostazioni e ridisegnava (visto da v0642_codaquiz)
    ok(r, 'l\'altra scheda si ricarica da sola'); ok(vede(A, 'k') is None, 'e non mostra più i dati cancellati: %r' % vede(A, 'k'))
    crea(A, 'n', 'nuovo'); fermo(A); C = dispositivo(b, BASE, d, ctx=A.context)
    ok(vede(C, 'k') is None and vede(C, 'n') == 'nuovo', 'alla riapertura i dati cancellati non tornano e i nuovi restano: %r %r' % (vede(C, 'k'), vede(C, 'n'))); A.context.close()
    print('Scheda rimasta aperta che scrive durante lo svuotamento')
    A = dispositivo(b, BASE, d); crea(A, 'k', 'privato'); fermo(A); B = dispositivo(b, BASE, d, ctx=A.context)
    A.evaluate("() => { window.__t = setInterval(() => { const r = Stato.prendi('k'); if (r) { r.titolo = 'riscritto'; void Stato.salva(r); } }, 1); }")
    B.evaluate('async () => { await Privacy.svuotaAccount(); }'); 
    try: A.wait_for_function("() => !window.__t && document.querySelector('.tabbar')", timeout=9000)
    except Exception: ok(False, 'la scheda che scriveva non si è ricaricata')
    C = dispositivo(b, BASE, d, ctx=A.context); ok(vede(C, 'k') is None, 'chi scriveva in quel momento non riporta indietro niente: %r' % vede(C, 'k')); A.context.close(); b.close()
print('%d/%d' % (sum(esiti), len(esiti))); print('TUTTO OK' if all(esiti) else 'ERRORI'); sys.exit(0 if all(esiti) else 1)
