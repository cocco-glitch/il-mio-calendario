"""16/12/2026 (R4, scheda docs/scouting/2026-12-16-lezione-nel-piano.md; decisioni D1–D4 = (a), assetto overnight):
la lezione con Wind entra nel piano intelligente. Build vera dell'artefatto (dist-artefatto/, rifatta qui), Chromium a 360 px,
`sample` finto del visore: nessuna AI vera, nessuna spesa.
- B1 ingresso: nel menu della voce L1 (Comprensione) di un'unità con pagine c'è «Lezione con Wind», «dopo aver letto pp. A–B»;
    non sulle voci L2–L4 né sui ripassi; menu ≤ 6 voci. La lezione si apre sul libro della Biblioteca che contiene il PDF dell'unità,
    con le pagine del PDF portate ai numeri del libro (segmentoDa: libro diviso in parti). Il record porta la voce del piano (`piano`),
    non una scheda (D3a: gli esiti restano nella lezione, la padronanza la fanno i quiz dal libro).
- B2 fine: chiusa la lezione aperta dal piano compare lo stesso «Fine sessione» del timer con i minuti attivi del registro d'uso
    (correggibili); «✓ Finita» segna la voce; minuti corretti → una sessione con quei minuti (vale come il timer).
- B3 minuti nel ritmo (intervento A di R6a): AdattaPiano.minuti() somma ai minuti del timer quelli della lezione legata alla voce;
    nello stesso giorno, se la voce ha già una sessione del timer, vale il timer (niente doppio conteggio).
- B4 guardia «quiz solo dal libro»: il quiz della voce prende le pagine del PDF dell'unità; i moduli che scrivono o scelgono
    le domande non leggono mai i record `lezione`.
- Tutorial: la voce «pianoazioni» di ELENCO dice della lezione.
Due materie e due lingue: fisiologia in italiano (Guyton), economia in inglese (libro diviso, parte 2 da p. 101).
Servizi simulati al confine: Drive (cerca, scaricaTesto, api), PdfCache.prendi (il PDF non arriva), sample del visore.
Uso: python3 test/lezione_piano.py"""
import os, re, json, subprocess, hashlib
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, FERMO, attesa

QUI = os.path.dirname(os.path.abspath(__file__))
RAD = os.path.join(QUI, '..')
subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True)
srv, base = servi(os.path.join(RAD, 'dist-artefatto'))
URL = ruolo_url(base + 'index.html', 'owner')
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

PAGINE = ['Il potenziale di riposo della membrana è di circa -70 mV nei neuroni a riposo.',
          'La pompa sodio-potassio scambia 3 Na+ con 2 K+ consumando una molecola di ATP.',
          'I canali voltaggio-dipendenti del sodio si aprono durante la depolarizzazione.']
MOD = '2026-12-01T10:00:00.000Z'
NOME = 'testo-pdfG-' + hashlib.sha256(MOD.encode()).hexdigest()[:8] + '.json'
TESTO = json.dumps({'formato': 'imc-testo-1', 'id': 'pdfG', 'modificato': MOD, 'parte': 0, 'parti': 1, 'da': 0, 'pagine': PAGINE})
SAMPLE = """window.__chiamate = []; window.claude = { use: async c => c !== 'sample' ? null : async (turni, o) => {
  const p = turni.map(t => t.content).join('\\n'); window.__chiamate.push(p);
  let t;
  if (p.includes('domande di verifica')) t = JSON.stringify({ domande: [], perche: { q: 'Perché?', attesa: 'Perché sì [p. 1].' } });
  else if (p.includes('Dividi queste pagine')) t = JSON.stringify({ concetti: [{ titolo: 'Potenziale di riposo', pagine: ['1'] }, { titolo: 'Pompa e canali', pagine: ['2', '3'] }] });
  else t = 'Spiegazione della pagina [p. 1].';
  return { text: t, modelTierApplied: o.modelTier, modelApplied: null }; } };"""
