"""05/12 (simulazione studente, intervento 3): schermata di avanzamento di «Prepara i quiz dell'esame».
Con o.tutte il foglio della coda mostra in cima un anello (pronte su richieste delle unità del piano), quattro fasi
(Leggo il libro, Scrivo, Controllo, Pronti), un messaggio e un solo pulsante principale; stato dell'AI, coda ed errori
vanno in «Avanzate» (chiuso dopo l'avvio). Il foglio aperto da altri ingressi (Crea › piano) resta com'era.
Servizi simulati: IA.chiedi → mockCervello (scrittura, revisore cieco) con 250 ms di latenza; rete esterna bloccata."""
import functools, http.server, os, threading, time
from playwright.sync_api import sync_playwright
from comune import servi
from mock_cervello import MOCK_CERVELLO

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

INDICE = '\\n'.join('1.%d Argomento %d ..... %d' % (s, s, 1 + (s - 1) * 10) for s in (1, 2, 3))
PREP = """async () => {
  await caricaChunk('piano-mappa.js', () => typeof MappaPiano !== 'undefined'); await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined');
  await caricaStrumentiQuiz(); await CodaQuiz.svuotaTutto(); const acc = CodaQuiz.accountAttuale();
  const g = ymd(piuGiorni(oggi(), 40)), fin = [1,2,3,4,5,6,0].map(g => ({ giornoSettimana: g, oraInizio: '15:00', oraFine: '19:00' }));
  const v = { materiaCodice: 'B', archetipo: 'scienze_sperimentali', sorgentiDriveIds: [], dataTarget: g, livelloPartenza: 'da_zero', livelloObiettivo: 4, finestreSettimanali: fin, maxOreGiorno: 3 };
  const r = await Pianificatore.creaPiano(v, PianiAI.dipendenze({ usaAI: false, testoIndice: '%s', materia: 'Biologia', titolo: 'Piano esame' }));
  PianiAI.salvaPiano(r.piano);
  IA.impostaChiave('groq', 'gsk_' + 'x'.repeat(48));
  const buono = mockCervello({ modello: 'mock-ok' });
  IA.chiedi = async (m, fase, o) => { await new Promise(z => setTimeout(z, 250)); return buono(m, { ...(o || {}), fase }); };
  const T = s => s + ' La membrana cellulare contiene un doppio strato di fosfolipidi con proteine di trasporto selettivo.\\n\\nIl trasporto attivo usa ATP per spostare ioni contro gradiente.';
  // 08/12 (U-076): come i lavori veri di un piano (`lavoriDaPiano`), ogni lavoro porta il `microstep` della sua unità: l'HUD conta mancanti le unità spuntate senza lavoro
  const unita = PianificazioneQuiz.daPianoAI(r.piano, (x, y) => Studio.dataVoce(x, y, r.piano.id));
  for (const [i, u] of unita.slice(0, 3).entries())
    await CodaQuizRunner.creaDaTesto(acc, T('Unità ' + (i + 1)), { quantita: 2, materia: 'Biologia', argomento: u.titolo, step: '1.' + (i + 1), microstep: u.micro.id, maxPerBatch: 2, pianoId: r.piano.id });
  return r.piano.id;
}""" % INDICE
HUD = """() => { const s = document.querySelector('[data-avanzamento]'); if (!s || s.hidden) return null;
  const a = s.querySelector('svg.anello'), f = [...s.querySelectorAll('.fasi li')];
  return { anello: a && a.getAttribute('aria-label'), msg: s.querySelector('.msg').textContent, msg2: s.querySelector('.msg2').textContent,
    fasi: f.map(x => x.className), ora: (f.find(x => x.getAttribute('aria-current')) || {}).textContent || '',
    bottoni: [...s.querySelectorAll('button')].map(b => b.textContent), unita: s.querySelectorAll('.unita li').length, fatto: s.classList.contains('fatto') }; }"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx.add_init_script(MOCK_CERVELLO)
    ctx.route('https://**/*', lambda r: r.abort())
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
    pid = pg.evaluate(PREP)

    # --- da altri ingressi (Crea › piano): niente schermata, foglio come prima ---
    pg.evaluate("(id) => CodaQuizUI.apri({ pianoId: id })", pid)
    pg.get_by_role('button', name='Genera nella coda').wait_for(timeout=20000); pg.wait_for_timeout(400)
    ok(pg.evaluate(HUD) is None and pg.locator('[data-avanzate]').count() == 0, 'senza «tutte»: nessuna schermata di avanzamento, coda in vista come prima')
    pg.evaluate("document.querySelectorAll('.visore, .foglio-sfondo').forEach(x => x.remove())")

    # --- «Prepara i quiz dell'esame»: schermata in cima ---
    pg.evaluate("(id) => CodaQuizUI.apri({ pianoId: id, tutte: true })", pid)
    pg.get_by_role('button', name='Genera nella coda').wait_for(timeout=20000); pg.wait_for_timeout(500)
    h0 = pg.evaluate(HUD)
    ok(h0 is not None and h0['anello'] == '0 di 6 domande pronte', 'anello iniziale: 0 di 6 (%s)' % (h0 and h0['anello']))
    ok(h0 and 'Riprendi' in h0['bottoni'] and h0['unita'] == 3, 'un pulsante «Riprendi» e le 3 unità (%s)' % h0)
    ok(h0 and h0['fasi'][0] == 'ora' and h0['ora'] == 'Leggo il libro', 'fase iniziale: Leggo il libro (%s)' % (h0 and h0['fasi']))
    av = pg.locator('[data-avanzate]')
    ok(av.count() == 1 and 'Coda locale' in av.text_content() and not av.evaluate('d => d.open'), '«Avanzate» chiuso, con stato AI e coda locale dentro')
    ok(not pg.evaluate("document.documentElement.scrollWidth > innerWidth + 1"), 'a 360 px nessuno scorrimento laterale')
    vis = pg.locator('[data-avanzamento]').evaluate("s => { const r = s.getBoundingClientRect(); return r.top < innerHeight && r.bottom > 0; }")
    ok(vis, 'la schermata è in vista senza scorrere')

    # --- avvio: fasi e messaggi cambiano, poi «Pronti» ---
    pg.locator('[data-avanzamento] button', has_text='Riprendi').click()
    visti, t0, h = set(), time.time(), None
    while time.time() - t0 < 60:
        h = pg.evaluate(HUD)
        if h: visti.add(h['ora']); visti.add(h['msg'][:20])
        if h and h['fatto']: break
        pg.wait_for_timeout(120)
    print('   visti:', sorted(visti))
    ok('Scrivo' in visti and 'Controllo' in visti, 'durante la corsa le fasi Scrivo e Controllo si accendono (%s)' % sorted(visti))
    ok(any(x.startswith('Sto scrivendo') or x.startswith('Controllo le dom') or x.startswith('Quasi fatto') for x in visti), 'messaggio in parole semplici durante la corsa')
    ok(h and h['fatto'] and h['anello'] == '6 di 6 domande pronte' and h['msg'] == 'Pronti: 6 domande su 3 unità', 'fine: anello pieno, «Pronti: 6 domande su 3 unità» (%s)' % h)
    ok(h and h['fasi'] == ['fatta', 'fatta', 'fatta', 'ora'] and 'Torna al piano' in h['bottoni'] and 'Riprendi' not in h['bottoni'], 'fase Pronti, pulsante «Torna al piano» (%s)' % (h and h['bottoni']))
    ok(not pg.evaluate("document.documentElement.scrollWidth > innerWidth + 1"), 'a fine corsa nessuno scorrimento laterale')
    pg.screenshot(path=os.environ.get('IMC_SCREEN', '/tmp/avanzamento_esame.png'))
    pg.locator('[data-avanzamento] button', has_text='Torna al piano').click(); pg.wait_for_timeout(400)
    ok(pg.locator('.foglio [data-avanzamento]').count() == 0, '«Torna al piano» chiude il foglio')
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'ERRORI: %d' % len(err))
