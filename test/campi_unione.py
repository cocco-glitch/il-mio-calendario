"""Impostazioni e schede fatte cambiate su due dispositivi prima della sincronizzazione (22/12/2026): si uniscono campo per campo (UnioneCampi,
src/03-modello.ts), non «vince l'ultimo». Prima un tema cambiato sull'iPhone annullava i ripassi al giorno cambiati sull'iPad, e un tocco su un
dispositivo nuovo prima della prima sync riportava tutto ai predefiniti, anche sugli altri.
- C1 due dispositivi veri con un Drive finto: impostazioni diverse, dispositivo nuovo, nota e voto della stessa scheda, note scritte su tutt'e due, riga
  tolta che non torna, «Annulla» del quiz che resta annullato; C1b dopo l'unione le sync non ricaricano niente;
- C2 casi generati con seme fisso, 3 dispositivi che si scambiano le copie in ordine sparso: per ogni campo resta l'ultimo cambio fatto, tutti uguali;
- C6 l'utente di oggi: impostazioni vecchie, senza ore, contro un dispositivo nuovo che ne tocca una prima della prima sync, nei due ordini di arrivo;
- C7 due copie senza ore: come «vince l'ultimo», uguale sui due; C8 un dispositivo con l'app vecchia: nessun errore, nessun campo perso, solo «vince l'ultimo»
  (in locale CAMPI_DIST_VECCHIA = una build di prima; senza, si spegne UnioneCampi); C9 «Visibili» scelto su uno e un'altra impostazione sull'altro;
- C10 ciò che è acceso non si spegne e ciò che è spento non si riaccende; C11 stesso millesimo; C12 «Solo mancanti» e «Ripristina» del backup;
- C13 le impostazioni rimesse ai predefiniti per un altro account non sono scelte: non battono quelle vere;
- C14 due dispositivi che si sincronizzano insieme: il secondo copre il file del primo, che a parità di data non rispediva la sua modifica (trovato da B);
- C15 record identici alla nuvola: nessun confronto lento (a ogni lettura intera sono quasi tutti), conti dell'import invariati;
- C16 lo stesso difetto di C14 per statistiche dei quiz e lezioni;
- C3 una sync arrivata mentre si ha in mano l'oggetto vecchio non perde né l'arrivo né il cambio; C4 record scritti da una versione vecchia, lapidi,
  account diversi, «Ripristina»: come prima; C5 aiuti visti: unione per insieme; il voto e i suoi punti deboli vanno insieme.
Dati sintetici. Simulati: Google Drive e accesso (test/sync.py)."""
import json, os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, chiudi_rete
QUI = os.path.dirname(os.path.abspath(__file__)); srv, BASE = servi(); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
src = open(os.path.join(QUI, 'sync.py'), encoding='utf8').read(); FINTO = src[src.index('FINTO = r"""') + 12:]; FINTO = FINTO[:FINTO.index('"""')]

