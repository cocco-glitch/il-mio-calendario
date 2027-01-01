"""N92 (31/12/2026, schizzo approvato dall'utente): la schermata di un argomento è una scala da L1 a L4 (07-ramiargomento.ts, pezzo argomento-rami.js).
- G1 il titolo è solo il nome, il livello sta nella riga piccola («L1–L4»), anche con «(1/2)» e in inglese; una sola forma della materia; Google Calendar tiene i titoli di prima;
- G2 niente ancora: quattro livelli coi loro strumenti, un pulsante solo; toccando solo quello si arriva in fondo: lezione, appunto, flashcard, casi, ragionamento, «Segna fatto»;
- G3 le spunte sono quelle di «Ricalcola», livello per livello; aprire non scrive niente; G4 L3 e L4 contano solo le domande del loro livello, e senza livello L4 non dà numeri;
- G5 un livello solo: il giorno degli altri accanto; «Senza mappe e carte»: L2 facoltativo; ripasso: le domande in cima; corso a schede e pezzi mancanti: una schermata comunque;
- G6 il titolo scorre via con la pagina, lungo e corto, e si torna indietro col gesto, col tasto del dispositivo e con la freccia, dove si era;
- G7 in orizzontale la scala sta accanto alla giornata, all'altezza di ciò che si vede, senza uno scorrimento suo; girando si resta sull'argomento e al suo punto; telefono girato e iPad in verticale: schermata intera;
- G8 44 px, niente fuori schermo né tagliato, un solo pulsante pieno, sopra la barra; a metà si vede che sotto continua. Rete chiusa, dati finti."""
from playwright.sync_api import sync_playwright
import os, re
from comune import artefatto, servi, ruolo_url, chiudi_rete, attesa
from comune_ricalcola import CREA
from comune_rami import Raccolta, con_lato
srv, BASE = servi(); err = []; FOTO = os.environ.get('ARG_FOTO')
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else ' -> %s' % (d,)))
    if not c: err.append(m)
LUNGO = 'Termodinamica ed energia libera: entalpia, entropia e spontaneità delle reazioni chimiche in soluzione acquosa'
# U1 breve (L1–L4 in una voce), U2 in due parti, U3 un livello al giorno, U4 titolo lunghissimo, U5 inglese, R = ripasso di U1; poi `n` voci in tutto
PIANO = """async ([n, taglio]) => { const p = JSON.parse(JSON.stringify(P())), q = ymd(oggi()), N = ['', 'Comprensione', 'Elaborazione', 'Applicazione', 'Transfer'], g = i => ymd(piuGiorni(oggi(), i)), pid = p.id.replace(/^ai-/, '');
  const v = (u, t, a, b, ora, parte) => ({ k: 'BIO~' + pid + '~' + u + '~L' + a + (parte ? '-' + parte : ''), uid: u, t: t + ' · L' + a + (b > a ? '–L' + b : '') + ' ' + N[a] + (b > a ? ' → ' + N[b] : '') + (parte ? ' (' + parte + '/2)' : ''), livelloCognitivo: a, ...(b > a ? { livelloFino: b } : {}), min: 75, ora, sorgenteRef: { fileId: 'drv-lx', nomeFile: 'Biologia.pdf', pagine: [118, 119, 131] } });
  Stato.salva({ id: 'l-x', type: 'libro', updatedAt: 0, nome: 'Biologia generale', materia: 'Biologia', fonte: 'auto', mappa: null, pdf: [{ id: 'drv-lx', nome: 'Biologia.pdf', pagine: 200 }] });
  const T = { U1: 'Glicolisi', U2: 'Ciclo di Krebs', U3: 'Principi di energetica', U4: %r, U5: 'Supply and demand' }, U0 = p.unita[0];
  p.unita = Object.entries(T).map(([uid, titolo]) => ({ ...U0, uid, titolo })); for (let i = 6; i <= n; i++) p.unita.push({ ...U0, uid: 'U' + i, titolo: 'Argomento ' + i });
  const d0 = [v('U1', T.U1, 1, 4, '09:00'), v('U2', T.U2, 1, 4, '10:15', 1), v('U3', T.U3, 2, 2, '11:30'), v('U4', T.U4, 1, 4, '13:00'), v('U5', T.U5, 1, 3, '14:15'), { k: 'BIO~' + pid + '~U1~R2', uid: 'U1', t: '🔁 Ripasso 2 · ' + T.U1, livelloCognitivo: 1, isRipassoFSRS: true, min: 5, ora: '15:30' }];
  for (let i = 6; i <= n - 1; i++) d0.push(v('U' + i, 'Argomento ' + i, 1, 4, String(15 + Math.floor(i / 6)).padStart(2, '0') + ':' + String((i %% 6) * 9).padStart(2, '0')));
  p.vincoliAI = { ...p.vincoliAI, taglio: taglio ? { strumenti: 1 } : undefined }; if (!taglio) delete p.vincoliAI.taglio;
  p.giorni = [{ ...p.giorni[0], data: g(-1), voci: [v('U3', T.U3, 1, 1, '09:00')] }, { ...p.giorni[0], data: q, voci: d0 }, { ...p.giorni[0], data: g(2), voci: [v('U3', T.U3, 3, 3, '09:00')] }, { ...p.giorni[0], data: g(9), voci: [v('U3', T.U3, 4, 4, '09:00')] }];
  PianiAI.salvaPiano(p); await Stato.scritto(); return p.giorni[1].voci.length; }""" % LUNGO
AIUTI = """() => { const s = r => Stato.salva({ updatedAt: 0, ...r }, true); window.K = (u, l = 1) => P().giorni.flatMap(g => g.voci).find(v => v.uid === u && !v.isRipassoFSRS && v.livelloCognitivo === l).k;
  window.fine = (u, n = 8) => lez(u, n, n - 1, 'lz-' + u, K(u)); window.app = (u, testo = 'La glicolisi in parole mie') => s({ id: 'ap-' + u, type: 'appunto', titolo: 'Appunto ' + u, testo, sub: K(u), subMano: 1, updatedAt: Date.now() });
  // quiz: `liv` = il livello di ogni domanda (0 = non detto), `date` = quante risposte, `sba` = quante sbagliate e da rifare
  window.qz = (u, liv, date = 0, sba = 0) => { const id = 'qc-' + u; s({ id, type: 'qcreato', titolo: 'Quiz ' + u, argomento: 'x', materia: 'Biologia', creato: new Date().toISOString(), pianoId: P().id, voceId: K(u), uid: u, domande: liv.map((b, i) => ({ id: id + '-' + i, sk: id, t: 'mcq', c: 'T', d: 'Domanda ' + i + '?', o: ['Giusta', 'B', 'C', 'D', 'E'], r: 0, e: 'Perché.', ...(b ? { bloomLevel: b } : {}) })) });
    for (let i = 0; i < date; i++) s({ id: 'sq-' + id + '-' + i, type: 'statq', sk: id, n: 1, ok: i < sba ? 0 : 1, esito: i >= sba, ultima: ymd(oggi()) }); };
  window.via = u => { for (const r of Stato.esporta()) if (new RegExp('^(lz|ap|qc|sq-qc|ca|mem-cr-ca|mp)-?' + u + '($|-|\\\\d)').test(r.id) || r.id === 'step-' + K(u)) Stato.elimina(r.id); };
  window.apriA = async k => { vai('oggi'); RamiPezzi.metti('studio', []); vaiStudio('piano'); RamiPezzi.metti('studio', []); UI.pianoScorso = true; vai('studio'); }; }"""
