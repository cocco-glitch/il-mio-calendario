"""Data d'esame alla creazione (21/12/2026, voce approvata dall'utente via B; analisi SCOUT 15 punto 4).
Un piano con l'esame entro 14 giorni, creato e subito ricalcolato senza cambiare nulla, deve restare identico: stesso stato
(ottimale/serrato/critico) e stessi ripassi. Prima la creazione calcolava la ritenzione senza la propria data d'esame (il piano non
era ancora salvato, quindi non era tra gli esami noti: 0,88), il Ricalcola sì (0,95 nei 14 giorni prima dell'esame): più ripassi
e lo stato passava da «ottimale» a «serrato» o «critico». Regola generale, nessun libro in particolare: indici di due materie."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, MASCOTTE_SPENTA

RAD = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

# due materie diverse (⭐ universalità): biologia in italiano, statistica in inglese
INDICI = {
    'BIO': '1 La cellula 1\\n1.1 Membrana 1\\n1.2 Organelli 6\\n2 Energia 12\\n2.1 Respirazione 12\\n2.2 Fotosintesi 18\\n3 Genetica 24',
    'STA': '1 Descriptive statistics 1\\n1.1 Mean and median 1\\n1.2 Variance 7\\n2 Probability 13\\n2.1 Events 13\\n2.2 Bayes rule 19\\n3 Inference 25',
}
CREA = """async ([mat, indice, giorni, ore]) => {
  await caricaChunk('piano-mappa.js', () => typeof MappaPiano !== 'undefined'); await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined');
  Studio.pkPiani().forEach(p => Studio.nascondiPiano(p.id, true));
  const fin = [1,2,3,4,5,6,0].map(g => ({ giornoSettimana: g, oraInizio: '16:00', oraFine: '22:00' }));
  const v = { materiaCodice: mat, archetipo: 'scienze_sperimentali', sorgentiDriveIds: [], dataTarget: ymd(piuGiorni(oggi(), giorni)), livelloPartenza: 'da_zero',
    livelloObiettivo: 4, finestreSettimanali: fin, maxOreGiorno: ore };
  const r = await Pianificatore.creaPiano(v, PianiAI.dipendenze({ usaAI: false, testoIndice: indice, materia: mat, titolo: 'Esame ' + mat }));
  if (!r.piano) return { errore: r.fatt && r.fatt.stato };
  PianiAI.salvaPiano(r.piano); return { id: r.piano.id };
}"""
FOTO_PIANO = """id => { const p = Studio.pkPiani().find(x => x.id === id), v = p.giorni.flatMap(g => g.voci);
  return { stato: p.statoFattibilita, ripassi: v.filter(x => x.isRipassoFSRS).length, voci: v.length, nota: p.nota || '' }; }"""
APRI = "(id) => { document.querySelectorAll('.aiuto, .visore, .foglio-sfondo').forEach(x => x.remove()); UI.studioVista = 'piano'; UI.studioPiano = id; vai('studio'); }"

def ricalcola(pg, pid):
    pg.evaluate(APRI, pid); pg.wait_for_selector('[aria-label="Altre azioni del piano"]')
    pg.get_by_role('button', name='Altre azioni del piano').first.click(); pg.wait_for_selector('.tendina-menu')
    pg.locator('.tendina-menu button', has_text='Ricalcola').first.click()
    pg.wait_for_selector('.foglio select[aria-label="Ordine dei materiali"]')
    rev = pg.evaluate("id => Studio.pkPiani().find(p => p.id === id).rev || 0", pid)
    pg.locator('.foglio-testa button.forte', has_text='Ricalcola').click()
    pg.wait_for_function("([id, r]) => (Studio.pkPiani().find(p => p.id === id).rev || 0) > r && !document.querySelector('.foglio select[aria-label=\"Ordine dei materiali\"]')", arg=[pid, rev], timeout=30000)

with sync_playwright() as pw:
    srv, base = servi(os.path.join(RAD, 'dist'))
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    ctx.add_init_script(MASCOTTE_SPENTA); chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); perr = []; pg.on('pageerror', lambda e: perr.append(str(e)))
    pg.goto(base + 'index.html'); pg.wait_for_function("() => typeof Stato !== 'undefined' && !!document.querySelector('.tabbar')")
    pg.evaluate("() => { document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove()); Dominio.senzaAI = () => true;"
                " localStorage.setItem('imc-profilo-bio', JSON.stringify({ cronotipo: 'intermedio', oreSonnoMedie: '7-9', bloccoMin: 45 })); }")
    # esame fra 14 giorni (dentro la finestra dello 0,95) e fra 40 (fuori: controllo che non cambi nulla dove non c'era il difetto)
    for mat, giorni, ore in (('BIO', 14, 1), ('STA', 14, 1), ('BIO', 40, 1)):
        r = pg.evaluate(CREA, [mat, INDICI[mat], giorni, ore])
        if 'errore' in r: ok(False, '%s, esame fra %d giorni: piano non creato (%s)' % (mat, giorni, r['errore'])); continue
        prima = pg.evaluate(FOTO_PIANO, r['id']); ricalcola(pg, r['id']); dopo = pg.evaluate(FOTO_PIANO, r['id'])
        caso = '%s, esame fra %d giorni, %d h/giorno' % (mat, giorni, ore)
        ok(prima['stato'] == dopo['stato'], caso + ': Ricalcola senza cambi, stesso stato (%s → %s)' % (prima['stato'], dopo['stato']))
        ok(prima['ripassi'] == dopo['ripassi'] and prima['voci'] == dopo['voci'],
           caso + ': stessi ripassi e stesse voci (ripassi %d → %d, voci %d → %d)' % (prima['ripassi'], dopo['ripassi'], prima['voci'], dopo['voci']))
    ok(not perr, 'nessun errore di pagina (%s)' % perr[:2])
    b.close(); srv.shutdown()

print('\nData d\'esame alla creazione: %s' % ('TUTTO OK' if not err else 'ERRORI: %d' % len(err)))
raise SystemExit(1 if err else 0)