FINTI = """async ([nome, testo, mod]) => {
  await caricaFontiStudio(); await caricaFontiDrive();
  window.__f = { files: [{ id: 'pdfG', name: 'Manuale.pdf', modifiedTime: mod }, { id: 't1', name: nome, testo }] };
  Drive.cerca = async t => __f.files.filter(f => f.name.startsWith(t));
  Drive.scaricaTesto = async id => __f.files.find(f => f.id === id).testo;
  Drive.api = async (p, o) => { const t = /name contains '([^']*)'/.exec(o.query.q)[1]; return { files: __f.files.filter(f => f.name.includes(t)) }; };
  PdfCache.prendi = async () => { throw new Error('Drive non ha restituito il contenuto del file'); };
  Stato.salva({ id: 'lib-guyton', type: 'libro', updatedAt: 0, nome: 'Guyton', materia: 'C', fonte: 'auto', mappa: null,
    pdf: [{ nome: 'Manuale.pdf', id: 'pdfG', versione: 'a'.repeat(64), pagine: 3, driveModificato: mod }] }, true);
  Stato.salva({ id: 'lib-mankiw', type: 'libro', updatedAt: 0, nome: 'Principles of Economics', materia: 'Economics', fonte: 'auto', mappa: null,
    pdf: [{ nome: 'Econ-1.pdf', id: 'pdfE1', versione: 'b'.repeat(64), pagine: 100 }, { nome: 'Econ-2.pdf', id: 'pdfE2', versione: 'c'.repeat(64), pagine: 80, segmentoDa: 101 }] }, true);
}"""
CREA = """async () => { await caricaChunk('motore-piano.js', () => typeof MotorePiano !== 'undefined'); await Studio.pronto();
  const oggi = new Date(); oggi.setHours(0, 0, 0, 0);
  const U = [{ uid: 'U1', titolo: 'Potenziale di membrana', prereq: [], densita: 3, minutiBase: 90, concettiChiave: [], fileId: 'pdfG', nomeFile: 'Manuale.pdf', pagine: [1, 3] },
    { uid: 'U2', titolo: 'Market equilibrium', prereq: [], densita: 3, minutiBase: 90, concettiChiave: [], fileId: 'pdfE2', nomeFile: 'Econ-2.pdf', pagine: [1, 2] },
    { uid: 'U3', titolo: 'Senza pagine', prereq: [], densita: 3, minutiBase: 60, concettiChiave: [] }];
  const v = { materiaCodice: 'C', archetipo: 'scienze_sperimentali', sorgentiDriveIds: [], dataTarget: ymd(piuGiorni(oggi, 21)), livelloPartenza: 'da_zero', livelloObiettivo: 4,
    finestreSettimanali: [0, 1, 2, 3, 4, 5, 6].map(g => ({ giornoSettimana: g, oraInizio: '08:00', oraFine: '21:00' })), maxOreGiorno: 6 };
  const x = await Pianificatore.creaPiano(v, PianiAI.dipendenze({ usaAI: false, unita: U, pid: 'ai-lz', titolo: 'Piano lezione' }));
  x.piano.unita = U; x.piano.vincoliAI = v; PianiAI.salvaPiano(x.piano); return !!x.piano; }"""
P = "Studio.pkPiani().find(p => p.id === 'ai-lz')"
# prima voce di un'unità a un livello (giorno compreso), per tutti i controlli
VOCE = "([u, l]) => { const p = " + P + "; for (const g of p.giorni) for (const v of g.voci) if (v.uid === u && (l ? v.livelloCognitivo === l && !v.isRipassoFSRS : v.isRipassoFSRS)) return { k: v.k, t: v.t, data: g.data }; return null; }"
MENU = "([u, l]) => { const p = " + P + "; for (const g of p.giorni) for (const v of g.voci) if (v.uid === u && (l ? v.livelloCognitivo === l && !v.isRipassoFSRS : v.isRipassoFSRS)) return MenuLungo.voce(v, p, g).map(x => [x.t, x.sotto || '']); return null; }"

