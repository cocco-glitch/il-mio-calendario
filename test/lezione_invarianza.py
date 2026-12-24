"""L-B (21/12/2026, ruolo A; decisione dell'utente del 20-21/12: la PWA è la bacheca offline dell'artefatto).
Una lezione creata in Claude resta IDENTICA nella PWA, con o senza chiave AI: concetti, pagine, testo per livello, domande
(q, opts, giusta, spieg, perche), varianti e rispiegazioni salvate non cambiano mai. Variabili solo la rispiegazione dopo un
errore (API gratuite, EFFIMERA: in memoria, mai salvata né sincronizzata, senza variante) e lo stato delle risposte
(pos, livello corrente, esiti, scelta, risposta, giudizio dei «Perché…?», inviati), che sta FUORI dall'impronta.
Impronta = sha-256 del contenuto canonico (testo per livello normalizzato: `metti` scambia testo e altri).
Chromium 360 px. PWA (dist/): nessuna rete (chiudi_rete), IA.testo/IA.chiedi contati e, nel caso «con AI», finti; Drive, PDF
e scheda simulati al confine. Claude (dist-artefatto/, rifatta qui): `sample` finto del visore. Due lezioni di due materie e due
lingue (statistica EN con il testo delle pagine, anatomia IT senza libro sul dispositivo).
Casi: PWA senza chiave · PWA con AI finta · errore → rispiega (1 chiamata, senza variante) · salvataggio · Stato.unisci con
la copia di Claude · riapertura → rispiega sparita · tasto «Lezione/Riprendi» visibile senza chiave · schermata vuota e lezione
che non c'è → «Da completare in Claude» senza chiamate AI · in Claude il comportamento non cambia (genera e ripara come prima)."""
import json, os, subprocess, time, hashlib
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url, MASCOTTE_SPENTA, attesa

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True)
srv, BASE = servi()
srvA, BASE_A = servi(os.path.join(RAD, 'dist-artefatto'))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

T = int(time.time() * 1000) - 3_600_000
STAT = ['A sampling distribution is the distribution of a statistic over all possible samples of the same size drawn from a population.',
        'The central limit theorem states that the sampling distribution of the mean approaches a normal distribution as sample size grows.',
        'The standard error is the standard deviation of the sampling distribution; it shrinks with the square root of the sample size.']
def D(q, giusta, opts, spieg='', **k):
    return dict(q=q, opts=opts, giusta=giusta, spieg=spieg, esiti=[], **k)
# lezione di statistica (EN) scritta in Claude: livello medio + semplice nella 1, una rispiegazione salvata in Claude nella 2, la 3 vuota
LZ_EN = dict(id='', type='lezione', v=1, fileId='lib-inv-en', pagine=[1, 2, 3], titolo='Distribuzioni', livello='media', pos=0, modello='claude',
  schermate=[
    dict(concetto='Sampling distribution', pagine=[1], testo='Una distribuzione campionaria descrive come varia una statistica tra i campioni [p. 1].', livello='media', modello='Claude · Standard',
         altri={'breve': {'testo': 'In breve: una statistica cambia da campione a campione [p. 1].', 'modello': 'Claude · Standard'}},
         domande=[D('Che cos\'è una distribuzione campionaria?', 'Di una statistica tra i campioni', ['Dei dati di un campione', 'Di una statistica tra i campioni', 'Della popolazione', 'Di un campione grande'], 'Definizione [p. 1].'),
                  dict(q='Perché i campioni devono avere la stessa dimensione?', giusta='Perché la variabilità della statistica dipende da n [p. 1].', perche=True, esiti=[])]),
    dict(concetto='Central limit theorem', pagine=[2, 3], testo='La media dei campioni tende a una normale [p. 2].\n\nL\'errore standard cala con la radice di n [p. 3].', livello='media',
         domande=[D('Cosa dice il teorema del limite centrale?', 'La media dei campioni tende a una normale', ['La varianza cresce con n', 'La media dei campioni tende a una normale', 'Ogni campione è normale', 'Nulla sulla media'], 'Teorema [p. 2].'),
                  D('L\'errore standard al crescere di n…', 'cala', ['cresce', 'cala', 'resta uguale', 'si annulla'], 'Radice di n [p. 3].', ripara='Già rispiegato in Claude [p. 3].', rmod='Claude · Avanzato'),
                  D('Variante: con n più grande l\'errore standard…', 'diminuisce', ['aumenta', 'diminuisce', 'non cambia', 'raddoppia'], 'Radice di n [p. 3].', variante=True)]),
    dict(concetto='Standard error', pagine=[3], testo='', livello='media', domande=[])])
