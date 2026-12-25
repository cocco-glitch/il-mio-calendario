"""Il microfono si stacca mentre si registra in aula (24/12/2026, revisione 3.3). Prima: la pillola contava ancora, nessun avviso, «Fine» non trascriveva niente
e «Annulla» lasciava l'audio salvato.
- A si stacca e ce n'è un altro: avviso subito, si riparte da soli con la parte 2; «Fine» trascrive tutte e due, in ordine, una pillola alla volta.
- B si stacca e non ce n'è: avviso che resta, «Ferma» e l'orologio fermo, l'audio di prima salvato; «▶» senza microfono lo dice, col microfono riparte.
- C si stacca, non torna, «Fine»: l'audio di prima si trascrive. D si stacca, «Annulla»: niente resta salvato.
- E si stacca appena partito: non riprova all'infinito. F in pausa dello studente: non riparte da solo.
- G interruzione breve (telefonata): non registra e lo dice, poi continua nella stessa parte; in pausa dello studente resta in pausa.
- H il registratore si ferma da solo, a microfono buono: come A.
- J telefonata, pausa dello studente e app in sottofondo: quello che si è detto fino a lì è già nell'archivio, non solo in memoria (il blocco normale arriva ogni 10 s).
- K un'altra scheda non può trascrivere né buttare la registrazione aperta qui, né quella che si sta trascrivendo; se questa scheda si chiude, l'altra la recupera.
- L mentre si trascrive, il menu di questa scheda non la offre; finita la trascrizione sì.
- M lezione in tre parti, app chiusa a metà: l'elenco ha una riga sola, che le trascrive tutte dall'inizio; «Butta» toglie la lezione intera.
- N permesso del microfono negato (il primo caso di chi installa l'app): lo dice, nessuna pillola, niente in archivio; dato il permesso si registra subito.
- I una seconda registrazione mentre la prima è aperta: non parte e lo dice; quella in corso non si può trascrivere né buttare dall'elenco. Finita, se ne può fare un'altra.
Microfono finto di Chromium, distacco e telefonata simulati con gli eventi della traccia; trascrizione e AI sostituite in pagina. Mai provato su iPhone."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url
srv, BASE = servi(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); URL = ruolo_url(BASE + 'index.html', 'owner')
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
SPIA = """(() => { const md = navigator.mediaDevices, g = md.getUserMedia.bind(md); window.__st = []; window.__no = false; md.getUserMedia = async c => { if (window.__no) throw new DOMException('no', 'NotFoundError'); const s = await g(c); __st.push(s); return s; };
  const M = window.MediaRecorder; window.__rec = []; window.MediaRecorder = class extends M { constructor(...a) { super(...a); __rec.push(this); } };
  const n = Date.now; window.__piu = 0; Date.now = () => n() + __piu;   // l'orologio si sposta avanti senza aspettare
  const t = () => __st.at(-1).getAudioTracks()[0]; window.__stacca = () => { const x = t(); x.stop(); x.dispatchEvent(new Event('ended')); }; window.__ev = e => t().dispatchEvent(new Event(e)); })()"""
APRI = """() => caricaChunk('lezioni-audio.js', () => typeof Lezioni !== 'undefined').then(() => { Spiega.pronta = async () => true; Spiega.chat = async () => ({ dubbi: [], termini: [], correzioni: [] }); window.__tr = 0; window.__md = [];
  IA.trascrivi = async () => ({ segments: [{ start: 0, end: 9, text: 'Trascrizione numero ' + ++window.__tr + '.', avg_logprob: -0.1 }] }); lezioneAudio({ titolo: '', step: '', testo: '' }, md => { __md.push(md); }); })"""
SALVATE = "() => dbAudio().then(d => new Promise(ok => { const q = d.transaction('reg').objectStore('reg').getAll(); q.onsuccess = () => ok(q.result.map(r => r.nome.replace(/^Lezione [^ ]+/, 'L') + ':' + (r.n > 0))); }))"
AVV = "() => [...document.querySelectorAll('#avvisi .avviso')].map(x => x.dataset.testo).join(' | ')"
def dopo(pg, js, m, arg=None):
    try: pg.wait_for_function(js, arg=arg, timeout=6000); si = True
    except Exception as e: si = False; print('      ', str(e)[:60], pg.evaluate("() => [__rec.map(r => r.state), document.querySelector('.audio-pillola')?.textContent]"), pg.evaluate(AVV))
    ok(si, m)
def salvate(pg, attese, m):   # l'archivio si scrive dopo: si guarda finché è quello atteso, al più ~3 s
    for _ in range(30):
        v = pg.evaluate(SALVATE)
        if v == attese: break
        pg.evaluate("() => new Promise(r => setTimeout(r, 100))")
    ok(v == attese, m + ' (%s)' % v)
DICE = "t => document.querySelector('#avvisi')?.textContent.includes(t)"
STATI = "s => __rec.map(r => r.state).join() === s"
def reg(b, durata=60000):
    ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', service_workers='block', permissions=['microphone']); ctx.add_init_script(SPIA)
    pg = ctx.new_page(); pg.er = []; pg.on('pageerror', lambda e: pg.er.append(str(e))); pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.evaluate(APRI)
    pg.get_by_role('button', name='Registra ora').click(); pg.wait_for_function(STATI, arg='recording'); pg.wait_for_function("() => document.querySelector('.audio-orologio').textContent >= '0:01'"); pg.evaluate("d => { __piu += d; }", durata); return ctx, pg
def fine(ctx, pg, n): ok(not pg.er, n + ' nessun errore di pagina %s' % pg.er[:2]); ctx.close()
def tocca(pg, nome): pg.get_by_role('button', name=nome).click()
ORO = "() => document.querySelector('.audio-orologio').textContent"
VISTE = "() => [...document.querySelectorAll('.audio-pillola')].filter(e => e.checkVisibility()).length"

with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream'])
    ctx, pg = reg(b); pg.evaluate("() => __stacca()"); dopo(pg, STATI, 'A staccato: riparte da solo con un registratore nuovo', 'inactive,recording'); dopo(pg, DICE, 'A e lo dice', 'registro di nuovo (parte 2)')
    dopo(pg, "() => /^1:0[2-9]/.test(document.querySelector('.audio-orologio').textContent)", 'A l’orologio continua dai minuti già registrati')
    tocca(pg, 'Fine e trascrivi'); dopo(pg, "() => __tr === 2 && document.querySelectorAll('.audio-pillola.pronta').length === 2", 'A «Fine» trascrive tutte e due le parti'); ok(pg.evaluate(VISTE) == 1, 'A una pillola alla volta'); pg.evaluate("() => { const x = document.createElement('div'); x.className = 'audio-pillola pronta'; x.id = 'altra'; document.querySelector('.audio-pillola').after(x); x.textContent = '30/30 pronte'; }"); ok(pg.evaluate("() => document.querySelector('#altra').checkVisibility()"), 'A la pillola di un altro strumento resta visibile'); pg.evaluate("() => document.querySelector('#altra').remove()")
    if os.environ.get('IMC_FOTO'): pg.screenshot(path=os.path.join(os.environ['IMC_FOTO'], 'registra_parti.png'))
    for k in (1, 2):
        pg.locator('.audio-pillola.pronta button').first.click(); tocca(pg, 'Aggiungi'); pg.wait_for_function("k => __md.length === k", arg=k); pg.wait_for_selector('.foglio-sfondo', state='detached')
    md = pg.evaluate("() => __md"); ok('numero 1' in md[0] and 'parte' not in md[0].split('\n')[0] and 'numero 2' in md[1] and 'parte 2' in md[1].split('\n')[0], 'A nell’appunto prima la parte 1, poi la parte 2 (%s)' % [x.split('\n')[0] for x in md]); salvate(pg, [], 'A aggiunte tutte e due, l’archivio è vuoto'); fine(ctx, pg, 'A')

    ctx, pg = reg(b); pg.evaluate("() => { __no = true; __stacca(); }"); dopo(pg, DICE, 'B nessun microfono: lo dice subito', 'non sto più registrando'); ok(pg.locator('#avvisi .avviso.fisso').count() == 1, 'B e l’avviso resta'); salvate(pg, ['L:true'], 'B l’audio di prima è salvato')
    if os.environ.get('IMC_FOTO'): pg.screenshot(path=os.path.join(os.environ['IMC_FOTO'], 'registra_staccato.png'))
    o = pg.evaluate(ORO); pg.evaluate("() => { __piu += 600000; }"); pg.wait_for_function("t => performance.now() > t + 1200", arg=pg.evaluate('performance.now()')); ok(o.startswith('Ferma 1:0') and pg.evaluate(ORO) == o, 'B l’orologio è fermo e lo dice, dieci minuti dopo (%s, %s)' % (o, pg.evaluate(ORO)))
    ok(pg.evaluate("() => { const r = document.querySelector('.audio-pillola').getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth; }"), 'B la pillola sta nei 360 px')
    tocca(pg, 'Riprendi a registrare'); dopo(pg, DICE, 'B «▶» senza microfono: lo dice', 'non risponde'); pg.evaluate("() => { __no = false; }"); tocca(pg, 'Riprendi a registrare'); dopo(pg, STATI, 'B col microfono, «▶» riparte', 'inactive,recording'); ok(not pg.evaluate(ORO).startswith('Ferma'), 'B e la pillola non dice più «Ferma» (%s)' % pg.evaluate(ORO)); fine(ctx, pg, 'B')

    ctx, pg = reg(b); pg.evaluate("() => { __no = true; __stacca(); }"); pg.wait_for_function(DICE, arg='non sto più registrando'); tocca(pg, 'Fine e trascrivi'); dopo(pg, "() => __tr === 1 && !!document.querySelector('.audio-pillola.pronta')", 'C staccato, «Fine»: l’audio di prima si trascrive'); ok('non sto più' not in pg.evaluate(AVV), 'C e l’avviso se ne va'); fine(ctx, pg, 'C')
    ctx, pg = reg(b); pg.evaluate("() => __stacca()"); pg.wait_for_function(STATI, arg='inactive,recording'); salvate(pg, ['L:true'], 'D la prima parte è salvata'); tocca(pg, 'Annulla la registrazione'); tocca(pg, "Annulla e butta l'audio"); salvate(pg, [], 'D «Annulla» le butta tutte'); ok(pg.evaluate("() => __tr") == 0, 'D e non trascrive'); fine(ctx, pg, 'D')
    ctx, pg = reg(b, 0); pg.evaluate("() => __stacca()"); dopo(pg, DICE, 'E staccato appena partito: si ferma e lo dice', 'non sto più registrando'); ok(pg.evaluate("() => __rec.length") == 1, 'E e non riprova da solo'); fine(ctx, pg, 'E')
    ctx, pg = reg(b); tocca(pg, 'Pausa'); pg.evaluate("() => __stacca()"); dopo(pg, DICE, 'F in pausa, staccato: lo dice', 'non sto più registrando'); ok(pg.evaluate("() => __rec.length") == 1, 'F e non riparte da solo'); tocca(pg, 'Riprendi a registrare'); dopo(pg, STATI, 'F «▶» riparte', 'inactive,recording'); fine(ctx, pg, 'F')

    ctx, pg = reg(b); pg.evaluate("() => __ev('mute')"); dopo(pg, STATI, 'G telefonata: non registra', 'paused'); dopo(pg, DICE, 'G e lo dice', 'ora non registro'); ok(pg.evaluate(ORO).startswith('Ferma '), 'G la pillola dice «Ferma» (%s)' % pg.evaluate(ORO))
    pg.evaluate("() => __ev('unmute')"); dopo(pg, STATI, 'G finita: continua nella stessa parte', 'recording'); dopo(pg, DICE, 'G e lo dice', 'registro di nuovo'); ok('ora non registro' not in pg.evaluate(AVV), 'G il primo avviso è sparito (%s)' % pg.evaluate(AVV))
    tocca(pg, 'Pausa'); pg.evaluate("() => { __ev('mute'); __ev('unmute'); }"); ok(pg.evaluate("() => __rec[0].state") == 'paused', 'G in pausa dello studente resta in pausa'); tocca(pg, 'Riprendi a registrare'); dopo(pg, STATI, 'G «▶» riprende', 'recording')
    pg.evaluate("() => __ev('mute')"); tocca(pg, 'Fine e trascrivi'); dopo(pg, "() => __tr === 1", 'G «Fine» durante la telefonata trascrive'); fine(ctx, pg, 'G')
    ctx, pg = reg(b); pg.evaluate("() => __rec[0].stop()"); dopo(pg, STATI, 'H registratore fermo da solo: riparte', 'inactive,recording'); dopo(pg, DICE, 'H e lo dice', 'parte 2'); fine(ctx, pg, 'H')
    ctx, pg = reg(b); pg.evaluate("() => __stacca()"); pg.wait_for_function(STATI, arg='inactive,recording'); salvate(pg, ['L:true'], 'I la parte 1 è salvata'); pg.evaluate(APRI); tasto = pg.get_by_role('button', name='Registra ora'); tasto.wait_for()
    ok(pg.locator('.dialogo button', has_text='Registrazioni salvate').count() == 0, 'I la registrazione in corso non è fra quelle da trascrivere o buttare'); tasto.click()
    dopo(pg, DICE, 'I seconda registrazione: lo dice', 'Stai già registrando'); ok(pg.evaluate("() => [__rec.length, document.querySelectorAll('.audio-pillola').length]") == [2, 1], 'I e non parte'); ok(pg.evaluate("() => Ascolta.muta > 0"), 'I la voce resta spenta')
    tocca(pg, 'Fine e trascrivi'); dopo(pg, "() => document.querySelectorAll('.audio-pillola.pronta').length === 2", 'I la prima si trascrive intera'); pg.evaluate(APRI); tasto.click(); dopo(pg, STATI, 'I finita la prima, se ne può fare un’altra', 'inactive,inactive,recording'); fine(ctx, pg, 'I')
    ctx, pg = reg(b); pg.evaluate("() => { __no = true; }"); tocca(pg, 'Fine e trascrivi'); pg.evaluate(APRI); tocca(pg, 'Registra ora'); pg.wait_for_function(DICE, arg='Microfono non consentito'); pg.evaluate("() => { __no = false; }"); pg.evaluate(APRI); tocca(pg, 'Registra ora'); dopo(pg, STATI, 'I microfono negato una volta: poi si può registrare', 'inactive,recording'); fine(ctx, pg, 'I')
    ctx, pg = reg(b); tocca(pg, 'Fine e trascrivi'); pg.evaluate("() => { window.__MR = MediaRecorder.prototype.start; MediaRecorder.prototype.start = () => { throw new DOMException('x', 'NotSupportedError'); }; }"); pg.evaluate(APRI); tocca(pg, 'Registra ora'); dopo(pg, DICE, 'I registratore che non parte: lo dice', 'non si può registrare'); ok(pg.evaluate("() => Ascolta.muta") == 0 and pg.locator('.audio-pillola:has(.audio-orologio)').count() == 0, 'I e non resta niente aperto')
    pg.evaluate("() => { MediaRecorder.prototype.start = __MR; }"); pg.evaluate(APRI); tocca(pg, 'Registra ora'); dopo(pg, "() => __rec.at(-1).state === 'recording'", 'I e dopo si può registrare'); fine(ctx, pg, 'I')
    DURATA = """() => dbAudio().then(d => new Promise(ok => { const q = d.transaction('pezzi').objectStore('pezzi').getAll(); q.onsuccess = () => ok(q.result); })).then(async p => { if (!p.length) return 0; const c = new AudioContext(); try { return (await c.decodeAudioData(await new Blob(p).arrayBuffer())).duration; } catch (e) { return 0; } finally { await c.close(); } })"""
    for nome, gesto in (('telefonata', "() => __ev('mute')"), ('pausa dello studente', "() => document.querySelector('.audio-pillola [aria-label=Pausa]').click()"), ('app in sottofondo', "() => { Object.defineProperty(document, 'hidden', { get: () => true, configurable: true }); document.dispatchEvent(new Event('visibilitychange')); }")):
        ctx, pg = reg(b, 0); dopo(pg, "() => document.querySelector('.audio-orologio').textContent >= '0:04'", 'J %s: registrati 4 secondi' % nome); pg.evaluate(gesto); s_ = 0
        for _ in range(20):
            s_ = pg.evaluate(DURATA)
            if s_ >= 3: break
            pg.evaluate("() => new Promise(r => setTimeout(r, 100))")
        ok(s_ >= 3, 'J %s: già nell’archivio e si ascolta (%.1f s su almeno 4)' % (nome, s_)); fine(ctx, pg, 'J')
    OFFRE = "() => +([...document.querySelectorAll('.dialogo button')].map(x => x.textContent.match(/Registrazioni salvate .(\\d+)/)).find(Boolean) || [0, 0])[1]"
    def menu(pg, attese, m):   # quante registrazioni salvate conta il menu
        pg.evaluate(APRI); pg.get_by_role('button', name='Registra ora').wait_for(); v = pg.evaluate(OFFRE); ok(v == attese, m + ' (%d voci)' % v); pg.locator('.dialogo').get_by_role('button', name='Annulla').click(); pg.wait_for_selector('.dialogo', state='detached')
    ctx, pg = reg(b); tocca(pg, 'Pausa'); salvate(pg, ['L:true'], 'K registrazione aperta, in pausa'); p2 = ctx.new_page(); p2.goto(URL); p2.wait_for_selector('.tabbar'); menu(p2, 0, 'K l’altra scheda non la offre')
    pg.evaluate("() => { const v = IA.trascrivi; IA.trascrivi = (...a) => new Promise(ok => { window.__via = () => ok(v(...a)); }); }"); tocca(pg, 'Fine e trascrivi'); pg.wait_for_function("() => !!window.__via"); menu(p2, 0, 'K né mentre si trascrive')
    pg.evaluate(APRI); pg.get_by_role('button', name='Registra ora').wait_for(); ok(pg.evaluate(OFFRE) == 0, 'L mentre si trascrive il menu non la offre'); pg.locator('.dialogo').get_by_role('button', name='Annulla').click(); pg.wait_for_selector('.dialogo', state='detached')
    pg.evaluate("() => __via()"); pg.wait_for_selector('.audio-pillola.pronta'); menu(pg, 1, 'L finita la trascrizione, il menu la offre'); menu(p2, 1, 'K e anche l’altra scheda'); ok(not pg.er, 'K nessun errore di pagina %s' % pg.er[:2]); ctx.close()
    ctx, pg = reg(b); tocca(pg, 'Pausa'); salvate(pg, ['L:true'], 'K registrazione aperta'); p2 = ctx.new_page(); p2.goto(URL); p2.wait_for_selector('.tabbar'); pg.close(); menu(p2, 1, 'K scheda chiusa a metà: l’altra la recupera'); ctx.close()
    def suona(pg): pg.wait_for_function("t => performance.now() > t + 2000", arg=pg.evaluate('performance.now()'))   # due secondi veri di audio nella parte
    def tre(b):
        ctx, pg = reg(b); pg.evaluate("() => __stacca()"); pg.wait_for_function(STATI, arg='inactive,recording'); suona(pg); pg.evaluate("() => { __piu += 60000; }"); pg.evaluate("() => __stacca()"); pg.wait_for_function(STATI, arg='inactive,inactive,recording'); suona(pg); tocca(pg, 'Pausa')
        salvate(pg, ['L:true', 'L · parte 2:true', 'L · parte 3:true'], 'M tre parti salvate'); pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.evaluate(APRI); pg.get_by_role('button', name='Registra ora').wait_for(); return ctx, pg
    VOCI = "() => [...document.querySelectorAll('.reg-riga')].map(x => x.innerText)"
    def elenco(pg): pg.locator('.dialogo button', has_text='Registrazioni salvate (1)').click(); pg.locator('.reg-riga').wait_for()
    ctx, pg = tre(b); elenco(pg); v = pg.evaluate(VOCI); ok(len(v) == 1 and '3 parti' in v[0], 'M l’elenco: una riga per la lezione (%s)' % v)
    pg.locator('.reg-riga').get_by_role('button', name='Trascrivi').click(); dopo(pg, "() => __tr === 3 && document.querySelectorAll('.audio-pillola.pronta').length === 3", 'M le trascrive tutte e tre')
    for k in (1, 2, 3):
        pg.locator('.audio-pillola.pronta button').first.click(); tocca(pg, 'Aggiungi'); pg.wait_for_function("k => __md.length === k", arg=k); pg.wait_for_selector('.foglio-sfondo', state='detached')
    md = pg.evaluate("() => __md"); ok(['numero %d' % (k + 1) in x for k, x in enumerate(md)] == [True] * 3 and ['parte' in x.split('\n')[0] for x in md] == [False, True, True], 'M in ordine dall’inizio'); salvate(pg, [], 'M aggiunte tutte, l’archivio è vuoto'); fine(ctx, pg, 'M')
    ctx, pg = tre(b); elenco(pg); pg.locator('.reg-riga').get_by_role('button', name='Butta').click(); pg.locator('.dialogo button', has_text='Butta').click(); salvate(pg, [], 'M «Butta» toglie la lezione intera'); fine(ctx, pg, 'M')
    b.close()
    # N: rifiuto vero (NotAllowedError), non simulato. Serve il Chromium completo: quello ridotto risponde «non supportato» anche a permesso dato
    b = p.chromium.launch(channel='chromium', args=['--use-fake-device-for-media-stream']); ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', service_workers='block'); ctx.add_init_script(SPIA)
    pg = ctx.new_page(); pg.er = []; pg.on('pageerror', lambda e: pg.er.append(str(e))); pg.goto(URL); pg.wait_for_selector('.tabbar'); cdp = ctx.new_cdp_session(pg); profilo = cdp.send('Target.getTargetInfo')['targetInfo']['browserContextId']
    def permesso(come): cdp.send('Browser.setPermission', {'permission': {'name': 'microphone'}, 'setting': come, 'origin': BASE.rstrip('/'), 'browserContextId': profilo})
    permesso('denied'); ok(pg.evaluate("() => navigator.mediaDevices.getUserMedia({ audio: true }).then(() => '', e => e.name)") == 'NotAllowedError', 'N il browser nega davvero il microfono')
    for k in (1, 2):   # due volte: dopo il primo rifiuto l'app non deve credersi in registrazione
        pg.evaluate("() => document.querySelectorAll('#avvisi .avviso').forEach(x => x.remove())"); pg.evaluate(APRI); tocca(pg, 'Registra ora')
        dopo(pg, DICE, 'N permesso negato, tocco %d: lo dice, e dice dove abilitarlo' % k, 'Microfono non consentito: abilitalo nelle impostazioni')
        ok(pg.evaluate("() => __rec.length") == 0 and pg.evaluate(VISTE) == 0, 'N tocco %d: nessuna pillola che finge di registrare' % k)
    salvate(pg, [], 'N niente in archivio')
    permesso('granted'); pg.evaluate(APRI); tocca(pg, 'Registra ora'); dopo(pg, STATI, 'N dato il permesso, registra senza riaprire l’app', 'recording'); ok(pg.evaluate(VISTE) == 1, 'N e la pillola c’è')
    fine(ctx, pg, 'N'); b.close()
srv.shutdown()
print('TUTTO OK' if not err else '%d FALLITI' % len(err)); raise SystemExit(1 if err else 0)
