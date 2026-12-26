# K-02 (09/12): la lezione audio non si perde più se la trascrizione fallisce o l'app si chiude.
# Microfono finto di Chromium (--use-fake-device-for-media-stream); trascrizione e AI sostituite in pagina (0 token, 0 rete).
# Percorso: registra 12 s → ricarica la pagina (= app chiusa) → avviso all'avvio → «🎙 Lezione audio» ripropone la registrazione
# → trascrizione che fallisce (audio ancora salvato, «↻ Riprova») → riuscita → «Aggiungi» → archivio vuoto. Più «Butta» con conferma
# e lo svuotamento al cambio di account.
import os, sys
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, attendi_async, attesa
RADICE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')
srv, BASE = servi(RADICE)
URL = ruolo_url(BASE + 'index.html', 'owner')
err = []
def aspetta(pg, js, sec):   # wait_for_function non attende le promesse: attendi_async interroga in pagina (nessuna attesa fissa)
    try: attendi_async(pg, js, timeout=int(sec * 1000)); return True
    except Exception: return False
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

FINTI = """() => { Spiega.pronta = async () => true; window._md = null;
  Spiega.chat = async () => ({ dubbi: [], termini: [], correzioni: [] });
  IA.trascrivi = async () => { if (window._giu) throw new Error('rete giù'); return { segments: [{ start: 0, end: 9, text: 'Oggi parliamo della membrana cellulare.', avg_logprob: -0.1 }] }; }; }"""
APRI = "() => caricaChunk('lezioni-audio.js', () => typeof Lezioni !== 'undefined').then(() => { (%s)(); lezioneAudio({ titolo: 'Cellula', step: '', testo: '' }, md => { window._md = md; }); })" % FINTI
SALVATE = "() => dbAudio().then(d => new Promise(ok => { const q = d.transaction('reg').objectStore('reg').getAll(); q.onsuccess = () => ok(q.result.map(r => [r.nome, r.n])); }))"
PEZZI = "() => dbAudio().then(d => new Promise(ok => { const q = d.transaction('pezzi').objectStore('pezzi').count(); q.onsuccess = () => ok(q.result); }))"