# lezione di anatomia (IT) scritta in Claude, libro senza testo sul dispositivo
LZ_IT = dict(id='', type='lezione', v=1, fileId='lib-inv-it', pagine=[40, 41], titolo='Plesso brachiale', livello='media', pos=0,
  schermate=[dict(concetto='Origine del plesso', pagine=[40], testo='Il plesso brachiale nasce dalle radici da C5 a T1 [p. 40].', livello='media',
                  domande=[D('Da quali radici nasce il plesso brachiale?', 'C5-T1', ['C1-C4', 'C5-T1', 'T2-T6', 'L1-L4'], 'Radici [p. 40].')]),
             dict(concetto='Fasci', pagine=[41], testo='I tre fasci circondano l\'arteria ascellare [p. 41].', livello='media', domande=[])])

# contenuto canonico: FUORI pos, livello corrente, esiti, scelta, risposta, giudizio, inviati (stato dello studente)
IMPRONTA = """async id => { const r = Stato.rec.get(id); if (!r) return null;
  const tl = s => { const t = {}; if (s.testo) t[s.livello] = [s.testo, s.modello || ''];
    for (const [k, v] of Object.entries(s.altri || {})) if (v && v.testo && !t[k]) t[k] = [v.testo, v.modello || ''];
    return Object.keys(t).sort().map(k => [k, t[k]]); };
  const c = [r.id, r.fileId, r.pagine, r.titolo, r.schermate.map(s => [s.concetto, s.pagine, tl(s),
    s.domande.map(d => [d.q, d.opts || null, d.giusta, d.spieg || '', !!d.perche, !!d.variante, d.ripara || '', d.rmod || '', !!d.nonConta])])];
  const b = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(JSON.stringify(c)));
  return [...new Uint8Array(b)].map(x => x.toString(16).padStart(2, '0')).join(''); }"""
METTI = "([r, t]) => { Stato.salva(JSON.parse(JSON.stringify(r)), true); Stato.rec.get(r.id).updatedAt = t; }"
PRENDI = "id => JSON.parse(JSON.stringify(Stato.rec.get(id) || null))"
# IA contata; con `finta` risponde: rispiegazione (con una variante che la PWA deve ignorare) e giudizio del «Perché…?»
CONTA = """finta => { window.__ia = []; if (!window.__iaV) window.__iaV = { t: IA.testo, c: IA.chiedi };
  const rip = 'Pensa a 30 lanci di dado: le medie si stringono [p. 3].\\n\\n===\\n' + JSON.stringify({ q: 'VARIANTE PWA?', opts: ['a', 'b', 'c', 'd'], giusta: 'a', spieg: 'x [p. 3].' });
  IA.testo = async (m, r, o = {}) => { const p = JSON.stringify(m); window.__ia.push(p); if (!finta) return __iaV.t(m, r, o);
    if (o.onText) o.onText({ text: rip.slice(0, 30), delta: '' }); return { testo: rip, modello: 'groq-finto' }; };
  IA.chiedi = async (m, r, o = {}) => { const p = JSON.stringify(m); window.__ia.push(p); if (!finta) return __iaV.c(m, r, o);
    if (p.includes('Valuta la risposta')) return { j: { ok: false, commento: 'Manca il ruolo di n.' }, modello: 'groq-finto' };
    throw Error('chiamata inattesa'); }; }"""
