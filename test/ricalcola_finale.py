"""28/12/2026 (R43, trovato da D): «Ricalcola» negli ultimi giorni prima dell'esame. Piani nati 28 giorni prima, poi si va avanti nel tempo. IT ed EN, dati inventati, senza AI.
- F1 a 14, 9, 7, 5 e 3 giorni, 12 e 6 ore: le lezioni che hanno posto restano in calendario (prima, da 7 giorni in giù, fuori tutte); simulazioni, revisioni e cumulativi ancora da fare: stesso giorno, stesso tipo.
- F2 «Ricalcola» 1, 2 e 5 volte senza studiare: stesso conto. Con 0, 1 e tutte le parti fatte, a 14, 9, 7, 5 e 3 giorni. Una lezione a metà resta iniziata e l'anteprima la nomina; una finita (spunte o materiali) non torna da fare.
- F3 piani già colpiti (la riga finita senza le altre, senza il numero nuovo): riconosciuti; «Annulla» rimette tutto; aprire l'anteprima non scrive niente.
- F4 data d'esame cambiata e rimessa: la simulazione di tre giorni prima e la sua revisione restano. F5 360 px, testo 1,25. F6 due piani: davanti c'è la materia. F7 tre piani e calendario pieno (caso di D). F8 tre piani: le prove hanno il loro posto prima delle lezioni degli altri (R45). F9 il quiz cumulativo che non ci sta si dice. F10 tre «Ricalcola» di fila: stesso calendario. F11 la prova di oggi e le simulazioni accorciate si dicono (R50).
Foto con RIC_FOTO=cartella. Uso: python3 test/ricalcola_finale.py"""
import json, os
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ricalcolo_pronto, conferma_ricalcolo, MASCOTTE_SPENTA
from comune_ricalcola import CREA
srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); err = []; FOTO = os.environ.get('RIC_FOTO')
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → ' + str(d)[:500]), flush=True)
    if not c: err.append(m)