with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream'])
    ctx = b.new_context(bypass_csp=True, viewport={'width': 390, 'height': 844}, locale='it-IT', service_workers='block', permissions=['microphone'])
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    # 1) registra: dopo il primo blocco (10 s) l'audio è già in IndexedDB
    pg.evaluate(APRI); pg.get_by_role('button', name='Registra ora').click(); pg.wait_for_selector('.audio-pillola')
    aspetta(pg, "() => dbAudio().then(d => new Promise(ok => { const q = d.transaction('reg').objectStore('reg').getAll(); q.onsuccess = () => ok(q.result.length && q.result[0].n >= 1); }))", 20)
    r = pg.evaluate(SALVATE)
    ok(len(r) == 1 and r[0][1] >= 1 and r[0][0].startswith('Lezione '), 'registrando, i blocchi da 10 s finiscono in IndexedDB (%s)' % r)
    # 16/12 R6a intervento B: la lezione in aula registrata entra nel registro d'uso (id della registrazione, nessun testo)
    ok(attesa(lambda: pg.wait_for_function("() => typeof Uso !== 'undefined' && Uso.attivi().some(x => /^aul:reg-\\d+$/.test(x))", timeout=8000)), 'registro d\'uso: lezione in aula aperta con l\'id della registrazione')
    # 2) app chiusa a metà lezione: ricarico senza toccare «Fine»
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    ok(attesa(lambda: pg.wait_for_function("() => ([...document.querySelectorAll('[role=status], .avviso, .toast')].some(x => /lezione audio registrata/.test(x.innerText)))", timeout=8000)), 'all\'avvio un avviso dice che c\'è una lezione audio non trascritta')
    ok(pg.evaluate(PEZZI) >= 1, 'dopo la chiusura l\'audio è ancora salvato')
    # 3) la ripropone «🎙 Lezione audio»; la trascrizione fallisce: l'audio resta, «↻ Riprova»
    pg.evaluate("window._giu = true"); pg.evaluate(APRI)
    pg.locator('.dialogo button', has_text='Registrazioni salvate (1)').click(); voce = pg.locator('.reg-riga').get_by_role('button', name='Trascrivi «')
    attesa(lambda: voce.first.wait_for(timeout=8000))   # il foglio legge l'archivio audio da IndexedDB (asincrono): prima si contava troppo presto
    ok(voce.count() == 1, '«Registrazioni salvate (1)» propone di trascrivere la registrazione salvata')
    ok(pg.get_by_role('button', name='Butta «').count() == 1, 'e di buttarla (ultimo tasto, con conferma)')
    voce.click(); pg.wait_for_selector('.audio-pillola button:has-text("Riprova")', timeout=8000)
    ok('resta salvato' in pg.inner_text('.audio-pillola'), 'trascrizione fallita: «l\'audio resta salvato» (%s)' % pg.inner_text('.audio-pillola')[:80])
    ok(len(pg.evaluate(SALVATE)) == 1, 'dopo l\'errore la registrazione è ancora nell\'archivio')
    # 4) riprova riuscita → revisione → «Aggiungi»: testo nell'appunto, archivio vuoto
    pg.evaluate("window._giu = false"); pg.click('.audio-pillola button:has-text("Riprova")')
    pg.click('.audio-pillola button:has-text("Rivedi")', timeout=8000)
    pg.evaluate("() => document.querySelector('audio').dispatchEvent(new Event('play'))")
    ok(attesa(lambda: pg.wait_for_function("() => typeof Uso !== 'undefined' && Uso.attivi().some(x => x.startsWith('ria:'))", timeout=8000)), 'registro d\'uso: ▶ nella revisione conta come riascolto')
    pg.get_by_role('button', name='Aggiungi').click()
    pg.wait_for_function("() => (window._md && window._md.includes('membrana'))", timeout=4000)
    aspetta(pg, "() => dbAudio().then(d => new Promise(ok => { const q = d.transaction('pezzi').objectStore('pezzi').count(); q.onsuccess = () => ok(q.result === 0); }))", 4)
    ok(pg.evaluate(SALVATE) == [], 'dopo «Aggiungi» la registrazione esce dall\'archivio (testo: %s)' % pg.evaluate("window._md").split('\n')[1][:60])
    # 5) «Annulla» durante la registrazione: niente resta salvato
    pg.evaluate(APRI); pg.get_by_role('button', name='Registra ora').click(); pg.wait_for_selector('.audio-pillola')
    aspetta(pg, "() => dbAudio().then(d => new Promise(ok => { const q = d.transaction('reg').objectStore('reg').count(); q.onsuccess = () => ok(q.result === 1); }))", 20)
    pg.get_by_role('button', name='Annulla la registrazione').click(); pg.get_by_role('button', name='Annulla e butta l\'audio').click()
    ok(aspetta(pg, "() => dbAudio().then(d => new Promise(ok => { const q = d.transaction('reg').objectStore('reg').count(); q.onsuccess = () => ok(q.result === 0); }))", 4), '«Annulla e butta l\'audio» toglie anche la copia salvata')
    # 6) cambio di account: le registrazioni dell'account precedente spariscono
    pg.evaluate("() => dbAudio().then(d => new Promise(ok => { const t = d.transaction(['reg', 'pezzi'], 'readwrite'); t.objectStore('reg').put({ id: 'reg-1', nome: 'Vecchia', tipo: 'audio/webm', n: 1, quando: '2026-12-01' }, 'reg-1'); t.objectStore('pezzi').put(new Blob(['x']), 'reg-1|000000'); t.oncomplete = ok; }))")
    pg.evaluate("() => Privacy.svuotaAccount ? Privacy.svuotaAccount() : null")
    ok(pg.evaluate(SALVATE) == [] and pg.evaluate(PEZZI) == 0, 'cambio di account: archivio audio svuotato')
    pg.screenshot(path=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'artifacts', 'k02_audio.png'))
    b.close()
srv.shutdown()
print('\nTUTTO OK' if not err else '\nFALLITI: %d\n%s' % (len(err), '\n'.join(err)))
sys.exit(1 if err else 0)
