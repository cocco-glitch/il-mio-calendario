"""23/12/2026: quando una scrittura non riesce (memoria piena) l'app riprova da sé. Prima ogni scrittura fallita allungava l'attesa: con 5 nello stesso tocco
(un import, un quiz) il primo nuovo tentativo partiva dopo 60 s invece di 2. Ora la allunga solo un tentativo fallito.
Build vera in Chromium, orologio finto; simulato solo il disco che rifiuta (DB.salva).
- A quante ne falliscono insieme non conta. B l'attesa cresce 2, 10, 20, 40, 60 s e si ferma lì; altre scritture fallite non la spostano.
- C mai due tentativi insieme. D «Riprova» subito, e un successo riporta l'attesa a 2 s. E la stessa voce salvata di nuovo: l'avviso sparisce subito.
- F due schede: la copia vecchia non passa sopra quella nuova, e ciò che resta in sospeso in tutte e due si ritrova alla riapertura. G app in secondo piano.
- I chiusa durante un tentativo, e copia d'emergenza rifiutata (localStorage pieno).
- L due schede che non si parlano: vince sempre la versione più recente, sul disco e nella copia.
- H ciò che si cancella (account, tutti i dati) esce anche dalla copia lasciata da un'altra scheda: se no tornerebbe alla riapertura.
Uso: python3 test/riprova_salvataggi.py"""
from playwright.sync_api import sync_playwright
from comune import attesa, servi
srv, URL = servi(); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
SPIA = """() => { const vera = DB.salva; window.__pieno = true; window.__tent = []; window.__vivi = 0; window.__max = 0; window.__lento = 0; const t0 = Date.now();
  DB.salva = async l => { const pr = l.length && l.every(r => Stato.nonSalvati && String(r.id).startsWith('z')); if (pr) { __tent.push(Math.round((Date.now() - t0) / 1000)); __vivi++; __max = Math.max(__max, __vivi); }
    try { if (__lento) await new Promise(r => setTimeout(r, __lento)); if (__pieno) throw new DOMException('piena', 'QuotaExceededError'); return await vera(l); } finally { if (pr) __vivi--; } }; }"""
MODIFICA = "([ids, t]) => { for (const id of ids) void Stato.salva({ id, type: 'appunto', updatedAt: 0, titolo: t, testo: t }); return Stato.scritto(); }"
DISCO = "id => new Promise(ok => { const q = indexedDB.open('il-mio-calendario'); q.onsuccess = () => { const g = q.result.transaction('records').objectStore('records').get(id); g.onsuccess = () => { ok(g.result ? g.result.titolo : null); q.result.close(); }; }; })"
AVVISO = "() => [...document.querySelectorAll('#avvisi .avviso')].filter(x => /non salvat/.test(x.textContent)).length"
FERMO = "() => new Promise(r => { const c = new MessageChannel(); let n = 0; c.port1.onmessage = () => ++n > 40 ? r() : c.port2.postMessage(0); c.port2.postMessage(0); })"   # lascia finire le scritture vere senza muovere l'orologio

