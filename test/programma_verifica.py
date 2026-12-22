"""157 fase 3 (18/12, utente «Claude verifica tutte le voci»): in «Crea piano» con un libro della Biblioteca e l'AI accesa,
Claude riceve per ogni voce del programma le (al massimo 3) pagine candidate trovate dal motore e risponde con la pagina che
la spiega e una frase copiata. L'app accetta la voce come «verificata» solo se la frase c'è davvero in quella pagina del PDF;
una frase inventata lascia il risultato del motore («trovata»), una voce senza pagine resta «assente».
EN (psicologia): il motore sceglie la pagina che nomina soltanto, Claude quella che spiega → cambia l'unità tenuta.
IT (patologia e genetica): stessa prova in italiano.
157 fase 4: unità brevi in una sessione L1–L4 (la coda dei quiz ne prepara i 4 livelli); in calendario le sezioni del foglio vanno nel loro ordine, non in quello del libro (EN con titoli di sezione, IT una riga per sezione). AI finta in pagina (nessuna rete), 360 px, nessun errore JS."""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url, scegli_materia, pdf_testo as pdf

srv, BASE = servi()
err = []
def ok(c, m, dato=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → %s' % (dato,)))
    if not c: err.append(m)

EN = pdf([['1.1 Neurons', 'Neurons communicate with each other.', 'At threshold an action potential', 'travels down the axon.'],
          ['1.2 Sleep', 'Sleep has several stages.', 'Most dreaming happens during REM sleep.'],
          ['2.1 Memory', 'In this chapter: serial position effect.', 'Memory has three stages.'],
          ['2.2 Recall', 'The serial position effect is the', 'tendency to recall the first and last', 'items of a list better than the middle.'],
          ['3.1 Learning', 'Classical conditioning pairs a neutral', 'stimulus with a meaningful one.']])
IT = pdf([['1.1 Fagocitosi', 'I fagociti riconoscono le particelle', 'opsonizzate dal complemento.'],
          ['1.2 Mediatori', 'In questo capitolo: operone lac, repressore.', 'I mediatori della flogosi sono molti.'],
          ['2.1 Regolazione genica', 'Quando manca il lattosio il repressore', 'si lega all operatore e blocca', 'la trascrizione dell operone lac.'],
          ['2.2 Altro', 'Niente di pertinente in questa pagina.']])
LIBRI = [['lb-psi', 'Psychology test', 'PSI', 'Psicologia', EN, [['1.1 Neurons', 1], ['1.2 Sleep', 2], ['2.1 Memory', 3], ['2.2 Recall', 4], ['3.1 Learning', 5]]],
         ['lb-pat', 'Patologia di prova', 'PAT', 'Patologia', IT, [['1.1 Fagocitosi', 1], ['1.2 Mediatori', 2], ['2.1 Regolazione genica', 3], ['2.2 Altro', 4]]]]
PREPARA = """async (libri) => { localStorage.setItem('imc-profilo-bio', JSON.stringify({ cronotipo: 'intermedio', oreSonnoMedie: '7-9', bloccoMin: 45 }));
  await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined');
  for (const [id, nome, cod, mat, b, indice] of libri) { await PdfCache.conserva('locale-' + id + '-0123456789abcdef0123', new Uint8Array(b), 'v1');
    Stato.salva({ id: 'mat-' + cod, type: 'materia', updatedAt: 0, codice: cod, nome: mat, colore: '#4a7' }, true);
    Stato.salva({ id, type: 'libro', updatedAt: 0, nome, materia: cod, fonte: 'auto', indice: indice.map(([capitolo, pagina]) => ({ capitolo, pagina })), indicePdf: 'locale-' + id + '-0123456789abcdef0123',
      mappa: { fonte: 'auto-stampati', tratti: [{ pdfDa: 1, pdfA: b.length ? 9 : 0, stampDa: 1 }], affidabilita: 'stimata' }, pdf: [{ nome: nome + '.pdf', id: 'locale-' + id + '-0123456789abcdef0123', versione: 'v1', pagine: indice.length }] }, true); }
  // AI finta: annotazioni dell'indice vuote; verifica: per ogni voce la pagina che contiene la frase decisa dal test
  Dominio.senzaAI = () => false; window.__ai = [];
  IA.testo = async (m) => { const s = m[0].content, u = m.map(x => x.content).join('\\n'); window.__ai.push(s.slice(0, 30));
    if (!/programma d.esame su un libro/.test(s)) return { testo: '{"unita":[]}' };
    const P = u.split(/\\n\\[(\\d+)\\] \\(pagina \\d+\\)\\n/), pag = {}; for (let i = 1; i < P.length; i += 2) pag[P[i]] = P[i + 1];
    const voci = [...u.matchAll(/^(\\d+)\\. (.+?) → pagine (.+)$/gm)].map(x => { const f = window.__frasi[x[2]]; if (!f) return { v: +x[1], p: 0, c: '' };
      const k = x[3].split(', ').find(k => (pag[k] || '').replace(/\\s+/g, ' ').includes(f.split(' ').slice(0, 3).join(' '))) || x[3].split(', ')[0];
      return { v: +x[1], p: +k, c: f }; });
    return { testo: JSON.stringify({ voci }) }; }; }"""

def prova(pg, materia, libro, programma, frasi):
    pg.evaluate("f => { window.__frasi = f; window.__ai = []; document.querySelectorAll('dialog, .visore, .foglio-sfondo').forEach(x => x.remove()); UI.studioPiano = null; PianiAI.apri(); }", frasi)
    pg.wait_for_selector('.pai-base .prof-riga')
    scegli_materia(pg, '.pai-base', materia)
    pg.locator('.pai-base select[aria-label="Libro della Biblioteca del piano"]').select_option(libro)
    pg.locator('.pai-base input[type=date]').fill(pg.evaluate('() => ymd(piuGiorni(new Date(), 29))'))   # esame tra 29 giorni, non a data fissa: dal 20/01/2027 sarebbe passata
    pg.locator('.pai-materia').nth(0).locator('textarea[aria-label="Programma d’esame o syllabus"]').fill(programma)
    pg.locator('details.pai-avanzate > summary').click(); pg.locator('details.pai-indice > summary').click()
    ai = pg.locator('details.pai-avanzate label:has-text("Mappa gli argomenti") input[type=checkbox]')
    if not ai.is_checked(): ai.check()
    largo = pg.evaluate("() => { const e = document.querySelector('.foglio'); return e ? e.scrollWidth > e.clientWidth + 1 : false; }")
    pg.locator('.foglio-testa button.forte', has_text='Crea').last.click()
    pg.wait_for_function("() => (!document.querySelector('.pai-base') && UI.studioPiano) || !!document.querySelector('.foglio .pai-scala') || /Piano non creato|mi serve/.test((document.querySelector('.foglio .pai-esito') || {}).textContent || '')", timeout=30000)
    r = pg.evaluate("""async () => { const p = Studio.pkPiani().find(x => x.id === UI.studioPiano); if (!p) return null; await caricaStrumentiQuiz();
      const sess = p.giorni.flatMap(g => g.voci).filter(v => v.livelloCognitivo && !v.isRipassoFSRS), quiz = PianificazioneQuiz.daPianoAI(p).map(x => JSON.stringify(x.micro));
      return { rich: Object.fromEntries((p.unita || []).map(u => [u.titolo, u.richieste || []])), unita: (p.unita || []).map(u => u.titolo), voci: Object.fromEntries((p.programma && p.programma.voci || []).map(v => [v.voce, [v.stato, v.pagina || 0]])), ai: window.__ai, sess: sess.map(v => v.t), quiz, ordine: [...new Set(p.giorni.flatMap(g => g.voci.map(v => v.uid)).filter(Boolean))].map(id => (p.unita.find(u => u.uid === id) || {}).titolo) }; }""")
    if r is not None:   # 157 allineamento 3: l'avviso del piano creato apre il rapporto voce per voce
        r['btn'] = pg.locator('.avviso button', has_text='Rapporto').count(); r['rapp'] = ''
        if r['btn']:
            pg.locator('.avviso button', has_text='Rapporto').last.click()
            pg.wait_for_function("() => [...document.querySelectorAll('dialog[open]')].some(d => /Programma d.esame/.test(d.textContent))", timeout=5000)
            r['rapp'] = pg.evaluate("() => [...document.querySelectorAll('dialog[open]')].filter(d => /Programma d.esame/.test(d.textContent)).pop().innerText")
            largo = largo or pg.evaluate("() => { const d = [...document.querySelectorAll('dialog[open]')].pop(); return d.scrollWidth > d.clientWidth + 1; }")
            # la stessa finestra dal menu del piano («⋯ Altre azioni del piano» → «📋 Programma d’esame»)
            r['dalPiano'] = pg.evaluate("""() => { document.querySelectorAll('dialog[open]').forEach(d => d.close()); const p = Studio.pkPiani().find(x => x.id === UI.studioPiano);
              const x = PianiAI.voci(p).find(v => v && /Programma d.esame/.test(v.testo)); if (!x) return ''; x.azione();
              const d = [...document.querySelectorAll('dialog[open]')].filter(d => /Programma d.esame/.test(d.textContent)).pop(); return d ? d.innerText : ''; }""")
    return r, largo

def riga(rapp, voce):
    return next((l for l in rapp.split('\n') if voce in l), '')

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    pg.evaluate(PREPARA, LIBRI)

    r, largo = prova(pg, 'Psicologia', 'lb-psi', '1. MEMORY\n- Serial position effect\n2. BRAIN\n- Action potential and threshold\n3. LEARNING\n- Classical conditioning\n- Lucid dreaming induction',
                     {'Serial position effect': 'tendency to recall the first and last', 'Action potential and threshold': 'action potentials are generated by sodium channels',
                      'Classical conditioning': 'Classical conditioning pairs a neutral'})
    ok(r is not None, 'EN: piano creato', r)
    if r:
        v = r['voci']
        ok(any('Controlli un programma' in x for x in r['ai']), 'EN: Claude interpellato per la verifica', r['ai'])
        ok(v.get('Serial position effect') == ['verificata', 4], 'EN: pagina che spiega scelta da Claude e frase trovata nel PDF → verificata, p. 4', v)
        ok(v.get('Action potential and threshold') == ['trovata', 1], 'EN: frase inventata rifiutata → resta il risultato del motore', v)
        ok(v.get('Classical conditioning') == ['verificata', 5], 'EN: verificata, p. 5', v)
        ok(v.get('Lucid dreaming induction', [''])[0] == 'assente', 'EN: voce che il libro non tratta dichiarata assente', v)
        ok(sorted(r['unita']) == ['Learning', 'Neurons', 'Recall'], 'EN: tenute solo le unità con una pagina-prova (Sleep e Memory fuori)', r['unita'])
        ok(all('L1–L4' in t for t in r['sess']) and len(r['sess']) == 3, 'EN (157 fase 4): unità di 1 pagina = una sessione L1–L4 ciascuna, non 4 blocchi da 30′', r['sess'])
        ok(len(r['quiz']) == 3 and all('"livelliRichiesti":4' in q for q in r['quiz']), 'EN (157 fase 4): la coda dei quiz prepara tutti e 4 i livelli della sessione L1–L4', [q[:160] for q in r['quiz']])
        ok(r['rich'].get('Recall') == [4] and r['rich'].get('Learning') == [5], 'EN (157 all. 4): ogni unità sa in quali pagine il libro spiega le voci del programma', r['rich'])
        ok(r['ordine'] == ['Recall', 'Neurons', 'Learning'], 'EN (157 fase 4): in calendario le sezioni del foglio nel loro ordine (MEMORY, BRAIN, LEARNING), non in quello del libro', r['ordine'])
    if r is not None:
        ok(r['btn'] >= 1, 'EN (157 all. 3): l’avviso del piano creato ha il pulsante «Rapporto»', r['btn'])
        q = r['rapp']
        ok('2 verificate, 1 da controllare, 1 non trovata' in q, 'EN (157 all. 3): il rapporto riassume le voci per stato', q[:300])
        ok('verificata' in riga(q, 'Serial position effect') and 'p. 4' in riga(q, 'Serial position effect') and '«' in riga(q, 'Serial position effect'), 'EN (157 all. 3): voce verificata con pagina e frase citata', riga(q, 'Serial position effect'))
        ok('da controllare' in riga(q, 'Action potential and threshold') and 'p. 1' in riga(q, 'Action potential and threshold'), 'EN (157 all. 3): voce trovata dall’app ma non verificata = da controllare, con la pagina', riga(q, 'Action potential and threshold'))
        ok(r['dalPiano'] == q, 'EN (157 all. 3): dal menu del piano si apre la stessa finestra con lo stesso rapporto', r['dalPiano'][:120])
        ok('non trovata' in riga(q, 'Lucid dreaming induction'), 'EN (157 all. 3): voce assente = non trovata', riga(q, 'Lucid dreaming induction'))
    ok(not largo, 'EN: a 360 px il foglio non scorre di lato')
    pg.screenshot(path='test/artifacts/programma-verifica-360.png')

    r, largo = prova(pg, 'Patologia', 'lb-pat', 'Operone lac e repressore\nFagocitosi e opsonizzazione\nPrioni e malattie da prioni',
                     {'Operone lac e repressore': 'si lega all operatore e blocca', 'Fagocitosi e opsonizzazione': 'I fagociti riconoscono le particelle'})
    ok(r is not None, 'IT: piano creato', r)
    if r:
        v = r['voci']
        ok(v.get('Operone lac e repressore') == ['verificata', 3], 'IT: verificata sulla pagina che spiega (p. 3), non su quella che nomina', v)
        ok(v.get('Fagocitosi e opsonizzazione') == ['verificata', 1], 'IT: verificata, p. 1', v)
        ok(v.get('Prioni e malattie da prioni', [''])[0] == 'assente', 'IT: assente', v)
        ok(sorted(r['unita']) == ['Fagocitosi', 'Regolazione genica'], 'IT: tenute le unità verificate', r['unita'])
        ok(r['rich'].get('Regolazione genica') == [3], 'IT (157 all. 4): pagine richieste nell’unità (p. 3, la pagina verificata)', r['rich'])
        ok(r['ordine'] == ['Regolazione genica', 'Fagocitosi'], 'IT (157 fase 4): senza elenco ogni riga è una sezione: prima l’operone, poi la fagocitosi', r['ordine'])
    if r is not None:
        q = r['rapp']
        ok('2 verificate, 0 da controllare, 1 non trovata' in q, 'IT (157 all. 3): riassunto del rapporto', q[:300])
        ok('verificata' in riga(q, 'Operone lac e repressore') and 'p. 3' in riga(q, 'Operone lac e repressore'), 'IT (157 all. 3): voce verificata con la pagina', riga(q, 'Operone lac e repressore'))
        ok('non trovata' in riga(q, 'Prioni e malattie da prioni'), 'IT (157 all. 3): voce non trovata', riga(q, 'Prioni e malattie da prioni'))
    ok(not largo, 'IT: a 360 px il foglio non scorre di lato')
    ok(not pagina_err, 'nessun errore in pagina', pagina_err[:2])
    b.close()

srv.shutdown()
if err:
    print('\nFALLITI %d' % len(err)); sys.exit(1)
print('\nTUTTO OK')
