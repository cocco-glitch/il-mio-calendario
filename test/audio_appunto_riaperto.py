"""Lezione audio: il testo trascritto torna nell'appunto com'è ADESSO (25/12/2026, revisione 3.3.i, punto 3 di D).
Mentre la trascrizione lavora l'appunto si può chiudere, riaprire, cambiare. Prima il testo finiva nella casella di allora: l'appunto tornava indietro e la versione nuova si sdoppiava in «(altra versione…)».
- A chiuso e cambiato, resta chiuso. B riaperto, cambiato e salvato. C riaperto, con parole appena scritte e non ancora salvate. D mai chiuso (come sempre). E chiuso e intatto. F eliminato dal menu: non torna, lo dice, e l'audio resta.
Sempre: un appunto solo, con tutto ciò che c'era più la trascrizione, una volta; l'audio si toglie da qui solo dopo. Anche «Crea domande e carte» dopo la chiusura.
Trascrizione e AI finte, nessuna rete."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, attesa, attendi_async
QUI = os.path.dirname(os.path.abspath(__file__)); srv, BASE = servi(os.path.join(QUI, '..', 'dist')); URL = ruolo_url(BASE + 'index.html', 'owner'); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
REG = """() => dbAudio().then(d => new Promise(ok => { const t = d.transaction(['reg', 'pezzi'], 'readwrite'); for (let i = 0; i < 3; i++) t.objectStore('pezzi').put(new Blob(['x'], { type: 'audio/mp4' }), 'reg-1|00000' + i);
  t.objectStore('reg').put({ id: 'reg-1', nome: 'Lezione', tipo: 'audio/mp4', n: 3, quando: '2026-12-25T08:15:00Z' }, 'reg-1'); t.oncomplete = () => { d.close(); ok(); }; }))"""
# la trascrizione resta ferma finché la prova non dice __vai()
FINTI = """() => { const via = new Promise(r => { window.__vai = r; }); Spiega.pronta = async () => true; Spiega.chat = async () => ({ dubbi: [], termini: [], correzioni: [], domande: [] }); IA.trascrivi = async () => { window.__lavora = 1; await via; return { segments: [{ start: 0, end: 9, text: 'La membrana è un doppio strato.', avg_logprob: -0.1 }] }; }; }"""
NOTE = "() => Stato.tutti('appunto').filter(x => !x.deleted).map(x => [x.titolo, x.testo])"
AUDIO = "() => dbAudio().then(d => new Promise(ok => { const q = d.transaction('reg').objectStore('reg').count(); q.onsuccess = () => { d.close(); ok(q.result); }; }))"
with sync_playwright() as p:
    b = p.chromium.launch()
    def apri(pg): pg.evaluate("() => apriAppunto(Stato.prendi('ap-1'))"); pg.locator('.appunto-testo').last.wait_for()
    def chiudi(pg): pg.evaluate("() => [...document.querySelectorAll('dialog.visore')].at(-1).querySelector('.visore-testa .btn-testo').click()"); pg.wait_for_function("() => !document.querySelector('dialog.visore')")
    for nome, chiuso, riaperto, scrive in (('A chiuso e cambiato', 1, 0, 'altrove'), ('B riaperto e salvato', 1, 1, 'salvato'), ('C riaperto, parole non ancora salvate', 1, 1, 'sospeso'), ('D mai chiuso', 0, 0, ''), ('E chiuso e intatto', 1, 0, ''), ('F eliminato', 0, 0, 'eliminato')):
        ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 740}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce'); pg = ctx.new_page(); pg.er = []; pg.on('pageerror', lambda e: pg.er.append(str(e)))
        pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.evaluate(REG); pg.evaluate(FINTI); pg.evaluate("() => Stato.salva({ id: 'ap-1', type: 'appunto', updatedAt: 0, titolo: 'Cellula', testo: 'Prima riga.', creato: '2026-12-25' })")
        apri(pg); pg.wait_for_function("() => typeof AppuntoAperto !== 'undefined'"); pg.evaluate("() => audioAppunto()"); pg.locator('.dialogo button', has_text='Registrazioni salvate (1)').click(); pg.locator('.reg-riga').get_by_role('button', name='Trascrivi').click(); pg.wait_for_function('() => window.__lavora')
        attese = ['Prima riga.', 'La membrana è un doppio strato.']
        if chiuso: chiudi(pg)
        if scrive == 'eliminato': pg.locator('.visore-strumenti button').last.click(); pg.get_by_text('Elimina appunto').click(); pg.wait_for_function("() => !document.querySelector('dialog.visore')")
        if scrive == 'altrove': pg.evaluate("() => { const x = Stato.prendi('ap-1'); Appunti.salva({ ...x, testo: x.testo + '\\nRiga nuova.' }); }"); attese.append('Riga nuova.')
        if riaperto: apri(pg)
        if scrive == 'salvato': pg.locator('.appunto-testo').last.fill('Prima riga.\nRiga nuova.'); pg.wait_for_function("() => Stato.prendi('ap-1').testo.includes('Riga nuova.')"); attese.append('Riga nuova.')
        pg.evaluate('() => __vai()'); pg.locator('.audio-pillola.pronta').wait_for(); pg.locator('.audio-pillola.pronta button').click(); agg = pg.get_by_role('button', name='Aggiungi', exact=True); agg.wait_for()
        if scrive == 'sospeso':   # scritto e toccato «Aggiungi» nello stesso istante: il salvataggio di 1,5 s non è ancora scattato
            pg.evaluate("() => { const t = [...document.querySelectorAll('.appunto-testo')].at(-1); t.value = 'Prima riga.\\nRiga nuova.'; t.dispatchEvent(new Event('input')); window.__prima = Stato.prendi('ap-1').testo; [...document.querySelectorAll('button')].filter(x => x.textContent.trim() === 'Aggiungi').at(-1).click(); }"); attese.append('Riga nuova.'); ok('nuova' not in pg.evaluate('__prima'), nome + ': il caso c’è stato')
        else: agg.click()
        if scrive == 'eliminato':   # non torna da solo, lo dice, e l'audio resta per un altro appunto
            ok(attesa(lambda: pg.wait_for_function("() => document.querySelector('#avvisi').textContent.includes('Non ho potuto aggiungere il testo')", timeout=15000)), nome + ': lo dice'); ok(pg.evaluate(NOTE) == [] and pg.evaluate(AUDIO) == 1, nome + ': resta eliminato, e l’audio resta (%s)' % pg.evaluate(NOTE)); ok(not pg.er, nome + ': nessun errore di pagina %s' % pg.er[:2]); ctx.close(); continue
        pg.locator('#avvisi .avviso', has_text='Trascrizione aggiunta').wait_for(); n = pg.evaluate(NOTE)
        ok(len(n) == 1, nome + ': un appunto solo (%s)' % [x[0] for x in n]); t = next((x[1] for x in n if x[0] == 'Cellula'), ''); ok(all(t.count(x) == 1 for x in attese), nome + ': c’è tutto, una volta (%r)' % t)
        if riaperto or not chiuso: ok(pg.locator('.appunto-testo').last.input_value().strip() == t.strip(), nome + ': e nella casella aperta si vede')
        ok(attesa(lambda: attendi_async(pg, '() => (%s)().then(n => n === 0)' % AUDIO)), nome + ': l’audio si toglie, il testo è al sicuro')
        if chiuso:   # «Crea domande e carte» dell'avviso, con l'AI che risponde quando l'appunto è cambiato ancora
            pg.evaluate("() => { window.aiDomande = (a, f) => { window.__f = f; }; }"); pg.locator('#avvisi .avviso', has_text='Trascrizione aggiunta').get_by_role('button', name='Crea domande').click(); pg.wait_for_function('() => window.__f')
            pg.evaluate("() => { const x = Stato.prendi('ap-1'); Appunti.salva({ ...x, testo: x.testo + '\\nAncora dopo.' }); __f(['Cos’è? :: Un doppio strato']); }"); n = pg.evaluate(NOTE); ok(len(n) == 1 and all(n[0][1].count(x) == 1 for x in attese + ['Ancora dopo.', '## Domande\nCos’è? :: Un doppio strato']), nome + ': anche le domande vanno nell’appunto di adesso (%d appunti, %r)' % (len(n), n[0][1][-70:]))
        ok(not pg.er, nome + ': nessun errore di pagina %s' % pg.er[:2]); ctx.close()
    b.close()
srv.shutdown(); print('TUTTO OK' if not err else 'FALLITI: %d' % len(err)); raise SystemExit(bool(err))
