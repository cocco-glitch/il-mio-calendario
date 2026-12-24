"""24/12/2026, sistema «piano» (1.4): nessun argomento sparisce, qualunque cosa si faccia. Sequenze a caso, col seme fisso: argomenti spuntati, voci spostate a mano,
giorni che passano, ore, taglio e data cambiati, un piano eliminato, ricalcoli. 360 px, servizi spenti, dati inventati (IT e EN). Dopo ogni passo:
- gli argomenti di ogni piano (dentro + fuori) sono sempre gli stessi, nessuno due volte; dopo un ricalcolo ognuno è in calendario, fatto o dichiarato fuori;
- le spunte non diminuiscono e un argomento finito resta finito; nessuna voce con la stessa chiave due volte;
- dopo un ricalcolo: niente di nuovo prima di oggi o dal giorno dell'esame, niente sovrapposizioni, mai oltre le ore scritte (2 minuti
  di arrotondamento: 25 di ripassi e tre lezioni da 32 fanno 121 su 120, una volta su 200 sequenze);
- ricalcolare subito una seconda volta non cambia né giorni né argomenti (N27: un'Elaborazione mai fatta data per fatta).
N26: un ripasso spostato a mano non porta il giorno vecchio nel calendario nuovo; rimettendo il piano di prima («Annulla») torna spostato; vale anche per gli
spostamenti salvati prima del 24/12, senza `ric`, che un salvataggio automatico del piano non deve toccare (rilievo di D). Provato rompendo l'app in 5 punti: tutti visti.
Uso: python3 test/piano_integro.py [semi]"""
import os, sys
from playwright.sync_api import sync_playwright
from comune import servi
from comune_ricalcola import GIORNI, strumenti

