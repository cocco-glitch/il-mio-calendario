"""Una registrazione non si perde fra dispositivo, Drive e appunto (25/12/2026, revisione 3.3.i).
- A «Aggiungi» o «Butta» mentre l'audio va su Drive: prima la copia buona su Drive diventava un file di 0 byte e quella di qui era già cancellata.
- B l'archivio non si legge, o si legge a metà: non parte niente, e la registrazione resta «solo su questo dispositivo». Prima 0 byte, e «salvata».
- C Drive riceve meno byte di quelli mandati: non è salvata, si rimanda sullo stesso file. D una registrazione segnata salvata ma mai misurata (le vecchie):
  si legge la misura su Drive. A 0 byte o più corta si rimanda sullo stesso file; uguale non si tocca; cestinata, eliminata o più lunga (27/12, R60: è un altro audio, non si tocca) si rifà accanto; misura illeggibile, si riprova più tardi; qui incompleta, niente.
- E un file che Drive rifiuta non ferma gli altri.
- F «Aggiungi» con la memoria piena, o a un appunto eliminato mentre si trascriveva: il testo non c'è, e lo dice; l'audio resta, e si trascrive in un altro appunto. Prima diceva «Trascrizione aggiunta» e cancellava l'audio.
- G appunto chiuso ma ancora lì, o memoria che si libera subito dopo: il testo c'è, e l'audio si cancella come sempre.
- H una finestra registra, o trascrive, e nell'altra si cancellano i dati, si esce, si cambia account o arriva «Scollega»: si ferma e lo dice, e la lezione continua. Prima la finestra che registrava si ricaricava e l'audio spariva.
- I audio rimasto solo in memoria (dispositivo pieno): «Esci e cancella» e il cambio di account lo contano. Prima si perdeva senza una domanda.
- M app chiusa nell'istante di «Fine»: la registrazione resta.
Limite dichiarato (F ed E, ok di B): se un'altra finestra comincia a registrare mentre qui si stanno già cancellando i dati, si ricarica e perde l'audio appena iniziato (misurati 0,4–2,7 s in 3 prove).
Drive finto con le sue misure, in pagina; microfono finto di Chromium; nessuna rete."""
import json, os, re
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, attendi_async, attesa, accedi
QUI = os.path.dirname(os.path.abspath(__file__)); srv, BASE = servi(os.path.join(QUI, '..', 'dist')); URL = ruolo_url(BASE + 'index.html', 'owner')
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
METTI = """([id, n, piu]) => dbAudio().then(d => new Promise(ok => { const t = d.transaction(['reg', 'pezzi'], 'readwrite'); for (let i = 0; i < n; i++) t.objectStore('pezzi').put(new Blob(['x'.repeat(1000)], { type: 'audio/webm' }), id + '|' + String(i).padStart(6, '0'));
  t.objectStore('reg').put({ id, nome: id, tipo: 'audio/webm', n, quando: '2026-12-25T08:00:00Z', ...piu }, id); t.oncomplete = () => { d.close(); ok(); }; }))"""
