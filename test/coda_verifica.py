"""U-087 (08/12): i lavori di «Verifica lettura» (specifica.studioVerifica) appartengono al loro foglio.
Prima il foglio «Genera quiz in app» li mostrava e la sua corsa li eseguiva (avanza senza soloLavori); anche la coda dei piani
in sottofondo (prosegui) li prendeva. Qui: un lavoro normale A e uno di verifica V nella stessa coda.
Il foglio mostra solo A; «Continua» completa A e non tocca V; la coda in sottofondo non tocca V."""
import os, time
from playwright.sync_api import sync_playwright
from comune import servi, attendi_async
from mock_cervello import MOCK_CERVELLO

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

PREP = """async () => {
  await caricaStrumentiQuiz(); await CodaQuiz.svuotaTutto(); const acc = CodaQuiz.accountAttuale();
  IA.impostaChiave('groq', 'gsk_' + 'x'.repeat(48));
  const m = mockCervello({ modello: 'mock-ok' }); IA.chiedi = (x, fase, o) => m(x, { ...(o || {}), fase });
  const T = 'La membrana cellulare contiene un doppio strato di fosfolipidi con proteine di trasporto selettivo.\\n\\nIl trasporto attivo usa ATP per spostare ioni contro gradiente.';
  const a = await CodaQuizRunner.creaDaTesto(acc, T, { quantita: 2, materia: 'Biologia', argomento: 'membrana', step: '3.1', maxPerBatch: 2 });
  const v = await CodaQuiz.aggiungi(acc, { tipo: 'libro_pdf', id: 'libro-verifica', versione: 'v1' },
    { ...a.specifica, studioVerifica: true, argomento: 'verifica lettura', domandeEsistenti: [] }, a.creatoIl - 60000, a.input);   // più vecchio di A: senza soloLavori la corsa lo prenderebbe per primo
  CodaQuizUI.apri(); return [a.id, v.id];
}"""
STATO = "async (id) => { const l = (await CodaQuiz.lista(CodaQuiz.accountAttuale())).find(x => x.id === id); return [l.stato, (l.risultati || []).length]; }"

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 375, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx.add_init_script(MOCK_CERVELLO)
    ctx.route('https://**/*', lambda r: r.abort())
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
    A, V = pg.evaluate(PREP)
    pg.locator('[data-coda-id="%s"]' % A).wait_for(timeout=20000)
    ok(pg.locator('[data-coda-id="%s"]' % V).count() == 0, 'il foglio della coda non mostra il lavoro di Verifica lettura')
    pg.locator('[data-coda-id="%s"]' % A).get_by_role('button', name='Continua').click()
    attendi_async(pg, "async (id) => (await CodaQuiz.lista(CodaQuiz.accountAttuale())).find(x => x.id === id).stato === 'completato'", A, timeout=60000)
    pg.wait_for_function("() => !document.querySelector('.foglio p[role=status]')?.textContent.includes('in corso')", timeout=20000)
    ok(pg.evaluate(STATO, A) == ['completato', 2], 'il lavoro normale si completa (%s)' % pg.evaluate(STATO, A))
    ok(pg.evaluate(STATO, V) == ['in_coda', 0], '«Continua» non esegue il lavoro di verifica (%s)' % pg.evaluate(STATO, V))
    pg.keyboard.press('Escape'); pg.wait_for_selector('[data-coda-aperta]', state='detached')
    pg.evaluate("async () => { await CreaQuiz.proseguiPiani(); }")   # parte prima del timer di 300 ms della chiusura: quello trova la guardia e si ferma
    ok(pg.evaluate(STATO, V) == ['in_coda', 0], 'la coda in sottofondo non esegue il lavoro di verifica (%s)' % pg.evaluate(STATO, V))
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'ERRORI: %d' % len(err))