QUI = os.path.dirname(os.path.abspath(__file__))
srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(QUI, '..', 'dist'))
err = []; SEMI = int(sys.argv[1]) if len(sys.argv) > 1 else 40
L = [('BIO', 'Biologia', 14, 22, 'ai-r1'), ('CHI', 'Chimica', 10, 34, 'ai-r2'), ('ECO', 'Economics', 8, 46, 'ai-r3')]
PASSI = """async ([seme, passi]) => {
  let x = seme * 7919 + 13; const caso = n => { x = (x * 1103515245 + 12345) % 2147483648; return Math.floor(x / 65536) % n; };
  const piani = () => Studio.pkPiani().filter(p => PianiAI.eAI(p)), oggiK = () => ymd(new Date()), storia = [], guasti = [], tutte = p => (p.unita || []).concat(p.unitaFuori || []).map(u => u.uid);
  const voci = p => p.giorni.flatMap(g => g.voci.map(v => ({ v, d: Studio.dataVoce(v, g, p.id) }))), fatto = (p, u) => { const l = voci(p).filter(y => y.v.uid === u && y.v.livelloCognitivo === 1 && !y.v.isRipassoFSRS); return l.length > 0 && l.every(y => Studio.stepFatto(y.v.k, p)); };
  const spunte = () => [...Stato.rec.values()].filter(r => r.id.startsWith('prog-step-') && r.fatta).length, forma = p => voci(p).filter(y => y.v.uid && !Studio.stepFatto(y.v.k, p)).map(y => [y.d, y.v.uid, y.v.livelloCognitivo, !!y.v.isRipassoFSRS, y.v.min].join()).sort();
  const atteso = new Map(piani().map(p => [p.id, tutte(p).sort().join()])), finiti = new Map(piani().map(p => [p.id, new Set()])); let nSp = spunte(), ore = 6;
  const guarda = (passo, ric) => { const no = t => guasti.push(storia.length + ' ' + passo + ': ' + t), o = [], giorno = {};
    for (const p of piani()) {
      const u = tutte(p); if (u.slice().sort().join() !== atteso.get(p.id)) no(p.id + ' argomenti cambiati: ' + u.length); if (new Set(u).size !== u.length) no(p.id + ' argomento doppio');
      const ks = voci(p).filter(y => y.v.uid).map(y => y.v.k); if (new Set(ks).size !== ks.length) no(p.id + ' voce doppia');
      for (const f of finiti.get(p.id)) if (!fatto(p, f)) no(p.id + ' ' + f + ' era finito, ora no'); for (const f of u) if (fatto(p, f)) finiti.get(p.id).add(f);
      if (p.vincoliAI.dataTarget <= oggiK()) continue;
      if (ric) { const fuori = new Set((p.unitaFuori || []).map(z => z.uid).concat(p.lezioniFuori || [])), dentro = new Set(voci(p).filter(y => y.v.livelloCognitivo === 1 && !y.v.isRipassoFSRS).map(y => y.v.uid)); for (const f of u) if (!dentro.has(f) && !fuori.has(f)) no(p.id + ' ' + f + ' sparito in silenzio'); }
      for (const { v, d } of voci(p)) if (v.uid && !Studio.stepFatto(v.k, p) && ric) { if (d < oggiK() || d >= p.vincoliAI.dataTarget) no(p.id + ' voce da fare il ' + d); if (v.ora) { const a = daDt(d + 'T' + v.ora).getTime(); o.push([a, a + v.min * 6e4]); } giorno[d] = (giorno[d] || 0) + v.min; }
    }
    if (ric) { o.sort((a, b) => a[0] - b[0]); const s = o.filter((y, i) => i && y[0] < o[i - 1][1]).length; if (s) no(s + ' sovrapposte'); const m = Math.max(0, ...Object.values(giorno)); if (m > ore * 60 + 2) no(m + ' minuti con ' + ore + ' ore'); }
    const n = spunte(); if (n < nSp) no('spunte ' + nSp + ' → ' + n); nSp = n; };
  const ricalcola = async taglio => { const l = piani().filter(p => p.vincoliAI.dataTarget > oggiK()); if (!l.length) return; const rr = l.map(p => ({ p, data: p.vincoliAI.dataTarget, rim: new Set() })); for (const r of rr) r.s = await AdattaPiano.svolto(r.p, r.rim);
    const e = await Ricalcola.giro(rr, ore * 60, r => ({ ...r.p.vincoliAI, quota: undefined, gruppo: undefined, taglio: undefined, giornata: l.length > 1 || undefined, maxOreGiorno: ore, gradino: taglio || 1, oreFisse: taglio > 1 || undefined }), []); await Stato.atomico(() => { for (const y of e) PianiAI.salvaPiano(y.n); }); };
  for (let i = 0; i < passi; i++) {
    const ps = piani(), p = ps[caso(ps.length)], da = voci(p).filter(y => y.v.uid && !Studio.stepFatto(y.v.k, p)), c = caso(10); let nome = '', ric = false;
    if (c < 3 && da.length) { const u = da[caso(Math.min(8, da.length))].v.uid; nome = 'finito ' + p.id + ' ' + u; for (const y of da) if (y.v.uid === u && y.v.livelloCognitivo === 1 && !y.v.isRipassoFSRS) Studio.segnaStepAMano(y.v.k, p, true); }
    else if (c === 3 && da.length) { const y = da[caso(da.length)], d = ymd(piuGiorni(new Date(), 1 + caso(5))); nome = 'spostata ' + y.v.k + ' al ' + d; Studio.sposta(y.v.k, d, p.id); }
    else if (c === 4) { const g = 1 + caso(4); nome = 'passano ' + g + ' giorni'; await window.__avanti(g); }
    else if (c === 5 && ps.length > 1 && i > passi / 2) { nome = 'eliminato ' + p.id; Stato.elimina('pk-' + p.id); }
    else { ore = [2, 4, 6, 8][caso(4)]; const t = [0, 0, 2, 4, 5, 7, 6][caso(7)]; nome = 'ricalcola ' + ore + ' h, taglio ' + t; ric = true; await ricalcola(t);
      const a = piani().map(forma); storia.push(nome); guarda(nome, true); await ricalcola(t); const b = piani().map(forma); if (JSON.stringify(a) !== JSON.stringify(b)) guasti.push(storia.length + ' ' + nome + ': la seconda volta cambia, ' + a.map((y, k) => y.filter(z => !b[k].includes(z)).length + '/' + y.length)); }
    storia.push(nome); guarda(nome, ric);
  }
  return { storia, guasti: guasti.slice(0, 12), n: guasti.length }; }"""