FINTO = re.search(r'FINTO = r"""(.*?)"""', open(os.path.join(QUI, 'copia_pdf_drive.py'), encoding='utf-8').read(), re.S).group(1)
# sopra il Drive finto, solo per gli audio: `__porta` ferma la richiesta della cartella, `__taglia` perde byte per strada, `__no` rifiuta un file, `__muto` non dà misure; le misure sono come quelle di Google, e l'impronta dei file caricati
DRIVE = """() => caricaChunk('lezioni-audio.js', () => typeof Lezioni !== 'undefined').then(() => Privacy.conProteggi()).then(() => { window.__file = { aud1: 2000 }; window.__inv = []; window.__taglia = 0; window.__no = ''; window.__muto = false; window.__porta = null;
  const c = Drive.sottocartella; Drive.sottocartella = async n => { if (__porta) await __porta; return c(n); }; const vera = window.fetch;
  window.fetch = async (u, o = {}) => { if (/files[/]generateIds/.test(String(u))) return new Response(JSON.stringify({ ids: ['nuovo' + (window.__ris = (window.__ris ?? -1) + 1)] }), { headers: { 'content-type': 'application/json' } }); const f = o.body?.get?.('file'), k = (String(u).match(/drive[/]v3[/]files[/]((?:aud|via|nuovo)[^?]*)/) || [])[1]; if (k && !f) return __muto ? new Response('{}', { status: 503 }) : /alt=media/.test(String(u)) && __file[k] > 0 ? new Response('x'.repeat(__file[k])) : k in __file ? new Response(JSON.stringify(__file[k] === 'cestino' ? { size: '3000', trashed: true } : { size: String(__file[k]), trashed: false, sha256Checksum: window.__sha?.[k] }), { headers: { 'content-type': 'application/json' } }) : new Response('{}', { status: 404 }); if (!f || !/^audio/.test(f.type)) return vera(u, o); const id = (String(u).match(/files[/]([^?]+)/) || [])[1] || JSON.parse(await o.body.get('metadata').text()).id; if (!id) throw new Error('audio creato senza id riservato'); if (id === __no) return new Response('{}', { status: 404 });
    const by = await f.arrayBuffer(), n = Math.max(0, by.byteLength - __taglia); __inv.push([id, n]); __file[id] = n; (window.__sha ||= {})[id] = Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', by.slice(0, n))), x => x.toString(16).padStart(2, '0')).join(''); return new Response(JSON.stringify({ id, name: 'x', size: String(n) }), { headers: { 'content-type': 'application/json' } }); }; })"""