with sync_playwright() as p:
    b = p.chromium.launch()
    def apri(ctx=None):
        nuovo = ctx is None; ctx = ctx or b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 800}, locale='it-IT', service_workers='block'); pg = ctx.new_page(); pg.errs = []; pg.on('pageerror', lambda e: pg.errs.append(str(e)))
        pg.clock.install(); pg.goto(URL + 'index.html'); pg.wait_for_selector('.tabbar'); pg.clock.run_for(3000); pg.evaluate('Stato.scritto()'); return pg
    def avanti(pg, s):
        """L'orologio va avanti un secondo alla volta, e a ogni passo le scritture vere finiscono."""
        for _ in range(s): pg.clock.run_for(1000); pg.evaluate(FERMO)
    def resto(pg): return pg.evaluate('Stato.nonSalvati')
    def salvato(pg):
        """Niente più in attesa. A orologio fermo: finisce solo un tentativo già partito, nessun timer. Con la macchina carica i 40 giri di FERMO non bastavano (1 su 20)."""
        return pg.evaluate("() => new Promise(r => { const c = new MessageChannel(); let n = 0; c.port1.onmessage = () => !Stato.nonSalvati || ++n > 100000 ? r(Stato.nonSalvati) : c.port2.postMessage(0); c.port2.postMessage(0); })") == 0

    for n in (1, 2, 5, 8):
        pg = apri(); pg.evaluate(SPIA); pg.evaluate(MODIFICA, [['z%d' % i for i in range(n)], 'uno']); r = resto(pg); pg.evaluate('() => { __tent.length = 0; __pieno = false; }'); avanti(pg, 3)
        ok(r == n and salvato(pg) and pg.evaluate(DISCO, 'z%d' % (n - 1)) == 'uno', 'A %d fallite insieme: dopo 2 s riprova e le salva (restano %d)' % (n, resto(pg))); pg.context.close()

    pg = apri(); pg.evaluate(SPIA); pg.evaluate(MODIFICA, [['z1', 'z2', 'z3'], 'uno']); pg.evaluate('() => { __tent.length = 0; }'); t0 = pg.evaluate('Date.now()'); avanti(pg, 200)
    t = pg.evaluate('__tent'); d = [y - x for x, y in zip([0] + t, t)]; ok(len(d) == 6 and all(abs(x - y) <= 1 for x, y in zip(d, [2, 10, 20, 40, 60, 60])), 'B attese fra un tentativo e l\'altro: %s s' % d)
    n0 = len(t); avanti(pg, 30); pg.evaluate(MODIFICA, [['z4', 'z5', 'z6', 'z7'], 'uno']); pg.evaluate('() => { __tent = __tent.slice(0, %d); }' % n0); avanti(pg, 32); t = pg.evaluate('__tent')
    ok(len(t) == n0 + 1 and abs(t[-1] - t[-2] - 60) <= 2, 'B altre 4 fallite durante l\'attesa non la spostano (%s s)' % (t[-1] - t[-2]))
    pg.evaluate('() => { __pieno = false; }'); pg.locator('.avviso button', has_text='Riprova').click(); pg.evaluate(FERMO)
    ok(salvato(pg) and pg.evaluate(AVVISO) == 0, 'D «Riprova»: subito, senza aspettare i 60 s'); pg.evaluate('() => { __pieno = true; }'); pg.evaluate(MODIFICA, [['z8'], 'uno']); pg.evaluate('() => { __pieno = false; }'); avanti(pg, 3)
    ok(salvato(pg), 'D dopo un successo l\'attesa riparte da 2 s'); ok(not pg.errs, 'B-D nessun errore di pagina %s' % pg.errs[:2]); pg.context.close()

    pg = apri(); pg.evaluate(SPIA); pg.evaluate(MODIFICA, [['z1'], 'uno']); pg.evaluate('() => { __max = 0; __lento = 5000; __pieno = false; }'); avanti(pg, 3)
    for _ in range(3): pg.evaluate('() => { void Stato.ritenta(); }')
    avanti(pg, 4); m = pg.evaluate('__max'); avanti(pg, 8); ok(m == 1 and salvato(pg), 'C un tentativo lento e tre «Riprova»: mai due insieme (massimo %s)' % m)
    pg.evaluate('() => { __lento = 0; __pieno = true; }'); pg.evaluate(MODIFICA, [['z1'], 'due']); pg.evaluate('() => { __lento = 4000; __pieno = false; }'); avanti(pg, 3); pg.evaluate('() => { __lento = 0; __pieno = true; }'); pg.evaluate(MODIFICA, [['z2'], 'due']); pg.evaluate('() => { __pieno = false; }'); avanti(pg, 8)
    ok(salvato(pg) and pg.evaluate(DISCO, 'z2') == 'due', 'C una scrittura fallita mentre un tentativo è in corso non resta indietro'); pg.context.close()

    pg = apri(); pg.evaluate(SPIA); pg.evaluate(MODIFICA, [['z1'], 'uno']); a = pg.evaluate(AVVISO); pg.evaluate('() => { __pieno = false; }'); pg.evaluate(MODIFICA, [['z1'], 'due']); salvato(pg)
    ok(a == 1 and pg.evaluate(AVVISO) == 0 and pg.evaluate(DISCO, 'z1') == 'due' and pg.evaluate("localStorage.getItem('imc-non-salvati')") is None, 'E salvata di nuovo la stessa voce: l\'avviso e la copia d\'emergenza spariscono subito'); pg.context.close()

    # ---------- F: due schede ----------
    u = apri(); d = apri(u.context); u.evaluate(SPIA); u.evaluate(MODIFICA, [['z1'], 'vecchia']); d.evaluate("() => new Promise(r => setTimeout(r, 0)) && 0"); d.clock.run_for(2000); d.evaluate(MODIFICA, [['z1'], 'nuova']); u.evaluate('() => { __pieno = false; }'); avanti(u, 13)
    due = u.evaluate("Stato.tutti('appunto').filter(a => !a.deleted && /^vecchia/.test(a.titolo)).length")
    ok(salvato(u) and u.evaluate(DISCO, 'z1') == 'nuova' and due == 1, 'F la scheda che riprova non rimette la versione vecchia sopra quella dell\'altra, e la vecchia resta come copia a parte (%s, in attesa %s, copie %s)' % (u.evaluate(DISCO, 'z1'), resto(u), due))
    d.evaluate(SPIA); u.evaluate('() => { __pieno = true; }'); u.evaluate(MODIFICA, [['z-a'], 'dalla prima']); d.evaluate(MODIFICA, [['z-b'], 'dalla seconda']); c = u.context; u.close(); d.close(); r = apri(c); avanti(r, 3); salvato(r)
    ok([r.evaluate(DISCO, x) for x in ('z-a', 'z-b')] == ['dalla prima', 'dalla seconda'], 'F chiuse tutte e due a memoria piena: alla riapertura ci sono le modifiche di entrambe (%s)' % [r.evaluate(DISCO, x) for x in ('z-a', 'z-b')]); c.close()

    u = apri(); d = apri(u.context); u.evaluate(SPIA); d.evaluate(SPIA); d.evaluate(MODIFICA, [['z1'], 'prima versione']); u.clock.run_for(9000); u.evaluate(MODIFICA, [['z1'], 'ultima versione']); c = u.context; u.close()
    d.evaluate(MODIFICA, [['z2'], 'altro']); d.close(); r = apri(c); avanti(r, 3); salvato(r); v = [r.evaluate(DISCO, x) for x in ('z1', 'z2')]
    ok(v == ['ultima versione', 'altro'], 'F la stessa voce cambiata in tutte e due: chiusa quella più nuova, l\'altra non rimette la sua nella copia (%s)' % v); c.close()

    u = apri(); c = u.context; d = apri(c); e = apri(c); [x.evaluate(SPIA) for x in (u, d, e)]; [x.evaluate(MODIFICA, [['z-' + n], n]) for x, n in ((u, 'uno'), (d, 'due'), (e, 'tre'))]
    d.close(); u.evaluate('() => { __pieno = false; }'); avanti(u, 3); u.evaluate(MODIFICA, [['z-q'], 'quattro']); e.close(); u.close(); r = apri(c); avanti(r, 3); salvato(r); v = [r.evaluate(DISCO, x) for x in ('z-uno', 'z-due', 'z-tre', 'z-q')]
    ok(v == ['uno', 'due', 'tre', 'quattro'], 'F tre schede, una chiusa e una che riesce a salvare: alla riapertura c\'è tutto (%s)' % v); c.close()

    # ---------- I: chiusa durante un tentativo; copia d'emergenza rifiutata ----------
    pg = apri(); pg.evaluate(SPIA); pg.evaluate(MODIFICA, [['z1'], 'uno']); pg.evaluate('() => { __lento = 60000; __pieno = false; }'); avanti(pg, 3); vivi = pg.evaluate('__vivi'); c = pg.context; pg.close(run_before_unload=False); r = apri(c); avanti(r, 3); salvato(r)
    ok(vivi == 1 and r.evaluate(DISCO, 'z1') == 'uno', 'I chiusa mentre un tentativo è in corso: alla riapertura la modifica c\'è'); c.close()
    pg = apri(); pg.evaluate(SPIA); pg.evaluate(MODIFICA, [['z1'], 'uno'])
    pg.evaluate("() => { const v = Storage.prototype.setItem; Storage.prototype.setItem = function (k, x) { if (k === 'imc-non-salvati' && !window.__posto) throw new DOMException('piena', 'QuotaExceededError'); return v.call(this, k, x); }; }")
    pg.evaluate(MODIFICA, [['z2'], 'due']); prima = pg.evaluate("localStorage.getItem('imc-non-salvati') || ''"); a = pg.evaluate(AVVISO); pg.evaluate("() => { const e = document.createElement('p'); e.id = 'esito'; document.body.append(e); seSalvato(e, 'Salvato'); }"); pg.clock.run_for(500); pg.evaluate(FERMO); detto = pg.inner_text('#esito'); pg.evaluate('() => { __posto = true; }'); pg.evaluate(MODIFICA, [['z3'], 'tre']); c = pg.context; pg.close(); r = apri(c); avanti(r, 3); salvato(r); v = [r.evaluate(DISCO, x) for x in ('z1', 'z2', 'z3')]
    ok('"z1"' in prima and a == 1 and detto.startswith('Non ancora salvato') and v == ['uno', 'due', 'tre'], 'I copia rifiutata: quella di prima resta, l\'avviso c\'è, nessun «Salvato» («%s»), e appena c\'è posto entra tutto (%s)' % (detto, v)); c.close()

    # ---------- L: due schede che non si parlano (senza BroadcastChannel, o ferma in secondo piano): vince sempre la versione più recente ----------
    MUTE = """delete window.BroadcastChannel; window.__pieno = true; { const v = IDBObjectStore.prototype.put;
      IDBObjectStore.prototype.put = function (r, ...x) { if (window.__pieno && /^z/.test(String(r && r.id))) throw new DOMException('piena', 'QuotaExceededError'); return v.call(this, r, ...x); }; }"""
    for caso in ('la seconda riesce a salvare', 'la seconda salva un\'altra voce', 'la seconda non fa niente'):
        c = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 800}, locale='it-IT', service_workers='block'); c.add_init_script(MUTE)
        u = apri(c); u.evaluate(MODIFICA, [['z1'], 'v1']); d = apri(c); presa = resto(d); u.clock.run_for(9000); u.evaluate(MODIFICA, [['z1'], 'v2']); u.close()
        if 'riesce' in caso: d.evaluate('() => { __pieno = false; void Stato.ritenta(); }'); avanti(d, 2); salvato(d)
        elif 'altra' in caso: d.evaluate(MODIFICA, [['z9'], 'altro'])
        d.close(); c.add_init_script('window.__pieno = false;'); r = apri(c); avanti(r, 3); salvato(r); v = r.evaluate(DISCO, 'z1')
        ok(presa == 1 and v == 'v2', 'L %s: alla riapertura c\'è la versione più recente (%s)' % (caso, v)); c.close()
    c = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 800}, locale='it-IT', service_workers='block'); c.add_init_script(MUTE); VIS = "s => { Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => s }); Object.defineProperty(document, 'hidden', { configurable: true, get: () => s === 'hidden' }); document.dispatchEvent(new Event('visibilitychange')); }"
    u = apri(c); u.evaluate(MODIFICA, [['z1'], 'v1']); u.evaluate(VIS, 'hidden'); d = apri(c); d.clock.run_for(9000); d.evaluate('() => { __pieno = false; }'); d.evaluate(MODIFICA, [['z1'], 'v2']); d.evaluate(FERMO); m = d.evaluate(DISCO, 'z1')
    u.evaluate('() => { __pieno = false; }'); u.evaluate(VIS, 'visible'); avanti(u, 2); salvato(u); v = [u.evaluate(DISCO, 'z1'), u.evaluate("Stato.prendi('z1').titolo"), resto(u)]
    ok(m == 'v2' and v == ['v2', 'v2', 0], 'L al ritorno dal secondo piano non riscrive la sua versione vecchia sopra quella più recente (disco, schermo, in attesa: %s)' % v); c.close()

    c = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 800}, locale='it-IT', service_workers='block'); c.add_init_script(MUTE); u = apri(c); u.evaluate('() => { __pieno = false; }'); u.evaluate(MODIFICA, [['z1'], 'v0']); d = apri(c); u.clock.run_for(2000); u.evaluate('() => { __pieno = true; }'); u.evaluate(MODIFICA, [['z1'], 'v1'])
    d.clock.run_for(9000); d.evaluate("() => { __pieno = false; Stato.elimina('z1'); return Stato.scritto(); }"); d.evaluate(FERMO); u.evaluate('() => { __pieno = false; void Stato.ritenta(); }'); avanti(u, 2); salvato(u)
    v = u.evaluate("async () => { const r = await DB.uno('z1'), m = Stato.rec.get('z1'); return [!!(r && r.deleted), !!(m && m.deleted), Stato.nonSalvati]; }")
    ok(v == [True, True, 0], 'L cancellata in un\'altra scheda dopo la mia modifica: resta cancellata, sul disco e qui (%s)' % v); c.close()

    # ---------- H: ciò che si cancella non torna dalla copia d'emergenza di un'altra scheda ----------
    COPIA = "() => JSON.parse(localStorage.getItem('imc-non-salvati') || '[]').map(r => r.id)"
    for come, fai in (('i dati di un altro account tolti da qui', "() => Stato.togliLocale(['z-a'])"), ('tutti i dati cancellati', '() => Stato.svuotaLocale()')):
        u = apri(); u.evaluate(SPIA); u.evaluate(MODIFICA, [['z-a'], 'da cancellare']); c = u.context; testo = u.evaluate("() => { const t = localStorage.getItem('imc-non-salvati'); localStorage.removeItem('imc-non-salvati'); return t; }"); u.close()
        d = apri(c); d.evaluate("t => localStorage.setItem('imc-non-salvati', t)", testo); prima = d.evaluate(COPIA); d.evaluate(fai); resta = d.evaluate(COPIA); d.close(); r = apri(c); avanti(r, 3); salvato(r)   # la copia dell'altra scheda arriva mentre questa è già aperta
        ok(prima == ['z-a'] and resta == [] and r.evaluate(DISCO, 'z-a') is None, 'H %s: non tornano alla riapertura (copia prima %s, dopo %s)' % (come, prima, resta)); c.close()

    u = apri(); c = u.context; d = apri(c); u.evaluate(SPIA); u.evaluate(MODIFICA, [['z-a'], 'da cancellare']); d.evaluate('() => { window.__v = DB.svuota; DB.svuota = async p => { await __v(p); await new Promise(r => { window.__via = r; }); }; void Stato.svuotaLocale(); }')
    d.wait_for_function('() => !!window.__via'); u.evaluate('() => { __pieno = false; return Stato.ritenta(); }'); v = u.evaluate(DISCO, 'z-a'); d.evaluate('() => __via()'); ok(v is None, 'H dati cancellati da un\'altra scheda: questa non li riscrive con un nuovo tentativo (%s)' % v); c.close()

    # ---------- G: secondo piano ----------
    NASCOSTA = "s => { Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => s }); document.dispatchEvent(new Event('visibilitychange')); }"
    pg = apri(); pg.evaluate(SPIA); pg.evaluate(MODIFICA, [['z1', 'z2'], 'uno']); pg.evaluate(NASCOSTA, 'hidden'); avanti(pg, 40); n = len(pg.evaluate('__tent')); pg.evaluate('() => { __pieno = false; }'); pg.evaluate(NASCOSTA, 'visible'); pg.evaluate(FERMO)
    ok(salvato(pg), 'G tornando in primo piano riprova subito, senza finire l\'attesa (%d tentativi mentre era dietro)' % n)
    pg.evaluate('() => { __pieno = true; }'); pg.evaluate(MODIFICA, [['z3'], 'tre']); pg.evaluate(NASCOSTA, 'hidden'); c = pg.context; pg.close(); r = apri(c); avanti(r, 3); salvato(r)
    ok(r.evaluate(DISCO, 'z3') == 'tre' and salvato(r), 'G chiusa dal sistema mentre aspettava: alla riapertura la modifica c\'è'); c.close()
    b.close()
print('TUTTO OK' if not err else '%d ERRORI' % len(err)); raise SystemExit(1 if err else 0)
