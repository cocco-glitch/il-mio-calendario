"""Ripassi fatti su due dispositivi prima della sincronizzazione (22/12/2026, SCOUT 18 proposta 15; B: sì dell'utente): il tipo 'memoria' si unisce
(UnioneMem, src/07-unionememoria.ts), non «vince l'ultimo». Prima il voto dell'altro dispositivo spariva e una carta dimenticata tornava dopo mesi.
- U1 funzioni vere (Carte.valuta, Appunti.valutaSezione, Ripassi.registra, Concetti.aggiorna): i ripassi delle due parti restano, lo stato è quello di chi
  li avesse fatti in fila su un dispositivo solo; U2 casi generati con seme fisso: commutativa, idempotente, mai gonfiata, stato esatto con il log intero;
- U3 tre dispositivi che si scambiano i dati in ordine sparso convergono e poi non cambia più niente (updatedAt fermo), anche con uno sulla versione di prima;
- U3b tre copie che si scambiano i dati a coppie, in ogni ordine: errore di S e della data misurato; U4b chi riscrive la memoria senza un voto nuovo
  (nota, annulla di una verifica, punteggio ritoccato) non cancella il ripasso dell'altro dispositivo;
- U4 «Annulla» vero (Cattura) e backup ripristinato: il ripasso tolto non torna; correzione dello stesso giorno: resta quella; U5 lapidi, account diverso,
  record senza log o malformati: come prima; «Solo mancanti» e «Ripristina» non cambiano; U6 log tagliato a 50 voci: niente doppioni, errore di S misurato;
- U7 due dispositivi veri con un Drive finto: stesso record sui due, e la sync dopo non ricarica niente; U8 il conto dell'import dice «aggiornato».
Dati sintetici. Simulati: Google Drive e accesso (test/sync.py)."""
import json, os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, chiudi_rete
QUI = os.path.dirname(os.path.abspath(__file__)); srv, BASE = servi(); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
src = open(os.path.join(QUI, 'sync.py'), encoding='utf8').read(); FINTO = src[src.index('FINTO = r"""') + 12:]; FINTO = FINTO[:FINTO.index('"""')]

