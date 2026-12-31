"""07/12 (allineamento 4 della fonte per lotto): «Rigenera tutte», «Rigenera domanda pronta» e «Aggiungi una domanda su questa applicazione»
leggono una finestra della fonte come i lotti, e la finestra parte dal punto citato dalla domanda da rigenerare.
Prima (5cc3323): i tre percorsi chiamavano crea() fuori dai lotti con TUTTA la fonte. Con la sola Groq e 117k incollati: «Il testo supera il
limite per queste fonti (22000 caratteri)» e 0 richieste; con Gemini sovraccarico il router accorciava alla cieca la coda del testo, e una
domanda su p. 80 veniva riscritta leggendo l'inizio del libro. Il giro automatico di «Rigenera tutte» a fine generazione inghiottiva l'errore.
Il router è quello vero: si finge solo la rete dei fornitori (test/rete_fornitori.py), con i contatori di quota reali."""
import os, time
from playwright.sync_api import sync_playwright
from comune import servi, attesa, fermo
from rete_fornitori import RETE

RADICE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
root = os.environ.get('IMC_TEST_DIST', os.path.join(RADICE, 'dist'))
TESTO = open(os.path.join(RADICE, 'test', 'fixture-ai', 'scala', 'lombroso-genio-vol2.txt'), encoding='utf-8').read()
srv, _ = servi(root)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m, flush=True)
    if not c: err.append(m)

# Citazione verbatim dall'80% del testo: una domanda «su p. 80». Spazi compattati come li confronta la rete finta.
_i = TESTO.index('. ', int(len(TESTO) * .8)) + 2
CIT = ' '.join(TESTO[_i:_i + 400].split())[:80]
# Testo a pagine brevi ([[p. N]] + ~100 caratteri): ogni pagina è un blocco, la finestra si riempie a meno di una pagina dal tetto e il
# feedback dei giri 2–3 («correggi questi problemi») deve starci senza che il router accorci.
UNIFORME = '\n'.join('[[Lombroso, p. %d]]\nParagrafo %d: il genio secondo Lombroso unisce intuizione %d e follia %d, come mostrano i casi.' % (i, i, i, i) for i in range(900))
CIT_U = 'Paragrafo 880: il genio secondo Lombroso unisce intuizione 880 e follia 880'
CHIAVI = {'gemini': 'AIza' + 'x' * 35, 'groq': 'gsk_' + 'x' * 48, 'cohere': 'c' * 40}
# Quiz salvato da un testo incollato di 117k: 1 pronta citata all'80%, 3 in coda (la prima citata all'80%), 1 applicazione scoperta.
QUIZ = r"""async ([testo, cit, chiavi, K]) => { await caricaStrumentiQuiz(); for (const p of chiavi.split(',')) IA.impostaChiave(p, K[p]);
  const dom = (id, q, c) => ({ id, sk: 'qc-r4', t: 'mcq', lv: 'Applicativo', q, o: ['Giusta', 'B', 'C', 'D', 'E'], e: ['x'], ew: [], r: 'Testo incollato', cit: [{ t: c, f: 'Testo incollato' }] });
  const r = { id: 'qc-r4', type: 'qcreato', updatedAt: 0, titolo: 'Lombroso', argomento: 'origine e natura del genio secondo Lombroso', materia: 'Psichiatria',
    cosa: 'mix di teoria, applicazioni, trabocchetti e problemi', fonti: [{ id: 'testo-incollato', nome: 'Testo incollato', pagine: '' }], testoIncollato: testo,
    applicazioni: ['Genio e follia nei poeti'], domande: [dom('qc-r4-1', 'Che cosa sostiene Lombroso nel brano citato?', cit)],
    daRivedere: [1, 2, 3].map(i => ({ domanda: dom('qc-r4-c' + i, 'Domanda in coda ' + i + ' sul genio?', i === 1 ? cit : 'il genio'), motivo: 'Opzioni troppo simili.' })),
    creato: '', modelli: [], scartate: 0 };
  if (window._senzaModelli) delete r.modelli;
  await Stato.salva(r); CreaQuiz.apri(Stato.prendi(r.id)); }"""
FERMA = "() => (_rete.some(x => x.fase === 'genera') || /supera il limite/.test(document.body.innerText)) && _attive === 0 && Date.now() - _ultimo > 1500"

def scenario(b, nome, chiavi, clic, flag='', testo=TESTO, cit=CIT):
    print('— ' + nome, flush=True)
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT'); ctx.add_init_script(RETE)
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
    pg.evaluate("([c, f]) => { window._cit = c; if (f) window[f] = true; }", [cit, flag])
    pg.evaluate(QUIZ, [testo, cit, chiavi, CHIAVI])
    pg.wait_for_function("t => [...document.querySelectorAll('button')].some(x => x.textContent.startsWith(t))", arg=clic)   # 23/12: la scheda del quiz arriva dal chunk quiz-creato.js
    pg.evaluate("t => [...document.querySelectorAll('button')].find(x => x.textContent.startsWith(t)).click()", clic)
    attesa(lambda: pg.wait_for_function(FERMA, timeout=90000))
    r = pg.evaluate("() => ({ limite: /supera il limite/.test(document.body.innerText), rete: _rete, q: Stato.prendi('qc-r4') })")
    gen = [x for x in r['rete'] if x['fase'] == 'genera' and x['esito'] == 200]
    rev = [x for x in r['rete'] if x['fase'] == 'revisiona' and x['esito'] == 200]
    print('  chiamate %d · fonte per scrittura %s · citazione nella finestra %s' % (len(r['rete']), [x['fonti'] for x in gen], [x['cit'] for x in gen]), flush=True)
    ok(not r['limite'] and gen, 'nessun «supera il limite»: %d scritture partite' % len(gen))
    ok(gen and all(x['fonti'] <= 12000 and not x['accorciato'] for x in gen + rev), 'ogni scrittura e revisione legge una finestra ≤ FONTE_LOTTO, mai accorciata dal router (%s)' % [x['fonti'] for x in gen + rev])
    ok(len(rev) == len(gen) and all(b2['righe'] and all(x in ' '.join(a['righe']) for x in b2['righe']) for a, b2 in zip(gen, rev)),
       'il revisore legge solo frasi della finestra del generatore (11/12, B: le citate ± 2, non la testa del libro)')
    ok(not (r['q'] or {}).get('cursoreFonte'), 'fuori dai lotti il cursore della fonte non si sposta (%s)' % (r['q'] or {}).get('cursoreFonte'))
    if flag == '_senzaModelli':   # N78.g (31/12): il quiz senza il campo faceva cadere il salvataggio a domande già pagate
        q = r['q']; ok(len(q['domande']) + len(q['daRivedere']) >= 4 and len(q['domande']) > 1 and q.get('modelli'), 'quiz senza il campo «modelli»: le domande rigenerate ci entrano (%d pronte, %d in coda)' % (len(q['domande']), len(q['daRivedere'])))
    ctx.close(); return gen

