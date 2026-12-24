"""17/12/2026 (allineamento dopo il video dell'utente, interventi 1 e 2 confermati: «fai questi interventi»).
Un piano nato da un indice (incollato, o quello già mappato in Biblioteca) ha unità con fileId 'indice' e pagine STAMPATE.
- 1 «Prepara la giornata» / coda quiz: le unità arrivano alla coda con il PDF del libro del piano e le pagine DEL PDF (mappa del
    libro; libro diviso in parti: il PDF giusto e le pagine del file). La coda scarica i PDF delle unità scelte, non la fonte del piano
    finita nel cestino; il lavoro usa solo le pagine dell'unità (prima: tutte le pagine del libro).
- 2 etichetta della voce in Studio: il nome del libro con le pagine stampate, non «Indice incollato».
Due materie e due lingue: neuroanatomia (IT; vecchio libro con il PDF nel cestino, a cui punta la fonte del piano, e un libro civetta
della stessa materia) e microeconomia (EN, due PDF, la seconda parte da p. 201).
Servizi simulati: Biblioteca.file e Drive.scaricaBlob (registrano cosa si scarica), CodaQuizRunner.creaPianoDaFileConId (registra
voci e microstep, niente AI); rete esterna bloccata.
Uso: python3 test/coda_piano_indice.py"""
import os
from playwright.sync_api import sync_playwright
from comune import servi

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

CREA = """async () => { await caricaChunk('motore-piano.js', () => typeof MotorePiano !== 'undefined');
  await Studio.pronto(); await caricaStrumentiQuiz(); await CodaQuiz.svuotaTutto(); await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined');
  const M = (d) => ({ fonte: 'auto-stampati', tratti: [{ pdfDa: d, pdfA: 900, stampDa: 1 }], affidabilita: 'stimata' });
  Stato.salva({ id: 'lib-neuro-old', type: 'libro', updatedAt: 0, nome: 'Atlante (vecchio)', materia: 'Neuro', fonte: 'auto', mappa: M(15), pdf: [],
    pdfCestino: [{ nome: 'Atlante.pdf', id: 'locale-vecchio', pagine: 300, via: 1 }], indice: [{ capitolo: '3.2 Il talamo', pagina: 40 }] }, true);
  Stato.salva({ id: 'lib-neuro', type: 'libro', updatedAt: 0, nome: 'Atlante di neuroanatomia', materia: 'Neuro', fonte: 'auto', mappa: M(15),
    pdf: [{ nome: 'Atlante.pdf', id: 'pdfN', pagine: 300 }], indice: [{ capitolo: '3.2 Il talamo', pagina: 40 }, { capitolo: '4.1 L’ipotalamo', pagina: 61 }] }, true);
  Stato.salva({ id: 'lib-neuro-fis', type: 'libro', updatedAt: 0, nome: 'Neurofisiologia', materia: 'Neuro', fonte: 'auto', mappa: M(9),
    pdf: [{ nome: 'Neurofisio.pdf', id: 'pdfNF', pagine: 400 }], indice: [{ capitolo: '2.3 Sinapsi', pagina: 40 }] }, true);
  Stato.salva({ id: 'lib-micro', type: 'libro', updatedAt: 0, nome: 'Microeconomics', materia: 'Econ', fonte: 'auto', mappa: M(11),
    pdf: [{ nome: 'Micro-1.pdf', id: 'pdfM1', pagine: 200 }, { nome: 'Micro-2.pdf', id: 'pdfM2', pagine: 220, segmentoDa: 201 }], indice: [{ capitolo: '12 Monopoly', pagina: 250 }] }, true);
  const oggi = new Date(); oggi.setHours(0, 0, 0, 0);
  for (const [pid, mat, src, tit, pp] of [['ai-ix-it', 'Neuro', ['locale-vecchio'], 'Il talamo', [40, 42]], ['ai-ix-en', 'Econ', [], 'Monopoly', [250, 251]]]) {
    const U = [{ uid: 'U1', titolo: tit, prereq: [], densita: 3, minutiBase: 90, concettiChiave: [], fileId: 'indice', nomeFile: 'Indice incollato', pagine: pp },
      { uid: 'U2', titolo: 'Seconda unità', prereq: ['U1'], densita: 3, minutiBase: 60, concettiChiave: [], fileId: 'indice', nomeFile: 'Indice incollato', pagine: [pp[0] + 21, pp[0] + 22] }];
    const v = { materiaCodice: mat, archetipo: 'scienze_sperimentali', sorgentiDriveIds: src, dataTarget: ymd(piuGiorni(oggi, 21)), livelloPartenza: 'da_zero', livelloObiettivo: 4,
      finestreSettimanali: [0, 1, 2, 3, 4, 5, 6].map(g => ({ giornoSettimana: g, oraInizio: '08:00', oraFine: '21:00' })), maxOreGiorno: 6 };
    const x = await Pianificatore.creaPiano(v, PianiAI.dipendenze({ usaAI: false, unita: U, pid, titolo: 'Piano ' + mat })); x.piano.unita = U; x.piano.vincoliAI = v; PianiAI.salvaPiano(x.piano);
  }
  window.__giu = []; window.__voci = null;
  Biblioteca.file = async id => { __giu.push(id); return { blob: new Blob(['%PDF-1.4']) }; };
  Drive.scaricaBlob = async id => { __giu.push('drive:' + id); return new Blob(['%PDF-1.4']); };
  CodaQuizRunner.creaPianoDaFileConId = async (acc, voci, spec, piano) => { for (const v of voci) await v.scarica();
    window.__voci = { ids: voci.map(v => v.id), micro: piano.perMicrostep.map(q => [q.id, q.fileId || null, q.pagine0 || null]) }; return []; };
  return true; }"""
