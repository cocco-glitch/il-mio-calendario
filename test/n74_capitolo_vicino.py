"""N74.a (31/12): «Automatica» cerca l'argomento nell'indice dei libri. Prima saltava le sigle (DNA, IVA: indice intero senza dirlo), contava
«ripasso» come argomento («Ripasso: il PIL» → solo «Ripasso di algebra», sbagliato) e senza materia guardava un libro solo.
Ora: titolo identico → già cercato, nel suo libro; non sicuro → i più vicini in alto e l'indice intero sotto. Riga sola: solo titolo identico e unico in tutti i libri."""
import os
from playwright.sync_api import sync_playwright
from comune import servi

QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', 'dist'))))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

BIO = ['1 La cellula', '2 La membrana plasmatica', '3 DNA e RNA', '4 Sintesi proteica', 'Ripasso del capitolo 4', '5 Il ciclo di Krebs e l’ATP']
ECO = ['1 Domanda e offerta', '2 Il PIL', '3 Ripasso di algebra', '4 IVA e imposte indirette', '5 La moneta', '6 AI e lavoro', '7 Dalla lira ai cambi fissi']
EN = ['1 Introduction', '2 The Economics of Memory', '3 Supply and Demand', '4 DNA Replication', '5 Review of Algebra']
SALVA = """([n, ind, mat]) => Stato.salva({ id: 'n74-' + n, type: 'libro', updatedAt: 0, nome: n, materia: mat, fonte: 'auto', mappa: null,
  indice: ind.map((c, k) => ({ capitolo: c, pagina: 2 + k * 2 })), pdf: [{ nome: n + '.pdf', id: 'locale-' + n, versione: 'v1', pagine: 2 + ind.length * 2 }] }, true)"""
APRI = """async ([a, m]) => { document.querySelectorAll('.visore, .foglio-sfondo, dialog').forEach(x => x.remove());
  await caricaFontiStudio(); await caricaChunk('quiz-piano.js', () => typeof QuizPiano !== 'undefined'); QuizPiano.perArgomento(a, m); }"""

def libri(pg, *ll):
    pg.evaluate("() => Stato.tutti('libro').forEach(l => Stato.elimina(l.id))")
    for l in ll: pg.evaluate(SALVA, list(l))

def cerca(pg, arg, mat=None):
    """Che cosa vede lo studente: testo cercato, libro scelto, righe vicine, righe dell'indice, nota."""
    pg.evaluate(APRI, [arg, mat])
    pg.locator('.qp .voce-lista', has_text='Automatica').click(); pg.locator('.qp-indice:not(.qp-vicini)').wait_for()
    t = lambda s: [x.split('\n')[0] for x in pg.locator(s + ' .voce-lista').all_inner_texts()]
    return {'q': pg.get_by_label('Cerca nell’indice del libro').input_value(), 'libro': pg.locator('.qp select').first.input_value()[4:],
            'vicini': t('.qp-vicini'), 'righe': t('.qp-indice:not(.qp-vicini)'), 'nota': 'Nessun capitolo di questo libro' in pg.locator('.qp').inner_text(), 'dubbio': 'Non sono sicuro' in pg.locator('.qp').inner_text()}

