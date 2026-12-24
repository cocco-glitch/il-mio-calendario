"""K-13: «Esporta (Anki/Quizlet)» produce file che Anki importa davvero, anche con le carte a completamento.
Prima: le carte cloze uscivano nella colonna Fronte con la sintassi dell'app «{{mitocondrio}}», che Anki non riconosce
(in un mazzo Base diventano testo con le graffe; non nascono carte a completamento). E il nome del mazzo finiva tale e quale
nel nome del file («Bio/Chimica: 1» non è un nome valido su Windows).
Ora: carte base nel file di sempre (formato invariato); carte a completamento in «<mazzo> (completamento).txt» con
#notetype:Cloze e {{c1::…}} (tutti i buchi in c1: una carta che li nasconde insieme, come nell'app).
"""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

CATTURA = """async ([nome, carte]) => { await caricaChunk('carte-pilota.js', () => typeof esportaMazzo !== 'undefined');
  const m = Carte.nuovoMazzo(nome); Carte.riempi(m.id, carte);
  const file = [], o = URL.createObjectURL, c = HTMLAnchorElement.prototype.click, attese = [];
  URL.createObjectURL = b => { const x = { testo: '' }; file.push(x); attese.push(b.text().then(t => x.testo = t)); return 'blob:x' + file.length; };
  HTMLAnchorElement.prototype.click = function () { file[file.length - 1].nome = this.download; };
  try { esportaMazzo(m); } finally { URL.createObjectURL = o; HTMLAnchorElement.prototype.click = c; }
  await Promise.all(attese); return file; }"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', accept_downloads=True, locale='it-IT', timezone_id='Europe/Rome')
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')

    # 1. solo carte base: file identico a prima
    f = pg.evaluate(CATTURA, ['Solo base', [{'f': 'uno', 'r': 'due\ttre'}]])
    ok(len(f) == 1 and f[0]['nome'] == 'Solo base.txt', '1: mazzo di sole carte base → un file «Solo base.txt» (%s)' % [x.get('nome') for x in f])
    ok(f and f[0]['testo'] == '#separator:tab\n#html:false\n#columns:Fronte\tRetro\nuno\tdue tre', '1: formato invariato (%r)' % (f and f[0]['testo']))

    # 2. mazzo misto con nome che contiene caratteri vietati nei nomi di file
    carte = [{'f': 'Capitale d\'Italia?', 'r': 'Roma'},
             {'f': 'Il {{mitocondrio}} produce {{ATP}}', 'r': 'respirazione cellulare'},
             {'f': 'La formula è {{H2O}}', 'r': ''}]
    f = pg.evaluate(CATTURA, ['Bio/Chimica: 1?', carte])
    nomi = [x.get('nome') for x in f]
    ok(nomi == ['Bio Chimica 1.txt', 'Bio Chimica 1 (completamento).txt'], '2: due file con nome ripulito (%s)' % nomi)
    base = f[0]['testo'].split('\n') if f else []
    ok(base[:3] == ['#separator:tab', '#html:false', '#columns:Fronte\tRetro'] and base[3:] == ["Capitale d'Italia?\tRoma"],
       '2: il file base ha solo la carta base (%s)' % base[3:])
    cl = f[1]['testo'].split('\n') if len(f) > 1 else []
    ok(cl[:4] == ['#separator:tab', '#html:false', '#notetype:Cloze', '#columns:Testo\tExtra'], '2: intestazione Anki per il tipo Cloze (%s)' % cl[:4])
    ok(cl[4:] == ['Il {{c1::mitocondrio}} produce {{c1::ATP}}\trespirazione cellulare', 'La formula è {{c1::H2O}}\t'],
       '2: buchi in sintassi Anki {{c1::…}}, Extra nella seconda colonna (%s)' % cl[4:])
    ok(not any('{{' in r and '{{c1::' not in r for r in cl[4:]), '2: nessun buco rimasto nella sintassi dell\'app')
    ok(all(r.count('\t') == 1 for r in base[3:] + cl[4:]), '2: ogni riga ha esattamente 2 colonne')

    # 3. solo completamenti: un solo file, quello Cloze
    f = pg.evaluate(CATTURA, ['Solo buchi', [{'f': 'Il {{cuore}} pompa', 'r': ''}]])
    ok([x.get('nome') for x in f] == ['Solo buchi (completamento).txt'], '3: mazzo di soli completamenti → solo il file Cloze (%s)' % [x.get('nome') for x in f])

    # 4. dal menu del mazzo, con download veri
    scaricati = []
    pg.on('download', lambda d: scaricati.append(d))
    pg.evaluate("""() => { const m = Carte.nuovoMazzo('Menu'); Carte.riempi(m.id, [{ f: 'a', r: 'b' }, { f: 'Il {{rene}} filtra', r: '' }]); opzioniMazzo(m); }""")
    pg.get_by_role('button', name='Condividi o esporta').click(); pg.get_by_role('button', name='Per Anki o Quizlet').click()   # 23/12 (S2)
    pg.wait_for_function("() => /Scaricati 2 file/.test(document.body.innerText)", timeout=15000)
    nomi = sorted(d.suggested_filename for d in scaricati)
    ok(nomi == ['Menu (completamento).txt', 'Menu.txt'], '4: dal menu partono 2 download (%s)' % nomi)

    # 5. 24/12: il giro contrario. Il file dell'app si rilegge uguale, e nei file di Anki le colonne di servizio (identificativo, tipo, mazzo, etichette) non diventano domanda e risposta
    LEGGI = '''async t => { await caricaChunk('studio-verifica.js', () => typeof ImportaCarte !== 'undefined'); return ImportaCarte.leggi('x.txt', t).carte.map(c => [c.f, c.r, c.tag || '']); }'''
    giro = [{'f': 'Dove sta il ribosoma?', 'r': 'Nel citoplasma'}, {'f': 'What is demand?', 'r': 'Quantity :: at each price'}, {'f': 'Il {{nefrone}} filtra {{180}} litri', 'r': ''}]
    r = [c for x in pg.evaluate(CATTURA, ['Giro', giro]) for c in pg.evaluate(LEGGI, x['testo'])]
    ok(r == [[c['f'], c['r'], ''] for c in giro], '5: esportato e reimportato, le stesse carte, completamento compreso (%s)' % r)
    for nome, testo, atteso in (
        ('identificativo, tipo, mazzo e etichette', '#separator:tab\n#html:false\n#guid column:1\n#notetype column:2\n#deck column:3\n#tags column:6\nab$1\tBasic\tBio\tDove sta il ribosoma?\tNel citoplasma\tcellula\ncd$2\tBasic\tEco\tWhat is demand?\tQuantity\tmarket',
         [['Dove sta il ribosoma?', 'Nel citoplasma', 'cellula'], ['What is demand?', 'Quantity', 'market']]),
        ('completamento con identificativo', '#separator:tab\n#guid column:1\n#notetype column:2\nx1\tCloze\tIl {{c1::cuore}} pompa\t', [['Il {{cuore}} pompa', '', '']]),
        ('solo etichette', '#separator:tab\n#tags column:3\nDove?\tQui\tbio', [['Dove?', 'Qui', 'bio']]),
        ('senza intestazione', 'Dove?\tQui\tbio', [['Dove?', 'Qui', 'bio']])):
        r = pg.evaluate(LEGGI, testo); ok(r == atteso, '5: file di Anki, %s (%s)' % (nome, r))
    ok(not pagina_err, 'nessun errore in pagina (%s)' % pagina_err[:2])
    b.close()

srv.shutdown()
if err:
    print('\nFALLITI %d' % len(err)); sys.exit(1)
print('\nTUTTO OK')
