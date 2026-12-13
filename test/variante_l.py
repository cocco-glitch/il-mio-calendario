"""Variante L, blocco 5 (12/12/2026, docs/architettura/quiz-variante-L.md §2): L6–L7 e ripiego per unità nel percorso vero della coda, in Chromium.
Con imc-quiz-variante = 'L' le domande le fa il cantiere (src/su-richiesta/07-cantierequiz.ts, 0 token) dalle fonti del lotto; poi filtro, revisore
cieco (L6) e revisore delle correzioni (L7) come quelle dell'AI. L'AI scrive solo quelle che mancano alla quota (ripiego per unità).
⭐ Universalità: fonti di biologia in italiano e di fisica in inglese, frasi scritte per il test; stesse attese (solo lingua e struttura).
- A (IT): 4 pronte tutte del cantiere, nessuna chiamata di scrittura, nessun «perché» dei distrattori (F), citazione = frase della fonte.
- B (EN): le domande del cantiere hanno parole inglesi (riparabile): L7 le riceve con «correggi» e le traduce nella stessa chiamata; 4 pronte in italiano,
  nessuna chiamata di scrittura.
- C (ripiego): con 3 definizioni il cantiere non fa multiple (servono 4 distrattori): l'AI scrive tutte e 4; con 6 definizioni e quota 8 il cantiere
  ne dà 6 e l'AI scrive le 2 che mancano.
- G (EN, 12/12): con 3 definizioni inglesi il cantiere dà 1 completamento con la risposta in inglese; L7 lo riceve con «parole inglesi» e
  traduce domanda e risposta nella stessa chiamata (prima veniva scartato: il 7% delle pronte del giro vero veniva dal cantiere).
- H (EN, 12/12): L7 non traduce una domanda del cantiere, che si scarta; il lotto dopo non la ripropone (memoria del lavoro nei checkpoint),
  ne entra un'altra del cantiere: ogni domanda passa dal cieco una volta sola.
- I (13/12, ambiguità di classe): definizioni lontane fra loro; il revisore cieco legge le frasi che definiscono tutte le opzioni del cantiere
  (ItemCantiere._riv) e non il testo intero (finestra B). IT ed EN; rosso sul codice di prima (2 FAIL).
- D: variante spenta → nessuna domanda del cantiere (percorso di sempre).
- E: nella coda, una domanda del cantiere bocciata dal cieco non torna ai revisori nel lotto dopo; ne entra un'altra del cantiere
  (in Crea quiz, 3 giri sullo stesso Cervello, la memoria delle già provate la prova test/cantiere.mjs).
- F: nessun errore JS. Servizi simulati: fornitore AI (test/mock_cervello.py; il cieco risponde con la corretta che il cantiere ha messo per prima),
  nessuna rete."""
import os, re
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

BIO = ('Il mitocondrio è l’organulo che produce la maggior parte dell’energia della cellula. Il ribosoma è la struttura cellulare che sintetizza le proteine a partire dall’RNA. '
       'Il cloroplasto è l’organulo che svolge la fotosintesi nelle cellule vegetali. Il lisosoma è l’organulo che digerisce le molecole e gli organuli danneggiati della cellula. '
       'Il nucleo è la regione della cellula che contiene il materiale genetico ereditario. Il centrosoma è la struttura che organizza i microtubuli durante la divisione cellulare.')
BIO3 = ('Il mitocondrio è l’organulo che produce la maggior parte dell’energia della cellula. Il ribosoma è la struttura cellulare che sintetizza le proteine a partire dall’RNA. '
        'Il nucleo è la regione della cellula che contiene il materiale genetico ereditario. Le cellule comunicano tra loro con segnali chimici di vario tipo.')
PHY = ('Refraction is the bending of light as it passes from one medium into another. Diffraction is the spreading of waves around the edges of an obstacle. '
       'Reflection is the return of light from a surface back into the medium it came from. Dispersion is the separation of white light into its component colors by a prism. '
       'Polarization is the restriction of the vibrations of a light wave to a single plane.')
PHY3 = ('Refraction is the bending of light as it passes from one medium into another. Diffraction is the spreading of waves around the edges of an obstacle. '
        'Reflection is the return of light from a surface back into the medium it came from. Light travels in straight lines through a uniform medium of any kind.')