LIBRI = """s => Promise.all([
  Stato.salva({ id: 'lib-inv-en', type: 'libro', updatedAt: 0, nome: 'Statistics sample', materia: 'Statistics', fonte: 'auto', mappa: null,
    pdf: [{ nome: 'stat.pdf', id: 'locale-inven', versione: 'v1', pagine: 3 }] }, true), TestoPdf.inCache('bib:locale-inven', 'eol', s),
  Stato.salva({ id: 'lib-inv-it', type: 'libro', updatedAt: 0, nome: 'Anatomia', materia: 'Anatomia', fonte: 'auto', mappa: null,
    pdf: [{ nome: 'anat.pdf', id: 'pdf-assente', versione: 'v1', pagine: 60 }] }, true)])"""
CHIUDI = "() => [...document.querySelectorAll('dialog.visore')].forEach(d => d.querySelector('.visore-testa .btn-testo')?.click())"
POS = "() => document.querySelector('.lz-pos')?.textContent || ''"
TESTO = "() => document.querySelector('.lz .lz-testo')?.innerText || ''"
DOM = "() => document.querySelector('.lz-dom')?.innerText || ''"
n_ia = lambda pg: pg.evaluate("() => window.__ia.length")
def chiudi(pg):
    pg.evaluate(CHIUDI); pg.evaluate("() => document.querySelectorAll('dialog[open]').forEach(d => d.close())")
    pg.wait_for_function("() => !document.querySelector('dialog.visore[open]')")

def apri(pg, lib, pag):
    pg.evaluate("([l, p]) => { Lezione.apri(l, p); }", [lib, pag])
    pg.wait_for_function("() => !!document.querySelector('.lz-pos')?.textContent || /Da completare in Claude|Non riesco/.test(document.body.innerText)", timeout=10000)
def avanti(pg, n):
    pg.locator('.lz-nav .btn', has_text='Avanti').click()
    pg.wait_for_function("n => new RegExp('Concetto ' + n + ' di').test(document.querySelector('.lz-pos').textContent)", arg=n, timeout=8000)
def sbaglia(pg, q):
    box = pg.locator('.lz-dom .lz-q', has_text=q).first
    box.locator('.qz-opz-b').first.wait_for()
    for b in box.locator('.qz-opz-b').all():   # la prima opzione sbagliata (l'ordine è quello salvato)
        t = b.locator('span').nth(1).inner_text()
        if t not in GIUSTE: b.click(); return
GIUSTE = {d['giusta'] for l in (LZ_EN, LZ_IT) for s in l['schermate'] for d in s['domande']}