SCHEDE = "() => dbAudio().then(d => new Promise(ok => { const q = d.transaction('reg').objectStore('reg').getAll(); q.onsuccess = () => { d.close(); ok(Object.fromEntries(q.result.map(r => [r.id, r]))); }; }))"
with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream'])
    def pagina():
        ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', service_workers='block'); pg = ctx.new_page(); pg.er = []; pg.on('pageerror', lambda e: pg.er.append(str(e))); ctx.route('**/*.google.com/**', lambda r: r.fulfill(status=200, content_type='application/javascript', body='// finto')); pg.add_init_script('window.__drive = ' + json.dumps({'files': {}, 'next': 1, 'log': []}) + ';' + FINTO)
        pg.goto(URL); pg.wait_for_selector('.tabbar'); accedi(pg); pg.wait_for_function("() => Drive.stato.sync === 'ok'", timeout=10000); pg.evaluate(DRIVE); return ctx, pg
    def fine(ctx, pg, n): ok(not pg.er, n + ' nessun errore di pagina %s' % pg.er[:2]); ctx.close()
    solo = lambda pg: pg.evaluate("() => Proteggi.soloQui().then(x => x.audio)")
    ctx, pg = pagina(); pg.evaluate(METTI, ['reg-1', 3, {'drive': 'aud1', 'driveN': 2}]); pg.evaluate("() => { window.__porta = new Promise(r => { window.__apri = r; }); window.__c = Proteggi.caricaAudio(); }")
    pg.evaluate("() => { window.__fatta = false; void Registrazioni.elimina('reg-1').then(() => { __fatta = true; }); }"); pg.evaluate("() => new Promise(r => setTimeout(r, 400))"); ok(not pg.evaluate('__fatta'), 'A la cancellazione aspetta il caricamento in corso')
    pg.evaluate("() => { __apri(); return __c; }"); pg.wait_for_function('() => __fatta'); f = pg.evaluate('__file'); ok(f['aud1'] == 3000, 'A su Drive resta l’audio intero (%s)' % f); ok(pg.evaluate(SCHEDE) == {}, 'A e poi da qui si cancella'); fine(ctx, pg, 'A')
    ctx, pg = pagina(); pg.evaluate(METTI, ['reg-1', 3, {'drive': 'aud1', 'driveN': 2}])
    for come, js in (('illeggibile', "throw new DOMException('x', 'UnknownError')"), ('letto a metà', "return g.call(this, IDBKeyRange.only('reg-1|000000'))")):
        pg.evaluate("js => { const g = window.__ga ||= IDBObjectStore.prototype.getAll, f = Function('g', js); IDBObjectStore.prototype.getAll = function (...a) { return this.name === 'pezzi' ? f.call(this, g) : g.apply(this, a); }; }", js); pg.evaluate("() => Proteggi.caricaAudio()"); ok(pg.evaluate('__file')['aud1'] == 2000 and solo(pg) == 1, 'B archivio %s: su Drive non cambia niente, e resta da salvare (%s)' % (come, pg.evaluate('__inv')))
    pg.evaluate("() => { IDBObjectStore.prototype.getAll = __ga; return Proteggi.caricaAudio(); }"); ok(pg.evaluate('__file')['aud1'] == 3000 and solo(pg) == 0, 'B tornato leggibile, si salva intero'); fine(ctx, pg, 'B')
    ctx, pg = pagina(); pg.evaluate(METTI, ['reg-1', 3, {'drive': 'aud1', 'driveN': 2}]); pg.evaluate("() => { __taglia = 500; return Proteggi.caricaAudio(); }"); ok(solo(pg) == 1, 'C arrivati %s byte su 3000: non è salvata' % pg.evaluate('__file')['aud1']); pg.evaluate("() => { __taglia = 0; return Proteggi.caricaAudio(); }"); ok(pg.evaluate('__file') == {'aud1': 3000} and solo(pg) == 0, 'C si rimanda, sullo stesso file (%s)' % pg.evaluate('__file')); fine(ctx, pg, 'C')
    for nome, su, inv, dopo in (('a 0 byte', 0, 1, 3000), ('più corta', 2999, 1, 3000), ('uguale', 3000, 0, 3000)):
        ctx, pg = pagina(); pg.evaluate(METTI, ['reg-1', 3, {'drive': 'aud1', 'driveN': 3}]); pg.evaluate("n => { __file.aud1 = n; }", su); a = solo(pg); pg.evaluate("() => Proteggi.caricaAudio()"); f = pg.evaluate('__file'); ok(a == 1 and f == {'aud1': dopo} and len(pg.evaluate('__inv')) == inv and solo(pg) == 0, 'D su Drive %s: %s (%s)' % (nome, 'si rimanda sullo stesso file' if inv else 'non si tocca', f)); pg.evaluate("() => Proteggi.caricaAudio()"); ok(len(pg.evaluate('__inv')) == inv, 'D %s: e poi basta' % nome); fine(ctx, pg, 'D ' + nome)
    for nome, js in (('nel cestino', "() => { __file.aud1 = 'cestino'; }"), ('eliminata', "() => { delete __file.aud1; }"), ('più lunga (R60: è un altro audio, e resta dov’è)', "() => { __file.aud1 = 3500; }")):
        ctx, pg = pagina(); pg.evaluate(METTI, ['reg-1', 3, {'drive': 'aud1', 'driveN': 3}]); pg.evaluate(js); pg.evaluate("() => Proteggi.caricaAudio()"); f = pg.evaluate('__file'); ok(f.get('nuovo0') == 3000 and f.get('aud1') in (None, 'cestino', 3500) and pg.evaluate(SCHEDE)['reg-1']['drive'] == 'nuovo0' and solo(pg) == 0, 'D su Drive %s: si rifà la copia (%s)' % (nome, f)); pg.evaluate("() => { __file.nuovo0 = 'cestino'; return Proteggi.caricaAudio(); }"); ok(len(pg.evaluate('__inv')) == 1, 'D %s: una volta sola, anche se si cestina la nuova' % nome); fine(ctx, pg, 'D ' + nome)
    ctx, pg = pagina(); pg.evaluate(METTI, ['reg-1', 3, {'drive': 'aud1', 'driveN': 3}]); pg.evaluate("() => { __muto = true; return Proteggi.caricaAudio(); }"); ok(pg.evaluate('__file') == {'aud1': 2000} and solo(pg) == 1, 'D misura che non si legge: niente cambia, resta da controllare'); pg.evaluate("() => { __muto = false; return Proteggi.caricaAudio(); }"); ok(pg.evaluate('__file') == {'aud1': 3000} and solo(pg) == 0, 'D e la volta dopo si sistema')
    pg.evaluate(METTI, ['reg-2', 2, {'n': 3, 'drive': 'aud2', 'driveN': 3}]); pg.evaluate("() => { __file.aud2 = 10; return Proteggi.caricaAudio(); }"); ok(pg.evaluate('__file')['aud2'] == 10 and solo(pg) == 1, 'D qui incompleta: su Drive non si tocca'); fine(ctx, pg, 'D misura')
    ctx, pg = pagina(); pg.evaluate("() => { __file.via = 1; }"); pg.evaluate(METTI, ['reg-1', 3, {'drive': 'via', 'driveN': 1}]); pg.evaluate(METTI, ['reg-2', 2, {}]); pg.evaluate("() => { __no = 'via'; return Proteggi.caricaAudio(); }"); s = pg.evaluate(SCHEDE); ok(s['reg-2'].get('drive') and solo(pg) == 1, 'E il file rifiutato non ferma l’altro (%s)' % pg.evaluate('__inv')); fine(ctx, pg, 'E')
    PIENA = "() => { window.__piena = true; const pu = IDBObjectStore.prototype.put; IDBObjectStore.prototype.put = function (...a) { if (__piena && this.transaction.db.name !== 'imc-audio') throw new DOMException('piena', 'QuotaExceededError'); return pu.apply(this, a); }; }"
    def lezione(caso):
        ctx, pg = pagina(); pg.evaluate("() => { Stato.salva({ id: 'ap-1', type: 'appunto', updatedAt: 0, titolo: 'Cellula', testo: 'Inizio' }); Stato.salva({ id: 'ap-2', type: 'appunto', updatedAt: 0, titolo: 'Altro', testo: 'Due' }); window.chiediDrive = () => {}; Spiega.pronta = async () => true; Spiega.chat = async () => ({}); IA.trascrivi = async () => ({ segments: [{ start: 0, end: 9, text: 'La membrana cellulare.' }] }); return Stato.scritto(); }")
        pg.evaluate(METTI, ['reg-1', 3, {}]); trascrivi(pg, 'ap-1')
        if caso != 'piena': pg.locator('.visore button').first.click(); pg.wait_for_function("() => !document.querySelector('.visore')")
        if caso == 'eliminato': pg.evaluate("() => Stato.elimina('ap-1')")
        if caso in ('piena', 'libera'): pg.evaluate(PIENA)
        pg.locator('.audio-pillola.pronta button').click(); pg.get_by_role('button', name='Aggiungi', exact=True).click()
        if caso == 'libera': pg.evaluate("() => new Promise(r => setTimeout(r, 800)).then(() => { __piena = false; })")
        return ctx, pg
    def trascrivi(pg, ap):
        pg.evaluate("id => apriAppunto(Stato.prendi(id))", ap); pg.wait_for_selector('.visore textarea', state='attached'); pg.evaluate("() => audioAppunto()"); pg.locator('.dialogo button', has_text='Registrazioni salvate').click(); pg.locator('.reg-riga').get_by_role('button', name='Trascrivi').click(); pg.locator('.audio-pillola.pronta').wait_for()
    AVV = "t => document.querySelector('#avvisi').textContent.includes(t)"; TESTO = "id => (Stato.tutti('appunto').find(a => a.id === id) || {}).testo || ''"
    def dice(pg, t):
        try: pg.wait_for_function(AVV, arg=t, timeout=9000); return True
        except Exception: return False
    for caso in ('piena', 'eliminato'):
        ctx, pg = lezione(caso); ok(dice(pg, 'Non ho potuto aggiungere il testo a questo appunto. L\'audio resta salvato: aprine un altro e tocca «') and dice(pg, 'Lezione audio».'), 'F %s: dice che il testo non è stato aggiunto (%s)' % (caso, pg.inner_text('#avvisi').replace('\n', ' ')[:120])); ok(not pg.evaluate(AVV, 'Trascrizione aggiunta'), 'F %s: e non «Trascrizione aggiunta»' % caso)
        ok('reg-1' in pg.evaluate(SCHEDE), 'F %s: l’audio resta' % caso)
        if caso == 'piena': pg.evaluate("() => { document.querySelectorAll('#avvisi .avviso').forEach(x => x.remove()); __piena = false; }"); pg.locator('.visore button').first.click(); pg.wait_for_function("() => !document.querySelector('.visore')"); ok(attesa(trascrivi, pg, 'ap-2'), 'F piena: da un altro appunto «Lezione audio» lo ritrova e lo trascrive')
        else:
            trascrivi(pg, 'ap-2'); pg.locator('.audio-pillola.pronta button').click(); pg.get_by_role('button', name='Aggiungi', exact=True).click(); ok(dice(pg, 'Trascrizione aggiunta') and 'membrana' in pg.evaluate(TESTO, 'ap-2'), 'F e si aggiunge a un altro appunto')
        fine(ctx, pg, 'F ' + caso)
    for caso in ('chiuso', 'libera'):
        ctx, pg = lezione(caso); ok(dice(pg, 'Trascrizione aggiunta') and 'membrana' in pg.evaluate(TESTO, 'ap-1'), 'G %s: il testo è nell’appunto' % caso); ok(attesa(lambda: attendi_async(pg, '() => (' + SCHEDE + ')().then(x => !Object.keys(x).length)', timeout=5000)), 'G %s: e l’audio si cancella' % caso); fine(ctx, pg, 'G ' + caso)
    AI = "() => { Spiega.pronta = async () => true; Spiega.chat = async () => ({}); IA.trascrivi = async () => { if (window.__attendi) await __attendi; if (window.__cade) throw new Error('Rete caduta'); return { segments: [{ start: 0, end: 9, text: 'La membrana cellulare.' }] }; }; }"
    CONTO = "() => { localStorage.setItem('imc-accLocale', JSON.stringify('a@x.it')); Drive.nonSpediti = () => 0; Drive.stato.email = 'a@x.it'; Drive.stato.sync = 'ok'; Drive.sincronizza = async () => { Drive.stato.sync = 'ok'; }; Drive.logout = () => {}; window.__sv = 0; const v = Privacy.svuotaAccount; Privacy.svuotaAccount = async (...a) => { __sv++; return v(...a); }; }"
    SU = "() => dbAudio().then(d => new Promise(ok => { const t = d.transaction('reg', 'readwrite'), r = t.objectStore('reg'), q = r.getAll(); q.onsuccess = () => q.result.forEach(x => r.put({ ...x, drive: 'aud1', driveN: x.n, mis: 9e9 }, x.id)); t.oncomplete = () => { d.close(); ok(); }; }))"
    def lezione_mic(prima=''):
        ctx, pg = pagina(); ctx.grant_permissions(['microphone']); pg.evaluate(AI); pg.evaluate(CONTO); pg.evaluate(prima or '() => 0'); pg.evaluate("() => { const M = window.MediaRecorder; window.MediaRecorder = class extends M { constructor(...a) { super(...a); window.__r = this; } }; lezioneAudio({ titolo: '', step: '', testo: '' }, () => {}); }"); pg.get_by_role('button', name='Registra ora').click()
        pg.wait_for_function("() => window.__r?.state === 'recording'"); pg.evaluate("() => new Promise(ok => { const t = performance.now(), g = () => performance.now() - t > 1200 ? (__r.addEventListener('dataavailable', () => setTimeout(ok, 200), { once: true }), __r.requestData()) : requestAnimationFrame(g); g(); })"); return ctx, pg
    FERMA = 'Una lezione audio è ancora in corso'
    for che in ('registra', 'trascrive'):
        ctx, pg = lezione_mic()
        if che == 'trascrive': pg.evaluate("() => { window.__attendi = new Promise(r => { window.__via = r; }); }"); pg.get_by_role('button', name='Fine e trascrivi').click(); pg.wait_for_selector('.audio-pillola.lavora')
        pg.evaluate(SU); p2 = ctx.new_page(); p2.goto(URL); p2.wait_for_selector('.tabbar'); p2.evaluate("() => Privacy.conProteggi()"); p2.evaluate(CONTO); p2.evaluate("() => document.querySelectorAll('#avvisi .avviso').forEach(x => x.remove())")
        e = p2.evaluate("() => Privacy.primaDiUnire('b@y.it').then(() => 'passa', e => e.message)"); ok(FERMA in e, 'H %s di là, cambio di account: si ferma (%s)' % (che, e[:90]))
        for n, js in (('Esci e cancella', "() => { void Privacy.esci(true); }"), ('Cancella i dati', "() => { void caricaChunk('backup.js', () => typeof Backup !== 'undefined').then(() => Backup.cancellaQui()); }")):
            p2.evaluate("() => document.querySelectorAll('#avvisi .avviso').forEach(x => x.remove())"); p2.evaluate(js); ok(dice(p2, FERMA) and not p2.locator('.dialogo').count(), 'H %s di là, «%s»: si ferma e lo dice' % (che, n)); p2.keyboard.press('Escape')
        e = p2.evaluate("() => Privacy.conAltrui().then(() => Altrui.scollega('', ''))"); ok(e == 'la registrazione in corso', 'H %s di là, «Salva e scollega»: aspetta (%s)' % (che, e))
        s = pg.evaluate(SCHEDE); ok(p2.evaluate('() => window.__sv') == 0 and len(s) == 1 and (pg.evaluate("() => window.__r?.state") == 'recording' if che == 'registra' else pg.locator('.audio-pillola.lavora').count() == 1), 'H %s: niente cancellato, di là si va avanti' % che)
        fine(ctx, pg, 'H ' + che)
    ctx, pg = lezione_mic(); pg.evaluate("() => { window.__cade = 1; const p = IDBObjectStore.prototype.put; IDBObjectStore.prototype.put = function (...a) { const r = p.apply(this, a), t = this.transaction; if (window.__no2 && this.name === 'pezzi') r.addEventListener('success', () => t.abort()); return r; }; window.__no2 = true; }"); pg.get_by_role('button', name='Fine e trascrivi').click(); pg.locator('.audio-pillola.errore', has_text='solo in memoria').wait_for(timeout=9000); pg.evaluate(SU)
    # R49: qui le copie su Drive sono finte (SU mette solo il segno), quindi è finto anche il controllo che ci siano davvero: quello lo prova copie_vere.py
    e = pg.evaluate("() => Privacy.primaDiUnire('b@y.it').then(() => 'passa', e => e.message)"); ok('1 registrazione audio' in e, 'I solo in memoria, cambio di account: si ferma (%s)' % e[:110])
    pg.evaluate("async () => { await Privacy.conAltrui(); CopieVere.sicure = async () => true; void Privacy.esci(true); }"); ok(attesa(lambda: pg.locator('.dialogo', has_text='1 registrazione audio').wait_for(timeout=6000)), 'I «Esci e cancella» chiede, e dice che cosa si perde'); ok(pg.evaluate('() => window.__sv') == 0 and pg.locator('.audio-pillola.errore').count() == 1, 'I niente cancellato, l’audio si può ancora scaricare'); fine(ctx, pg, 'I')
    ctx, pg = lezione_mic(); pg.evaluate("() => { __r.requestData = () => {}; document.querySelector('.audio-fine').click(); location.reload(); }"); pg.wait_for_function("() => typeof window.__r === 'undefined' && !!document.querySelector('.tabbar')"); s = pg.evaluate(SCHEDE); ok(len(s) == 1 and list(s.values())[0]['n'] >= 1, 'M app chiusa nell’istante di «Fine»: la registrazione c’è (%s)' % [x['n'] for x in s.values()]); fine(ctx, pg, 'M')
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else '%d FALLITI' % len(err)); raise SystemExit(1 if err else 0)
