"""25/12/2026 (caso 3, rilievo di D): un piano nato dall'indice di un libro resta su quel libro, qualunque cosa si aggiunga dopo.
Prima la fonte non era scritta nel piano: a ogni lettura vinceva il libro della materia con più pagine d'inizio uguali; con un'altra
edizione il piano restava senza libro, con una dispensa dall'indice fitto passava alla dispensa in silenzio.
A. nessun libro scelto, un solo libro mappato (Neurologia, italiano);  B. libro scelto, PDF non leggibile, ripiego sull'indice
(Economia, libro in inglese);  C. libro scelto senza PDF dell'indice (Biologia: due PDF, indice già pronto).
Per ognuno: altra edizione con le stesse pagine; indice riestratto con una pagina cambiata più una dispensa fitta; «Ricalcola»; libro eliminato.
D. piani già creati, senza il libro scritto: se la scelta è certa (titoli e pagine) si fissa una volta, in un record a parte e senza
toccare il piano; se non lo è non si scrive niente e resta la scelta di prima.
I piani di A, B e C nascono dai pulsanti di «Crea piano». Servizi simulati: nessuno, la rete è chiusa. Uso: python3 test/piano_libro_fisso.py"""
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url, scegli_materia

srv, BASE = servi()
err = []
def ok(c, m, dato=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → %s' % (dato,)))
    if not c: err.append(m)

VOCI = lambda pre: [{'capitolo': '%d %s %d' % (i + 1, pre, i + 1), 'pagina': 1 + i * 10} for i in range(6)]
LIBRO = """([id, nome, mat, indice, pdf, primo]) => Stato.salva({ id, type: 'libro', updatedAt: 0, nome, materia: mat, fonte: 'auto', mappa: null, indice,
  pdf: pdf.map((p, i) => ({ nome: p + '.pdf', id: p, versione: 'v1', pagine: 200, ...(i ? { segmentoDa: 201 } : {}) })), ...(primo ? { indicePdf: pdf[0] } : {}) }, true)"""
FONTI = """id => { const p = Studio.pkPiani().find(x => x.id === id); return [...new Set(p.unita.map(u => { const x = fonteUnita(p, u); return x ? x.l.id : 'nessun libro'; }))]; }"""
RICALCOLA = """async id => { const p = Studio.pkPiani().find(x => x.id === id); await PianiAI.adatta(async A => { const r = await A.ricalcola(p); if (r && r.piano) PianiAI.salvaPiano(r.piano); }); }"""

TITOLI = {  # due libri diversi per materia, con titoli in comune come nei manuali veri
  'IST': ('it', ['Introduzione', 'La cellula', 'Epitelio di rivestimento', 'Epitelio ghiandolare', 'Tessuto connettivo', 'Tessuto adiposo', 'Cartilagine', 'Tessuto osseo', 'Il sangue', 'Tessuto muscolare', 'Tessuto nervoso', 'Apparato digerente', 'Il fegato', 'Il rene', 'La cute', 'Occhio e orecchio'],
     ['Introduzione', 'Metodi di studio', 'La cellula', 'Gli epiteli', 'Tessuto connettivo', 'Cartilagine', 'Osso e ossificazione', 'Il sangue', 'Emopoiesi', 'Il muscolo', 'Tessuto nervoso', 'Organi linfatici', 'La cute', 'Ghiandole endocrine', 'Il rene', 'Apparato genitale']),
  'DIR': ('it', ['Le fonti del diritto', 'La persona fisica', 'La persona giuridica', 'I diritti reali', 'La proprietà', 'Il possesso', 'Le obbligazioni', 'Il contratto', 'La responsabilità civile', 'La famiglia', 'Le successioni', 'La tutela dei diritti'],
     ['Le fonti del diritto', 'Il rapporto giuridico', 'La proprietà', 'Usufrutto e servitù', 'Il possesso', 'Le obbligazioni', 'Il contratto', 'I singoli contratti', 'I fatti illeciti', 'Il matrimonio', 'Le successioni', 'La prescrizione']),
  'PSY': ('en', ['Introduction', 'Research Methods', 'Biopsychology', 'States of Consciousness', 'Sensation and Perception', 'Learning', 'Thinking and Intelligence', 'Memory', 'Lifespan Development', 'Emotion and Motivation', 'Personality', 'Social Psychology', 'Psychological Disorders', 'Therapy and Treatment'],
     ['Introduction', 'The Brain and Behavior', 'Sensation and Perception', 'Learning', 'Memory', 'Language and Thought', 'Intelligence', 'Human Development', 'Motivation', 'Personality', 'Stress and Health', 'Psychological Disorders', 'Treatment', 'Groups and Society']),
  'MIC': ('en', ['Thinking Like an Economist', 'Supply and Demand', 'Elasticity', 'Consumer Surplus', 'Taxation', 'International Trade', 'Externalities', 'Public Goods', 'The Costs of Production', 'Competitive Markets', 'Monopoly', 'Oligopoly', 'Labor Markets'],
     ['Scarcity and Choice', 'Supply and Demand', 'Elasticity', 'Utility', 'Production', 'The Costs of Production', 'Perfect Competition', 'Monopoly', 'Game Theory', 'Externalities', 'Labor Markets', 'Inequality', 'Information'])}
# piani già creati, senza il libro scritto: 4 materie × 9 biblioteche × 3 profondità/titoli; `vero` = il libro da cui è nato (null = non c'è più)
MISURA = """async T => { await caricaChunk('motore-piano.js', () => typeof MotorePiano !== 'undefined'); await caricaChunk('piano-mappa.js', () => typeof MappaPiano !== 'undefined'); await Studio.pronto();
  let x = 11; const caso = n => { x = (x * 1103515245 + 12345) % 2147483648; return Math.floor(x / 65536) % n; }, righe = [], nati = [];
  const pagine = n => { let p = 1; return Array.from({ length: n }, () => { const q = p; p += 8 + caso(30); return q; }); }, ind = (t, pp) => t.map((c, i) => ({ capitolo: (i + 1) + ' ' + c, pagina: pp[i] }));
  const lib = (id, mat, indice) => Stato.salva({ id, type: 'libro', updatedAt: 0, nome: id, materia: mat, fonte: 'auto', mappa: null, indice, pdf: [{ nome: id + '.pdf', id: 'pdf-' + id, versione: 'v1', pagine: 900 }] }, true);
  const v = m => ({ materiaCodice: m, archetipo: 'scienze_sperimentali', sorgentiDriveIds: [], dataTarget: ymd(piuGiorni(new Date(), 200)), livelloPartenza: 'da_zero', livelloObiettivo: 2, finestreSettimanali: [0, 1, 2, 3, 4, 5, 6].map(g => ({ giornoSettimana: g, oraInizio: '08:00', oraFine: '21:00' })), maxOreGiorno: 8 });
  const SCENE = { solo: 1, 'altro libro': 1, 'edizione spostata': 1, 'edizione uguale': 1, 'edizione spostata a metà': 1, 'dispensa fitta': 1, 'indice riestratto': 1, 'tutto insieme': 1, 'libro sparito': 1 };
  for (const [m0, [lingua, A, B]] of Object.entries(T)) for (const scena of Object.keys(SCENE)) for (const modo of ['uguali', 'programma', 'riscritti']) {
    const m = m0 + righe.length, a = 'lm-' + m, pp = pagine(A.length), ia = ind(A, pp); lib(a, m, ia);
    const r = await Pianificatore.creaPiano(v(m), PianiAI.dipendenze({ usaAI: false, testoIndice: testoIndiceLibro(Stato.prendi(a)), pid: 'ai-m' + righe.length, titolo: 'Prova', materia: m })); if (!r.piano) throw new Error('senza piano: ' + JSON.stringify(r.fatt).slice(0, 300));
    const p = r.piano; if (modo === 'programma') p.unita = p.unita.filter((_, i) => i % 3 === 0); if (modo === 'riscritti') p.unita.forEach((u, i) => { if (i % 2) u.titolo = (lingua === 'it' ? 'Studio di: ' : 'Study of ') + u.titolo; });
    nati.push(p); const s = scena, tutto = s === 'tutto insieme';
    if (s === 'altro libro' || tutto || s === 'libro sparito') lib(a + '-b', m, ind(B, pagine(B.length)));
    if (s === 'edizione spostata' || tutto || s === 'libro sparito') lib(a + '-ed', m, ind(A, pp.map(n => n + 4)));
    if (s === 'edizione uguale') lib(a + '-ug', m, ia);
    if (s === 'edizione spostata a metà') lib(a + '-me', m, ind(A, pp.map((n, i) => i < A.length / 2 ? n : n + 6)));
    if (s === 'dispensa fitta' || tutto) lib(a + '-di', m, Array.from({ length: 400 }, (_, i) => ({ capitolo: (lingua === 'it' ? 'Scheda ' : 'Handout ') + (i + 1), pagina: i + 1 })));
    if (s === 'indice riestratto') lib(a, m, ia.map((y, i) => i === 3 ? { ...y, pagina: y.pagina + 1 } : y));
    if (s === 'libro sparito') Stato.elimina(a);
    righe.push([lingua, scena, modo, p.id, s === 'libro sparito' ? null : a]);
  }
  for (const p of nati) PianiAI.salvaPiano(p);   // alla fine: se no ogni piano toglie ore al successivo
  const prima = Object.fromEntries(righe.map(q => [q[3], [Stato.prendi('pk-' + q[3])?.updatedAt, JSON.stringify(Stato.prendi('pk-' + q[3])?.contenuto)]])), oggi = righe.map(q => { const p = Studio.pkPiani().find(z => z.id === q[3]); return fonteUnita(p, p.unita[0])?.l.id || null; });
  fissaLibri(); const n2 = fissaLibri();
  return { n2, intatti: righe.every(q => JSON.stringify(prima[q[3]]) === JSON.stringify([Stato.prendi('pk-' + q[3])?.updatedAt, JSON.stringify(Stato.prendi('pk-' + q[3])?.contenuto)])),
    righe: righe.map((q, i) => { const f = Stato.prendi('lp-' + q[3])?.libro[0] || null, p = Studio.pkPiani().find(z => z.id === q[3]); return [q[0], q[1], q[2], f === null ? 'incerto' : f === q[4] ? 'giusto' : 'sbagliato', f === null ? (fonteUnita(p, p.unita[0])?.l.id || null) === oggi[i] : true]; }) }; }"""

def crea(pg, materia, libro=None):
    pg.evaluate("() => { document.querySelectorAll('dialog, .visore, .foglio-sfondo').forEach(x => x.remove()); UI.studioPiano = null; PianiAI.apri(); }")
    pg.wait_for_selector('.pai-base .prof-riga')
    scegli_materia(pg, '.pai-base', materia)
    if libro: pg.locator('.pai-base select[aria-label="Libro della Biblioteca del piano"]').select_option(libro)
    pg.locator('.pai-base input[type=date]').fill(pg.evaluate('() => ymd(piuGiorni(new Date(), 29))'))
    pg.locator('details.pai-avanzate > summary').click(); pg.locator('details.pai-indice > summary').click()
    pg.locator('details.pai-avanzate label:has-text("Mappa gli argomenti") input[type=checkbox]').evaluate('c => { if (c.checked) c.click(); }')
    pg.locator('.foglio-testa button.forte', has_text='Crea').last.click()
    pg.wait_for_function("() => (!document.querySelector('.pai-base') && UI.studioPiano) || /mi serve l’indice|Piano non creato/.test((document.querySelector('.foglio .pai-esito') || {}).textContent || '')", timeout=20000)
    return pg.evaluate("() => !document.querySelector('.pai-base') ? UI.studioPiano : null")

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    pg.evaluate("""() => { localStorage.setItem('imc-profilo-bio', JSON.stringify({ cronotipo: 'intermedio', oreSonnoMedie: '7-9', bloccoMin: 45 }));
      for (const [k, n] of [['NEU', 'Neurologia'], ['ECO', 'Economia'], ['BIO', 'Biologia'], ['STO', 'Storia'], ['PHY', 'Physics']]) Stato.salva({ id: 'mat-' + k, type: 'materia', updatedAt: 0, codice: k, nome: n, colore: '#4a7' }, true); }""")
    CASI = [('A', 'Neurologia', 'NEU', 'Midollo spinale', ['pdf-neu'], False, None), ('B', 'Economia', 'ECO', 'Demand and supply', ['drive-non-leggibile-eco'], True, 'lb-eco'), ('C', 'Biologia', 'BIO', 'La cellula', ['pdf-bio-1', 'pdf-bio-2'], False, 'lb-bio')]
    for sigla, nome, cod, arg, pdf, primo, scelto in CASI:
        lb = 'lb-' + cod.lower(); voci = VOCI(arg)
        pg.evaluate(LIBRO, [lb, 'Libro di ' + nome, cod, voci, pdf, primo])
        pid = crea(pg, nome, scelto); ok(pid, sigla + ': piano creato dai pulsanti')
        if not pid: continue
        ok(pg.evaluate("id => Studio.pkPiani().find(x => x.id === id).unita.every(u => u.fileId === 'indice')", pid), sigla + ': nato dall’indice del libro')
        ok(pg.evaluate(FONTI, pid) == [lb], sigla + ': tutte le unità aprono il libro', pg.evaluate(FONTI, pid))
        pg.evaluate(LIBRO, [lb + '-ed2', 'Libro di ' + nome + ', altra edizione', cod, voci, [pdf[0] + '-ed2'], False])
        ok(pg.evaluate(FONTI, pid) == [lb], sigla + ': aggiunta un’altra edizione con le stesse pagine, il libro resta', pg.evaluate(FONTI, pid))
        pg.evaluate(LIBRO, [lb, 'Libro di ' + nome, cod, [{**v, 'pagina': v['pagina'] + (1 if i == 2 else 0)} for i, v in enumerate(voci)], pdf, primo])
        pg.evaluate(LIBRO, [lb + '-disp', 'Dispensa di ' + nome, cod, [{'capitolo': '%d Scheda %d' % (i, i), 'pagina': i} for i in range(1, 90)], [pdf[0] + '-disp'], False])
        ok(pg.evaluate(FONTI, pid) == [lb], sigla + ': indice riestratto e una dispensa fitta, il libro resta', pg.evaluate(FONTI, pid))
        pg.evaluate(RICALCOLA, pid)
        ok(pg.evaluate("id => Studio.pkPiani().find(x => x.id === id).rev || 0", pid) > 0 and pg.evaluate(FONTI, pid) == [lb], sigla + ': dopo «Ricalcola» il libro resta', pg.evaluate(FONTI, pid))
        pg.evaluate("id => Stato.elimina(id)", lb)
        ok(pg.evaluate(FONTI, pid) == ['nessun libro'], sigla + ': libro eliminato, il piano non passa a un altro', pg.evaluate(FONTI, pid))
    # ---------- D. piani già creati, senza il libro scritto ----------
    m = pg.evaluate(MISURA, TITOLI); R = m['righe']; conta = lambda f: {e: sum(1 for r in R if r[3] == e and f(r)) for e in ('giusto', 'sbagliato', 'incerto')}
    print('  D  piani provati %d · it %s · en %s' % (len(R), conta(lambda r: r[0] == 'it'), conta(lambda r: r[0] == 'en')))
    for sc in dict.fromkeys(r[1] for r in R): print('     %-26s %s' % (sc, '; '.join('%s %s' % (md, conta(lambda r: r[1] == sc and r[2] == md)) for md in ('uguali', 'programma', 'riscritti'))))
    ok(len(R) == 108 and not conta(lambda r: True)['sbagliato'], 'D: nessun libro sbagliato fissato', [r for r in R if r[3] == 'sbagliato'][:5])
    chiari = [r for r in R if r[1] in ('solo', 'altro libro', 'edizione spostata', 'dispensa fitta', 'indice riestratto', 'tutto insieme')]
    ok(all(r[3] == 'giusto' for r in chiari if r[2] == 'uguali') and sum(r[3] == 'giusto' for r in chiari if r[2] == 'programma') >= 21, 'D: con i titoli dell’indice il libro giusto si fissa', [r for r in chiari if r[2] != 'riscritti' and r[3] != 'giusto'][:8])
    ok(all(r[3] == 'incerto' for r in R if r[1] in ('edizione uguale', 'libro sparito')), 'D: due edizioni uguali o libro sparito, non si scrive niente')
    ok(all(r[4] for r in R), 'D: dove è incerto resta la scelta di prima')
    ok(m['n2'] == 0 and m['intatti'], 'D: una volta sola, e il piano non cambia', [m['n2'], m['intatti']])
    # ---------- E. un piano vecchio fissato: quello che si aggiunge dopo non lo sposta ----------
    e = pg.evaluate("""async () => { const r = Stato.tutti('libropiano')[0], p = Studio.pkPiani().find(x => x.id === r.piano), l = JSON.parse(JSON.stringify(Stato.prendi(r.libro[0]))), f = () => [...new Set(p.unita.map(u => fonteUnita(p, u)?.l.id || 'nessun libro'))];
      const altro = (id, indice, pdf) => Stato.salva({ ...l, id, indice, pdf: [{ nome: pdf + '.pdf', id: pdf, versione: 'v1', pagine: 900 }] }, true), out = [l.id, f()];
      altro(l.id + '~1a2b3c4d', l.indice, 'pdf-nato-dopo'); out.push(f());   // id con l'impronta in coda, come i libri nuovi
      altro('dopo-dispensa', Array.from({ length: 400 }, (_, i) => ({ capitolo: 'Scheda ' + i, pagina: i + 1 })), 'pdf-dispensa'); out.push(f());
      const via = l.pdf; Stato.elimina(l.id); Stato.salva({ ...l, id: 'id-cambiato', pdf: via }, true); out.push(f());   // stesso PDF in un libro con un altro id
      out.push(Stato.esporta().some(x => x.id === r.id)); Stato.elimina('pk-' + p.id); fissaLibri(); out.push(!!Stato.prendi(r.id)); return out; }""")
    ok(e[1] == [e[0]] and e[2] == [e[0]] and e[3] == [e[0]], 'E: un’altra edizione (id con ~) e una dispensa non spostano il piano', e)
    ok(e[4] == ['id-cambiato'], 'E: se il libro cambia id si ritrova dal PDF', e)
    ok(e[5] is True and e[6] is False, 'E: la scelta va su Drive e nei backup, e se ne va con il piano', e)
    b.close()

srv.shutdown()
print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK')
raise SystemExit(1 if err else 0)