ORO = "{const D=Date,k=D.parse((()=>{try{return localStorage.getItem('ora')}catch(e){}})()||'2026-12-14T07:00:00Z')-D.now();window.Date=class extends D{constructor(...a){a.length?super(...a):super(D.now()+k)}static now(){return D.now()+k}};}"
ESAME = '2027-01-11'; GIORNO = {14: '2026-12-28', 9: '2027-01-02', 7: '2027-01-04', 5: '2027-01-06', 3: '2027-01-08'}
PRONTO = "async pid => { await Studio.pronto(); await caricaChunk('piano-adatta.js', () => typeof AdattaPiano !== 'undefined'); window.P = () => Studio.pkPiani().find(p => p.id === pid); }"
# prove da fare: giorno e tipo; righe di lezione per argomento
PROVE = "oggi => P().giorni.flatMap(g => g.data > oggi ? g.voci.filter(v => /~FIN~/.test(v.k)).map(v => g.data.slice(5) + v.t.slice(0, 2)) : [])"
RIGHE = "() => Object.fromEntries((P().unita || []).concat(P().unitaFuori || []).map(u => [u.uid, P().giorni.flatMap(g => g.voci).filter(v => v.uid === u.uid && v.livelloCognitivo === 1 && !v.isRipassoFSRS).map(v => +!!Studio.stepFatto(v.k, P()))]))"
TUTTO = "() => JSON.stringify([...Stato.rec.values()].filter(r => r.type === 'pacchetto' || r.type === 'progresso').map(r => [r.id, r.contenuto || r.fatta || 0, !!r.deleted]).sort())"
with sync_playwright() as pw:
    b = pw.chromium.launch()
    def nuovo(l, giorno, prima, opz=None, scala=1):
        """Piani `l` (codice, nome, argomenti, id) nati il 14/12; `prima` (JS) segna ciò che è studiato; poi l'orologio va a `giorno`."""
        c = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce'); c.add_init_script(ORO); c.add_init_script(MASCOTTE_SPENTA); chiudi_rete(c, forza=True); g = c.new_page(); g.errori = []; g.on('pageerror', lambda e: g.errori.append(str(e)))
        g.goto(BASE + 'index.html'); g.wait_for_selector('.tabbar')
        for cod, nome, n, pid in l:
            g.evaluate("c => Stato.salva({ id: 'mat-' + c[0], type: 'materia', updatedAt: 0, codice: c[0], nome: c[1] }, true)", [cod, nome]); g.evaluate(CREA, [cod, nome, n, 28, {'gradino': 1, 'giorniFinale': 7, 'personalizzata': True, 'maxOreGiorno': 12, 'livelloIntensita': 3, **(opz or {})}, pid])
            g.evaluate('async ([d, n]) => { %s; await Stato.scritto(); }' % prima, [giorno, n])
        g.evaluate("([d, s]) => { localStorage.setItem('ora', d + 'T07:00:00Z'); if (s !== 1) Stato.salva({ ...imp(), scala: s }); }", [giorno, scala]); g.evaluate("async () => { await Stato.scritto(); }"); g.reload(); g.wait_for_selector('.tabbar'); g.evaluate(PRONTO, l[0][3]); return c, g
    def apri(g): g.evaluate("() => { document.querySelectorAll('.aiuto').forEach(x => x.remove()); AdattaPiano.modifica(P()); }"); ricalcolo_pronto(g); return [int(x) for x in g.locator('.ric-num strong').all_inner_texts()], g.locator('.ric-esito').inner_text()
    def salva(g):
        r = g.evaluate('() => P().rev || 0'); conferma_ricalcolo(g); g.wait_for_function('r => (P().rev || 0) > r', arg=r, timeout=30000)
    BIO, ECO = ('BIO', 'Biologia', 30, 'ai-rf'), ('ECO', 'Economics', 24, 'ai-rf')
    # studiato tutto fino al giorno prima, tranne le lezioni degli ultimi 5 argomenti e i quiz dei 5 prima
    INDIETRO = "for (const x of P().giorni) for (const v of x.voci) { const u = +(v.uid || 'U0').slice(1); if (x.data < d && v.uid && u <= n - 5 && !(u > n - 10 && v.livelloCognitivo > 1)) Studio.segna('step-' + v.k, { fatta: true }); }"
    visti = set()
    for mat in (BIO, ECO):
        for ore in (12, 6):
            for gg, giorno in GIORNO.items():
                c, g = nuovo([mat], giorno, INDIETRO, {'maxOreGiorno': ore}); prima = g.evaluate(PROVE, giorno); n, t = apri(g); q = '%s, %d ore, %d giorni' % (mat[1], ore, gg)
                atteso = n[2] == 0 if (ore, gg) != (6, 3) else n[2] < 5; ok(atteso, 'F1 %s: le lezioni che hanno posto restano (%s)' % (q, n), t[:400])
                ok(gg > 7 or 'Le lezioni nuove arrivano fino all’8 gennaio invece che al 3 gennaio, se no non entrerebbe tutto. Simulazioni e revisioni restano nei loro giorni. Gli ultimi argomenti avranno meno ripassi.' in t, 'F1 %s: se le lezioni nuove vanno più avanti lo dice' % q, t[:400])
                nota = g.evaluate("() => document.querySelector('[data-ric=fuori]') ? document.querySelector('[data-ric=fuori]').innerText : ''"); detto = n[2] == 0 and 'Ci sta tutto' in t or n[2] == 0 and 'qualche quiz no' in t or n[2] > 0 and 'Non ci sta tutto' in t and 'Fuori · %d' % n[2] in nota
                ok('non entrerebbe tutto' not in t or detto, 'F1 %s: se allungando resta fuori qualcosa, il foglio dice che cosa' % q, t[:500]); visti.add('tutto' if 'Ci sta tutto' in t else 'quiz' if n[2] == 0 else 'lezioni')
                if FOTO and (mat, ore, gg) == (BIO, 12, 7): g.locator('.ric-esito').scroll_into_view_if_needed(); g.screenshot(path=os.path.join(FOTO, 'finale-7.png'))
                salva(g); dopo = g.evaluate(PROVE, giorno); ok(prima and prima == dopo, 'F1 %s: prove stesso giorno e stesso tipo' % q, (prima, dopo)); x = g.evaluate("e => P().giorni.filter(g => g.data >= e || g.voci.reduce((t, v) => t + (v.min || 0), 0) > P().vincoliAI.maxOreGiorno * 60 && g.data > ymd(oggi())).map(g => g.data)", ESAME)
                ok(not x and not g.errori, 'F1 %s: niente dopo l’esame né oltre le ore' % q, (x, g.errori)); c.close()
    ok(visti == {'tutto', 'quiz', 'lezioni'}, 'F1 i casi provano le tre risposte: entra tutto, qualche quiz no, qualche lezione no', visti)
    # F2: quattro argomenti in due parti, poco posto
    CORTO = {'personalizzata': None, 'maxOreGiorno': 2, 'livelloIntensita': 2, 'profiloBio': {'cronotipo': 'intermedio', 'oreSonnoMedie': '7-9', 'bloccoMin': 45}}
    FATTE = {0: "", 1: "for (const u of ['U2', 'U3']) Studio.segna('step-' + V(u, 1)[0].k, { fatta: true });", 2: "for (const u of ['U2', 'U3']) for (const v of V(u, 1)) Studio.segna('step-' + v.k, { fatta: true });", 'mat': "for (const u of ['U2', 'U3']) lez(u, 4, 4);"}
    for mat in (('BIO', 'Biologia', 4, 'ai-rf'), ('ECO', 'Economics', 4, 'ai-rf')):
        for parti, js in FATTE.items():
            for gg, giorno in GIORNO.items():
                q = '%s, %s, %d giorni' % (mat[1], {0: 'niente fatto', 1: 'una parte su due di 2 e 3', 2: 'tutte le parti di 2 e 3', 'mat': 'lezioni 2 e 3 finite nei materiali'}[parti], gg); c, g = nuovo([mat], giorno, js, CORTO); conti, testo = [], ''
                for giro in range(5): n, t = apri(g); conti.append(n); testo = testo or giro == 1 and t; salva(g)
                ok(all(x == conti[0] for x in conti) and conti[0][0] == (0 if parti in (0, 1) else 2), 'F2 %s: cinque «Ricalcola», stesso conto (%s)' % (q, conti[0]), conti)
                rr = g.evaluate(RIGHE); intere = parti == 1 and all(len(rr[u]) >= 2 for u in ('U2', 'U3')); frase = 'Lezioni fatte a metà: %s 2 e %s 3. La parte che manca è di nuovo da fare.' % (mat[1], mat[1])
                if parti == 1: ok(intere or 'fatte a metà' in testo or 'fatta a metà' in testo, 'F2 %s: la parte che manca è in calendario, o l’anteprima la nomina' % q, (rr, testo[:300])); ok(any(rr['U2']) and any(rr['U3']), 'F2 %s: le parti finite restano' % q, rr)
                else: ok('a metà:' not in testo, 'F2 %s: nessuna lezione detta a metà' % q, testo[:300])
                if parti == 1 and gg == 7: ok(frase in testo, 'F2 %s: la frase esatta' % q, testo[:400])
                c.close()
    # F3: com'era salvato dalla versione di prima, dopo due «Ricalcola»: resta solo la prima parte finita
    ROVINA = FATTE[1] + " const p = JSON.parse(JSON.stringify(P())), k = new Set([V('U2', 1)[0].k, V('U3', 1)[0].k]); for (const x of p.giorni) x.voci = x.voci.filter(v => !v.uid || k.has(v.k)); p.rev = 2; delete p.lezioniFuori; PianiAI.salvaPiano(p)"
    for mat in (('BIO', 'Biologia', 4, 'ai-rf'), ('ECO', 'Economics', 4, 'ai-rf')):
        for gg in (14, 7):
            c, g = nuovo([mat], GIORNO[gg], ROVINA, CORTO); prima = g.evaluate(TUTTO); n, t = apri(g); q = '%s, %d giorni' % (mat[1], gg)
            ok(n[0] == 0, 'F3 %s: piano già colpito, le lezioni a metà non sono «già fatte» (%s)' % (q, n), t[:300]); ok('Lezioni fatte a metà: %s 2 e %s 3.' % (mat[1], mat[1]) in t, 'F3 %s: l’anteprima le nomina' % q, t[:400]); ok(g.evaluate(TUTTO) == prima, 'F3 %s: aprire l’anteprima non scrive niente' % q)
            pr = g.evaluate('() => JSON.stringify(P().giorni)'); salva(g); g.locator('#avvisi button', has_text='Annulla').click(); g.wait_for_function('x => JSON.stringify(P().giorni) === x', arg=pr, timeout=10000); ok(True if g.evaluate('() => JSON.stringify(P().giorni)') == pr else False, 'F3 %s: «Annulla» rimette tutto' % q); c.close()
    # F4: data cambiata e rimessa
    for gg in (14, 7, 5):
        c, g = nuovo([BIO], GIORNO[gg], INDIETRO); apri(g); data = g.locator('.ric-piano input[type=date]').first
        for d in ('2027-02-20', ESAME): data.evaluate("(e, d) => { e.value = d; e.dispatchEvent(new Event('change')); }", d); g.wait_for_selector('.ric-attesa'); ricalcolo_pronto(g); salva(g) ; apri(g)
        x = g.evaluate(PROVE, GIORNO[gg]); ok('01-08📝' in x and '01-09🔍' in x, 'F4 data cambiata e rimessa a %d giorni: simulazione dell’8 e revisione del 9 ci sono' % gg, x); c.close()
    # F5, F6
    c, g = nuovo([BIO], GIORNO[5], INDIETRO, scala=1.25); apri(g); ok(g.evaluate("() => document.documentElement.scrollWidth <= innerWidth && document.querySelector('.ric').scrollWidth <= document.querySelector('.ric').clientWidth"), 'F5 360 px, testo 1,25: niente esce dal bordo')
    if FOTO: g.locator('.ric-esito').scroll_into_view_if_needed(); g.screenshot(path=os.path.join(FOTO, 'finale-125.png'))
    c.close(); c, g = nuovo([('BIO', 'Biologia', 14, 'ai-rf'), ('ECO', 'Economics', 10, 'ai-r2')], GIORNO[7], INDIETRO.replace("P().giorni", "Studio.pkPiani().filter(p => PianiAI.eAI(p)).at(-1).giorni")); n, t = apri(g)
    ok('Biologia: le lezioni nuove arrivano fino all’8 gennaio' in t and 'Economics: le lezioni nuove arrivano fino all’8 gennaio' in t, 'F6 due piani: davanti c’è la materia', t[:600]); c.close()
    # F7, il caso di D: tre piani, finale di 5 giorni solo sul primo, impegni messi dopo, giorni feriali pieni, mercoledì 6 alle 09:30. Online sparivano la simulazione dell'8 e la revisione del 9 (confronto anche nel tipo)
    c = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce'); c.add_init_script(ORO); c.add_init_script(MASCOTTE_SPENTA); chiudi_rete(c, forza=True); g = c.new_page(); g.goto(BASE + 'index.html'); g.wait_for_selector('.tabbar')
    g.evaluate("() => localStorage.setItem('ora', '2026-12-14T08:00:00Z')"); g.reload(); g.wait_for_selector('.tabbar')   # le ore contano: con mezz'ora di differenza il posto c'era
    for cod, nome, n, gg, pid, o in (('FIS', 'Fisiologia', 10, 28, 'ai-r1', {'giorniFinale': 5}), ('BIO', 'Biology', 8, 33, 'ai-r2', {}), ('CHI', 'Chimica', 8, 40, 'ai-r3', {})):
        g.evaluate("c => Stato.salva({ id: 'mat-' + c[0], type: 'materia', updatedAt: 0, codice: c[0], nome: c[1] }, true)", [cod, nome]); g.evaluate(CREA, [cod, nome, n, gg, {'maxOreGiorno': 4, 'livelloIntensita': 2, 'gradino': 1, **o}, pid])
    g.evaluate("async () => { await Stato.scritto(); localStorage.setItem('ora', '2027-01-06T08:30:00Z'); }"); g.reload(); g.wait_for_selector('.tabbar'); g.evaluate('async () => { await Studio.pronto(); }')   # le spunte si mettono quel giorno
    g.evaluate("""async () => { let i = 0; for (const p of Studio.pianiAttivi()) for (const x of p.giorni) for (const v of x.voci) if (Studio.dataVoce(v, x, p.id) < '2027-01-06' && !v.speciale && ++i % 5 < 3) Studio.segnaStepAMano(v.k, p, true);
      for (let k = 0; k < 45; k++) { const d = piuGiorni(daYmd('2027-01-06'), k), feriale = d.getDay() % 6; for (const [a, z] of feriale ? [['09:00', '13:00'], ['14:00', '16:00'], ['18:00', '19:30']] : [['10:00', '12:30']]) Stato.salva({ id: 'im-' + k + a, type: 'evento', updatedAt: 0, titolo: 'Impegno', inizio: ymd(d) + 'T' + a, fine: ymd(d) + 'T' + z }); }
      await Stato.scritto(); }"""); g.evaluate(PRONTO, 'ai-r1')
    prima = g.evaluate(PROVE, '2027-01-06'); apri(g); salva(g); dopo = g.evaluate(PROVE, '2027-01-06'); ok(prima == dopo and '01-08📝' in prima and '01-09🔍' in prima, 'F7 tre piani e giornate piene: simulazione dell’8 e revisione del 9 restano', (prima, dopo)); c.close()
    # F8 (R45, ricette di D): tre piani, a 9 giorni con le sere sole, a 3 con calendario vuoto e pieno. Un piano aveva zero minuti il giorno della sua simulazione, e il foglio diceva «non c'è posto»
    # F9 (R45): due prove da 90 minuti in una sera di 120: una non ci sta, e il foglio lo dice con la frase approvata
    N4, P12 = {'maxOreGiorno': 4, 'livelloIntensita': 2}, {'maxOreGiorno': 12, 'livelloIntensita': 3, 'personalizzata': True}; SPARISCE = 'Sparisce il quiz cumulativo di Biology del 9 gennaio: quel giorno le ore non bastano.'
    for cal, gg, sim, opz in (('sere', 9, ('ai-r1', '01-08'), N4), ('vuoto', 3, ('ai-r2', '01-10'), N4), ('pieno', 3, ('ai-r2', '01-10'), N4), ('sere', 14, None, P12), ('sere', 7, None, P12), ('vuoto', 14, ('ai-r2', '01-10'), N4)):
        q = '%s calendario %s, %d giorni' % ('F8' if sim else 'F9', cal, gg); c = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce'); c.add_init_script(ORO); c.add_init_script(MASCOTTE_SPENTA); chiudi_rete(c, forza=True); g = c.new_page(); g.goto(BASE + 'index.html'); g.wait_for_selector('.tabbar')
        for cod, nome, n, eg, pid in (('FIS', 'Fisiologia', 10, 28, 'ai-r1'), ('BIO', 'Biology', 8, 33, 'ai-r2'), ('CHI', 'Chimica', 8, 40, 'ai-r3')):
            g.evaluate("c => Stato.salva({ id: 'mat-' + c[0], type: 'materia', updatedAt: 0, codice: c[0], nome: c[1] }, true)", [cod, nome])
            g.evaluate(CREA, [cod, nome, n, eg, {**opz, 'gradino': 1, 'finestreSettimanali': [{'giornoSettimana': x, 'oraInizio': '08:00', 'oraFine': '21:00'} for x in range(7)]}, pid])
        g.evaluate("async d => { await Stato.scritto(); localStorage.setItem('ora', d + 'T07:30:00Z'); }", GIORNO[gg]); g.reload(); g.wait_for_selector('.tabbar'); g.evaluate('async () => { await Studio.pronto(); }')
        g.evaluate("""async ([d0, cal]) => { for (let k = 0; k < (cal === 'vuoto' ? 0 : 45); k++) { const d = piuGiorni(daYmd(d0), k), l = cal === 'sere' ? [['08:00', '19:00']] : d.getDay() % 6 ? [['09:00', '13:00'], ['14:00', '16:00'], ['18:00', '19:30']] : [['10:00', '12:30']];
              for (const [a, z] of l) Stato.salva({ id: 'im-' + k + a, type: 'evento', updatedAt: 0, titolo: 'Impegno', inizio: ymd(d) + 'T' + a, fine: ymd(d) + 'T' + z, tuttoIlGiorno: false }); }
          let i = 0; for (const p of Studio.pianiAttivi()) for (const x of p.giorni) for (const v of x.voci) if (Studio.dataVoce(v, x, p.id) < d0 && !v.speciale && ++i % 5 < 3) Studio.segnaStepAMano(v.k, p, true); await Stato.scritto(); }""", [GIORNO[gg], cal]); g.evaluate(PRONTO, 'ai-r1')
        TUTTE = "oggi => Studio.pkPiani().filter(p => PianiAI.eAI(p)).flatMap(p => p.giorni.flatMap(g => g.data > oggi ? g.voci.filter(v => /~FIN~/.test(v.k)).map(v => p.id + ' ' + g.data.slice(5) + v.t.slice(0, 2)) : []))"
        prima = g.evaluate(TUTTE, GIORNO[gg]); n, t = apri(g); ok('posto per la simulazione' not in t, q + ': il foglio non dice che manca il posto', t[:500]); salva(g); dopo = g.evaluate(TUTTE, GIORNO[gg])
        # F11 (R50): le simulazioni accorciate sotto i 90 minuti, dal piano salvato, sono quelle che il foglio diceva. Nessuna: nessuna frase
        corte = g.evaluate("oggi => Studio.pkPiani().filter(p => PianiAI.eAI(p)).flatMap(p => p.giorni.flatMap(g => g.data < oggi ? [] : g.voci.filter(v => /^📝/.test(v.t) && v.min < 90).map(v => [nomeMateria(p.vincoliAI.materiaCodice), +g.data.slice(8), v.min])))", GIORNO[gg])
        giusto = lambda m, d, k: ('La simulazione di %s %s gennaio dura %d minuti invece di 120.' % (m, ('dell’%d' if d in (8, 11) else 'del %d') % d, k)) if len(corte) == 1 else '%s %s gennaio (%d)' % (m, ('l’%d' if d in (8, 11) else 'il %d') % d, k)
        ok(all(giusto(*x) in t for x in corte) and ('Queste simulazioni durano meno di 120 minuti: ' in t) == (len(corte) > 1) and (corte or 'invece di 120' not in t), q.replace('F8', 'F11').replace('F9', 'F11') + ': le simulazioni accorciate si dicono (%d)' % len(corte), (corte, t[:900]))
        if not sim: ok(sorted(set(prima) - set(dopo)) == ['ai-r2 01-09📚'] and SPARISCE in t, q + ': manca solo il cumulativo del 9, e il foglio lo dice', (sorted(set(prima) - set(dopo)), t[:600])); c.close(); continue
        ok('Sparisce' not in t, q + ': nessuna prova persa, nessuna frase', t[:500])
        ok(sim[0] + ' ' + sim[1] + '📝' in prima and not set(prima) - set(dopo), q + ': le prove dei tre piani restano nei loro giorni (%s)' % n, sorted(set(prima) - set(dopo))); c.close()
    # F10: dal foglio, «Ricalcola» due volte di fila senza studiare dà lo stesso calendario (giorno, ora, minuti). Dipendeva dal piano di prima: la quota di una lezione a metà (0,50 → 0,51) e i livelli già fatti letti col taglio salvato
    for ore, taglio, gg in ((4, 0, 14), (2, 5, 14)):
        c = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce'); c.add_init_script(MASCOTTE_SPENTA); chiudi_rete(c, forza=True); g = c.new_page(); g.clock.set_fixed_time('2026-12-14T08:00:00+01:00'); g.goto(BASE + 'index.html'); g.wait_for_selector('.tabbar')
        for cod, nome, n, eg, pid in (('FIS', 'Fisiologia', 10, 28, 'ai-r1'), ('BIO', 'Biology', 8, 33, 'ai-r2'), ('CHI', 'Chimica', 8, 40, 'ai-r3')):
            g.evaluate("c => Stato.salva({ id: 'mat-' + c[0], type: 'materia', updatedAt: 0, codice: c[0], nome: c[1] }, true)", [cod, nome])
            g.evaluate(CREA, [cod, nome, n, eg, {'maxOreGiorno': ore, 'livelloIntensita': 2, 'gradino': 1, 'finestreSettimanali': [{'giornoSettimana': x, 'oraInizio': '08:00', 'oraFine': '21:00'} for x in range(7)]}, pid])
        g.clock.set_fixed_time(GIORNO[gg] + 'T08:30:00+01:00'); g.evaluate("""async d0 => { for (let k = 0; k < 45; k++) { const d = ymd(piuGiorni(daYmd(d0), k)); Stato.salva({ id: 'im-' + k, type: 'evento', updatedAt: 0, titolo: 'Impegno', inizio: d + 'T08:00', fine: d + 'T19:00', tuttoIlGiorno: false }); }
          let i = 0; for (const p of Studio.pianiAttivi()) for (const x of p.giorni) for (const v of x.voci) if (Studio.dataVoce(v, x, p.id) < d0 && !v.speciale && ++i % 5 < 3) Studio.segnaStepAMano(v.k, p, true); await Stato.scritto(); }""", GIORNO[gg]); g.evaluate(PRONTO, 'ai-r1'); foto = []
        for giro in range(3):
            apri(g)
            x = g.locator('.pai-gradino[data-g="%d"][aria-pressed=false]' % taglio); x.count() and x.click()
            salva(g); foto.append(g.evaluate("() => Studio.pkPiani().filter(p => PianiAI.eAI(p)).flatMap(p => p.giorni.flatMap(x => x.voci.map(v => [x.data, v.ora, v.min, v.k.replace(/\\.r\\d+/, '')].join()))).sort()"))
        ok(len(foto[0]) > 50 and foto[0] == foto[1] == foto[2], 'F10 tre «Ricalcola» di fila, %d h, %s: stesso calendario' % (ore, 'taglio %d' % taglio if taglio else 'senza tagli'), [len(set(x) ^ set(y)) for x, y in zip(foto, foto[1:])]); c.close()
    # F9, la frase: un piano solo, più d'uno, «dell’8» e «dell’11», giorno tolto dai giorni di studio, data cambiata
    c, g = nuovo([BIO], GIORNO[14], INDIETRO); apri(g); r = g.evaluate("""() => { const P = (cod, date, o = {}) => { const tutti = [0, 1, 2, 3, 4, 5, 6].map(x => ({ giornoSettimana: x, oraInizio: '08:00', oraFine: '21:00' })), v = { materiaCodice: cod, dataTarget: '2027-01-23', giorniFinale: 7, finestreSettimanali: tutti };
        return { fuori: [], n: { vincoliAI: { ...v, finestreSettimanali: tutti.filter(x => x.giornoSettimana !== o.tolto) }, unita: [], giorni: (o.resta || []).map(d => ({ data: d, voci: [{ k: 'x~FIN~1', t: '📚 q' }] })) }, r: { data: o.data || '2027-01-23', rim: new Set(), s: { meta: [] }, p: { vincoliAI: v, giorni: date.map(d => ({ data: d, voci: [{ k: 'x~FIN~1', t: '📚 q' }] })) } } }; }, F = (...l) => ContiRicalcolo.avanti(l).join('|');
      return [F(P('BIO', ['2027-01-09'])), F(P('BIO', ['2027-01-08', '2027-01-11'])), F(P('BIO', ['2027-01-09']), P('ECO', ['2027-01-20'])), F(P('BIO', ['2027-01-09'], { tolto: 6 })), F(P('BIO', ['2027-01-09'], { data: '2027-02-01' })), F(P('BIO', ['2027-01-09'], { resta: ['2027-01-09'] }))]; }""")
    ok(r[0] == 'Sparisce il quiz cumulativo del 9 gennaio: quel giorno le ore non bastano.' and r[1] == 'Spariscono i quiz cumulativi dell’8 gennaio e dell’11 gennaio: in quei giorni le ore non bastano.', 'F9 un piano solo: senza materia, «dell’8» e «dell’11»', r)
    ok(r[2].startswith('Spariscono i quiz cumulativi di Biologia del 9 gennaio e di ') and r[2].endswith(' del 20 gennaio: in quei giorni le ore non bastano.') and r[3:] == ['', '', ''], 'F9 due piani; giorno tolto, data cambiata o quiz rimasto: niente frase', r)
    # F11, le frasi approvate dall'utente il 26/12: oggi (simulazione e quiz, uno o più piani) e durata; «quel giorno» solo se il giorno è uno
    r = g.evaluate("""() => { const oggi = ymd(new Date()), P = (cod, o = {}) => { const v = { materiaCodice: cod, dataTarget: '2027-01-23', giorniFinale: 7, finestreSettimanali: [0, 1, 2, 3, 4, 5, 6].map(x => ({ giornoSettimana: x, oraInizio: '08:00', oraFine: '21:00' })) }, G = l => (l || []).map(([d, t, min]) => ({ data: d === 'oggi' ? oggi : d, voci: [{ k: 'x~FIN~' + d, t: t + ' x', min: min || 120, speciale: true }] }));
        return { fuori: [], n: { vincoliAI: v, unita: [], giorni: G(o.dopo), nota: o.nota }, r: { data: '2027-01-23', rim: new Set(), s: { meta: [] }, p: { id: 'ai-' + cod, vincoliAI: v, giorni: G(o.prima) } } }; }, F = (...l) => ContiRicalcolo.avanti(l).join('|');
      const S = { prima: [['oggi', '📝']] }, Q = { prima: [['oggi', '📚']] }, N = (g, fine) => 'Non c’è posto per la simulazione ' + g + ': libera un po’ di tempo ' + fine + ', poi ricalcola.', sim = { dopo: [['2027-01-20', '📝']] };
      return [F(P('BIO', S)), F(P('BIO', S), P('ECO', S)), F(P('BIO', Q), P('ECO')), F(P('BIO', Q), P('ECO', Q)), F(P('BIO', { ...S, dopo: [['oggi', '📝']] })), F(P('BIO', { dopo: [['2027-01-08', '📝', 75]] })), F(P('BIO', { dopo: [['2027-01-08', '📝', 75], ['2027-01-05', '📝', 40]] })), F(P('BIO', { dopo: [['2027-01-08', '📝', 90]] })),
        ContiRicalcolo.perse([P('BIO', { ...sim, nota: N('dell’8 gennaio', 'quel giorno') }), P('ECO', { ...sim, nota: N('del 5 gennaio e dell’8 gennaio', 'in quei giorni') })]), ContiRicalcolo.perse([P('BIO', { ...sim, nota: N('dell’8 gennaio', 'quel giorno') }), P('ECO', { ...sim, nota: N('dell’8 gennaio', 'quel giorno') })])]; }""")
    eco = g.evaluate("() => nomeMateria('ECO')"); L = ', libera un po’ di tempo, poi ricalcola.'
    ok(r[:5] == ['Oggi non c’è posto per la simulazione: se non l’hai già fatta' + L, 'Oggi non c’è posto per le simulazioni di Biologia e %s: se non le hai già fatte' % eco + L, 'Oggi non c’è posto per il quiz cumulativo di Biologia: se non l’hai già fatto' + L, 'Oggi non c’è posto per i quiz cumulativi di Biologia e %s: se non li hai già fatti' % eco + L, ''], 'F11 la prova di oggi che sparisce si dice; quella che resta no', r[:5])
    ok(r[5:8] == ['La simulazione dell’8 gennaio dura 75 minuti invece di 120.', 'Queste simulazioni durano meno di 120 minuti: l’8 gennaio (75), il 5 gennaio (40).', ''], 'F11 durata: una, due, nessuna sotto i 90 minuti', r[5:8])
    ok('tempo in quei giorni' in r[8] and 'tempo quel giorno' in r[9], 'F11 «in quei giorni» se i giorni sono più d’uno, contando tutti i piani', r[8:]); c.close()
    b.close()
srv.shutdown(); print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK'); raise SystemExit(1 if err else 0)
