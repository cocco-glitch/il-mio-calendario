"""24/12/2026 (trovati da D, già online): i dati cancellati da questo dispositivo non tornano da un'altra scheda rimasta aperta.
Una scheda con una modifica in attesa (memoria piena), o che semplicemente salvava, riscriveva un dato appena tolto da un'altra: dopo un cambio
account tornava un dato dell'account di prima. Con BroadcastChannel era già così per togliLocale, senza anche per «Cancella i dati».
Per ogni caso, con e senza BroadcastChannel:
- A «Cancella i dati» con una modifica in attesa altrove. B togliLocale (record di un altro account), idem: le altre modifiche in attesa restano.
- C dopo «Cancella i dati» l'altra scheda salva normalmente o riscrive la copia d'emergenza: non torna niente.
- D dopo, la scheda che ha cancellato e una nuova salvano come sempre; anche un record con lo stesso id di uno tolto.
- F mentre si cancella, anche una scheda aperta in mezzo.
- E verso opposto: ciò che si scrive DOPO la cancellazione (nuovo account, backup, ritorno all'account di prima, memoria piena) resta sempre; un segno illeggibile o sparito non cancella niente.
Build vera in Chromium, dati inventati; simulato il disco che rifiuta (transazioni di scrittura annullate).
Uso: python3 test/dati_cancellati.py"""
import os
from playwright.sync_api import sync_playwright
from comune import attesa, guardia, servi
srv, URL = servi(); err = []
fatti = [0]
def ok(c, m):
    fatti[0] += 1
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
ROTTO = """{ const v = IDBDatabase.prototype.transaction; IDBDatabase.prototype.transaction = function (...a) { const t = v.apply(this, a); if (window.__rotto && a[1] === 'readwrite' && [].concat(a[0]).includes('records')) t.abort(); return t; }; }"""
FERMA = "addEventListener('storage', e => { if (window.__ferma) e.stopImmediatePropagation(); }, true); if (window.BroadcastChannel) { const d = Object.getOwnPropertyDescriptor(BroadcastChannel.prototype, 'onmessage'); Object.defineProperty(BroadcastChannel.prototype, 'onmessage', { set(f) { d.set.call(this, e => { if (!window.__ferma) f(e); }); } }); }"   # scheda ferma in secondo piano: gli avvisi non arrivano
MUTO = "Object.defineProperty(window, 'BroadcastChannel', { value: undefined });"
SALVA = "([id, t]) => { void Stato.salva({ id, type: 'task', updatedAt: 0, fatto: false, titolo: t }, true); return Stato.scritto(); }"
DISCO = "() => new Promise(ok => { const q = indexedDB.open('il-mio-calendario'); q.onsuccess = () => { const g = q.result.transaction('records').objectStore('records').getAllKeys(); g.onsuccess = () => { ok(g.result.filter(x => /^z-/.test(x)).sort()); q.result.close(); }; }; })"
VISTI = "() => Array.from(Stato.rec.keys()).filter(x => /^z-/.test(x)).sort()"

