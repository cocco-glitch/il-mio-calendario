"""Data d'esame alla creazione (21/12/2026, voce approvata dall'utente via B; analisi SCOUT 15 punto 4).
Un piano con l'esame entro 14 giorni, creato e subito ricalcolato senza cambiare nulla, deve restare identico: stesso stato
(ottimale/serrato/critico) e stessi ripassi. Prima la creazione calcolava la ritenzione senza la propria data d'esame (il piano non
era ancora salvato, quindi non era tra gli esami noti: 0,88), il Ricalcola sì (0,95 nei 14 giorni prima dell'esame): più ripassi
e lo stato passava da «ottimale» a «serrato» o «critico». Regola generale, nessun libro in particolare: indici di due materie.
E (21/12, SCOUT 18 n. 12: 07-pianocrea.ts aveva 1 test sull'oggetto) lo stesso dal MODULO vero «Crea piano» (PianiAI.apri), come lo
studente: materia nuova, indice incollato, data d'esame fra 14 giorni, «Ordine» = «Prima i prerequisiti» (AI finta) → Crea → il piano porta la logica scelta → Ricalcola
senza cambi = stesso stato, stesse voci, stessa logica. Caso d'errore: il calcolo del piano si rompe a metà → «Piano non creato: …»
nel modulo, nessun piano salvato, modulo aperto con i campi com'erano (si può riprovare).
25/12: l'orologio è fissato alle 09:00Z (di sera di oggi resta poco, i 14 giorni non bastano, il modulo chiede cosa togliere e il test era rosso solo di sera).
F lo stesso modulo alle 17:22Z: mostra la scelta dei tagli, non crea niente di nascosto, e dopo la scelta il piano si crea."""
import os
from playwright.sync_api import sync_playwright
from comune import conferma_ricalcolo, ricalcolo_pronto, servi, chiudi_rete, MASCOTTE_SPENTA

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
    pg.get_by_role('button', name='Altre azioni del piano').first.click(position={'x': 6, 'y': 10}); pg.wait_for_selector('.tendina-menu')
    pg.locator('.tendina-menu button', has_text='Ricalcola').first.click()
    ricalcolo_pronto(pg)
    rev = pg.evaluate("id => Studio.pkPiani().find(p => p.id === id).rev || 0", pid)
    conferma_ricalcolo(pg)
    pg.wait_for_function("([id, r]) => (Studio.pkPiani().find(p => p.id === id).rev || 0) > r", arg=[pid, rev], timeout=30000)

OROLOGIO = "{const D=Date,k=D.parse('%s')-D.now();window.Date=class extends D{constructor(...a){a.length?super(...a):super(D.now()+k)}static now(){return D.now()+k}};}"