with sync_playwright() as pw:
    br = pw.chromium.launch()
    ctx = br.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    ctx.add_init_script(SAMPLE); ctx.add_init_script("try { localStorage.setItem('imc-mascotte', '0'); } catch (e) {}")
    pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.wait_for_function("() => IN_ARTEFATTO && typeof Pianificatore !== 'undefined'")
    pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
    pg.evaluate(FINTI, [NOME, TESTO, MOD])
    ok(pg.evaluate(CREA) is True, 'piano intelligente creato con 3 unità (2 con pagine, 1 senza)')
    v1, v1b, r1, v2, v3 = (pg.evaluate(VOCE, x) for x in (['U1', 1], ['U1', 2], ['U1', 0], ['U2', 1], ['U3', 1]))
    ok(all([v1, v1b, v2, v3]), 'voci L1 e L2 di U1, L1 di U2 e di U3 trovate (%s)' % [bool(x) for x in (v1, v1b, v2, v3)])

    # ---------- B1. ingresso ----------
    m1 = pg.evaluate(MENU, ['U1', 1]) or []
    lz1 = [x for x in m1 if x[0] == 'Lezione con Wind']
    ok(len(lz1) == 1 and lz1[0][1] == 'dopo aver letto pp. 1–3', 'B1 voce L1 con pagine: «Lezione con Wind», «dopo aver letto pp. 1–3» (%s)' % m1)
    ok(1 <= len(m1) <= 6, 'B1 menu della voce ≤ 6 voci (%d)' % len(m1))
    for nome, arg in (('L2 di U1', ['U1', 2]), ('ripasso di U1', ['U1', 0]), ('L1 senza pagine (U3)', ['U3', 1])):
        mm = pg.evaluate(MENU, arg)
        ok(mm is None or not any(x[0] == 'Lezione con Wind' for x in mm), 'B1 nessuna lezione nel menu della voce %s' % nome)
    # libro diviso in parti (inglese): pagine del PDF → numeri del libro, voce del piano nel record
    got = pg.evaluate("""async k => { await caricaChunk('lezione.js', () => typeof Lezione !== 'undefined'); const p = """ + P + """, v = p.giorni.flatMap(g => g.voci).find(x => x.k === k);
      await Lezione.dalPiano(p, v); const l = Lezione.tutte().find(x => x.fileId === 'lib-mankiw'); document.querySelectorAll('dialog[open]').forEach(d => d.close());
      return l && [l.fileId, l.pagine, l.piano, l.voce || null, l.titolo]; }""", v2['k'])
    ok(got and got[0] == 'lib-mankiw' and got[1] == [101, 102] and got[2] == v2['k'] and got[3] is None,
       'B1 inglese, libro in due parti: si apre su «Principles of Economics» pp. 101–102, legata alla voce del piano e non a una scheda (%s)' % got)
    ok(got and got[4] == 'Market equilibrium', 'B1 titolo della lezione = titolo dell\'unità, senza «· L1 Comprensione» (%s)' % (got[4] if got else None))
    nolib = pg.evaluate("""async () => { const p = """ + P + """, v = JSON.parse(JSON.stringify(p.giorni.flatMap(g => g.voci).find(x => x.uid === 'U1' && x.livelloCognitivo === 1)));
      v.sorgenteRef.fileId = 'manca'; v.sorgenteRef.nomeFile = 'Atlante di istologia.pdf'; await Lezione.dalPiano(p, v); return document.querySelector('.avviso')?.textContent || ''; }""")
    ok('Biblioteca' in nolib, 'B1 PDF dell\'unità non nella Biblioteca: lo dice a parole (%r)' % nolib[:90])
    # 17/12 (segnalazione dell'utente): il piano fatto in Claude o da Drive conosce un altro id dello stesso PDF. Italiano: id del dispositivo
    # sconosciuto, solo il nome del file; inglese: id della copia su Drive (campo `drive` del PDF della Biblioteca). La lezione si apre.
    ALTRO_ID = """async ([u, rif, drv]) => { document.querySelectorAll('.avviso').forEach(x => x.remove()); document.querySelectorAll('dialog[open]').forEach(d => d.close());
      if (drv) { const l = Stato.prendi('lib-mankiw'); await Stato.salva({ ...l, pdf: l.pdf.map(f => f.id === 'pdfE2' ? { ...f, drive: drv } : f) }, true); }
      const p = """ + P + """, v = JSON.parse(JSON.stringify(p.giorni.flatMap(g => g.voci).find(x => x.uid === u && x.livelloCognitivo === 1)));
      v.sorgenteRef.fileId = rif[0]; v.sorgenteRef.nomeFile = rif[1]; await Lezione.dalPiano(p, v);
      const a = [...document.querySelectorAll('.avviso')].map(x => x.textContent).join(' | '), d = !!document.querySelector('dialog.visore[open]');
      document.querySelectorAll('dialog[open]').forEach(d => d.close()); return [a, d]; }"""
    # 25/12 (D): lo stesso nome di file in un libro di un'altra materia non è il PDF del piano
    r = pg.evaluate("async () => { const l = Stato.prendi('lib-guyton'); await Stato.salva({ ...l, materia: 'Fisiologia' }, true); }") or pg.evaluate(ALTRO_ID, ['U1', ['locale-9f3a', 'Manuale.pdf'], ''])
    ok('non è nella Biblioteca' in r[0] and not r[1], 'B1 PDF con lo stesso nome ma di un’altra materia: non si apre, e si dice (%s)' % r); pg.evaluate("async () => { const l = Stato.prendi('lib-guyton'); await Stato.salva({ ...l, materia: 'C' }, true); }")
    for nome_c, arg in (('italiano, solo il nome del file', ['U1', ['locale-9f3a', 'Manuale.pdf'], '']),
                        ('inglese, id della copia su Drive', ['U2', ['drvE2', 'Econ-2.pdf'], 'drvE2'])):
        r = pg.evaluate(ALTRO_ID, arg)
        ok('non è nella Biblioteca' not in r[0] and r[1], 'B1 PDF del piano con un altro id (%s): la lezione si apre (%s)' % (nome_c, r))

    # 17/12 (153): le lezioni di B1, chiuse subito, finiscono in sottofondo (con le figure da ritagliare la risposta arriva più tardi)
    # e ogni loro salvataggio ridisegna il piano: si aspetta che smettano (1,2 s senza salvataggi di lezioni) prima di toccare il ⋯
    pg.evaluate('''() => { window.__lzUltimo = performance.now(); const o = Stato.salva;
      Stato.salva = function (r, ...x) { if (r && r.type === 'lezione') window.__lzUltimo = performance.now(); return o.call(this, r, ...x); }; }''')
    pg.wait_for_function("() => performance.now() - window.__lzUltimo > 1200", timeout=15000)
    # in app, 360 px: ⋯ della riga → «Lezione con Wind» → la lezione si apre sulle pagine dell'unità
    pg.evaluate("() => { document.querySelectorAll('.avviso').forEach(x => x.remove()); vaiStudio('piano', { piano: 'ai-lz' }); }")
    t = pg.locator('button.tendina-btn[aria-label="Azioni: %s"]' % v1['t']).first
    t.wait_for(timeout=15000)
    t.scroll_into_view_if_needed(); t.click()
    voce = pg.locator('.tendina-menu button', has_text='Lezione con Wind')
    ok(voce.count() == 1, 'B1 nel Piano, ⋯ della voce L1: c\'è «Lezione con Wind»')
    ok(pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth"), 'B1 360 px: niente scorrimento orizzontale con il menu aperto')
    if os.environ.get('FOTO'): pg.wait_for_function(FERMO); pg.screenshot(path=os.environ['FOTO'])
    voce.click()
    pg.wait_for_selector('dialog.visore[open] .lz-testo', timeout=15000)
    lz = pg.evaluate("() => Lezione.tutte().find(x => x.fileId === 'lib-guyton')")
    ok(lz and lz['pagine'] == [1, 2, 3] and lz.get('piano') == v1['k'] and not lz.get('voce') and lz['titolo'] == 'Potenziale di membrana',
       'B1 lezione sul Guyton pp. 1–3, legata alla voce L1 del piano, senza scheda (%s)' % ({k: lz.get(k) for k in ('pagine', 'piano', 'voce', 'titolo')} if lz else None))
    ok(pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth"), 'B1 360 px: niente scorrimento orizzontale nella lezione')

    # ---------- B2. fine della lezione aperta dal piano ----------
    # 25 minuti attivi già nel registro d'uso di oggi per queste pagine (Uso.a in apertura ha aggiunto la riga)
    pg.evaluate("""async () => { await caricaChunk('uso.js', () => typeof Uso !== 'undefined'); await Uso.salva();
      const r = Stato.tutti('uso').find(x => x.g === ymd(new Date())); const y = r.l.find(z => z[0] === 'lz' && z[1].startsWith('lib-guyton:lz-')); y[3] += 1500; await Stato.salva(r, true); }""")
    pg.keyboard.press('Escape')
    pg.wait_for_function("() => [...document.querySelectorAll('.foglio-titolo, .foglio h2, .foglio')].some(x => /Fine sessione/.test(x.textContent))", timeout=8000)
    campo = pg.get_by_label('Minuti studiati', exact=True)
    mv = int(campo.input_value() or 0)
    ok(25 <= mv <= 26, 'B2 chiusa la lezione: «Fine sessione» con i minuti del registro d\'uso (%d, attesi 25)' % mv)
    ok(pg.locator('.foglio', has_text='Potenziale di membrana').count() >= 1, 'B2 il foglio nomina la voce')
    # 18/12 allineamento 2 (richiamo a fine lezione): chiusa una lezione L1 lunga, l'avviso porta al richiamo; mai su voci brevi o a più livelli
    rl = pg.evaluate("k => { for (const p of Studio.pianiAttivi()) for (const g of p.giorni) for (const v of g.voci) if (v.k === k) return richiamoLezione(v); return null; }", v1['k'])
    av = pg.locator('#avvisi .avviso:has-text("minuti di richiamo a libro chiuso")')
    if rl: pg.wait_for_selector('#avvisi .avviso:has-text("minuti di richiamo a libro chiuso")', timeout=5000)
    ok((av.count() == 1 and av.locator('button', has_text='Richiamo').count() == 1) if rl else av.count() == 0,
       'B2 chiusa la lezione: avviso «… minuti di richiamo a libro chiuso?» con «Richiamo» solo se la voce lo prevede (%s, avvisi %d)' % (rl, av.count()))
    ok(pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth"), 'B2 360 px: niente scorrimento orizzontale nel foglio')
    if os.environ.get('FOTO2'): pg.wait_for_function(FERMO); pg.screenshot(path=os.environ['FOTO2'])
    campo.fill('30')
    pg.get_by_role('button', name='✓ Finita').click()
    pg.wait_for_function("k => Stato.tutti('sessione').some(s => !s.deleted && s.k === k)", arg=v1['k'], timeout=8000)
    fatto = pg.evaluate("k => Studio.stepFatto(k, " + P + ")", v1['k'])
    ok(fatto is True, 'B2 «✓ Finita» segna la voce L1 come fatta')
    ses = pg.evaluate("k => Stato.tutti('sessione').filter(s => !s.deleted && s.k === k).map(s => s.minuti)", v1['k'])
    ok(ses == [30], 'B2 minuti corretti a mano → una sessione da 30 min sulla voce (%s)' % ses)
    pg.evaluate("() => document.querySelectorAll('dialog[open]').forEach(d => d.close())")

    # B2-bis (23/12, D): con errori da riprendere, un foglio alla volta: prima «Ripresi dai tuoi errori», poi «Fine sessione»
    pg.evaluate("""k => { const z = Lezione.tutte().find(x => x.piano === k);
      Stato.salva({ id: 'd-pot', type: 'domanda', updatedAt: 0, schedaId: 'x', titolo: 'Ioni', q: 'Quale ione entra per primo?', giusta: 'Sodio', spieg: '', volte: 1, giuste: 0, ultima: '2026-01-01', esito: 'sbagliata' }, true);
      Stato.salva({ id: 'rip-' + z.id, type: 'ripresi', updatedAt: 0, imp: impronta(z.titolo + '|' + z.schermate.map(s => s.concetto).join('|')), v: { 'd-pot': 'potenziale di membrana' } }, true);
      const p = Studio.pianiAttivi().find(p => p.giorni.some(g => g.voci.some(v => v.k === k))); void Lezione.dalPiano(p, p.giorni.flatMap(g => g.voci).find(v => v.k === k)); }""", v1['k'])
    pg.locator('dialog.visore[open] .lz-nav').wait_for()
    for _ in range(20):
        t = pg.locator('.lz-nav .btn').last.inner_text(); pg.locator('.lz-nav .btn').last.click()
        if 'Fine' in t: break
    pg.locator('.ripresi').wait_for(); pg.wait_for_function("t => performance.now() > t + 1500", arg=pg.evaluate('performance.now()'))
    ok(pg.locator('dialog[open] .foglio-titolo').all_inner_texts() == ['Ripresi dai tuoi errori'], 'B2-bis a lezione finita un foglio solo: %s' % pg.locator('dialog[open] .foglio-titolo').all_inner_texts())
    pg.keyboard.press('Escape'); ok(attesa(lambda: pg.wait_for_function("() => [...document.querySelectorAll('dialog[open] .foglio-titolo')].map(x => x.textContent).join() === 'Fine sessione'", timeout=8000)), 'B2-bis chiuso quello, arriva «Fine sessione» (%s)' % pg.locator('dialog[open] .foglio-titolo').all_inner_texts())
    pg.evaluate("() => { document.querySelectorAll('dialog[open]').forEach(d => d.close()); Stato.elimina('d-pot'); }")

    # ---------- B3. minuti della lezione nel ritmo ----------
    mins = pg.evaluate("""async ([k1, k2, d2]) => { await PianiAI.adatta(() => undefined); await caricaChunk('piano-adatta.js', () => typeof AdattaPiano !== 'undefined');
      const n = Lezione.nuova({ fileId: 'lib-mankiw', pagine: [101, 102], titolo: 'Market equilibrium', materia: 'Economics' }); n.piano = k2; await Lezione.salva(n);
      await Stato.salva({ id: 'uso-' + d2 + '-altro', type: 'uso', updatedAt: 0, g: d2, dev: 'altro', soglia: 180, l: [['lz', 'lib-mankiw:101-102', 600, 600, 1], ['let', 'pdfE2', 600, 900, 1]] }, true);
      const m = await AdattaPiano.minuti(); return [m.get(k1) || 0, m.get(k2) || 0]; }""", [v1['k'], v2['k'], v2['data']])
    ok(mins[0] == 30, 'B3 stessa voce e stesso giorno: vale il timer (30), non timer + lezione (%s)' % mins[0])
    ok(mins[1] == 10, 'B3 voce L1 di U2: 10 min di lezione nel giorno della voce; il lettore non conta (%s)' % mins[1])

    # ---------- R4-1 (16/12, scelta dell'utente): lezione aperta dal lettore, senza voce ----------
    r41 = pg.evaluate("""async () => { const p = """ + P + """, oggiK = ymd(new Date());
      const l1 = p.giorni.flatMap(g => g.voci.filter(v => v.uid === 'U1' && v.livelloCognitivo === 1 && !v.isRipassoFSRS).map(v => [g.data, v.k]));
      const dX = p.giorni.map(g => g.data).filter(d => d > oggiK).pop(), att = (l1.find(x => x[0] === dX) || l1[0])[1];
      const m0 = await AdattaPiano.minuti(), tot = m => [...m.values()].reduce((a, b) => a + b, 0);
      // Guyton pp. 2–3 (dentro l'unità U1, pp. 1–3); Mankiw pp. 1–2 (prima parte del libro: nessuna unità del piano)
      for (const [f, pp] of [['lib-guyton', [2, 3]], ['lib-mankiw', [1, 2]]]) await Lezione.salva(Lezione.nuova({ fileId: f, pagine: pp, titolo: 'dal lettore', materia: 'x' }));
      await Stato.salva({ id: 'uso-' + dX + '-lettore', type: 'uso', updatedAt: 0, g: dX, dev: 'lettore', soglia: 180, l: [['lz', 'lib-guyton:2-3', 420, 420, 1], ['lz', 'lib-mankiw:1-2', 300, 300, 1]] }, true);
      const m1 = await AdattaPiano.minuti(); return [(m1.get(att) || 0) - (m0.get(att) || 0), tot(m1) - tot(m0)]; }""")
    ok(r41[0] == 7, 'R4-1 lezione dal lettore su pp. 2–3: i 7 min vanno alla voce L1 dell\'unità con le stesse pagine (%s)' % r41)
    ok(r41[1] == 7, 'R4-1 lezione su pagine fuori dal piano: nessun minuto a nessuna voce (totale +%s, atteso +7)' % r41[1])

    # ---------- B4. guardia: quiz solo dal libro ----------
    tr = pg.evaluate("""async k => { await caricaChunk('quiz-piano.js', () => typeof QuizPiano !== 'undefined'); const p = """ + P + """, v = p.giorni.flatMap(g => g.voci).find(x => x.k === k);
      const f = QuizPiano.automatica(p, v, 'C'); return f && f.tratti.map(x => [x.id, x.da, x.a]); }""", v1['k'])
    ok(tr == [['pdfG', 1, 3]], 'B4 il quiz della voce prende le pagine 1–3 del PDF dell\'unità (%s)' % tr)
    LETTURE = re.compile(r"""tutti(?:<[^>]*>)?\(\s*["'`]lezione["'`]\s*\)|\bLezione\.|["'`]lz-""")   # 23/12: i file serviti hanno le virgolette doppie; con i soli apici il controllo passava senza vedere niente
    ok(LETTURE.search(open(os.path.join(RAD, 'dist-artefatto', 'lezione.js'), encoding='utf-8').read()), 'B4 la ricerca riconosce davvero una lettura delle lezioni (in lezione.js c\'è)')
    quiz = ['quiz-piano.js', 'quiz-cervello.js', 'quiz-cantiere.js', 'quiz-fatti.js', 'quiz-collega.js', 'quiz-configura.js', 'quiz-perche.js', 'crea.js']
    trov = [f for f in quiz if os.path.exists(os.path.join(RAD, 'dist-artefatto', f)) and LETTURE.search(open(os.path.join(RAD, 'dist-artefatto', f), encoding='utf-8').read())]
    ok(len([f for f in quiz if os.path.exists(os.path.join(RAD, 'dist-artefatto', f))]) >= 6 and not trov,
       'B4 i moduli che scrivono e scelgono le domande non leggono le lezioni salvate (%s)' % (trov or 'nessuno'))

    # ---------- 17/12 allineamento 2–4: lo stesso PDF con un altro id (piano fatto in Claude da un PDF del dispositivo) ----------
    z = pg.evaluate("""async () => { const p = """ + P + """;
      p.unita.find(u => u.uid === 'U1').fileId = 'locale-9f3a';
      for (const g of p.giorni) for (const v of g.voci) if (v.uid === 'U1' && v.sorgenteRef) v.sorgenteRef.fileId = 'locale-9f3a';
      PianiAI.salvaPiano(p);
      const q = """ + P + """, v = q.giorni.flatMap(g => g.voci).find(x => x.uid === 'U1' && x.livelloCognitivo === 1 && !x.isRipassoFSRS);
      const f = QuizPiano.automatica(q, v, 'C'), mp = mappaUnita(q, v);
      const tot = m => [...m.values()].reduce((a, b) => a + b, 0), m0 = await AdattaPiano.minuti(), dX = q.giorni.map(g => g.data).pop();
      await Lezione.salva(Lezione.nuova({ fileId: 'lib-guyton', pagine: [1, 2], titolo: 'dal lettore', materia: 'x' }));
      await Stato.salva({ id: 'uso-' + dX + '-z', type: 'uso', updatedAt: 0, g: dX, dev: 'z', soglia: 180, l: [['lz', 'lib-guyton:1-2', 300, 300, 1]] }, true);
      const m1 = await AdattaPiano.minuti();
      return { tratti: f && f.tratti.map(x => [x.id, x.nome, x.da, x.a]), libro: mp.o.libro || null, minuti: tot(m1) - tot(m0) }; }""")
    ok(z['tratti'] == [['pdfG', 'Manuale.pdf', 1, 3]], 'Z quiz della voce: con l\'id del dispositivo il tratto è il PDF della Biblioteca (%s)' % z['tratti'])
    ok(z['libro'] == 'lib-guyton', 'Z mappa dell\'unità legata al libro della Biblioteca (%s)' % z['libro'])
    ok(z['minuti'] == 5, 'Z lezione dal lettore: i 5 minuti vanno alla voce L1 anche con l\'id del dispositivo (+%s)' % z['minuti'])

    # ---------- 17/12 (video dell'utente): piano nato da un indice (incollato o mappato in Biblioteca) ----------
    # Le unità hanno fileId 'indice' e pagine STAMPATE; il libro è quello del piano (fonti con PDF vivo, se no l'unico della materia con
    # PDF e indice), le pagine passano per la mappa del libro. Italiano: neuroanatomia, stampata 1 = PDF 15, e un libro vecchio della
    # stessa materia con il PDF solo nel cestino a cui puntano le fonti del piano (non va scelto). Inglese: microeconomia in due PDF,
    # stampata 1 = PDF 11, unità nella seconda parte.
    ix = pg.evaluate("""async () => { await caricaChunk('motore-piano.js', () => typeof MotorePiano !== 'undefined'); await caricaChunk('lezione.js', () => typeof Lezione !== 'undefined'); await caricaChunk('quiz-piano.js', () => typeof QuizPiano !== 'undefined');
      const M = (d, s) => ({ fonte: 'auto-stampati', tratti: [{ pdfDa: d, pdfA: 900, stampDa: s }], affidabilita: 'stimata' });
      Stato.salva({ id: 'lib-neuro-old', type: 'libro', updatedAt: 0, nome: 'Atlante di neuroanatomia', materia: 'Neuro', fonte: 'auto', mappa: M(15, 1), pdf: [],
        pdfCestino: [{ nome: 'Atlante.pdf', id: 'locale-vecchio', pagine: 300, via: 1 }], indice: [{ capitolo: '3.2 Il talamo', pagina: 40 }] }, true);
      Stato.salva({ id: 'lib-neuro', type: 'libro', updatedAt: 0, nome: 'Atlante di neuroanatomia', materia: 'Neuro', fonte: 'auto', mappa: M(15, 1),
        pdf: [{ nome: 'Atlante.pdf', id: 'pdfN', pagine: 300 }], indice: [{ capitolo: '3.2 Il talamo', pagina: 40 }, { capitolo: '4.1 L\u2019ipotalamo', pagina: 61 }] }, true);
      // un altro libro vivo della stessa materia che ha una voce anche a p. 40 (come Fasano e Scannicchio, entrambi in «B»): vince il libro con più pagine del piano
      Stato.salva({ id: 'lib-neuro-fis', type: 'libro', updatedAt: 0, nome: 'Neurofisiologia', materia: 'Neuro', fonte: 'auto', mappa: M(9, 1),
        pdf: [{ nome: 'Neurofisio.pdf', id: 'pdfNF', pagine: 400 }], indice: [{ capitolo: '2.3 Sinapsi', pagina: 40 }] }, true);
      Stato.salva({ id: 'lib-micro', type: 'libro', updatedAt: 0, nome: 'Microeconomics', materia: 'Econ', fonte: 'auto', mappa: M(11, 1),
        pdf: [{ nome: 'Micro-1.pdf', id: 'pdfM1', pagine: 200 }, { nome: 'Micro-2.pdf', id: 'pdfM2', pagine: 220, segmentoDa: 201 }], indice: [{ capitolo: '12 Monopoly', pagina: 250 }] }, true);
      const oggi = new Date(); oggi.setHours(0, 0, 0, 0), out = {};
      for (const [pid, mat, src, tit, pp] of [['ai-ix-it', 'Neuro', ['locale-vecchio'], 'Il talamo', [40, 42]], ['ai-ix-en', 'Econ', [], 'Monopoly', [250, 251]]]) {
        const U = [{ uid: 'U1', titolo: tit, prereq: [], densita: 3, minutiBase: 90, concettiChiave: [], fileId: 'indice', nomeFile: 'Indice incollato', pagine: pp },
          { uid: 'U2', titolo: 'Seconda unità', prereq: ['U1'], densita: 3, minutiBase: 60, concettiChiave: [], fileId: 'indice', nomeFile: 'Indice incollato', pagine: [pp[0] + 21, pp[0] + 22] }];
        const v = { materiaCodice: mat, archetipo: 'scienze_sperimentali', sorgentiDriveIds: src, dataTarget: ymd(piuGiorni(oggi, 21)), livelloPartenza: 'da_zero', livelloObiettivo: 4,
          finestreSettimanali: [0, 1, 2, 3, 4, 5, 6].map(g => ({ giornoSettimana: g, oraInizio: '08:00', oraFine: '21:00' })), maxOreGiorno: 6 };
        const x = await Pianificatore.creaPiano(v, PianiAI.dipendenze({ usaAI: false, unita: U, pid, titolo: 'Piano ' + mat })); x.piano.unita = U; x.piano.vincoliAI = v; PianiAI.salvaPiano(x.piano);
        const p = Studio.pkPiani().find(q => q.id === pid), vc = p.giorni.flatMap(g => g.voci).find(y => y.uid === 'U1' && y.livelloCognitivo === 1 && !y.isRipassoFSRS);
        document.querySelectorAll('.avviso').forEach(a => a.remove());
        await Lezione.dalPiano(p, vc); document.querySelectorAll('dialog[open]').forEach(d => d.close());
        const lz = Lezione.tutte().find(y => y.piano === vc.k), f = QuizPiano.automatica(p, vc, mat);
        out[pid] = { avviso: document.querySelector('.avviso')?.textContent || '', lezione: lz ? [lz.fileId, lz.pagine] : null,
          tratti: f && f.tratti.map(y => [y.id, y.da, y.a]), mappa: mappaUnita(p, vc).o.libro || null };
      }
      const tot = m => [...m.values()].reduce((a, b) => a + b, 0), m0 = await AdattaPiano.minuti(), q = Studio.pkPiani().find(y => y.id === 'ai-ix-it'), dX = q.giorni.map(g => g.data).pop();
      await Lezione.salva(Lezione.nuova({ fileId: 'lib-neuro', pagine: [54, 55], titolo: 'dal lettore', materia: 'x' }));
      await Stato.salva({ id: 'uso-' + dX + '-ix', type: 'uso', updatedAt: 0, g: dX, dev: 'ix', soglia: 180, l: [['lz', 'lib-neuro:54-55', 240, 240, 1]] }, true);
      out.minuti = tot(await AdattaPiano.minuti()) - tot(m0); return out; }""")
    for pid, lib, pag, tr in (('ai-ix-it', 'lib-neuro', [54, 55, 56], [['pdfN', 54, 56]]), ('ai-ix-en', 'lib-micro', [260, 261], [['pdfM2', 60, 61]])):
        r = ix[pid]
        ok('non è nella Biblioteca' not in r['avviso'] and r['lezione'] == [lib, pag],
           'I %s: «Lezione con Wind» da un piano nato dall\'indice si apre sul libro della materia, pagine stampate → PDF %s (%s)' % (pid, pag, r))
        ok(r['tratti'] == tr, 'I %s: il quiz della voce prende il PDF e le pagine giuste %s (%s)' % (pid, tr, r['tratti']))
        ok(r['mappa'] == lib, 'I %s: la mappa dell\'unità è legata al libro %s (%s)' % (pid, lib, r['mappa']))
    ok(ix['minuti'] == 4, 'I lezione dal lettore sulle pagine del PDF 54–55: i 4 minuti vanno alla voce L1 del piano nato dall\'indice (+%s)' % ix['minuti'])

    # ---------- tutorial ----------
    tut = pg.evaluate("""async () => { await caricaChunk('aiuti.js', () => typeof Aiuti !== 'undefined'); return (Aiuti.ELENCO || []).find(x => x.id === 'pianoazioni')?.testo || ''; }""")
    ok('lezione' in tut.lower(), 'tutorial «pianoazioni» dice della lezione nel menu della voce (%r)' % tut[:120])
    ok(not errs, 'nessun errore di pagina %s' % errs[:2])
    br.close()

srv.shutdown()
print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK')
raise SystemExit(1 if err else 0)