with sync_playwright() as pw:
    b = pw.chromium.launch()
    for chiavi, nota in (('groq', 'sola Groq'), ('gemini,groq,cohere', 'Gemini 503 + Groq + Cohere')):
        gen = scenario(b, '«Rigenera tutte» · ' + nota, chiavi, 'Rigenera tutte')
        ok(gen and all(x['cit'] for x in gen), 'I2: la finestra parte dal punto citato dalla prima domanda in coda (80%% del testo): %s' % [x['cit'] for x in gen])
    scenario(b, '«Rigenera tutte» · quiz senza «modelli»', 'groq', 'Rigenera tutte', '_senzaModelli')
    gen = scenario(b, '«Rigenera domanda pronta» · sola Groq', 'groq', 'Rigenera domanda pronta')
    ok(gen and all(x['cit'] for x in gen), 'I2: la variante legge la finestra con la citazione della domanda originale: %s' % [x['cit'] for x in gen])
    scenario(b, '«Aggiungi una domanda su questa applicazione» · sola Groq', 'groq', 'Aggiungi una domanda', '_applicazioni')
    # 3 giri con «correggi questi problemi» (revisore che boccia tutto): il feedback ha il suo posto nella finestra (prima: al giro 3 il router accorciava)
    gen = scenario(b, '«Rigenera domanda pronta» · revisore che boccia, 3 giri', 'groq', 'Rigenera domanda pronta', '_boccia')
    ok(len(gen) == 3, 'tre giri di scrittura con il feedback (%d)' % len(gen))
    gen = scenario(b, '«Rigenera tutte» · revisore che boccia, 3 giri, pagine brevi (feedback di 3 domande)', 'groq', 'Rigenera tutte', '_boccia', UNIFORME, CIT_U)
    ok(len(gen) == 3 and all(x['cit'] for x in gen), 'tre giri, sempre con la citazione nella finestra (%s)' % [x['cit'] for x in gen])
    # I3: il giro automatico di «Rigenera tutte» a fine generazione non inghiotte più l'errore: la pillola dice quante restano in coda e perché
    print('— giro automatico a fine generazione', flush=True)
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT'); ctx.add_init_script(RETE)
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
    pg.evaluate("""async () => { await caricaStrumentiQuiz(); await caricaChunk('quiz-cervello.js', () => typeof CervelloQuiz !== 'undefined');
      const dom = (id) => ({ id, sk: 'qc-i3', t: 'mcq', lv: 'Applicativo', q: 'D ' + id, o: ['A', 'B', 'C', 'D', 'E'], e: ['x'], ew: [], r: 'T', cit: [] });
      CervelloQuiz.generaInCoda = async (o, r) => { const x = { ...r, domande: [dom('a')], daRivedere: [{ domanda: dom('b'), motivo: 'Opzioni troppo simili.' }] }; await Stato.salva(x); return Stato.prendi(x.id); };
      CervelloQuiz.rigeneraTutte = async () => { throw new Error('Nessun modello ha risposto (modelli sovraccarichi o non raggiungibili: riprova verso le 21:49)'); };
      void CreaQuiz.avvia({ argomento: 'i3', materia: 'M', cosa: '', extra: '', nMcq: 2, nFill: 0, fonti: [], testoIncollato: 'testo' }); }""")
    pg.wait_for_selector('.audio-fine', timeout=20000)
    pill = pg.locator('.audio-pillola').inner_text()
    ok('1 in coda' in pill and 'sovraccarichi' in pill, 'I3: la pillola dice quante restano in coda e il motivo: «%s»' % pill.strip())
    pg.wait_for_function(fermo('.audio-pillola', sotto=True))   # fine dell'animazione d'ingresso
    m = pg.evaluate("() => { const b = document.querySelector('.audio-fine'), r = b.getBoundingClientRect(); return { sh: b.scrollHeight, ch: b.clientHeight, sx: b.scrollWidth, cx: b.clientWidth, l: r.left, r: r.right, w: innerWidth }; }")
    ok(m['sh'] <= m['ch'] + 1 and m['sx'] <= m['cx'] + 1 and m['l'] >= 0 and m['r'] <= m['w'], 'I3 a 360 px: il testo lungo della pillola sta tutto nel pulsante, dentro lo schermo (%s)' % m)
    pg.screenshot(path=os.path.join(RADICE, 'test', 'rigenera-finestra-pillola.png'))
    ctx.close()
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'ERRORI: %d' % len(err))
raise SystemExit(1 if err else 0)
