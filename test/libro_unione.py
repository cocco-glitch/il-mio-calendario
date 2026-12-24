"""Lo stesso libro cambiato su due dispositivi prima della sincronizzazione (22/12/2026, SCOUT 18 proposta 15, ok dell'utente via B, soluzione b): le modifiche
si uniscono (UnioneLibro, src/07-unionelibro.ts), non «vince l'ultimo». Prima, in 30 coppie di modifiche su 30, la più vecchia spariva.
- L1 le 30 coppie con le funzioni vere, nei due ordini; L2 lo stesso passo letto sulle due copie, stesse pagine o pagine diverse (archivio);
- L3 eliminato per sempre: non torna dall'altra copia; ricaricato apposta torna e resta; a pari data vince «rimesso»; due elenchi pieni; L4 cestino, ripristino,
  lettura fatta dopo sull'altra; L5 numerazione: un blocco solo, la copia che ne sa di più, mai quella di una versione sostituita, scelta esplicita rispettata;
- L6 versioni nuove dei PDF; L7 casi generati con seme fisso: tre copie in ordine sparso, stesso record per tutte, updatedAt fermo, niente perso, niente risorto;
- L10 (24/12) la copia su Drive di una versione sostituita non si perde e non passa alla nuova;
- L8 lapide, account diverso, record malformato, «Solo mancanti» e «Ripristina»: come prima; il conto dell'import dice «aggiornato»;
- L9 due dispositivi veri con un Drive finto, con l'eliminazione per sempre dalla Biblioteca. Dati sintetici (più materie, IT e EN). Simulati: Drive e accesso."""
import json, os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, chiudi_rete
QUI = os.path.dirname(os.path.abspath(__file__)); srv, BASE = servi(); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
src = open(os.path.join(QUI, 'sync.py'), encoding='utf8').read(); FINTO = src[src.index('FINTO = r"""') + 12:]; FINTO = FINTO[:FINTO.index('"""')]
CARICA = "async () => { await caricaBibliotecaUI(); await caricaFontiStudio(); await caricaChunk('mappa-libro.js', () => typeof MappaLibro !== 'undefined'); await caricaChunk('unione.js', () => typeof Riepilogo !== 'undefined'); }"
BANCO = r"""() => {
  const cp = x => JSON.parse(JSON.stringify(x)), ID = 'lib-biologia-cellula', T = Date.parse('2026-12-10T09:00:00Z'), H = 36e5, eq = (a, b) => StatQC.uguali(a, b), U = UnioneLibro.unisci;
  const hash = i => String(i).padStart(2, '0').repeat(32), pdf = (nome, i, x) => ({ nome, id: 'locale-' + hash(i), versione: hash(i), pagine: 300, ...x });
  const nuovo = (l, p, q) => Biblioteca.unisci(l, ID, 'biologia', 'Cellula', '', p, q), ora = (l, t) => ({ ...cp(l), updatedAt: t });
  const conf = (l, k, da, a, q) => FontiStudio.conferma(l, k, [{ file: 'Cellula.pdf', da, a }], q);
  const lett = (l, k, lette, q, firma = 'f') => ({ ...l, pagineRecenti: FontiStudio.recenti(l, { chiave: k, titolo: k, file: 'Cellula.pdf', pagina: lette[lette.length - 1], quando: q }),
    lettureStudio: { ...l.lettureStudio, [k]: { firma, ultima: { file: 'Cellula.pdf', pagina: lette[lette.length - 1] }, lette: lette.map(n => 'Cellula.pdf#' + n), segnalibri: [], quando: q } } });
  const misura = d => ({ fonte: 'auto-etichette', affidabilita: 'esatta', tratti: [{ pdfDa: d, pdfA: 300, stampDa: 1 }] });
  const base = ora(nuovo(nuovo(undefined, pdf('Cellula.pdf', 1), T), pdf('Atlas of Histology.pdf', 3), T), T), ATL = pdf('', 3).id;
  const caso = seme => { let a = seme; return () => { a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; };
  const attivo = (l, i) => l.pdf.some(p => p.id === pdf('', i).id), cest = (l, i) => (l.pdfCestino || []).some(p => p.id === pdf('', i).id);
  window.B = { cp, ID, T, H, eq, U, pdf, nuovo, ora, conf, lett, misura, base, ATL, caso, attivo, cest, hash };
}"""
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(bypass_csp=True, service_workers='block', viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome'); chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar'); pg.evaluate(CARICA)
    if not pg.evaluate("() => typeof UnioneLibro !== 'undefined'"): pg.evaluate("() => { window.UnioneLibro = { unisci: (a, b) => (b.updatedAt > a.updatedAt ? b : a), segna: l => l, rimesso: l => l }; }")   # su main: il rosso si vede caso per caso
    pg.evaluate(BANCO)
    r = pg.evaluate(r"""async () => { const { cp, ID, T, H, eq, pdf, nuovo, ora, conf, lett, base, ATL } = B, male = []; let n = 0;
      const G = { 'aggiunge un PDF': [l => nuovo(l, pdf('Esercizi.pdf', 2), T + H), l => B.attivo(l, 2)], 'legge 12 pagine': [l => lett(l, 'Bio1.1', [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12], T + H), l => (l.lettureStudio?.['Bio1.1']?.lette || []).length === 12],
        'conferma le pagine': [l => conf(l, 'Bio2.1', 40, 52, T + H), l => !!l.risoluzioniStudio?.['Bio2.1']], 'corregge la numerazione': [l => MappaLibro.conAncore(l, { stampata: 1, pdf: 17 }), l => (l.ancore || []).length === 1 && !!l.mappa?.tratti?.length],
        'mette un PDF nel cestino': [l => BibliotecaUI.cestinaPdf(l, new Set([ATL]), T + H), l => B.cest(l, 3) && !B.attivo(l, 3)], 'preferito': [l => ({ ...l, preferito: true }), l => l.preferito === true] };
      const st = async (x, y) => { await Stato.togliLocale([ID]); Stato.unisci([cp(x)]); Stato.unisci([cp(y)]); return cp(Stato.prendi(ID)); };
      for (const x in G) for (const y in G) if (x !== y) { n++; const a = ora(G[x][0](cp(base)), T + H), c = ora(G[y][0](cp(base)), T + 2 * H), u = await st(a, c), w = await st(c, a);
        if (!eq(u, w) || !G[x][1](u) || !G[y][1](u) || !B.attivo(u, 1) || u.updatedAt !== T + 2 * H + 1) male.push(x + ' / ' + y); }
      return { n, male }; }""")
    ok(r['n'] == 30 and not r['male'], 'L1 30 coppie di modifiche, due ordini: tutte e due restano (perse %d: %s)' % (len(r['male']), r['male'][:3]))
    r = pg.evaluate("""() => { const { T, H, eq, U, ora, lett, base } = B, a = ora(lett(base, 'Bio1.1', [1, 2, 3], T + H), T + H), c = ora(lett(base, 'Bio1.1', [7, 8], T + 2 * H), T + 2 * H), u = U(a, c);
      const d = ora(lett(base, 'Bio1.1', [40], T + 3 * H, 'altre pagine'), T + 3 * H), w = U(d, u);
      return { lette: u.lettureStudio['Bio1.1'].lette.length, ultima: u.lettureStudio['Bio1.1'].ultima.pagina, recenti: u.pagineRecenti.map(x => x.pagina), due: eq(u, U(c, a)), nuove: w.lettureStudio['Bio1.1'].lette, arch: Object.values(w.lettureStudioArchivio || {}).map(x => [x.chiave, x.lette.length]), arch2: eq(U(w, u), w) && eq(U(w, a), w) && eq(U(w, c), w),
        ...(() => { const vf = (l, k, f, lavori, q) => ora({ ...l, verificheStudio: { [k]: { firmaFonte: f, lavori, quando: q } } }, q), va = vf(base, 'Bio1.1', 'f', ['l1'], T + H), vb = vf(base, 'Bio1.1', 'f', ['l2'], T + 2 * H), z = U(va, vb), y = U(va, vf(base, 'Bio3.1', 'g', ['l3'], T + 2 * H));
          const pa = ora({ ...base, nome: 'Cellula A' }, T + H), pb = ora({ ...base, nome: 'Cellula B' }, T + H); return { verifiche: [z.verificheStudio['Bio1.1'].lavori.length, Object.keys(y.verificheStudio).length, U(z, vf(base, 'Bio1.1', 'h', ['l4'], T + 3 * H)).verificheStudio['Bio1.1'].lavori.length], pari: eq(U(pa, pb), U(pb, pa)) }; })() }; }""")
    ok(r == {'lette': 5, 'ultima': 8, 'recenti': [8, 3], 'due': True, 'nuove': ['Cellula.pdf#40'], 'arch': [['Bio1.1', 5]], 'arch2': True, 'verifiche': [2, 2, 1], 'pari': True}, 'L2 stesso passo: pagine lette sommate, ultima la più recente; pagine diverse → la lettura di prima in archivio; verifiche unite; stessa data = stesso risultato nei due ordini (%s)' % r)
    r = pg.evaluate("""() => { const { cp, T, H, eq, U, pdf, nuovo, ora, lett, base, ATL, attivo, cest, hash } = B, out = {}, cest1 = ora(BibliotecaUI.cestinaPdf(cp(base), new Set([ATL]), T + H), T + H);
      const via = ora(BibliotecaUI.eliminaPdf(cest1, ATL, T + 2 * H), T + 2 * H), altra = ora(lett(base, 'Bio1.1', [1], T + 3 * H), T + 3 * H), u = U(via, altra);
      out.nonTorna = !attivo(u, 3) && !cest(u, 3) && eq(u, U(altra, via)) && !attivo(U(u, cest1), 3) && !cest(U(u, cest1), 3) && u.lettureStudio['Bio1.1'].lette.length === 1;
      out.senzaNome = !(JSON.stringify(u.pdfVia) || 'Atlas').includes('Atlas');
      const ri = ora(nuovo(u, pdf('Atlas of Histology.pdf', 3), T + 5 * H), T + 5 * H), w = U(ri, ora({ ...cp(u), preferito: true }, T + 9 * H)); out.ricaricato = attivo(ri, 3) && attivo(w, 3) && w.preferito && attivo(U(w, via), 3) && attivo(U(w, u), 3);
      const x = { ...cp(base), pdfVia: { [ATL]: T + H }, pdf: [base.pdf[0]] }, y = ora({ ...cp(base), pdfVia: { [ATL]: -(T + H) } }, T - H); out.pari = attivo(U(x, y), 3) && attivo(U(y, x), 3) && U(x, y).pdfVia?.[ATL] < 0;
      const rc = ora(BibliotecaUI.cestinaPdf(nuovo(cp(u), pdf('Atlas of Histology.pdf', 3), T + 5 * H), new Set([ATL]), Date.now()), T + 6 * H), rq = U(rc, u); out.ricaricatoPoiCestino = cest(rq, 3) && !attivo(rq, 3) && eq(rq, U(u, rc));
      const vec = { ...cp(u), pdf: u.pdf.concat(base.pdf[1]), updatedAt: T + 6 * H }, q = U(vec, u); out.rimessoSenzaSegno = attivo(q, 3) && q.pdfVia?.[ATL] < 0 && eq(q, U(u, vec)) && attivo(U(q, via), 3);   // l'app di prima non scrive il segno
      const pieno = (da, t) => ora({ ...base, pdfVia: Object.fromEntries(Array.from({ length: 50 }, (_, i) => ['id-' + (da + i), t + i])) }, t), p1 = pieno(100, T + 1000), p2 = pieno(200, T + 1020), z = U(p1, p2), k = Object.keys(z.pdfVia || {});
      out.pieni = k.length === 50 && eq(z, U(p2, p1)) && eq(U(z, p1), z) && eq(U(z, p2), z) && k.includes('id-249') && k.includes('id-149') && !k.includes('id-100'); return out; }""")
    ok(all(r.values()), 'L3 eliminato per sempre non torna; ricaricato apposta torna e resta, anche dall’app di prima; pari data = rimesso; due elenchi pieni uguali nei due ordini (%s)' % r)
    r = pg.evaluate("""() => { const { cp, T, H, eq, U, ora, lett, base, ATL, attivo, cest } = B, out = {}, giu = ora(BibliotecaUI.cestinaPdf(cp(base), new Set([ATL]), T + H), T + H), legge = ora(lett(base, 'Bio1.1', [1], T + 5 * H), T + 5 * H);
      const u = U(giu, legge); out.restaNelCestino = cest(u, 3) && !attivo(u, 3) && eq(u, U(legge, giu));
      const su = ora(BibliotecaUI.ripristinaPdf(u, ATL, T + 6 * H), T + 6 * H); out.ripristinato = attivo(su, 3) && !cest(su, 3) && attivo(U(su, ora({ ...giu, preferito: true }, T + 8 * H)), 3);
      const ri = ora(BibliotecaUI.cestinaPdf(su, new Set([ATL]), T + 7 * H), T + 7 * H); out.diNuovo = cest(U(ri, ora({ ...su, preferito: true }, T + 9 * H)), 3); return out; }""")
    ok(all(r.values()), 'L4 nel cestino resta anche se l’altra copia legge dopo; ripristinato resta attivo; vale il gesto più recente (%s)' % r)
    r = pg.evaluate("""() => { const { cp, T, H, eq, U, pdf, nuovo, ora, lett, misura, base, attivo } = B, out = {}, m = ora(MappaLibro.conMisura(cp(base), misura(11)), T + 1), legge = ora(lett(m, 'Bio1.1', [1], T + 5 * H), T + 5 * H);
      const anc = ora(MappaLibro.conAncore(m, { stampata: 40, pdf: 60 }), T + H), u = U(anc, legge); out.ancore = u.ancore?.length === 1 && u.fonte === 'mano' && eq(u.mappa, anc.mappa) && !!u.lettureStudio && eq(u, U(legge, anc));
      out.intero = eq(MappaLibro.mappaDi(u), u.mappa);
      const v2 = ora(nuovo(anc, pdf('Cellula.pdf', 9), T + 6 * H), T + 6 * H), w = U(v2, ora({ ...cp(anc), preferito: true }, T + 7 * H)); out.vecchia = attivo(w, 9) && !attivo(w, 1) && !(w.mappa?.tratti?.length) && w.sospesa?.ancore.length === 1 && w.preferito;
      const senza = ora(MappaLibro.conFonte(m, 'nessuna'), T + 8 * H), z = U(senza, anc); out.scelta = z.fonte === 'nessuna' && z.mappa.fonte === 'nessuna';
      const ix = ora({ ...cp(base), indice: [{ capitolo: '1', pagina: 3 }], indiceIl: T + H, indicePdf: pdf('', 1).id }, T + H), q = U(ix, ora(nuovo(base, pdf('Cellula.pdf', 9), T + 6 * H), T + 6 * H)); out.indice = q.indice?.length === 1 && q.indicePdf === pdf('', 9).id; return out; }""")
    ok(all(r.values()), 'L5 numerazione intera da una copia, mai di una versione sostituita, scelta esplicita rispettata, indice che segue il file (%s)' % r)
    r = pg.evaluate("""() => { const { cp, T, H, eq, U, pdf, nuovo, ora, base, attivo } = B, out = {}, n1 = ora(nuovo(cp(base), pdf('Cellula.pdf', 8), T + H), T + H), n2 = ora(nuovo(cp(base), pdf('Cellula.pdf', 9), T + 2 * H), T + 2 * H), dopo = ora({ ...cp(base), preferito: true }, T + 5 * H);
      const u = U(n1, dopo); out.nuova = attivo(u, 8) && !attivo(u, 1) && u.pdf.length === 2 && u.pdf[0].nome === 'Cellula.pdf' && eq(u, U(dopo, n1));
      const w = U(n1, n2); out.due = attivo(w, 9) && !attivo(w, 8) && w.pdf.length === 2 && w.pdf[0].precedenti.map(x => x.id).sort().join() === [pdf('', 1).id, pdf('', 8).id].sort().join() && eq(U(w, n1), w) && eq(U(w, dopo).pdf, w.pdf);
      const dr = (v, x) => ({ nome: 'Economics.pdf', id: '1Drive', versione: v, pagine: 90, ...x }), d0 = ora(nuovo(undefined, dr('2026-01'), T), T), d1 = ora(nuovo(d0, dr('2026-02'), T + H), T + H), z = U(d1, ora({ ...d0, preferito: true }, T + 3 * H)); out.drive = z.pdf[0].versione === '2026-02' && z.pdf.length === 1;
      const c = cp(base), e = ora({ ...cp(base), preferito: false }, T + H); c.pdf[0].drive = 'copia-su-drive'; delete e.pdf[0].pagine; const k = U(c, e); out.campi = k.pdf[0].drive === 'copia-su-drive' && k.pdf[0].pagine === 300;
      const parti = (l, da, i, q) => nuovo(l, pdf('Cellula ' + da + '.pdf', i, { segmentoDa: da }), q), s0 = parti(undefined, 1, 20, T), sA = ora(parti(s0, 601, 22, T + H), T + H), sB = ora(parti(s0, 301, 21, T + 2 * H), T + 2 * H); out.parti = [U(sA, sB), U(ora(sA, T + 9 * H), sB)].every(z => z.pdf.map(x => x.segmentoDa).join() === '1,301,601'); return out; }""")
    x = pg.evaluate("""() => { const { cp, T, H, eq, U, pdf, nuovo, ora, base } = B, out = {}, senza = cp(base), con = ora(cp(base), T + 9 * H); con.pdf[0].drive = 'copia-1'; con.pdf[0].byte = 5; const p1 = l => l.pdf[0], v = (l, i) => (p1(l).precedenti || []).find(x => x.id === pdf('', i).id);
      const a = ora(nuovo(cp(con), pdf('Cellula.pdf', 8), T + H), T + H); out.nuova = p1(a).drive === undefined && p1(a).byte === undefined && v(a, 1).drive === 'copia-1' && v(a, 1).nome === 'Cellula.pdf' && a.pdf[1].id === pdf('', 3).id;
      const b = ora(nuovo(senza, pdf('Cellula.pdf', 8), T + H), T + H), u = U(b, con); out.dopo = p1(u).drive === undefined && v(u, 1).drive === 'copia-1' && v(u, 1).quando === T + H && eq(u, U(con, b)) && eq(U(u, b).pdf, u.pdf) && eq(U(u, con).pdf, u.pdf);   // copiata su Drive da un dispositivo mentre l'altro la sostituiva
      const c = ora(nuovo(cp(base), pdf('Cellula.pdf', 9), T + 2 * H), T + 2 * H); p1(b).drive = 'copia-8'; const w = U(b, c); out.due = p1(w).id === pdf('', 9).id && p1(w).drive === undefined && v(w, 8).drive === 'copia-8' && eq(w, U(c, b)) && eq(U(w, b).pdf, w.pdf) && eq(U(U(w, con), b).pdf, U(w, U(con, b)).pdf);
      const vecchio = cp(b); delete v(vecchio, 1).nome; out.prima = v(U(vecchio, u), 1).drive === 'copia-1' && eq(U(vecchio, u).pdf, U(u, vecchio).pdf);   // voce scritta dalla versione di prima dell'app
      const d1 = ora(nuovo(undefined, { nome: 'Economics.pdf', id: '1Drive', versione: 'a', pagine: 90 }, T), T), d2 = nuovo(cp(con), { nome: 'Cellula.pdf', id: '2Drive', versione: 'b', drive: 'copia-1', byte: 5 }, T + H); const f1 = pdf('Cellula.pdf', 1), t1 = ora(nuovo(a, f1, T + 3 * H), T + 3 * H), z1 = U(t1, ora({ ...cp(a), preferito: true }, T + 8 * H)); out.torna = p1(t1).drive === 'copia-1' && p1(t1).precedenti.map(x => x.id).join() === pdf('', 8).id && p1(z1).id === f1.id && !v(z1, 1) && z1.preferito && eq(z1, U(ora({ ...cp(a), preferito: true }, T + 8 * H), t1));
      out.drive = p1(d2).drive === undefined && p1(d2).byte === undefined && p1(d2).pagine === undefined && p1(nuovo(d1, { nome: 'Economics.pdf', id: '1Drive', versione: 'a' }, T)).pagine === 90; return out; }""")
    ok(all(x.values()), 'L10 la copia su Drive resta alla sua versione, non passa alla nuova, nei due ordini (%s)' % x)
    ok(all(r.values()), 'L6 versione sostituita non torna, due versioni nuove: una attiva e l’altra tra le precedenti; copia su Drive e pagine tenute; parti in ordine (%s)' % r)

    # ---------- L7: casi generati ----------
    r = pg.evaluate(r"""() => { const { cp, T, eq, U, pdf, nuovo, ora, conf, lett, misura, base, caso } = B, no = { diversi: 0, mossi: 0, comm: 0, idem: 0, persi: 0, risorti: 0, mista: 0, doppi: 0, dati: 0 }; let casi = 0, primo = null, eliminati = 0, versioni = 0;
      for (let seme = 1; seme <= 400; seme++) { const c = caso(seme * 17), int = n => Math.floor(c() * n); let t = T, id = 30; const gesti = {}, letti = new Set(), passi = new Set();
        const agisci = l => { t += 1000 + int(9e6); const k = int(10), at = l.pdf.filter(p => p.id && p.nome !== 'Cellula.pdf'), ce = l.pdfCestino || []; let r = l;
          if (k === 0) { const i = ++id; r = nuovo(l, pdf('File ' + i + '.pdf', i), t); gesti[pdf('', i).id] = 'su'; }
          else if (k === 1 && at.length) { const x = at[int(at.length)].id; r = BibliotecaUI.cestinaPdf(l, new Set([x]), t); gesti[x] = 'giu'; }
          else if (k === 2 && ce.length) { const x = ce[int(ce.length)].id; r = BibliotecaUI.ripristinaPdf(l, x, t); gesti[x] = 'su'; }
          else if (k === 3 && ce.length) { const x = ce[int(ce.length)].id; r = BibliotecaUI.eliminaPdf(l, x, t); gesti[x] = 'via'; }
          else if (k === 4) { const n = 1 + int(200), s = 'Bio' + int(3); r = { ...lett(l, s, [n], t) }; const q = l.lettureStudio?.[s]; if (q) r.lettureStudio[s].lette = Array.from(new Set(q.lette.concat(r.lettureStudio[s].lette))); letti.add(s + '|' + n); }
          else if (k === 5) { const s = 'Bio' + int(5); r = conf(l, s, 1 + int(50), 60 + int(90), t); passi.add(s); }
          else if (k === 6) r = MappaLibro.conAncore(l, { stampata: 1 + int(90), pdf: 1 + int(200) }); else if (k === 7) r = MappaLibro.conMisura(l, misura(1 + int(30))); else if (k === 8) { const i = ++id; r = nuovo(l, pdf('Cellula.pdf', i), t); versioni++; } else r = { ...l, preferito: !l.preferito };
          return ora(r, t); };
        let m = ora(base, T); for (let i = 0; i < 3; i++) m = agisci(m); const dev = [0, 1, 2].map(() => cp(m)); for (let i = 0, n = 4 + int(8); i < n; i++) { const j = int(3); dev[j] = agisci(dev[j]); }
        // un gesto fatto sapendo quello di prima vale sempre; qui ogni copia agisce da sola, quindi per «via» conta anche il ritorno voluto più recente
        casi++; const cop = cp(dev), male = k => { no[k]++; primo = primo || [k, seme]; }, x = U(dev[0], dev[1]), y = U(dev[1], dev[0]); if (!eq(x, y)) male('comm'); if (!eq(U(x, dev[0]), x) || !eq(U(x, dev[1]), x) || !eq(U(x, x), x)) male('idem'); if (!eq(cop, dev)) male('dati');
        const scambia = (i, j) => { const u = U(dev[i], dev[j]); dev[i] = cp(u); dev[j] = cp(u); }; for (let i = 0; i < 4; i++) { const a = int(3); scambia(a, (a + 1 + int(2)) % 3); } for (let k = 0; k < 2; k++) { scambia(0, 1); scambia(1, 2); scambia(0, 2); }
        const f = cp(dev[0]); scambia(0, 1); scambia(1, 2); scambia(2, 0); if (!dev.every(d => eq(d, dev[0]))) male('diversi'); if (!eq(f, dev[0])) male('mossi');
        const u = dev[0], tutti = u.pdf.concat(u.pdfCestino || []).map(p => p.id); if (new Set(tutti).size !== tutti.length) male('doppi');
        for (const [i, g] of Object.entries(gesti)) { const dove = u.pdf.some(p => p.id === i) ? 'su' : (u.pdfCestino || []).some(p => p.id === i) ? 'giu' : 'via'; if (g === 'via') eliminati++; const el = (u.pdfVia || {})[i] > 0; if (el && dove !== 'via') male('risorti'); if (!el && dove === 'via') male('persi'); if (g !== 'via' && !cop.some(d => (d.pdfVia || {})[i] > 0) && dove !== g) male('persi'); }
        for (const z of letti) { const [s, n] = z.split('|'); if (!u.lettureStudio?.[s]?.lette.includes('Cellula.pdf#' + n)) male('persi'); } for (const s of passi) if (!u.risoluzioniStudio?.[s]) male('persi');
        if (u.mappa?.tratti?.length && (!eq(MappaLibro.mappaDi(u), u.mappa) || mappaVecchia(u))) male('mista'); if (u.pdf.filter(p => p.nome === 'Cellula.pdf').length !== 1) male('doppi');
        const an = l => (l.ancore || []).length + (l.sospesa?.ancore || []).length; if (cop.some(an) && !an(u)) male('persi'); }
      return { casi, eliminati, versioni, no, primo }; }""")
    ok(r['casi'] == 400 and r['eliminati'] > 40 and r['versioni'] > 200 and not any(r['no'].values()), 'L7 400 storie su tre copie (%d PDF eliminati per sempre, %d versioni nuove): stesso record, updatedAt fermo, niente perso, niente risorto, mappa mai mista (%s, primo %s)' % (r['eliminati'], r['versioni'], r['no'], r['primo']))
    r = pg.evaluate("""async () => { const { cp, ID, T, H, U, pdf, nuovo, ora, base, attivo } = B, out = {}, a = ora(nuovo(cp(base), pdf('Esercizi.pdf', 2), T + H), T + H), c = ora({ ...cp(base), preferito: true }, T + 2 * H);
      const st = async (x, y, modo) => { await Stato.togliLocale([ID]); Stato.unisci([cp(x)]); Stato.unisci([cp(y)], modo); return Stato.rec.get(ID); };
      out.lapide = (await st(a, { ...c, deleted: true })).deleted === true && (await st({ ...c, deleted: true }, a)).deleted === true && U(a, { id: ID, type: 'libro', updatedAt: T, deleted: true }) === null;
      out.account = !attivo(await st({ ...a, acc: 'a@example.com' }, { ...c, acc: 'b@example.com' }), 2);
      try { for (const z of [{ pdf: 'x' }, { pdf: [null, 3, {}] }, { pdfVia: 'x' }, { lettureStudio: 4 }, { lettureStudio: { k: null } }, { pagineRecenti: {} }, { ancore: 'x', indice: 7 }, { pdfCestino: [null] }]) { await st(a, { ...c, ...z }); await st({ ...c, ...z }, a); } out.malformati = true; } catch (e) { out.malformati = String(e); }
      out.mancanti = !attivo(await st(c, a, 'mancanti'), 2); out.ripristina = !(await st(c, a, 'ripristina')).preferito;
      await st(c, c); const k = Riepilogo.conta([cp(a)]), n = Stato.unisci([cp(a)]), k2 = Riepilogo.conta([cp(a)]); out.conto = k.aggiornati === 1 && k.saltati === 0 && n === 1 && k2.aggiornati === 0 && Stato.unisci([cp(a)]) === 0; return out; }""")
    ok(all(v is True for v in r.values()), 'L8 lapide, account, malformati, «Solo mancanti», «Ripristina» come prima; conto dell’import (%s)' % r)
    ctx.close()

    # ---------- L9: due dispositivi e un Drive finto ----------
    drive = {'files': {}, 'next': 1, 'log': []}
    def acceso(nome):
        c = b.new_context(bypass_csp=True, service_workers='block', viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome')
        for u in ('**/accounts.google.com/**', '**/apis.google.com/**'): c.route(u, lambda r: r.fulfill(status=200, content_type='application/javascript', body='// finto'))
        x = c.new_page(); x.on('pageerror', lambda e: err.append(nome + ' pageerror: ' + str(e))); x.add_init_script('window.__drive = ' + json.dumps(drive) + ';' + FINTO); x.goto(BASE + 'index.html'); x.wait_for_selector('.tabbar'); x.evaluate(CARICA)
        x.evaluate("() => { window.UnioneLibro = window.UnioneLibro || (typeof UnioneLibro !== 'undefined' ? UnioneLibro : { unisci: (a, b) => (b.updatedAt > a.updatedAt ? b : a), segna: l => l }); }"); x.evaluate(BANCO); return x
    def sync(x):
        x.evaluate("d => { Object.assign(window.__drive, d); window.__drive.log = []; }", drive); x.evaluate("() => Drive.sincronizza(true)"); x.wait_for_function("() => Drive.stato.sync === 'ok'")
        d = x.evaluate("() => window.__drive"); drive.update(files=d['files'], next=d['next']); return sum('/upload/' in l for l in d['log'])
    libro = lambda x: x.evaluate("() => B.cp(Stato.prendi(B.ID))")
    A = acceso('A'); A.evaluate("() => Stato.salva(B.cp(B.base))"); sync(A); C = acceso('B'); sync(C)
    A.evaluate("() => Stato.salva(BibliotecaUI.cestinaPdf(Stato.prendi(B.ID), new Set([B.ATL]), Date.now()))")
    A.evaluate("() => { const l = Stato.prendi(B.ID); window.__via = BibliotecaUI.eliminaPerSempre(l, l.pdfCestino[0], () => 0); }"); A.get_by_role('button', name='Elimina', exact=True).click(); via = A.evaluate("() => window.__via")
    C.evaluate("() => Stato.salva(B.lett(B.nuovo(Stato.prendi(B.ID), B.pdf('Esercizi.pdf', 2), Date.now()), 'Bio1.1', [4, 5], Date.now()))")
    sync(A); sync(C); sync(A); a, c = libro(A), libro(C); fermi = [sync(C), sync(A), sync(C)]
    ok(via is True and a == c and [x['nome'] for x in a['pdf']] == ['Cellula.pdf', 'Esercizi.pdf'] and not a.get('pdfCestino') and len(a.get('lettureStudio', {}).get('Bio1.1', {}).get('lette', [])) == 2, 'L9 A elimina per sempre un PDF, B ne aggiunge uno e legge: stesso libro sui due, l’eliminato non torna (%s)' % [x['nome'] for x in a['pdf']])
    ok(fermi == [0, 0, 0] and libro(A) == a, 'L9 le sync dopo non ricaricano niente (%s)' % fermi)
    C.evaluate("() => Stato.salva(B.nuovo(Stato.prendi(B.ID), B.pdf('Atlas of Histology.pdf', 3), Date.now()))"); sync(C); sync(A); sync(C)
    ok(all(any(x['nome'].startswith('Atlas') for x in libro(k)['pdf']) for k in (A, C)), 'L9 ricaricato apposta su B: torna e resta sui due')
    b.close()
print('\n' + ('TUTTO OK' if not err else '%d FALLITI' % len(err)))
raise SystemExit(1 if err else 0)