with sync_playwright() as p:
    b = p.chromium.launch()
    for canale in (True, False):
        n = 'con il canale' if canale else 'senza canale'
        def due():
            for k in b.contexts:   # le schede della prova di prima se ne vanno anche loro: lasciate aperte, rallentano fino a far scadere le attese (24/12)
                for x in k.pages:
                    if x.url != 'about:blank': via(x)
            c = b.new_context(viewport={'width': 360, 'height': 800}, locale='it-IT', service_workers='block'); c.add_init_script(ROTTO); c.add_init_script(FERMA)
            if not canale: c.add_init_script(MUTO)
            return c, apri(c), apri(c)
        def apri(c):
            pg = c.new_page(); pg.goto(URL + 'index.html'); pg.wait_for_selector('.tabbar'); pg.wait_for_function('() => Stato.rec.size > 0'); return guardia(pg)
        def via(pg):
            """La scheda se ne va. Non con close(): in CI (24/12, run 51503768823) quella di Playwright è rimasta appesa 60 s. Causa non trovata: non riprodotta in 2.400 chiusure di pagine finte che si
            ricaricano e 485 di pagine bloccate in pagehide (mai oltre 0,55 s), né in 78 giri di questo test. goto scarica la pagina allo stesso modo (pagehide, connessioni al disco chiuse) e ha un tempo massimo."""
            for _ in range(5):   # se si sta ricaricando da sé, la sua ricarica interrompe il goto: si riprova dopo
                if attesa(pg.goto, 'about:blank', timeout=10000): return
                attesa(pg.wait_for_load_state, 'load', timeout=5000)
            raise RuntimeError('la scheda non se ne va: %s (%s)' % (pg.url, attesa.errore))
        def account(pg, e): pg.evaluate("e => localStorage.setItem('imc-email', JSON.stringify(e))", e)
        def attende(pg, id, t='vecchio account'):
            pg.evaluate('() => { window.__rotto = true; }'); pg.evaluate(SALVA, [id, t]); return pg.evaluate('Stato.nonSalvati')   # il disco di questa scheda resta rotto fino a ritenta(): se no il suo ritentativo da sé poteva salvare PRIMA della cancellazione, e il controllo non provava niente (24/12)
        def ritenta(pg): sicuro(pg, '() => { window.__rotto = false; return Stato.ritenta(); }')
        def sicuro(pg, js, *a):
            """L'altra scheda può ricaricarsi in mezzo: è ciò che deve fare."""
            return attesa(pg.evaluate, js, *a)
        def dopo(c, *pagine):
            for x in pagine: via(x)
            r = apri(c); r.evaluate('Stato.scritto()'); return r.evaluate(DISCO), r.evaluate(VISTI)

        c, a, d = due(); q = attende(d, 'z-1'); a.evaluate('Stato.svuotaLocale()'); ritenta(d); v = dopo(c, a, d)
        ok(q == 1 and v == ([], []), 'A %s: «Cancella i dati», la modifica in attesa altrove non torna (disco e schermo %s)' % (n, v))

        c, a, d = due(); account(d, 'altro@prova.it'); attende(d, 'z-1'); account(d, 'mio@prova.it'); q = attende(d, 'z-mia', 'del mio account'); a.evaluate("Stato.togliLocale(['z-1'])"); ritenta(d); v = dopo(c, a, d)
        ok(q == 2 and v == (['z-mia'], ['z-mia']), 'B %s: tolto un record di un altro account, non torna; l\'altra modifica in attesa si salva (%s)' % (n, v))

        c, a, d = due(); account(d, 'altro@prova.it'); attende(d, 'z-1'); account(d, 'mio@prova.it'); a.evaluate("Stato.togliLocale(['z-1'])"); sicuro(d, "() => { window.__rotto = true; void Stato.salva({ id: 'z-2', type: 'task', updatedAt: 0, fatto: false, titolo: 'altro' }, true); return Stato.scritto(); }"); v = dopo(c, a, d)
        ok(v == (['z-2'], ['z-2']), 'C %s: la copia d\'emergenza riscritta dopo non lo rimette (%s)' % (n, v))

        for come, js in (('salvataggio', "Stato.salva(r, true)"), ('salvataggio atomico (quiz)', "Stato.atomico(() => Stato.salva(r, true))")):
            c, a, d = due(); d.evaluate('() => { window.__ferma = window.__vecchia = true; }'); a.evaluate('Stato.svuotaLocale()')
            sicuro(d, "() => { if (!window.__vecchia) return; const r = { id: 'z-1', type: 'task', updatedAt: 0, fatto: false, titolo: 'vecchio account' }; void %s; return Stato.scritto(); }" % js); v = a.evaluate(DISCO)
            ricaricata = attesa(d.wait_for_function, '() => !window.__vecchia && typeof Stato !== "undefined" && Stato.rec.size > 0', timeout=8000)
            ok(v == [] and ricaricata and a.evaluate(DISCO) == [] and a.evaluate(VISTI) == [], 'C %s: %s da una scheda rimasta indietro dopo «Cancella i dati»: niente sul disco, e si ricarica (%s)' % (n, come, v))

        c, a, d = due(); a.evaluate("Stato.togliLocale(['z-1'])"); a.evaluate(SALVA, ['z-1', 'nuovo']); a.evaluate('Stato.svuotaLocale()'); a.evaluate(SALVA, ['z-1', 'nuovo']); a.evaluate(SALVA, ['z-3', 'nuovo']); via(d); e = apri(c); e.evaluate(SALVA, ['z-4', 'nuovo']); v = dopo(c, a, e)
        ok(v == (['z-1', 'z-3', 'z-4'],) * 2, 'D %s: dopo la cancellazione si salva come sempre, qui e in una scheda nuova (%s)' % (n, v))

        c, a, d = due(); q = attende(d, 'z-1'); a.evaluate('() => { const v = DB.svuota; DB.svuota = async p => { await v(p); await new Promise(r => { window.__via = r; }); }; window.__fine = Stato.svuotaLocale(); }'); a.wait_for_function('() => !!window.__via')
        ritenta(d); sicuro(d, '() => new Promise(r => setTimeout(r, 400))'); ritenta(d); nel = a.evaluate(DISCO); e = apri(c); a.evaluate('() => { __via(); return __fine; }'); v = dopo(c, a, d, e)
        ok(q == 1 and nel == [] and v == ([], []), 'F %s: a cancellazione in corso l\'altra scheda non riscrive, nemmeno dalla copia; una aperta in mezzo neanche (%s, poi %s)' % (n, nel, v))

        c, a, d = due(); attende(d, 'z-1'); a.evaluate(SALVA, ['z-8', 'sul disco']); a.evaluate("() => localStorage.setItem('imc-svuotato', JSON.stringify({ t: Date.now(), corso: true }))"); via(a); via(d); e = apri(c)   # chi cancellava è morto prima di cancellare
        e.evaluate('() => { window.__vecchia = true; }'); r = attesa(e.wait_for_function, '() => !window.__vecchia && typeof Stato !== "undefined" && Stato.rec.size > 0', timeout=9000); e.evaluate('Stato.scritto()'); e.evaluate(SALVA, ['z-9', 'dopo']); v = dopo(c, e)
        ok(r and v == (['z-1', 'z-8', 'z-9'],) * 2, 'F %s: chi cancellava muore a metà: dopo 5 s si riparte, senza perdere niente (%s)' % (n, v))

        # Verso opposto: ciò che si scrive DOPO la cancellazione, o che non si può giudicare, non si butta mai
        def tolto():
            c, a, d = due(); account(d, 'altro@prova.it'); attende(d, 'z-1'); d.evaluate('() => { window.__ferma = true; }'); account(d, 'mio@prova.it'); a.evaluate("Stato.togliLocale(['z-1'])"); return c, a, d
        TIT = "() => Stato.rec.get('z-1')?.titolo || ''"; ALTRO = "{ id: 'z-1', type: 'task', updatedAt: 5, fatto: false, titolo: 'dal backup', acc: 'altro@prova.it' }"
        for come, fai, atteso in (
            ('il nuovo account crea un record con lo stesso id', lambda a: a.evaluate(SALVA, ['z-1', 'nuovo']), 'nuovo'),
            ('si ripristina un backup con quel record', lambda a: a.evaluate("() => { Stato.unisci([%s], 'ripristina'); return Stato.scritto(); }" % ALTRO), 'dal backup'),
            ('lo stesso, a memoria piena', lambda a: a.evaluate("() => { window.__rotto = true; Stato.unisci([%s], 'ripristina'); return Stato.scritto(); }" % ALTRO), 'dal backup'),
            ('si torna all\'account di prima', lambda a: (account(a, 'altro@prova.it'), a.evaluate(SALVA, ['z-1', 'di nuovo suo'])), 'di nuovo suo'),
        ):
            c, a, d = tolto(); fai(a); d.evaluate('() => { window.__ferma = false; }'); ritenta(d); via(a); via(d); r = apri(c); r.evaluate('Stato.scritto()'); v = r.evaluate(DISCO), r.evaluate(TIT)
            ok(v == (['z-1'], atteso), 'E %s: %s: resta (%s)' % (n, come, v))
        c, a, d = due(); a.evaluate("Stato.togliLocale(['z-1'])"); d.evaluate("() => { const g = Storage.prototype.getItem; Storage.prototype.getItem = function (k) { if (k === 'imc-svuotato') throw new Error('vietato'); return g.call(this, k); }; }"); d.evaluate(SALVA, ['z-5', 'mio']); d.evaluate("Stato.atomico(() => Stato.salva({ id: 'z-6', type: 'task', updatedAt: 0, fatto: false, titolo: 'mio' }, true))"); v = dopo(c, a, d)
        ok(v == (['z-5', 'z-6'],) * 2, 'E %s: il segno non si legge: si salva come sempre (%s)' % (n, v))
        c, a, d = due(); a.evaluate('Stato.svuotaLocale()'); a.evaluate("() => localStorage.removeItem('imc-svuotato')"); a.evaluate(SALVA, ['z-7', 'nuovo']); v = dopo(c, a, d)
        ok(v == (['z-7'],) * 2, 'E %s: il segno è sparito dalla memoria: si salva come sempre (%s)' % (n, v))
    # i contesti restano aperti fino a qui e il processo finisce senza chiuderli: l'esito è già deciso, nessuna chiusura lo può fermare
    if fatti[0] != 28: err.append('controlli'); print(' FAIL controlli fatti: %d invece di 28' % fatti[0])
    print('TUTTO OK' if not err else '%d ERRORI' % len(err), flush=True); os._exit(1 if err else 0)
