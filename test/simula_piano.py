"""26/12/2026 (per l'esame dell'11/01): la simulazione di un piano AI usa le domande di QUEL piano. Prima leggeva solo le schede dei corsi: con 12 domande pronte nel piano rispondeva
«Nessuna scheda studiata in queste materie», e con altre schede studiate faceva domande di altre materie sotto il nome «Simulazione · Fisiologia».
- S1 domande dai quiz con quel `pianoId`, alternate per argomento, nessuna doppia, niente nascoste o da rivedere; tre piani insieme non si mescolano; niente scelta delle materie;
- S2 meno di quelle chieste: parte e dice quante; S3 nessuna: lo dice e porta a «Prepara la giornata»;
- S10 «Annulla» toglie simulazione, padronanza, note e carte; S11 Orale o Scritta senza domande adatte: l'avviso fa partire il quiz;
- S12 «Annulla» toglie anche i conteggi per domanda: toccato due volte, dopo la riapertura, con un voto arrivato intanto da un altro dispositivo;
- S13 lo stesso «Annulla» nel quiz di una scheda del sito e nella verifica dei concetti;
- S9 per completare, prima i quiz creati senza piano (o di un piano eliminato) della stessa materia: Storia, senza materia, di un altro piano, eliminati e copie restano fuori; dentro quelli dell'argomento fuori calendario e del piano rifatto;
- S4 le schede del sito solo per completare, solo studiate e solo della stessa materia (codici diversi, «BIO» e «B»);
- S5 chiusa a metà e ripresa dopo un riavvio, consegnata: una simulazione sola, il quiz di partenza non cambia; il 9 si rivedono esattamente le sbagliate, sul telefono e su un altro dispositivo;
- S7 «Quiz cumulativo» della settimana finale: il tocco apre un quiz senza tempo con le domande di quel piano; finito si segna, a metà no, annullato torna da fare; dalla revisione di un piano senza domande non si gira a vuoto;
- S6 i piani non AI restano sulle schede dei corsi. Drive e AI spenti, dati inventati.
Uso: python3 test/simula_piano.py [cartella per le foto]"""
import re, sys
from playwright.sync_api import sync_playwright
from comune import chiudi_rete, ruolo_url, servi
from comune_ricalcola import CREA

