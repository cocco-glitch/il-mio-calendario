"""Una registrazione non si perde fra dispositivo, Drive e appunto (25/12/2026, revisione 3.3.i).
- A «Aggiungi» o «Butta» mentre l'audio va su Drive: prima la copia buona su Drive diventava un file di 0 byte e quella di qui era già cancellata.
- B l'archivio non si legge, o si legge a metà: non parte niente, e la registrazione resta «solo su questo dispositivo». Prima 0 byte, e «salvata».
- C Drive riceve meno byte di quelli mandati: non è salvata, si rimanda sullo stesso file. D una registrazione segnata salvata ma mai misurata (le vecchie):
  si legge la misura su Drive. A 0 byte o più corta si rimanda sullo stesso file; uguale o più lunga non si tocca; cestinata o eliminata si rifà; misura illeggibile, si riprova più tardi; qui incompleta, niente.
- E un file che Drive rifiuta non ferma gli altri.
- F «Aggiungi» con la memoria piena, o a un appunto eliminato mentre si trascriveva: il testo non c'è, e lo dice; l'audio resta, e si trascrive in un altro appunto. Prima diceva «Trascrizione aggiunta» e cancellava l'audio.
- G appunto chiuso ma ancora lì, o memoria che si libera subito dopo: il testo c'è, e l'audio si cancella come sempre.
Drive finto con le sue misure, in pagina; nessuna rete."""
import json, os, re
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, attendi_async, attesa
QUI = os.path.dirname(os.path.abspath(__file__)); srv, BASE = servi(os.path.join(QUI, '..', 'dist')); URL = ruolo_url(BASE + 'index.html', 'owner')
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
METTI = """([id, n, piu]) => dbAudio().then(d => new Promise(ok => { const t = d.transaction(['reg', 'pezzi'], 'readwrite'); for (let i = 0; i < n; i++) t.objectStore('pezzi').put(new Blob(['x'.repeat(1000)], { type: 'audio/webm' }), id + '|' + String(i).padStart(6, '0'));
  t.objectStore('reg').put({ id, nome: id, tipo: 'audio/webm', n, quando: '2026-12-25T08:00:00Z', ...piu }, id); t.oncomplete = () => { d.close(); ok(); }; }))"""
FINTO = re.search(r'FINTO = r"""(.*?)"""', open(os.path.join(QUI, 'copia_pdf_drive.py'), encoding='utf-8').read(), re.S).group(1)
# sopra il Drive finto, solo per gli audio: `__porta` ferma la richiesta della cartella, `__taglia` perde byte per strada, `__no` rifiuta un file, `__muto` non dà misure; le misure sono come quelle di Google
DRIVE = """() => caricaChunk('lezioni-audio.js', () => typeof Lezioni !== 'undefined').then(() => Privacy.conProteggi()).then(() => { window.__file = { aud1: 2000 }; window.__inv = []; window.__taglia = 0; window.__no = ''; window.__muto = false; window.__porta = null;
  const c = Drive.sottocartella; Drive.sottocartella = async n => { if (__porta) await __porta; return c(n); }; const vera = window.fetch;
  window.fetch = async (u, o = {}) => { const f = o.body?.get?.('file'), k = (String(u).match(/drive[/]v3[/]files[/]((?:aud|via|nuovo)[^?]*)/) || [])[1]; if (k && !f) return __muto ? new Response('{}', { status: 503 }) : k in __file ? new Response(JSON.stringify(__file[k] === 'cestino' ? { size: '3000', trashed: true } : { size: String(__file[k]), trashed: false }), { headers: { 'content-type': 'application/json' } }) : new Response('{}', { status: 404 }); if (!f || !/^audio/.test(f.type)) return vera(u, o); const id = (String(u).match(/files[/]([^?]+)/) || [])[1] || 'nuovo' + __inv.length; if (id === __no) return new Response('{}', { status: 404 });
    const n = Math.max(0, (await f.arrayBuffer()).byteLength - __taglia); __inv.push([id, n]); __file[id] = n; return new Response(JSON.stringify({ id, name: 'x', size: String(n) }), { headers: { 'content-type': 'application/json' } }); }; })"""
SCHEDE = "() => dbAudio().then(d => new Promise(ok => { const q = d.transaction('reg').objectStore('reg').getAll(); q.onsuccess = () => { d.close(); ok(Object.fromEntries(q.result.map(r => [r.id, r]))); }; }))"
with sync_playwright() as p:
    b = p.chromium.launch()
    def pagina():
        ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', service_workers='block'); pg = ctx.new_page(); pg.er = []; pg.on('pageerror', lambda e: pg.er.append(str(e))); ctx.route('**/*.google.com/**', lambda r: r.fulfill(status=200, content_type='application/javascript', body='// finto')); pg.add_init_script('window.__drive = ' + json.dumps({'files': {}, 'next': 1, 'log': []}) + ';' + FINTO)
        pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.evaluate("new Promise(r => setTimeout(() => { Drive.login(); r(); }, 300))"); pg.wait_for_function("() => Drive.stato.sync === 'ok'", timeout=10000); pg.evaluate(DRIVE); return ctx, pg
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
    for nome, su, inv, dopo in (('a 0 byte', 0, 1, 3000), ('più corta', 2999, 1, 3000), ('uguale', 3000, 0, 3000), ('più lunga', 3500, 0, 3500)):
        ctx, pg = pagina(); pg.evaluate(METTI, ['reg-1', 3, {'drive': 'aud1', 'driveN': 3}]); pg.evaluate("n => { __file.aud1 = n; }", su); a = solo(pg); pg.evaluate("() => Proteggi.caricaAudio()"); f = pg.evaluate('__file'); ok(a == 1 and f == {'aud1': dopo} and len(pg.evaluate('__inv')) == inv and solo(pg) == 0, 'D su Drive %s: %s (%s)' % (nome, 'si rimanda sullo stesso file' if inv else 'non si tocca', f)); pg.evaluate("() => Proteggi.caricaAudio()"); ok(len(pg.evaluate('__inv')) == inv, 'D %s: e poi basta' % nome); fine(ctx, pg, 'D ' + nome)
    for nome, js in (('nel cestino', "() => { __file.aud1 = 'cestino'; }"), ('eliminata', "() => { delete __file.aud1; }")):
        ctx, pg = pagina(); pg.evaluate(METTI, ['reg-1', 3, {'drive': 'aud1', 'driveN': 3}]); pg.evaluate(js); pg.evaluate("() => Proteggi.caricaAudio()"); f = pg.evaluate('__file'); ok(f.get('nuovo0') == 3000 and pg.evaluate(SCHEDE)['reg-1']['drive'] == 'nuovo0' and solo(pg) == 0, 'D su Drive %s: si rifà la copia (%s)' % (nome, f)); fine(ctx, pg, 'D ' + nome)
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
        pg.evaluate("id => apriAppunto(Stato.prendi(id))", ap); pg.wait_for_selector('.visore textarea', state='attached'); pg.evaluate("() => audioAppunto()"); pg.locator('.dialogo button', has_text='Trascrivi «').click(); pg.locator('.audio-pillola.pronta').wait_for()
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
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else '%d FALLITI' % len(err)); raise SystemExit(1 if err else 0)
