"""27/12/2026 (letti da C, misurati da E): due modi di perdere gli ultimi secondi di una lezione audio.
- P l'ultimo pezzo (fino a 10 s di voce) arriva quando il registratore si ferma. Si aspettavano 3 s: arrivato dopo, mancava dal testo e l'app diceva «Trascrizione pronta»; con «Aggiungi» subito,
  era perso anche l'audio. Ora si aspetta fino a 20 s, e se il registratore non risponde lo si dice.
- A «Aggiorna» (dati su Drive di una versione più nuova) toccato mentre si registra ricaricava l'app: la registrazione finiva lì, con fino a 10 s persi. Ora aspetta la fine, come l'aggiornamento automatico.
Registratore finto in P, microfono di prova di Chromium in A, Drive finto. Uso: python3 test/audio_ultimo_pezzo.py"""
import json, os
from playwright.sync_api import sync_playwright
from comune import attesa, servi
from drive_finto import Drive, a_mano, dispositivo
srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); err = []
def ok(c, m, r=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → %s' % (r,)), flush=True)
    if not c: err.append(m)
# un pezzo già consegnato, l'ultimo `__tardi` ms dopo «Fine» (-1: mai)
MIC = """(() => { const t = Object.assign(new EventTarget(), { stop() {} }), s = { getTracks: () => [t], getAudioTracks: () => [t] }, via = (r, x) => r.ondataavailable?.({ data: new Blob([x], { type: r.mimeType }) });
  Object.defineProperty(navigator, 'mediaDevices', { configurable: true, value: { getUserMedia: async () => s } });
  window.MediaRecorder = class { static isTypeSupported() { return true; } constructor(_, o) { this.state = 'inactive'; this.mimeType = o?.mimeType || 'audio/webm'; } start() { this.state = 'recording'; setTimeout(() => { via(this, 'PRIMO'); window.__primo = 1; }, 50); }
    requestData() {} pause() { this.state = 'paused'; } resume() { this.state = 'recording'; } stop() { this.state = 'inactive'; if (__tardi >= 0) setTimeout(() => { via(this, 'ULTIMO'); window.__arrivato = 1; setTimeout(() => this.onstop?.(), 5); }, __tardi); } }; })()"""
AI = "() => { window.__tr = []; localStorage.setItem('imc-chiave-groq', JSON.stringify('x')); Spiega.pronta = async () => true; Spiega.chat = async () => ({ dubbi: [], termini: [], correzioni: [] }); IA.trascrivi = async b => { __tr.push(await b.text()); return { segments: [{ start: 0, end: 9, text: 'La membrana cellulare.' }] }; }; }"
APRI = "() => { window.__qui = 1; void caricaChunk('lezioni-audio.js', () => typeof Lezioni !== 'undefined').then(() => lezioneAudio({ titolo: 'Cellula', step: '', testo: '' }, () => {})); }"
PEZZI = "async () => { const d = await dbAudio(); return new Promise(ok => { const q = d.transaction('pezzi').objectStore('pezzi').getAll(); q.onsuccess = () => ok(Promise.all(q.result.map(b => b.text()))); }); }"
AVVISI = "() => [...document.querySelectorAll('#avvisi .avviso')].map(x => x.textContent).join(' | ')"
with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream'])
    def registra(tardi=None):
        d = Drive(); g = dispositivo(b, BASE, d)
        if tardi is None: g.context.grant_permissions(['microphone'])
        else: g.evaluate('n => { window.__tardi = n; }', tardi); g.evaluate(MIC); g.evaluate(AI)
        return d, g
    def via(g): g.evaluate(APRI); g.get_by_role('button', name='Registra ora').click(); g.wait_for_selector('.audio-pillola.registra')
    for tardi, aggiungi in ((0, False), (4000, False), (8000, True), (-1, False)):
        d, g = registra(tardi); g.evaluate('() => { imp().audioSuDrive = false; }'); via(g); g.wait_for_function('() => window.__primo'); g.get_by_role('button', name='Fine e trascrivi').click(); g.locator('.audio-pillola.pronta').wait_for(timeout=30000)
        nome = 'mai' if tardi < 0 else 'dopo %d s' % (tardi // 1000)
        if aggiungi: g.locator('.audio-pillola.pronta button').first.click(); g.get_by_role('button', name='Aggiungi', exact=True).click()
        if tardi >= 0: attesa(lambda: g.wait_for_function('() => window.__arrivato', timeout=12000))
        t, a = g.evaluate('__tr'), g.evaluate(AVVISI)
        if tardi < 0: ok(t == ['PRIMO'] and 'possono mancare gli ultimi secondi' in a and g.evaluate(PEZZI) == ['PRIMO'], 'P ultimo pezzo mai arrivato: si trascrive il resto, lo si dice, e l’audio resta', [t, a])
        else: ok(t == ['PRIMOULTIMO'] and 'possono mancare' not in a and 'Non riesco a salvare' not in a, 'P ultimo pezzo %s%s: c’è nel testo' % (nome, ', «Aggiungi» subito' if aggiungi else ''), [t, a])
        g.context.close()
    d, g = registra(); g.evaluate('() => Drive.sincronizza(true)'); g.wait_for_function("() => Drive.stato.sync === 'ok'"); a_mano(g)
    for x in d.f.values():
        try: j = json.loads(x.get('body') or '')
        except ValueError: continue
        if isinstance(j, dict) and 'schemaVersion' in j: x.update(d._tocca({**x, 'body': json.dumps({**j, 'schemaVersion': 99})}))
    via(g); bt = g.locator('#avvisi button', has_text='Aggiorna')
    g.evaluate('() => { void Drive.sincronizza(true); }'); bt.wait_for(); bt.click(); attesa(lambda: g.wait_for_function("() => !window.__qui || document.querySelector('#avvisi')?.textContent.includes('appena finisce il lavoro in corso')", timeout=10000)); g.wait_for_selector('.tabbar')
    ok(g.evaluate('() => !!window.__qui') and g.locator('.audio-pillola.registra').count() == 1 and 'appena finisce il lavoro in corso' in g.evaluate(AVVISI), 'A «Aggiorna» mentre si registra: la registrazione continua, e si dice di ricaricare dopo', g.evaluate(AVVISI))
    if g.evaluate('() => !!window.__qui'):   # ricaricata: il rosso è qui sopra, e non c'è più niente da finire
        g.get_by_role('button', name='Annulla la registrazione').click(); g.get_by_role('button', name='Annulla e butta l\'audio').click(); g.wait_for_function("() => !Schermo.occupato()")
        g.evaluate('() => { void Drive.sincronizza(true); }'); bt.wait_for(); bt.click(); attesa(lambda: g.wait_for_function('() => !window.__qui', timeout=10000)); g.wait_for_selector('.tabbar'); ok(not g.evaluate('() => !!window.__qui'), 'A finita la registrazione l’avviso torna, e «Aggiorna» ricarica')
    g.context.close(); b.close()
srv.shutdown(); print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK'); raise SystemExit(1 if err else 0)
