"""LAVORI in corso nella finestra rimasta indietro. Di là «Esci soltanto»; qui 3 tocchi e 3 sync: non si deve ricaricare e il lavoro deve finire. Finito, si ricarica da sola.
argv: registra pausa trascrivi quiz simula simulachiusa"""
import sys
from comune_account import *
APRI = """() => caricaChunk('lezioni-audio.js', () => typeof Lezioni !== 'undefined').then(() => { const M = window.MediaRecorder; window.MediaRecorder = class extends M { constructor(...a) { super(...a); window.__r = this; } }; lezioneAudio({ titolo: '', step: '', testo: '' }, () => {}); })"""
TOCCO = "() => { document.querySelector('.tabbar').dispatchEvent(new MouseEvent('click', { bubbles: true })); void Drive.sincronizza(false); }"
QUIZ = """async lim => { const pk = { id: 'x', nome: 'x', materie: [] }, s = { id: 'sk1', titolo: 'Prova' }, d = i => ({ id: 'q' + i, sk: 'sk1', t: 'mcq', lv: 'Sbarramento', q: 'Domanda ' + i + '?', o: ['10', '20', '30', '40', '50'], e: 'Dieci.' });
  const t = typeof trovaScheda === 'function' && trovaScheda('C-3.1.1-1'); await QuizApp.apri({ id: 'x' }, 'Prova', 'x', { id: 'cp', titolo: 'P', k: 1, n: 3 }, () => [d(1), d(2), d(3)], { occh: 'Prova', titolo: 'Quiz in corso', modo: lim ? 'esame' : 'studio', statiche: true, ...(lim ? { limite: Date.now() + lim, tempo: lim / 60000, minuti: lim / 60000, simulazione: true } : {}) }); }"""
with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream'])
    for caso in sys.argv[1:]:
        s = Caso(b); s.c.grant_permissions(['microphone']); s.uno_dentro(); d = s.apri(); d.wait_for_function(FERMO); d.evaluate('() => { window.__viva = 1; }')
        try:
            if caso in ('registra', 'pausa'):
                d.evaluate(APRI); d.get_by_role('button', name='Registra ora').click(); d.wait_for_function("() => typeof __r !== 'undefined' && __r.state === 'recording'"); d.wait_for_timeout(3000)
                if caso == 'pausa': d.evaluate("() => [...document.querySelectorAll('.audio-pillola button')].find(x => /ausa/.test(x.textContent + x.ariaLabel + x.title)).click()"); d.wait_for_function("() => __r.state === 'paused'")
            elif caso == 'trascrivi':
                d.evaluate(APRI); d.evaluate("() => { Spiega.pronta = async () => true; Spiega.chat = async () => ({ dubbi: [], termini: [], correzioni: [] }); IA.trascrivi = () => new Promise(ok => { window.__testo = () => ok({ segments: [{ start: 0, end: 1, text: 'Oggi parliamo della membrana di UNO.', avg_logprob: -0.1 }] }); }); }")
                d.get_by_role('button', name='Registra ora').click(); d.wait_for_function("() => typeof __r !== 'undefined' && __r.state === 'recording'"); d.wait_for_timeout(1500); d.locator('.audio-pillola .audio-fine').first.click(); d.wait_for_function('() => !!window.__testo', timeout=15000)
            else:
                d.evaluate(QUIZ, 0 if caso == 'quiz' else 600000); d.wait_for_selector('.qz-domanda'); d.locator('.qz-opz-b').first.click()
            d.wait_for_timeout(300)
            s.a.evaluate("() => { Privacy.pulisciLocalStorage(false); Drive.logout(); }"); d.wait_for_timeout(200)
            for _ in range(3): d.evaluate(TOCCO); d.wait_for_timeout(500)
            st = d.evaluate("() => ({ viva: window.__viva, altrove: String(Drive.altrove && Drive.altrove()), occupato: Schermo.occupato(), libero: Aggiornamento.libero(), reg: typeof __r !== 'undefined' ? __r.state : '-', quiz: document.querySelectorAll('.qz-domanda').length, avviso: [...document.querySelectorAll('#avvisi .avviso')].map(x => x.dataset.testo).filter(x => /altra finestra/.test(x)).join() })"); print('  %s, durante: %s' % (caso, st))
            if caso in ('registra', 'pausa'): d.locator('.audio-pillola .audio-fine').first.click(); d.wait_for_timeout(2500)
            if caso == 'trascrivi': d.evaluate('() => __testo()'); d.wait_for_timeout(3500)
            print('  %s, finito: viva %s, registrazioni salvate %s, a schermo: %s' % (caso, d.evaluate('() => window.__viva'), d.evaluate("async () => { try { return await new Promise(async ok => { const q = (await dbAudio()).transaction('reg').objectStore('reg').getAll(); q.onsuccess = () => ok(q.result.length); }); } catch (e) { return '-'; } }"), d.evaluate("() => [...document.querySelectorAll('.foglio-sfondo, dialog[open], .audio-pillola')].map(x => x.textContent.slice(0, 70)).join(' | ')")))
            if caso == 'simula':
                P = "() => Stato.tutti('quizsessione').map(r => JSON.stringify(r.stato?.P)).join()"; x = d.evaluate(P); d.locator('.qz-opz-b').nth(1).click(); d.wait_for_timeout(900); y = d.evaluate(P); print('  %s, una risposta dopo il cambio: sessione aggiornata %s, dice «%s»' % (caso, x != y, d.evaluate("() => (document.querySelector('dialog.visore')?.textContent.match(/Account cambiato[^A-Z]*/) || [''])[0]")))
            print('  %s, risposte salvate: %s' % (caso, d.evaluate("() => Stato.tutti('quizsessione').map(r => JSON.stringify(r.stato?.P?.map(x => x.sel ?? x.r ?? x.scelta ?? null))).join()")))
            d.evaluate("() => { document.querySelectorAll('dialog.visore .visore-testa .btn-testo').forEach(x => x.click()); chiudiAperti(); document.querySelectorAll('.foglio-sfondo, dialog[open], .audio-pillola').forEach(x => x.remove()); document.activeElement?.blur(); vai('oggi'); }"); d.wait_for_timeout(1500)
            try: d.evaluate(TOCCO)
            except Exception: pass
            d.wait_for_timeout(2500); print('  %s, dopo aver chiuso: ricaricata %s, account «%s», errori %s' % (caso, d.evaluate('() => !window.__viva'), d.evaluate('() => Drive.stato.email'), s.errori[:2]))
        except Exception as e: print('  %s INTERROTTO %s' % (caso, str(e)[:300].replace('\n', ' ')))
        s.c.close()
srv.shutdown()