with sync_playwright() as pw:
    br = pw.chromium.launch(); ok, pagina, piani, apri, num, cambia, fascia, foto = strumenti(br, BASE, err)
    for seme in range(1, SEMI + 1):
        ctx, pg = pagina(); piani(pg, L); pg.clock.set_fixed_time("2026-12-23T07:00:00+01:00"); pg.evaluate("() => caricaChunk('ricalcola.js', () => typeof Ricalcola !== 'undefined')")
        pg.evaluate("() => { const D = Date, giu = { n: 0 }; window.__avanti = async g => { giu.n += g * 864e5; Stato.salva({ id: 'mat-ZZ', type: 'materia', updatedAt: 0, codice: 'ZZ', nome: 'x' }, true); }; const N = class extends D { constructor(...a) { a.length ? super(...a) : super(D.now() + giu.n); } static now() { return D.now() + giu.n; } }; window.Date = N; }")
        r = pg.evaluate(PASSI, [seme, 14]); ok(r['n'] == 0, 'seme %d, %d passi (%s)%s' % (seme, len(r['storia']), ' · '.join(r['storia'][:4]) + '…', '' if not r['n'] else '\n      ' + '\n      '.join(r['guasti']))); ctx.close()
    N26 = """async vecchio => { const P = () => Studio.pkPiani().find(p => p.id === 'ai-r1'), dove = k => { const p = P(); for (const g of p.giorni) for (const v of g.voci) if (v.k === k) return [Studio.dataVoce(v, g, p.id), g.data]; return null; };
      const p = P(), rip = p.giorni.flatMap(g => g.voci).filter(v => v.isRipassoFSRS), k = rip[Math.floor(rip.length / 2)].k, d = ymd(piuGiorni(new Date(), 1)), copia = JSON.stringify(p); Studio.sposta(k, d, p.id); if (vecchio) { const r = Stato.rec.get('sp-ai-r1-' + k); delete r.ric; }
      const mosso = dove(k); await new Promise(f => setTimeout(f, 5)); await AdattaPiano.ricalcola(P()); const dopo = dove(k), rev = P().rev; PianiAI.salvaPiano(JSON.parse(copia)); return { d, mosso, dopo, rev, annulla: dove(k) }; }"""
    for vecchio in (False, True):
        ctx, pg = pagina(); piani(pg, L[:1]); r = pg.evaluate(N26, vecchio); c = 'salvato prima di oggi' if vecchio else 'di adesso'
        ok(r['mosso'][0] == r['d'] != r['mosso'][1] and r['rev'] and (r['dopo'] is None or r['dopo'][0] == r['dopo'][1]), 'N26 ripasso spostato a mano (%s): dopo il ricalcolo sta nel giorno del piano nuovo (%s)' % (c, r))
        ok(r['annulla'][0] == r['d'], 'N26 rimesso il piano di prima, torna dove lo si era spostato')
        ctx.close()
    AUTO = """async ricalcolato => { const P = () => Studio.pkPiani().find(p => p.id === 'ai-r1'), dove = k => { const p = P(); for (const g of p.giorni) for (const v of g.voci) if (v.k === k) return Studio.dataVoce(v, g, p.id); };
      if (ricalcolato) { await AdattaPiano.ricalcola(P()); const c = JSON.parse(JSON.stringify(P())); delete c.ric; PianiAI.salvaPiano(c, true); }   // ricalcolato con la versione di prima
      const rip = P().giorni.flatMap(g => g.voci).filter(v => v.isRipassoFSRS), k = rip[Math.floor(rip.length / 2)].k, d = ymd(piuGiorni(new Date(), 1)); Studio.sposta(k, d, 'ai-r1'); delete Stato.rec.get('sp-ai-r1-' + k).ric; Stato.notifica();
      await new Promise(f => setTimeout(f, 5)); const c = JSON.parse(JSON.stringify(P())); c.titolo += ' '; PianiAI.salvaPiano(c, true); await new Promise(f => setTimeout(f, 5)); const auto = dove(k); await AdattaPiano.ricalcola(P()); const p = P(), dopo = p.giorni.some(g => g.voci.some(v => v.k === k && Studio.dataVoce(v, g, p.id) !== g.data)); return { rev: P().rev, d, auto, dopo }; }"""
    for ricalcolato in (False, True):
        ctx, pg = pagina(); piani(pg, L[:1]); r = pg.evaluate(AUTO, ricalcolato); ok(r['auto'] == r['d'] and not r['dopo'], 'spostato prima dell’aggiornamento%s: il piano che si salva da solo lo lascia, il primo «Ricalcola» no (%s)' % (', su un piano già ricalcolato' if ricalcolato else '', r)); ctx.close()
    # la via dello studente: «Chiudi la giornata» sposta a domani i ripassi non fatti, poi si ricalcola
    ctx, pg = pagina(); piani(pg, L[:1]); pg.clock.set_fixed_time('2026-12-25T21:30:00+01:00'); pg.evaluate("() => { document.querySelectorAll('.aiuto').forEach(x => x.remove()); apriChiusura(); }"); pg.locator('.foglio .widget-riga').first.wait_for()
    chi = pg.evaluate("() => { const b = [...document.querySelectorAll('.foglio button.chip')].filter(x => /Sposta a domani/.test(x.textContent)).length; for (let i = 0; i < b; i++) [...document.querySelectorAll('.foglio button.chip')].find(x => /Sposta a domani/.test(x.textContent)).click(); return b; }"); pg.locator('.foglio-testa button.forte').click()
    SP = "() => { const p = Studio.pkPiani().find(p => p.id === 'ai-r1'), l = p.giorni.flatMap(g => g.voci.map(v => [v, g])).filter(([v, g]) => v.isRipassoFSRS && Studio.dataVoce(v, g, p.id) !== g.data); return l.length; }"
    m = pg.evaluate(SP); pg.clock.set_fixed_time('2026-12-26T08:00:00+01:00'); pg.evaluate("() => AdattaPiano.ricalcola(Studio.pkPiani().find(p => p.id === 'ai-r1'))"); d = pg.evaluate(SP); s = pg.evaluate(GIORNI)['sopra']; ok(chi > 0 and m > 0 and d == 0 and s == 0, '«Chiudi la giornata» ha spostato %d ripassi; dopo il ricalcolo %d nel giorno vecchio, %d sovrapposte' % (m, d, s)); ctx.close()
    br.close()
srv.shutdown()
print('\n%s' % ('%d ERRORI' % len(err) if err else 'TUTTO OK'))
raise SystemExit(1 if err else 0)
