"""«Registrazioni salvate (N)» in «🎙 Lezione audio» (25/12/2026, revisione 3.3.i, punti 7 e 8; schizzo approvato dall'utente).
- A quattro lezioni: il menu ha una voce sola col numero; l'elenco le mostra tutte, dalla più recente, con l'appunto d'origine (le vecchie: «Lezione» e la data), ora, durata, parti e dove sta la copia.
- B «Butta» toglie solo quella, dopo la conferma che dice se è solo qui; «Annulla» non toglie niente; tolta l'ultima, il foglio si chiude.
- C «Trascrivi» prende quella giusta. D buttata o presa da un'altra finestra mentre l'elenco è aperto: non si tocca, e l'elenco si aggiorna.
- E «Scarica»: sul telefono foglio «Condividi» con l'audio intero; se rifiuta, lo scarico normale; se lo chiudi, niente. Sul computer lo scarico. Audio illeggibile: lo dice, mai un file vuoto.
- F senza chiave Groq (anche con Drive che non risponde): si registra lo stesso, l'elenco c'è, niente «Trascrivi»; «Inserisci la chiave» la chiede lì, e poi «Trascrivi» compare. Con la sola chiave Claude è uguale.
- G registrando da un appunto la registrazione ne tiene il nome e la durata vera.
- I testo già nell'appunto, l'audio aspetta la copia su Drive: lo dice, niente «Trascrivi» (non si aggiunge due volte), «Butta» avverte che è l'unica copia.
- H tasti da 44 px, niente fuori dallo schermo a 320, 360 e 1180 px, chiaro e scuro; il foglio scorre fino all'ultima riga.
Prima: solo le due più recenti, «Butta» le cancellava tutte, e senza chiave erano irraggiungibili. Microfono, condivisione e trascrizione finti; nessuna rete."""
import os, re
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, attesa, attendi_async
QUI = os.path.dirname(os.path.abspath(__file__)); srv, BASE = servi(os.path.join(QUI, '..', 'dist')); URL = ruolo_url(BASE + 'index.html', 'owner')
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
METTI = """l => dbAudio().then(d => new Promise(ok => { const t = d.transaction(['reg', 'pezzi'], 'readwrite'); for (const [id, n, piu] of l) { for (let i = 0; i < n; i++) t.objectStore('pezzi').put(new Blob([id + '.'], { type: 'audio/mp4' }), id + '|' + String(i).padStart(6, '0'));
  t.objectStore('reg').put({ id, nome: 'Lezione ' + piu.quando.slice(8, 10) + '/12/2026', tipo: 'audio/mp4', n, ...piu }, id); } t.oncomplete = () => { d.close(); ok(); }; }))"""
QUATTRO = [['reg-1', 42, {'quando': '2026-12-22T08:05:00Z', 'app': 'Sinapsi', 'drive': 'a', 'driveN': 42, 'mis': 9}], ['reg-2', 3, {'quando': '2026-12-23T13:30:00Z', 'ms': 6900000}],
  ['reg-3', 200, {'quando': '2026-12-24T10:00:00Z', 'app': 'Plesso brachiale', 'drive': 'b', 'driveN': 200, 'mis': 9}], ['reg-3b', 88, {'quando': '2026-12-24T10:40:00Z', 'app': 'Plesso brachiale', 'lez': 'reg-3', 'drive': 'c', 'driveN': 88, 'mis': 9}],
  ['reg-4', 372, {'quando': '2026-12-25T08:15:00Z', 'app': 'La membrana cellulare', 'drive': 'd', 'driveN': 371, 'mis': 9}]]