with sync_playwright() as pw:
    srv, base = servi(os.path.join(RAD, 'dist'))
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    ctx.add_init_script(OROLOGIO % '2026-12-25T09:00:00Z'); ctx.add_init_script(MASCOTTE_SPENTA); chiudi_rete(ctx, forza=True)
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
    # E. dal modulo vero «Crea piano» (07-pianocrea.ts), come lo studente
    def modulo(pg, nome, indice):
        pg.evaluate("() => { document.querySelectorAll('dialog, .visore, .foglio-sfondo, .aiuto').forEach(x => x.remove()); Studio.pkPiani().forEach(p => Studio.nascondiPiano(p.id, true)); PianiAI.apri(false); }")
        pg.wait_for_selector('.pai-materia')
        blk = pg.locator('.pai-materia').first; sel = blk.locator('.campo-materia select')
        ok(sel.count() == 1, 'E %s: scelta della materia nel modulo' % nome); sel.select_option('__nuova__')
        blk.locator('input.campo-materia-nuova').fill(nome)
        pg.locator('details.pai-avanzate > summary').click(); pg.locator('details.pai-indice > summary').click()
        blk.locator('textarea[aria-label="Indice del libro"]').fill(indice)
        pg.locator('.pai-riga-data input[type=date]').fill(pg.evaluate("() => ymd(piuGiorni(oggi(), 14))"))
        pg.locator('.pai-base input[aria-label="Ore al giorno"]').fill('1')
    piani = lambda pg: pg.evaluate("() => Studio.pkPiani().filter(p => !p.deleted).length")
    # AI finta (annotazione come test/ricalcola_ordine.py): con l'AI «Ordine» offre anche le logiche che non sono il predefinito
    pg.evaluate("() => { window.__annota = t => { const r = [...t.matchAll(/^(U\\d+) \\| [^|]* \\| (.+)$/gm)], nomi = [...new Set(r.map(x => x[2].trim()))], ult = {}, out = nomi.map((n, i) => 'A' + (i + 1) + '=' + n);"
                " for (const x of r) { const a = x[2].trim(); out.push(x[1] + '|3|0|0|A' + (nomi.indexOf(a) + 1) + '|' + (ult[a] || '-') + '|' + a.toLowerCase()); ult[a] = x[1]; } return out.join('\\n') + '\\nFINE'; };"
                " Dominio.senzaAI = () => false; IA.testo = async m => ({ testo: window.__annota(m.map(x => x.content).join('\\n')) }); }")
    # una materia già salvata: il modulo mostra sempre la tendina con «＋ Nuova materia…» (senza materie c'è solo il campo di testo)
    pg.evaluate("() => Stato.salva({ id: 'mat-BIO', type: 'materia', updatedAt: 0, codice: 'BIO', nome: 'Biologia' })")
    ids0 = pg.evaluate("() => Studio.pkPiani().map(p => p.id)"); n0 = piani(pg)
    modulo(pg, 'Anatomia', INDICI['BIO'].replace('\\n', '\n'))
    ordine = pg.locator('.pai-base select[aria-label="Ordine dei materiali"]')
    ok(ordine.count() == 1, 'E «Ordine» nel modulo, sotto la data d\'esame')
    ordine.select_option('prereq')
    pg.locator('.foglio-testa button.forte', has_text='Crea').last.click()
    pg.wait_for_function("n => Studio.pkPiani().filter(p => !p.deleted).length > n && !document.querySelector('.pai-materia')", arg=n0, timeout=30000)
    nuovi = pg.evaluate("ids => Studio.pkPiani().map(p => p.id).filter(id => !ids.includes(id))", ids0); pid = nuovi[0]
    ok(len(nuovi) == 1, 'E un solo piano nuovo dal modulo (%s)' % nuovi)
    prima = pg.evaluate(FOTO_PIANO, pid); lg = pg.evaluate("id => Studio.pkPiani().find(p => p.id === id).vincoliAI.logica", pid)
    ok(lg == 'prereq', 'E il piano creato dal modulo porta l\'«Ordine» scelto (logica %s)' % lg)
    ricalcola(pg, pid); dopo = pg.evaluate(FOTO_PIANO, pid)
    ok(prima == dopo and pg.evaluate("id => Studio.pkPiani().find(p => p.id === id).vincoliAI.logica", pid) == 'prereq',
       'E dal modulo: Ricalcola senza cambi = stesso piano (%s → %s)' % (prima, dopo))
    # E errore: il calcolo si rompe a metà (eccezione dentro creaPiano) → messaggio nel modulo, nessun piano, campi intatti
    n1 = piani(pg)
    modulo(pg, 'Istologia', INDICI['STA'].replace('\\n', '\n'))
    pg.evaluate("() => { window.__crea = Pianificatore.creaPiano; let k = 0; Pianificatore.creaPiano = async (...a) => { if (++k > 1) throw new Error('spazio esaurito sul dispositivo'); return window.__crea(...a); }; }")
    pg.locator('.foglio-testa button.forte', has_text='Crea').last.click()
    pg.wait_for_function("() => /Piano non creato/.test(document.querySelector('.foglio')?.innerText || '')", timeout=30000)
    t = pg.locator('.foglio').last.inner_text()
    ok('Piano non creato: ' in t and 'spazio esaurito' in t, 'E errore: messaggio chiaro nel modulo («%s»)' % [x for x in t.split('\n') if 'non creato' in x][:1])
    ok(piani(pg) == n1, 'E errore: nessun piano salvato a metà (%d → %d)' % (n1, piani(pg)))
    ok(pg.locator('.pai-materia input.campo-materia-nuova').first.input_value() == 'Istologia' and pg.locator('.foglio-testa button.forte', has_text='Crea').last.is_enabled(),
       'E errore: il modulo resta aperto con i campi com\'erano, «Crea» si può ritoccare')
    pg.evaluate("() => { Pianificatore.creaPiano = window.__crea; }")
    ok(not perr, 'nessun errore di pagina (%s)' % perr[:2])
    ctx.close()
    # F. la sera
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); ctx.add_init_script(OROLOGIO % '2026-12-25T17:22:00Z'); ctx.add_init_script(MASCOTTE_SPENTA); chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); perr = []; pg.on('pageerror', lambda e: perr.append(str(e))); pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => { Dominio.senzaAI = () => true; localStorage.setItem('imc-profilo-bio', JSON.stringify({ cronotipo: 'intermedio', oreSonnoMedie: '7-9', bloccoMin: 45 })); return Stato.salva({ id: 'mat-BIO', type: 'materia', updatedAt: 0, codice: 'BIO', nome: 'Biologia' }); }")
    n2 = piani(pg); modulo(pg, 'Anatomia', INDICI['BIO'].replace('\\n', '\n')); pg.locator('.foglio-testa button.forte', has_text='Crea').last.click()
    pg.wait_for_selector('.pai-gradino', timeout=30000)
    testo = pg.locator('.foglio').last.inner_text(); ok('Le ore non bastano: scegli cosa togliere' in testo and pg.locator('.pai-gradino').count() >= 2, 'F di sera, stesso modulo: dice che le ore non bastano e mostra i tagli (%d)' % pg.locator('.pai-gradino').count())
    ok(piani(pg) == n2 and pg.locator('.pai-materia').count() == 1, 'F nessun piano creato di nascosto, il modulo resta aperto (%d → %d)' % (n2, piani(pg)))
    ids = pg.evaluate("() => Studio.pkPiani().map(p => p.id)"); g = pg.locator('.pai-gradino.consigliato'); g = g.first if g.count() else pg.locator('.pai-gradino').last; g.click()
    pg.wait_for_function("n => Studio.pkPiani().filter(p => !p.deleted).length > n && !document.querySelector('.pai-materia')", arg=n2, timeout=30000)
    r = pg.evaluate("ids => Studio.pkPiani().filter(p => !ids.includes(p.id)).map(p => [(p.gradino || {}).g || 0, p.giorni.flatMap(g => g.voci).length])", ids); ok(len(r) == 1 and r[0][0] > 1 and r[0][1] > 0, 'F scelto il taglio, nasce un piano solo, con quel taglio e le sue voci (%s)' % r)
    ok(not perr, 'F nessun errore di pagina (%s)' % perr[:2])
    b.close(); srv.shutdown()

print('\nData d\'esame alla creazione: %s' % ('TUTTO OK' if not err else 'ERRORI: %d' % len(err)))
raise SystemExit(1 if err else 0)
