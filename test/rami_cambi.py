"""N59 (27/12/2026, soglie C1, C2 e A1 di D): cambiare layout non fa perdere niente, e la scelta resta del dispositivo.
- C1: 20 cambi di fila con un evento a metà, con un quiz in corso, con una registrazione aperta: titolo, risposte e registratore restano dov'erano.
- C2: due dispositivi sullo stesso Drive finto, uno acceso e uno spento, modifiche alternate e insieme: alla fine stessi record.
- A1: né la sincronizzazione né la copia di sicurezza portano la scelta sull'altro dispositivo. Microfono e Drive finti, dati inventati."""
import json, sys
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, chiudi_rete, attesa, attendi_async
from comune_finequiz import QUIZ, rispondi, esi, via_avvisi
from drive_finto import Drive, dispositivo, a_mano, sync, tutto_su, crea, cambia
srv, BASE = servi(); err = []
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else ' -> %s' % (d,)))
    if not c: err.append(m)
VOCI = "() => [...document.querySelectorAll('.tabbar .tab-eti')].map(e => e.textContent).join()"
# un cambio = ciò che fanno la riga in Aspetto e il pulsante «Layout»; dopo ognuno la barra dev'essere quella giusta
CAMBI = """async () => { await caricaChunk('rami.js', () => typeof Rami !== 'undefined'); const o = []; for (let i = 0; i < 20; i++) { const si = !vuoleRami(); si ? localStorage.setItem('imc-rami', '1') : localStorage.removeItem('imc-rami'); disegna();
  await new Promise(r => requestAnimationFrame(() => setTimeout(r))); o.push(!!document.querySelector('.rm-ing') === si); } return o.filter(Boolean).length; }"""
SPIA = "(() => { const M = window.MediaRecorder; window.__rec = []; window.MediaRecorder = class extends M { constructor(...a) { super(...a); __rec.push(this); } }; })()"
REG = """() => caricaChunk('lezioni-audio.js', () => typeof Lezioni !== 'undefined').then(() => { Spiega.pronta = async () => true; Spiega.chat = async () => ({ dubbi: [], termini: [], correzioni: [] }); window.__md = [];
  IA.trascrivi = async () => ({ segments: [{ start: 0, end: 9, text: 'La lezione di prova.', avg_logprob: -0.1 }] }); lezioneAudio({ titolo: '', step: '', testo: '' }, md => { __md.push(md); }); })"""