# traduzione del revisore L7 finto (il modello vero traduce; qui un dizionario fisso basta a provare il percorso)
TRAD = """{ Refraction: ['Rifrazione', 'la deviazione della luce quando passa da un mezzo a un altro'], Diffraction: ['Diffrazione', 'l’allargarsi delle onde attorno ai bordi di un ostacolo'],
  Reflection: ['Riflessione', 'il ritorno della luce da una superficie nel mezzo da cui proviene'], Dispersion: ['Dispersione', 'la separazione della luce bianca nei suoi colori grazie a un prisma'],
  Polarization: ['Polarizzazione', 'la limitazione delle vibrazioni di un’onda luminosa a un solo piano'] }"""

GIRO = """async ([materia, testo, quante, variante, sbaglia, rifiuta]) => { const acc = CodaQuiz.accountAttuale(); await CodaQuiz.svuotaTutto();
  variante ? localStorage.setItem('imc-quiz-variante', variante) : localStorage.removeItem('imc-quiz-variante');
  await caricaChunk('quiz-cantiere.js', () => typeof CantiereQuiz !== 'undefined');
  if (!CantiereQuiz._g) { CantiereQuiz._g = CantiereQuiz.genera; CantiereQuiz.genera = (...a) => { const r = CantiereQuiz._g(...a); window._fatte += r.length; r.forEach(d => { _corrette[d.q] = d.t === 'mcq' ? d.o[0] : d.a[0]; }); return r; }; }
  await caricaChunk('quiz-cervello.js', () => typeof CervelloQuiz !== 'undefined');
  if (!CervelloQuiz._d) { CervelloQuiz._d = CervelloQuiz.daPagine; CervelloQuiz.daPagine = (x, ...r) => { window._unita = x.unita ? x.unita.length : -1; return CervelloQuiz._d(x, ...r); }; }
  window._unita = 0; window._fatte = 0; window._corrette = window._corrette || {}; const T = """ + TRAD + """, base = mockCervello({ prov: 'mock', ripara: v => { if (rifiuta && String(v.corretta || '').includes(rifiuta)) return {}; if (v.risposte) { const t = T[v.risposte[0]]; return t ? { domanda: 'Completa: «La …… è ' + t[1] + '.»', risposte: [t[0].toLowerCase()] } : {}; }
    const t = T[v.corretta]; return t ? { domanda: 'Come si chiama ' + t[1] + '?', corretta: t[0], opzioni: v.distrattori.map(x => (T[x.opzione] || [x.opzione])[0]) } : {}; } });
  const p = { scritte: 0, correggi: [], cieco: 0, visti: {}, fonti: [], domande: [] };
  const chiama = async (m, o) => { const s = m[0].content, u = m[1].content;
    if (s.includes('revisore delle correzioni')) { JSON.parse(u.split('\\n')[1]).forEach(v => v.correggi && p.correggi.push(v.correggi.join(' '))); return base(m, o); }
    if (s.includes('revisore')) { p.cieco++; p.fonti.push(u.split('FONTI:')[1] || ''); p.domande.push(u.split('DOMANDE:')[1].split('FONTI:')[0]); const bl = u.split('DOMANDE:')[1].split('FONTI:')[0].trim().split(/\\n\\n(?=\\d+\\))/);
      return { prov: 'mock', modello: 'mock', j: { esiti: bl.map(b => { const righe = b.split('\\n'), i = +righe[0].match(/^(\\d+)\\)/)[1], q = righe[0].replace(/^\\d+\\)\\s*(?:\\[completamento\\]\\s*)?/, '');
        const op = righe.slice(1).map(r => r.match(/^\\s+([A-E])\\) (.*)$/)).filter(Boolean), c = _corrette[q]; let x = op.find(r => r[2] === c) || op.find(r => /^Giusta/.test(r[2])) || ['', 'A'];
        p.visti[q] = (p.visti[q] || 0) + 1; if (sbaglia && q.includes(sbaglia)) x = op.find(r => r[2] !== c);
        return { i, risposta: op.length ? x[1] : c, ambigua: false, errori_contenuto: '', errori_italiano: '', applicazione_verificata: true }; }) } }; }
    p.scritte += +((u.match(/Scrivi (\\d+) domande a risposta multipla/) || [])[1] || 0); return base(m, o); };
  const l = await CodaQuizRunner.creaDaTesto(acc, testo, { quantita: quante, materia, maxPerBatch: quante }, 'L-' + materia + quante + variante);
  let r, k = 0; do { r = await CodaQuizRunner.avanza(acc, 'L', { chiama, soloLavori: [l.id] }); } while (r.esito === 'checkpoint' && ++k < 4);
  const x = (await CodaQuiz.lista(acc)).find(y => y.id === l.id), ris = x.risultati || [];
  localStorage.removeItem('imc-quiz-variante');
  return { ...p, fonti: p.fonti, domande: p.domande, fatte: _fatte, unita: _unita, pagineLavoro: (x.input && x.input.pagine || []).length, pronte: ris.length, cantiere: ris.filter(d => d.prov === 'cantiere').length, completamenti: ris.filter(d => d.prov === 'cantiere' && d.tipo === 'completamento').length, sospese: (x.revisioni || []).map(s => (s.motivi || []).join(' · ')),
    q: ris.map(d => d.domanda), ew: ris.map(d => (d.spiegazioneDistrattori || []).length), cit: ris.map(d => (d.citazioni || []).map(c => c.t || c)[0] || '') }; }"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx.route('https://**/*', lambda r: r.abort()); ctx.add_init_script(MOCK_CERVELLO)
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(url); pg.wait_for_selector('.tabbar')
    pg.evaluate("caricaStrumentiQuiz()"); pg.wait_for_function("() => typeof CodaQuiz !== 'undefined' && typeof CodaQuizRunner !== 'undefined'")

    a = pg.evaluate(GIRO, ['Biologia', BIO, 4, 'L', ''])
    ok(a['pronte'] == 4 and a['cantiere'] == 4 and a['scritte'] == 0 and not a['sospese'], 'A IT: 4 pronte dal cantiere, 0 domande scritte dall\'AI (%s)' % {k: a[k] for k in ('pronte', 'cantiere', 'scritte', 'sospese')})
    ok(all(n == 0 for n in a['ew']) and all(c and c in BIO for c in a['cit']) and all(q.startswith('Come si chiama') for q in a['q']),
       'A IT: nessun «perché» dei distrattori, citazione = frase della fonte (%s)' % a['q'][:2])

    e = pg.evaluate(GIRO, ['Physics', PHY, 4, 'L', ''])
    ok(e['pronte'] == 4 and e['cantiere'] == 4 and e['scritte'] == 0, 'B EN: 4 pronte dal cantiere, 0 scritte (%s)' % {k: e[k] for k in ('pronte', 'cantiere', 'scritte', 'sospese')})
    ok(len(e['correggi']) >= 4 and all('parole inglesi' in c for c in e['correggi']) and all(q.startswith('Come si chiama ') and not re.search(r'\b(?:the|of|light|is)\b', q) for q in e['q']),
       'B EN: L7 riceve «parole inglesi» e le traduce nella stessa chiamata (%d «correggi»: %s; %s)' % (len(e['correggi']), e['correggi'][:1], e['q'][:2]))
    ok(all(c and c in PHY for c in e['cit']), 'B EN: la citazione resta la frase inglese della fonte (%s)' % e['cit'][:1])

    c = pg.evaluate(GIRO, ['Biologia', BIO3, 4, 'L', ''])
    # 12/12 (utente): nella coda i completamenti del cantiere entrano fino al 30% della quota (qui 1 su 4); le multiple mancanti le scrive l'AI
    ok(c['pronte'] == 4 and c['cantiere'] == 1 and c['completamenti'] == 1 and c['scritte'] == 3,
       'C ripiego: 3 definizioni → nessuna multipla dal cantiere, 1 completamento (30%% di 4) e l\'AI ne scrive 3 (%s)' % {k: c[k] for k in ('pronte', 'cantiere', 'completamenti', 'scritte')})
    g = pg.evaluate(GIRO, ['Physics', PHY3, 4, 'L', ''])
    gf = [q for q in g['q'] if '……' in q]
    ok(g['pronte'] == 4 and g['cantiere'] == 1 and g['completamenti'] == 1 and g['scritte'] == 3,
       'G EN: 3 definizioni inglesi → 1 completamento del cantiere riparato da L7 e 3 multiple dall\'AI (%s)' % {k: g[k] for k in ('pronte', 'cantiere', 'completamenti', 'scritte', 'sospese')})
    ok(len(gf) == 1 and gf[0].startswith('Completa: «La …… è ') and not re.search(r'\b(?:the|of|light|is)\b', gf[0]) and any('parole inglesi' in c for c in g['correggi']),
       'G EN: il completamento arriva a L7 con «parole inglesi» ed esce in italiano (%s · %s)' % (gf, g['correggi'][:1]))
    ok(g['unita'] >= 1 and g['unita'] == g['pagineLavoro'], 'G: la coda passa al cervello tutte le pagine dell\'unità, non solo la finestra del blocco (%s di %s)' % (g['unita'], g['pagineLavoro']))
    h = pg.evaluate(GIRO, ['Physics', PHY, 4, 'L', '', 'Dispersion'])
    ok(h['pronte'] == 4 and h['cantiere'] == 4 and max(h['visti'].values()) == 1 and not any('dispersion' in q.lower() or 'separazione della luce' in q for q in h['q']),
       'H EN: la domanda che L7 non traduce si scarta e il lotto dopo non la ripropone; ne entra un\'altra del cantiere (%s; %s)' % ({k: h[k] for k in ('pronte', 'cantiere', 'scritte')}, {k[:40]: v for k, v in h['visti'].items()}))
    c2 = pg.evaluate(GIRO, ['Biologia', BIO, 8, 'L', ''])
    ok(c2['cantiere'] == 6 and c2['scritte'] == 2 and c2['pronte'] == 8, 'C ripiego: quota 8 → 6 dal cantiere e 2 dall\'AI (%s)' % {k: c2[k] for k in ('pronte', 'cantiere', 'scritte', 'sospese')})

    # I (13/12, ambiguità di classe): definizioni lontane fra loro (5 frasi in mezzo); il revisore cieco riceve, oltre alle citazioni ± 2, le frasi che
    # definiscono le altre opzioni, e non il testo intero (la frase centrale fra due definizioni resta fuori). IT (biologia) ed EN (fisica)
    for materia, base in (('Biologia', BIO), ('Physics', PHY)):
        defs = [x.strip() + '.' for x in base.split('. ') if x.strip()]
        defs = [x[:-1] if x.endswith('..') else x for x in defs]
        it = materia == 'Biologia'
        pos = ['alto', 'basso', 'centrale', 'laterale', 'finale'] if it else ['upper', 'lower', 'central', 'side', 'final']
        ordn = ['primo', 'secondo', 'terzo', 'quarto', 'quinto', 'sesto'] if it else ['first', 'second', 'third', 'fourth', 'fifth', 'sixth']
        riempi = lambda k, j: ('Nel %s riquadro %s si ripassano con calma gli esempi visti a lezione.' % (ordn[k], pos[j])) if it else ('In the %s %s box students review the examples seen in class.' % (ordn[k], pos[j]))
        T = ' '.join(d + ' ' + ' '.join(riempi(k, j) for j in range(5)) for k, d in enumerate(defs))
        r = pg.evaluate(GIRO, [materia, T, 4, 'L', ''])
        F = '\n'.join(r['fonti']); D = '\n'.join(r['domande'])
        mancano = [d for d in defs if d not in F]
        centrali = [riempi(k, 2) for k in range(len(defs))]
        ok(r['cantiere'] >= 4 and not mancano, 'I %s: il cieco legge le definizioni di tutte le opzioni del cantiere (%d domande, mancano %s)' % (materia, r['cantiere'], mancano[:2]))
        ok(not any(c in F for c in centrali), 'I %s: finestra B, non il testo intero (frasi centrali presenti: %s)' % (materia, [c for c in centrali if c in F][:1]))

    d = pg.evaluate(GIRO, ['Biologia', BIO, 4, '', ''])
    ok(d['cantiere'] == 0 and d['fatte'] == 0 and d['scritte'] == 4 and d['pronte'] == 4, 'D variante spenta: percorso di sempre, il cantiere non gira (%s)' % {k: d[k] for k in ('pronte', 'cantiere', 'scritte', 'fatte')})
    s = pg.evaluate(GIRO, ['Biologia', BIO, 4, 'L', 'energia'])
    vm = {q[:50]: n for q, n in s['visti'].items()}
    ok(s['pronte'] == 4 and s['cantiere'] == 4 and max(s['visti'].values()) == 1 and not any('energia' in q for q in s['q']),
       'E il cieco boccia una domanda del cantiere: nel lotto dopo non torna ai revisori, ne entra un\'altra del cantiere (%s; %s)' % ({k: s[k] for k in ('pronte', 'cantiere', 'scritte')}, vm))
    ok(not pagina_err, 'F: nessun errore JS (%s)' % pagina_err[:2])
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
raise SystemExit(1 if err else 0)
