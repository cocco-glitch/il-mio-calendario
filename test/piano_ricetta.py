"""17/12/2026 (scheda docs/scouting/2026-12-17-ordine-strumenti-nel-piano.md, blocchi A e B, decisioni 1–4 confermate dall'utente):
ogni voce del piano intelligente apre per primo lo strumento del suo livello; prova a freddo dell'unità prima di leggere.
Build vera dell'artefatto (dist-artefatto/), Chromium a 360 px, `sample` finto del visore: nessuna AI vera, nessuna spesa.
- A1 menu per livello (≤ 6 voci): L1 «Prova a freddo» in testa (e la lezione); L2 «Costruisci la mappa» poi «Flashcard»;
    L3 e L4 «Quiz» in testa con «applicazione»/«transfer» e il livello; ripasso «Flashcard» in testa. Stesso schema per un'unità
    di fisiologia in italiano e una di economia in inglese (libro in due parti).
- A2 mappa dell'unità: «Costruisci la mappa» apre l'editor con il titolo dell'unità; salvata, è legata all'unità
    (fonte.capitolo = 'u:' + uid, libro della Biblioteca); la voce L2 diventa «Mappa dell'unità» (niente doppioni) e, con più di
    due rettangoli, L3/L4 e ripassi offrono «Ricostruisci la mappa».
- B1 prova a freddo senza domande pronte: lo dice e propone «Prepara».
- B2 con il quiz dell'unità pronto: 5 domande sparse, in modo prova; record 'pretest' con la chiave della voce; nessuna statq
    né tentativo; poi la voce L1 non la propone più.
- Tutorial: «pianoazioni» dice della prova a freddo e della mappa; riga NOVITA del 17/12.
Uso: python3 test/piano_ricetta.py"""
import re, os, json, subprocess
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, aiuti_con_archivio, FERMO

QUI = os.path.dirname(os.path.abspath(__file__))
RAD = os.path.join(QUI, '..')
subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True)
srv, base = servi(os.path.join(RAD, 'dist-artefatto'))
URL = ruolo_url(base + 'index.html', 'owner')
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

SAMPLE = """window.claude = { use: async c => c !== 'sample' ? null : async (turni, o) => ({ text: 'ok', modelTierApplied: o.modelTier, modelApplied: null }) };"""
LIBRI = """async () => { await caricaFontiStudio();
  Stato.salva({ id: 'lib-guyton', type: 'libro', updatedAt: 0, nome: 'Guyton', materia: 'Fisiologia', fonte: 'auto', mappa: null,
    pdf: [{ nome: 'Manuale.pdf', id: 'pdfG', versione: 'a'.repeat(64), pagine: 3 }] }, true);
  Stato.salva({ id: 'lib-mankiw', type: 'libro', updatedAt: 0, nome: 'Principles of Economics', materia: 'Economics', fonte: 'auto', mappa: null,
    pdf: [{ nome: 'Econ-1.pdf', id: 'pdfE1', versione: 'b'.repeat(64), pagine: 100 }, { nome: 'Econ-2.pdf', id: 'pdfE2', versione: 'c'.repeat(64), pagine: 80, segmentoDa: 101 }] }, true); }"""
CREA = """async () => { await caricaChunk('motore-piano.js', () => typeof MotorePiano !== 'undefined'); await Studio.pronto();
  const oggi = new Date(); oggi.setHours(0, 0, 0, 0);
  const U = [{ uid: 'U1', titolo: 'Potenziale di membrana', prereq: [], densita: 3, minutiBase: 120, concettiChiave: [], fileId: 'pdfG', nomeFile: 'Manuale.pdf', pagine: [1, 3] },
    { uid: 'U2', titolo: 'Market equilibrium', prereq: [], densita: 3, minutiBase: 120, concettiChiave: [], fileId: 'pdfE2', nomeFile: 'Econ-2.pdf', pagine: [1, 2] },
    { uid: 'U3', titolo: 'Pompa sodio-potassio', prereq: [], densita: 3, minutiBase: 40, concettiChiave: [], fileId: 'pdfG', nomeFile: 'Manuale.pdf', pagine: [3, 3] },
    { uid: 'U4', titolo: 'Price elasticity', prereq: [], densita: 3, minutiBase: 40, concettiChiave: [], fileId: 'pdfE1', nomeFile: 'Econ-1.pdf', pagine: [5, 5] }];
  const v = { materiaCodice: 'C', archetipo: 'scienze_sperimentali', sorgentiDriveIds: [], dataTarget: ymd(piuGiorni(oggi, 21)), livelloPartenza: 'da_zero', livelloObiettivo: 4,
    finestreSettimanali: [0, 1, 2, 3, 4, 5, 6].map(g => ({ giornoSettimana: g, oraInizio: '08:00', oraFine: '21:00' })), maxOreGiorno: 6 };
  const x = await Pianificatore.creaPiano(v, PianiAI.dipendenze({ usaAI: false, unita: U, pid: 'ai-rc', titolo: 'Piano ricetta' }));
  x.piano.unita = U; x.piano.vincoliAI = v; PianiAI.salvaPiano(x.piano); return !!x.piano; }"""