with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream'])
    c = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce', permissions=['microphone']); chiudi_rete(c, forza=True); c.add_init_script(SPIA)
    g = c.new_page(); g.set_default_timeout(15000); g.on('pageerror', lambda e: ok(False, 'nessun errore di pagina', e)); g.goto(ruolo_url(BASE + 'index.html', 'owner')); g.wait_for_selector('.tabbar')
    attendi_async(g, "async () => { const B = await Banca.carica(3); return Object.keys(B.schede).some(k => k[0] === 'C' && trovaScheda(k)); }", timeout=15000)
    # l'evento a metà
    g.evaluate("() => apriEvento()"); t = g.locator('dialog[open] .modulo input[type=text], dialog[open] .modulo input:not([type])').first; t.fill('Visita a metà'); n = g.evaluate(CAMBI)
    ok(n == 20 and t.input_value() == 'Visita a metà' and g.locator('dialog[open]').count() == 1, 'C1 evento aperto: %d cambi su 20, il titolo scritto resta' % n, t.input_value()); g.locator('dialog[open] button', has_text='Salva').first.click()
    ok(attesa(g.wait_for_function, "() => Stato.tutti('evento').filter(e => e.titolo === 'Visita a metà').length === 1"), 'C1 e si salva una volta sola')
    # il quiz in corso
    g.evaluate(QUIZ, [6, 'neuro', False]); g.wait_for_selector('.qz-domanda')
    for _ in range(2): g.click('[data-cert="3"]'); q = g.inner_text('.qz-domanda'); g.locator('.qz-opz [data-k]', has_text='La combustione' if 'chimica' in q else '18' if 'atomi' in q else 'La temperatura').click(); via_avvisi(g); g.click('[data-az=avanti]')
    g.wait_for_selector('[data-cert="3"]'); prima = [g.inner_text('.qz-domanda'), g.inner_text('.qz-opz')]; n = g.evaluate(CAMBI); ora = [g.inner_text('.qz-domanda'), g.inner_text('.qz-opz')]
    ok(n == 20 and prima == ora and 'Domanda 3 di 6' in ' '.join(g.inner_text('.qz-stat').split()), 'C1 quiz in corso: %d cambi su 20, stessa domanda, stesse risposte in fila' % n, [prima, ora]); rispondi(g)
    ok(attesa(g.wait_for_selector, '.qz-livelli', state='attached') and '6 / 6 100%' in ' '.join(g.inner_text('.visore').split()), 'C1 e il risultato conta tutte e 6', g.inner_text('.visore')[:200]); via_avvisi(g); g.click('.visore-testa > .btn-testo'); g.locator('.visore').wait_for(state='detached')
    # la registrazione aperta
    g.evaluate(REG); g.get_by_role('button', name='Registra ora').click(); g.wait_for_function("() => __rec.length === 1 && __rec[0].state === 'recording'"); n = g.evaluate(CAMBI); s = g.evaluate("() => [__rec.length, __rec[0].state, document.querySelectorAll('.audio-pillola').length]")
    ok(n == 20 and s == [1, 'recording', 1], 'C1 registrazione aperta: %d cambi su 20, registra ancora, una pillola sola' % n, s); g.get_by_role('button', name='Fine e trascrivi').click(); g.locator('.audio-pillola.pronta button').first.click(); g.get_by_role('button', name='Aggiungi').click()
    ok(attesa(g.wait_for_function, "() => __md.length === 1 && __md[0].includes('La lezione di prova')"), 'C1 e «Fine» trascrive', g.evaluate('() => __md')); c.close()
    # C2, A1
    d = Drive(); acceso, spento = dispositivo(b, BASE, d), dispositivo(b, BASE, d)
    for x in (acceso, spento): a_mano(x); sync(x)
    acceso.evaluate("() => localStorage.setItem('imc-rami', '1')"); acceso.reload(); acceso.wait_for_selector('.rm-ing'); a_mano(acceso)
    RE = "() => JSON.stringify([...Stato.rec.values()].filter(r => /^c2-/.test(r.id)).map(r => [r.id, r.type, r.titolo, !!r.deleted, r.fatto]).sort())"; pari = 0
    for i in range(10):
        a, z = (acceso, spento) if i % 2 == 0 else (spento, acceso); crea(a, 'c2-ev%d' % i, 'Evento %d' % i); crea(z, 'c2-pr%d' % i, 'Promemoria %d' % i, 'task', priorita=0, fatto=False)   # insieme, senza vedersi
        if i > 1: cambia(z, 'c2-ev%d' % (i - 1), titolo='Spostato %d' % i); cambia(a, 'c2-pr%d' % (i - 1), fatto=True); a.evaluate("id => Stato.elimina(id)", 'c2-ev%d' % (i - 2))
        for x in (a, z, a, z): tutto_su(x)
        r = [x.evaluate(RE) for x in (acceso, spento)]; pari += r[0] == r[1] and len(json.loads(r[0])) == 2 * (i + 1)
        if i in (3, 6): acceso.evaluate("() => { vuoleRami() ? localStorage.removeItem('imc-rami') : localStorage.setItem('imc-rami', '1'); disegna(); }")
    ok(pari == 10, 'C2 un dispositivo acceso e uno spento: %d giri su 10 con gli stessi record' % pari, r)
    tutto = json.dumps(d.f); ok([acceso.evaluate("() => localStorage.getItem('imc-rami')"), spento.evaluate("() => localStorage.getItem('imc-rami')")] == ['1', None] and spento.evaluate(VOCI).startswith('Oggi') and acceso.evaluate(VOCI).startswith('Home') and 'imc-rami' not in tutto and 'c2-ev9' in tutto, 'A1 la sincronizzazione non porta la scelta sull’altro dispositivo, e su Drive non c’è')
    ok(not acceso.errori and not spento.errori, 'C2 nessun errore di pagina', [acceso.errori, spento.errori])
    # la copia di sicurezza di chi è acceso, importata da chi è spento
    acceso.evaluate("() => { window.__copia = []; const u = URL.createObjectURL; URL.createObjectURL = b => { __copia.push(b); return u.call(URL, b); }; }"); acceso.evaluate("() => caricaChunk('backup.js', () => typeof Backup !== 'undefined').then(() => { void Backup.esporta(); })"); acceso.wait_for_function('() => __copia.length')
    testo = acceso.evaluate('() => __copia[0].text()'); ok('c2-ev9' in testo and 'imc-rami' not in testo and 'imc-chat' not in testo, 'A1 la copia di sicurezza ha i dati ma non la scelta del layout', testo[:200]); b.close()
srv.shutdown(); print('TUTTO OK rami_cambi' if not err else 'FALLITI: %d' % len(err)); sys.exit(1 if err else 0)
