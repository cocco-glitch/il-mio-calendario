"""27/12/2026 (trovato da G): «Ripristina tutto» copriva le modifiche fatte dopo il backup, e ne faceva una copia automatica solo da 20 elementi in su: un appunto solo, riscritto dopo, spariva.
Dai comandi veri (Esporta, Importa, Copie automatiche), 360 px, dati inventati IT ed EN, rete chiusa.
- R1 un elemento coperto: la copia di prima c'è, l'esito dice dove, e da lì il testo torna; R2 se non si copre niente nessuna copia e nessuna frase; gli orari interni delle impostazioni e i tutorial visti non contano;
- R3 le copie dei ripristini non buttano fuori quelle del giorno né quelle delle unioni; di una serie di tentativi resta anche la prima; R4 memoria piena: si chiede prima di coprire, «Annulla» non cambia niente;
- R5 ciò che arriva mentre si fa la copia è nella copia; R6 le risposte ai quiz date dopo restano, e il foglio lo dice; R7 «Unisci» e «Solo mancanti» come prima. Uso: python3 test/ripristina_copia.py"""
import json, os
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url
srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); err = []
def ok(c, m, dato=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → %s' % (dato,)))
    if not c: err.append(m)
DOVE = 'Com’era prima: in «Copie automatiche».'
PRONTI = "async () => { document.querySelectorAll('.aiuto, .avviso').forEach(x => x.remove()); await caricaChunk('unione.js', () => typeof Riepilogo !== 'undefined'); await caricaChunk('backup.js', () => typeof Backup !== 'undefined'); }"
COPIE = "() => CopieLocali.elenco().then(l => l.map(c => c.tipo))"

with sync_playwright() as p:
    b = p.chromium.launch()
    for L, TIT, PRIMA, DOPO in (('it', 'Ciclo di Krebs', 'Otto reazioni.', 'Otto reazioni, nella matrice.'), ('en', 'Contract law', 'Offer and acceptance.', 'Offer, acceptance and consideration.')):
        def nuova():
            x = b.new_context(viewport={'width': 360, 'height': 780}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome', reduced_motion='reduce'); chiudi_rete(x, forza=True); pg = x.new_page(); pg.on('pageerror', lambda e: err.append('pageerror ' + str(e)))
            pg.goto(ruolo_url(BASE + 'index.html', 'ospite')); pg.wait_for_selector('.tabbar'); pg.evaluate(PRONTI)
            pg.evaluate("""async ([t, s]) => { await Stato.salva({ id: 'a1', type: 'appunto', titolo: t, testo: s, updatedAt: 0 }); for (let i = 0; i < 25; i++) await Stato.salva({ id: 'e' + i, type: 'task', titolo: 'T' + i, priorita: 0, fatto: false, updatedAt: 0 }); await Stato.salva({ id: 'sq-1', type: 'statq', q: 'q1', c: { d1: [1, 1] }, updatedAt: 0 }); }""", [TIT, PRIMA])
            with pg.expect_download() as dl: pg.evaluate("() => { void Backup.esporta(); }")
            return pg, open(dl.value.path(), encoding='utf8').read()
        def scegli(pg, t, come='Ripristina tutto'):
            pg.evaluate("() => document.querySelectorAll('.avviso').forEach(x => x.remove())"); pg.evaluate("t => { window.__f = 0; Backup.importa([new File([t], 'b.json', { type: 'application/json' })]).then(() => { window.__f = 1; }); }", t); pg.get_by_role('button', name=come).wait_for(); foglio = pg.locator('dialog[open], .foglio').last.inner_text(); pg.get_by_role('button', name=come).click(); return foglio
        def esito(pg): pg.wait_for_function('() => window.__f', timeout=15000); return pg.locator('#avvisi').inner_text().replace('\n', ' ')
        testo = lambda pg: pg.evaluate("() => Stato.prendi('a1').testo"); scrivi = lambda pg, s: pg.evaluate("s => Stato.salva({ ...Stato.prendi('a1'), testo: s })", s)
        pg, t = nuova(); scrivi(pg, DOPO); foglio = scegli(pg, t); e = esito(pg); c = pg.evaluate(COPIE)
        ok(testo(pg) == PRIMA and c == ['ripristino'] and DOVE in e and '1 aggiornato' in e, L + ', R1 un appunto solo coperto: copia fatta e detta', [c, e])
        ok('risposte ai quiz' in foglio and 'riporta ogni elemento' not in foglio and 'telefono nuovo' in foglio, L + ', R6 il foglio dice che cosa resta, e che cosa scegliere su un telefono nuovo', foglio[-500:])
        ok(pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth"), L + ', a 360 px niente esce dal bordo')
        pg.evaluate("() => { void Backup.copie(); }"); r = pg.locator('.riga-copia', has_text='prima di un ripristino'); r.first.wait_for()   # l'elenco si legge dall'archivio: il foglio arriva dopo
        ok(r.count() == 1, L + ', R1 la copia è nell’elenco, col suo nome', pg.locator('.riga-copia').all_inner_texts()); r.get_by_role('button', name='Ripristina…').click(); pg.get_by_role('button', name='Ripristina tutto').click(); pg.wait_for_function("s => Stato.prendi('a1').testo === s", arg=DOPO); ok(testo(pg) == DOPO, L + ', R1 dalla copia il testo di prima torna')
        pg.context.close()
        # R2
        pg, t = nuova(); scegli(pg, t); e = esito(pg); ok('0 aggiornati' in e and 'Copie' not in e and pg.evaluate(COPIE) == [], L + ', R2 niente da coprire: nessuna copia', e)
        pg.evaluate("async () => { const k = imp().tema; await Stato.salva({ ...imp(), tema: 'scuro' }); await Stato.salva({ ...imp(), tema: k, aiutiVisti: ['zz'] }); }"); scegli(pg, t); e = esito(pg)
        ok('0 aggiornati' in e and pg.evaluate(COPIE) == [], L + ', R2 impostazioni con gli stessi valori: 0 aggiornati', e)
        pg.evaluate("() => Stato.salva({ ...imp(), tema: 'scuro' })"); scegli(pg, t); e = esito(pg); ok('1 aggiornato' in e and DOVE in e, L + ', R2 un’impostazione cambiata davvero conta', e); pg.context.close()
        # R3
        pg, t = nuova(); pg.evaluate("async () => { await CopieLocali.giornaliera(); for (let i = 0; i < 3; i++) { CopieLocali.primaDiUnire(JSON.stringify(Stato.esportaTutto()), 5); await new Promise(k => setTimeout(k, 60)); } }")
        for i in range(6): scrivi(pg, DOPO + ' ' + str(i)); scegli(pg, t); esito(pg)
        l = pg.evaluate("async () => { const o = []; for (const c of await CopieLocali.elenco()) o.push([c.tipo, (await CopieLocali.leggi(c.k)).find(r => r.id === 'a1')?.testo.slice(-1)]); return o; }"); n = [x[0] for x in l]
        ok(n.count('giorno') == 1 and n.count('unione') == 3 and [x[1] for x in l if x[0] == 'ripristino'] == ['5', '4', '3', '0'], L + ', R3 sei ripristini di fila: restano gli ultimi tre e il primo, le altre copie non si toccano', l); pg.context.close()
        # R4
        pg, t = nuova(); scrivi(pg, DOPO); pg.evaluate("() => { window.__put = IDBObjectStore.prototype.put; IDBObjectStore.prototype.put = function (v, ...a) { if (this.name === 'copie') throw new DOMException('pieno', 'QuotaExceededError'); return window.__put.call(this, v, ...a); }; }")
        scegli(pg, t); a = pg.get_by_role('button', name='Ripristina lo stesso')
        try: a.wait_for(timeout=5000); c = True
        except Exception: c = False
        ok(c and testo(pg) == DOPO, L + ', R4 copia non riuscita: chiede prima di coprire', testo(pg))
        if c:
            pg.get_by_role('button', name='Annulla').last.click(); esito(pg); ok(testo(pg) == DOPO, L + ', R4 «Annulla»: niente cambia', testo(pg))
            scegli(pg, t); a.click(); e = esito(pg); ok(testo(pg) == PRIMA and 'Copie automatiche' not in e, L + ', R4 «Ripristina lo stesso»: ripristina e non promette la copia', e)
        pg.context.close()
        # R4b: la copia risulta scritta ma si rilegge diversa
        pg, t = nuova(); scrivi(pg, DOPO); pg.evaluate("() => { const v = window.DecompressionStream; window.DecompressionStream = function (f) { throw new Error('copia rovinata'); }; }"); scegli(pg, t)
        try: a = pg.get_by_role('button', name='Ripristina lo stesso'); a.wait_for(timeout=5000); c = True
        except Exception: c = False
        ok(c and testo(pg) == DOPO, L + ', R4 copia scritta ma illeggibile: chiede prima di coprire', testo(pg))
        ok(pg.get_by_text('forse la memoria del dispositivo è piena').count() == 1, L + ', R4 la causa non è certa, e la domanda non la dà per certa'); pg.context.close()
        # R5
        pg, t = nuova(); scrivi(pg, DOPO); pg.evaluate("s => { const v = CopieLocali.primaDiUnire; let n = 0; const C = CompressionStream; window.CompressionStream = function (f) { if (!n++) void Stato.salva({ ...Stato.prendi('e1'), titolo: s }); return new C(f); }; }", TIT); scegli(pg, t); esito(pg)
        c = pg.evaluate("async () => { const c = (await CopieLocali.elenco()).filter(c => c.tipo === 'ripristino'); return [c.length, c[0] && (await CopieLocali.leggi(c[0].k)).find(r => r.id === 'e1')?.titolo, Stato.prendi('e1').titolo]; }"); ok(c == [1, TIT, 'T1'], L + ', R5 cambiato mentre si fa la copia: è nella copia', c); pg.context.close()
        # R8 una foto aggiunta all'appunto dopo il backup: la copia ha solo il riferimento, la foto resta nell'archivio del dispositivo e si rivede
        pg, t = nuova(); rif = pg.evaluate("async s => { const c = document.createElement('canvas'); c.width = c.height = 40; c.getContext('2d').fillRect(5, 5, 9, 9); const r = await Allegati.metti(c.toDataURL('image/png')); await Stato.salva({ ...Stato.prendi('a1'), testo: s + '\\n![f](' + r + ')' }); return r; }", DOPO); scegli(pg, t); esito(pg)
        l = pg.evaluate("async () => { const c = (await CopieLocali.elenco())[0], r = c && await CopieLocali.leggi(c.k); return r ? JSON.stringify(r).includes('data:image') : null; }"); pg.evaluate("() => { void Backup.copie(); }"); r = pg.locator('.riga-copia', has_text='prima di un ripristino')
        r.get_by_role('button', name='Ripristina…').click(); pg.get_by_role('button', name='Ripristina tutto').click(); pg.wait_for_function("r => Stato.prendi('a1').testo.includes(r)", arg=rif)
        c = pg.evaluate("async r => [Stato.prendi('a1').testo.includes(r), /^data:|^blob:/.test(await Allegati.risolvi(r))]", rif); ok(l is False and c == [True, True], L + ', R8 la foto non è nella copia, ma è ancora sul dispositivo e torna con l’appunto', [l, c]); pg.context.close()
        # R7
        pg, t = nuova(); scrivi(pg, DOPO); scegli(pg, t, 'Unisci'); e1 = esito(pg); scegli(pg, t, 'Solo mancanti o eliminati'); e2 = esito(pg); ok(testo(pg) == DOPO and pg.evaluate(COPIE) == [] and 'Copie' not in e1 + e2, L + ', R7 «Unisci» e «Solo mancanti» non coprono e non fanno copie', [e1, e2]); pg.context.close()
    b.close()
srv.shutdown(); print('\nTUTTO OK' if not err else '\nFALLITI: %d' % len(err)); raise SystemExit(1 if err else 0)
