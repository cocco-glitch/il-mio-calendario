"""23/12/2026 (difetto trovato da D): un libro con due PDF senza «parte dal p. N» (aggiunti da Studia › fonti, uniti in Biblioteca). Le pagine dei due file
avevano gli stessi numeri: la lezione sulla p. 2 del secondo PDF riceveva la p. 2 di tutti e due, con la stessa etichetta.
Build vera dell'artefatto in Chromium a 360 px. Simulati al confine: `sample` del visore (nessuna AI vera), Drive e il file del PDF (il testo salvato su Drive).
- A Studia: pagine 2-3 del secondo PDF → la lezione ha solo quelle, con numeri che continuano dopo il primo file; la linguetta apre il secondo PDF a p. 2;
- B una lezione già fatta con i numeri di prima: Studia la ritrova («Riprendi»), si riapre con lo stesso id e il record non cambia;
- C l'indice (del primo PDF) porta al primo PDF; il lettore del secondo non mostra pagine stampate del primo.
- D blocco: un PDF solo, un libro a parti e i due PDF letti da una lezione di prima danno gli stessi numeri del codice di prima (f34d36f1, fotografati in
  test/corpus/pagine-prima.json con FOTO_PRIMA=1 su quella build); un libro con un PDF solo non cambia nemmeno oggetto.
- E la lezione nuova salva dove cominciano i file; dal piano si riprende quella coi numeri di prima.
Uso: python3 test/due_pdf.py"""
import os, json, subprocess
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, attesa
RAD = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True)
srv, base = servi(os.path.join(RAD, 'dist-artefatto')); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
A = ['PRIMO-UNO. Il cuore pompa il sangue nelle arterie a ogni contrazione.', 'PRIMO-DUE. Le vene riportano il sangue al cuore con le loro valvole.', 'PRIMO-TRE. I capillari scambiano ossigeno con i tessuti vicini.', 'PRIMO-QUATTRO. La pressione cala lungo le arteriole.']
B = ['SECOND-ONE. A market brings buyers and sellers together.', 'SECOND-TWO. The demand curve slopes downward because buyers want less at higher prices.', 'SECOND-THREE. The supply curve slopes upward for most goods.']
SAMPLE = """window.__ch = []; window.claude = { use: async c => c !== 'sample' ? null : async (turni, o) => { const p = turni.map(t => typeof t.content === 'string' ? t.content : JSON.stringify(t.content)).join('\\n'); window.__ch.push(p);
  return { text: p.includes('domande di verifica') ? JSON.stringify({ domande: [], perche: { q: 'Perché?', attesa: 'Così.' } }) : p.includes('Dividi queste pagine') ? JSON.stringify({ concetti: [{ titolo: 'Tutto', pagine: [] }] }) : 'Spiegazione [p. ' + ((/\\n\\[p\\. (\\d+)\\]/.exec(p) || [])[1] || 1) + '].', modelTierApplied: o.modelTier, modelApplied: null }; } };"""
PREP = """async ([A, B]) => { await caricaFontiStudio(); await caricaFontiDrive(); Banca.scheda = async () => ({ domande: [], immagini: {}, fonte: 'banca', focus: 'curva di domanda' });
  PdfCache.prendi = async () => { throw new Error('PDF non sul dispositivo'); };
  const mod = '2026-12-01T10:00:00.000Z', imp = Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(mod))), x => x.toString(16).padStart(2, '0')).join('').slice(0, 8);
  const pdf = [['Primo.pdf', 'pdfA', A], ['Secondo.pdf', 'pdfB', B]], files = pdf.flatMap(([name, id, pagine]) => [{ id, name, modifiedTime: mod }, { id: 't-' + id, name: 'testo-' + id + '-' + imp + '.json', testo: JSON.stringify({ formato: 'imc-testo-1', id, modificato: mod, parte: 0, parti: 1, da: 0, pagine }) }]);
  Drive.cerca = async t => files.filter(f => f.name.startsWith(t)); Drive.scaricaTesto = async id => files.find(f => f.id === id).testo;
  Drive.api = async (p, o) => { const t = /name (?:contains|=) '([^']*)'/.exec(o.query.q)[1]; return { files: files.filter(f => f.name.includes(t)) }; };
  await Stato.salva({ id: FontiStudio.idLibro('Chimica', 'Misto'), type: 'libro', updatedAt: 0, nome: 'Misto', materia: 'Chimica', fonte: 'mano', indicePdf: 'pdfA', indice: [{ capitolo: '1 Il cuore', pagina: 11 }, { capitolo: '2 I capillari', pagina: 13 }],
    mappa: { fonte: 'mano', affidabilita: 'esatta', tratti: [{ pdfDa: 1, pdfA: 4, stampDa: '11' }] }, pdf: pdf.map(([nome, id, t]) => ({ nome, id, versione: (id === 'pdfA' ? 'a' : 'b').repeat(64), pagine: t.length, driveModificato: mod })) }, true); }"""