with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 360, 'height': 800})
    pg.on('pageerror', lambda e: err.append(str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')

    # 1. un libro per materia: sigle e «ripasso»
    for lib, casi in ((('Biologia', BIO, 'Biologia'), [('DNA', 'DNA e RNA'), ('RNA e ATP', None), ('Ripasso: DNA', 'DNA e RNA'), ('🔁 Ripasso 2 · DNA e RNA', 'DNA e RNA'),
                                                      ('Ripasso: la membrana plasmatica', 'La membrana plasmatica'), ('Le sintesi proteiche', 'Sintesi proteica')]),
                      (('Economia', ECO, 'Economia'), [('IVA', 'IVA e imposte indirette'), ('Ripasso: il PIL', 'Il PIL'), ('Ripasso: la moneta', 'La moneta'), ('AI', 'AI e lavoro')])):
        libri(pg, lib)
        for arg, atteso in casi:
            r = cerca(pg, arg)
            if atteso: ok(r['q'] == '' and r['vicini'][:1] == [x for x in lib[1] if x.endswith(' ' + atteso)] and r['righe'] == lib[1] and r['dubbio'] and not r['nota'], '«%s» → %s in cima, indice intero sotto (%s)' % (arg, atteso, r))
            else: ok(r['q'] == '' and r['dubbio'] and set(r['vicini']) == {'3 DNA e RNA', '5 Il ciclo di Krebs e l’ATP'} and r['righe'] == BIO, '«%s»: due capitoli a metà → tutti e due in alto, indice intero sotto (%s)' % (arg, r))

    # titolo identico (anche senza numero, maiuscole, accenti, punteggiatura) e unico: resta la riga sola, scritta nella ricerca; svuotandola torna l'indice
    libri(pg, ('Economia', ECO + ['8 Il PIL reale', '9 PIL'], 'Economia'))
    for arg, tit, n in (('La moneta', 'La moneta', 1), ('iva e imposte: indirette', 'IVA e imposte indirette', 1), ('Il PIL', 'Il PIL', 2)):
        r = cerca(pg, arg); ok(r['q'] == tit and len(r['righe']) == n and r['righe'][0].endswith(' ' + tit) and not r['vicini'] and not r['dubbio'], 'titolo identico «%s» (%s)' % (arg, r))
    pg.get_by_label('Cerca nell’indice del libro').fill(''); ok(pg.locator('.qp-indice .voce-lista').count() == 9, 'svuotando la ricerca torna l’indice intero')

    # «neurone» e «neurosi» si somigliano, ma sono due cose: mai scelti da soli
    libri(pg, ('Mente', ['1 Le nevrosi e la neurosi', '2 Il sonno'], 'Psicologia')); r = cerca(pg, 'Il neurone')
    ok(r['q'] == '' and r['vicini'] == ['1 Le nevrosi e la neurosi'] and len(r['righe']) == 2, 'parola simile ma diversa: solo proposta (%s)' % r)
    libri(pg, ('Economia', ECO, 'Economia'))

    # 2. titolo fatto solo di parole di servizio, assenti dai titoli: nessuna proposta, lo dice, indice intero
    r = cerca(pg, 'Ripasso generale')
    ok(r['nota'] and r['righe'] == ECO and not r['vicini'], '«Ripasso generale»: nessun capitolo proposto a caso (%s)' % r)

    # 3. due libri: si cerca in tutti; lo stesso capitolo in due libri si fa scegliere, con il nome del libro
    libri(pg, ('Biologia', BIO, 'Biologia'), ('Economia', ECO, 'Economia'))
    for arg, lib, cap in (('Ripasso: la sintesi proteica', 'Biologia', 'Sintesi proteica'), ('Ripasso: IVA', 'Economia', 'IVA e imposte indirette')):
        r = cerca(pg, arg); ok(r['libro'] == lib and r['vicini'][0].endswith(cap + ' · ' + lib) and len(r['righe']) > 5, 'senza materia trova «%s» nel libro giusto (%s)' % (arg, r))
    libri(pg, ('Biologia', BIO, 'Biologia'), ('Biologia due', ['1 Atomi', '2 DNA e RNA'], 'Biologia'))
    for arg in ('DNA e RNA', 'Ripasso: DNA e RNA'):
        r = cerca(pg, arg)
        ok(r['q'] == '' and sorted(r['vicini']) == ['2 DNA e RNA · Biologia due', '3 DNA e RNA · Biologia'], '«%s» in due libri: li mostra tutti e due col nome (%s)' % (arg, r))
    pg.locator('.qp-vicini .voce-lista', has_text='Biologia due').click()
    pg.get_by_text('PDF locale non più in cache').wait_for()   # PDF finto: il tocco è arrivato al file di quel libro

    # un titolo dentro un altro: due capitoli possibili, il più vicino per primo
    libri(pg, ('Biologia', ['1 La cellula vegetale', '2 La cellula', '3 I tessuti'], 'Biologia')); r = cerca(pg, 'Ripasso: la cellula')
    ok(r['q'] == '' and r['vicini'] == ['2 La cellula', '1 La cellula vegetale'], 'due capitoli con la stessa parola: il più vicino in cima, l’altro sotto (%s)' % r)

    # 4. libro inglese, argomento italiano: sigle sicure, parole simili solo proposte, mai «Introduction» o «Review»
    libri(pg, ('English', EN, 'Economia'))
    r = cerca(pg, 'Il DNA'); ok(r['vicini'] == ['4 DNA Replication'], 'libro inglese: la sigla basta (%s)' % r)
    r = cerca(pg, 'Ripasso di economia'); ok(r['q'] == '' and r['vicini'] == ['2 The Economics of Memory'] and r['righe'] == EN, 'parola simile: proposta in alto (%s)' % r)
    r = cerca(pg, 'Review: supply and demand'); ok(r['vicini'] == ['3 Supply and Demand'], 'argomento inglese con «Review:» (%s)' % r)
    r = cerca(pg, 'La fotosintesi'); ok(r['nota'] and r['righe'] == EN, 'niente di simile: lo dice (%s)' % r)

    # libri veri in piccolo: pezzi di parola, lettera che distingue, sigla dalle iniziali, stessa radice nelle due lingue
    libri(pg, ('Medicina', ['1 Cytoplasm and Cellular Organelles', '2 T Lymphocytes and Immunity', '3 B Lymphocytes and Immunity', '4 The Ovarian Reproductive System', '5 The Central Nervous System',
                            '6 Protein Synthesis', '7 Epatite B', '8 Epatite C'], 'Medicina'))
    for arg, primo in (('B-lymphocytes', '3 B Lymphocytes and Immunity'), ('CNS', '5 The Central Nervous System'), ('La sintesi proteica', '6 Protein Synthesis')):
        r = cerca(pg, arg); ok((r['vicini'] or r['righe'])[0] == primo and len(r['righe']) == 8, '«%s» → %s per primo (%s)' % (arg, primo, r))
    r = cerca(pg, 'Ripasso: epatite C'); ok(r['vicini'][0] == '8 Epatite C', 'la lettera distingue due titoli uguali (%s)' % r)
    for arg in ('Ripasso: inquinamento dell’aria', 'Metalli pesanti nelle acque'):
        r = cerca(pg, arg); ok(r['nota'] and not r['vicini'] and len(r['righe']) == 8, '«%s»: «aria» dentro «ovarian» o «nelle» dentro «organelles» non contano (%s)' % (arg, r))

    # parole di servizio che possono essere l'argomento (D, 31/12): poco peso, non zero; mai «Nessun capitolo» se una sta in un titolo
    libri(pg, ('Economia', ['1 Introduzione', '2 La domanda di mercato', '3 L’offerta', '4 Elasticità della domanda', '5 Lo Stato e le tasse', '6 Contabilità generale'], 'Economia'))
    for arg, primo in (('La domanda', '2 La domanda di mercato'), ('Domanda', '2 La domanda di mercato'), ('Ripasso: la domanda', '2 La domanda di mercato'), ('Curva di domanda', '2 La domanda di mercato'),
                       ('Domande sull’offerta', '3 L’offerta'), ('Lo Stato', '5 Lo Stato e le tasse'), ('Perché l’offerta è stata ridotta', '3 L’offerta')):
        r = cerca(pg, arg); ok(r['vicini'][:1] == [primo] and not r['nota'] and len(r['righe']) == 6, '«%s» → %s (%s)' % (arg, primo, r))
    libri(pg, ('Anatomy', ['6.6 Exercise, Nutrition, Hormones, and Bone Tissue', '10.1 Overview of Muscle Tissues', '10.2 Skeletal Muscle', '10.6 Exercise and Muscle Performance', '12.1 The Self and Identity',
                           '13 Il sé e l’identità', '14 Question Everything'], 'Medicina'))
    for arg, primo in (('Exercise', '6.6 Exercise, Nutrition, Hormones, and Bone Tissue'), ('Muscle exercise', '10.6 Exercise and Muscle Performance'), ('Il sé', '13 Il sé e l’identità'), ('Question', '14 Question Everything')):
        r = cerca(pg, arg); v = r['vicini']; ok((primo in v[:3] if arg == 'Exercise' else v[:1] == [primo]) and not r['nota'], '«%s» → %s (%s)' % (arg, primo, r))
    libri(pg, ('Chimica', ['1 Esercizi svolti', '2 I metalli pesanti'], 'Chimica')); r = cerca(pg, 'Esercizi sui metalli pesanti')
    ok(r['vicini'][:1] == ['2 I metalli pesanti'], '«Esercizi sui metalli pesanti»: conta il metallo, non l’esercizio (%s)' % r)

    # 5. scrivendo una ricerca o cambiando libro le proposte spariscono
    libri(pg, ('Biologia', BIO, 'Biologia')); cerca(pg, 'RNA e ATP'); pg.get_by_label('Cerca nell’indice del libro').fill('cellula')
    ok(pg.locator('.qp-vicini').count() == 0 and pg.locator('.qp-indice .voce-lista').count() == 1, 'ricerca a mano: restano solo i suoi risultati')

    # 6. 300 capitoli: il giusto si trova e l'indice sotto è intero
    libri(pg, ('Grande', ['%d Tema numero %s' % (i + 1, 'abcdefghij'[i // 30] + 'klmnopqrstuvwxyzabcdefghijklmn'[i % 30] + 'xo') for i in range(298)] + ['299 Il PIL', '300 Il PIL e la moneta'], 'Economia'))
    r = cerca(pg, 'Ripasso: moneta'); ok(r['vicini'] == ['300 Il PIL e la moneta'], '300 capitoli: trovato (%s)' % r['vicini'])
    r = cerca(pg, 'PIL e inflazione'); ok(len(r['righe']) == 300 and r['vicini'] == ['299 Il PIL', '300 Il PIL e la moneta'], '300 capitoli: vicini in alto, indice intero sotto (%d righe, %s)' % (len(r['righe']), r['vicini']))
    b.close()

print('N74.a: %d controlli falliti' % len(err) if err else 'TUTTO OK N74.a')
raise SystemExit(1 if err else 0)
