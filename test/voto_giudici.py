"""14/12 fusione F2b (D3 = a, profilo Pro): con 3 o più lavori in parallelo (solo nell'artefatto) le domande sospese per un dubbio di risposta
passano a 3 giudici indipendenti (livello complex, senza cache); con almeno 2 voti pieni tornano pronte, altrimenti restano sospese col voto tentato.
⭐ universalità: stessa prova su due materie e due lingue (biologia in italiano, fisica in inglese); i giudici sono simulati e riconoscono la domanda
dal suo testo, non dalla posizione nel lotto.
A: con 1 lavoro (PWA, Automatica) niente giudici: le chiamate sono quelle di sempre.
B: con 3 lavori, domanda X 2 voti su 3 → pronta; domanda Y 1 voto su 3 → sospesa con «voto di 3 giudici: 1 su 3 a favore».
C: le chiamate dei giudici sono 3, livello complex e senza cache; le domande sane non vanno ai giudici.
D: un giudice che fallisce conta come voto contrario, il lotto non si ferma.
E: una domanda sospesa per esito incompleto (non è un dubbio di risposta) non va ai giudici e resta sospesa senza voto."""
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

FONTI = {
    'it': ('Biologia', 'membrana', [
        'La membrana plasmatica è formata da un doppio strato di fosfolipidi con proteine integrali e periferiche. '
        'Il trasporto attivo primario usa ATP per spostare ioni contro gradiente, come fa la pompa sodio-potassio.',
        'Il potenziale d\'azione nasce quando la depolarizzazione supera la soglia e si aprono i canali del sodio voltaggio-dipendenti.']),
    'en': ('Physics', 'momentum', [
        'The momentum of a body is the product of its mass and its velocity. In an isolated system the total momentum is conserved '
        'during any collision, whether elastic or inelastic.',
        'Kinetic energy is conserved only in elastic collisions; in inelastic collisions part of it becomes internal energy.']),
}

GIRO = r"""async ([materia, argomento, pagine, paralleli, favore, rotto]) => {
  await caricaStrumentiQuiz(); await caricaChunk('quiz-cervello.js', () => typeof CervelloQuiz !== 'undefined');
  Object.defineProperty(IA, 'paralleli', { configurable: true, get: () => paralleli });
  localStorage.removeItem('_mockCervello');
  const base = mockCervello({}), giudici = [], passi = [];
  const ids = us => us.split('DOMANDE:')[1].split('FONTI:')[0].trim().split(/\n\n(?=\d+\))/).map(b => +((b.match(/tok(\d+)a/) || [])[1] || 0));
  // domande 1 e 2 in dubbio nella revisione normale (il revisore cieco sceglie un distrattore); i giudici votano secondo `favore[id]` = giudici a favore
  const chiama = async (m, ruolo, o) => {   // stessa firma di IA.chiedi(messaggi, ruolo, opzioni)
    const sys = m[0].content, us = m[1].content;
    if (sys.includes('revisore severo')) {
      const lista = ids(us);
      if (o && o.livello === 'complex') {
        const g = giudici.length; giudici.push({ livello: o.livello, rifatta: o.rifatta, domande: lista });
        if (rotto && g === 0) throw new Error('giudice caduto');
        return mockCervello({ sbaglia: i => !(favore[lista[i]] || []).includes(g) })(m, ruolo, o);
      }
      const r = await mockCervello({ sbaglia: i => lista[i] === 1 || lista[i] === 2 })(m, ruolo, o);
      // domanda 3: esito incompleto anche al secondo giro (risposta vuota): sospesa per un motivo che non è un dubbio di risposta, non va ai giudici
      r.j.esiti.forEach((e, k) => { if (lista[k] === 3) e.risposta = ''; });
      return r;
    }
    return base(m, ruolo, o);
  };
  const r = await CervelloQuiz.daPagine({ materia, argomento, extra: '', nome: 'Libro', id: 'f1', n: 5, gia: [],
    pagine: pagine.map((testo, k) => ({ n: k + 1, testo })), chiama }, t => passi.push(t));
  const id = d => +((String(d.q).match(/tok(\d+)a/) || [])[1] || 0);
  return { giudici, passi, fasi: r.misure.map(m => m.fase), pronte: r.pronte.map(id).sort(), sospese: r.sospese.map(([d, mot]) => [id(d), mot]) };
}"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT')
    ctx.add_init_script(MOCK_CERVELLO)
    ctx.route('https://**/*', lambda r: r.abort())
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
    for lingua, (materia, argomento, pagine) in FONTI.items():
        print('[%s · %s]' % (materia, lingua))
        # domanda 1: giudici 0 e 2 a favore (2 su 3); domanda 2: solo il giudice 1 (1 su 3)
        favore = {'1': [0, 2], '2': [1]}
        a = pg.evaluate(GIRO, [materia, argomento, pagine, 1, favore, False])
        # chiamate di sempre: scrittura, revisore cieco, revisore delle correzioni, ripasso della sola domanda senza esito (10/12)
        ok(not a['giudici'] and a['fasi'] == ['genera', 'revisiona', 'revisiona', 'revisiona', 'esito'], 'A: con 1 lavoro niente giudici, chiamate di sempre (%s)' % a['fasi'])
        ok(sorted(x[0] for x in a['sospese']) == [1, 2, 3] and a['pronte'] == [4, 5], 'A: le 2 domande in dubbio e quella con esito incompleto restano sospese (%s)' % a['sospese'])
        g = pg.evaluate(GIRO, [materia, argomento, pagine, 3, favore, False])
        ok(g['pronte'] == [1, 4, 5], 'B: la domanda con 2 voti su 3 torna pronta (%s)' % g['pronte'])
        mot = dict(g['sospese'])
        ok(sorted(mot) == [2, 3] and 'voto di 3 giudici: 1 su 3 a favore' in mot[2] and "altra opzione" in mot[2],
           'B: quella con 1 voto resta sospesa e dice motivo e voto tentato (%s)' % g['sospese'])
        ok(len(g['giudici']) == 3 and all(x['livello'] == 'complex' and x['rifatta'] is True for x in g['giudici']),
           'C: 3 giudici, livello complex e senza cache (%s)' % g['giudici'])
        ok(all(sorted(x['domande']) == [1, 2] for x in g['giudici']), 'C/E: ai giudici vanno solo le domande in dubbio, non le sane né quella con esito incompleto')
        ok(mot.get(3, '').startswith('Esito incompleto') and 'giudici' not in mot.get(3, ''), 'E: la domanda con esito incompleto resta sospesa col suo motivo, senza voto (%s)' % mot.get(3))
        ok(any('Voto dei giudici: 1 su 2 tornano pronte' in t for t in g['passi']), 'C: il passo dice quante tornano pronte')
        # D: il primo giudice cade → la domanda 1 ha solo il voto del giudice 2 (1 su 3) e resta sospesa; nessun errore
        d = pg.evaluate(GIRO, [materia, argomento, pagine, 3, favore, True])
        ok(d['pronte'] == [4, 5] and sorted(x[0] for x in d['sospese']) == [1, 2, 3], 'D: giudice caduto = voto contrario, il lotto finisce (%s)' % d['sospese'])
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'ERRORI: %d' % len(err))
raise SystemExit(1 if err else 0)