BLOCCO = """async () => { await Promise.all([caricaFontiStudio(), caricaChunk('quiz-piano.js', () => typeof QuizPiano !== 'undefined'), caricaMotoreStudio(), caricaChunk('lezione.js', () => typeof Lezione !== 'undefined')]);
  const uno = x => ({ versione: (x.id || 'n').slice(-1).repeat(64), ...x }), ind = [{ capitolo: '1 Alfa', pagina: 11 }, { capitolo: '2 Beta', pagina: 13 }, { capitolo: '3 Gamma', pagina: 16 }], mappa = { fonte: 'mano', affidabilita: 'esatta', tratti: [{ pdfDa: 1, pdfA: 12, stampDa: '11' }] };
  const L = { solo: { pdf: [uno({ nome: 'S.pdf', id: 'pS', pagine: 12 })] }, senza: { pdf: [uno({ nome: 'S.pdf', id: 'pS' })] }, parti: { pdf: [uno({ nome: 'P 1-5.pdf', id: 'p1', pagine: 5, segmentoDa: 1 }), uno({ nome: 'P 6-12.pdf', id: 'p2', pagine: 7, segmentoDa: 6 })] },
    due: { indicePdf: 'pB', pdf: [uno({ nome: 'A.pdf', id: 'pA', pagine: 9 }), uno({ nome: 'B.pdf', id: 'pB', pagine: 12 })] } }, out = {};
  const prova = f => { try { const x = f(); return x === undefined ? null : x; } catch (e) { return 'errore: ' + e.message; } };
  for (const [k, x] of Object.entries(L)) { const l = { id: 'libro-blocco-' + k, type: 'libro', updatedAt: 1, nome: 'Blocco ' + k, materia: 'Prova', fonte: 'mano', indice: ind, mappa, ...x }; await Stato.salva(l, true);
    const z = k === 'due' && typeof inFila !== 'undefined' ? inFila(l, {}) : l, r = out[k] = {};
    r.pagina = [1, 2, 5, 6, 9, 10, 12, 15].map(n => { const y = pdfDiPagina(z, n); return y ? [y.f.nome, y.base] : null; });
    r.citata = l.pdf.flatMap(f => ['pdf', 'stampata'].flatMap(numerazione => ['2', '13', '19'].map(pagina => prova(() => FontiStudio.paginaCitata(l, { libro: l.nome, file: f.nome, versione: f.versione, pagina, numerazione })))));
    r.fonti = l.pdf.map(f => prova(() => { const y = fonteUnita(undefined, { fileId: f.id, nomeFile: f.nome, pagine: [2, 4] }); return [y.f.nome, y.da, y.a, trattoUnita(undefined, { fileId: f.id, nomeFile: f.nome, pagine: [2, 4] })]; }));
    if (k === 'due') continue;
    r.numeri = l.pdf.map(f => (typeof numeriLibro !== 'undefined' ? numeriLibro : FontiStudio.numeri)(l, [{ file: f.nome, da: 2, a: 4 }])); r.indice = [0, 1, 2].map(i => FontiStudio.daIndice(l, i).intervalli); r.tratti = [[1, 4], [4, 8], [10, 30]].map(([a, b]) => QuizPiano.tratti(l, a, b));
    r.basi = l.pdf.map(f => fonteUnita(undefined, { fileId: f.id, nomeFile: f.nome, pagine: [2, 4] }).base); r.ultima = ultimaPaginaStampata(l); if (typeof inFila !== 'undefined' && inFila(l) !== l) r.copia = true; }
  return out; }"""