MALE = con_lato("""() => { const m = document.querySelector('main'), v = e => { const b = e.getBoundingClientRect(); return b.width && b.height ? b : null; }, o = [], z = +imp().scala || 1;
  for (const e of m.querySelectorAll('.rm-sc button, .rm > .testata button')) { const b = v(e); if (b && (b.width < 43.5 || b.height < 43.5)) o.push('piccolo ' + (e.getAttribute('aria-label') || e.innerText).slice(0, 30) + ' ' + Math.round(b.width) + 'x' + Math.round(b.height)); }
  for (const e of m.querySelectorAll('.rm-sc *, .rm > .testata *')) { const b = v(e); if (b && !e.closest('.solo-lettori') && (b.right > innerWidth + 1 || b.left < -1)) o.push('fuori ' + e.className + ' ' + e.textContent.slice(0, 20)); }
  for (const e of m.querySelectorAll('.rm-sc b, .rm-sc small, .rm-sc h2, .rm-sc h3, .rm > .testata h1')) if (e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).display !== 'inline') o.push('tagliato ' + e.textContent.slice(0, 30));
  const n = m.querySelectorAll('.rm-sc .btn').length; if (n > 1) o.push(n + ' pulsanti pieni'); return o; }""")
# la scala com'è scritta: per livello [numero, fatto, qui, giorno, [strumenti]]
SCALA = """() => [...document.querySelectorAll('.rm-sc .rm-li[data-l]')].map(e => [+e.dataset.l, e.classList.contains('si'), e.classList.contains('qui'), e.querySelector('h3 em')?.innerText || '', [...e.querySelectorAll('.rm-te')].map(t => t.innerText.replace(/\\s+/g, ' ').trim())])"""
with sync_playwright() as p:
    b = p.chromium.launch()
    def pagina(w=360, hh=780, n=6, taglio=False, senza='', tocco=False, base=''):
        ctx = b.new_context(bypass_csp=True, viewport={'width': w, 'height': hh}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce', has_touch=tocco); chiudi_rete(ctx, forza=True)
        g = ctx.new_page(); g.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); g.clock.install(time='2027-01-11T08:00:00+01:00'); g.goto(ruolo_url((base or BASE) + 'index.html', 'ospite')); g.wait_for_selector('.tabbar')
        g.evaluate(CREA, ['BIO', 'Biologia', 4, 30, {}, 'ai-r1']); g.evaluate("() => { Stato.salva({ id: 'mat-BIO', type: 'materia', codice: 'BIO', nome: 'Biologia', updatedAt: 0 }); }"); assert g.evaluate(PIANO, [n, taglio]) == n
        g.evaluate(AIUTI); g.evaluate("() => localStorage.setItem('imc-rami', '1')")
        if senza: g.route('**/' + senza + '*', lambda r: r.abort())
        g.evaluate("async () => { await caricaChunk('rami.js', () => typeof Rami !== 'undefined'); vai('studio'); }"); g.wait_for_selector('.rm-gg [data-v]'); return g
    TOCCA = "k => document.querySelector('.rm-gg [data-v=\"v|ai-r1|' + k + '\"]').click()"
    def apri(g, u, l=1, k=''):
        k = k or g.evaluate("([u, l]) => K(u, l)", [u, l]); g.evaluate("() => apriA()"); g.wait_for_selector('.rm-gg [data-v]'); g.evaluate(TOCCA, k)
        g.wait_for_function("k => document.querySelector('.rm-sc')?.dataset.v === 'v|ai-r1|' + k", arg=k); return g.evaluate(SCALA)
    btn = lambda g: [x.strip() for x in g.locator('.rm-sc .btn').all_inner_texts()]
    foto = lambda g, n: g.screenshot(path=FOTO + '/' + n + '.png') if FOTO else None

    # G1
    g = pagina(); t = g.evaluate("() => [...document.querySelectorAll('.rm-gg .rm-b')].map(e => [e.querySelector('b').innerText, e.querySelector('.rm-tx small').innerText])"); foto(g, 'giorno-360')
    ok(t[0] == ['Glicolisi', 'Biologia, L1–L4, 75\u00a0min'] and t[1] == ['Ciclo di Krebs (1/2)', 'Biologia, L1–L4, 75\u00a0min'] and t[2] == ['Principi di energetica', 'Biologia, elaborazione, 75\u00a0min'] and t[4] == ['Supply and demand', 'Biologia, L1–L3, 75\u00a0min'] and t[5][0] == 'Glicolisi' and t[5][1].startswith('Biologia, ripasso 2'), 'G1 titolo solo il nome, «L1–L4» nella riga piccola, una sola forma della materia', t)
    r = g.evaluate("() => { const x = P().giorni.flatMap(g => g.voci).find(v => v.uid === 'U1'); return Studio.nomeVoce(x); }"); ok(r.endswith('Glicolisi · L1–L4 Comprensione → Transfer'), 'G1 i titoli degli eventi su Google Calendar restano quelli di prima', r)

    # G2
    s = apri(g, 'U1'); foto(g, '1-niente'); ok([x[0] for x in s] == [1, 2, 3, 4] and not any(x[1] for x in s) and [x[2] for x in s] == [True, False, False, False] and g.inner_text('.testata h1') == 'Glicolisi' and len(btn(g)) == 1, 'G2 quattro livelli, nessuno fatto, un pulsante solo', [s, btn(g)])
    testi = ' '.join(y for x in s for y in x[4]); ok(all(x in testi for x in ('Con Wind, pagine 118–131', 'A parole tue, a libro chiuso', 'Dalle domande dell’appunto', 'Casi concreti da risolvere', 'Domande di ragionamento')) and [len(x[4]) for x in s] == [1, 2, 1, 1], 'G2 gli strumenti al loro livello, coi testi approvati', s)
    v = [btn(g)[0]]; passi = [("fine('U1')", 1), ("app('U1')", 2), ("carte('U1', 9, 9)", 2), ("qz('U1', [3, 3, 3, 3, 3, 3, 4, 4])", 3), ("qz('U1', [3, 3, 3, 3, 3, 3, 4, 4], 6)", 4), ("qz('U1', [3, 3, 3, 3, 3, 3, 4, 4], 8)", 4)]
    for js, _ in passi: g.evaluate("() => { " + js + "; }"); s = apri(g, 'U1'); v += btn(g)
    ok(v == ['Crea la lezione', 'Scrivi l’appunto', 'Crea le flashcard', 'Crea il quiz', 'Fai il quiz', 'Fai il quiz', 'Segna fatto'], 'G2 di gradino in gradino: %s' % v, v); foto(g, '3-tutto')
    n0 = g.evaluate("() => Studio.stepFatto(K('U1'), P())"); g.locator('.rm-sc .btn').click(); ok(not n0 and attesa(g.wait_for_function, "() => Studio.stepFatto(K('U1'), P()) && !document.querySelector('.rm-sc .btn') && document.querySelectorAll('.rm-li.si').length === 4", timeout=5000) and 'fatto' in g.inner_text('.rm-st'), 'G2 «Segna fatto»: quattro spunte e nessun pulsante', g.evaluate(SCALA)); foto(g, '3-fatto')

    # G3
    REGOLA = "async u => { const s = await AdattaPiano.svolto(P()); return [1, 2, 3, 4].map(n => (s.fatti[u + '~L' + n]?.quota || 0) >= 1); }"
    FERMO = "() => JSON.stringify(Stato.esporta().map(r => [r.id, r.updatedAt]).sort())"; diversi = []
    for u, js in (('U4', ''), ('U4', "fine('U4')"), ('U4', "carte('U4', 5, 5)"), ('U4', "carte('U4', 5, 3)"), ('U4', "qz('U4', [3, 3, 3, 3, 3, 4], 6)"), ('U4', "qz('U4', [3, 3, 3], 3)"), ('U4', "Studio.segnaStepAMano(K('U4'), P(), true)"), ('U4', "Studio.segnaStepAMano(K('U4'), P(), false)"), ('U3', "Studio.segnaStepAMano(K('U3', 1), P(), true)"), ('U3', "carte('U3', 4, 4)")):
        g.evaluate("async () => { " + js + "; await Stato.scritto(); }"); prima = g.evaluate(FERMO); s = apri(g, u, 2 if u == 'U3' else 1); dopo = g.evaluate(FERMO); a = g.evaluate(REGOLA, u)
        if [x[1] for x in s] != a or prima != dopo: diversi.append([u, js, [x[1] for x in s], a, prima == dopo])
    ok(not diversi, 'G3 dieci stati: le spunte sono quelle di «Ricalcola» e aprire non scrive niente', diversi)

    # G4
    q = lambda u, js: (g.evaluate("u => via(u)", u), g.evaluate("() => { fine('%s'); %s; }" % (u, js)), apri(g, u))[2]
    s = q('U5', "qz('U5', [1, 2, 3, 3, 3, 4, 4, 4, 4], 3)"); l3, l4 = s[2][4][0], s[3][4][0]; ok('5 domande, 2 da fare' in l3 and '4 domande, da fare' in l4, 'G4 L4 conta le sue, L3 tutte le altre: nessuna domanda fuori dalla scala', [l3, l4])
    for liv, a, c in (([1] * 6 + [2] * 3 + [3] * 3, 12, 0), ([0] * 6 + [1, 2, 3, 3, 4, 4], 10, 2), ([1] * 9 + [2] * 3 + [3] * 2 + [4] * 4, 14, 4)):
        s = q('U5', "qz('U5', %s)" % liv); l3, l4 = s[2][4][0], s[3][4][0]; ok('Quiz %d domande, da fare' % a == l3 and l4 == ('Quiz %d domande, da fare' % c if c else 'Quiz Le stesse domande di L3'), 'G4 %d domande coi livelli scritti: %d in L3, %d in L4' % (len(liv), a, c), [l3, l4])
    s = q('U5', "qz('U5', [0, 0, 0, 0, 0, 0], 2)"); l3, l4 = s[2][4][0], s[3][4][0]; ok('6 domande, 4 da fare' in l3 and l4 == 'Quiz Le stesse domande di L3', 'G4 livello mai detto (i quiz dell’app): L4 dice «Le stesse domande di L3», senza numeri', [l3, l4])
    s = q('U4', "qz('U4', [3, 4])"); l4 = s[3][4][0]; ok('1 domanda, da fare' in l4 and 'stesse' not in l4, 'G4 almeno una di L4: conta la sua, non «le stesse»', l4)
    s = q('U4', "0"); l4 = s[3][4][0]; ok(l4 == 'Quiz Domande di ragionamento Crea', 'G4 ancora nessuna domanda: «Domande di ragionamento», «Crea»', l4)
    g.evaluate("() => { Stato.salva({ ...imp(), scala: 1.3 }); applicaTema(); }"); s = q('U4', "qz('U4', [0, 0, 0])"); x = g.evaluate("() => { const e = [...document.querySelectorAll('.rm-li[data-l] small')].find(x => x.innerText.startsWith('Le stesse')), b = e?.getBoundingClientRect(); return e && [e.scrollWidth <= e.clientWidth + 1 || getComputedStyle(e).display === 'inline', b.right <= innerWidth && b.left >= 0, getComputedStyle(e).textOverflow]; }"); m = g.evaluate(MALE); g.evaluate("() => document.querySelector('main').scrollTop = 1e6"); foto(g, '14-stesse-360-13'); ok(x and x[0] and x[1] and not m, 'G4 360 px, testo 1,3: «Le stesse domande di L3» si legge intera', [x, m]); g.evaluate("() => { Stato.salva({ ...imp(), scala: 1 }); applicaTema(); }")
    # quiz importati: il livello c'è ma nessuna domanda è di L4. Prima la scala proponeva «Crea il quiz» anche a domande finite, e il foglio aveva solo quelle da rifare
    s = q('U4', "qz('U4', [3, 3, 2, 1])"); l4 = s[3][4][0]; ok(l4 == 'Quiz Le stesse domande di L3', 'G4 livelli scritti ma nessuna di L4: la riga apre le domande che ci sono e lo dice', l4)
    # L3 e L4 senza domande di L4: lo stesso insieme (D, 1/1). U3 ha un'attività sola per L3 e una sola per L4, quindi il pulsante pieno c'è in tutte e due
    g.evaluate("() => { window.__t = CreaQuiz.tentativo; window.__a = StudioNuovo.apri; CreaQuiz.tentativo = (r, d) => { window.__ids = d.map(x => x.id); }; StudioNuovo.apri = m => { window.__ap = m.id; }; }")
    def premi(u, n):
        g.evaluate("([u, n]) => { vai('oggi'); RamiPezzi.metti('studio', []); vai('studio'); window.__ids = null; RamiPezzi.vaiA(['v|' + P().id + '|' + K(u, n)]); }", [u, n]); g.wait_for_selector('.rm-sc .rm-li.qui[data-l="%d"] .btn' % n, timeout=8000); t = btn(g); g.locator('.rm-sc .btn').click(); return [t, g.evaluate("() => window.__ids")]
    for liv, attese in (([1, 3, 2, 3], [1, 3, 0, 2]), ([2, 1, 1], [0, 1, 2]), ([0, 0, 0], [0, 1, 2]), ([3, 4, 4], None)):
        g.evaluate("liv => { via('U3'); qz('U3', liv); }", liv); a3, a4 = premi('U3', 3), premi('U3', 4); idd = lambda v: ['qc-U3-%d' % x for x in v]
        ok(a3 == [['Fai il quiz'], idd(attese or [0])] and a4 == [['Fai il quiz'], idd(attese or [1, 2])], 'G4 livelli %s: %s' % (liv, 'L3 e L4 aprono le stesse domande' if attese else 'ognuno le sue'), [a3, a4])
    g.evaluate("() => via('U3')"); q('U4', "qz('U4', [3, 3, 2, 1])"); x = []
    for n in (3, 4): g.evaluate("() => { window.__ap = null; }"); g.locator('.rm-li[data-l="%d"] .rm-rg' % n, has_text='Quiz').click(); x.append(g.evaluate("() => window.__ap"))
    ok(x[0] and x[0] == x[1], 'G4 il tocco sulle due righe apre lo stesso quiz', x); g.evaluate("() => { CreaQuiz.tentativo = window.__t; StudioNuovo.apri = window.__a; }")
    s = q('U4', "fine('U4'); app('U4'); carte('U4', 2, 2); qz('U4', [3, 3, 2, 1], 2)"); ok(btn(g) == ['Fai il quiz'] and '4 domande, 2 da fare' in s[2][4][0], 'G4 fatte le due di L3: restano le altre due, non è ancora a posto', [s, btn(g)])
    s = q('U4', "fine('U4'); app('U4'); carte('U4', 2, 2); qz('U4', [3, 3, 2, 1], 4)"); ok(btn(g) == ['Segna fatto'], 'G4 fatte tutte, nessuna di L4: «Segna fatto», non «Crea il quiz» per sempre', [s, btn(g)])
    s = q('U4', "fine('U4'); app('U4'); carte('U4', 2, 2)"); ok(btn(g) == ['Crea il quiz'], 'G4 senza nessuna domanda resta «Crea il quiz»', [s, btn(g)]); g.evaluate("() => via('U4')")
    s = q('U5', "app('U5'); carte('U5', 2, 2); qz('U5', [3, 3, 3, 3, 3, 3], 6, 2)"); ok(btn(g) == ['Rifai 2 domande'] or 'giuste' in s[2][4][0], 'G4 le sbagliate si rifanno', [s, btn(g)])

    # G4 con domande che mancano, dalla schermata dell'argomento si arriva a «Crea» in due tocchi al massimo, come prima della scala (D 5d, 1/1): un quiz solo si apriva al tocco e la strada non c'era più
    g.evaluate("""() => { window.__l = []; window.__v = [CreaQuiz.dalPiano, CreaQuiz.apri]; CreaQuiz.dalPiano = (p, v) => { window.__l.push(v.uid); }; CreaQuiz.apri = () => {};
      window.mq = (u, quiz) => quiz.forEach((liv, n) => { const id = 'qc-' + u + '-' + n; Stato.salva({ updatedAt: 0, id, type: 'qcreato', titolo: 'Quiz ' + n, argomento: 'x', materia: 'Biologia', creato: new Date(Date.now() - n * 6e4).toISOString(), pianoId: P().id, voceId: K(u), uid: u,
        domande: liv.map((b, i) => ({ id: id + '-' + i, sk: id, t: 'mcq', c: 'T', d: 'Domanda ' + n + i + '?', o: ['Giusta', 'B', 'C', 'D', 'E'], r: 0, e: 'Perché.', ...(b ? { bloomLevel: b } : {}) })) }, true); }); }""")
    preso = lambda: (attesa(g.wait_for_function, "() => window.__l[0]", timeout=3000), g.evaluate("() => window.__l.splice(0)"))[1]
    def menu(g, voce): g.locator('.rm-sc .rm-st button').click(); v = [x.strip() for x in g.locator('.tendina-menu button').all_inner_texts()]; x = g.locator('.tendina-menu button', has_text=voce); n = x.count(); (x.first.click() if n else g.keyboard.press('Escape')); return v, n
    for quiz in ([[0] * 5], [[3, 3, 2, 4, 4]], [[0] * 3, [0] * 2], [[3, 4], [3, 4, 4]], [[0] * 2, [0] * 2, [0]], [[3], [4, 4], [2, 3]]):
        g.evaluate("q => { via('U4'); mq('U4', q); }", quiz); apri(g, 'U4'); v, n = menu(g, 'Crea un quiz'); r = [preso()]
        for liv in (3, 4):
            if len(quiz) > 1: apri(g, 'U4'); g.locator('.rm-li[data-l="%d"] .rm-rg' % liv, has_text='Quiz').click(); g.locator('main button', has_text='Crea un quiz').first.click(); r.append(preso())
        ok(n == 1 and all(x == ['U4'] for x in r), 'G4 %d quiz, %s: «Crea» in due tocchi dal menu%s' % (len(quiz), 'con L4' if any(4 in q for q in quiz) else 'senza L4', ', da L3 e da L4' if len(quiz) > 1 else ''), [v, r])
    g.evaluate("() => via('U4')"); apri(g, 'U4'); v, n = menu(g, 'Crea un quiz'); ok(n == 0, 'G4 senza quiz «Crea» sta nella riga, non due volte', v); x = []
    g.evaluate("() => { app('U4'); carte('U4', 2, 2); [CreaQuiz.dalPiano, CreaQuiz.apri] = window.__v; }")
    for voce, titolo in (('Nuovo appunto', 'Nuovo appunto'), ('Scrivi una carta', 'Nuova carta')):
        apri(g, 'U4'); v, n = menu(g, voce); x.append([n, attesa(g.wait_for_function, "t => [...document.querySelectorAll('dialog[open]')].some(d => d.innerText.includes(t))", arg=titolo, timeout=5000) is not False]); g.evaluate("() => document.querySelectorAll('dialog[open]').forEach(d => d.close())"); attesa(g.wait_for_function, "() => !document.querySelector('dialog[open]')", timeout=3000)
    ok(x == [[1, True], [1, True]], 'G4 con un appunto e un mazzo soli, dal menu se ne fa un altro', x); g.evaluate("() => { app('U4'); mq('U4', [[0, 0]]); }"); apri(g, 'U4'); g.locator('.rm-sc .rm-st button').click(); g.wait_for_selector('.tendina-menu button'); foto(g, '17-menu'); m = g.evaluate("() => { const b = document.querySelector('.tendina-menu').getBoundingClientRect(); return [b.left, b.right, b.top, b.bottom].map(Math.round); }"); ok(m[0] >= 0 and m[1] <= 360 and m[2] >= 0 and m[3] <= 780, 'G4 360 px: il menu più lungo sta nello schermo', m); g.keyboard.press('Escape')
    g.evaluate("() => { document.querySelectorAll('dialog[open]').forEach(d => d.close()); via('U4'); vai('studio'); }")

    # G5
    g.evaluate("() => via('U3')"); s = apri(g, 'U3', 2); foto(g, '4-un-livello'); ok([x[3] for x in s] == ['ieri', '', 'mercoledì 13', 'mer 20 gen'] and [x[2] for x in s] == [False, True, False, False], 'G5 un livello solo: gli altri hanno il loro giorno', s)
    s = apri(g, '', k='BIO~r1~U1~R2'); foto(g, '6-ripasso'); t = g.inner_text('.rm-sc .capo'); ok('Ripassa' in t and 'Prima quelle che stai per dimenticare' in t and btn(g) == ['Inizia'] and 'Ripasso 2' in g.inner_text('.rm-st') and len(s) == 4, 'G5 ripasso: le domande in cima, sotto la scala', [t, btn(g)])
    g.locator('.rm-st .tendina-btn').click(); m = [x.strip() for x in g.locator('.tendina-menu button').all_inner_texts()]; g.keyboard.press('Escape'); apri(g, 'U2'); g.locator('.rm-st .tendina-btn').click(); m2 = [x.strip() for x in g.locator('.tendina-menu button').all_inner_texts()]; g.keyboard.press('Escape'); foto(g, '11-menu')
    ok({'Avvia il timer', 'Sposta', 'Segna fatto', 'Chiedi a Wind', 'Vedi nel piano'} <= set(m2) and len(m2) <= 8 and 'Vedi nel piano' in m, 'G5 «⋯»: %s' % m2, [m, m2]); g.context.close()
    g = pagina(taglio=True); g.evaluate("() => fine('U1')"); s = apri(g, 'U1'); foto(g, '5-senza-carte'); ok(s[1][3] == 'Facoltativo' and s[1][4][0].startswith('Appunto') and len(s[1][4]) == 1 and s[2][2] and btn(g) == ['Crea il quiz'], 'G5 «Senza mappe e carte»: L2 facoltativo, dopo la lezione si va a L3', [s, btn(g)]); g.context.close()
    for f in ('piano-crea.js', 'studio-nuovo.js', 'argomento-rami.js'):
        g = pagina(senza=f); g.evaluate(TOCCA, g.evaluate("() => K('U1')")); si = attesa(g.wait_for_function, "() => document.querySelector('.testata h1').textContent === 'Glicolisi' && /Riprova|Inizia|Crea|Vedi|Studia|Prova|Quiz/.test(document.querySelector('main').innerText)", timeout=9000); ok(si and g.locator('.indietro').count() == 1, 'G5 %s non si scarica: la schermata c’è, e si torna indietro' % f, g.inner_text('main')[:200]); g.context.close()
    g = pagina(); g.evaluate("""async () => { await Stato.salva({ id: 'pk-corso-s', type: 'pacchetto', updatedAt: 0, contenuto: { id: 'corso-s', tipo: 'step', step: 1, titolo: 'Corso finto', aggiornato: ymd(oggi()), risorse: { libri: {}, quiz: {} }, materie: [{ m: 'BIO', nome: 'Biologia', libro: '', sottostep: [{ k: 'S1.1', n: '1.1', titolo: 'Primo passo', posizione: '', microstep: [] }] }] } }, true);
      const q = JSON.parse(JSON.stringify(P())); q.giorni[1].voci.push({ k: 'S1.1', t: 'Primo passo', min: 30, ora: '08:00' }); PianiAI.salvaPiano(q); await Stato.scritto(); disegna(); }"""); g.evaluate(TOCCA, 'S1.1'); si = attesa(g.wait_for_selector, '.rm-sc .btn', timeout=8000)
    ok(si and not g.evaluate(SCALA) and g.locator('.rm-sc .rm-rg').count() >= 1 and len(btn(g)) == 1, 'G5 corso a schede: niente livelli, le sue azioni', g.inner_text('main')[:300]); g.context.close()

    # G5: senza libro la lezione non si può fare, ma non è «a posto»: si propone il primo strumento possibile, poi il libro
    g = pagina(); g.evaluate("() => { const p = JSON.parse(JSON.stringify(P())); for (const y of p.giorni) for (const v of y.voci) delete v.sorgenteRef; PianiAI.salvaPiano(p); }"); s = apri(g, 'U1'); a = btn(g); g.evaluate("() => { const p = JSON.parse(JSON.stringify(P())), v = p.giorni[1].voci[0]; delete v.livelloFino; v.t = 'Glicolisi · L1 Comprensione'; PianiAI.salvaPiano(p); }"); s2 = apri(g, 'U1')
    ok(a == ['Scrivi l’appunto'] and 'Serve il libro' in s[0][4][0] and btn(g) == ['Collega il libro'] and not s2[0][1], 'G5 senza libro: prima ciò che si può fare, poi «Collega il libro»; mai «Tutto a posto»', [a, s, btn(g)]); g.context.close()
    # dentro Claude senza AI il libro c'è: non si deve dire che manca
    srv2, B2 = servi(artefatto()); g = pagina(base=B2); s = apri(g, 'U1'); ok(g.evaluate("() => !IA.unaChiave") and 'Serve l’AI' in s[0][4][0] and 'libro' not in s[0][4][0] and btn(g) == ['Scrivi l’appunto'], 'G5 dentro Claude con l’AI spenta: lo dice, e non dà la colpa al libro', s); g.context.close(); srv2.shutdown()

    # G6
    g = pagina(hh=640, tocco=True, n=20); m = "() => { const m = document.querySelector('main'), t = document.querySelector('.testata'), r = t.getBoundingClientRect(); return [Math.round(r.top), Math.round(r.bottom), getComputedStyle(t).position, m.contains(t), Math.round(m.scrollTop)]; }"
    for u, nome in (('U1', 'corto'), ('U4', 'lunghissimo')):
        g.evaluate("() => apriA()"); g.wait_for_selector('.rm-gg [data-v]'); g.evaluate("() => { document.querySelector('main').scrollTop = 300; }"); y0 = g.evaluate("() => document.querySelector('main').scrollTop"); k = g.evaluate("u => K(u)", u); g.evaluate(TOCCA, k); g.wait_for_selector('.rm-sc'); a = g.evaluate(m); g.evaluate("() => { document.querySelector('main').scrollTop = 200; }"); c = g.evaluate(m); foto(g, '7-scorso-' + nome)
        ok(a[3] and a[0] >= 0 and c[4] > 60 and abs(c[0] - a[0] + c[4]) < 2 and c[2] != 'sticky' and c[2] != 'fixed' and g.locator('.testata').count() == 1, 'G6 titolo %s: in cima, e scorre via con la pagina' % nome, [a, c])
        giu = "() => { const e = document.querySelector('.rm-sc'), f = (t, x) => e.dispatchEvent(Object.assign(new Event(t, { bubbles: true }), { touches: t === 'touchend' ? [] : [{ clientX: x, clientY: 300 }], changedTouches: [{ clientX: x, clientY: 300 }] })); f('touchstart', 10); f('touchend', 200); }"
        for giro, (come, fa) in enumerate((('gesto dal bordo', lambda: g.evaluate(giu)), ('tasto Indietro del dispositivo', lambda: g.evaluate("() => history.back()")), ('freccia', lambda: g.locator('.indietro').click()))):
            if giro: g.evaluate(TOCCA, k); g.wait_for_selector('.rm-sc')   # la prima volta è già aperta
            fa(); si = attesa(g.wait_for_function, "() => !document.querySelector('.rm-sc') && !!document.querySelector('.rm-gg')", timeout=5000); z = g.evaluate("() => [document.querySelector('main').scrollTop, document.querySelector('main .testata') === null, document.querySelectorAll('.testata').length]"); ok(si and abs(z[0] - y0) < 3 and z[1:] == [True, 1], 'G6 %s: %s, si torna dove si era' % (nome, come), [y0, z])
    g.evaluate("() => { document.querySelector('.rm-gg [data-v]').click(); }"); g.wait_for_selector('.rm-sc'); g.locator('.testata [aria-label=Cerca]').click(); ok(attesa(g.wait_for_function, "() => UI.scheda === 'cerca'", timeout=5000), 'G6 cerca funziona dalla pagina'); g.context.close()

    # G7
    COL = "() => { const l = document.querySelector('.rm-lato'), m = document.querySelector('main'), r = l?.getBoundingClientRect(), t = document.querySelector('.tabbar').getBoundingClientRect(), a = m.getBoundingClientRect(); return l && { su: Math.round(r.top - a.top), scorre: getComputedStyle(l).overflowY, alto: Math.round(r.height), sin: Math.round(r.left), pos: getComputedStyle(l).position, y: Math.round(m.scrollTop), max: m.scrollHeight - m.clientHeight, giu: Math.round(r.bottom - a.bottom), h: Math.round(a.height) }; }"
    g = pagina(1180, 820, n=33); g.evaluate("() => { fine('U1'); for (let i = 6; i < 33; i++) fine('U' + i); Stato.salva({ ...imp(), tema: 'scuro' }); applicaTema(); disegna(); }"); g.wait_for_selector('.rm-lato .rm-sc'); c0 = g.evaluate(COL)
    ok(c0 and c0['su'] >= 0 and c0['scorre'] == 'visible' and c0['pos'] in ('static', 'relative') and g.locator('.rm-pan').count() == 0 and g.locator('.testata').evaluate("e => e.parentElement.id") == 'app', 'G7 in orizzontale: la scala accanto alla giornata, al posto degli strumenti', c0)
    g.locator('.rm-gg [data-v$="U2~L1-1"]').click(); c1 = g.evaluate(COL); ok(g.inner_text('.rm-lato h2').startswith('Ciclo di Krebs') and 0 <= c1['su'] <= c0['su'] + 1, 'G7 toccata una in alto: cambia a destra', c1); foto(g, '10-ipad-alto')
    basso = g.locator('.rm-gg [data-v$="U30~L1"]'); basso.scroll_into_view_if_needed(); y0 = g.evaluate("() => document.querySelector('main').scrollTop"); basso.click(); c2 = g.evaluate(COL); foto(g, '10-ipad-basso'); ok(y0 > 400 and abs(c2['y'] - y0) < 3 and 0 <= c2['su'] < 60 and g.inner_text('.rm-lato h2') == 'Argomento 30', 'G7 toccata la trentesima: la scala compare all’altezza di ciò che si vede (%d px dal bordo), la giornata non si sposta' % c2['su'], [y0, c2])
    g.evaluate("() => { document.querySelector('main').scrollTop = 1e6; }"); c3 = g.evaluate(COL); ok(c3['giu'] <= 1, 'G7 scorrendo si arriva in fondo alla scala', c3); g.evaluate("() => { document.querySelector('main').scrollTop = 0; }"); si = attesa(g.wait_for_function, "() => { const l = document.querySelector('.rm-lato').getBoundingClientRect(), m = document.querySelector('main').getBoundingClientRect(); return l.top < m.bottom - 200; }", timeout=3000); ok(si, 'G7 risalendo la colonna non resta vuota', g.evaluate(COL))
    g.evaluate("() => { disegna(); }"); ok(g.inner_text('.rm-lato h2') == 'Argomento 30', 'G7 un salvataggio non cambia argomento')
    # girare
    PUNTO = "() => { const m = document.querySelector('main').getBoundingClientRect().top, l = [...document.querySelectorAll('.rm-sc .rm-li')], i = l.findIndex(e => e.getBoundingClientRect().bottom > m); return [document.querySelector('.rm-sc').dataset.v.split('|')[2], i, Math.round(l[i].getBoundingClientRect().top - m)]; }"
    basso.click(); g.evaluate("() => { document.querySelector('.rm-sc [data-l=\"3\"]').scrollIntoView(); }"); a = g.evaluate(PUNTO); g.set_viewport_size({'width': 820, 'height': 1180}); si = attesa(g.wait_for_function, "() => !document.querySelector('.rm-lato') && !!document.querySelector('.rm > .rm-sc')", timeout=5000); c = g.evaluate(PUNTO); foto(g, '9-ipad-verticale'); mx = g.evaluate("() => { const m = document.querySelector('main'); return m.scrollHeight - m.clientHeight - m.scrollTop; }")
    ok(si and c[0] == a[0] and (abs(c[2] - a[2]) < 4 and c[1] == a[1] or mx < 2) and g.inner_text('.testata h1') == 'Argomento 30', 'G7 girato in verticale: stesso argomento, schermata intera, stesso punto', [a, c, mx])
    g.set_viewport_size({'width': 1180, 'height': 820}); si = attesa(g.wait_for_selector, '.rm-lato .rm-sc', timeout=5000); c = g.evaluate(PUNTO); ok(si and c[0] == a[0] and g.evaluate("() => RamiPezzi.via().length") == 0, 'G7 e di nuovo in orizzontale: stesso argomento, accanto alla giornata', [a, c, g.evaluate(COL)])
    g.set_viewport_size({'width': 844, 'height': 390}); ok(attesa(g.wait_for_function, "() => !document.querySelector('.rm-lato') && !!document.querySelector('.rm > .rm-sc')", timeout=5000), 'G7 telefono girato: schermata intera'); g.context.close()

    # G9 (N93): esame entro 14 giorni e attività indietro, «Scegli tu gli argomenti» è in cima a Studio e sposta in giù la giornata; quattro argomenti fuori dal piano
    FUORI = """async () => { const p = JSON.parse(JSON.stringify(P())); p.vincoliAI.dataTarget = ymd(piuGiorni(oggi(), 10)); p.unitaFuori = [1, 2, 3].map(i => ({ ...p.unita[0], uid: 'F' + i, titolo: 'Argomento fuori ' + i })); const i = p.unita.findIndex(u => u.uid === 'U32'); p.unitaFuori.push(...p.unita.splice(i, 1)); PianiAI.salvaPiano(p); await Stato.scritto(); UI.pianoScorso = true; vai('studio'); }"""
    MANO = "() => { const b = [...document.querySelectorAll('.pagina button')].find(x => x.innerText.trim().startsWith('Scegli tu gli argomenti')), g = document.querySelector('.rm-gg'), r = b?.getBoundingClientRect(), q = document.querySelector('.rm-sc')?.getBoundingClientRect(); return b && [r.height >= 43.5, r.bottom <= g.getBoundingClientRect().top + 1, !q || r.bottom <= q.top || r.right <= q.left, r.left >= 0 && r.right <= innerWidth]; }"
    PIENI = "() => [...document.querySelectorAll('.pagina .btn:not(.neutro)')].filter(e => e.getBoundingClientRect().height).map(e => e.innerText.trim())"
    for larghezza, altezza in ((1180, 820), (1024, 768)):
        g = pagina(larghezza, altezza, n=33); g.evaluate(FUORI); g.wait_for_selector('.rm-lato .rm-sc'); si = attesa(g.wait_for_function, "() => [...document.querySelectorAll('.pagina button')].some(x => x.innerText.trim().startsWith('Scegli tu gli argomenti'))", timeout=8000); s = g.evaluate(MANO); foto(g, '12-scegli-alto-%d' % larghezza)
        ok(si and s and all(s), 'G9 %d px: «Scegli tu gli argomenti» in evidenza, sopra la giornata, senza coprire la scala' % larghezza, s)
        x = g.evaluate(PIENI); ok(x == ['Crea la lezione'] and g.locator('.rm-rg.ind', has_text='Scegli tu gli argomenti').count() == 1, 'G9 %d px: con la scala accanto un pulsante pieno solo, il prossimo passo; la scelta è una riga' % larghezza, x)
        sopra = g.locator('.rm-gg [data-v$="U2~L1-1"]'); sopra.scroll_into_view_if_needed(); sopra.click(); c = g.evaluate(COL); ok(g.inner_text('.rm-lato h2') == 'Ciclo di Krebs (1/2)' and c['su'] >= 0, 'G9 %d px: toccata una in alto, la scala è accanto' % larghezza, [g.inner_text('.rm-lato h2'), c]); foto(g, '12-scegli-toccato-%d' % larghezza)
        basso = g.locator('.rm-gg [data-v$="U30~L1"]'); basso.scroll_into_view_if_needed(); y0 = g.evaluate("() => document.querySelector('main').scrollTop"); basso.click(); c = g.evaluate(COL); foto(g, '12-scegli-basso-%d' % larghezza)
        ok(abs(c['y'] - y0) < 3 and 0 <= c['su'] < 60 and g.inner_text('.rm-lato h2') == 'Argomento 30', 'G9 %d px: toccata la trentesima, la scala è all’altezza di ciò che si vede (%d px)' % (larghezza, c['su']), [y0, c])
        g.set_viewport_size({'width': altezza, 'height': larghezza}); v = attesa(g.wait_for_function, "() => !document.querySelector('.rm-lato') && !!document.querySelector('.rm > .rm-sc')", timeout=5000); tv = g.inner_text('.testata h1'); g.set_viewport_size({'width': larghezza, 'height': altezza}); o = attesa(g.wait_for_selector, '.rm-lato .rm-sc', timeout=5000)
        ok(v and tv == 'Argomento 30' and o and g.inner_text('.rm-lato h2') == 'Argomento 30' and all(g.evaluate(MANO)), 'G9 %d px: girato due volte, stesso argomento' % larghezza, [v, tv, g.evaluate(MANO)])
        fuori = g.locator('.rm-gg [data-v$="U32~L1"]')
        ok(fuori.count() == 1, 'G9 un argomento fuori dal piano può avere ancora la sua attività di oggi', fuori.count()); fuori.click(); ok(attesa(g.wait_for_function, "() => document.querySelector('.rm-lato h2').innerText === 'Argomento 32'", timeout=5000) and len(btn(g)) == 1, 'G9 %d px: la sua scala si apre lo stesso' % larghezza, [g.inner_text('.rm-lato')[:200], btn(g)]); g.context.close()
    g = pagina(360, 780, n=33); g.evaluate(FUORI); attesa(g.wait_for_function, "() => [...document.querySelectorAll('.pagina button')].some(x => x.innerText.trim().startsWith('Scegli tu gli argomenti'))", timeout=8000); s = g.evaluate(MANO); x = g.evaluate(PIENI); foto(g, '12-scegli-360'); g.evaluate("() => RamiPezzi.vaiA(['mt|BIO'])"); mt = attesa(g.wait_for_function, "() => /4 fuori/.test(document.querySelector('main').innerText)", timeout=5000); foto(g, '12-materia-360')
    ok(x == ['Scegli tu gli argomenti'], 'G9 360 px, senza scala: resta il pulsante pieno approvato', x)
    ok(s and all(s) and mt and not g.evaluate(MALE), 'G9 360 px: il pulsante ci sta, e la materia dice «4 fuori»', [s, g.inner_text('main')[:300]]); g.context.close()

    # G10 (N93): un altro dispositivo ha ricalcolato e U32, tolto a mano, è di nuovo in calendario. L'avviso sta in cima, la scala resta accanto
    TOLTI = "() => { const a = document.querySelector('.pagina .avviso-tolti'), q = document.querySelector('.rm-sc')?.getBoundingClientRect(), r = a?.getBoundingClientRect(); return a && { sopra: r.bottom <= document.querySelector('.rm-gg').getBoundingClientRect().top + 1, scala: !q || r.bottom <= q.top, dentro: r.left >= 0 && r.right <= innerWidth && a.scrollWidth <= a.clientWidth + 1, tocchi: [...a.querySelectorAll('button')].map(b => { const x = b.getBoundingClientRect(); return Math.round(Math.min(x.width, x.height)); }) }; }"
    SCELTE = "() => [...document.querySelectorAll('.pagina button')].filter(x => x.innerText.trim().startsWith('Scegli tu gli argomenti') && x.getBoundingClientRect().height).map(x => !!x.closest('.avviso-tolti'))"   # dove sta: True = dentro l'avviso
    bene = lambda s: bool(s) and s['sopra'] and s['scala'] and s['dentro'] and len(s['tocchi']) == 2 and min(s['tocchi']) >= 44
    for larghezza, altezza in ((1180, 820), (1024, 768)):
        g = pagina(larghezza, altezza, n=33); g.evaluate(FUORI); g.evaluate("async () => { Stato.salva({ id: 'sce-' + P().id, type: 'sceltapiano', fuori: ['U32'], updatedAt: Date.now() }); await Stato.scritto(); vai('oggi'); vai('studio'); }"); si = attesa(g.wait_for_function, "() => !!document.querySelector('.pagina .avviso-tolti') && !!document.querySelector('.rm-lato .rm-sc') && [...document.querySelectorAll('.pagina button')].filter(x => x.innerText.trim().startsWith('Scegli tu gli argomenti')).length", timeout=8000); s = g.evaluate(TOLTI); doppi = g.evaluate(SCELTE); foto(g, '13-tolti-%d' % larghezza)
        ok(si and bene(s), 'G10 %d px: «Il piano è stato ricalcolato» in cima, non copre né la giornata né la scala, 44 px' % larghezza, [si, s])
        ok(doppi == [True], 'G10 %d px: con l’avviso «Scegli tu gli argomenti» c’è una volta sola, dentro l’avviso' % larghezza, doppi)
        y0 = g.evaluate("""() => { const e = document.querySelector('.rm-gg [data-v$="U30~L1"]'); e.scrollIntoView({ block: 'center' }); const y = document.querySelector('main').scrollTop; e.click(); return y; }"""); c = g.evaluate(COL)   # in un colpo solo: il salvataggio di qui sopra può ridisegnare a metà; ok(abs(c['y'] - y0) < 3 and 0 <= c['su'] < 60 and g.inner_text('.rm-lato h2') == 'Argomento 30', 'G10 %d px: toccata la trentesima, la scala è all’altezza di ciò che si vede (%d px)' % (larghezza, c['su']), [y0, c]); foto(g, '13-tolti-basso-%d' % larghezza)
        g.locator('.avviso-tolti button', has_text='Chiudi').click(); v = attesa(g.wait_for_function, "() => { const l = document.querySelector('.rm-lato .rm-sc').getBoundingClientRect(), m = document.querySelector('main').getBoundingClientRect(); return !document.querySelector('.avviso-tolti') && l.top < m.bottom - 200 && l.bottom > m.top + 200; }", timeout=3000); z = g.inner_text('.rm-lato h2'); foto(g, '13-tolti-chiuso-%d' % larghezza)
        ok(v and z == 'Argomento 30', 'G10 %d px: chiuso l’avviso, stesso argomento e la scala si vede ancora' % larghezza, [v, z, g.evaluate(COL)]); x = g.evaluate(SCELTE); ok(x == [False], 'G10 %d px: chiuso l’avviso, la scelta torna sotto' % larghezza, x); g.context.close()
    g = pagina(360, 780, n=33); g.evaluate(FUORI); g.evaluate("async () => { Stato.salva({ id: 'sce-' + P().id, type: 'sceltapiano', fuori: ['U32'], updatedAt: Date.now() }); await Stato.scritto(); vai('oggi'); vai('studio'); }"); si = attesa(g.wait_for_function, "() => !!document.querySelector('.pagina .avviso-tolti')", timeout=8000); x = g.evaluate(SCELTE); foto(g, '13-tolti-360')
    g.locator('.avviso-tolti button', has_text='Chiudi').click(); v = attesa(g.wait_for_function, "() => !document.querySelector('.avviso-tolti')", timeout=3000); z = g.evaluate(SCELTE); ok(si and x == [True] and v and z == [False], 'G10 360 px: con l’avviso la scelta c’è una volta sola; chiuso, torna il pulsante', [si, x, v, z]); g.context.close()

    # G8
    rac = Raccolta(MALE); coperti = []; meta = []; stati = {'niente': "via('U1')", 'meta': "via('U1'); fine('U1')", 'tutto': "via('U1'); fine('U1'); app('U1'); carte('U1', 9, 9); qz('U1', [3, 3, 3, 3, 3, 4, 4, 4], 8)"}; g = pagina(); n = 0
    for w, hh, sc in ((320, 640, 1), (360, 780, 1), (360, 780, 1.3), (414, 896, 1.3), (820, 1180, 1), (1180, 820, 1), (1180, 820, 1.3)):
        for tema in ('chiaro', 'scuro'):
            g.set_viewport_size({'width': w, 'height': hh}); g.evaluate("([t, s]) => { Stato.salva({ ...imp(), tema: t, scala: s }); applicaTema(); }", [tema, sc])
            for nome, js in list(stati.items()) + [('lungo', "0")]:
                g.evaluate("() => { " + js + "; }"); apri(g, 'U4' if nome == 'lungo' else 'U1'); dove = '%d x%s %s %s' % (w, sc, tema, nome); rac.guarda(g, dove); n += 1; foto(g, dove.replace(' ', '_'))
                z = g.evaluate("() => { const t = document.querySelector('.tabbar').getBoundingClientRect(), y = t.top > innerHeight / 2 ? t.top : innerHeight, b = document.querySelector('.rm-sc .btn'), l = document.querySelector('.rm-li[data-l=\"4\"]').getBoundingClientRect(); return [b ? Math.round(y - b.getBoundingClientRect().bottom) : 0, Math.round(y - l.top)]; }")
                if w >= 360 and sc == 1 and z[0] < 0 and nome != 'tutto': coperti.append([dove, z])
                if w == 360 and sc == 1 and nome == 'meta': meta.append(z[1])
    e = rac.esito(g, n, '.rm-sc button'); ok(e[0], 'G8 %d schermate: 44 px, niente fuori né tagliato, un pulsante pieno al più' % n, e[1]); ok(not coperti, 'G8 il pulsante sta sopra la barra', coperti); ok(meta and min(meta) >= 12, 'G8 a metà si vede che sotto continua: L4 spunta di %s px' % meta, meta)
    b.close()
srv.shutdown(); print('\nTUTTO OK' if not err else '\n%d FALLITI: %s' % (len(err), err[:12])); raise SystemExit(1 if err else 0)
