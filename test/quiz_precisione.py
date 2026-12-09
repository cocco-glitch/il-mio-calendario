"""Precisione delle domande a 0 token (09/12/2026, motore quiz · precisione 80-90%).
Casi veri dalle domande PRONTE del collaudo con AI vera giudicate alla cieca da Opus e Sonnet (banco test/corpus/banco_filtro.py):
- A: «perché è sbagliata» SCAMBIATI fra due distrattori numerici («(8 – 1)» spiega 7, non 6) → riordinati in locale, la domanda resta.
- B: spiegazioni che rimandano a un'altra opzione senza poterle riordinare (11.4, df di 4×2: «(4 – 1 + 2 – 1)» = 4 accanto a 7) → scartata.
- C: distrattori equivalenti «y = 20 + 50x» e «y = 50x + 20» → scartata; «0,5» e «0.50» → scartata; formule diverse → nessun problema.
- D: termini inglesi in domanda/opzioni («Linear regression and correlation», «task») → scartata con «parole inglesi»;
     nomi propri di enti («U.S. Department of Homeland Security») e prestiti d'uso («word processing», «test», «feedback») → nessun problema.
- E: spiegazioni testuali scambiate (l'opzione è citata per intero nella spiegazione dell'altra) → riordinate.
- F: nessun errore JS."""
import os
from playwright.sync_api import sync_playwright
from comune import servi

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

FONTE = ('The degrees of freedom for the test of homogeneity are (number of columns - 1). The cost is a fixed fee plus an hourly rate. '
         'The instructors receive a fixed amount per class and an amount for each student. Structured interviews have higher validity than unstructured ones.')
CIT = [{'t': 'The degrees of freedom for the test of homogeneity are (number of columns - 1).'}]
E = ['Cosa chiede: i gradi di libertà', 'Il concetto: colonne meno uno', 'Passaggio 1: 4 colonne', 'In sintesi: df = colonne - 1']

def mcq(q, o, ew):
    return {'t': 'mcq', 'lv': 'Applicativo', 'q': q, 'o': o, 'e': E, 'ew': ew, 'cit': CIT}

