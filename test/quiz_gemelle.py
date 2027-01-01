"""Domande gemelle nella coda del piano (09/12/2026, collaudo con AI vera, seme 1: 4 doppioni su 18 pronte).
Il controllo «quasi uguale» guarda solo le parole della domanda: «Quale parametro è necessario per…» e «Quale parametro viene
utilizzato per…», sulla stessa frase citata e con la stessa risposta, passavano entrambe.
- A: CodaQuizQualita.gemella riconosce le coppie vere del collaudo (stessa frase + stessa risposta, anche «31,50» / «31.50»).
- B: e non tocca le coppie diverse: stessa frase ma risposta diversa (intercetta / pendenza), frasi diverse.
- E (10/12, collaudo notturno fisica-it v6: 3 coppie su 12 nella stessa unità): una risposta che contiene tutta l'altra (≥ 2 parole piene)
     sulla stessa frase citata è lo stesso fatto («Una scienza sperimentale» / «Una scienza sperimentale orientata alla descrizione…»);
     la frase in comune conta anche se non è la prima citazione. Fisica in italiano, biologia in inglese.
- F: e non tocca stessa frase con fatti diversi («Grandezze fisiche» / «L'operazione di misurazione»), né risposte di una sola parola piena.
- C: nella coda la gemella di un lotto si scarta (non entra nel quiz), conta come «doppione» nelle misure e l'unità si completa lo stesso.
- D: nessun errore JS."""
import os
from playwright.sync_api import sync_playwright
from comune import servi
from mock_cervello import MOCK_CERVELLO

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
url = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

CASI = r"""() => { const D = (domanda, giusta, cit) => ({ domanda, opzioni: [giusta, 'x1', 'x2', 'x3', 'x4'], esatta: 0, citazioni: [{ t: cit, f: 'p. 1' }] });
  const ESP = 'Check whether the gaps between two buses fit an exponential model whose decay rate is 0.05.';
  const WP = 'The plumber asks $25.50 for the visit and $40 for every hour, so the work alone costs 40x dollars after x hours.';
  const LIN = 'In the line y = a + bx, the number b tells how steep it is and a tells where it meets the vertical axis.';
  const DD = (domanda, giusta, cits) => ({ ...D(domanda, giusta, ''), citazioni: cits.map(t => ({ t, f: 'p. 1' })) });
  const FIS = 'La Fisica è una scienza sperimentale in cui si cerca di dare una descrizione matematica dei fenomeni a partire dall’osservazione.';
  const AQ = 'Aquaporins are membrane proteins that form selective water channels across the plasma membrane of many cells.';
  const MAN = 'Partendo da alcune relazioni fondamentali, è possibile manipolare le stesse matematicamente per dedurne altre.';
  const VAG = 'Queste leggi dedotte dai principi fondamentali debbono essere sottoposte a loro volta al vaglio dell’esperimento.';
  const OGG = 'Gli oggetti sono le grandezze fisiche e il metodo per quantificare gli stessi è l’operazione di misurazione delle grandezze.';
  const MIT = 'Mitochondria supply eukaryotic cells with most of their ATP; the citric acid cycle runs inside the mitochondrial matrix.';
  const g = CodaQuizQualita.gemella;
  return {
    param: g(D('Quale parametro è necessario definire per testare se i dati seguono una distribuzione esponenziale?', 'Il parametro di decadimento.', ESP),
             D('Quale parametro viene utilizzato per testare se gli intervalli fra gli autobus seguono una distribuzione esponenziale?', 'Parametro di decadimento', ESP)),
    wp: g(D('Un idraulico applica una tariffa di 40$ all’ora più un costo fisso di 25,50$. Quale equazione?', 'y = 25,50 + 40x', WP),
          D('Un idraulico applica un costo fisso di 25.50$ e una tariffa di 40$ per ogni ora. Scrivi l’equazione.', 'y = 25.50 + 40x', '2. ' + WP)),
    lin: g(D('Nell’equazione lineare y = a + bx, quale componente determina l’intersezione con l’asse y?', 'Il valore costante a', LIN),
           D('Data l’equazione lineare y = a + bx, quale affermazione descrive il ruolo del coefficiente b?', 'Rappresenta la pendenza della retta.', LIN)),
    altre: g(D('Quale parametro è necessario definire per testare se i dati seguono una distribuzione esponenziale?', 'Il parametro di decadimento.', ESP),
             D('Quale parametro è necessario definire per testare la distribuzione esponenziale dei dati?', 'Il parametro di decadimento.', LIN)),
    vuote: g(D('Domanda senza citazione qualsiasi', 'Uno', ''), D('Domanda senza citazione qualsiasi', 'Uno', '')),
    // E/F (10/12)
    contiene: g(D('Che tipo di scienza è la Fisica secondo la sua definizione fondamentale?', 'Una scienza sperimentale', FIS),
                D('Qual è la natura fondamentale della Fisica in base alle sue caratteristiche costitutive?', 'Una scienza sperimentale orientata alla descrizione matematica dei fenomeni', FIS)),
    contieneEn: g(D('What is the main function of aquaporins in the cell membrane?', 'Water channels', AQ),
                  D('Which role do aquaporins play in transport across the plasma membrane?', 'They form selective water channels across the membrane', AQ)),
    seconda: g(DD('A quale controllo devono essere sottoposte le leggi dedotte dai principi fondamentali?', 'Al vaglio dell’esperimento', [MAN, VAG]),
               D('Quale passaggio finale devono subire le leggi dedotte per accertarne la validità?', 'Il vaglio dell’esperimento', VAG)),
    fattiDiversi: g(D('Come vengono definiti gli oggetti osservati nella ricerca fisica?', 'Grandezze fisiche', OGG),
                    D('Qual è il metodo per associare quantità matematiche agli oggetti osservati?', 'L’operazione di misurazione delle grandezze', OGG)),
    unaParola: g(D('Which organelle produces most of the ATP of the cell?', 'Mitochondria', MIT),
                 D('Where does the citric acid cycle take place in eukaryotic cells?', 'Mitochondria matrix', MIT)) }; }"""

