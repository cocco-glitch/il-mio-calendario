"""Rilievi del revisore cieco sui soli indizi (17/12/2026, ⭐ scarto minimo). In Claude, su Fasano bio, un'unità restava a 0 pronte su 17:
il revisore cieco risolveva giusta la domanda ma scriveva negli errori «la corretta riprende alla lettera la fonte», «è la più lunga»,
«distrattore speculare»: difetti di forma, non di contenuto, e la domanda veniva sospesa. Ora un rilievo SOLO di indizi su una multipla
risolta giusta va al secondo revisore come «correggi» (stessa chiamata), che toglie l'indizio.
Esempi di due materie e due lingue (⭐ universalità): biologia in italiano, fisica in inglese.
- A (IT) / B (EN): rilievo di indizio che nomina la lettera giusta, il secondo revisore riscrive la corretta → pronta col testo nuovo; al secondo
  revisore arriva «indizi:».
- C (IT) / D (EN): stesso rilievo, il secondo revisore non cambia nulla ma segnala che l'indizio c'è → non pronta.
- E (IT) / F (EN): stesso rilievo, il secondo revisore non cambia nulla e non trova problemi → il rilievo era infondato, pronta.
- G (IT) / H (EN): indizio + «la corretta è sbagliata» / «answer is wrong» → sospesa con «contenuto:», come prima.
- I (IT) / J (EN): indizio + «anche l'opzione X è corretta» / «more than one answer» → sospesa, come prima.
- K (IT): «la più lunga, ma nessuna ambiguità» → la negazione non rende grave il rilievo: va in riparazione, pronta.
- L (IT): indizio, ma il cieco ha scelto un distrattore → resta all'arbitrato della cieca, non va in «correggi».
- Z: nessun errore JS. Servizi simulati: mock del cervello (test/mock_cervello.py) con il revisore cieco e quello delle correzioni riscritti qui."""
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

TESTI = {
    'it': ('La glicolisi avviene nel citosol e trasforma una molecola di glucosio in due molecole di piruvato, con un guadagno netto di due ATP. In assenza di ossigeno il piruvato viene ridotto a lattato.', 'Biologia'),
    'en': ('Newton\'s second law states that the net force on a body equals its mass times its acceleration. A net force of 10 newtons on a 2 kilogram cart gives an acceleration of 5 metres per second squared.', 'Physics'),
}
RILIEVI = {
    'it': {'indizio': 'La corretta {g} riprende alla lettera la formulazione della fonte ed è la più lunga e dettagliata: indizio per chi tira a indovinare.',
           'grave': 'La corretta {g} riprende alla lettera la fonte, ma la risposta indicata è sbagliata secondo la fonte.',
           'altra': 'La corretta {g} riprende alla lettera la fonte; anche l\'opzione {a} è corretta secondo la fonte.',
           'lieve': 'L\'opzione {g} è la più lunga, ma nessuna ambiguità: è un indizio lieve.'},
    'en': {'indizio': 'Option {g} copies the source verbatim and is the longest option, a cue for test-wise students.',
           'grave': 'Option {g} copies the source verbatim, but the answer given is wrong according to the source.',
           'altra': 'Option {g} copies the source verbatim; there is more than one defensible answer, {a} as well.',
           'lieve': 'Option {g} is the longest, a mild cue.'},
}