CASI = {
    'A': mcq('Quanti gradi di libertà ha un test di omogeneità con 4 colonne e 2 righe?', ['3', '8', '4', '7', '6'],
             ['Errore di calcolo moltiplicando le dimensioni senza sottrarre 1 (4 × 2).', 'Confonde i gradi di libertà con il numero di colonne, 4.',
              'Errore di conteggio: somma colonne e righe (4 + 2).', 'Considera il numero di celle meno uno (8 – 1).']),
    'B': mcq('Quanti gradi di libertà ha un test di omogeneità con 4 colonne e 2 righe?', ['3', '8', '4', '7', '6'],
             ['Errore di calcolo moltiplicando le dimensioni senza sottrarre 1 (4 × 2).', 'Errore confondendo i gradi di libertà con il numero totale di colonne.',
              'Errore sommando anziché moltiplicare i termini (4 – 1 + 2 – 1).', 'Errore considerando il numero totale di celle meno uno (8 – 1).']),
    'C1': mcq('Quale equazione descrive il compenso y di un istruttore con x studenti?', ['y = 50 + 20x', 'y = 20 + 50x', 'y = 50x + 20', 'y = 70x', 'y = 20x'],
              ['Scambia quota fissa e quota per studente.', 'Scambia i coefficienti.', 'Somma le due quote.', 'Dimentica la quota fissa.']),
    'C2': mcq('Quale frazione dei casi resta dopo il primo dimezzamento?', ['0,5', '0.50', '0,25', '0,75', '1'], ['Uguale alla corretta.', 'Doppio dimezzamento.', 'Complemento.', 'Nessun dimezzamento.']),
    'C3': mcq('Quale equazione descrive il compenso y di un istruttore con x studenti?', ['y = 50 + 20x', 'y = 20 + 50x', 'y = 70x', 'y = 20x', 'y = 50x'],
              ['Scambia quota fissa e quota per studente.', 'Somma le due quote.', 'Dimentica la quota fissa.', 'Usa la quota fissa come quota per studente.']),
    'D1': mcq('Quale strumento grafico aiuta a capire se due variabili sono legate?', ['Linear regression and correlation', 'Istogramma', 'Diagramma a torta', 'Box plot', 'Tabella di frequenza'],
              ['Mostra una sola variabile.', 'Mostra proporzioni.', 'Mostra la distribuzione.', 'Conta le frequenze.']),
    'D2': mcq('Secondo McGregor, che cosa caratterizza la Teoria X?', ['Controllo stretto di ogni task', 'Autonomia del personale', 'Lavoro di gruppo', 'Fiducia reciproca', 'Delega ampia'],
              ['È la Teoria Y.', 'È la Teoria Y.', 'È la Teoria Y.', 'È la Teoria Y.']),
    'D3': mcq('Quale agenzia federale coordina la U.S. Department of Homeland Security Investigations Division?', ['Il Dipartimento della Sicurezza Interna', 'Il Dipartimento di Giustizia federale', 'Il Dipartimento della Difesa nazionale', 'Il Dipartimento del Tesoro federale', 'L’Agenzia spaziale nazionale USA'],
              ['Si occupa di processi.', 'Si occupa di difesa.', 'Si occupa di finanze.', 'Si occupa di spazio.']),
    'D4': mcq('Quanto costa un servizio di word processing con tariffa oraria e costo fisso, dopo il test di feedback?', ['y = 32x + 31,50', 'y = 31,50x + 32', 'y = 32x', 'y = 31,50x', 'y = 63,50x'],
              ['Scambia i coefficienti.', 'Dimentica il costo fisso.', 'Usa il costo fisso come tariffa.', 'Somma i due valori.']),
    'E': mcq('Che cosa hanno in più le interviste strutturate rispetto a quelle libere?', ['Una validità più alta', 'Un costo più basso', 'Una durata maggiore', 'Meno domande', 'Più candidati'],
             ['«Una durata maggiore» non c’entra: la fonte non ne parla.', '«Un costo più basso» non è indicato dalla fonte.',
              'Il numero di domande non cambia fra i due tipi.', 'Il numero di candidati non dipende dal tipo di intervista.']),
}

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_context(service_workers='block').new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
    pg.evaluate("async () => { await caricaStrumentiQuiz(); await caricaChunk('quiz-cervello.js', () => typeof FiltroQuiz !== 'undefined'); }")
    r = pg.evaluate("""([casi, fonte]) => Object.fromEntries(Object.entries(casi).map(([k, d]) => { const x = JSON.parse(JSON.stringify(d));
      return [k, { p: FiltroQuiz.controlla(x, fonte, []), ew: x.ew }]; }))""", [CASI, FONTE])
    A = r['A']
    ok(not A['p'] and A['ew'] == [CASI['A']['ew'][0], CASI['A']['ew'][1], CASI['A']['ew'][3], CASI['A']['ew'][2]],
       'A: spiegazioni scambiate fra «7» e «6» riordinate in locale, nessun problema (%s · %s)' % (A['p'], [x[:30] for x in A['ew']]))
    ok(any('non corrisponde alla sua opzione' in m for m in r['B']['p']), 'B: «(4 – 1 + 2 – 1)» accanto a «7» e «(8 – 1)» accanto a «6» → scartata (%s)' % r['B']['p'])
    ok(any('opzioni equivalenti' in m for m in r['C1']['p']), 'C1: «y = 20 + 50x» e «y = 50x + 20» equivalenti → scartata (%s)' % r['C1']['p'])
    ok(any('opzioni equivalenti' in m for m in r['C2']['p']), 'C2: «0,5» e «0.50» equivalenti → scartata (%s)' % r['C2']['p'])
    ok(not r['C3']['p'], 'C3: formule diverse → nessun problema (%s)' % r['C3']['p'])
    for k, parola in (('D1', 'regression'), ('D2', 'task')):
        ok(any(m.startswith('parole inglesi') and parola in m for m in r[k]['p']), '%s: «%s» → «parole inglesi» (%s)' % (k, parola, r[k]['p']))
    ok(not r['D3']['p'], 'D3: nome proprio di un ente in inglese → nessun problema (%s)' % r['D3']['p'])
    ok(not r['D4']['p'], 'D4: prestiti d’uso («word processing», «test», «feedback») → nessun problema (%s)' % r['D4']['p'])
    E2 = r['E']
    ok(not E2['p'] and E2['ew'][0] == CASI['E']['ew'][1] and E2['ew'][1] == CASI['E']['ew'][0],
       'E: spiegazioni testuali scambiate («un costo più basso» ↔ «una durata maggiore») riordinate (%s · %s)' % (E2['p'], [x[:25] for x in E2['ew']]))
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'ERRORI: %d' % len(err))
raise SystemExit(1 if err else 0)