BANCO = r"""() => {
  const gg = (a, b) => Math.round((Date.parse(b) - Date.parse(a)) / 864e5), D = n => new Date(Date.parse('2026-01-01') + n * 864e5).toISOString().slice(0, 10), cp = x => JSON.parse(JSON.stringify(x));
  const T0 = Date.parse('2026-01-01'), ER = { carta: 'carta:x', sub: 'sub:Bio1.1', con: 'con:x|glicolisi', pag: 'pag:x' };
  /** Come scrivono le funzioni dell'app: carte e pagine aggiungono, sotto-step e concetti tengono un voto al giorno e ripartono da `prima`. */
  function ripasso(m, tipo, day, g, t, sec) {
    const uno = tipo === 'sub' || tipo === 'con', stesso = uno && m && m.ultimo === D(day), p = stesso ? m.prima : m && { d: m.d, s: m.s, due: m.due, ultimo: m.ultimo, n: m.n, lapsi: m.lapsi };
    const st = Fsrs.passo(p ? { d: p.d, s: p.s } : null, g, p ? Math.max(0, gg(p.ultimo, D(day))) : 0), log = m ? stesso ? m.log.slice(0, -1) : m.log : [];
    return { id: 'mem-' + tipo, type: 'memoria', er: ER[tipo], updatedAt: t, d: st.d, s: st.s, ultimo: D(day), due: D(day + (tipo === 'carta' && g === 1 ? 0 : Fsrs.intervallo(st.s, .9))),
      n: (p ? p.n : 0) + 1, lapsi: (p ? p.lapsi : 0) + (p && g === 1 ? 1 : 0), log: log.concat([tipo === 'carta' ? [D(day), g, null, sec] : [D(day), g]]).slice(-50), ...(uno && p ? { prima: p } : {}) };
  }
  const caso = seme => { let a = seme; return () => { a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; };
  const senza = m => { const { updatedAt, ...r } = m; return r; }, eq = (a, b) => StatQC.uguali(a, b), vicini = (a, b, e = 1e-9) => Math.abs(a - b) <= e * Math.max(1, Math.abs(b));
  const vecchia = (a, b) => (b.updatedAt || 0) > (a.updatedAt || 0) ? b : a;   // la versione di prima
  window.B = { gg, D, cp, T0, ripasso, caso, senza, eq, vicini, vecchia };
}"""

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
    pg = pagina('banco'); pg.clock.install(time='2026-03-02T10:00:00+01:00'); pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    pg.wait_for_function("() => Studio.pkStep().length >= 3 && trovaScheda('C-3.1.1-1')"); pg.evaluate(BANCO)
    pg.evaluate("() => new Promise(r => caricaMotoreStudio().then(r))")

    # ---------- U1: funzioni vere, orologio spostato giorno per giorno ----------
    PREPARA = """() => { Stato.salva({ id: 'mz-u', type: 'mazzo', updatedAt: 0, nome: 'Prova' }); Stato.salva({ id: 'cr-u', type: 'carta', updatedAt: 0, mazzo: 'mz-u', f: 'Fronte', r: 'Retro', tipo: 'base' });
      Stato.salva({ id: 'ap-u', type: 'appunto', updatedAt: 0, titolo: 'Appunto', testo: '# Sezione\\nTesto di prova' });
      window.VOTA = (tipo, g) => { const oggi = ymd(new Date());
        if (tipo === 'carta') Carte.valuta({ c: Stato.prendi('cr-u'), rev: false }, g, 7 + g);
        else if (tipo === 'appunto') Appunti.valutaSezione(Stato.prendi('ap-u'), Appunti.sezioni(Stato.prendi('ap-u'))[0].id, g);
        else if (tipo === 'sub') Ripassi.registra('C-3.1.1-1', { fatta: true, data: oggi, punteggio: [0, 30, 60, 80, 95][g] });
        else Stato.salva(Concetti.aggiorna(Stato.prendi('mem-con-u'), { id: 'mem-con-u', chiave: 'x|glicolisi', sk: 'x', etichetta: 'Glicolisi', ripiego: false }, Array.from({ length: 4 }, (_, i) => ({ ok: g > 1 || !i, caso: '' })), oggi)); };
      window.IDM = { carta: 'mem-cr-cr-u', appunto: Appunti.idMemS(Stato.prendi('ap-u'), Appunti.sezioni(Stato.prendi('ap-u'))[0].id), sub: 'mem-sub-' + trovaScheda('C-3.1.1-1').k, con: 'mem-con-u' };
      Stato.salva({ id: IDM.sub, type: 'memoria', updatedAt: 0, er: 'sub:' + IDM.sub.slice(8), ...Fsrs.passo(null, 3, 0), due: '2026-03-02', ultimo: '2026-02-27', n: 1, lapsi: 0, log: [['2026-02-27', 3]] }); }"""
    pg.evaluate(PREPARA)
    prendi = lambda t: pg.evaluate("t => B.cp(Stato.prendi(IDM[t]) || null)", t)
    metti = lambda r: pg.evaluate("async r => { await Stato.togliLocale([r.id]); Stato.unisci([r]); }", r)
    def vota(t, giorno, g): pg.clock.set_fixed_time(giorno + 'T10:00:00+01:00'); pg.evaluate("([t, g]) => VOTA(t, g)", [t, g])
    for t in ('carta', 'appunto', 'sub', 'con'):
        vota(t, '2026-03-02', 3); vota(t, '2026-03-05', 3); base = prendi(t)
        vota(t, '2026-03-16', 1); da = prendi(t)                       # dispositivo A: dimenticata
        vota(t, '2026-03-21', 3); vero = prendi(t)                     # chi avesse fatto tutto in fila su uno solo
        metti(base); vota(t, '2026-03-21', 3); db = prendi(t)          # dispositivo B: non sa di A
        pg.evaluate("r => Stato.unisci([r])", da); u = prendi(t)
        ok([u['n'], u['lapsi'], u['log'], u['due'], u['ultimo']] == [vero['n'], vero['lapsi'], vero['log'], vero['due'], vero['ultimo']] and abs(u['s'] - vero['s']) < 1e-9 and abs(u['d'] - vero['d']) < 1e-9 and db['due'] > u['due'],
           'U1 %s: dimenticata su A, bene su B → come in fila su uno solo: n %s, lapsi %s, S %.1f, prossimo %s (B da solo diceva %s)' % (t, u['n'], u['lapsi'], u['s'], u['due'], db['due']))
        if t in ('sub', 'con'):
            vota(t, '2026-03-21', 1); c = prendi(t); metti(vero); vota(t, '2026-03-21', 1); v2 = prendi(t)
            ok([c['n'], c['lapsi'], c['due'], c['log']] == [v2['n'], v2['lapsi'], v2['due'], v2['log']] and abs(c['s'] - v2['s']) < 1e-9, 'U1 %s: dopo l’unione, correggere il voto di oggi riparte dallo stato giusto (S %.2f, atteso %.2f)' % (t, c['s'], v2['s']))
        if t == 'con': ok([x[0] for x in u['ver']] == [x[0] for x in vero['ver']] and len(u['ver']) == 4, 'U1 con: anche le verifiche per giorno si uniscono (%s)' % [x[0] for x in u['ver']])

    # ---------- U2: casi generati ----------
    r = pg.evaluate(r"""() => { const { D, T0, ripasso, caso, senza, eq, vicini, cp } = B, U = UnioneMem.unisci, no = { comm: 0, idem: 0, gonfia: 0, stato: 0, perde: 0, dati: 0, giorno: 0 }; let casi = 0, uniti = 0, primo = null;
      for (const tipo of ['carta', 'sub', 'con', 'pag']) for (let seme = 1; seme <= 400; seme++) {
        const c = caso(seme * 7 + tipo.length * 1000), int = n => Math.floor(c() * n), voto = () => 1 + int(4); let m = null, g = 0, sec = 0;
        for (let i = 0, k = int(6); i < k; i++) { g += 1 + int(9); m = ripasso(m, tipo, g, voto(), T0 + g * 864e5 + ++sec, sec); }
        const ramo = () => { let x = m && cp(m), h = g; const l = []; for (let i = 0, k = int(4); i < k; i++) { h += int(4) + (i || !m ? 0 : 1); const v = voto(); x = ripasso(x, tipo, h, v, T0 + h * 864e5 + 1000 + ++sec, sec); l.push([h, v, sec]); } return [x, l]; };
        const [a, la] = ramo(), [b, lb] = ramo(); if (!a || !b) continue; casi++;
        const p = cp(a), q = cp(b), u = U(a, b), w = U(b, a); if (!eq(a, p) || !eq(b, q)) no.dati++;
        const male = k => { no[k]++; primo = primo || [k, tipo, seme]; };
        if (!eq(u, w)) male('comm'); if (!eq(U(a, a), a) || !eq(U(u, a), u) || !eq(U(b, u), u) || !eq(U(u, u), u)) male('idem');
        const tot = (m ? m.n : 0) + la.length + lb.length; if (u.n > tot || u.log.length > u.n) male('gonfia');
        if (tipo === 'sub' || tipo === 'con') { if (new Set(u.log.map(x => x[0])).size !== u.log.length) male('giorno'); }
        if (tipo === 'carta') {   // secondi tutti diversi: ogni ripasso si riconosce, quindi non se ne perde nessuno
          if (u.n !== tot) male('perde');
          const nuovo = u.updatedAt > Math.max(a.updatedAt, b.updatedAt); if (nuovo) uniti++;
          let v = null; for (const [d, g2, , s2] of u.log) v = ripasso(v, tipo, B.gg('2026-01-01', d), g2, 0, s2);
          if (!vicini(u.s, v.s) || !vicini(u.d, v.d) || u.lapsi !== v.lapsi || u.ultimo !== v.ultimo) male('stato');
        }
      } return { casi, uniti, no, primo }; }""")
    ok(r['casi'] > 1200 and r['uniti'] > 100 and not any(r['no'].values()), 'U2 %d casi (%d carte con ripassi da due parti): commutativa, idempotente, mai gonfiata, niente perso, stato esatto, copie intatte (%s, primo %s)' % (r['casi'], r['uniti'], r['no'], r['primo']))

    # ---------- U3: tre dispositivi, ordine sparso; l'ultimo giro anche con la versione di prima ----------
    r = pg.evaluate(r"""() => { const { T0, ripasso, caso, eq, cp, vecchia } = B, out = { casi: 0, diversi: 0, mossi: 0, salto: 0, vecchi: 0, persi: 0 };
      for (const tipo of ['carta', 'sub', 'con', 'pag']) for (let seme = 1; seme <= 150; seme++) {
        const c = caso(seme * 13 + tipo.length), int = n => Math.floor(c() * n); let m = null, sec = 0; for (let i = 0; i < 3; i++) m = ripasso(m, tipo, i * 5, 1 + int(4), T0 + i * 5 * 864e5, ++sec);
        const rami = [0, 1, 2].map(() => { let x = cp(m), h = 10; for (let i = 0, k = 1 + int(3); i < k; i++) { h += 1 + int(5); x = ripasso(x, tipo, h, 1 + int(4), T0 + h * 864e5 + ++sec, sec); } return x; }), top = Math.max(...rami.map(x => x.updatedAt));
        const unisci = (x, y, vec) => vec ? vecchia(x, y) : UnioneMem.unisci(x, y);
        for (const vec of [false, true]) { const dev = rami.map(cp); let drive = cp(m); out.casi++;
          const sync = i => { const x = unisci(dev[i], drive, vec && i === 2); dev[i] = x; if (x.updatedAt > drive.updatedAt) drive = cp(x); };
          for (let i = 0; i < 12; i++) sync(int(3)); for (let k = 0; k < 3; k++) for (const i of [0, 1, 2]) sync(i);
          const fermo = cp(drive); for (const i of [2, 0, 1, 2, 1, 0]) sync(i);
          if (!eq(fermo, drive)) out.mossi++; if (!dev.every(x => eq(x, drive))) out[vec ? 'vecchi' : 'diversi']++; if (drive.updatedAt > top + 6) out.salto++;
          if (!vec && tipo === 'carta' && drive.n !== 3 + rami.reduce((n, x) => n + x.n - 3, 0)) out.persi++; }
      } return out; }""")
    ok(r['casi'] == 1200 and not any(v for k, v in r.items() if k != 'casi'), 'U3 tre dispositivi convergono, updatedAt fermo e al più +6 ms, nessuna carta persa; uguali anche con uno sulla versione di prima (%s)' % r)

    # ---------- U3b: tre copie (PWA su due dispositivi e artefatto) che si scambiano i dati a coppie, in tutti gli ordini ----------
    r = pg.evaluate(r"""() => { const { D, gg, T0, ripasso, caso, eq, cp } = B, U = UnioneMem.unisci, out = {}, coppie = [[0, 1], [1, 2], [0, 2]], ordini = [];
      for (const a of coppie) for (const b of coppie) for (const c of coppie) if (new Set([a, b, c]).size > 1) ordini.push([a, b, c]);
      for (const [nome, prima, q] of [['intero', 4, .9], ['intero 0,95', 4, .95], ['tagliato', 70, .9]]) { const eS = [], eD = []; let diversi = 0, mossi = 0, n = 0, peggio = null;
        const rip = (m, g, v, t, s) => { const x = ripasso(m, 'carta', g, v, t, s); if (v > 1) x.due = D(g + Fsrs.intervallo(x.s, q)); return x; };
        for (let seme = 1; seme <= 150; seme++) { const c = caso(seme * 31 + prima), int = k => Math.floor(c() * k), voto = () => c() < .25 ? 1 : 2 + int(3); let m = null, g = 0, sec = 0; const tutti = [];
          const passo = (x, h, v) => { const s2 = ++sec; tutti.push([h, v, s2]); return rip(x, h, v, T0 + h * 864e5 + s2, s2); };
          for (let i = 0; i < prima; i++) { g += 1 + int(8); m = passo(m, g, voto()); }
          let h = g; const rami = [0, 1, 2].map(() => cp(m)); for (let i = 0, k = 3 + int(4); i < k; i++) { h += 1 + int(5); const j = i < 3 ? i : int(3); rami[j] = passo(rami[j], h, voto()); }
          let v = null; for (const [d, w, s2] of tutti.sort((x, y) => x[0] - y[0])) v = rip(v, d, w, 0, s2);
          for (const o of ordini) { n++; const dev = rami.map(cp), scambia = ([a, b]) => { const x = U(dev[a], dev[b]); dev[a] = cp(x); dev[b] = cp(x); };
            for (const x of o) scambia(x); for (let k = 0; k < 2; k++) coppie.forEach(scambia);
            const fermo = cp(dev[0]); coppie.concat(coppie).forEach(scambia); if (!dev.every(x => eq(x, dev[0]))) diversi++; if (!eq(fermo, dev[0])) mossi++;
            const es = Math.abs(dev[0].s / v.s - 1), iv = gg(v.ultimo, v.due), ed = Math.abs(gg(v.due, dev[0].due)); eS.push(es); eD.push(ed / Math.max(1, iv)); if (!peggio || ed > peggio[0]) peggio = [ed, iv]; } }
        const max = l => Math.round(1e4 * Math.max(...l)) / 100, p95 = l => Math.round(1e4 * l.sort((x, y) => x - y)[Math.floor(l.length * .95)]) / 100;
        out[nome] = { n, diversi, mossi, Smax: max(eS), S95: p95(eS), dueMax: max(eD), due95: p95(eD), peggio }; }
      return out; }""")
    ok(all(x['diversi'] == 0 and x['mossi'] == 0 for x in r.values()), 'U3b tre copie, tutti gli ordini di scambio (%d): stesso record e updatedAt fermo' % sum(x['n'] for x in r.values()))
    ok(all(r[k]['Smax'] == 0 and r[k]['peggio'][0] <= 1 for k in ('intero', 'intero 0,95')) and r['intero']['peggio'][0] == 0 and r['tagliato']['S95'] < 5 and r['tagliato']['peggio'][0] <= 1,
       'U3b rispetto a chi avesse fatto tutto su un dispositivo solo: S esatta con il log intero, prossimo ripasso al più a 1 giorno (%s)' % r)

    # ---------- U4b: chi riscrive la memoria senza un voto nuovo non cancella il ripasso dell'altro dispositivo ----------
    for nome, giorno0, gesto in (('una nota sulla scheda', '2026-03-05', "Studio.segna('C-3.1.1-1', { nota: 'da rivedere' })"),
                                 ('«Annulla» di una verifica che non tocca il ripasso', '2026-03-05', "Cattura.salva('C-3.1.1-1', { imc: 'quiz-risultato', pct: 80, giuste: 8, totale: 10, livelli: [], sbagliate: [], verifica: true }, undefined, true)()"),
                                 ('lo stesso punteggio riscritto', '2026-03-05', "Studio.segna('C-3.1.1-1', { punteggio: 81 })")):
        pg.clock.set_fixed_time(giorno0 + 'T10:00:00+01:00')
        pg.evaluate("async () => { await Stato.togliLocale([IDM.sub]); Stato.unisci([{ id: IDM.sub, type: 'memoria', updatedAt: Date.now() - 6 * 864e5, er: 'sub:' + IDM.sub.slice(8), ...Fsrs.passo(null, 3, 0), due: '2026-03-02', ultimo: '2026-02-27', n: 1, lapsi: 0, log: [['2026-02-27', 3]] }]); Studio.segna('C-3.1.1-1', { data: '2026-02-26', punteggio: 5 }, false); Studio.segna('C-3.1.1-1', { fatta: true, data: ymd(new Date()), punteggio: 80 }); }")
        base = prendi('sub'); vota('sub', '2026-03-10', 1); b2 = prendi('sub'); metti(base)
        pg.clock.set_fixed_time('2026-03-12T10:00:00+01:00'); pg.evaluate("g => { const p = Stato.prendi('prog-C-3.1.1-1'); p.data = '2026-03-05'; p.punteggio = 80; Stato.salva(p); eval(g); }", gesto); pg.evaluate("r => Stato.unisci([r])", b2); u = prendi('sub')
        ok(base['n'] == 2 and b2['n'] == 3 and u['n'] == 3 and u['lapsi'] == 1, 'U4b %s su A non cancella il ripasso fatto su B (n %s, atteso 3)' % (nome, u['n']))

    alt = pg.evaluate("() => { const t = Studio.trovaSotto(IDM.sub.slice(8)); return Studio.schedeDi(t.sub).map(x => x.id).find(x => x !== 'C-3.1.1-1'); }")
    pg.clock.set_fixed_time('2026-03-14T10:00:00+01:00')
    pg.evaluate("a => { Studio.segna('C-3.1.1-1', { fatta: true, data: '2026-03-14', punteggio: 95 }); Studio.segna(a, { fatta: true, data: '2026-03-14', punteggio: 20 }); }", alt); prima = prendi('sub')
    pg.clock.set_fixed_time('2026-03-15T10:00:00+01:00'); pg.evaluate("() => Studio.segna('C-3.1.1-1', { nota: 'riletta' })"); dopo = prendi('sub')
    ok(prima['ultimo'] == '2026-03-14' and prima['log'][-1][1] == 1 and dopo == prima, 'U4b la nota su un’altra scheda dello stesso giorno non cambia il voto del ripasso (%s → %s)' % (prima['log'][-1], dopo['log'][-1]))

    # ---------- U4: annulla vero, ripristino, correzione ----------
    r = pg.evaluate("""() => { const id = IDM.sub, base = B.cp(Stato.prendi(id)); return { k: id, n: base.n, log: base.log }; }""")
    pg.clock.set_fixed_time('2026-03-28T10:00:00+01:00')
    pg.evaluate("() => { window.ANNULLA = Cattura.salva('C-3.1.1-1', { imc: 'quiz-risultato', pct: 40, giuste: 4, totale: 10, livelli: [], sbagliate: [] }, undefined, true); }"); dopo = prendi('sub')
    pg.clock.set_fixed_time('2026-03-28T10:00:06+01:00'); pg.evaluate("() => ANNULLA()"); pg.evaluate("r => Stato.unisci([r])", dopo); u = prendi('sub')
    ok(dopo['n'] == r['n'] + 1 and u['n'] == r['n'] and u['log'] == r['log'], 'U4 annullato su A, il voto già arrivato su B non torna (n %s → %s → %s)' % (r['n'], dopo['n'], u['n']))
    v = pg.evaluate("([a, b]) => [B.eq(UnioneMem.unisci(a, b), a), B.eq(UnioneMem.unisci(b, a), a)]", [u, dopo]); ok(v == [True, True], 'U4 e su B sparisce, in qualunque ordine arrivi')
    r = pg.evaluate("""() => { const { ripasso, T0, cp, eq } = B, U = UnioneMem.unisci, out = {}; let m = null; for (let i = 0; i < 60; i++) m = ripasso(m, 'sub', i * 2, 3, T0 + i, i);
      const piu = ripasso(m, 'sub', 130, 1, T0 + 100, 1), ann = { ...cp(m), updatedAt: T0 + 200 }; out.tagliato = eq(U(piu, ann), ann) && piu.log.length === 50;
      const t30 = x => ({ ...cp(x), id: 'mem-ap', er: 'appunto:x:s', log: x.log.slice(-30) }), p30 = t30(piu), a30 = { ...t30(m), updatedAt: T0 + 200 }; out.tagliato30 = eq(U(p30, a30), a30) && eq(U(a30, p30), a30) && p30.log.length === 30;
      let c = null; for (let i = 0; i < 3; i++) c = ripasso(c, 'carta', i * 5, 3, T0 + i, i); const e1 = ripasso(ripasso(c, 'carta', 20, 1, T0 + 50, 4), 'carta', 25, 3, T0 + 60, 5), rip = { ...cp(c), updatedAt: T0 + 300 }; out.ripristino = eq(U(e1, rip), rip);
      const a = ripasso(c, 'con', 40, 1, T0 + 400, 1), corr = ripasso(a, 'con', 40, 4, T0 + 500, 1), u = U(corr, a); out.correzione = eq(u, corr); return out; }""")
    ok(all(r.values()), 'U4 annulla con il log pieno, backup ripristinato e voto corretto nello stesso giorno: vale l’ultima scelta (%s)' % r)

    # ---------- U5: casi in cui decide «vince l'ultimo», modi dell'import ----------
    r = pg.evaluate("""() => { const { ripasso, T0, cp } = B, out = {}; let m = null; for (let i = 0; i < 3; i++) m = ripasso(m, 'carta', i * 5, 3, T0 + i, i);
      const a = ripasso(m, 'carta', 20, 1, T0 + 50, 7), b = ripasso(m, 'carta', 25, 3, T0 + 60, 8), st = (x, y, modo) => { const id = 'mem-u5-' + Math.random(); Stato.unisci([{ ...cp(x), id }]); Stato.unisci([{ ...cp(y), id }], modo); return Stato.rec.get(id); };   // il record grezzo: prendi() nasconde le lapidi
      const morta = { ...cp(b), deleted: true, updatedAt: T0 + 70 }, magra = { id: 'mem-carta', type: 'memoria', updatedAt: Date.now(), deleted: true };
      out.lapide = st(morta, a).deleted === true && st(a, morta).deleted === true && st(magra, a).deleted === true && UnioneMem.unisci(a, magra) === null;
      const x = st({ ...a, acc: 'a@example.com' }, { ...b, acc: 'b@example.com' }); out.account = x.n === 4 && x.acc === 'b@example.com' && x.log.length === 4;
      const nudo = cp(b); delete nudo.log; out.senzaLog = st(a, nudo).log === undefined && st(nudo, a).log === undefined;
      const rotti = [{ log: 'x' }, { log: [null, 3, ['ieri', 2], [5, 5]] }, { ultimo: undefined, due: 'boh' }, { er: undefined }, { n: 'x', lapsi: null }, { prima: 7, schede: {}, ver: 3, er: 'con:x' }].map(z => ({ ...cp(b), ...z }));
      try { for (const z of rotti) { st(a, z); st(z, a); } out.malformati = true; } catch (e) { out.malformati = String(e); }
      out.mancanti = st(a, b, 'mancanti').n === 4 && st(a, b, 'mancanti').log[3][1] === 1; const rp = st(b, a, 'ripristina'); out.ripristina = rp.n === 4 && rp.log[3][1] === 1; return out; }""")
    ok(all(v is True for v in r.values()), 'U5 lapidi (anche magre), account diversi, senza log, malformati, «Solo mancanti» e «Ripristina»: come prima (%s)' % r)

    r = pg.evaluate("""() => { const { ripasso, T0, cp, eq } = B, U = UnioneMem.unisci, out = {};
      const a = ripasso(null, 'sub', 3, 3, T0 + 10, 1), b = ripasso(ripasso(null, 'sub', 1, 2, T0 + 5, 1), 'sub', 9, 3, T0 + 20, 1), u = U(a, b), c = ripasso(null, 'sub', 5, 4, T0 + 30, 1), w = U(c, ripasso(null, 'sub', 2, 2, T0 + 8, 1));
      out.apprendimento = eq(w, c) && eq(U(b, a), u); let m = null; for (let i = 0; i < 3; i++) m = ripasso(m, 'carta', i * 5, 3, T0 + i, i);
      const x = ripasso(m, 'carta', 20, 1, T0 + 50, 7), y = ripasso(m, 'carta', 20, 3, T0 + 50, 8), z = { ...cp(m), due: '2026-09-09' }; out.parita = eq(U(x, y), U(y, x)) && U(x, y).n === 5 && eq(U(m, z), U(z, m));
      let l = null; for (let i = 0; i < 40; i++) l = ripasso(l, 'pag', i * 2, 3, T0 + i, i); const ap = q => ({ ...cp(q), id: 'mem-ap', er: 'appunto:x:s', log: q.log.slice(-30) }), v = U(ap(ripasso(l, 'pag', 90, 1, T0 + 90, 1)), ap(ripasso(l, 'pag', 95, 3, T0 + 95, 1)));
      out.tetto = v.n === 42 && v.log.length === 30 && v.log[29][1] === 3 && v.log[28][1] === 1; return out; }""")
    ok(all(r.values()), 'U5b un solo apprendimento per sotto-step, stessa data su due copie, log degli appunti a 30 voci (%s)' % r)

    # ---------- U6: log tagliato ----------
    r = pg.evaluate("""() => { const { ripasso, caso, T0, eq } = B, U = UnioneMem.unisci, e = [], ult = []; let doppi = 0, n = 0;
      for (let seme = 1; seme <= 60; seme++) { const c = caso(seme), int = k => Math.floor(c() * k); let m = null, g = 0, sec = 0; const voto = () => c() < .2 ? 1 : 2 + int(3);
        for (let i = 0; i < 70; i++) { g += 1 + int(8); m = ripasso(m, 'carta', g, voto(), T0 + g * 864e5, ++sec); }
        const v1 = voto(), v2 = voto(), a = ripasso(m, 'carta', g + 3, v1, T0 + (g + 3) * 864e5, 901), b = ripasso(m, 'carta', g + 8, v2, T0 + (g + 8) * 864e5, 902), vero = ripasso(a, 'carta', g + 8, v2, 0, 902), u = U(a, b);
        n++; if (u.n !== 72 || u.log.length !== 50 || !eq(U(u, a), u) || !eq(U(u, b), u)) doppi++; e.push(Math.abs(u.s / vero.s - 1)); ult.push(Math.max(b.s / vero.s, vero.s / b.s) - 1); }
      const max = l => Math.round(1e4 * Math.max(...l)) / 100, med = l => Math.round(1e4 * l.sort((x, y) => x - y)[l.length >> 1]) / 100; return { n, doppi, erroreMax: max(e), erroreMed: med(e), ultimoMax: max(ult), ultimoMed: med(ult) }; }""")
    ok(r['doppi'] == 0 and r['erroreMed'] < 1 and r['erroreMax'] < 15 and r['erroreMax'] < r['ultimoMax'] / 10, 'U6 70 ripassi, log di 50: niente doppioni; errore di S mediano %(erroreMed)s%%, massimo %(erroreMax)s%% (tenendo «il più recente»: %(ultimoMed)s%% e %(ultimoMax)s%%)' % r)

    # ---------- U8: conto dell'import ----------
    r = pg.evaluate("""async () => { await caricaChunk('unione.js', () => typeof Riepilogo !== 'undefined'); const { ripasso, T0, cp } = B; let m = null; for (let i = 0; i < 3; i++) m = ripasso(m, 'carta', i * 5, 3, T0 + i, i);
      const a = ripasso(m, 'carta', 20, 1, T0 + 50, 7), b = { ...ripasso(m, 'carta', 25, 3, T0 + 60, 8) }; Stato.unisci([{ ...cp(b), id: 'mem-u8' }]); const x = [{ ...cp(a), id: 'mem-u8' }];
      const c1 = Riepilogo.conta(cp(x)), n1 = Stato.unisci(cp(x)), c2 = Riepilogo.conta(cp(x)), n2 = Stato.unisci(cp(x)); return [c1.aggiornati, c1.saltati, n1, c2.aggiornati, n2]; }""")
    ok(r == [1, 0, 1, 0, 0], 'U8 il conto dice «1 aggiornato» come l’unione, e la seconda volta niente (%s)' % r)
    pg.context.close()

    # ---------- U7: due dispositivi veri con il Drive finto ----------
    drive = {'files': {}, 'next': 1, 'log': []}
    def acceso(nome): x = pagina(nome, drive); x.goto(BASE + 'index.html'); x.wait_for_selector('.tabbar'); return x
    def sync(x):
        x.evaluate("d => { Object.assign(window.__drive, d); window.__drive.log = []; }", drive); x.evaluate("() => Drive.sincronizza(true)"); x.wait_for_function("() => Drive.stato.sync === 'ok'")
        d = x.evaluate("() => window.__drive"); drive.update(files=d['files'], next=d['next']); return sum('/upload/' in l for l in d['log'])
    A = acceso('A'); A.evaluate("() => { Stato.salva({ id: 'mz-7', type: 'mazzo', updatedAt: 0, nome: 'P' }); Stato.salva({ id: 'cr-7', type: 'carta', updatedAt: 0, mazzo: 'mz-7', f: 'F', r: 'R', tipo: 'base' }); Carte.valuta({ c: Stato.prendi('cr-7'), rev: false }, 3, 5); }"); sync(A)
    Bb = acceso('B'); sync(Bb); leggi = lambda x: x.evaluate("() => JSON.parse(JSON.stringify(Stato.prendi('mem-cr-cr-7') || null))")
    vv = "([g, s]) => Carte.valuta({ c: Stato.prendi('cr-7'), rev: false }, g, s)"
    A.evaluate(vv, [1, 11]); Bb.evaluate(vv, [3, 12]); sync(A); sync(Bb); sync(A); a, bb = leggi(A), leggi(Bb); fermi = [sync(Bb), sync(A), sync(Bb)]
    ok(a == bb and a['n'] == 3 and a['lapsi'] == 1 and sorted(x[3] for x in a['log']) == [5, 11, 12], 'U7 due dispositivi con lo stesso Drive: stesso record, 3 ripassi e 1 dimenticanza sui due (A n %s, B n %s)' % (a['n'], bb['n']))
    ok(fermi == [0, 0, 0] and leggi(A) == a, 'U7 le sync dopo non ricaricano niente (%s)' % fermi)
    b.close()
print('\n' + ('TUTTO OK' if not err else '%d FALLITI: %s' % (len(err), err)))
raise SystemExit(1 if err else 0)