srv, BASE = servi(); err = []; FOTO = sys.argv[1] if len(sys.argv) > 1 else ''
def ok(c, m, x=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  ' + str(x)[:420]))
    if not c: err.append(m)
minuto = 0
TRE = [('FIS', 'Fisiologia', 'ai-r1'), ('BIO', 'Biologia', 'ai-r2'), ('CHI', 'Chimica', 'ai-r3')]
# un quiz di `n` domande per l'argomento `i` del piano; in[1] di un argomento: una nascosta, una da rivedere, una uguale a quella di un altro argomento
QUIZ = """async ([pid, i, n, mat]) => { await caricaMotoreStudio(); await ArchivioQuiz.pronto(); const u = Studio.pkPiani().find(p => p.id === pid).unita[i], id = 'qc-' + pid + '-' + i;
  const d = k => ({ id: id + '-d' + k, sk: id, t: 'mcq', q: mat + ', argomento ' + i + ': domanda ' + k + '?', o: ['Giusta ' + k, 'Errata a' + k, 'Errata b' + k, 'Errata c' + k], a: 0, lv: 'Base', e: 'Perché ' + k });
  const domande = Array.from({ length: n }, (_, k) => d(k)), rivedere = i === 1 ? [{ domanda: d(90), motivo: 'prova' }] : [];
  if (i === 1) domande[0] = { ...domande[0], q: mat + ', argomento 0: domanda 0?', o: ['Giusta 0', 'Altra x', 'Altra y', 'Altra z'] };
  await ArchivioQuiz.salvaQuiz({ id, type: 'qcreato', updatedAt: 0, titolo: u.titolo, argomento: u.titolo, materia: mat, cosa: 'coda del piano', pianoId: pid, uid: u.uid, fonti: [], domande, daRivedere: rivedere, creato: '2026-12-20T09:00:00Z', modelli: [], scartate: 0 });
  if (i === 1) Stato.salva({ id: 'mq-' + id + '-d1', type: 'modq', updatedAt: 0, sk: id, qid: id + '-d1', nascosta: true }); }"""
ULTIMA = "() => { const l = Stato.tutti('quizsessione').filter(s => !s.deleted).sort((a, b) => b.inizio - a.inizio || b.updatedAt - a.updatedAt)[0]; return l ? l.dati.domande.map(d => [d.sk, d.id, d.q]) : []; }"
SIMS = "() => Stato.tutti('simulazione').filter(s => !s.deleted).map(s => ({ piano: s.piano, voce: s.voce, totale: s.totale, giuste: s.giuste, errate: s.errate, data: s.data }))"
AVVISI = "() => [...document.querySelectorAll('#avvisi .avviso')].map(a => a.innerText.replace(/\\s+/g, ' '))"
# il quiz di partenza: contenitore, domande e voto (la nota della verifica e le statistiche per domanda cambiano, come rifacendolo)
FOTOGRAFIA = "() => JSON.stringify([...Stato.rec.values()].filter(r => /^(qcreato|qdom|modq)$/.test(r.type) || r.type === 'progresso' && /^prog-qc/.test(r.id)).map(r => r.type === 'progresso' ? [r.id, r.fatta, r.punteggio] : r).filter(r => !Array.isArray(r) || r[1] || r[2] != null).sort((a, b) => (a.id || a[0]) < (b.id || b[0]) ? -1 : 1))"

with sync_playwright() as pw:
    br = pw.chromium.launch()
    def pagina(giorno, ruolo='ospite', piani=TRE):
        c = br.new_context(viewport={'width': 360, 'height': 780}, device_scale_factor=2 if FOTO else 1, bypass_csp=True, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce'); chiudi_rete(c, forza=True)
        c.add_init_script("try { localStorage.setItem('imc-quiz-modo','neuro') } catch (e) {}"); pg = c.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
        pg.clock.install(time='2026-12-14T09:00:00+01:00'); pg.goto(ruolo_url(BASE + 'index.html', ruolo)); pg.wait_for_selector('.tabbar')
        if ruolo == 'owner': pg.wait_for_function("() => Studio.pkStep().length >= 3")
        for cod, nome, pid in piani:
            pg.evaluate("([c, n]) => Stato.salva({ id: 'mat-' + c, type: 'materia', updatedAt: 0, codice: c, nome: n })", [cod, nome]); pg.evaluate(CREA, [cod, nome, 6, 28, {'dataTarget': '2027-01-11', 'maxOreGiorno': 3}, pid])
        if giorno: va(pg, giorno)
        return pg
    def va(pg, giorno):
        pg.clock.set_fixed_time(giorno + 'T09:00:00+01:00'); pg.evaluate("() => { document.querySelectorAll('dialog[open]').forEach(d => d.close()); UI.data = new Date(); vai('oggi'); }")
        pg.wait_for_function("() => { const r = document.querySelector('.adesso-riassunto'); return (r ? !!r.title : /Studio libero/.test(document.querySelector('.card.adesso')?.innerText || '')) && !!document.querySelector('.agenda-oggi'); }")
    def foglio(pg, nome): pg.locator('.agenda-oggi .voce-lista', has_text=nome).first.click(); pg.wait_for_selector('.foglio >> text=Inizia la simulazione', timeout=6000)
    def inizia(pg, n, minuti=0):
        for campo, v in (('Numero di domande', n), ('Minuti a disposizione', minuti)): c = pg.locator('.foglio input[aria-label="%s"]' % campo); c.fill(str(v)); c.dispatch_event('change')
        global minuto; minuto += 1; pg.clock.set_fixed_time(pg.evaluate("() => ymd(new Date())") + 'T09:%02d:00+01:00' % minuto)   # due prove non cominciano nello stesso istante
        pg.click('.foglio button:has-text("Inizia la simulazione")'); pg.wait_for_selector('.qz-domanda', timeout=8000)
    def prova(m, f):
        try: f()
        except Exception as e: ok(False, m, 'si è fermata: ' + str(e).split('\n')[0])

    # ---------- S1, S2 ----------
    pg = pagina('2027-01-08')
    for cod, nome, pid in TRE:
        for i, n in ((0, 6), (1, 5), (3, 2)): pg.evaluate(QUIZ, [pid, i, n, nome])
    def s1():
        foglio(pg, 'Simulazione · Biologia'); t = pg.inner_text('.foglio')
        ok('Materie' not in t and '11 domande pronte' in t and pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth"), 'il foglio dice quante domande ha il piano e non fa scegliere altre materie', t)
        if FOTO: pg.screenshot(path=FOTO + '/simula_foglio.png')
        inizia(pg, 8); l = pg.evaluate(ULTIMA); arg = [int(s.rsplit('-', 1)[1]) for s, _, _ in l]
        ok(len(l) == 8 and all(s.startswith('qc-ai-r2-') for s, _, _ in l), 'tre piani: solo domande dei quiz di Biologia', l)
        ok(arg == [0, 1, 3, 0, 1, 3, 0, 1], 'alternate per argomento', arg); pg.click('.visore-testa button:has-text("Chiudi")')
        va(pg, '2027-01-08'); foglio(pg, 'Simulazione · Chimica'); inizia(pg, 27); l = pg.evaluate(ULTIMA); av = pg.evaluate(AVVISI)
        ok(len(l) == 11 and len({q for _, _, q in l}) == 11 and not any(i.endswith(('-1-d1', '-d90')) for _, i, _ in l), 'nessuna doppia, nessuna nascosta o da rivedere', l)
        ok(any('Ci sono 11 domande su 27 chieste.' in a for a in av), 'meno di quelle chieste: lo dice col numero', av)
    prova('S1: la simulazione di un piano AI parte con le sue domande', s1); pg.context.close()

    # ---------- S3 ----------
    pg = pagina('2027-01-08', piani=TRE[:2]); pg.evaluate(QUIZ, ['ai-r2', 0, 6, 'Biologia'])
    def s3():
        pg.locator('.agenda-oggi .voce-lista', has_text='Simulazione · Fisiologia').first.click(); pg.get_by_role('button', name='Prepara la giornata').click(timeout=6000)
        pg.wait_for_selector('dialog[open] >> text=Prepara la giornata', timeout=6000); ok(not pg.evaluate(ULTIMA), 'nessuna domanda: non parte niente (neanche di Biologia) e si va a «Prepara la giornata»')
    prova('S3: nessuna domanda nel piano, l’avviso porta a «Prepara la giornata»', s3); pg.context.close()

    # ---------- S9 ----------
    pg = pagina('2027-01-08', piani=TRE[:2]); pg.evaluate(QUIZ, ['ai-r1', 0, 2, 'Fisiologia'])
    pg.evaluate("""async () => { const d = (id, k, q) => ({ id: id + '-d' + k, sk: id, t: 'mcq', q: q || 'Quiz ' + id + ', domanda ' + k + '?', o: ['Giusta ' + k, 'Errata a' + k, 'Errata b' + k, 'Errata c' + k], a: 0, lv: 'Base' });
      const p = Studio.pkPiani().find(p => p.id === 'ai-r1'), fuori = p.unita[5], titolo = p.unita[4].titolo; Stato.salva({ id: 'mat-STO', type: 'materia', updatedAt: 0, codice: 'STO', nome: 'Storia' });
      const q = (id, materia, n, x = {}) => ArchivioQuiz.salvaQuiz({ id, type: 'qcreato', updatedAt: 0, titolo: 'Quiz ' + id, argomento: id, materia, cosa: '', fonti: [], domande: Array.from({ length: n }, (_, k) => d(id, k)), creato: '2026-12-20T09:00:00Z', modelli: [], scartate: 0, ...x });
      await q('qc-nome', 'Fisiologia', 2, { daRivedere: [{ domanda: d('qc-nome', 90), motivo: 'x' }] }); await q('qc-codice', 'FIS', 1); await q('qc-storia', 'Storia', 3); await q('qc-vuota', '', 3); await q('qc-incerta', 'Studio', 3);
      await q('qc-altro', 'Fisiologia', 3, { pianoId: 'ai-r2', uid: Studio.pkPiani().find(p => p.id === 'ai-r2').unita[0].uid }); await q('qc-orfano', 'Fisiologia', 1, { pianoId: 'ai-sparito', uid: 'u-zz' });
      await q('qc-rifatto', 'Fisiologia', 1, { pianoId: 'ai-sparito', uid: 'u-yy', titolo }); await q('qc-via', 'Fisiologia', 3); Stato.elimina('qc-via'); await q('qc-copia', 'Fisiologia', 1, { domande: [d('qc-copia', 0, 'Fisiologia, argomento 0: domanda 0?')] });
      // un argomento finito fuori calendario: non è più fra le unità, i suoi quiz restano del piano
      const n = JSON.parse(JSON.stringify(p)); n.unita = n.unita.filter(u => u.uid !== fuori.uid); n.unitaFuori = [fuori]; Studio.importa(n); await q('qc-fuori', 'Fisiologia', 1, { pianoId: 'ai-r1', uid: fuori.uid }); }""")
    prima9 = pg.evaluate(FOTOGRAFIA)
    def s9():
        va(pg, '2027-01-08'); foglio(pg, 'Simulazione · Fisiologia'); t = pg.inner_text('.foglio'); inizia(pg, 27); l = [s for s, _, _ in pg.evaluate(ULTIMA)]; av = pg.evaluate(AVVISI)
        ok(sorted(l[:4]) == ['qc-ai-r1-0', 'qc-ai-r1-0', 'qc-fuori', 'qc-rifatto'], 'prima i quiz del piano: anche dell’argomento fuori calendario e del piano rifatto', l)
        ok(sorted(l[4:]) == ['qc-codice', 'qc-nome', 'qc-nome', 'qc-orfano'], 'poi i quiz senza piano della stessa materia, per nome o codice, e del piano eliminato; mai Storia, senza materia, incerti, di un altro piano, eliminati, copie', l)
        ok('8 domande pronte nei tuoi quiz' in t and any('Ci sono 8 domande su 27 chieste.' in a for a in av), 'il foglio e l’avviso contano le stesse 8', (t, av)); ok(pg.evaluate(FOTOGRAFIA) == prima9, 'i quiz di partenza non cambiano')
    prova('S9: quiz creati senza piano', s9); pg.context.close()

    # ---------- S4, S6 ----------
    pg = pagina('2027-01-08', 'owner', [TRE[1]]); pg.evaluate(QUIZ, ['ai-r2', 0, 2, 'Biologia'])
    pg.evaluate("""async () => { const B = await Banca.carica(3); for (const m of ['B', 'C', 'F']) { const l = Object.keys(B.schede).filter(k => k[0] === m && trovaScheda(k) && B.domande.filter(d => d.sk === k).length >= 6).slice(0, 2); for (const k of l) Studio.segna(k, { fatta: true, data: '2026-12-20', punteggio: 70 }); } }""")
    def s4():
        va(pg, '2027-01-08'); foglio(pg, 'Simulazione · Biologia'); t = pg.inner_text('.foglio'); inizia(pg, 6); l = pg.evaluate(ULTIMA)
        ok([s[:3] for s, _, _ in l][:2] == ['qc-'] * 2 and 2 < len(l) <= 6 and all(s[0] == 'B' for s, _, _ in l[2:]), 'prima le 2 del piano, poi solo schede studiate di Biologia', [s for s, _, _ in l]); pg.click('.visore-testa button:has-text("Chiudi")')
        ok('Materie' not in t and 'le schede studiate di Biologia' in t, 'il foglio dice che completa con le schede studiate', t)
    prova('S4: completa con le schede della stessa materia', s4)
    def s6():
        pg.evaluate("() => { document.querySelectorAll('dialog[open]').forEach(d => d.close()); const p = Studio.pkPiani().find(p => !p.vincoliAI); avviaProva(p, p.giorni.flatMap(g => g.voci).find(v => /^SIM/.test(v.k))); }"); pg.wait_for_selector('.foglio >> text=Inizia la simulazione'); t = pg.inner_text('.foglio')
        inizia(pg, 9); l = pg.evaluate(ULTIMA); ok('Materie' in t and {s[0] for s, _, _ in l} >= {'B', 'C'}, 'piano del sito: le schede studiate di tutte le materie, come prima', l)
    prova('S6: piano non AI', s6); pg.context.close()

    # ---------- S5 ----------
    pg = pagina('2027-01-08', piani=TRE[:2])
    for i, n in ((0, 6), (1, 5), (3, 2)): pg.evaluate(QUIZ, ['ai-r1', i, n, 'Fisiologia'])
    pg.evaluate(QUIZ, ['ai-r2', 0, 6, 'Biologia']); prima = pg.evaluate(FOTOGRAFIA)
    def scegli(giusta):
        b = pg.locator('.qz-opz-b:not([data-seq])'); t = b.all_inner_texts(); b.nth(next(i for i, x in enumerate(t) if ('Giusta' in x) == giusta)).click()
    def s5():
        foglio(pg, 'Simulazione · Fisiologia'); inizia(pg, 6); scegli(True); pg.click('[data-az=avanti]'); scegli(False); pg.click('.visore-testa button:has-text("Chiudi")')
        attese = [i for _, i, _ in pg.evaluate(ULTIMA)]; pg.wait_for_function("() => Stato.tutti('quizsessione').some(s => s.stato.P.filter(x => x.risposta !== undefined || x.picked !== null).length === 2)")
        ok(not pg.evaluate(SIMS), 'chiusa a metà: non è ancora una simulazione fatta'); pg.evaluate("() => Stato.svuotaScritture ? Stato.svuotaScritture() : 0"); pg.reload(); pg.wait_for_selector('.tabbar'); va(pg, '2027-01-08')
        pg.evaluate("async () => { await caricaChunk('quiz-sessione.js', () => typeof SessioneQuiz !== 'undefined'); const s = Stato.tutti('quizsessione')[0]; await SessioneQuiz.riprendi(s.id); }"); pg.wait_for_selector('.qz-domanda', timeout=8000)
        fatte = pg.evaluate("() => Stato.tutti('quizsessione')[0].stato.P.filter(x => x.risposta !== undefined || x.picked !== null).length"); ok(fatte == 2 and [i for _, i, _ in pg.evaluate(ULTIMA)] == attese, 'ripresa dopo il riavvio: stesse domande, le 2 risposte ci sono', fatte)
        for giusta in (True, False, True, False): pg.click('[data-az=avanti]'); scegli(giusta)
        pg.click('[data-az=avanti]')
        pg.wait_for_selector('.qz-punti', timeout=8000); pg.wait_for_function("() => Stato.tutti('simulazione').length === 1"); s = pg.evaluate(SIMS); esito = pg.inner_text('.visore')
        sbagliate = sorted([attese[1], attese[3], attese[5]]); ok(len(s) == 1 and s[0]['piano'] == 'ai-r1' and s[0]['giuste'] == 3 and s[0]['totale'] == 6 and sorted(e[1] for e in s[0]['errate']) == sbagliate, 'consegnata: una simulazione, 3 su 6, le 3 sbagliate', (s, attese))
        ok('qc-' not in esito, 'il risultato per argomento ha i titoli, non i codici', re.findall(r'.{0,40}qc-.{0,40}', esito)); ok(pg.evaluate(FOTOGRAFIA) == prima, 'il quiz di partenza non cambia: domande e voto')
        pg.wait_for_function("() => Stato.tutti('statq').filter(s => /^qc-ai-r1/.test(s.sk) && s.n).length >= 6", timeout=6000); n = pg.evaluate("() => Stato.tutti('statq').filter(s => /^qc-/.test(s.sk) && s.n).map(s => [s.id.slice(3), s.n])"); ok(sorted(n) == sorted([i, 1] for i in attese), 'le risposte entrano nelle statistiche delle domande, una volta ciascuna', n)
        if FOTO: pg.screenshot(path=FOTO + '/simula_esito.png')
        pg.click('.visore-testa button:has-text("Chiudi")')
        copia = pg.evaluate("() => JSON.stringify([...Stato.rec.values()].filter(r => !/^(quizsessione|quizesito|impostazioni)$/.test(r.type)))")
        def rivedi(g):
            va(g, '2027-01-09'); g.locator('.agenda-oggi .voce-lista', has_text='Revisione · Fisiologia').first.click(); g.wait_for_selector('.qz-domanda', timeout=8000); return sorted(i for _, i, _ in g.evaluate(ULTIMA)), g.text_content('.qz-occhiello')
        r = rivedi(pg); ok(r[0] == sbagliate and '08/01' in r[1], '9/01: esattamente le sbagliate dell’8', r)
        due = pagina('', piani=[]); due.evaluate("t => { for (const r of JSON.parse(t)) Stato.salva(r); }", copia); r = rivedi(due); ok(r[0] == sbagliate, '9/01 su un altro dispositivo: le stesse', r); due.context.close()
    prova('S5: chiusa a metà, ripresa, consegnata, rivista', s5); pg.context.close()

    # ---------- S10: le statistiche per domanda (statq) le controlla S12 ----------
    pg = pagina('2027-01-08', piani=TRE[:1]); pg.evaluate(QUIZ, ['ai-r1', 0, 4, 'Fisiologia'])
    TUTTO = "() => JSON.stringify([...Stato.rec.values()].filter(r => !r.deleted && /^(simulazione|memoria|progresso|domanda|carta|mazzo|qcreato|qdom)$/.test(r.type)).map(r => { const { updatedAt, ...x } = r; return x; }).filter(r => !(r.type === 'progresso' && !r.fatta && r.punteggio == null && !r.nota)).sort((a, b) => a.id < b.id ? -1 : 1))"
    def s10():
        prima = pg.evaluate(TUTTO); foglio(pg, 'Simulazione · Fisiologia'); inizia(pg, 4)
        for k, giusta in enumerate((True, False, True, False)):
            if k: pg.click('[data-az=avanti]')
            scegli(giusta)
        pg.click('[data-az=avanti]'); pg.wait_for_selector('.qz-punti', timeout=8000); pg.wait_for_function("() => Stato.tutti('simulazione').length === 1 && Stato.tutti('memoria').some(m => !m.deleted && /^qc-/.test(m.sk || ''))", timeout=8000); dopo = pg.evaluate(TUTTO)
        pg.get_by_role('button', name='Annulla').click(); pg.wait_for_function("() => !Stato.tutti('simulazione').some(s => !s.deleted)", timeout=6000)
        fine = pg.evaluate(TUTTO); ok(dopo != prima and fine == prima, '«Annulla»: simulazione, padronanza, note e carte tornano com’erano', [(x['id'], x.get('type')) for x in __import__('json').loads(fine) if x not in __import__('json').loads(prima)])
    def s11():
        for tipo in ('Orale', 'Scritta'):
            va(pg, '2027-01-08'); pg.evaluate("() => document.querySelectorAll('.visore-testa button').forEach(b => /Chiudi/.test(b.textContent) && b.click())"); foglio(pg, 'Simulazione · Fisiologia'); pg.click('.foglio .segmenti button:has-text("%s")' % tipo); pg.click('.foglio button:has-text("Inizia la simulazione")')
            pg.get_by_role('button', name='Fai il quiz').click(timeout=6000); pg.wait_for_selector('.qz-domanda', timeout=8000); l = pg.evaluate(ULTIMA); ok(len(l) == 4 and "Simulazione d'esame" in pg.text_content('.qz-occhiello'), '%s senza domande adatte: «Fai il quiz» apre la simulazione a quiz' % tipo, l)
    prova('S10: annulla', s10); prova('S11: Orale e Scritta', s11); pg.context.close()

    # ---------- S7 ----------
    pg = pagina('2027-01-07', piani=TRE[:2]); pg.evaluate(QUIZ, ['ai-r1', 0, 2, 'Fisiologia']); pg.evaluate(QUIZ, ['ai-r2', 0, 6, 'Biologia'])
    def s7():
        va(pg, '2027-01-07'); riga = lambda: pg.locator('.agenda-oggi .voce-lista', has_text='Quiz cumulativo · Fisiologia').first; conta = lambda: pg.evaluate("() => { const x = studioDiOggi().find(x => x.p.id === 'ai-r1' && x.prova); return [x.fatto, studioDiOggi().filter(x => x.p.id === 'ai-r2' && x.prova)[0].fatto]; }")
        riga().click(); pg.wait_for_selector('.qz-domanda', timeout=8000); l = pg.evaluate(ULTIMA)
        ok([s for s, _, _ in l] == ['qc-ai-r1-0'] * 2 and pg.evaluate("() => !Stato.tutti('quizsessione')[0].limite") and 'umulativo' in pg.text_content('.qz-occhiello') and not any('chieste' in a for a in pg.evaluate(AVVISI)), '7/01: il tocco apre il quiz cumulativo con le domande di quel piano, senza tempo', (l, pg.locator('.misto-tempo').all_inner_texts(), pg.text_content('.qz-occhiello'), pg.evaluate(AVVISI)))
        def rispondi(): pg.click('.qz-cert [data-cert="2"]'); scegli(True); pg.wait_for_selector('#qz-why'); pg.click('[data-az=avanti]')
        rispondi(); pg.click('.visore-testa button:has-text("Chiudi")'); ok(conta() == [False, False], 'a metà: non è fatto', conta())
        va(pg, '2027-01-07'); pg.evaluate("async () => { await caricaChunk('quiz-sessione.js', () => typeof SessioneQuiz !== 'undefined'); await SessioneQuiz.riprendi(Stato.tutti('quizsessione')[0].id); }"); pg.wait_for_selector('.qz-domanda', timeout=8000)
        pg.click('[data-az=avanti]') if pg.locator('#qz-why').count() else None
        rispondi(); pg.wait_for_selector('.qz-punti', timeout=8000); pg.get_by_role('button', name='Annulla').wait_for(timeout=6000); ok(conta() == [True, False] and not pg.evaluate(SIMS), 'finito: fatto solo quello, e non è una simulazione', (conta(), pg.evaluate(SIMS)))
        pg.get_by_role('button', name='Annulla').click(); pg.wait_for_function("() => studioDiOggi().find(x => x.p.id === 'ai-r1' && x.prova).fatto === false", timeout=6000); ok(conta() == [False, False], 'annullato: torna da fare', conta())
    prova('S7: quiz cumulativo da Oggi', s7); pg.context.close()
    pg = pagina('2027-01-09', piani=TRE[:1])
    def s8():
        pg.locator('.agenda-oggi .voce-lista', has_text='Revisione · Fisiologia').first.click(); pg.get_by_role('button', name='Fai la simulazione').click(timeout=6000); pg.get_by_role('button', name='Prepara la giornata').click(timeout=6000)
        pg.wait_for_selector('dialog[open] >> text=Prepara la giornata', timeout=6000); ok(not pg.evaluate(ULTIMA), 'revisione, simulazione, nessuna domanda: si arriva a «Prepara la giornata»')
    prova('S8: dalla revisione senza domande', s8); pg.context.close()

    # ---------- S12 ----------
    VOTI = "() => { const e = {}; for (const q of Stato.tutti('statq')) if (!q.deleted) e[q.id.slice(-2)] = [q.n, q.ok]; return e; }"
    SEGNA = "([k, dev, voti]) => { const id = 'qc-ai-r1-0-d' + k, p = Stato.prendi('sq-' + id), q = p ? JSON.parse(JSON.stringify(p)) : { id: 'sq-' + id, type: 'statq', updatedAt: 0, sk: 'qc-ai-r1-0', n: 0, ok: 0, ultima: '', esito: false, c: {} }; voti.forEach((ok, i) => Rigioco.segna(q, dev, { ts: new Date(Date.now() + (i + 1) * 1000).toISOString(), corretto: ok, livelloCertezza: 2, tempoRispostaMs: 9000 }, '')); if (dev === 'telefono') { q.updatedAt = Date.now() + 1000; Stato.unisci([q]); } else Stato.salva(q); }"
    ANNULLA2 = "() => { const b = [...document.querySelectorAll('button')].find(b => b.textContent.trim() === 'Annulla'); b.click(); b.click(); }"
    pieni = lambda v: {k: x for k, x in v.items() if x != [0, 0]}
    pg = pagina('2027-01-08', piani=TRE[:1]); pg.evaluate(QUIZ, ['ai-r1', 0, 4, 'Fisiologia'])
    def s12():
        dev = pg.evaluate("() => Privacy.idDispositivo()"); pg.evaluate(SEGNA, [0, dev, [True, False]]); prima = pg.evaluate(VOTI)
        foglio(pg, 'Simulazione · Fisiologia'); inizia(pg, 4)
        for k, giusta in enumerate((True, False, True, False)):
            if k: pg.click('[data-az=avanti]')
            scegli(giusta)
        pg.click('[data-az=avanti]'); pg.wait_for_selector('.qz-punti', timeout=8000); pg.get_by_role('button', name='Annulla').wait_for(timeout=6000); dopo = pg.evaluate(VOTI)
        pg.evaluate(SEGNA, [1, 'telefono', [True]]); pg.evaluate(ANNULLA2); pg.wait_for_function("() => !Stato.tutti('simulazione').some(s => !s.deleted)", timeout=6000); fine = pg.evaluate(VOTI)
        ok(prima == {'d0': [2, 1]} and [dopo[k][0] for k in ('d0', 'd1', 'd2', 'd3')] == [3, 1, 1, 1], 'la simulazione conta una risposta per domanda', (prima, dopo))
        ok(pieni(fine) == {'d0': [2, 1], 'd1': [1, 1]}, '«Annulla», anche toccato due volte: via le sole risposte di questa prova; restano quelle di prima e quella data intanto sul telefono', fine)
    prova('S12: annulla i conteggi della simulazione', s12); pg.context.close()
    pg = pagina('2027-01-07', piani=TRE[:1]); pg.evaluate(QUIZ, ['ai-r1', 0, 2, 'Fisiologia'])
    def s12b():
        def rispondi(giusta): pg.click('.qz-cert [data-cert="2"]'); scegli(giusta); pg.wait_for_selector('#qz-why')
        pg.locator('.agenda-oggi .voce-lista', has_text='Quiz cumulativo · Fisiologia').first.click(); pg.wait_for_selector('.qz-domanda', timeout=8000); rispondi(False); pg.click('.visore-testa button:has-text("Chiudi")')
        pg.wait_for_function("() => Stato.tutti('quizsessione')[0].stato.P.filter(x => x.picked !== null).length === 1"); pg.evaluate("() => Stato.svuotaScritture ? Stato.svuotaScritture() : 0"); pg.reload(); pg.wait_for_selector('.tabbar'); va(pg, '2027-01-07'); meta = pieni(pg.evaluate(VOTI))
        pg.evaluate("async () => { await caricaChunk('quiz-sessione.js', () => typeof SessioneQuiz !== 'undefined'); await SessioneQuiz.riprendi(Stato.tutti('quizsessione')[0].id); }"); pg.wait_for_selector('#qz-why', timeout=8000)
        pg.click('[data-az=avanti]'); rispondi(True); pg.click('[data-az=avanti]'); pg.wait_for_selector('.qz-punti', timeout=8000); pg.get_by_role('button', name='Annulla').wait_for(timeout=6000); dopo = pieni(pg.evaluate(VOTI))
        pg.get_by_role('button', name='Annulla').click(); pg.wait_for_function("() => /Annullato/.test(document.getElementById('avvisi').textContent)", timeout=6000); fine = pieni(pg.evaluate(VOTI))
        ok(len(meta) == 1 and len(dopo) == 2 and fine == {}, 'app riaperta a metà quiz: «Annulla» toglie anche la risposta data prima', (meta, dopo, fine))
    prova('S12: annulla dopo la riapertura', s12b); pg.context.close()

    # ---------- S13 ----------
    SCHEDA = "C-3.1.1-1"
    APRI13 = "async verifica => { const sk = 'C-3.1.1-1', t = trovaScheda(sk), l = () => [0, 1].map(k => ({ id: 'aq-d' + k, sk, t: 'mcq', lv: 'Base', q: 'Domanda ' + k + '?', o: ['Giusta', 'Errata a', 'Errata b', 'Errata c'], a: 0, e: 'x.' })); Banca.scheda = async () => ({ domande: l(), immagini: {}, fonte: 'banca', focus: '' }); await caricaMotoreStudio(); await (verifica ? QuizApp.apri(t.pk, t.m, t.micro, t.s, l, { occh: 'Verifica', titolo: 'V', verifica: true }) : QuizApp.apri(t.pk, t.m, t.micro, t.s)); }"
    ALTRO13 = "() => { const q = JSON.parse(JSON.stringify(Stato.prendi('sq-aq-d1'))); Rigioco.segna(q, 'telefono', { ts: new Date(Date.now() + 1000).toISOString(), corretto: true, livelloCertezza: 2, tempoRispostaMs: 9000 }, ''); q.updatedAt = Date.now() + 1000; Stato.unisci([q]); }"
    def s13(verifica):
        pg = pagina(None, 'owner', piani=[]); nome = 'verifica dei concetti' if verifica else 'quiz di una scheda del sito'
        def rispondi(giusta): pg.click('.qz-cert [data-cert="2"]'); scegli13(pg, giusta); pg.wait_for_selector('#qz-why')
        pg.wait_for_function("sk => !!trovaScheda(sk)", arg=SCHEDA); nota = "sk => JSON.stringify([!!Studio.prog(sk)?.fatta, Studio.prog(sk)?.punteggio ?? null, Studio.prog(sk)?.nota || ''])"; prima = pg.evaluate(nota, SCHEDA)
        pg.evaluate(APRI13, verifica); pg.wait_for_selector('.qz-domanda', timeout=8000); rispondi(False); pg.click('.visore-testa button:has-text("Chiudi")')
        pg.wait_for_function("() => Stato.tutti('quizsessione')[0].stato.P.filter(x => x.picked !== null).length === 1"); pg.evaluate("() => Stato.svuotaScritture ? Stato.svuotaScritture() : 0"); pg.reload(); pg.wait_for_selector('.tabbar'); pg.wait_for_function("sk => !!trovaScheda(sk)", arg=SCHEDA)
        pg.evaluate("async () => { await caricaChunk('quiz-sessione.js', () => typeof SessioneQuiz !== 'undefined'); await SessioneQuiz.riprendi(Stato.tutti('quizsessione')[0].id); }"); pg.wait_for_selector('#qz-why', timeout=8000)
        pg.click('[data-az=avanti]'); rispondi(True); pg.click('[data-az=avanti]'); pg.wait_for_selector('.qz-punti', timeout=8000); pg.get_by_role('button', name='Annulla').wait_for(timeout=6000); dopo = pieni(pg.evaluate(VOTI)); salvato = pg.evaluate(nota, SCHEDA)
        pg.evaluate(ALTRO13); pg.evaluate(ANNULLA2); pg.wait_for_function("() => /Annullato/.test(document.getElementById('avvisi').textContent)", timeout=6000); fine = pieni(pg.evaluate(VOTI))
        ok(sorted(x[0] for x in dopo.values()) == [1, 1] and salvato != prima, nome + ': finito, contano due risposte e il risultato', (dopo, prima, salvato))
        ok(fine == {'d1': [1, 1]} and pg.evaluate(nota, SCHEDA) == prima, nome + ': «Annulla» toccato due volte, dopo la riapertura, lascia la sola risposta data intanto sul telefono', (fine, pg.evaluate(nota, SCHEDA)))
        pg.context.close()
    def scegli13(pg, giusta): b = pg.locator('.qz-opz-b:not([data-seq])'); t = b.all_inner_texts(); b.nth(next(i for i, x in enumerate(t) if ('Giusta' in x) == giusta)).click()
    for v in (False, True): prova('S13: annulla, ' + ('verifica' if v else 'scheda'), lambda: s13(v))
    br.close()
srv.shutdown()
print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); sys.exit(1 if err else 0)