ADATTATORE = """(pid) => { const p = Studio.pkPiani().find(q => q.id === pid);
  return PianificazioneQuiz.daPianoAI(p).map(u => [u.micro.id, u.micro.fileId, u.micro.nomeFile, u.micro.pagine0]); }"""
GIORNATA = """async (pid) => { window.__voci = null; window.__giu = []; document.querySelectorAll('.foglio-sfondo, .aiuto').forEach(x => x.remove());
  CodaQuizUI.apri({ pianoId: pid, unita: ['U1'], carte: false, intensita: '2' });
  for (let i = 0; i < 100 && !window.__voci; i++) await new Promise(r => setTimeout(r, 100));
  return { voci: window.__voci, giu: window.__giu, testo: (document.querySelector('.foglio') || document.body).innerText.slice(0, 300) }; }"""
PAGINE = """() => { const tutte = Array.from({ length: 80 }, (_, i) => ({ n: i + 1, testo: 'Pagina ' + (i + 1) + '. Il talamo smista le vie sensitive verso la corteccia.' }));
  const lav = (f, da, a) => ({ sorgente: { tipo: 'pdf', id: 'pdfN' }, input: { pagine: tutte }, specifica: { fileId: f, fileNome: 'Atlante.pdf', pagineDa: da, pagineA: a, argomento: 'Il talamo' } });
  const prima = CodaQuizRunner.pagineDelLavoro(lav('indice', 40, 42)).length;   // com'era: pagine stampate, fonte finta → tutto il libro
  const q = PianificazioneQuiz.daPianoAI(Studio.pkPiani().find(p => p.id === 'ai-ix-it')).find(u => u.micro.id === 'U1').micro;
  const ora = CodaQuizRunner.pagineDelLavoro(lav(q.fileId, q.pagine0[0], q.pagine0[1])).map(p => p.n);
  return { prima, ora }; }"""
ETICHETTE = """() => Studio.pkPiani().filter(p => p.id.startsWith('ai-ix')).map(p => { const v = p.giorni.flatMap(g => g.voci).find(x => x.uid === 'U1' && x.livelloCognitivo === 1 && !x.isRipassoFSRS);
  return testoAvanzamento0(v.k, p); })"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx.route('https://**/*', lambda r: r.abort())
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_function("() => (typeof Stato !== 'undefined' && !!document.querySelector('.tabbar'))")
    ok(pg.evaluate(CREA) is True, 'due piani nati dall\'indice (IT, EN), quattro libri')

    # ---------- 1. coda quiz ----------
    a_it, a_en = pg.evaluate(ADATTATORE, 'ai-ix-it'), pg.evaluate(ADATTATORE, 'ai-ix-en')
    ok(a_it == [['U1', 'pdfN', 'Atlante.pdf', [54, 56]], ['U2', 'pdfN', 'Atlante.pdf', [75, 76]]],
       '1 IT: le unità arrivano alla coda con il PDF del libro del piano e le pagine del PDF (stampata + 14) (%s)' % a_it)
    ok(a_en == [['U1', 'pdfM2', 'Micro-2.pdf', [60, 61]], ['U2', 'pdfM2', 'Micro-2.pdf', [81, 82]]],
       '1 EN, libro in due PDF: la seconda parte, pagine del file (stampata + 10 − 200) (%s)' % a_en)
    pa = pg.evaluate(PAGINE)
    ok(pa['prima'] == 80 and pa['ora'] == [54, 55, 56], '1 il lavoro dell\'unità usa solo le sue pagine (prima: tutte le %s del libro; ora %s)' % (pa['prima'], pa['ora']))
    for pid, giu in (('ai-ix-it', ['pdfN']), ('ai-ix-en', ['pdfM2'])):
        g = pg.evaluate(GIORNATA, pid)
        ok(g['voci'] and g['voci']['ids'] == giu and g['giu'] == giu,
           '1 %s «Prepara la giornata»: scarica il PDF dell\'unità %s, non la fonte del piano nel cestino (%s)' % (pid, giu, g))
        ok(g['voci'] and g['voci']['micro'][0][0] == 'U1', '1 %s: il lavoro è dell\'unità scelta (%s)' % (pid, g['voci'] and g['voci']['micro']))

    # ---------- 2. etichetta della voce ----------
    et = pg.evaluate(ETICHETTE)
    ok(et == ['Atlante di neuroanatomia pp. 40–42', 'Microeconomics pp. 250–251'], '2 la voce dice il libro e le pagine stampate, non «Indice incollato» (%s)' % et)
    b.close()

srv.shutdown()
print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK')
raise SystemExit(1 if err else 0)