FOTO = os.path.join(RAD, 'test', 'corpus', 'pagine-prima.json')
LID = "FontiStudio.idLibro('Chimica', 'Misto')"
APRI = "() => { const t = trovaScheda('C-3.1.1-1'); FontiStudioUI.apri(t.pk, t.m, t.micro, t.s, { libro: " + LID + " }); }"
with sync_playwright() as p:
    br = p.chromium.launch(); ctx = br.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); ctx.add_init_script(SAMPLE)
    pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(ruolo_url(base + 'index.html', 'owner')); pg.wait_for_selector('.tabbar'); pg.wait_for_function("() => IN_ARTEFATTO && !!trovaScheda('C-3.1.1-1')")
    pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())"); pg.evaluate(PREP, [A, B])
    # ---------- A ----------
    pg.evaluate(APRI); pg.get_by_label('File PDF degli intervalli', exact=True).select_option('Secondo.pdf'); pg.get_by_label('Intervalli di pagine del PDF', exact=True).fill('2-3')
    pg.get_by_role('button', name='Controlla queste pagine', exact=True).click(); pg.get_by_role('button', name='Conferma queste pagine', exact=True).click()
    tasto = pg.locator('.fonti-contesto .lz-entra'); tasto.wait_for(); tasto.click(); pg.locator('.lz-testo', has_text='Spiegazione').wait_for()
    lz = pg.evaluate("() => Lezione.tutte().find(x => x.voce === 'C-3.1.1-1')"); sp = [c for c in pg.evaluate("window.__ch") if 'Spiega il concetto' in c][0]
    ok('SECOND-TWO' in sp and 'SECOND-THREE' in sp and 'PRIMO' not in sp, 'A Wind riceve solo le pagine scelte, non quelle con lo stesso numero dell\'altro PDF (%s)' % [w for w in ('PRIMO-DUE', 'PRIMO-TRE', 'SECOND-TWO', 'SECOND-THREE') if w in sp])
    ok(lz['pagine'] == [6, 7], 'A i numeri continuano dopo il primo file: %s' % lz['pagine'])
    pg.evaluate("() => { caricaChunk('lettore.js', () => typeof Lettore !== 'undefined').then(() => { const v = Lettore.apri; window.__ap = []; Lettore.apri = (l, f, n) => { window.__ap.push([f.nome, n]); }; }); }"); pg.wait_for_function('() => window.__ap')
    pg.locator('.lz-testo .linguetta').first.click(); attesa(lambda: pg.wait_for_function('() => window.__ap.length', timeout=4000))
    ok(pg.evaluate('window.__ap') == [['Secondo.pdf', 2]], 'A la linguetta apre il secondo PDF alla sua pagina 2: %s' % pg.evaluate('window.__ap'))
    # ---------- B ----------
    pg.keyboard.press('Escape'); pg.evaluate("() => document.querySelectorAll('dialog[open]').forEach(d => d.close())")
    pg.evaluate("""async () => { const n = Lezione.tutte().find(x => x.voce === 'C-3.1.1-1'); await Stato.elimina(n.id); const f = """ + LID + """;
      await Stato.salva({ id: Lezione.idDi(f, [2, 3]), type: 'lezione', v: 1, updatedAt: 0, fileId: f, pagine: [2, 3], titolo: n.titolo, materia: 'Chimica', voce: 'C-3.1.1-1', livello: 'media', pos: 0, schermate: [{ concetto: 'curva di domanda', pagine: [2], livello: 'media', testo: 'VECCHIA spiegazione [p. 2].', domande: [{ q: 'Perché?', giusta: 'x', perche: true, esiti: [1] }] }] }); window.__ch = []; }""")
    foto = "() => { const { updatedAt, ...r } = Lezione.tutte().find(x => x.voce === 'C-3.1.1-1'); return JSON.stringify(r); }"; prima = pg.evaluate(foto)
    pg.evaluate(APRI); tasto = pg.locator('dialog[open] .fonti-contesto .lz-entra').last; tasto.wait_for()
    ok(tasto.inner_text().startswith('Riprendi la lezione'), 'B la lezione di prima si ritrova: «%s»' % tasto.inner_text())
    tasto.click(); pg.locator('dialog[open] .lz-testo').last.wait_for(); ok('VECCHIA' in pg.locator('dialog[open] .lz-testo').last.inner_text(), 'B si riapre la stessa')
    ok(pg.evaluate("() => Lezione.tutte().length") == 1 and pg.evaluate(foto) == prima and not pg.evaluate('window.__ch.length'), 'B nessuna lezione doppia, record identico, nessuna chiamata')
    # senza scheda né piano il file non si sa (D: indovinato 4 volte su 10): la lezione lo dice in una riga, con la scheda no
    con = pg.locator('dialog[open] .lz-pos[data-nota]').count(); pg.evaluate("() => document.querySelectorAll('dialog[open]').forEach(d => d.close())")
    pg.evaluate("async () => { const { voce, ...z } = JSON.parse(JSON.stringify(Lezione.tutte().find(x => x.voce === 'C-3.1.1-1'))); await Stato.salva({ ...z, id: 'lz-dubbio' }, true); void Lezione.apri(z.fileId, z.pagine, { id: 'lz-dubbio' }); }"); pg.locator('dialog[open] .lz-testo', has_text='VECCHIA').last.wait_for()
    x = pg.evaluate("() => { const e = [...document.querySelectorAll('dialog[open] .lz-pos[data-nota]')]; return [e.length, e[0] && getComputedStyle(e[0], '::after').content, e[0]?.textContent]; }")
    ok(con == 0 and x == [1, '"Più PDF hanno queste pagine: controlla che sia quello giusto."', 'Concetto 1 di 1 · curva di domanda'], 'B senza scheda la lezione dice che il PDF è da controllare, sotto il titolo del concetto; con la scheda no (%s, %s)' % (con, x)); pg.evaluate("() => Stato.elimina('lz-dubbio')")
    pg.evaluate("() => document.querySelectorAll('dialog[open]').forEach(d => d.close())")
    # ---------- C ----------
    ok(pg.evaluate("() => FontiStudio.daIndice(Stato.prendi(" + LID + "), 0).intervalli") == [{'file': 'Primo.pdf', 'da': 1, 'a': 2}], 'C la voce dell\'indice sta nel PDF dell\'indice: %s' % pg.evaluate("() => FontiStudio.daIndice(Stato.prendi(" + LID + "), 0).intervalli"))
    # ---------- D ----------
    ora = pg.evaluate(BLOCCO)
    if os.environ.get('FOTO_PRIMA'): open(FOTO, 'w', encoding='utf8').write(json.dumps(ora, ensure_ascii=False, indent=1) + '\n')
    prima = json.load(open(FOTO, encoding='utf8'))
    for k in prima: ok(ora[k] == prima[k], 'D «%s» come prima: %s' % (k, [c for c in prima[k] if ora[k].get(c) != prima[k][c]] or 'uguale'))
    # ---------- E ----------
    e = pg.evaluate("""async () => { const u = (nome, id, pagine) => ({ nome, id, pagine, versione: 'c'.repeat(64) }), l = { id: 'libro-e', type: 'libro', updatedAt: 1, nome: 'E', materia: 'Prova', fonte: 'mano', pdf: [u('A.pdf', 'eA', 9), u('B.pdf', 'eB', 12)] }; await Stato.salva(l, true);
      const f = Lezione.nuova({ fileId: l.id, pagine: [11, 12], titolo: 'Nuova' }).fila, solo = { ...l, pdf: [l.pdf[0]] }, due = b => inFila(b, { 'A.pdf': 0, 'B.pdf': 9 }).pdf.map(x => x.segmentoDa);
      const r = { f, cambia: due({ ...l, pdf: [u('A.pdf', 'eA', 20), l.pdf[1]] }), arriva: due({ ...l, pdf: [...l.pdf, u('C.pdf', 'eC', 3)] }), tolto: due({ ...l, pdf: [l.pdf[1]] }), stesso: inFila(solo) === solo };
      const vk = 'ai~pianoE~u1~d1~v1', old = Lezione.nuova({ fileId: l.id, pagine: [2, 3, 4], titolo: 'Vecchia', piano: 'ai~pianoE~u1~d0~v0' }); delete old.fila; old.schermate = [{ concetto: 'x', pagine: [2], livello: 'media', testo: 'VECCHIA del piano [p. 2].', domande: [{ q: 'Perché?', giusta: 'x', perche: true, esiti: [1] }] }]; await Lezione.salva(old);
      const n = Lezione.tutte().length; await Lezione.dalPiano({ id: 'ai-pianoE', giorni: [], unita: [] }, { k: vk, uid: 'u1', t: 'U', sorgenteRef: { fileId: 'eB', nomeFile: 'B.pdf', pagine: [2, 4] } });
      return { ...r, stesse: Lezione.tutte().length === n, id: Lezione.prendi(old.id).piano === vk }; }""")
    ok(e['f'] == {'A.pdf': 0, 'B.pdf': 9} and e['cambia'] == [1, 10] and e['arriva'] == [1, 10, 22] and e['tolto'] == [10] and e['stesso'], 'E la lezione nuova tiene le sue basi se un file cambia, arriva o va via: %s' % e)
    ok(e['stesse'] and e['id'], 'E dal piano ricalcolato si riprende la lezione di prima, senza farne un\'altra')
    # ---------- F ---------- (D, 23/12: due difetti alti su 0859a400). Materie e lingue diverse: qui contano solo file e pagine
    f = pg.evaluate("""async () => { const u = (nome, id, pagine) => ({ nome, id, pagine, versione: 'd'.repeat(64) }), T = [u('A.pdf', 'fA', 10), u('B.pdf', 'fB', 20), u('C.pdf', 'fC', 5)], out = { tratti: {} };
      const lib = (id, pdf, o = {}) => ({ id, type: 'libro', updatedAt: Date.now(), nome: id, materia: 'Prova', fonte: 'mano', pdf, ...o }), conta = l => l.map(x => [x.nome, x.da, x.a]);
      for (const x of T) { const l = lib('libro-f0', T, { indicePdf: x.id }); out.tratti[x.nome] = [[1, 35], [21, 30]].map(([a, b]) => conta(QuizPiano.tratti(l, a, b))); }
      // una lezione su (file, pagine) quando il libro è `prima`; poi il libro diventa `dopo` e si chiede (file, pagine)
      const chiedi = async (id, prima, f1, p1, dopo, f2, p2, vecchia) => { let l = lib(id, prima.pdf, prima.o); await Stato.salva(l, true); const n = (l, f, p) => numeriLibro(l, [{ file: f, da: p[0], a: p[1] }]);
        let z; const ns = vecchia ? n({ ...l, pdf: l.pdf.filter(x => x.nome === f1) }, f1, p1) : n(l, f1, p1); z = Lezione.nuova({ fileId: id, pagine: ns, titolo: f1 + ' ' + p1 }); if (vecchia) { z = JSON.parse(JSON.stringify(z)); await Stato.elimina(z.id); delete z.fila; z.id = Lezione.idDi(id, ns); }
        z.schermate = [{ concetto: 'x', pagine: [ns[0]], livello: 'media', testo: f1 + ' ' + p1, domande: [] }]; await Stato.salva(z, true);
        l = lib(id, dopo.pdf, dopo.o); await Stato.salva(l, true); const altra = Lezione.nuova({ fileId: id, pagine: n(l, f2, p2), titolo: f2 + ' ' + p2 }), stessa = Lezione.nuova({ fileId: id, pagine: n(l, f1, p1), titolo: 'di nuovo' });
        return { altra: altra.titolo, stessa: stessa.id === z.id, vive: Lezione.tutte().filter(x => x.fileId === id).map(x => x.titolo).sort(), su: lezioneSu(l, n(l, f1, p1))?.id === z.id }; };
      const due = [u('A.pdf', 'gA', 10), u('B.pdf', 'gB', 20)], P = { pdf: due };
      out.vecchia = await chiedi('libro-f1', P, 'B.pdf', [12, 14], P, 'B.pdf', [2, 4], true);
      out.cresce = await chiedi('libro-f2', P, 'B.pdf', [2, 4], { pdf: [u('A.pdf', 'gA2', 15), due[1]] }, 'A.pdf', [12, 14]);
      out.indice = await chiedi('libro-f3', { pdf: due, o: { indicePdf: 'gA' } }, 'A.pdf', [2, 4], { pdf: due, o: { indicePdf: 'gB' } }, 'B.pdf', [2, 4]);
      out.arriva = await chiedi('libro-f4', { pdf: [u('B.pdf', '', 20), due[0]] }, 'A.pdf', [2, 4], { pdf: [u('B.pdf', 'gB', 20), due[0]] }, 'B.pdf', [2, 4]);
      out.cala = await chiedi('libro-f5', { pdf: [u('A.pdf', 'gA', 15), due[1]] }, 'A.pdf', [12, 14], P, 'B.pdf', [2, 4]);
      // due dispositivi, ognuno col suo libro: lezioni diverse, id diversi; la stessa lezione, lo stesso id
      const L = async (o, f) => { const l = lib('libro-f6', due, o); await Stato.salva(l, true); const z = Lezione.nuova({ fileId: l.id, pagine: numeriLibro(l, [{ file: f, da: 2, a: 4 }]), titolo: f }); await Stato.elimina(z.id); return z.id; };
      out.id = [await L({ indicePdf: 'gA' }, 'A.pdf'), await L({ indicePdf: 'gB' }, 'B.pdf'), await L({ indicePdf: 'gB' }, 'A.pdf'), await L({ indicePdf: 'gA' }, 'B.pdf')];
      const z2 = Stato.tutti('lezione').find(x => x.fileId === 'libro-f2' && x.titolo.startsWith('B')), l2 = Stato.prendi('libro-f2'); out.lettore = [lezioneDi('libro-f2', 17)?.id === z2.id, lezioneDi('libro-f2', 13)?.id === z2.id, numeriOra(l2, z2)];
      // un record vecchio o importato con due PDF dello stesso nome: la ricerca delle lezioni non cade
      const om = lib('libro-f8', [u('X.pdf', 'x1', 10), u('X.pdf', 'x2', 20)]); await Stato.salva(om, true); try { await Stato.salva({ id: 'lz-om', type: 'lezione', v: 1, updatedAt: 1, fileId: om.id, pagine: [2, 3], fila: { 'X.pdf': 10 }, titolo: 'om', livello: 'media', pos: 0, schermate: [] }, true); out.omonimi = [numeriOra(om, Stato.prendi('lz-om')), numeriOra(om, { ...Stato.prendi('lz-om'), pagine: [12, 13] }), lezioneSu(om, [12, 13]) === undefined]; } catch (e) { out.omonimi = String(e); } await Stato.elimina('lz-om');
      const du = (o, pdf = due) => { const l = lib('libro-f9', pdf); Stato.salva(l, true); return !!dubbioPdf({ fileId: l.id, pagine: [2, 4], ...o }); };
      out.dubbio = [du({}), du({ pagine: [12, 14] }), du({ fila: { 'A.pdf': 0 } }), du({ voce: 's' }), du({ piano: 'p' }), du({}, [due[0]]), du({}, [{ ...due[0], segmentoDa: 1 }, { ...due[1], segmentoDa: 11 }])];
      const ignoto = lib('libro-f7', [{ ...due[0], pagine: undefined }, due[1]]); out.ignoto = numeriLibro(ignoto, [{ file: 'B.pdf', da: 2, a: 2 }]);
      return out; }""")
    ok(f['tratti'] == {'A.pdf': [[['A.pdf', 1, 10], ['B.pdf', 1, 20], ['C.pdf', 1, 5]], [['B.pdf', 11, 20]]], 'B.pdf': [[['B.pdf', 1, 20], ['A.pdf', 1, 10], ['C.pdf', 1, 5]], [['A.pdf', 1, 10]]], 'C.pdf': [[['C.pdf', 1, 5], ['A.pdf', 1, 10], ['B.pdf', 1, 20]], [['B.pdf', 6, 15]]]}, 'F quiz: pagine giuste con l\'indice in ciascuno dei tre file (%s)' % f['tratti'])
    for k, d, tit in (('vecchia', 'lezione di prima su B 12-14, chiedo B 2-4', 'B.pdf 2,4'), ('cresce', 'A passa da 10 a 15 pagine, chiedo A 12-14', 'A.pdf 12,14'), ('indice', 'l\'indice passa a B, chiedo B 2-4', 'B.pdf 2,4'), ('arriva', 'arriva il file di B, chiedo B 2-4', 'B.pdf 2,4'), ('cala', 'A scende da 15 a 10 pagine, chiedo B 2-4', 'B.pdf 2,4')):
        ok(f[k]['altra'] == tit and len(f[k]['vive']) == 2, 'F %s: una lezione sua, non quella di altre pagine (%s)' % (d, f[k]))
    ok(all(f[k]['stessa'] and f[k]['su'] for k in ('vecchia', 'cresce', 'indice', 'arriva')), 'F e la lezione di prima si riprende ancora (%s)' % [(k, f[k]['stessa'], f[k]['su']) for k in ('vecchia', 'cresce', 'indice', 'arriva')])
    ok(f['id'][0] == f['id'][2] and f['id'][1] == f['id'][3] and f['id'][0] != f['id'][1], 'F due dispositivi: lezioni diverse hanno id diversi, la stessa lezione lo stesso id (%s)' % f['id'])
    ok(f['lettore'] == [True, False, [17, 18, 19]], 'F dal lettore la lezione si trova sulle pagine di adesso (%s)' % f['lettore'])
    ok(f['ignoto'] == [2], 'F un PDF che non dice quante pagine ha non sposta i numeri degli altri (%s)' % f['ignoto'])
    ok(f['omonimi'] == [[0, 0], [0, 0], True], 'F due PDF con lo stesso nome nel record: nessun errore, e la lezione sul secondo non passa al primo (%s)' % f['omonimi'])
    ok(f['dubbio'] == [True, False, False, False, False, False, False], 'F il dubbio sul PDF solo se più di uno ha quelle pagine e niente dice quale (%s)' % f['dubbio'])
    # G: A è cresciuto. La lezione di prima su B si riapre dal suo id, con le pagine di B
    pg.evaluate("() => document.querySelectorAll('dialog[open]').forEach(d => d.close())")
    g = pg.evaluate("""async () => { window.__ch = []; const z = Stato.tutti('lezione').find(x => x.fileId === 'libro-f2' && x.titolo.startsWith('B')), testi = { 'A.pdf': 15, 'B.pdf': 20 }; FontiStudioDrive.testo = async n => Array.from({ length: testi[n] }, (_, i) => n[0] + '-PAGINA-' + (i + 1) + ' con un testo abbastanza lungo da non sembrare una scansione.');
      z.schermate[0].testo = ''; z.schermate[0].pagine = z.pagine; await Stato.salva(z, true); void Lezione.apri(z.fileId, z.pagine, { id: z.id }); return z.id; }""")
    attesa(lambda: pg.wait_for_function("() => window.__ch.some(c => c.includes('PAGINA-'))", timeout=6000)); ch = ' '.join(pg.evaluate('window.__ch'))
    ok('B-PAGINA-2 ' in ch and 'B-PAGINA-4 ' in ch and 'A-PAGINA-12' not in ch, 'G riaperta dopo che A è cresciuto, Wind riceve le pagine di B')
    ok(pg.evaluate("() => Lezione.tutte().filter(x => x.fileId === 'libro-f2').length") == 2, 'G riaprirla non ne crea un\'altra')
    ok(not errs, 'nessun errore JS: %s' % errs[:3]); br.close()
srv.shutdown(); print('TUTTO OK' if not err else '%d ERRORI' % len(err)); raise SystemExit(bool(err))