with sync_playwright() as p:
    b = p.chromium.launch()
    def pagina(nome, drive=None):
        ctx = b.new_context(bypass_csp=True, service_workers='block', viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome')
        if drive is None: chiudi_rete(ctx, forza=True)
        else:
            for u in ('**/accounts.google.com/**', '**/apis.google.com/**'): ctx.route(u, lambda r: r.fulfill(status=200, content_type='application/javascript', body='// finto'))
        pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append(nome + ' pageerror: ' + str(e)))
        if drive is not None: pg.add_init_script('window.__drive = ' + json.dumps(drive) + ';' + FINTO)
        return pg

    # ---------- C1: due dispositivi veri con lo stesso Drive ----------
    drive = {'files': {}, 'next': 1, 'log': []}
    def acceso(nome): x = pagina(nome, drive); x.goto(BASE + 'index.html'); x.wait_for_selector('.tabbar'); return x
    def sync(x):
        x.evaluate("d => { Object.assign(window.__drive, d); window.__drive.log = []; }", drive); x.evaluate("() => Drive.sincronizza(true)"); x.wait_for_function("() => Drive.stato.sync === 'ok'")
        d = x.evaluate("() => window.__drive"); drive.update(files=d['files'], next=d['next']); return sum('/upload/' in l for l in d['log'])
    def dopo(x, js):   # le scritture dei due dispositivi hanno ore diverse, in quest'ordine
        x.evaluate("() => { const t = Date.now(); while (Date.now() < t + 3); }"); return x.evaluate(js)
    IMP = "() => { const i = imp(); return [i.ritenzione, i.tema, i.accento, i.vistaIniziale, i.ripassoMinuti]; }"
    PROG = "() => JSON.parse(JSON.stringify(Studio.prog('C-3.1.1-1') || null))"
    A = acceso('A'); dopo(A, "() => { const i = imp(); i.ritenzione = .85; i.accento = '#2fbf8f'; i.ripassoMinuti = 20; return Stato.salva(i); }"); sync(A)
    B = acceso('B'); sync(B)
    dopo(A, "() => { const i = imp(); i.ritenzione = .95; return Stato.salva(i); }"); dopo(B, "() => { const i = imp(); i.tema = 'scuro'; return Stato.salva(i); }")
    sync(A); sync(B); sync(A); a, bb = A.evaluate(IMP), B.evaluate(IMP)
    ok(a == bb == [.95, 'scuro', '#2fbf8f', 'oggi', 20], 'C1 ritenzione su un dispositivo, tema sull’altro: restano tutt’e due i cambi (%s, %s)' % (a, bb))
    dopo(A, "() => { const i = imp(); i.tema = 'chiaro'; return Stato.salva(i); }"); dopo(B, "() => { const i = imp(); i.tema = 'auto'; return Stato.salva(i); }"); sync(B); sync(A); sync(B)
    ok(A.evaluate(IMP) == B.evaluate(IMP) and A.evaluate(IMP)[1] == 'auto', 'C1 stesso campo cambiato su tutt’e due: resta l’ultimo (%s)' % A.evaluate(IMP))
    N = acceso('nuovo'); prima = N.evaluate(IMP); dopo(N, "() => { const i = imp(); i.vistaIniziale = 'mese'; return Stato.salva(i); }"); sync(N); sync(A); sync(B)
    ok(N.evaluate(IMP) == A.evaluate(IMP) == B.evaluate(IMP) == [.95, 'auto', '#2fbf8f', 'mese', 20], 'C1 dispositivo nuovo con un tocco prima della prima sync: passa solo quello, il resto non torna ai predefiniti (era %s, ora %s)' % (prima, A.evaluate(IMP)))

    dopo(A, "() => Studio.segna('C-3.1.1-1', { nota: 'rivedere la glicolisi' })"); dopo(B, "() => Studio.segna('C-3.1.1-1', { fatta: true, data: '2026-12-20', punteggio: 80, deboli: [['richiamo', 1, 3]] })")
    sync(A); sync(B); sync(A); a, bb = A.evaluate(PROG), B.evaluate(PROG)
    ok(a == bb and a.get('nota') == 'rivedere la glicolisi' and a.get('punteggio') == 80 and a['fatta'] is True and a['deboli'] == [['richiamo', 1, 3]], 'C1 nota su un dispositivo e voto sull’altro: restano tutt’e due (%s)' % {k: a.get(k) for k in ('nota', 'punteggio', 'fatta', 'deboli')})
    agg = "r => { const p = Studio.prog('C-3.1.1-1'); Studio.segna('C-3.1.1-1', { nota: p.nota + '\\n' + r }); }"
    A.evaluate(agg, 'Errori rifatti 20/12: 4/5'); B.evaluate(agg, 'Verifica concetti 21/12: 3/4'); sync(A); sync(B); sync(A); a, bb = A.evaluate(PROG), B.evaluate(PROG)
    ok(a == bb and sorted(a['nota'].split('\n')) == ['Errori rifatti 20/12: 4/5', 'Verifica concetti 21/12: 3/4', 'rivedere la glicolisi'], 'C1 una riga nella nota su ogni dispositivo: ci sono tutte, una volta (%r)' % a['nota'])
    dopo(A, "() => Studio.segna('C-3.1.1-1', { nota: 'Verifica concetti 21/12: 3/4' })"); dopo(B, "() => Studio.segna('C-3.1.1-1', { punteggio: 90 })"); sync(A); sync(B); sync(A); a, bb = A.evaluate(PROG), B.evaluate(PROG)
    ok(a == bb and a['nota'] == 'Verifica concetti 21/12: 3/4' and a['punteggio'] == 90, 'C1 righe tolte apposta: non tornano, anche se l’altro dispositivo ha salvato dopo (%r, %s)' % (a['nota'], a['punteggio']))
    dopo(A, "() => { window.__annulla = Cattura.salva('C-3.1.1-1', { pct: 40, giuste: 4, totale: 10, errori: true }, undefined, true); }"); sync(A); sync(B); con = B.evaluate(PROG)['nota']
    dopo(A, "() => window.__annulla()"); sync(A); sync(B); a, bb = A.evaluate(PROG), B.evaluate(PROG)
    ok('Errori rifatti' in con and a == bb and a['nota'] == 'Verifica concetti 21/12: 3/4', 'C1 «Annulla» dopo una sync: la riga sparisce anche sull’altro (era %r, ora %r)' % (con, bb['nota']))
    dopo(A, "() => { window.__annulla = Cattura.salva('C-3.1.1-1', { pct: 40, giuste: 4, totale: 10, errori: true }, undefined, true); }"); dopo(B, "() => Studio.segna('C-3.1.1-1', { punteggio: 95 })"); dopo(A, "() => window.__annulla()")
    sync(A); sync(B); sync(A); a, bb = A.evaluate(PROG), B.evaluate(PROG)
    ok(a == bb and a['punteggio'] == 95 and 'Errori' not in a['nota'], 'C1 «Annulla» toglie solo ciò che aveva scritto: il voto dato intanto sull’altro resta (%s, %r)' % (a['punteggio'], a['nota']))
    dopo(A, "() => { const i = imp(); i.tema = 'chiaro'; return Stato.salva(i); }"); dopo(B, "() => { const i = imp(); i.tema = 'scuro'; return Stato.salva(i); }"); dopo(A, "() => { const i = imp(); i.ripassoMinuti = 40; return Stato.salva(i); }")
    sync(A); sync(B); sync(A); a, bb = A.evaluate(IMP), B.evaluate(IMP)
    ok(a == bb and a[1] == 'scuro' and a[4] == 40, 'C1 un secondo salvataggio non rinfresca l’ora dei cambi di prima (%s)' % a)
    for x in (A, B, N, A, B, N): sync(x)
    fermi = [sync(x) for x in (A, B, N, A)]; ok(fermi == [0, 0, 0, 0], 'C1b poi nessuna sync ricarica niente (%s)' % fermi)

    # ---------- C2: casi generati ----------
    pg = pagina('banco'); pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    pg.evaluate(r"""() => { window.cp = x => JSON.parse(JSON.stringify(x)); window.seme = s => () => { s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
      window.cambia = (r, mod, t) => { const n = { ...cp(r), ...cp(mod), updatedAt: Math.max(t, r.updatedAt + 1) }; for (const k in mod) if (mod[k] === undefined) delete n[k]; UnioneCampi.segna(n, r); return n; }; }""")
    r = pg.evaluate(r"""() => { const o = { casi: 0, sbagliati: 0, diversi: 0, mossi: 0, simmetria: 0, idem: 0, es: '' }, K = ['tema', 'accento', 'scala', 'ntfy', 'widget'];
      for (let s = 1; s <= 600; s++) { const c = seme(s), base = { id: 'impostazioni', type: 'impostazioni', updatedAt: 1000, tema: 'auto', accento: '#000' }; let t = 1e6;
        const D = [cp(base), cp(base), cp(base)], vero = { tema: 'auto', accento: '#000' };
        const unisci = (i, j) => { const x = UnioneCampi.unisci(D[i], D[j]), y = UnioneCampi.unisci(D[j], D[i]); const senza = z => ({ ...z, updatedAt: 0, mt: { ...z.mt, '*': 0 } }); if (!StatQC.uguali(senza(x), senza(y))) o.simmetria++; D[i] = cp(x); };
        for (let m = 0; m < 14; m++) { t += 1000; const i = Math.floor(c() * 3);
          if (c() < .55) { const k = K[Math.floor(c() * K.length)], v = c() < .15 ? undefined : k === 'widget' ? ['w' + m] : k + m; if (v === undefined && D[i][k] === undefined) continue;   // togliere ciò che qui non c'è non è un cambio
            D[i] = cambia(D[i], { [k]: v }, t); if (v === undefined) delete vero[k]; else vero[k] = v; }
          else unisci(i, (i + 1 + Math.floor(c() * 2)) % 3); }
        for (let g = 0; g < 3; g++) for (const [i, j] of [[0, 1], [1, 2], [2, 0], [1, 0], [2, 1], [0, 2]]) unisci(i, j);
        o.casi++; const campi = z => { const w = {}; for (const k of K) if (z[k] !== undefined) w[k] = z[k]; return w; };
        if (!D.every(z => StatQC.uguali(campi(z), vero))) { o.sbagliati++; o.es = o.es || JSON.stringify([s, vero, D.map(campi)]); }
        if (!StatQC.uguali(D[0], D[1]) || !StatQC.uguali(D[1], D[2])) o.diversi++;
        const era = D.map(cp); unisci(0, 1); unisci(1, 2); unisci(2, 0); if (!StatQC.uguali(era, D)) o.mossi++;
        if (!StatQC.uguali(UnioneCampi.unisci(D[0], cp(D[0])), D[0])) o.idem++; }
      return o; }""")
    ok(r['casi'] == 600 and r['sbagliati'] == 0, 'C2 %d casi: per ogni campo resta l’ultimo cambio fatto, cancellazioni comprese (%d sbagliati %s)' % (r['casi'], r['sbagliati'], r['es'][:200]))
    ok(r['diversi'] == r['mossi'] == r['simmetria'] == r['idem'] == 0, 'C2 le tre copie finiscono identiche, non conta chi unisce, poi non cambia più niente (%s)' % {k: r[k] for k in ('diversi', 'mossi', 'simmetria', 'idem')})
    r = pg.evaluate(r"""() => { const o = { casi: 0, perse: 0, doppie: 0, diversi: 0, mossi: 0, es: '' };
      for (let s = 1; s <= 400; s++) { const c = seme(s); let t = 1e6; const D = [0, 1, 2].map(() => ({ id: 'prog-x', type: 'progresso', updatedAt: 1000, fatta: false, nota: 'inizio' })), righe = ['inizio'], unisci = (i, j) => { D[i] = cp(UnioneCampi.unisci(D[i], D[j])); };
        for (let m = 0; m < 9; m++) { t += 1000; const i = Math.floor(c() * 3); if (c() < .6) { righe.push('r' + m); D[i] = cambia(D[i], { nota: D[i].nota + '\nr' + m }, t); } else unisci(i, (i + 1 + Math.floor(c() * 2)) % 3); }
        for (let g = 0; g < 4; g++) for (const [i, j] of [[0, 1], [1, 2], [2, 0]]) unisci(i, j);
        o.casi++; const l = D[0].nota.split('\n'); if (!righe.every(x => l.includes(x))) { o.perse++; o.es = o.es || JSON.stringify([s, righe, l]); } if (new Set(l).size !== l.length) o.doppie++;
        if (new Set(D.map(x => x.nota)).size > 1) o.diversi++; const era = D.map(x => x.updatedAt); for (const [i, j] of [[0, 1], [1, 2], [2, 0]]) unisci(i, j); if (era.join() !== D.map(x => x.updatedAt).join()) o.mossi++; }
      return o; }""")
    ok(r['casi'] == 400 and r['perse'] == r['doppie'] == r['diversi'] == r['mossi'] == 0, 'C2 note: 400 casi, nessuna riga persa o doppia, copie uguali e ferme (%s)' % r)

    # ---------- C3: oggetto vecchio in mano mentre arriva una sync ----------
    r = pg.evaluate(r"""async () => { const v = imp(); Stato.unisci([{ ...cp(v), accento: '#222222', aiutiVisti: ['adesso'], updatedAt: v.updatedAt + 10 }]); v.gcalId = 'cal'; await Stato.salva(v); return [imp().accento, imp().gcalId, imp().aiutiVisti, imp() === v]; }""")
    ok(r == ['#222222', 'cal', ['adesso'], True], 'C3 una sync arrivata nel mezzo di un salvataggio: restano il colore arrivato e il cambio fatto (%s)' % r)

    # ---------- C4: come prima ----------
    r = pg.evaluate(r"""() => { const o = {}, U = (a, b) => UnioneCampi.unisci(a, b), base = { id: 'impostazioni', type: 'impostazioni', updatedAt: 1000, tema: 'auto', scala: 1 }, nuova = cambia(base, { scala: 1.1 }, 5000);
      const vecchia = { ...cp(nuova), tema: 'scuro', scala: 1, updatedAt: 9000 };   // la versione vecchia dell'app conserva mt ma non lo aggiorna
      const x = U(cambia(nuova, { tema: 'chiaro' }, 7000), vecchia); o.vecchia = [x.tema, x.scala, x.updatedAt]; const y = U(cambia(vecchia, { accento: '#1' }, 9500), nuova); o.dopo = [y.tema, y.scala, y.accento];
      o.lapide = U({ ...nuova, deleted: true }, base); o.account = U({ ...nuova, acc: 'a' }, { ...base, acc: 'b' });
      const futuro = U({ ...base, tema: 'scuro', updatedAt: 6000 }, nuova); o.vecchieDue = [futuro.tema, futuro.scala];
      const p = { id: 'prog-y', type: 'progresso', updatedAt: 1000, fatta: false, nota: 'a\nb' }, q = U(p, { ...p, nota: 'a', updatedAt: 2000 }); o.riga = q.nota;
      const n1 = { ...p, nota: 'a' }, n2 = cambia(n1, { nota: 'a\nb' }, 3000), tolta = cambia(n2, { nota: 'a' }, 4000), dopo = cambia(n2, { punteggio: 90 }, 5000), w = U(tolta, dopo); o.torna = [w.nota, w.punteggio, U(dopo, tolta).nota];
      const s1 = cambia(base, { tema: 'chiaro' }, 6000), s2 = cambia(base, { tema: 'scuro' }, 6000), s3 = cambia(s2, { scala: 2 }, 6001); o.pari = [U(s1, s2).tema === U(s2, s1).tema, U(s1, s3).tema === U(s1, s2).tema];
      const m = U(cambia(base, { scala: 3 }, 7000), cambia(base, { tema: 'scuro' }, 8000)); o.riparte = [m.scala, m.tema, m.updatedAt];
      return o; }""")
    ok(r['torna'] == ['a', 90, 'a'], 'C4 nota riportata com’era: la riga tolta non torna, anche se l’altro ha cambiato il voto dopo (%s)' % r['torna'])
    ok(r['pari'] == [True, True], 'C4 stesso campo cambiato nello stesso millesimo: tutti scelgono lo stesso valore (%s)' % r['pari'])
    ok(r['riparte'] == [3, 'scuro', 8001], 'C4 un’unione che aggiunge qualcosa alla copia di Drive ha una data più nuova, così riparte (%s)' % r['riparte'])
    ok(r['vecchia'] == ['scuro', 1, 9000] and r['dopo'] == ['scuro', 1, '#1'], 'C4 record salvato da una versione vecchia: vince l’ultimo su tutti i campi, e il salvataggio dopo riparte da lì (%s, %s)' % (r['vecchia'], r['dopo']))
    ok(r['lapide'] is None and r['account'] is None and r['vecchieDue'] == ['scuro', 1] and r['riga'] == 'a', 'C4 lapidi, account diversi e copie senza ore: decide «vince l’ultimo» (%s)' % r)
    r = pg.evaluate(r"""async () => { const i = imp(); i.scala = 1; await Stato.salva(i); const copia = cp(i); i.scala = 1.25; await Stato.salva(i); const altra = cp(i); Stato.unisci([copia], 'ripristina'); const a = imp().scala; Stato.unisci([altra]); return [a, imp().scala]; }""")
    ok(r == [1, 1], 'C4 «Ripristina»: torna il valore della copia e quello di prima non rientra da un altro dispositivo (%s)' % r)

    r = pg.evaluate(r"""async () => { const i = imp(), t = Date.now() + 3600000; Stato.unisci([cambia(i, { tema: 'chiaro' }, t)]); const j = imp(); j.tema = 'scuro'; await Stato.salva(j); return [imp().updatedAt > t, UnioneCampi.unisci(cp(j), cambia(i, { tema: 'chiaro' }, t)).tema]; }""")
    ok(r == [True, 'scuro'], 'C4 l’altro dispositivo ha l’orologio avanti di un’ora: il cambio fatto qui dopo resta l’ultimo (%s)' % r)

    # ---------- C5 ----------
    r = pg.evaluate(r"""() => { const base = { id: 'impostazioni', type: 'impostazioni', updatedAt: 1000, aiutiVisti: ['a'] }, x = UnioneCampi.unisci({ ...base, aiutiVisti: ['a', 'b'], updatedAt: 2000 }, { ...base, aiutiVisti: ['c'], updatedAt: 3000 });
      const p = { id: 'prog-z', type: 'progresso', updatedAt: 1000, fatta: true, punteggio: 50, deboli: [['calcolo', 0, 2]] }, a = cambia(p, { punteggio: 90, deboli: [] }, 5000), q = UnioneCampi.unisci(a, cambia(p, { punteggio: 70 }, 4000));
      return [x.aiutiVisti.slice().sort(), q.punteggio, q.deboli, UnioneCampi.unisci(cambia(p, { punteggio: 95 }, 6000), a).deboli]; }""")
    ok(r == [['a', 'b', 'c'], 90, [], [['calcolo', 0, 2]]], 'C5 aiuti visti uniti per insieme; i punti deboli seguono il loro voto (%s)' % r)

    # ---------- C6–C10: due dispositivi veri, Drive finto, versioni diverse ----------
    SPEGNI = "() => { UnioneCampi.segna = () => {}; UnioneCampi.prima = () => undefined; UnioneCampi.unisci = () => null; }"; DV = os.environ.get('CAMPI_DIST_VECCHIA'); BV = servi(DV)[1] if DV else BASE
    def disp(nome, d, vecchia=False):
        x = pagina(nome, d); x.goto((BV if vecchia else BASE) + 'index.html'); x.wait_for_selector('.tabbar')
        if vecchia and not DV: x.evaluate(SPEGNI)
        return x
    def sinc(x, d):
        x.evaluate("d => { Object.assign(window.__drive, d); window.__drive.log = []; }", d); x.evaluate("() => Drive.sincronizza(true)"); x.wait_for_function("() => Drive.stato.sync === 'ok'"); z = x.evaluate("() => window.__drive"); d.update(files=z['files'], next=z['next'])
    METTI = "m => { const t = Date.now(); while (Date.now() < t + 3); const i = imp(); Object.assign(i, m); return Stato.salva(i); }"; TUTTE = "() => { const i = JSON.parse(JSON.stringify(imp())); for (const k of ['updatedAt', 'mt', 'acc']) delete i[k]; return i; }"
    vuoto = lambda: {'files': {}, 'next': 1, 'log': []}
    MIE = {'tema': 'scuro', 'accento': '#2fbf8f', 'ritenzione': .95, 'ripassoMinuti': 45, 'scala': 1.1, 'ntfy': True, 'ntfyTopic': 'codice-finto', 'ntfyTitoli': False, 'gcal': False, 'gcalStudio': False, 'gcalLeggiPrimary': False, 'strutturaNuova': True, 'tabNascoste': ['appunti'], 'vecchieSchede': 'visibili', 'widgetNascosti': [], 'metodi': {'freddo': False}, 'aspettoWind': {'stile': 'Pixel', 'viso': ['Baffi']}}
    for ordine in ('vecchio prima', 'nuovo prima'):
        d = vuoto(); V = disp('vecchio', d, True); V.evaluate(METTI, MIE)
        if ordine == 'vecchio prima': sinc(V, d)
        senza = V.evaluate("() => !imp().mt"); att = {**V.evaluate(TUTTE), 'vistaIniziale': 'mese'}
        N = disp('nuovo', d); N.evaluate(METTI, {'vistaIniziale': 'mese'}); piu = N.evaluate('() => imp().updatedAt') > V.evaluate('() => imp().updatedAt'); sinc(N, d)
        A2 = disp('aggiornato', d)   # lo stesso dispositivo dopo l'aggiornamento: record vecchio, app nuova
        A2.evaluate("r => { Stato.rec.set('impostazioni', r); return DB.salva([r]); }", V.evaluate('() => JSON.parse(JSON.stringify(imp()))'))
        for x in (A2, N, A2): sinc(x, d)
        a, n = A2.evaluate(TUTTE), N.evaluate(TUTTE); diff = {k: (att.get(k), a.get(k), n.get(k)) for k in {**att, **a, **n} if not att.get(k) == a.get(k) == n.get(k) and k != 'aiutiVisti'}
        ok(senza and piu and not diff, 'C6 %s: %d impostazioni senza ore contro un dispositivo nuovo più recente che ne tocca una: passa solo quella %s' % (ordine, len(MIE), diff))
        for x in (V, N, A2): x.context.close()
    # C8: app vecchia che salva dopo
    d = vuoto(); N = disp('nuova', d); N.evaluate(METTI, {**MIE, 'tema': 'chiaro'}); sinc(N, d); V = disp('vecchia', d, True); sinc(V, d); N.evaluate(METTI, {'tema': 'scuro'}); sinc(N, d); sinc(V, d)
    V.evaluate(METTI, {'accento': '#e9a23b'}); mt = V.evaluate("() => !!imp().mt"); sinc(V, d); sinc(N, d); sinc(V, d); a, v = N.evaluate(TUTTE), V.evaluate(TUTTE)
    ok(mt and a == v and {k: a.get(k) for k in MIE} == {**MIE, 'accento': '#e9a23b'}, 'C8 l’app vecchia, aggiornata sui dati, cambia il colore: arriva, il tema già superato non torna, niente si perde')
    N.evaluate(METTI, {'ritenzione': .8}); V.evaluate(METTI, {'scala': 1.25}); sinc(N, d); sinc(V, d); sinc(N, d); sinc(V, d); a, v = N.evaluate(TUTTE), V.evaluate(TUTTE)
    ok(a == v and [a['scala'], a['ritenzione']] == [1.25, .95], 'C8 tutt’e due prima della sync: vince l’ultimo intero, quello dell’app vecchia, come oggi (%s)' % [a['scala'], a['ritenzione']])
    N.evaluate(METTI, {'ripassoMinuti': 60}); sinc(N, d); sinc(V, d); a, v = N.evaluate(TUTTE), V.evaluate(TUTTE); ok(a == v and a['ripassoMinuti'] == 60 and a['scala'] == 1.25, 'C8 poi l’app nuova riparte da lì, senza riportare valori superati')
    N.context.close(); V.context.close()
    # C9 e C10: due app nuove; ogni interruttore nei due versi, con l'altro dispositivo che salva dopo altro
    d = vuoto(); A = disp('A', d); A.evaluate(METTI, {'gcal': True, 'gcalLeggiPrimary': True, 'ntfyTitoli': True, 'ntfy': False, 'strutturaNuova': False, 'gcalStudio': False}); sinc(A, d); B = disp('B', d); sinc(B, d)
    A.evaluate(METTI, {'vecchieSchede': 'visibili'}); B.evaluate(METTI, {'ritenzione': .8}); sinc(A, d); sinc(B, d); sinc(A, d); r = [x.evaluate("() => [imp().vecchieSchede, imp().ritenzione]") for x in (A, B)]
    ok(r == [['visibili', .8]] * 2, 'C9 «Visibili» scelto su uno, ritenzione cambiata dopo sull’altro: restano tutt’e due %s' % r)
    INT = {'gcal': False, 'gcalLeggiPrimary': False, 'ntfyTitoli': False, 'ntfy': True, 'strutturaNuova': True, 'gcalStudio': True}
    for n, (x, y) in enumerate([(A, B), (B, A)]):
        voglio = INT if n == 0 else {k: not v for k, v in INT.items()}; x.evaluate(METTI, voglio); y.evaluate(METTI, {'scala': 1 + n / 10}); y.evaluate(METTI, {'accento': '#00000%d' % n}); sinc(y, d); sinc(x, d); sinc(y, d); r = [{k: z.evaluate(TUTTE).get(k) for k in INT} for z in (x, y)]
        ok(r == [voglio] * 2, 'C10 giro %d: spento resta spento e acceso resta acceso, anche se l’altro dispositivo salva dopo altro %s' % (n + 1, {k: v for k, v in r[1].items() if v != voglio[k]}))
    A.context.close(); B.context.close()

    # ---------- C7, C11, C12, C13 ----------
    r = pg.evaluate(r"""() => { const o = { casi: 0, diverso: 0, asimm: 0, es: '' }, K = ['tema', 'accento', 'scala', 'gcal', 'ntfy', 'widget'];
      const ieri = (mio, e) => { const nuovo = e.updatedAt > mio.updatedAt, v = nuovo ? e : mio, a = nuovo ? mio : e, extra = (a.aiutiVisti || []).filter(x => !(v.aiutiVisti || []).includes(x)); return extra.length ? { ...v, aiutiVisti: [...(v.aiutiVisti || []), ...extra], updatedAt: v.updatedAt + (nuovo ? 1 : 0) } : v; };   // la regola di prima (4e566f88)
      for (let s = 1; s <= 500; s++) { const c = seme(s), rec = t => { const r = { id: 'impostazioni', type: 'impostazioni', updatedAt: t }; for (const k of K) if (c() < .7) r[k] = [true, false, 'x', 1, ['a']][Math.floor(c() * 5)]; if (c() < .5) r.aiutiVisti = ['a', 'b', 'c'].filter(() => c() < .5); return r; };
        const a = rec(1000 + s), b = rec(1000 + s + (c() < .5 ? 7 : -7)), senza = z => { const w = { ...z }; delete w.mt; return w; }, x = senza(UnioneCampi.unisci(cp(a), cp(b))), y = senza(UnioneCampi.unisci(cp(b), cp(a))); o.casi++;
        if (!StatQC.uguali(x, ieri(a, b)) || !StatQC.uguali(y, ieri(b, a))) { o.diverso++; o.es = o.es || JSON.stringify([a, b, x, ieri(a, b)]); } if (!StatQC.uguali({ ...x, updatedAt: 0, aiutiVisti: (x.aiutiVisti || []).slice().sort() }, { ...y, updatedAt: 0, aiutiVisti: (y.aiutiVisti || []).slice().sort() })) o.asimm++; }
      return o; }""")
    ok(r['casi'] == 500 and r['diverso'] == r['asimm'] == 0, 'C7 500 coppie senza ore: stesso risultato della regola di prima, uguale sui due dispositivi (%s)' % r)
    r = pg.evaluate(r"""() => { const U = (a, b) => UnioneCampi.unisci(cp(a), cp(b)), base = { id: 'impostazioni', type: 'impostazioni', updatedAt: 1000, tema: 'auto', gcal: true }, no = { senza: 0, con: 0, tre: 0 }, V = [undefined, true, false, 'chiaro', 'scuro', 0, ['a']];
      for (const p of V) for (const q of V) for (const k of ['tema', 'gcal', 'zeta']) { const a = { ...base, updatedAt: 5000, [k]: p }, b = { ...base, updatedAt: 5000, [k]: q }, c1 = cambia(base, { [k]: p }, 6000), c2 = cambia(base, { [k]: q }, 6000), v = z => JSON.stringify(z[k] ?? null);
        if (v(U(a, b)) !== v(U(b, a))) no.senza++; if (v(U(c1, c2)) !== v(U(c2, c1))) no.con++;
        for (const x of [cambia(c1, { scala: 2 }, 6001), cambia(c2, { scala: 2 }, 6001)]) { const f = v(U(c1, c2)); if (v(U(U(x, c1), c2)) !== f || v(U(U(x, c2), c1)) !== f || v(U(c1, U(c2, x))) !== f) no.tre++; } }
      return no; }""")
    ok(r == {'senza': 0, 'con': 0, 'tre': 0}, 'C11 stesso campo nello stesso millesimo: stesso valore per tutti, in ogni ordine e anche se uno dei due poi salva altro %s' % r)
    r = pg.evaluate(r"""async () => { const i = imp(); for (const k of ['ntfy', 'gcal']) delete i[k]; i.tema = 'chiaro'; i.scala = 1; await Stato.salva(i); const copia = cp(imp()); const j = imp(); j.tema = 'scuro'; j.ntfy = true; j.gcal = true; await Stato.salva(j); const altra = cp(imp()); await new Promise(r => setTimeout(r, 3)); const L = () => [imp().tema, imp().ntfy ?? null, imp().gcal ?? null];
      const prima = JSON.stringify(imp()); Stato.unisci([cp(copia)], 'mancanti'); const manc = JSON.stringify(imp()) === prima; Stato.unisci([cp(copia)], 'ripristina'); const rip = L(); Stato.unisci([altra]); const dopo = L(), t = imp().updatedAt; const k = imp(); k.scala = 1.1; await Stato.salva(k); Stato.unisci([altra]); return { manc, rip, dopo, poi: L(), scala: imp().scala }; }""")
    ok(r == {'manc': True, 'rip': ['chiaro', None, None], 'dopo': ['chiaro', None, None], 'poi': ['chiaro', None, None], 'scala': 1.1}, 'C12 «Solo mancanti» non tocca le impostazioni che ci sono; «Ripristina» riporta la copia, campi assenti compresi, e l’altro dispositivo non li riaccende %s' % r)
    r = pg.evaluate(r"""async () => { localStorage.setItem('imc-email', '"io@example.com"'); const vere = { ...cp(imp()), acc: 'io@example.com', tema: 'scuro', ritenzione: .95, updatedAt: 9000 }; delete vere.mt; const i = imp(); i.acc = 'altro@example.com'; Stato.rec.set('impostazioni', { ...cp(i), acc: 'altro@example.com', tema: 'chiaro' });
      await Privacy.pulisciAltrui('io@example.com'); const reset = [imp().acc, imp().tema]; Stato.unisci([vere]); localStorage.removeItem('imc-email'); return [reset, imp().tema, imp().ritenzione]; }""")
    ok(r == [['io@example.com', 'auto'], 'scuro', .95], 'C13 impostazioni di un altro account rimesse ai predefiniti: appena arrivano quelle vere tornano loro %s' % r)

    # ---------- C14 ----------
    r = pg.evaluate(r"""() => { const o = { casi: 0, insieme: 0, persi: 0, diversi: 0, mossi: 0, es: '' }, K = ['tema', 'accento', 'scala', 'gcal', 'ntfy'];
      for (let s = 1; s <= 4000; s++) { const c = seme(s); let t = 1e6; const base = { id: 'impostazioni', type: 'impostazioni', updatedAt: 1000, tema: 'auto' }, D = [cp(base), cp(base), { ...cp(base), updatedAt: 1 }], ultimo = {}; let N = cp(base);
        const leggi = (i, n) => { D[i] = cp(unisciRec(D[i], cp(n)) || (n.updatedAt > D[i].updatedAt ? n : D[i])); return D[i].updatedAt > n.updatedAt; }, sinc = i => { const su = leggi(i, N); if (su) N = cp(D[i]); return su; };
        for (let m = 0; m < 10; m++) { const i = Math.floor(c() * 3), x = c(); t += 1 + Math.floor(c() * 2);
          if (x < .5) { const k = K[Math.floor(c() * K.length)]; t++; D[i] = cambia(D[i], { [k]: 'v' + m }, Math.max(t, D[i].updatedAt + 1)); t = D[i].updatedAt; ultimo[k] = 'v' + m; }
          else if (x < .7) sinc(i); else { o.insieme++; const j = (i + 1) % 3, n = cp(N), si = leggi(i, n), sj = leggi(j, n); if (si) N = cp(D[i]); if (sj) N = cp(D[j]); } }
        for (let g = 0; g < 3; g++) for (const i of [0, 1, 2]) sinc(i);
        o.casi++; if (D.some(x => !StatQC.uguali(x, N))) { o.diversi++; o.es = o.es || JSON.stringify([s, D, N]); } if (Object.keys(ultimo).some(k => D.some(x => x[k] !== ultimo[k]))) o.persi++; if ([0, 1, 2].some(i => sinc(i))) o.mossi++; }
      return o; }""")
    ok(r['casi'] == 4000 and r['insieme'] > 5000 and r['persi'] == r['diversi'] == r['mossi'] == 0, 'C14 4.000 casi con sincronizzazioni nello stesso momento: nessun cambio perso, copie uguali alla nuvola, poi più nessun invio (%s)' % r)
    r = pg.evaluate(r"""() => { const T = Date.now() - 1e6, h = '01'.repeat(32), o = {}, prova = (n, mio, nuv) => { Stato.rec.set(mio.id, cp(mio)); Stato.unisci([cp(nuv)]); const x = cp(Stato.rec.get(mio.id)), via = StatQC.uguali(x, nuv) || x.updatedAt > nuv.updatedAt; Stato.rec.set(mio.id, cp(nuv)); Stato.unisci([x]); const y = cp(Stato.rec.get(mio.id)); Stato.unisci([cp(x)]); o[n] = [via, StatQC.uguali(x, y) || y.updatedAt > x.updatedAt, StatQC.uguali(cp(Stato.rec.get(mio.id)), y)]; Stato.rec.delete(mio.id); };
      const m = log => ({ id: 'mem-q', type: 'memoria', updatedAt: T, er: 'q:x', d: 5, s: 3, due: '2026-12-30', ultimo: log[log.length - 1][0], n: log.length, lapsi: 0, log }), l1 = [['2026-12-01', 3], ['2026-12-10', 3]], l2 = [['2026-12-01', 3]];
      const L = x => ({ id: 'lib-x', type: 'libro', updatedAt: T, titolo: 'Fisica', pdf: [{ nome: 'a.pdf', id: 'locale-' + h, versione: h, pagine: 30 }], ...x }), P = (v, t) => ({ id: 'prog-x', type: 'progresso', updatedAt: T, fatta: true, punteggio: v, mt: { '': 1, punteggio: t, '*': T } }), V = v => ({ id: 'prog-v', type: 'progresso', updatedAt: T, fatta: true, punteggio: v });
      for (const [n, a, b] of [['ripasso', m(l1), m(l2)], ['libro', L({ preferito: true }), L({})], ['scheda', P(90, 9), P(50, 5)], ['scheda senza ore', V(90), V(50)]]) { prova(n, a, b); prova(n + ' al contrario', b, a); }
      return o; }""")
    ok(len(r) == 8 and all(v == [True] * 3 for v in r.values()), 'C14 stessa data, contenuto diverso: ripassi, libri e schede ripartono verso la nuvola e poi si fermano %s' % {k: v for k, v in r.items() if v != [True] * 3})
    r = pg.evaluate(r"""() => { const base = { id: 'impostazioni', type: 'impostazioni', updatedAt: 1000, tema: 'auto', scala: 1 }, T = 9000, a = { ...cambia(base, { scala: 2 }, 8000), updatedAt: T }, b = { ...cambia(base, { accento: '#1' }, 7000), updatedAt: T }; a.mt['*'] = b.mt['*'] = T;
      const u = unisciRec(a, b), terzo = cambia(base, { tema: 'scuro' }, 5000), x = unisciRec(terzo, cp(u)), y = unisciRec(cp(u), terzo); return [u.updatedAt, x.tema, x.scala, x.accento, y.tema]; }""")
    ok(r == [9001, 'scuro', 2, '#1', 'scuro'], 'C14 dopo il +1 le ore dei campi restano quelle vere: un cambio più vecchio di un terzo dispositivo, non ancora sincronizzato, resta (%s)' % r)
    r = pg.evaluate(r"""async () => { await caricaChunk('unione.js', () => typeof Riepilogo !== 'undefined'); const T = Date.now() - 1e6, L = [];
      for (let i = 0; i < 50; i++) for (const x of [{ id: 'mem-z' + i, type: 'memoria', er: 'q:' + i, d: 5, s: 3, due: '2026-12-30', ultimo: '2026-12-01', n: 1, lapsi: 0, log: [['2026-12-01', 3]] }, { id: 'lib-z' + i, type: 'libro', titolo: 'L', pdf: [] }, { id: 'prog-z' + i, type: 'progresso', fatta: true }, { id: 'prog-l' + i, type: 'progresso', deleted: true }, { id: 'task-z' + i, type: 'task', titolo: 'T', fatto: false, priorita: 0 }, { id: 'sq-z' + i, type: 'statq', sk: 's', ultima: '', esito: true, n: 1, ok: 1, c: { A: { n: 1, ok: 1, xn: 0, xok: 0 } } }, { id: 'lez-z' + i, type: 'lezione', fileId: 'f', pagine: [1], titolo: 'x', pos: 0, schermate: [{ concetto: 'c', pagine: [1], testo: 'A', livello: 'base', domande: [] }] }]) L.push({ ...x, updatedAt: T });
      Stato.unisci(cp(L)); const prese = L.map(x => cp(Stato.rec.get(x.id))), vera = StatQC.canon; let volte = 0; StatQC.canon = x => { volte++; return vera(x); };
      try { const c = Riepilogo.conta(cp(prese), 'unisci'), n = Stato.unisci(cp(prese)); return { volte, n, c, task: unisciRec(prese[4], cp(prese[4])) }; } finally { StatQC.canon = vera; } }""")
    ok(r == {'volte': 0, 'n': 0, 'c': {'nuovi': 0, 'aggiornati': 0, 'presenti': 350, 'saltati': 0}, 'task': None}, 'C15 350 record identici alla nuvola: 0 cambiati, 350 «già presenti», nessun confronto lento; gli altri tipi restano «vince l’ultimo» (%s)' % r)
    # ---------- C16 ----------
    r = pg.evaluate(r"""() => { const T = Date.now() - 1e6, o = {}, metti = x => Stato.rec.set(x.id, cp(x)), leggi = i => cp(Stato.rec.get(i)), uguali = (a, b) => StatQC.uguali(a, b);
      const prova = (n, mio, nuv) => { metti(mio); Stato.unisci([cp(nuv)]); const x = leggi(mio.id), parte = uguali(x, nuv) || x.updatedAt > nuv.updatedAt; metti(nuv); Stato.unisci([cp(x)]); const y = leggi(mio.id); metti(x); Stato.unisci([cp(y)]); const z = leggi(mio.id); const poi = Stato.unisci([cp(z)]); o[n] = [parte, uguali(y, z), poi, x]; Stato.rec.delete(mio.id); };
      const q = (c, t = T) => { const r = { id: 'sq-z', type: 'statq', sk: 's', ultima: '', esito: false, n: 0, ok: 0, updatedAt: t, c }; StatQC.ricalcola(r); return r; }, A = { A: { n: 3, ok: 2, xn: 0, xok: 0 } }, B = { B: { n: 1, ok: 1, xn: 0, xok: 0 } };
      prova('statistiche, stessa data', q(A), q(B)); prova('statistiche, la mia più completa', q({ ...A, ...B }), q(B)); prova('statistiche, nuvola più nuova', q(A), q(B, T + 50));
      const sc = (c, t) => ({ concetto: c, pagine: [1], testo: t, livello: 'base', domande: [] }), L = (l, pos = 0, x = {}) => ({ id: 'lez-z', type: 'lezione', fileId: 'f', pagine: [1], titolo: 'x', pos, schermate: l, updatedAt: T, ...x });
      prova('lezione, testi diversi', L([sc('cellula', 'A'), sc('force', '')]), L([sc('cellula', ''), sc('force', 'B')])); prova('lezione, la mia più completa', L([sc('cellula', 'A'), sc('force', 'B')]), L([sc('cellula', 'A'), sc('force', '')])); prova('lezione, solo posizione', L([sc('cellula', 'A'), sc('force', 'B')], 1), L([sc('cellula', 'A'), sc('force', 'B')], 0));
      const via = L([sc('cellula', 'A')], 0, { deleted: true }), altro = L([sc('cellula', 'A')], 0, { acc: 'b@example.com' }); metti(L([sc('cellula', 'A')], 0, { acc: 'a@example.com' })); const fermi = [Stato.unisci([cp(via)]), Stato.unisci([cp(altro)]), leggi('lez-z').updatedAt === T]; Stato.rec.delete('lez-z');
      return { tutti: Object.fromEntries(Object.entries(o).map(([k, v]) => [k, v.slice(0, 3)])), n: [o['statistiche, stessa data'][3].n, o['statistiche, nuvola più nuova'][3].n], testi: o['lezione, testi diversi'][3].schermate.map(x => x.testo), fermi }; }""")
    ok(len(r['tutti']) == 6 and all(v == [True, True, 0] for v in r['tutti'].values()), 'C16 statistiche e lezioni con la stessa data: l’unione riparte verso la nuvola, i due finiscono uguali e poi si fermano %s' % {k: v for k, v in r['tutti'].items() if v != [True, True, 0]})
    ok(r['n'] == [4, 4] and r['testi'] == ['A', 'B'] and r['fermi'] == [1, 0, False], 'C16 niente perso; a pari data con una lapide resta la lezione e riparte (23/12, pari_data.mjs: prima ognuno teneva la sua per sempre); account diversi: non si tocca (%s)' % [r['n'], r['testi'], r['fermi']])
    b.close()
print('\n' + ('TUTTO OK' if not err else '%d FALLITI: %s' % (len(err), err)))
raise SystemExit(1 if err else 0)
