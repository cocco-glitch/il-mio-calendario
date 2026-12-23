"""Una materia sola anche con codici diversi (C7) e materiali di un piano rifatto (C8). 22/12/2026, regressione di D, via B. Dati sintetici.
Piano e corso possono avere la stessa materia con codici diversi («Economics» ECO ed ECN; «Fisiologia» FIS e FSL), timer e quiz anche solo il nome.
- C7a % del piano da tutti i piani della materia; C7b ricordo anche se i dati stanno sotto l'altro codice; C7c risposte dei quiz sommate prima di dire «debole»;
- C7d argomenti del corso e C7e schede, una volta sola; C7f minuti (timer e lezioni) e colori; corso senza piano: una card sola;
- C7g materia rinominata: tutto resta insieme col nome nuovo; C7h due materie diverse (anche con titoli e codici simili) NON si uniscono;
- C7i da spenta, Progressi: una card per materia, con gli stessi numeri; senza codici doppi niente cambia;
- R4 (giro dopo) anche Preparazione, dossier dei quiz, vicinanza dell'esame nella coda, esame unito al suo piano e argomenti d'esame: codice o nome, non il codice grezzo;
- R1 piano rifatto: ricordo per argomento (Memoria, previsione d'esame) e quiz pronti dell'unità contano i materiali del piano di prima, una volta sola;
- C8 piano eliminato e rifatto con un altro id: quiz e mazzo sotto l'argomento con lo stesso titolo, solo se il vecchio piano non c'è più, il titolo è uno solo e la materia è la stessa.
Uso: python3 test/studio_materie.py (IMC_TEST_DIST = un'altra build)"""
from playwright.sync_api import sync_playwright
import os
from comune import servi, ruolo_url, chiudi_rete
QUI = os.path.dirname(os.path.abspath(__file__)); srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(QUI, '..', 'dist')); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
# Un corso a schede con un altro codice; una scheda fatta su due; una sua memoria di ripasso; un timer sul codice del corso e uno scritto per nome
CORSO = """([cod, nome, tit]) => { const s = r => Stato.salva({ updatedAt: 0, ...r }, true), g = n => ymd(piuGiorni(oggi(), n)), k = cod + '97.1';
  s({ id: 'mat-' + cod, type: 'materia', codice: cod, nome, colore: '#aa3355' });
  s({ id: 'pk-corso-' + cod, type: 'pacchetto', contenuto: { tipo: 'step', id: 'corso-' + cod, step: 97, titolo: 'Corso ' + nome, aggiornato: '', proprio: true, risorse: { libri: {}, quiz: {} }, materie: [{ m: cod, nome, libro: '', sottostep: [{ k, n: '97.1', titolo: tit,
    microstep: [{ n: '97.1.1', titolo: 'x', schede: [1, 2].map(i => ({ id: k + '.1-' + i, k: i, n: 2, titolo: 'Scheda ' + i, tipo: 'P', problemi: false, pagine: i + '-' + i, quizFile: '' })) }] }] }] } });
  s({ id: 'prog-' + k + '.1-1', type: 'progresso', fatta: true, data: g(-1), punteggio: 90 }); s({ id: 'mem-sub-' + k, type: 'memoria', er: 'sub:' + k, s: 9, d: 5, n: 2, due: g(5), ultimo: g(-1) });
  s({ id: 'sess-c' + cod, type: 'sessione', data: g(0), minuti: 40, m: cod }); s({ id: 'sess-n' + cod, type: 'sessione', data: g(-1), minuti: 7, m: nome }); }"""
