"""Una registrazione in aula non si perde in silenzio (24/12/2026).
- A memoria del dispositivo piena e poi libera: i blocchi non salvati si riscrivono, in ordine, e il file si ascolta intero. Prima restava un buco.
- B memoria piena fino alla fine e trascrizione caduta: non dice più «l'audio resta salvato», e «Scarica» dà l'audio intero.
- C Groq si ferma a metà (limite o rete): «Riprova» riparte dalla parte che manca, anche dopo aver chiuso l'app.
- D una registrazione già su Drive che cresce resta legata allo stesso file (prima un doppione a ogni sincronizzazione).
- E a registrazione aperta non si esce, non si cambia account e non si cancellano i dati; se l'archivio sparisce lo stesso, il resto non finisce nei dati nuovi.
Microfono finto di Chromium; Groq e memoria piena simulati in pagina."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url
srv, BASE = servi(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); URL = ruolo_url(BASE + 'index.html', 'owner')
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
SPIA = """(() => { const M = window.MediaRecorder; window.__rec = []; window.MediaRecorder = class extends M { constructor(...a) { super(...a); __rec.push(this); } };
  const p = IDBObjectStore.prototype.put; window.__piena = false; IDBObjectStore.prototype.put = function (...a) { if (window.__piena && this.name === 'pezzi') { const t = this.transaction, r = p.apply(this, a); try { Object.defineProperty(t, 'error', { value: new DOMException('piena', 'QuotaExceededError') }); } catch (e) { console.warn(e); } r.addEventListener('success', () => t.abort()); return r; } return p.apply(this, a); }; })()"""
FINTI = """() => caricaChunk('lezioni-audio.js', () => typeof Lezioni !== 'undefined').then(() => { Spiega.pronta = async () => true; Spiega.chat = async () => ({ dubbi: [], termini: [], correzioni: [] }); window.__tr = [];
  IA.trascrivi = async (b, o) => { __tr.push(o.nome); if (window.__cade === __tr.length) throw Object.assign(new Error('Limite gratuito di Groq raggiunto (audio): riprova verso le 5.'), { transitorio: true }); return { segments: [{ start: 9, end: 12, text: 'Testo ' + o.nome + '.', avg_logprob: -.1 }] }; }; })"""
APRI = "() => { lezioneAudio({ titolo: '', step: '', testo: '' }, () => {}); }"
ARCH = """() => dbAudio().then(d => new Promise(ok => { const t = d.transaction(['reg', 'pezzi']), q = t.objectStore('reg').getAll(), k = t.objectStore('pezzi').getAll(); t.oncomplete = () => ok([q.result, k.result]); })).then(async ([r, p]) => { const c = new AudioContext(); let s = 0; try { s = p.length ? (await c.decodeAudioData(await new Blob(p).arrayBuffer())).duration : 0; } catch (e) { s = -1; } await c.close(); return { n: r.map(x => x.n), blocchi: p.length, s, drive: r.map(x => x.drive || '') }; })"""
def pagina(b):
    ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', service_workers='block', permissions=['microphone'], accept_downloads=True); ctx.add_init_script(SPIA)
    pg = ctx.new_page(); pg.er = []; pg.on('pageerror', lambda e: pg.er.append(str(e))); pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.evaluate(FINTI); return ctx, pg
def tocca(pg, n): pg.get_by_role('button', name=n).click()
def secondi(pg, s): pg.wait_for_function("t => performance.now() > t", arg=pg.evaluate('performance.now()') + s * 1000)
def reg(pg): pg.evaluate(APRI); tocca(pg, 'Registra ora'); pg.wait_for_function("() => __rec.at(-1)?.state === 'recording'"); secondi(pg, 2); blocco(pg)
def blocco(pg): pg.evaluate("() => new Promise(ok => { __rec.at(-1).addEventListener('dataavailable', () => ok(), { once: true }); __rec.at(-1).requestData(); })"); pg.evaluate("() => new Promise(r => setTimeout(r, 150))")
def fine(ctx, pg, n): ok(not pg.er, n + ' nessun errore di pagina %s' % pg.er[:2]); ctx.close()
def aspetta(pg, js, m):
    try: pg.wait_for_function(js, timeout=8000); si = True
    except Exception as e: si = False; print('      ', str(e)[:60], pg.evaluate("() => [...document.querySelectorAll('.audio-pillola')].map(x => x.textContent)"))
    ok(si, m)
with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream'])
    ctx, pg = pagina(b); reg(pg); pg.evaluate("() => { __piena = true; }"); secondi(pg, 2); blocco(pg); secondi(pg, 1); blocco(pg); v = pg.evaluate(ARCH); ok(v['blocchi'] == 1, 'A memoria piena: su disco solo il primo blocco (%s)' % v)
    ok('Non riesco a salvare' in pg.inner_text('#avvisi'), 'A e lo dice'); pg.evaluate("() => { __piena = false; }"); secondi(pg, 1); blocco(pg); v = pg.evaluate(ARCH); ok(v['blocchi'] == 4 and v['n'] == [4] and v['s'] > 5.5, 'A tornato lo spazio, si scrive tutto e si ascolta intero (%s)' % v); ok('Non riesco a salvare' not in (pg.text_content('#avvisi') or ''), 'A e l’avviso sparisce'); fine(ctx, pg, 'A')
    ctx, pg = pagina(b); reg(pg); pg.evaluate("() => { __piena = true; __cade = 1; }"); secondi(pg, 2); tocca(pg, 'Fine e trascrivi'); pil = pg.locator('.audio-pillola', has_text='Limite gratuito'); pil.wait_for(timeout=9000); t = pil.inner_text()
    ok('resta salvato' not in t and 'Scaricalo' in t, 'B non promette un salvataggio che non c’è (%s)' % t.replace('\\n', ' ')[:170])
    with pg.expect_download() as d: pil.get_by_role('button', name='Scarica').click()
    pg.evaluate("() => { const i = document.createElement('input'); i.type = 'file'; i.id = 'ff'; document.body.append(i); }"); pg.set_input_files('#ff', d.value.path()); s = pg.evaluate("async () => { const c = new AudioContext(); return (await c.decodeAudioData(await document.querySelector('#ff').files[0].arrayBuffer())).duration; }"); ok(s > 3.8, 'B «Scarica» dà tutto l’audio (%.1f s)' % s); fine(ctx, pg, 'B')
    # C: registrazione finta oltre 24 MB, fatta di gruppi webm con il loro orario (audio qualsiasi: Groq è sostituito)
    LUNGA = """() => { const g = t => { const u = new Uint8Array(1048576); u.set([0x1F, 0x43, 0xB6, 0x75, 1, 255, 255, 255, 255, 255, 255, 255, 0xE7, 0x84, t >>> 24, t >>> 16 & 255, t >>> 8 & 255, t & 255]); return u; };
      const p = [new Uint8Array([0x1A, 0x45, 0xDF, 0xA3, 0x80, 0, 0, 0])]; for (let i = 0; i < 30; i++) p.push(g(i * 60000)); return Registrazioni.aggiungi({ id: 'reg-1', nome: 'Lunga', tipo: 'audio/webm', n: 0, quando: '2026-12-24T08:00:00' }, new Blob(p)); }"""
    ctx, pg = pagina(b); pg.evaluate(LUNGA); n = pg.evaluate("async () => (await Lezioni.dividi(await Registrazioni.audio((await Registrazioni.elenco())[0]))).length"); ok(n >= 4, 'C registrazione lunga in %d parti' % n); pg.evaluate("() => { __cade = 3; }"); pg.evaluate(APRI); pg.locator('.dialogo button', has_text='Registrazioni salvate').click(); pg.locator('.reg-riga').get_by_role('button', name='Trascrivi').click()
    pg.locator('.audio-pillola button', has_text='Riprova').wait_for(timeout=9000); ok(pg.evaluate("() => __tr") == ['parte1.webm', 'parte2.webm', 'parte3.webm'], 'C si ferma alla parte 3'); pg.evaluate("() => { __tr.length = 0; __cade = 1; }"); pg.locator('.audio-pillola button', has_text='Riprova').click(); aspetta(pg, "() => __tr.length === 1 && /Riprova/.test(document.querySelector('.audio-pillola')?.textContent)", 'C cade ancora')
    ok(pg.evaluate("() => __tr") == ['parte3.webm'], 'C «Riprova» riparte dalla 3 (%s)' % pg.evaluate("() => __tr")); pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.evaluate(FINTI); pg.evaluate(APRI); pg.locator('.dialogo button', has_text='Registrazioni salvate').click(); pg.locator('.reg-riga').get_by_role('button', name='Trascrivi').click(); aspetta(pg, "() => !!document.querySelector('.audio-pillola.pronta')", 'C app riaperta: arriva in fondo')
    ok(pg.evaluate("() => __tr") == ['parte%d.webm' % (k + 1) for k in range(2, n)], 'C anche dopo la riapertura riparte dalla 3 (%s)' % pg.evaluate("() => __tr")); pg.locator('.audio-pillola.pronta button').click(); t = pg.evaluate("() => document.querySelector('.foglio').innerText"); ok('%d frasi' % n in t, 'C il testo ha tutte le parti (%s)' % t[:60].replace('\\n', ' ')); fine(ctx, pg, 'C')

    ctx, pg = pagina(b); reg(pg); pg.evaluate("() => dbAudio().then(d => new Promise(ok => { const t = d.transaction('reg', 'readwrite'), r = t.objectStore('reg'), q = r.getAll(); q.onsuccess = () => r.put({ ...q.result[0], drive: 'aud1', driveN: 1 }, q.result[0].id); t.oncomplete = ok; }))"); secondi(pg, 1); blocco(pg); v = pg.evaluate(ARCH); ok(v['drive'] == ['aud1'] and v['n'] == [2], 'D cresce e resta legata allo stesso file su Drive (%s)' % v); fine(ctx, pg, 'D')
    ctx, pg = pagina(b); reg(pg); pg.evaluate("() => { window.__sv = 0; const v = Privacy.svuotaAccount; Privacy.svuotaAccount = async () => { __sv++; }; window.__vero = v; }"); pg.evaluate("() => Privacy.conProteggi()")
    e = pg.evaluate("() => Proteggi.cambio('a@b.it').then(() => 'passa', e => e.message)"); ok('registrando' in e, 'E cambio di account: si ferma (%s)' % e[:90]); pg.evaluate("() => { void Proteggi.esci(true); }"); aspetta(pg, "() => /Stai registrando/.test(document.querySelector('#avvisi').textContent)", 'E «Esci e cancella»: si ferma e lo dice')
    pg.evaluate("() => { document.querySelectorAll('#avvisi .avviso').forEach(x => x.remove()); void caricaChunk('backup.js', () => typeof Backup !== 'undefined').then(() => Backup.cancellaQui()); }"); aspetta(pg, "() => /Stai registrando/.test(document.querySelector('#avvisi').textContent)", 'E «Cancella i dati»: si ferma e lo dice'); ok(pg.evaluate("() => __sv") == 0 and pg.evaluate("() => __rec[0].state") == 'recording', 'E niente cancellato, si registra ancora')
    pg.evaluate("() => __vero()"); secondi(pg, 1); blocco(pg); v = pg.evaluate(ARCH); ok(v['blocchi'] == 0 and v['n'] == [], 'E archivio svuotato lo stesso: niente pezzi senza inizio nei dati nuovi (%s)' % v); fine(ctx, pg, 'E')
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else '%d FALLITI' % len(err)); raise SystemExit(1 if err else 0)
