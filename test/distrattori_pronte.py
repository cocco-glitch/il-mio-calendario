"""13/12 (voce 57-quinquies, proposta 1; ⭐ scarto minimo): nelle domande pronte si toglie a 0 token il distrattore che afferma un estremo nullo
o infinito («si azzera del tutto») o che ripete un'altra opzione in altro ordine (FiltroQuiz.daTogliere, test/distrattori.mjs per le regole).
Qui il percorso vero: Crea quiz → domande salvate con 4 opzioni e «perché» allineati → il quiz si apre e mostra 4 opzioni a 360 px.
Controllo: con il cervello finto normale le opzioni restano 5. 13/12: anche il doppione di scala (leva 1c, «diminuisce» / «diminuisce leggermente»). Testi di due materie e due lingue.
Servizi simulati: cervello finto (mock_cervello, opzione «assurdo»); rete esterna chiusa.
Uso: PYTHONPATH=test python3 test/distrattori_pronte.py"""
import os
from playwright.sync_api import sync_playwright
from comune import servi
from mock_cervello import MOCK_CERVELLO

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

TESTI = {
  'economia IT': ('L\'inflazione è l\'aumento generale e persistente del livello dei prezzi in un sistema economico. Quando i prezzi crescono troppo in fretta, '
                  'la banca centrale alza il tasso di interesse per frenare l\'inflazione. La disoccupazione è la condizione di chi cerca lavoro senza trovarlo.'),
  'fisica EN': ('Refraction is the bending of light as it passes from one medium into another. A prism produces dispersion because each color bends by a '
                'different amount. In a vacuum light travels at about 300000 km/s, faster than in any other medium.'),
}

with sync_playwright() as p:
    b = p.chromium.launch()
    for nome, testo in TESTI.items():
        for modo in ('assurdo', 'scala', None):   # 13/12: «scala» = doppione di scala della leva 1c (C ripete B: «diminuisce leggermente»)
            assurdo, parola = modo is not None, {'assurdo': 'azzera', 'scala': 'leggermente'}.get(modo, 'azzera')
            ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT')
            ctx.add_init_script(MOCK_CERVELLO)
            ctx.route('https://**/*', lambda r: r.abort())
            pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
            pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
            pg.evaluate("""async a => { await caricaStrumentiQuiz(); await CodaQuiz.svuotaTutto(); IA.impostaChiave('groq', 'gsk_' + 'x'.repeat(48));
              localStorage.setItem('imc-quiz-perche', 'sempre');
              const m = mockCervello({ varia: true, assurdo: a === 'assurdo', scala: a === 'scala' }); IA.chiedi = (msg, fase, o) => m(msg, { ...(o || {}), fase }); }""", modo)
            pg.evaluate("t => CreaQuiz.avvia({ argomento: 'prova', materia: 'Prova', cosa: 'mcq', extra: '', nMcq: 4, nFill: 0, fonti: [], testoIncollato: t })", testo)
            pg.wait_for_function("() => { const p = document.querySelector('.audio-pillola'); return p && !p.querySelector('.audio-giro'); }", timeout=90000)
            ds = pg.evaluate("() => (Stato.tutti('qcreato').pop() || { domande: [] }).domande.filter(d => d.t === 'mcq').map(d => ({ o: d.o, ew: d.ew }))")
            caso = '%s · %s' % (nome, {'assurdo': 'distrattore assurdo', 'scala': 'doppione di scala'}.get(modo, 'controllo'))
            ok(len(ds) >= 3, '%s · premessa: domande pronte (%d)' % (caso, len(ds)))
            n = 4 if assurdo else 5
            ok(all(len(d['o']) == n for d in ds), '%s · %d opzioni per domanda (%s)' % (caso, n, [len(d['o']) for d in ds]))
            ok(all(not any(parola in x for x in d['o']) for d in ds), '%s · nessun distrattore «%s» nelle pronte' % (caso, parola))
            ok(all(d['o'][0].startswith('Giusta') for d in ds), '%s · la corretta resta la prima' % caso)
            ok(all(isinstance(d['ew'], list) and len(d['ew']) == n - 1 and not any('C errata' in x for x in d['ew']) == assurdo for d in ds),
               '%s · «perché» allineati alle opzioni (%s)' % (caso, [d['ew'] for d in ds][:1]))
            # il quiz si apre e mostra le opzioni della domanda, nello schermo a 360 px
            pg.locator('.audio-pillola .audio-fine').click()
            pg.wait_for_selector('.qz-opz .qz-opz-b', timeout=8000)
            v = pg.evaluate("() => ({ n: document.querySelectorAll('.qz-opz .qz-opz-b').length, lettere: [...document.querySelectorAll('.qz-opz .qz-lett')].map(x => x.textContent), "
                            "largo: document.documentElement.scrollWidth <= innerWidth, testo: [...document.querySelectorAll('.qz-opz .qz-opz-b')].map(x => x.innerText).join(' | ') })")
            ok(v['n'] == n and v['lettere'] == ['A', 'B', 'C', 'D', 'E'][:n], '%s · il quiz mostra %d opzioni (%s)' % (caso, n, v['lettere']))
            ok(parola not in v['testo'], '%s · a video nessuna opzione «%s»' % (caso, parola))
            ok(v['largo'], '%s · niente scorrimento orizzontale a 360 px' % caso)
            if modo == 'assurdo' and nome == 'economia IT': pg.screenshot(path=os.path.join('test', 'artifacts', 'distrattori_pronte.png'))
            ctx.close()
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'ERRORI: %d' % len(err))
raise SystemExit(1 if err else 0)