CARD = "nome => { UI.progVista = 'ora'; vai('progressi'); return [...document.querySelectorAll('.sn > .card')].filter(c => c.querySelector('h2')?.textContent === nome).map(c => c.textContent.replace(/\\s+/g, ' ')); }"
MAT = "() => Object.fromEntries(Materiali.tutto().l.map(m => [m.id, m.u]))"
with sync_playwright() as p:
    b = p.chromium.launch()
    def pagina(acceso=True):
        ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); chiudi_rete(ctx, forza=True)
        g = ctx.new_page(); g.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); g.goto(ruolo_url(BASE + 'index.html', 'ospite')); g.wait_for_selector('.tabbar'); g.evaluate(open(os.path.join(QUI, 'semina_studio.js'), encoding='utf-8').read())
        if acceso: g.evaluate("() => { const i = imp(); i.strutturaNuova = true; Stato.salva(i); UI.progVista = 'ora'; vai('progressi'); }"); g.wait_for_selector('.sn-debole .sn-grande, .sn-debole .tenue')
        return g
    for nome, cod, cod2, tit in (('Economics', 'ECO', 'ECN', 'Supply and demand'), ('Fisiologia', 'FIS', 'FSL', 'Ormoni e recettori')):
        pg = pagina(); prima = pg.evaluate(CARD, nome); quante = pg.locator('.sn > .card').count(); pg.evaluate(CORSO, [cod2, nome, tit]); c = pg.evaluate(CARD, nome)
        ok(len(prima) == len(c) == 1 and pg.locator('.sn > .card').count() == quante and c[0].count(tit) == 1 and '1/2schede' in c[0].replace(' schede', 'schede') and '1 argomento' in c[0], 'C7d-e %s: una card sola, con gli argomenti e le schede del corso (%s)' % (nome, c))
        # C7a secondo piano, tutto fatto, con l'altro codice
        pc = pg.evaluate("""cod => { const r = Stato.prendi('pk-ai-eco'), c = structuredClone(r.contenuto), g = ymd(oggi()); c.id = 'ai-due'; c.titolo = 'Secondo piano'; c.vincoliAI.materiaCodice = cod; c.unita = [{ ...c.unita[0], titolo: 'Titolo solo suo' }]; c.giorni = [{ data: g, voci: [1, 2, 3].map(L => ({ k: cod + '~due~U1~L' + L + '-1', t: 'Titolo solo suo · L' + L + ' x', uid: 'U1', livelloCognitivo: L, min: 40 })) }]; PianiAI.salvaPiano(c);
          for (const v of c.giorni[0].voci) Studio.segnaStepAMano(v.k, { id: 'ai-due' }, true); const pp = Studio.pianiAttivi().filter(p => p.id === 'ai-due' || p.vincoliAI.materiaCodice === (cod === 'ECN' ? 'ECO' : 'FIS')).flatMap(p => p.giorni.flatMap(x => x.voci.filter(v => !v.speciale).map(v => Studio.stepFatto(v.k, p)))); return [pp.length, Math.round(pp.filter(Boolean).length * 100 / pp.length) + '%']; }""", cod2); c = pg.evaluate(CARD, nome)
        ok(len(c) == 1 and pc[1] in c[0] and pc[0] > 6, 'C7a %s: la percentuale conta i due piani (attesa %s su %s voci: %s)' % (nome, pc[1], pc[0], c[0][:110])); pg.evaluate("() => Stato.elimina('pk-ai-due')")
        # C7b: i ricordi sono la somma dei due codici
        r = pg.evaluate("([a, b, n]) => [a, b, n].map(x => Ripassi.ricordoMateria(x)?.n || 0).concat(Ripassi.materieConRicordo().filter(x => nomeMateria(x) === n).length)", [cod, cod2, nome])
        ok(r[0] == r[1] == r[2] > 1 and r[3] == 1, 'C7b %s: stesso ricordo dai due codici e dal nome (%s)' % (nome, r))
        # C7f
        pg.evaluate("() => { UI.progVista = 'memoria'; vai('progressi'); }"); pg.wait_for_selector('.sn-sette'); m = pg.evaluate("([a, b, n]) => [[...document.querySelectorAll('.sn-sette')].map(e => [...e.querySelectorAll('span')].map(x => x.textContent)).filter(x => x[0] === n), ...[a, b, n].map(x => minutiStudio(piuGiorni(oggi(), -6), oggi(), x)), minutiStudio(piuGiorni(oggi(), -6), oggi())]", [cod, cod2, nome])
        base = 225 + 90 if cod == 'FIS' else 0; tot = base + 47
        ok(len(m[0]) == 1 and m[1] == m[2] == m[3] == tot and m[4] == 225 + 90 + 47 and m[0][0][1].startswith('6 h 02 min' if base else '47 min'), 'C7f %s: i minuti dei due codici e del nome insieme, una volta (%s)' % (nome, m)); pg.context.close()
    # C7c
    pg = pagina(); q = pg.evaluate("""() => { const s = r => Stato.salva({ updatedAt: 0, ...r }, true); s({ id: 'mat-ECN', type: 'materia', codice: 'ECN', nome: 'Economics', colore: '#aa3355' }); const e = Stato.prendi('prog-qc-e1'), z = Stato.prendi('qc-e1'), d = (id, k, n, x) => { s({ ...z, id, voceId: '', pianoId: '', uid: '', ...x }); s({ ...e, id: 'prog-' + id, deboli: [['Trabocchetto', k, n]] }); };
      s({ ...e, deboli: [['Trabocchetto', 3, 5]] }); d('qc-n1', 1, 5, { materia: 'ECN' }); d('qc-n2', 0, 2, { materia: 'Economics' }); d('qc-n3', 0, 7, { materia: 'Economia aziendale' }); const g = puntiDeboli().gruppi.filter(x => x.chiave !== 'SIM').map(x => [x.nome, x.righe.filter(r => r.tipo === 'Trabocchetto').map(r => [r.ok, r.tot])]); return [g, tipiDeboli().filter(x => x.tipo === 'Trabocchetto').map(x => [nomeMateria(x.m), x.ok, x.tot])]; }""")
    ok(sorted(q[0]) == [['Economia aziendale', [[0, 7]]], ['Economics', [[4, 12]]], ['Fisiologia', [[3, 4]]]] and q[1] == [['Economics', 4, 12]], 'C7c 3/5 + 1/5 + 0/2 = 4/12, debole; «Economia aziendale» resta a parte (%s)' % q)
    # C7h: due materie diverse
    pg.evaluate(CORSO, ['ECX', 'Economics II', 'Game theory']); c, c2 = pg.evaluate(CARD, 'Economics'), pg.evaluate(CARD, 'Economics II')
    ok(len(c) == 1 and len(c2) == 1 and 'Game theory' in c2[0] and 'Game theory' not in c[0] and pg.evaluate("() => minutiStudio(oggi(), oggi(), 'ECX')") == 40 and pg.evaluate("() => minutiStudio(oggi(), oggi(), 'ECO')") == 0, 'C7h «Economics» ed «Economics II» restano due materie (%s)' % c2)
    # C7g: rinominata (un codice solo nel piano; quiz e timer col codice)
    pg.evaluate("() => { const r = Stato.prendi('mat-FIS'); Stato.salva({ ...r, nome: 'Fisiologia umana' }); }"); v, n = pg.evaluate(CARD, 'Fisiologia'), pg.evaluate(CARD, 'Fisiologia umana')
    ok(not v and len(n) == 1 and '17% del piano' in n[0].replace('17%del', '17% del') and '3 giuste su 10' in n[0] and pg.evaluate("() => minutiStudio(piuGiorni(oggi(), -6), oggi(), 'Fisiologia umana')") == 225, 'C7g rinominata: piano, punti deboli e minuti seguono il nome nuovo (%s)' % n); pg.context.close()
    # corsi senza piano
    pg = pagina(); pg.evaluate(CORSO, ['ECN', 'Economics', 'Supply and demand']); pg.evaluate(CORSO, ['ECK', 'Economics', 'Market failures']); pg.evaluate("() => { for (const x of Studio.pkPiani()) Stato.elimina('pk-' + x.id); vaiStudio('piano'); }")
    pg.evaluate("() => { for (const c of ['ECN', 'ECK']) Stato.salva({ id: 'prog-' + c + '97.1.1-2', type: 'progresso', fatta: true, data: ymd(oggi()), punteggio: 30, updatedAt: 0 }, true); }")
    c = pg.evaluate("() => [...document.querySelectorAll('.sn-piano .card, .sn > .card')].filter(x => x.querySelector('h2')?.textContent === 'Economics').map(x => x.innerText)")
    ok(len(c) == 1 and c[0].count('Supply and demand') == 1 and c[0].count('Market failures') == 1, 'C7 corsi senza piano: una card con gli argomenti dei due (%s)' % [x[:60] for x in c])
    e = pg.evaluate("() => [...vistaErrori().querySelectorAll('h2')].map(x => x.textContent).filter(x => /Economics/.test(x))"); ok(len(e) == 1 and e[0].endswith('Economics · 2'), 'C7 «Da rifare»: le schede dei due codici in un gruppo solo (%s)' % e); pg.context.close()
    # C7i da spenta
    pg = pagina(False); leggi = "() => { vaiStudio('statistiche'); return [...document.querySelectorAll('main .card')].filter(c => /schede fatte/.test(c.textContent) && c.querySelector('h2')).map(c => c.innerText.replace(/\\s+/g, ' ')); }"; pg.evaluate("() => vaiStudio('statistiche')"); pg.wait_for_selector('.debole-gruppo', state='attached'); a = pg.evaluate(leggi); pg.evaluate(CORSO, ['ECN', 'Economics', 'Supply and demand']); d = pg.evaluate(leggi); eco = [x for x in d if 'Economics' in x]
    ok(len(d) == len(a) and [x for x in d if 'Fisiologia' in x] == [x for x in a if 'Fisiologia' in x] and len(eco) == 1 and '1/2 schede fatte' in eco[0] and '47 min negli ultimi 7 giorni' in eco[0] and pg.evaluate("() => [...document.querySelectorAll('.st-argomenti')].filter(d => /Supply and demand/.test(d.textContent)).length") == 1, 'C7i da spenta: una card per materia, le altre identiche (%s)' % eco); pg.context.close()
    # R4
    pg = pagina(); pg.evaluate(CORSO, ['ECN', 'Economics', 'Supply and demand']); pg.evaluate(CORSO, ['ECX', 'Economics II', 'Game theory']); pg.evaluate("async () => { await caricaMotoreStudio(); await caricaStrumentiQuiz(); await caricaChunk('esito.js', () => typeof Esito !== 'undefined'); await caricaChunk('preparazione.js', () => typeof Preparazione !== 'undefined'); }")
    v = pg.evaluate("() => ['ECO', 'ECN', 'Economics', 'ECX'].map(m => CodaRipasso.vicinanza(m, ymd(oggi())))"); ok(v == [.25, .25, .25, 0], 'R4 coda: l’esame tra 45 giorni avvicina i ripassi dei due codici, non quelli di «Economics II» (%s)' % v)
    v = pg.evaluate("() => ['ECO', 'ECN'].map(m => Esito.argomenti({ chiave: '', chiavi: [], data: ymd(oggi()), nome: '', materie: [m] }).map(a => a[1]))"); ok(v == [['Supply and demand']] * 2, 'R4 argomenti d’esame della materia dai due codici (%s)' % v)
    v = pg.evaluate("""() => { const g = n => ymd(piuGiorni(oggi(), n)); Stato.salva({ id: 'es-eco', type: 'esame', updatedAt: 0, nome: 'Economics', data: g(45), materie: ['ECN'] }, true); return [esamiTutti().filter(e => e.data === g(45)).map(e => [e.nome, e.pianoId]), esamiNoti().filter(e => e.data === g(45)).length]; }"""); ok(v == [[['Economics', 'ai-eco']], 1], 'R4 l’esame col codice del corso è quello del piano, non un secondo esame (%s)' % v)
    v = pg.evaluate("""() => { const d = ymd(piuGiorni(oggi(), 45)), s = (id, m) => Stato.salva({ id, type: 'esitoesame', updatedAt: 0, chiave: 'p-ai-' + id, chiavi: ['p-ai-' + id], data: d, nome: nomeMateria(m), materie: [m], stato: 'rimandato' }, true), n = () => esamiTutti().filter(e => e.data === d).map(e => e.nome); Stato.elimina('es-eco'); s('vecchio', 'ECN'); const a = n(); s('altro', 'ECX'); return [a, n()]; }""")
    ok(v == [['Economics'], ['Economics', 'Economics II']], 'R4 l’esito di un piano che non c’è più va all’esame della stessa materia, non a un’altra (%s)' % v)
    pg.evaluate("() => { Stato.elimina('vecchio'); Stato.elimina('altro'); Stato.salva({ id: 'es-eco', type: 'esame', updatedAt: 0, nome: 'Economics', data: ymd(piuGiorni(oggi(), 45)), materie: ['ECN'] }, true); }")
    v = pg.evaluate("() => ['ECO', 'ECN', 'ECX'].map(m => StrumentiQuiz.datiDossier(nomeMateria(m), m)).map(d => [d.giorniEsame, d.minutiGiorno])"); ok(v == [[45, 23.5], [45, 23.5], [None, 23.5]], 'R4 dossier dei quiz: minuti al giorno ed esame dai due codici (%s)' % v)
    pg.evaluate("() => Preparazione.apri()"); pg.wait_for_selector('.preparazione [data-prep=programma]'); s = pg.locator('.preparazione select[aria-label="Materia della preparazione"]'); v = s.locator('option').all_inner_texts()
    s.select_option(label='Economics'); pg.wait_for_function("() => /di 2 schede/.test(document.querySelector('.preparazione [data-prep=programma]')?.textContent || '')", timeout=8000) if v.count('Economics') == 1 else None
    t = pg.locator('.preparazione').inner_text(); ok(v.count('Economics') == v.count('Economics II') == 1 and '1 di 2 schede' in t and 'di 7 argomenti del programma' in t, 'R4 Preparazione: una voce per materia, con piano e corso insieme (%s, %s)' % (v, [x for x in t.split('\n') if 'schede' in x or 'argomenti' in x][:3])); pg.context.close()
    # R1
    ARG = "([pid, d]) => Object.fromEntries(Esito.argomenti({ chiave: '', chiavi: [], data: ymd(piuGiorni(oggi(), d)), nome: '', materie: [], pianoId: pid }).map(a => [a[0], a.slice(2, 6)]))"; MEM = "() => { UI.progVista = 'memoria'; vai('progressi'); const c = [...document.querySelectorAll('.sn .card')].find(x => /Ricordo per argomento/.test(x.textContent)); return [...c.querySelectorAll('.voce-lista')].map(x => x.innerText.replace(/\\s+/g, ' ')); }"
    RIFAI = """([via, cod]) => { const r = Stato.prendi('pk-ai-fis'), c = JSON.parse(JSON.stringify(r.contenuto).replaceAll('~fis~', '~nuo~')); c.id = 'ai-nuo'; c.unita = c.unita.slice(0, 3); c.vincoliAI.materiaCodice = cod; if (via) Stato.elimina(r.id); PianiAI.salvaPiano(c); }"""
    PRONTI = "pid => { const p = Studio.pkPiani().find(x => x.id === pid); return quizUnita(p, p.giorni.flatMap(g => g.voci).find(v => v.uid === 'U1')).map(r => r.id); }"
    pg = pagina(); pg.evaluate("() => caricaChunk('esito.js', () => typeof Esito !== 'undefined')"); a, a20, m0 = pg.evaluate(ARG, ['ai-fis', 0]), pg.evaluate(ARG, ['ai-fis', 20]), pg.evaluate(MEM); pg.evaluate(RIFAI, [True, 'FIS']); d, d20, m1 = pg.evaluate(ARG, ['ai-nuo', 0]), pg.evaluate(ARG, ['ai-nuo', 20]), pg.evaluate(MEM); q = [x for x in m0 if 'Membrana' in x]
    ok(a['U1'][0] and a['U1'][1] > 20 and d['U1'] == a['U1'] and d20['U1'] == a20['U1'] and d['U3'][0] is None, 'R1 piano rifatto: stesso ricordo e stessa previsione, contati una volta (%s → %s)' % (a['U1'], d['U1']))
    ok(len(q) == 1 and [x for x in m1 if 'Membrana' in x] == q and 'carte per oggi' in q[0], 'R1 Progressi › Memoria mostra l’argomento con le stesse carte per oggi (%s → %s)' % (q, m1)); v = pg.evaluate(PRONTI, 'ai-nuo'); ok(v == ['qc-f1'], 'R1 i quiz pronti dell’unità ci sono ancora (%s)' % v); pg.context.close()
    pg = pagina(); pg.evaluate("() => caricaChunk('esito.js', () => typeof Esito !== 'undefined')"); pg.evaluate(RIFAI, [False, 'FIS']); d, v = pg.evaluate(ARG, ['ai-nuo', 0]), pg.evaluate(PRONTI, 'ai-nuo'); ok(d['U1'][0] is None and d['U1'][1] == 0 and v == [], 'R1 se il piano di prima c’è ancora, il nuovo non prende i suoi dati (%s, %s)' % (d['U1'], v)); pg.context.close()
    # C8
    pg = pagina(); a = pg.evaluate(MAT)
    RIFAI = """([via, cod]) => { const r = Stato.prendi('pk-ai-fis'), c = JSON.parse(JSON.stringify(r.contenuto).replaceAll('~fis~', '~nuo~')); c.id = 'ai-nuo'; c.unita = c.unita.slice(0, 3); c.vincoliAI.materiaCodice = cod; if (via) Stato.elimina(r.id); PianiAI.salvaPiano(c); }"""
    pg.evaluate("() => { const z = Stato.prendi('qc-f2'); Stato.salva({ ...z, titolo: 'Potenziale d’azione e canali voltaggio-dipendenti · L3 Applicazione' }, true); }"); m0 = pg.evaluate("() => { const m = Stato.prendi(mazzoPiano('ai-fis', 'U1')); return [m.padre, m.nome, m.id]; }"); pg.evaluate(RIFAI, [True, 'FIS']); d = pg.evaluate(MAT); mz = m0[2]
    ok(a['qc-f1'] == 'fis~U1' and d['qc-f1'] == 'nuo~U1' and d['qc-f2'] == 'nuo~U2' and d[mz] == 'nuo~U1' and d['qc-e1'] == 'eco~U1', 'C8 piano rifatto: quiz e mazzo sotto l’argomento con lo stesso titolo (%s)' % {k: d[k] for k in ('qc-f1', 'qc-f2', mz)})
    ok(pg.evaluate("() => { const m = Stato.prendi(mazzoPiano('ai-fis', 'U1')); return [m.padre, m.nome, m.id]; }") == m0 and pg.evaluate("() => [Stato.prendi('qc-f1').pianoId, Materiali.stato('nuo~U1').quiz, Materiali.stato('nuo~U1').carte]") == ['ai-fis', 1, 1], 'C8 il materiale non si sposta e i pallini non dicono più «da creare»')
    pg.evaluate("() => { const r = Stato.prendi('pk-ai-eco'), c = structuredClone(r.contenuto); c.unita[1].titolo = 'Membrana e trasporto'; Stato.salva({ ...r, contenuto: c }); }"); d = pg.evaluate(MAT); ok(d['qc-f1'] == '' and d[mz] == '', 'C8 titolo in due unità: nel dubbio «Senza argomento» (%s)' % [d['qc-f1'], d[mz]]); pg.context.close()
    # titolo doppio nella stessa materia; poi il piano vecchio c'è ma ha perso l'unità: il materiale resta suo, non passa a un altro piano
    pg = pagina(); pg.evaluate(RIFAI, [True, 'FIS']); pg.evaluate("() => { const r = Stato.prendi('pk-ai-nuo'), c = structuredClone(r.contenuto); c.unita[2].titolo = c.unita[0].titolo; Stato.salva({ ...r, contenuto: c }); }"); d = pg.evaluate(MAT)
    ok(d['qc-f1'] == '' and d[mz] == '', 'C8 titolo doppio nella stessa materia: «Senza argomento» (%s)' % [d['qc-f1'], d[mz]]); pg.context.close()
    pg = pagina(); pg.evaluate(RIFAI, [False, 'FIS']); pg.evaluate("() => { const r = Stato.prendi('pk-ai-fis'), c = structuredClone(r.contenuto); c.unita = c.unita.filter(u => u.uid !== 'U1'); Stato.salva({ ...r, contenuto: c }); }"); d = pg.evaluate(MAT)
    ok(d['qc-f1'] == '' and d[mz] == '', 'C8 piano vecchio vivo ma senza l’unità: quiz e mazzo non passano a un altro piano (%s)' % [d['qc-f1'], d[mz]]); pg.context.close()
    pg = pagina(); pg.evaluate(RIFAI, [True, 'FIS']); pg.evaluate("() => { for (const q of Stato.tutti('qcreato')) if (q.pianoId === 'ai-fis') Stato.elimina(q.id); }"); d = pg.evaluate(MAT); ok(d[mz] == 'nuo~U1', 'C8 senza quiz, la materia del mazzo la dice la lapide del piano (%s)' % d[mz]); pg.context.close()
    pg = pagina(); pg.evaluate(RIFAI, [False, 'FIS']); d = pg.evaluate(MAT); ok(d['qc-f1'] == 'fis~U1' and d[mz] == 'fis~U1', 'C8 il vecchio piano c’è ancora: niente cambia (%s)' % d['qc-f1']); pg.context.close()
    pg = pagina(); pg.evaluate(RIFAI, [True, 'ECO']); d = pg.evaluate(MAT); ok(d['qc-f1'] == '' and d[mz] == '', 'C8 stesso titolo ma un’altra materia: quiz e mazzo restano «Senza argomento» (%s)' % [d['qc-f1'], d[mz]])
    pg.evaluate("() => { const r = Stato.prendi('pk-ai-nuo'), c = structuredClone(r.contenuto); c.vincoliAI.materiaCodice = 'FIS'; Stato.salva({ ...r, contenuto: c }); Stato.rec.delete('pk-ai-fis'); }"); d = pg.evaluate(MAT); ok(d[mz] == 'nuo~U1', 'C8 lapide del piano già scaduta: la materia del mazzo la dice un quiz di quel piano (%s)' % d[mz])
    pg.evaluate("() => { for (const q of Stato.tutti('qcreato')) if (q.pianoId === 'ai-fis') Stato.elimina(q.id); }"); d = pg.evaluate(MAT); ok(d[mz] == '', 'C8 nessuno dice di che materia era il mazzo: resta «Senza argomento» (%s)' % [d[mz]]); pg.context.close()
    b.close()
print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
