"""La risposta scritta in una lezione, e l'app che va dietro o si chiude subito dopo l'ultima lettera (26/12/2026, R29): alla riapertura è ancora nel campo. Tre uscite (comune.py, USCITE).
Una lezione di statistica (italiano) e una di economia (inglese), nell'app vera senza chiave AI. Niente servizi esterni. Pensata per il job WebKit: niente CDP."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, USCITE, LENTA, apri_app, testimone, esci_e_riapri, MASCOTTE_SPENTA
srv, BASE = servi(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); URL = ruolo_url(BASE + 'index.html', 'owner'); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
CASI = (('Statistica', 'Perché una statistica varia?', 'Perché ogni campione è diverso, e la media cambia con lui.'), ('Economics', 'Why does demand fall when price rises?', 'Because some buyers switch to a cheaper substitute.'))
LEZIONE = """async ([m, q]) => { await caricaChunk('lezione.js', () => typeof Lezione !== 'undefined'); const testo = [m + '. ' + q + ' Testo della pagina.'];
  Stato.salva({ id: 'l2', type: 'libro', updatedAt: 0, nome: m, materia: m, fonte: 'auto', mappa: null, pdf: [{ nome: 's.pdf', id: 'locale-l2', versione: 'v1', pagine: 1 }] }); await TestoPdf.inCache('bib:locale-l2', 'eol', testo);
  Stato.salva({ id: Lezione.idDi('l2', [1]), type: 'lezione', v: 1, updatedAt: 0, fileId: 'l2', pagine: [1], titolo: m, materia: m, livello: 'media', pos: 0,
    schermate: [{ concetto: m, pagine: [1], livello: 'media', testo: 'Testo della lezione [p. 1].', domande: [{ q, giusta: 'Risposta attesa [p. 1].', perche: true, esiti: [] }] }] }); await Stato.scritto(); }"""
APRI = "async () => { await caricaChunk('lezione.js', () => typeof Lezione !== 'undefined'); void Lezione.apri('l2', [1]); }"
with sync_playwright() as p:
    b = p.chromium.launch()
    for uscita in USCITE:
        for materia, domanda, risposta in CASI:
            n = '%s, %s: ' % (uscita, materia); ctx = b.new_context(bypass_csp=True, viewport={'width': 414, 'height': 896}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce'); ctx.add_init_script(MASCOTTE_SPENTA)
            pg = apri_app(ctx, URL); testimone(pg); pg.evaluate(LEZIONE, [materia, domanda]); pg.evaluate(APRI); campo = pg.locator('.lz-dom textarea'); campo.wait_for(timeout=15000)
            if 'lento' in uscita: pg.evaluate(LENTA, 60000)
            campo.press_sequentially(risposta)
            pg, c, er = esci_e_riapri(ctx, pg, uscita, URL); ok(c, n + 'ciò che era già salvato c’è ancora (se manca, è la prova a non funzionare in questo browser)')
            pg.evaluate(APRI); campo = pg.locator('.lz-dom textarea'); campo.wait_for(timeout=15000); r = campo.input_value(); ok(r == risposta, n + 'la risposta c’è tutta, fino all’ultima lettera (%r)' % r)
            ok(not er and not pg.er, n + 'nessun errore di pagina %s' % (er + pg.er)[:2]); ctx.close()
    b.close()
srv.shutdown(); print('TUTTO OK' if not err else 'FALLITI: %d' % len(err)); raise SystemExit(bool(err))