with sync_playwright() as p:
    br = p.chromium.launch()
    # ======================= PWA =======================
    ctx = br.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    chiudi_rete(ctx, forza=True); ctx.add_init_script(MASCOTTE_SPENTA)
    pg = ctx.new_page(); perr = []; pg.on('pageerror', lambda e: perr.append(str(e)))
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => { ['imc-groq-chiave', 'imc-gemini-chiave'].forEach(k => localStorage.removeItem(k)); document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove()); }")
    ok(not pg.evaluate("() => IN_ARTEFATTO || IA.unaChiave"), 'PWA senza chiave AI')
    pg.evaluate(LIBRI, STAT)
    pg.evaluate("() => caricaChunk('lezione.js', () => typeof Lezione !== 'undefined')")
    for l in (LZ_EN, LZ_IT): l['id'] = pg.evaluate("([f, p]) => Lezione.idDi(f, p)", [l['fileId'], l['pagine']])   # come in Claude: id da fonte + pagine
    EN, IT = LZ_EN['id'], LZ_IT['id']
    pg.evaluate(METTI, [LZ_EN, T]); pg.evaluate(METTI, [LZ_IT, T])
    pg.evaluate(CONTA, False)
    H_EN, H_IT = pg.evaluate(IMPRONTA, EN), pg.evaluate(IMPRONTA, IT)
    ok(len(H_EN or '') == 64 and len(H_IT or '') == 64, 'impronte sha-256 delle due lezioni di Claude (%s…, %s…)' % ((H_EN or '')[:8], (H_IT or '')[:8]))

    # ---- 1. senza chiave: si legge tutto, livelli salvati, schermata vuota «Da completare in Claude», 0 chiamate ----
    apri(pg, 'lib-inv-en', [1, 2, 3])
    ok('Concetto 1 di 3' in pg.evaluate(POS) and 'varia una statistica' in pg.evaluate(TESTO), '1 senza chiave: la lezione di Claude si apre sulla schermata 1 (%r)' % pg.evaluate("() => document.querySelector('dialog.visore')?.innerText.slice(0, 160)"))
    pg.locator('.lz-livelli button', has_text='Semplice').click()
    ok(attesa(lambda: pg.wait_for_function("() => /In breve/.test(document.querySelector('.lz .lz-testo').innerText)", timeout=4000)), '1 livello Semplice dal testo già salvato (altri)')
    pg.locator('.lz-livelli button', has_text='Dettagliato').click()
    ok(attesa(lambda: pg.wait_for_function("() => /Da completare in Claude/.test(document.querySelector('.lz .lz-testo').innerText)", timeout=4000)),
       '1 livello mai scritto → «Da completare in Claude» (%r)' % pg.evaluate(TESTO)[:90])
    pg.locator('.lz-livelli button', has_text='Medio').click()
    pg.wait_for_function("() => /varia una statistica/.test(document.querySelector('.lz .lz-testo').innerText)", timeout=4000)
    sbaglia(pg, 'distribuzione campionaria')
    pg.wait_for_selector('.lz-dom .qz-verdetto.ko')
    ok(pg.locator('.lz-dom .lz-ripara').count() == 0, '1 errore senza chiave: niente rispiegazione (nessuna AI), resta la spiegazione salvata')
    avanti(pg, 2)
    ok('Già rispiegato in Claude' not in pg.evaluate(DOM) and 'Variante' in pg.evaluate(DOM), '2 schermata 2: la variante di Claude c\'è')
    avanti(pg, 3)
    ok(attesa(lambda: pg.wait_for_function("() => /Da completare in Claude/.test(document.querySelector('.lz .lz-testo').innerText)", timeout=5000)),
       '1 schermata vuota → «Da completare in Claude» (%r)' % pg.evaluate(TESTO)[:90])
    ok('Da completare in Claude' in pg.evaluate(DOM) or pg.locator('.lz-dom .lz-q').count() == 0, '1 schermata vuota: domande non generate')
    ok(pg.locator('.lz .lz-testo button', has_text='Prova di nuovo').count() == 0, '1 nessun «Prova di nuovo» che chiamerebbe l\'AI')
    ok(n_ia(pg) == 0, '1 PWA senza chiave: 0 chiamate AI (dividi, spiega, domande, opzioni) (%d)' % n_ia(pg))
    chiudi(pg)
    ok(pg.evaluate(IMPRONTA, EN) == H_EN, '1 dopo livelli, risposte e navigazione l\'impronta non cambia')
    r = pg.evaluate(PRENDI, EN)
    ok(r['schermate'][0]['domande'][0].get('esiti') == [0] and r['pos'] == 2, 'salvataggio: lo stato (esiti, pos) si salva')
    # lezione senza libro sul dispositivo (IT): si legge
    apri(pg, 'lib-inv-it', [40, 41])
    ok('C5 a T1' in pg.evaluate(TESTO), '1 lezione IT senza libro sul dispositivo: si legge la schermata di Claude')
    avanti(pg, 2)
    ok(attesa(lambda: pg.wait_for_function("() => /Da completare in Claude/.test(document.querySelector('.lz-dom').innerText)", timeout=5000)),
       '1 schermata con testo ma senza domande → verifica «Da completare in Claude» (%r)' % pg.evaluate(DOM)[:80])
    chiudi(pg)
    ok(pg.evaluate(IMPRONTA, IT) == H_IT and n_ia(pg) == 0, '1 IT: impronta uguale, 0 chiamate')
    # lezione che non c'è: niente record nuovo, niente chiamate
    apri(pg, 'lib-inv-en', [2, 3])
    ok('Da completare in Claude' in pg.evaluate("() => document.body.innerText") and pg.locator('dialog.visore[open]').count() == 0, '1 lezione mai creata in Claude → «Da completare in Claude»')
    ok(pg.evaluate("() => Lezione.tutte().length") == 2 and n_ia(pg) == 0, '1 la PWA non crea lezioni dal libro (nessun record nuovo, 0 chiamate)')
    chiudi(pg)

    # ---- 2. con AI finta: errore → rispiega effimera, 1 chiamata, niente variante; «Perché…?» giudicato e salvato ----
    pg.evaluate("() => localStorage.setItem('imc-groq-chiave', 'gsk_finta')"); pg.evaluate(CONTA, True)
    ok(pg.evaluate("() => IA.unaChiave"), '2 PWA con una chiave (AI finta)')
    pg.evaluate("() => { const r = Stato.rec.get(" + json.dumps(EN) + "); r.pos = 1; }")
    apri(pg, 'lib-inv-en', [1, 2, 3]); pg.wait_for_function("() => !!document.querySelector('.lz-pos')?.textContent")   # 24/12: apri() si accontenta anche di «Da completare in Claude», che qui può essere rimasto dal passo 1
    ok('Concetto 2 di 3' in pg.evaluate(POS), '2 riapre dove era (stato)')
    sbaglia(pg, 'teorema del limite')
    ok(attesa(lambda: pg.wait_for_function("() => /30 lanci/.test(document.querySelector('.lz-dom .lz-ripara')?.innerText || '')", timeout=5000)),
       '2 errore → Wind rispiega subito (testo dell\'AI a schermo)')
    rip = [c for c in pg.evaluate("() => window.__ia") if 'ha sbagliato' in c]
    ok(len(rip) == 1, '2 una sola chiamata di rispiegazione (%d)' % len(rip))
    ok(rip and '===' not in rip[0] and 'variante' not in rip[0].lower(), '2 prompt senza la parte «variante»')
    ok(rip and 'CARATTERE DI WIND' in rip[0], '2 prompt con il carattere di Wind')
    ok(rip and 'central limit theorem' in rip[0].lower(), '2 prompt con le pagine del concetto (testo del libro sul dispositivo)')
    ok('VARIANTE PWA' not in pg.evaluate(DOM), '2 la variante proposta dall\'AI non entra nella lezione')
    ok(n_ia(pg) == 1, '2 nessun\'altra chiamata (spiega, domande, opzioni) (%d)' % n_ia(pg))
    r = pg.evaluate(PRENDI, EN); d0 = r['schermate'][1]['domande'][0]
    ok('ripara' not in d0 and 'rmod' not in d0 and len(r['schermate'][1]['domande']) == 3, '2 rispiegazione NON salvata (niente ripara/rmod, niente variante nel record)')
    ok(d0.get('esiti') == [0], '2 l\'esito della risposta sì')
    ok(pg.evaluate(IMPRONTA, EN) == H_EN, '2 impronta invariata dopo la rispiegazione')
    # «Perché…?» sulla schermata 1 (giudicato: stato della risposta, salvato, fuori dall'impronta)
    pg.locator('.lz-nav .btn', has_text='Indietro').click()
    pg.wait_for_function("() => /Concetto 1 di 3/.test(document.querySelector('.lz-pos').textContent)")
    pg.locator('.lz-dom textarea').fill('Perché cambia la variabilità.')
    pg.locator('.lz-dom .lz-q.qz-elabora .btn', has_text='Controlla').click()
    ok(attesa(lambda: pg.wait_for_function("() => /Manca il ruolo di n/.test(document.querySelector('.lz-dom').innerText)", timeout=5000)), '2 «Perché…?» giudicato dall\'AI')
    r = pg.evaluate(PRENDI, EN); dp = r['schermate'][0]['domande'][1]
    ok(dp.get('giudizio') == 'Manca il ruolo di n.' and dp.get('risposta') and dp.get('esiti') == [0], '2 giudizio salvato come stato della risposta')
    ok(pg.evaluate(IMPRONTA, EN) == H_EN, '2 impronta invariata col giudizio')
    # la rispiegazione già fatta resta finché la lezione è aperta
    avanti(pg, 2)
    ok('30 lanci' in pg.evaluate(DOM), '2 tornando alla schermata 2 la rispiegazione è ancora lì (in memoria)')
    chiudi(pg)

    # ---- 3. Stato.unisci con la copia di Claude (più nuova) ----
    remota = json.loads(json.dumps(LZ_EN)); remota['updatedAt'] = int(time.time() * 1000) + 60_000; remota['pos'] = 0
    pg.evaluate("rs => Stato.unisci(JSON.parse(JSON.stringify(rs)))", [remota])
    r = pg.evaluate(PRENDI, EN); d0 = r['schermate'][1]['domande'][0]
    ok(pg.evaluate(IMPRONTA, EN) == H_EN, '3 Stato.unisci con la copia di Claude: impronta invariata')
    ok('ripara' not in d0 and d0.get('esiti') == [0] and r['schermate'][0]['domande'][1].get('giudizio'), '3 dopo l\'unione: esiti e giudizio della PWA restano, nessuna rispiegazione nel record')

    # ---- 4. riapertura: la rispiegazione effimera è sparita ----
    pg.evaluate("() => { Stato.rec.get(" + json.dumps(EN) + ").pos = 1; }")
    apri(pg, 'lib-inv-en', [1, 2, 3])
    pg.wait_for_selector('.lz-dom .lz-q')
    ok('30 lanci' not in pg.evaluate(DOM) and pg.locator('.lz-dom .lz-ripara button', has_text='Rispiegamelo').count() >= 1,
       '4 riaperta: la rispiegazione non c\'è più, resta «Rispiegamelo»')
    k = n_ia(pg); sbaglia(pg, 'errore standard al crescere')
    ok(attesa(lambda: pg.locator('.lz-dom .lz-ripara', has_text='Già rispiegato in Claude').wait_for(timeout=4000)) and n_ia(pg) == k,
       '4 la rispiegazione salvata in Claude si mostra all\'errore, senza chiamate')
    chiudi(pg)
    ok(pg.evaluate(IMPRONTA, EN) == H_EN and pg.evaluate(IMPRONTA, IT) == H_IT, '4 impronte finali uguali a quelle di Claude')

    # ---- 5. tasto «Lezione con Wind / Riprendi» in «Studia», anche senza chiave ----
    pg.evaluate("() => { localStorage.removeItem('imc-groq-chiave'); window.__ia = []; }")
    ok(not pg.evaluate("() => IA.unaChiave"), '5 di nuovo senza chiave')
    MOD = '2026-12-01T10:00:00.000Z'
    NOME = 'testo-pdfP-' + hashlib.sha256(MOD.encode()).hexdigest()[:8] + '.json'
    TXT = json.dumps({'formato': 'imc-testo-1', 'id': 'pdfP', 'modificato': MOD, 'parte': 0, 'parti': 1, 'da': 0, 'pagine': STAT})
    sk = 'C-3.1.1-1'
    ok(pg.evaluate("sk => !!trovaScheda(sk)", sk), '5 la scheda di Studio del corso di prova c\'è')
    lib = pg.evaluate("""async ([sk, nome, testo, mod]) => { await caricaFontiStudio(); await caricaFontiDrive();
      window.__f = { files: [{ id: 'pdfP', name: 'Prova.pdf', modifiedTime: mod }, { id: 't1', name: nome, testo }] };
      Drive.cerca = async t => __f.files.filter(f => f.name.startsWith(t));
      Drive.scaricaTesto = async id => __f.files.find(f => f.id === id).testo;
      Drive.api = async (p, o) => { const t = /name contains '([^']*)'/.exec(o.query.q)[1]; return { files: __f.files.filter(f => f.name.includes(t)) }; };
      PdfCache.prendi = async () => { throw new Error('Drive non ha restituito il contenuto del file'); };
      Banca.scheda = async () => ({ domande: [], immagini: {}, fonte: 'banca', focus: '' });
      const t = trovaScheda(sk), mat = t.pk.materie.find(x => x.m === t.m).nome, id = FontiStudio.idLibro(mat, 'Prova');
      Stato.salva({ id, type: 'libro', updatedAt: 0, nome: 'Prova', materia: mat, fonte: 'auto', mappa: null,
        pdf: [{ nome: 'Prova.pdf', id: 'pdfP', versione: 'b'.repeat(64), pagine: 3, driveModificato: mod }] }, true); return id; }""", [sk, NOME, TXT, MOD])
    if lib:
        pg.evaluate("([sk, lib]) => { const t = trovaScheda(sk); FontiStudioUI.apri(t.pk, t.m, t.micro, t.s, { libro: lib }); }", [sk, lib])
        pg.get_by_label('Intervalli di pagine del PDF', exact=True).fill('1-2')
        pg.get_by_role('button', name='Controlla queste pagine', exact=True).click()
        pg.get_by_role('button', name='Conferma queste pagine', exact=True).click()
        pg.wait_for_function("() => !!document.querySelector('.fonti-contesto .lz-entra')", timeout=8000)
        tasto = pg.locator('.fonti-contesto .lz-entra')
        ok(not tasto.is_visible(), '5 senza lezione e senza chiave: nessun tasto (la PWA non crea lezioni)')
        ns = pg.evaluate("([sk, lib]) => { const l = Stato.prendi(lib), s = trovaScheda(sk).s; return numeriLibro(l, FontiStudio.risolvi(l, { chiave: s.id, titolo: s.titolo }).intervalli); }", [sk, lib])
        lz2 = json.loads(json.dumps(LZ_IT)); lz2.update(id=pg.evaluate("([f, p]) => Lezione.idDi(f, p)", [lib, ns]), fileId=lib, pagine=ns, pos=1)
        pg.evaluate(METTI, [lz2, T])
        chiudi(pg)
        pg.evaluate("([sk, lib]) => { const t = trovaScheda(sk); FontiStudioUI.apri(t.pk, t.m, t.micro, t.s, { libro: lib }); }", [sk, lib])
        ok(attesa(lambda: pg.wait_for_function("() => { const b = document.querySelector('.fonti-contesto .lz-entra'); return b && !b.hidden && b.offsetWidth > 0 && b.textContent.trim() === 'Riprendi la lezione · 2 di 2'; }", timeout=8000)),
           '5 con la lezione di Claude e senza chiave: «Riprendi la lezione · 2 di 2» visibile')
        tasto.click()
        ok(attesa(lambda: pg.wait_for_function("() => /Concetto 2 di 2/.test(document.querySelector('.lz-pos')?.textContent || '')", timeout=8000)), '5 il tocco apre la lezione salvata')
        pg.evaluate(CHIUDI)
    ok(n_ia(pg) == 0, '5 0 chiamate AI')
    ok(not perr, 'PWA: nessun errore JS (%s)' % perr[:2])
    ctx.close()

    # ======================= CLAUDE: comportamento invariato =======================
    SAMPLE = """window.__chiamate = []; window.claude = { use: async c => c !== 'sample' ? null : async (turni, o) => {
      const p = JSON.stringify(turni); window.__chiamate.push(p); let t;
      if (p.includes('ha sbagliato')) t = 'Rispiego con un dado [p. 3].\\n\\n===\\n' + JSON.stringify({ q: 'VARIANTE CLAUDE?', opts: ['uno', 'due', 'tre', 'quattro'], giusta: 'uno', spieg: 'x [p. 3].' });
      else if (p.includes('domande di verifica')) t = JSON.stringify({ domande: [{ q: 'Che cos\\'è l\\'errore standard?', opts: ['Una media', 'La deviazione standard della distribuzione campionaria', 'Un campione', 'Una varianza'], giusta: 'La deviazione standard della distribuzione campionaria', spieg: 'Definizione [p. 3].' }] });
      else t = 'L\\'errore standard è la deviazione standard della distribuzione campionaria [p. 3].';
      return { text: t, modelTierApplied: o.modelTier, modelApplied: null }; } };"""
    ctx = br.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    ctx.add_init_script(SAMPLE); ctx.add_init_script(MASCOTTE_SPENTA)
    pg = ctx.new_page(); perr = []; pg.on('pageerror', lambda e: perr.append(str(e)))
    pg.goto(BASE_A + 'index.html'); pg.wait_for_selector('.tabbar'); pg.wait_for_function("() => IN_ARTEFATTO")
    pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
    pg.evaluate(LIBRI, STAT); pg.evaluate(METTI, [LZ_EN, T])
    pg.evaluate("() => caricaChunk('lezione.js', () => typeof Lezione !== 'undefined')")
    ok(pg.evaluate(IMPRONTA, EN) == H_EN, 'Claude: stessa impronta di partenza')
    pg.evaluate("() => { Stato.rec.get(" + json.dumps(EN) + ").pos = 2; }")
    apri(pg, 'lib-inv-en', [1, 2, 3])
    ok(attesa(lambda: pg.wait_for_function("() => /deviazione standard/.test(document.querySelector('.lz .lz-testo')?.innerText || '')", timeout=8000)), 'Claude: la schermata vuota si scrive (genera)')
    ok(attesa(lambda: pg.wait_for_function("() => /Che cos'è l'errore standard/.test(document.querySelector('.lz-dom')?.innerText || '')", timeout=8000)), 'Claude: le domande si scrivono (generaDomande)')
    pg.locator('.lz-nav .btn', has_text='Indietro').click()
    pg.wait_for_function("() => /Concetto 2 di 3/.test(document.querySelector('.lz-pos').textContent)")
    sbaglia(pg, 'teorema del limite')
    ok(attesa(lambda: pg.wait_for_function("() => /VARIANTE CLAUDE/.test(document.querySelector('.lz-dom').innerText)", timeout=8000)), 'Claude: dopo l\'errore la variante entra come prima')
    pg.wait_for_function("id => (Stato.rec.get(id).schermate[1].domande[0].ripara || '').length > 0", arg=EN)
    r = pg.evaluate(PRENDI, EN); d0 = r['schermate'][1]['domande'][0]
    ok(d0.get('ripara', '').startswith('Rispiego con un dado') and len(r['schermate'][1]['domande']) == 4, 'Claude: la rispiegazione e la variante si salvano come prima')
    ok(pg.evaluate(IMPRONTA, EN) != H_EN, 'Claude: la lezione si completa (impronta nuova, come prima di L-B)')
    ok(not perr, 'Claude: nessun errore JS (%s)' % perr[:2])
    br.close()
srv.shutdown(); srvA.shutdown()
print('\n%d errori' % len(err) if err else '\nTUTTO OK')
raise SystemExit(1 if err else 0)