P = "Studio.pkPiani().find(p => p.id === 'ai-rc')"
TROVA = "const p = " + P + "; for (const g of p.giorni) for (const v of g.voci) if (v.uid === u && (l ? v.livelloCognitivo === l && !v.isRipassoFSRS : v.isRipassoFSRS))"
MENU = "([u, l]) => { " + TROVA + " return MenuLungo.voce(v, p, g).map(x => [x.t, x.sotto || '']); return null; }"
VOCE = "([u, l]) => { " + TROVA + " return { k: v.k, t: v.t }; return null; }"

with sync_playwright() as pw:
    br = pw.chromium.launch()
    ctx = br.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    ctx.add_init_script(SAMPLE); ctx.add_init_script("try { localStorage.setItem('imc-mascotte', '0'); } catch (e) {}")
    pg = ctx.new_page(); errs = []
    # 17/12: orologio fisso al mattino. Dopo le ~20 il pianificatore (finestre 08–21) mette la prima voce a domani e C1 («voce L1 di oggi») non ha nulla da trovare
    pg.clock.install(time='2026-12-17T09:00:00+01:00')
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.wait_for_function("() => IN_ARTEFATTO && typeof Pianificatore !== 'undefined'")
    pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
    pg.evaluate(LIBRI)
    ok(pg.evaluate(CREA) is True, 'piano intelligente con 4 unità: fisiologia (IT) ed economia (EN, libro in due parti), due brevi')

    # ---------- A1. menu per livello ----------
    for u, nome in (('U1', 'IT fisiologia'), ('U2', 'EN economia')):
        m = {l: pg.evaluate(MENU, [u, l]) or [] for l in (1, 2, 3, 4, 0)}
        t = {l: [x[0] for x in m[l]] for l in m}
        ok(t[1][:1] == ['Prova a freddo'] and 'Lezione con Wind' in t[1], 'A1 %s L1: «Prova a freddo» in testa, poi la lezione (%s)' % (nome, t[1]))
        ok(t[2][:2] == ['Costruisci la mappa', 'Flashcard'], 'A1 %s L2: «Costruisci la mappa», poi «Flashcard» (%s)' % (nome, t[2]))
        ok(t[3][:1] == ['Quiz'] and m[3][0][1] == 'applicazione: domande di livello L3', 'A1 %s L3: «Quiz» in testa, «applicazione» (%s)' % (nome, m[3][:1]))
        ok(t[4][:1] == ['Quiz'] and m[4][0][1] == 'transfer: domande di livello L4', 'A1 %s L4: «Quiz» in testa, «transfer» (%s)' % (nome, m[4][:1]))
        # 24/12 (N32, scelta dell'utente): senza carte dell'argomento «Flashcard» non c'è; con una carta è la prima voce
        ok(t[0][:1] == ['Quiz'] and 'Flashcard' not in t[0], 'A1 %s ripasso senza carte: «Quiz» in testa, niente «Flashcard» (%s)' % (nome, t[0]))
        c0 = pg.evaluate("u => { const m = mazzoPiano('ai-rc', u); Stato.salva({ id: m, type: 'mazzo', updatedAt: 0, nome: u }); Stato.salva({ id: 'ca-rc-' + u, type: 'carta', updatedAt: 0, mazzo: m, f: 'f', r: 'r', tipo: 'base' }); }", u) or [x[0] for x in pg.evaluate(MENU, [u, 0])]
        ok(c0[:2] == ['Flashcard', 'Quiz'] and len(c0) <= 6, 'A1 %s ripasso con una carta: «Flashcard», poi «Quiz» (%s)' % (nome, c0)); pg.evaluate("u => { Stato.elimina('ca-rc-' + u); Stato.elimina(mazzoPiano('ai-rc', u)); }", u)
        ok(all(1 <= len(t[l]) <= 6 for l in t), 'A1 %s ogni menu ≤ 6 voci (%s)' % (nome, {l: len(t[l]) for l in t}))
        ok(not any('Ricostruisci la mappa' in t[l] for l in t), 'A1 %s senza mappa: nessun «Ricostruisci»' % nome)

    # ---------- A1b. 157: unità breve = una sessione L1–L4 (IT e EN) ----------
    for u, nome in (('U3', 'IT fisiologia'), ('U4', 'EN economia')):
        vv = pg.evaluate("([u]) => " + P + ".giorni.flatMap(g => g.voci).filter(v => v.uid === u && !v.isRipassoFSRS).map(v => [v.livelloCognitivo, v.livelloFino || v.livelloCognitivo])", [u])
        ok(vv == [[1, 4]], 'A1b %s unità breve: una sola sessione L1–L4 (%s)' % (nome, vv))
        mb = pg.evaluate(MENU, [u, 1]) or []; tb = [x[0] for x in mb]
        ok(tb[:1] == ['Prova a freddo'] and 'Costruisci la mappa' in tb, 'A1b %s L1–L4: prova a freddo in testa e la mappa da costruire (%s)' % (nome, tb))
        q = [x[1] for x in mb if x[0] == 'Quiz']
        ok(q == ['domande dei livelli L1–L4'], 'A1b %s L1–L4: «Quiz» di tutti i livelli della sessione (%s)' % (nome, q))
        ok(1 <= len(tb) <= 6, 'A1b %s L1–L4: menu ≤ 6 voci (%d)' % (nome, len(tb)))

    # ---------- A2. mappa dell'unità ----------
    pg.evaluate("() => { vaiStudio('piano', { piano: 'ai-rc' }); }")
    v2 = pg.evaluate(VOCE, ['U1', 2])
    tb = pg.locator('button.tendina-btn[aria-label="Azioni: %s"]' % v2['t']).first
    tb.wait_for(timeout=15000); tb.scroll_into_view_if_needed(); tb.click()
    voce = pg.locator('.tendina-menu button', has_text='Costruisci la mappa')
    ok(voce.count() == 1, 'A2 nel Piano, ⋯ della voce L2: c\'è «Costruisci la mappa»')
    ok(pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth"), 'A2 360 px: niente scorrimento orizzontale con il menu aperto')
    if os.environ.get('FOTO'): pg.wait_for_function(FERMO); pg.screenshot(path=os.environ['FOTO'])
    voce.click()
    pg.wait_for_function("() => typeof MappeEditor !== 'undefined' && !!document.querySelector('dialog[open] .mp-nodo')", timeout=15000)
    tit = pg.evaluate("() => document.querySelector('dialog[open] .mp-nodo')?.textContent || ''")
    ok('Potenziale di membrana' in tit, 'A2 l\'editor si apre con il titolo dell\'unità al centro (%r)' % tit[:60])
    # lo studente aggiunge 3 concetti nell'editor (come in test/mappe_editor.py): la mappa si salva da sola, legata all'unità
    for c in ('Pompa Na/K', 'Canali del sodio', 'Potenziale di riposo'):
        pg.locator('dialog[open] .mp-nodo', has_text='Potenziale di membrana').first.click()
        pg.locator('dialog[open] .mp-nodo.scelto .mp-piu').click(); pg.keyboard.type(c); pg.keyboard.press('Enter')
    pg.wait_for_function("() => Stato.tutti('mappa').some(m => !m.deleted && m.nodi.length >= 4)", timeout=5000)
    pg.evaluate("() => document.querySelectorAll('dialog[open]').forEach(d => d.close())")
    mp = pg.evaluate("() => Stato.tutti('mappa').filter(m => !m.deleted && m.fonte && m.fonte.capitolo === 'u:U1').map(m => [m.titolo, m.fonte.libro, m.nodi.length])")
    ok(len(mp) == 1 and mp[0][1] == 'lib-guyton' and mp[0][2] >= 4, 'A2 una mappa legata all\'unità U1 e al Guyton (%s)' % mp)
    t2 = [x[0] for x in pg.evaluate(MENU, ['U1', 2])]
    ok(t2[:1] == ['Mappa dell’unità'], 'A2 voce L2 con la mappa: «Mappa dell\'unità», niente seconda mappa (%s)' % t2)
    for l, nome in ((3, 'L3'), (4, 'L4'), (0, 'ripasso')):
        ok('Ricostruisci la mappa' in [x[0] for x in pg.evaluate(MENU, ['U1', l])], 'A2 %s di U1: «Ricostruisci la mappa»' % nome)
    ok('Ricostruisci la mappa' not in [x[0] for x in pg.evaluate(MENU, ['U2', 3])], 'A2 L3 di U2 (senza mappa): niente «Ricostruisci»')
    pg.evaluate("() => document.querySelectorAll('dialog[open]').forEach(d => d.close())")

    # ---------- B1. prova a freddo senza domande ----------
    v1 = pg.evaluate(VOCE, ['U1', 1])
    pg.evaluate("([k]) => { const p = " + P + ", v = p.giorni.flatMap(g => g.voci).find(x => x.k === k); void freddoPiano(p, v); }", [v1['k']])
    pg.wait_for_selector('.avviso', timeout=5000)
    av = pg.locator('.avviso').last.inner_text()
    ok('domande' in av and pg.locator('.avviso button', has_text='Prepara').count() >= 1, 'B1 senza domande pronte: lo dice e propone «Prepara» (%r)' % av[:90])
    pg.evaluate("() => document.querySelectorAll('.avviso').forEach(x => x.remove())")

    # ---------- B2. prova a freddo con il quiz dell'unità ----------
    pg.evaluate("""([k]) => Stato.salva({ id: 'qc-rc', type: 'qcreato', updatedAt: 0, titolo: 'Potenziale di membrana', materia: 'Fisiologia', creato: Date.now(),
      pianoId: 'ai-rc', voceId: k.replace(/~L1.*$/, '~L3'), domande: Array.from({ length: 10 }, (_, i) => ({ id: 'rc-' + i, sk: 'qc-rc', t: 'fill', lv: 'Completamento',
      q: 'Quanto vale ' + i + ' + 1?', a: [String(i + 1)], show: String(i + 1), e: 'Somma.' })) }, true)""", [v1['k']])
    pg.evaluate("([k]) => { const p = " + P + ", v = p.giorni.flatMap(g => g.voci).find(x => x.k === k); void freddoPiano(p, v); }", [v1['k']])
    pg.get_by_role('button', name='Inizia', exact=True).click()
    pg.wait_for_selector('dialog.visore[open] .qz-domanda', timeout=8000)
    ok('Prova a freddo' in pg.locator('dialog.visore[open] .qz-occhiello').inner_text(), 'B2 occhiello «Prova a freddo · non conta»')
    viste = []
    for i in range(5):
        q = pg.locator('dialog.visore[open] .qz-domanda').inner_text(); viste.append(q)
        pg.fill('#qz-ans', '1' if i < 2 else '0'); pg.locator('.qz-fill button[type=submit]').click()
        pg.click('[data-az="avanti"]')
    pg.wait_for_selector('.qz-punti', timeout=5000)
    pg.wait_for_function("k => !!Freddo.rec(k)", arg=v1['k'], timeout=5000)
    r = pg.evaluate("k => Freddo.rec(k)", v1['k'])
    ok(r and r.get('totale') == 5 and r.get('schedaId') == 'qc-rc', 'B2 pretest salvato con la chiave della voce L1, 5 domande (%s)' % r)
    ok(len(set(viste)) == 5 and any('0 + 1' in x for x in viste) and any('8 + 1' in x for x in viste), 'B2 5 domande diverse, sparse in tutto il quiz (%s)' % [x[:20] for x in viste])
    ok(pg.evaluate("() => Stato.tutti('statq').filter(s => /qc-rc/.test(s.id)).length") == 0, 'B2 nessuna statq: non conta')
    ok(pg.evaluate("() => Stato.tutti('quizsessione').filter(q => q.scheda && q.scheda.id === 'qc-rc').length") == 0, 'B2 nessun tentativo salvato')
    pg.evaluate("() => document.querySelectorAll('dialog[open]').forEach(d => d.close())")
    ok('Prova a freddo' not in [x[0] for x in pg.evaluate(MENU, ['U1', 1])], 'B2 fatta la prova, la voce L1 non la propone più')

    # ---------- C1. allineamento 1: «Adesso» propone la prova a freddo dell'unità ----------
    pre = pg.evaluate("k => Freddo.rec(k)", v1['k'])
    pg.evaluate("k => Stato.elimina('pre-' + k)", v1['k'])
    c = pg.evaluate("""async k => { await caricaMotoreStudio(); const x = StudiaOra.istantanea(new Date()).find(c => c.id === 'freddo:' + k); return x && [x.voce.tipo, x.voce.titolo, x.motivo]; }""", v1['k'])
    ok(c and c[0] == 'freddo' and 'Potenziale di membrana' in c[1] and 'prima di leggere' in c[2], 'C1 «Adesso»: prova a freddo della voce L1 di oggi, con domande pronte (%s)' % c)
    pg.evaluate("""async k => { const x = StudiaOra.istantanea(new Date()).find(c => c.id === 'freddo:' + k); eseguiVoce(x.voce); }""", v1['k'])
    pg.get_by_role('button', name='Inizia', exact=True).wait_for(timeout=5000)
    ok(pg.locator('dialog[open]', has_text='domande prima di leggere').count() >= 1, 'C1 dalla voce di «Adesso» si apre la prova a freddo dell\'unità')
    pg.keyboard.press('Escape'); pg.wait_for_function("() => !document.querySelector('dialog[open]')", timeout=5000)
    nou = pg.evaluate("""() => StudiaOra.istantanea(new Date()).some(c => c.id.startsWith('freddo:') && c.id.includes('~U2~'))""")
    ok(nou is False, 'C1 U2 senza domande pronte: «Adesso» non propone la prova')
    pg.evaluate("r => Stato.salva(r, true)", pre)

    # ---------- C2. allineamento 2: il quiz dell'unità si confronta con la prova a freddo ----------
    pg.evaluate("() => { document.querySelectorAll('dialog[open]').forEach(d => d.close()); document.querySelectorAll('.avviso').forEach(x => x.remove()); CreaQuiz.tentativo(Stato.prendi('qc-rc'), Stato.prendi('qc-rc').domande.slice(0, 5), 'esame'); }")
    pg.wait_for_selector('dialog.visore[open] .qz-domanda', timeout=8000)
    for i in range(5):
        q = pg.locator('dialog.visore[open] .qz-domanda').inner_text(); n = int(q.split('vale ')[1].split(' ')[0])
        pg.fill('#qz-ans', str(n + 1)); pg.locator('.qz-fill button[type=submit]').click(); pg.click('[data-az="avanti"]')
    pg.wait_for_function("() => [...document.querySelectorAll('.avviso')].some(a => /Salvato/.test(a.textContent))", timeout=8000)
    av = pg.evaluate("() => [...document.querySelectorAll('.avviso')].map(a => a.textContent).find(t => /Salvato/.test(t))")
    ok('a freddo era 20% (+80)' in av, 'C2 fine del quiz dell\'unità: «a freddo era 20%% (+80)» (%r)' % av[:120])
    pg.evaluate("() => document.querySelectorAll('dialog[open]').forEach(d => d.close())")

    # ---------- tutorial e novità ----------
    tut = pg.evaluate("""async () => { await caricaChunk('aiuti.js', () => typeof Aiuti !== 'undefined'); return [(Aiuti.ELENCO.find(x => x.id === 'pianoazioni') || {}).testo || '', Aiuti.NOVITA.find(r => r[0] === '2026-12-17' && r[2].includes('pianoazioni')) || []]; }""")
    ok('prova a freddo' in tut[0] and 'mappa' in tut[0], 'tutorial «pianoazioni» dice della prova a freddo e della mappa (%r)' % tut[0][:120])
    # 19/12: le righe oltre le 12 più nuove stanno in test/novita_archivio.json: si cerca in NOVITA e nell'archivio
    ok(len(tut[1]) == 3 or re.search(r"\['2026-12-17', '(?:[^'\\]|\\.)*', \[[^\]]*'pianoazioni'", aiuti_con_archivio()) is not None,
       'NOVITA del 17/12 sulla voce pianoazioni (in app o nell\'archivio)')
    ok(not errs, 'nessun errore di pagina (%s)' % errs[:3])
    br.close()
srv.shutdown()
print('TUTTO OK piano ricetta' if not err else 'ERRORI: %d' % len(err))
raise SystemExit(1 if err else 0)