MOCK = r"""
window.mockInd = (modo, rilievi) => { const ripara = modo.startsWith('ripara') ? d => ({ opzioni: [d.corretta.replace(/^Giusta (\d+)/, 'Giusta $1 riscritta')].concat(d.distrattori.map(x => x.opzione)) }) : undefined;
  const base = mockCervello({ prov: 'mock', ripara, sbaglia: modo === 'cieca' ? () => true : undefined }); window._corr = '';
  return async (m, o) => { const sys = m[0].content, us = m[m.length - 1].content;
    if (sys.includes('revisore delle correzioni')) { window._corr = us;
      if (modo.startsWith('conferma')) { const v = JSON.parse(us.split('\n')[1]);
        return { prov: 'mock', modello: 'mock', j: { correzioni: v.map(d => ({ i: d.i, problema: d.correggi ? 'L\'indizio c\'è: la corretta copia la fonte.' : '' })) } }; } }
    const r = await base(m, o);
    if (us.startsWith('Risolvi ogni domanda')) { const blocchi = us.split(/\n(?=\d+\) )/).filter(b => /^\d+\) /.test(b));
      r.j.esiti.forEach(x => { const bl = blocchi.find(b => b.startsWith(x.i + ') ')) || '', g = (bl.match(/\n\s+([A-E])\) Giusta/) || [0, 'A'])[1];
        const a = 'ABCDE'.split('').find(l => l !== g); x.errori_contenuto = rilievi.replace(/\{g\}/g, g).replace(/\{a\}/g, a); }); }
    return r; }; };
0
"""
GIRO = """async ([modo, lingua, testo, materia, rilievo]) => { const acc = CodaQuiz.accountAttuale(); await CodaQuiz.svuotaTutto();
  const l = await CodaQuizRunner.creaDaTesto(acc, testo, { quantita: 1, materia, maxPerBatch: 1 }, 'ind-' + modo + '-' + lingua);
  const chiama = mockInd(modo, rilievo); let r, k = 0;
  do { r = await CodaQuizRunner.avanza(acc, 'ind', { chiama, soloLavori: [l.id] }); } while (r.esito === 'checkpoint' && ++k < 1);
  const x = (await CodaQuiz.lista(acc)).find(y => y.id === l.id);
  return { pronte: (x.risultati || []).length, o: (x.risultati || []).map(d => (d.o || d.opzioni || [])[0] || ''),
    sospese: (x.revisioni || x.sospese || []).map(s => (s.motivi || [s.motivo]).join(' · ')), corr: window._corr }; }"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx.route('https://**/*', lambda r: r.abort()); ctx.add_init_script(MOCK_CERVELLO)
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(url); pg.wait_for_selector('.tabbar')
    pg.evaluate("caricaStrumentiQuiz()"); pg.wait_for_function("() => typeof CodaQuiz !== 'undefined' && typeof CodaQuizRunner !== 'undefined'")
    pg.evaluate(MOCK)
    def giro(modo, lingua, tipo):
        t, mat = TESTI[lingua]
        return pg.evaluate(GIRO, [modo, lingua, t, mat, RILIEVI[lingua][tipo]])
    for lettera, lingua in (('A', 'it'), ('B', 'en')):
        x = giro('ripara', lingua, 'indizio')
        ok(x['pronte'] == 1 and 'riscritta' in x['o'][0] and '"correggi":["indizi:' in x['corr'] and not x['sospese'],
           '%s (%s): indizio, il secondo revisore riscrive la corretta → pronta col testo nuovo (%d, %s, %s)' % (lettera, lingua, x['pronte'], x['o'], x['sospese']))
    for lettera, lingua in (('C', 'it'), ('D', 'en')):
        x = giro('conferma', lingua, 'indizio')
        ok(x['pronte'] == 0, '%s (%s): indizio confermato e non tolto → non pronta (%d, %s)' % (lettera, lingua, x['pronte'], x['sospese']))
    for lettera, lingua in (('E', 'it'), ('F', 'en')):
        x = giro('nulla', lingua, 'indizio')
        ok(x['pronte'] == 1 and not x['sospese'], '%s (%s): indizio che il secondo revisore non conferma → pronta (%d, %s)' % (lettera, lingua, x['pronte'], x['sospese']))
    for lettera, lingua in (('G', 'it'), ('H', 'en')):
        x = giro('ripara', lingua, 'grave')
        ok(x['pronte'] == 0 and any(m.startswith('contenuto:') for m in x['sospese']), '%s (%s): indizio + corretta sbagliata → sospesa (%s)' % (lettera, lingua, x['sospese']))
    for lettera, lingua in (('I', 'it'), ('J', 'en')):
        x = giro('ripara', lingua, 'altra')
        ok(x['pronte'] == 0 and any(m.startswith('contenuto:') for m in x['sospese']), '%s (%s): indizio + un\'altra risposta giusta → sospesa (%s)' % (lettera, lingua, x['sospese']))
    x = giro('ripara', 'it', 'lieve')
    ok(x['pronte'] == 1 and 'riscritta' in x['o'][0], 'K (it): «nessuna ambiguità» non rende grave il rilievo → riparata, pronta (%d, %s, %s)' % (x['pronte'], x['o'], x['sospese']))
    x = giro('cieca', 'en', 'indizio')
    ok('"correggi":["indizi:' not in x['corr'], 'L (en): il cieco sceglie un distrattore → niente «correggi», decide l\'arbitrato (%s)' % x['sospese'])
    ok(not pagina_err, 'Z: nessun errore JS (%s)' % pagina_err[:2])
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
raise SystemExit(1 if err else 0)