# avvolge il mock: la seconda domanda di ogni lotto è la gemella della prima (stessa frase, stessa risposta, domanda parafrasata)
GEMELLE = r"""
window.mockGemelle = () => { const base = mockCervello({ prov: 'mock' });
  return async (m, o) => { const r = await base(m, o);
    if (r.j && Array.isArray(r.j.domande) && r.j.domande.length > 1) { const [a, b] = r.j.domande; b.o = [a.o[0], ...b.o.slice(1)]; b.q = 'Secondo il testo letto, che cosa viene dichiarato in modo esplicito su questo punto?'; }
    return r; }; };
0
"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx.route('https://**/*', lambda r: r.abort()); ctx.add_init_script(MOCK_CERVELLO)
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(url); pg.wait_for_selector('.tabbar')
    pg.evaluate("caricaStrumentiQuiz()"); pg.wait_for_function("() => typeof CodaQuiz !== 'undefined' && typeof CodaQuizRunner !== 'undefined'")
    c = pg.evaluate(CASI)
    ok(c['param'] and c['wp'], 'A: le gemelle del collaudo sono riconosciute (parametro %s, equazione %s)' % (c['param'], c['wp']))
    ok(not c['lin'] and not c['altre'] and not c['vuote'], 'B: stessa frase con risposta diversa, frasi diverse o senza citazione: non gemelle (%s)' % c)
    ok(c['contiene'] and c['contieneEn'] and c['seconda'], 'E: risposta contenuta nell’altra sulla stessa frase, anche non prima citazione (IT %s, EN %s, seconda %s)' % (c['contiene'], c['contieneEn'], c['seconda']))
    ok(not c['fattiDiversi'] and not c['unaParola'], 'F: stessa frase con fatti diversi o risposta di una sola parola piena: non gemelle (%s, %s)' % (c['fattiDiversi'], c['unaParola']))
    pg.evaluate(GEMELLE)
    a = pg.evaluate("""async () => { const acc = CodaQuiz.accountAttuale(); await CodaQuiz.svuotaTutto();
      const l = await CodaQuizRunner.creaDaTesto(acc, 'Il test del chi quadrato confronta frequenze osservate e attese in ogni cella della tabella. Con 2 gradi di libertà e alfa 0,05 il valore critico è 5,99 secondo la tabella.', { quantita: 3, materia: 'Statistica', maxPerBatch: 2 }, 'gemelle');
      const chiama = mockGemelle(), esiti = []; let r, k = 0;
      do { r = await CodaQuizRunner.avanza(acc, 'gemelle', { chiama, soloLavori: [l.id] }); esiti.push(r.esito); } while (r.esito === 'checkpoint' && ++k < 8);
      const x = (await CodaQuiz.lista(acc)).find(y => y.id === l.id), ds = x.risultati || [];
      const coppie = ds.flatMap((q, i) => ds.slice(i + 1).filter(y => CodaQuizQualita.gemella(q, y)).map(() => i));
      return { esiti, stato: x.stato, pronte: ds.length, coppie, giuste: ds.map(d => d.opzioni[0]),
        doppioni: (x.checkpoint || []).reduce((t, c) => t + (c.misure || []).filter(m => m.fase === 'esito').reduce((s, m) => s + ((m.motivi || {}).doppione || 0), 0), 0),
        ottenute: (x.checkpoint || []).map(c => c.ottenute) }; }""")
    ok(a['coppie'] == [] and len(set(a['giuste'])) == a['pronte'], 'C: nel quiz nessuna gemella (%s, %s)' % (a['coppie'], a['giuste']))
    ok(a['doppioni'] >= 1 and all(o <= 1 for o in a['ottenute'][:1]), 'C: la gemella conta come «doppione» e non come ottenuta (%d, ottenute %s)' % (a['doppioni'], a['ottenute']))
    ok(a['stato'] == 'completato' and a['pronte'] == 3, 'C: l’unità si completa 3/3 (%s, %d, %s)' % (a['stato'], a['pronte'], a['esiti']))
    ok(not pagina_err, 'D: nessun errore JS (%s)' % pagina_err[:2])
    b.close()

print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
raise SystemExit(1 if err else 0)