APRI = "t => caricaChunk('lezioni-audio.js', () => typeof Lezioni !== 'undefined').then(() => { void lezioneAudioUI({ titolo: t, step: '', testo: '' }, () => {}); })"
FINTI = """() => { window.__tr = []; Spiega.pronta = async () => true; Spiega.chat = async () => ({ dubbi: [], termini: [], correzioni: [] }); IA.trascrivi = async b => { __tr.push((await b.text()).slice(0, 6)); return { segments: [{ start: 0, end: 9, text: 'La membrana.', avg_logprob: -0.1 }] }; }; }"""
CI = "() => dbAudio().then(d => new Promise(ok => { const t = d.transaction(['reg', 'pezzi']), a = t.objectStore('reg').getAllKeys(), z = t.objectStore('pezzi').count(); t.oncomplete = () => { d.close(); ok([a.result.join(), z.result]); }; }))"
RIGHE = "() => [...document.querySelectorAll('.reg-riga')].map(x => x.innerText.split('\\n').filter(Boolean))"
with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream'])
    def pagina(dati=QUATTRO, finti=True, w=360, tema='light', **k):
        ctx = b.new_context(bypass_csp=True, viewport={'width': w, 'height': 740}, locale='it-IT', timezone_id='Europe/Rome', color_scheme=tema, service_workers='block', permissions=['microphone'], reduced_motion='reduce', **k); pg = ctx.new_page(); pg.er = []; pg.on('pageerror', lambda e: pg.er.append(str(e)))
        pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.evaluate(METTI, dati)
        if finti: pg.evaluate(FINTI)
        return ctx, pg
    def elenco(pg, n): pg.evaluate(APRI, ''); pg.locator('.dialogo button', has_text='Registrazioni salvate (%d)' % n).click(); pg.locator('.reg-riga').first.wait_for()
    def tasto(pg, riga, nome): pg.locator('.reg-riga', has_text=riga).get_by_role('button', name=nome).click()
    def quante(pg, n): pg.wait_for_function("n => document.querySelectorAll('.reg-riga').length === n", arg=n)
    def fine(ctx, pg, n): ok(not pg.er, n + ' nessun errore di pagina %s' % pg.er[:2]); ctx.close()

    ctx, pg = pagina(); pg.evaluate(APRI, ''); pg.locator('.dialogo button').first.wait_for(); v = pg.locator('.dialogo button').all_inner_texts(); ok([x for x in v if 'salvat' in x or 'Butta' in x or 'Trascrivi' in x] == ['Registrazioni salvate (4)'], 'A il menu: una voce, col numero (%s)' % v); pg.keyboard.press('Escape')
    elenco(pg, 4); r = pg.evaluate(RIGHE); ok([x[0] for x in r] == ['La membrana cellulare', 'Plesso brachiale', 'Lezione 23/12/2026', 'Sinapsi'], 'A tutte, dalla più recente (%s)' % [x[0] for x in r])
    ok([x[1] for x in r] == ['ven 25 dic, 9:15 · 1 h 2 min', 'gio 24 dic, 11:00 · 48 min · 2 parti', 'mer 23 dic, 14:30 · 1 h 55 min', 'mar 22 dic, 9:05 · 7 min'], 'A ora, durata e parti (%s)' % [x[1] for x in r])
    ok([x[2] for x in r] == ['Solo su questo dispositivo', 'Copia anche su Drive', 'Solo su questo dispositivo', 'Copia anche su Drive'], 'A dove sta: cresciuta dopo la copia = solo qui (%s)' % [x[2] for x in r]); ok(all(x[3:] == ['Trascrivi', 'Scarica', 'Butta'] for x in r), 'A tre tasti per riga')

    tutto = pg.evaluate(CI); tasto(pg, 'Lezione 23', 'Butta'); d = pg.locator('dialog .dialogo').last; d.wait_for(); t = d.inner_text(); ok('Buttare «Lezione 23/12/2026»?' in t and 'È solo su questo dispositivo: non si recupera.' in t, 'B solo qui: lo dice (%s)' % t.replace('\n', ' ')); d.get_by_role('button', name='Annulla').click(); ok(pg.evaluate(CI) == tutto, 'B «Annulla» non toglie niente')
    tasto(pg, 'Plesso', 'Butta'); t = d.inner_text(); ok('Da qui si cancella; la copia su Drive resta.' in t, 'B copia su Drive: lo dice (%s)' % t.replace('\n', ' ')); d.get_by_role('button', name='Butta').click(); quante(pg, 3); ok(pg.evaluate(CI) == ['reg-1,reg-2,reg-4', 417], 'B tolta solo quella, con tutte le sue parti (%s)' % pg.evaluate(CI)); ok(pg.locator('.foglio-titolo').inner_text() == 'Registrazioni salvate (3)', 'B il numero nel titolo segue')
    for k, n in (('Lezione 23', 2), ('Sinapsi', 1), ('La membrana', 0)):
        tasto(pg, k, 'Butta'); pg.locator('dialog .dialogo').last.get_by_role('button', name='Butta').click(); quante(pg, n)
    pg.wait_for_selector('.foglio-sfondo', state='detached'); ok(pg.evaluate(CI) == ['', 0], 'B tolta l’ultima, il foglio si chiude'); fine(ctx, pg, 'B')

    ctx, pg = pagina([['reg-1', 6, {'quando': '2026-12-25T08:15:00Z', 'app': 'Sinapsi', 'agg': True}], ['reg-2', 6, {'quando': '2026-12-24T08:15:00Z', 'app': 'Midollo'}]]); elenco(pg, 2); r = pg.evaluate(RIGHE)
    ok(r[0][2:] == ['Testo già nell’appunto. Si toglie da qui quando la copia è su Drive.', 'Scarica', 'Butta'], 'I chi aspetta la copia lo dice, senza «Trascrivi» (%s)' % r[0][2:]); ok(r[1][2:] == ['Solo su questo dispositivo', 'Trascrivi', 'Scarica', 'Butta'], 'I l’altra è come sempre (%s)' % r[1][2:])
    pg.keyboard.press('Escape'); pg.evaluate("() => Stato.salva({ ...imp(), audioSuDrive: false })"); elenco(pg, 2); ok(pg.evaluate(RIGHE)[0][2] == 'Testo già nell’appunto. Solo su questo dispositivo.', 'I col caricamento spento (%s)' % pg.evaluate(RIGHE)[0][2])
    tasto(pg, 'Sinapsi', 'Butta'); d = pg.locator('dialog .dialogo').last; d.wait_for(); t = d.inner_text(); ok('Il testo è già nell’appunto. L’audio è solo su questo dispositivo: non si recupera.' in t, 'I «Butta» avverte che è l’unica copia (%s)' % t.replace('\n', ' ')); d.get_by_role('button', name='Butta').click(); quante(pg, 1); ok(pg.evaluate(CI) == ['reg-2', 6], 'I e toglie solo quella'); fine(ctx, pg, 'I')

    ctx, pg = pagina(); elenco(pg, 4); tasto(pg, 'Sinapsi', 'Trascrivi'); pg.locator('.audio-pillola.pronta').wait_for(); ok(pg.evaluate("() => [...new Set(__tr)]") == ['reg-1.'] and not pg.locator('.foglio-sfondo').count(), 'C trascrive quella toccata, e il foglio si chiude (%s)' % pg.evaluate('__tr')); ok(pg.evaluate(CI)[0].count('reg') == 5, 'C e resta salvata finché non la aggiungi'); fine(ctx, pg, 'C')

    ctx, pg = pagina(); elenco(pg, 4); p2 = ctx.new_page(); p2.goto(URL); p2.wait_for_selector('.tabbar'); p2.evaluate("() => caricaChunk('lezioni-audio.js', () => typeof Lezioni !== 'undefined').then(() => { occupa('reg-2'); return Registrazioni.elimina('reg-1'); })"); attendi_async(p2, "() => navigator.locks.query().then(q => q.held.some(x => x.name === 'imc-reg-2'))")
    tasto(pg, 'Lezione 23', 'Butta'); pg.locator('dialog .dialogo').last.get_by_role('button', name='Butta').click(); quante(pg, 2); ok('reg-2' in pg.evaluate(CI)[0], 'D «Butta» su una che l’altra finestra sta trascrivendo: resta (%s)' % pg.evaluate(CI)); ok('Audio buttato' not in pg.inner_text('#avvisi'), 'D e non dice di averla buttata'); fine(ctx, pg, 'D')
    ctx, pg = pagina(); elenco(pg, 4); pg.evaluate("() => Registrazioni.elimina('reg-1')"); tasto(pg, 'Sinapsi', 'Trascrivi'); quante(pg, 3); ok(pg.evaluate('__tr') == [], 'D «Trascrivi» su una già buttata: non parte, e l’elenco si aggiorna'); fine(ctx, pg, 'D')

    COND = "come => { window.__sh = []; navigator.canShare = () => true; navigator.share = async o => { __sh.push(await Promise.all(o.files.map(async f => [f.name, f.type, await f.text()]))); if (come) throw new DOMException('x', come); }; window.__giu = []; HTMLAnchorElement.prototype.click = function () { __giu.push(this.download); }; }"
    intero = lambda pg, i=0: pg.evaluate("i => __sh[0][i][2].length", i)
    for come, giu in (('', 0), ('AbortError', 0), ('NotAllowedError', 1)):
        ctx, pg = pagina(has_touch=True, is_mobile=True); pg.evaluate(COND, come); elenco(pg, 4); tasto(pg, 'Sinapsi', 'Scarica'); pg.wait_for_function("n => __sh.length === 1 && __giu.length === n", arg=giu); ok(pg.evaluate("() => __sh[0].map(x => x.slice(0, 2))") == [['Sinapsi.mp4', 'audio/mp4']] and intero(pg) == 42 * 6, 'E telefono, «Condividi» %s: audio intero (%d byte), scarichi %s' % (come or 'accettato', intero(pg), pg.evaluate('__giu')))
        if not come: tasto(pg, 'Plesso', 'Scarica'); pg.wait_for_function("() => __sh.length === 2"); ok(pg.evaluate("() => __sh[1].map(x => x[0])") == ['Plesso brachiale · parte 1.mp4', 'Plesso brachiale · parte 2.mp4'], 'E due parti: due file col loro numero')
        fine(ctx, pg, 'E')
    ctx, pg = pagina(); elenco(pg, 4)
    with pg.expect_download() as dl: tasto(pg, 'Sinapsi', 'Scarica')
    ok(dl.value.suggested_filename == 'Sinapsi.mp4' and os.path.getsize(dl.value.path()) == 42 * 6, 'E computer: file scaricato intero (%s)' % dl.value.suggested_filename)
    pg.evaluate(COND, ''); pg.evaluate("() => { const g = IDBObjectStore.prototype.getAll; IDBObjectStore.prototype.getAll = function (...a) { if (this.name === 'pezzi') throw new DOMException('x', 'UnknownError'); return g.apply(this, a); }; }"); tasto(pg, 'Sinapsi', 'Scarica'); pg.wait_for_function("() => document.querySelector('#avvisi').textContent.includes('Non riesco a leggere questa registrazione')"); ok(pg.evaluate("() => __giu.length + __sh.length") == 0, 'E audio illeggibile: lo dice, nessun file vuoto'); fine(ctx, pg, 'E')

    # 26/12 (6g.1.bp): una lettura annullata una volta da «Trascrivi». Prima: pillola d'errore con un audio vuoto, e il suo «Scarica» dava un file da 0 byte
    ctx, pg = pagina(); elenco(pg, 4); pg.evaluate("() => { let n = 1; const g = IDBObjectStore.prototype.getAll; IDBObjectStore.prototype.getAll = function (...a) { const r = g.apply(this, a), t = this.transaction; if (this.name === 'pezzi' && n-- > 0) queueMicrotask(() => t.abort()); return r; }; }")
    tasto(pg, 'Sinapsi', 'Trascrivi'); ok(attesa(pg.wait_for_function, "() => document.querySelector('#avvisi').textContent.includes('Non riesco a leggere questa registrazione')", timeout=8000) and not pg.locator('.audio-pillola').count() and pg.evaluate('__tr') == [], 'E «Trascrivi» che non legge l’audio: lo dice, niente pillola con un audio vuoto')
    elenco(pg, 4); tasto(pg, 'Sinapsi', 'Trascrivi'); ok(attesa(pg.locator('.audio-pillola.pronta').wait_for, timeout=8000), 'E e riprovando si trascrive: non è rimasta occupata'); fine(ctx, pg, 'E')

    for nome, js in (('senza chiave', "() => { Spiega.pronta = async () => false; }"), ('Drive che non risponde', "() => { Spiega.pronta = () => new Promise(() => 0); }"), ('solo la chiave Claude', "() => { Spiega.pronta = async () => true; Object.defineProperty(IA, 'claude', { get: () => true, configurable: true }); }")):
        ctx, pg = pagina(finti=False); pg.evaluate(js); pg.evaluate(APRI, 'Cellula'); pg.locator('.dialogo').wait_for(timeout=8000); ok('Senza la chiave Groq puoi registrare' in pg.inner_text('.dialogo'), 'F %s: il menu lo dice' % nome); pg.locator('.dialogo button', has_text='Registrazioni salvate (4)').click(); pg.locator('.reg-riga').first.wait_for(timeout=8000)
        r = pg.evaluate(RIGHE); ok(all(x[3:] == ['Scarica', 'Butta'] for x in r) and len(r) == 4, 'F %s: elenco con «Scarica» e «Butta» (%s)' % (nome, r[0][3:]))
        if nome == 'senza chiave':
            pg.get_by_role('button', name='Inserisci la chiave').click(); pg.locator('.chiave-ai input').fill('gsk_' + 'a' * 52); pg.evaluate("() => { Spiega.pronta = async () => !!IA.chiave('groq'); }"); pg.get_by_role('button', name='Salva chiave Groq').click(); ok(attesa(pg.locator('.reg-riga').first.get_by_role('button', name='Trascrivi').wait_for, timeout=10000), 'F messa la chiave lì, «Trascrivi» compare')
        fine(ctx, pg, 'F')
    ctx, pg = pagina([], finti=False); pg.evaluate("() => { Spiega.pronta = async () => false; }"); pg.evaluate(APRI, 'Cellula'); ok(pg.locator('.dialogo button', has_text='Registrazioni salvate').count() == 0, 'F senza registrazioni la voce non c’è'); pg.get_by_role('button', name='Registra ora').click(); pg.locator('.audio-pillola').wait_for()
    pg.wait_for_function("() => document.querySelector('.audio-orologio').textContent >= '0:03'"); pg.get_by_role('button', name='Fine e trascrivi').click(); pg.locator('.audio-pillola.errore').wait_for(); t = pg.inner_text('.audio-pillola'); ok('Manca la chiave Groq' in t and 'resta salvato' in t, 'F registrata senza chiave: resta salvata (%s)' % t.replace('\n', ' ')[:110])
    s = pg.evaluate("() => Registrazioni.elenco()"); ok(len(s) == 1 and s[0]['app'] == 'Cellula' and 2500 < s[0]['ms'] < 9000, 'G tiene l’appunto e la durata vera (%s, %s ms)' % (s[0].get('app'), s[0].get('ms'))); pg.locator('.audio-pillola').get_by_role('button', name='Chiudi').click(); pg.evaluate("() => { window.__r = []; }"); elenco(pg, 1); ok(pg.evaluate(RIGHE)[0][0] == 'Cellula', 'G e l’elenco mostra il suo nome'); fine(ctx, pg, 'G')

    MIS = "() => { const f = document.querySelector('.foglio').getBoundingClientRect(); return [document.documentElement.scrollWidth <= innerWidth, Math.min(...[...document.querySelectorAll('.reg-riga button')].map(x => x.getBoundingClientRect().height)), [...document.querySelectorAll('.reg-riga *')].every(x => { const r = x.getBoundingClientRect(); return !r.width || r.left >= f.left && r.right <= f.right; }), [...document.querySelectorAll('.reg-riga > div')].every(d => new Set([...d.children].map(x => Math.round(x.getBoundingClientRect().top))).size === 1)]; }"
    tanti = QUATTRO + [['reg-%d' % k, 6, {'quando': '2026-12-%02dT09:00:00Z' % k, 'app': 'Fisiologia del sistema nervoso autonomo e dei riflessi viscerali %d' % k}] for k in range(10, 19)]
    for w in (320, 360, 1180):
        for tema in ('light', 'dark'):
            ctx, pg = pagina(tanti, w=w, tema=tema); elenco(pg, 13); m = pg.evaluate(MIS); ok(m[0] and m[1] >= 44 and m[2] and m[3], 'H %d px %s: tasti alti %s, su una riga, niente fuori %s' % (w, tema, m[1], m)); u = pg.locator('.reg-riga').last.get_by_role('button', name='Butta'); u.scroll_into_view_if_needed(); ok(u.evaluate("x => { const r = x.getBoundingClientRect(); return x.contains(document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2)); }"), 'H %d px %s: si arriva all’ultima di 13' % (w, tema))
            fine(ctx, pg, 'H')
    b.close()
srv.shutdown()
print('\nTUTTO OK' if not err else '\nFALLITI: %d\n%s' % (len(err), '\n'.join(err)))
raise SystemExit(1 if err else 0)
