"""Il ripasso si rigioca dal registro (24/12/2026): correggere la chiave di una domanda dà lo stesso ripasso che si avrebbe con la chiave giusta dall'inizio.
Storie casuali col codice vero (Rigioco.segna, Rigioco.rivota, StatQC.unisci): certezza e voti misti, risposte senza certezza, due dispositivi, unione in ogni ordine, più correzioni.
- A un dispositivo e B due dispositivi: storia con voti sbagliati e poi corretti = storia giusta dall'inizio (ripasso, registro, conteggi, esito).
- C registro che non basta (più di 30 tentativi, carta di prima, ritenzione cambiata): mai una data più lontana, e correggere due volte dà lo stesso risultato.
- D nessun tentativo degli altri sparisce; una risposta annullata non rientra dall'altro dispositivo; l'unione non dipende dall'ordine.
- E un dispositivo con l'orologio sbagliato, F un dispositivo con l'app di prima."""
import json, os, sys
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url
srv, BASE = servi(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
JS = """seme0 => {
  let seme = seme0; const caso = () => (seme = (seme * 1103515245 + 12345) % 2147483648) / 2147483648, tra = n => Math.floor(caso() * n), cp = x => JSON.parse(JSON.stringify(x));
  const FUSO = {}, G = 86400000, salva = (q, t) => { q.updatedAt = Math.max(t, (q.updatedAt || 0) + 1); };   // come Stato.salva; FUSO: di quanto è avanti l'orologio di ogni dispositivo
  const T0 = Date.parse('2026-10-01T09:00:00Z'), nuovo = () => ({ id: 'sq-x', type: 'statq', updatedAt: 1, sk: 's', n: 0, ok: 0, ultima: '', esito: false, c: {} });
  // ciò che conta per chi studia; `vc`, `da`, `pr` e updatedAt sono di servizio
  const vista = q => JSON.stringify(StatQC.canon({ n: q.n, ok: q.ok, esito: !!q.esito, ultima: q.ultima, neuro: q.neuro || null, log: (q.confidenceLog || []).map(t => [t.ts, t.corretto, t.livelloCertezza]) }));
  const unisci = (D, a, b) => { const x = StatQC.unisci(D[a], cp(D[b])), y = StatQC.unisci(cp(D[b]), D[a]); if (!StatQC.uguali(x, y)) return false; D[a] = x; D[b] = cp(x); return true; };
  /** Una storia: risposte e sincronizzazioni a istanti fissi. `voti`: quelli dati allora; le correzioni arrivano in mezzo, quando capita, solo dal dispositivo che ha risposto. */
  function gioca(st, giusti) {
    const D = {}, conti = {}; let bene = true; for (const d of st.dev) D[d] = nuovo();
    for (const e of st.eventi) {
      if (e.t === 'r') { const q = D[e.dev], v = giusti ? e.vero : e.voto; conti[e.ts] = Rigioco.segna(q, e.dev, { ts: e.ts, corretto: v, livelloCertezza: e.cert, tempoRispostaMs: 5000 }, v ? '' : 'b').conto; salva(q, Date.parse(e.ts)); }
      else if (e.t === 'u') { if (st.dev.length > 1) bene = unisci(D, 'pc', 'tel') && bene; }
      else if (!giusti) { const q = D[e.dev]; Rigioco.rivota(q, e.dev, conti[e.ts], e.ok, e.ok ? '' : 'b'); salva(q, e.quando + (FUSO[e.dev] || 0)); }
    }
    if (st.dev.length > 1) bene = unisci(D, 'pc', 'tel') && bene;
    return { D, bene };
  }
  function storia(dev, max) {
    const eventi = [], n = 1 + tra(max); let t = T0, date = [];
    for (let i = 0; i < n; i++) {
      t += [60000, 3600000, 86400000, 4 * 86400000, 15 * 86400000][tra(5)] + tra(1000) + 1; const vero = caso() < .65, voto = caso() < .7 ? vero : !vero, d = dev[tra(dev.length)], e = { t: 'r', dev: d, ts: new Date(t + (FUSO[d] || 0)).toISOString(), vero, voto, cert: caso() < .15 ? undefined : 1 + tra(3) };
      eventi.push(e); if (voto !== vero) date.push(e);
      if (caso() < .35) eventi.push({ t: 'u' });
      while (date.length && caso() < .3) { const x = date.splice(tra(date.length), 1)[0]; t += 1000; const giri = caso() < .2 ? 3 : 1; for (let g = 0; g < giri; g++) eventi.push({ t: 'c', dev: x.dev, ts: x.ts, ok: g % 2 ? x.voto : x.vero, quando: t + g }); }
    }
    for (const x of date) { t += 1000; eventi.push({ t: 'c', dev: x.dev, ts: x.ts, ok: x.vero, quando: t }); }
    return { dev, eventi };
  }
  const out = { A: [0, 0, []], B: [0, 0, []], ordine: 0, corrette: 0, C: [0, 0, 0, []], D: [0, 0, []] };
  for (const [k, dev, n, max] of [['A', ['pc'], 4000, 28], ['B', ['pc', 'tel'], 6000, 24]]) for (let i = 0; i < n; i++) {
    const st = storia(dev, max), a = gioca(st, false), b = gioca(st, true); out.corrette += st.eventi.filter(e => e.t === 'c').length; out[k][0]++; if (!a.bene) out.ordine++;
    if (vista(a.D.pc) !== vista(b.D.pc)) { out[k][1]++; if (out[k][2].length < 2) out[k][2].push([st.eventi.map(e => [e.t, e.dev, (e.ts || '').slice(5, 16), e.voto, e.vero, e.cert, e.ok]), vista(a.D.pc), vista(b.D.pc)]); }
  }
  // E: gli stessi due dispositivi, ma uno con l'orologio sbagliato: indietro, avanti di 70 secondi, di un giorno, di un anno
  out.E = [0, 0, [], 0, 0];
  for (let i = 0; i < 6000; i++) {
    FUSO.tel = [70000, G, 400 * G, -G, 3 * G][i % 5]; const st = storia(['pc', 'tel'], 16), a = gioca(st, false), b = gioca(st, true); out.E[0]++; if (!a.bene) out.ordine++;
    if (vista(a.D.pc) !== vista(b.D.pc)) { out.E[1]++; if (out.E[2].length < 1) out.E[2].push([FUSO.tel / G, vista(a.D.pc), vista(b.D.pc)]); }
    // unite: chi risponde adesso, anche con l'orologio indietro, è l'ultima per tutti e due
    const t = st.eventi.length ? T0 + 500 * G : T0, d = i % 2 ? 'pc' : 'tel', ts = new Date(t + (FUSO[d] || 0) - (i % 3 ? 499 * G : 0)).toISOString(), v = caso() < .5; Rigioco.segna(a.D[d], d, { ts, corretto: v, livelloCertezza: 3, tempoRispostaMs: 1 }, ''); salva(a.D[d], Date.parse(ts));
    unisci(a.D, 'pc', 'tel'); const l = a.D.pc.confidenceLog; out.E[3]++; if (l[l.length - 1].ts !== ts || a.D.pc.esito !== v || vista(a.D.pc) !== vista(a.D.tel)) out.E[4]++;
  }
  delete FUSO.tel;
  // F: senza correzioni, l'unione sceglie come prima; e con un dispositivo che ha ancora l'app di prima (niente tu, tl, tn, da) non si perde niente in più
  const PRIMA = (a, b) => { const k = r => JSON.stringify(StatQC.canon([r.ultima || '', !!r.esito, r.scelte || null, r.sk || ''])); return a.updatedAt !== b.updatedAt ? (a.updatedAt > b.updatedAt ? a : b) : k(a) >= k(b) ? a : b; };
  const vecchia = (q, dev, t) => { const x = StatQC.mio(q, dev); x.n++; if (t.corretto) x.ok++; StatQC.ricalcola(q); q.ultima = ymd(new Date(t.ts)); q.esito = t.corretto; if (t.livelloCertezza) { q.confidenceLog = Neuro.aggiungiTentativo(q.confidenceLog, t); const { contrastivo, rimando, ...p } = Neuro.pianifica(q.neuro, t.livelloCertezza, t.corretto, q.ultima, Ripassi.ritenzione(q.ultima)); q.neuro = p; } };
  out.F = [0, 0, 0, []];
  for (let i = 0; i < 6000; i++) {
    const vec = i % 2 === 1, D = { pc: nuovo(), tel: nuovo() }; FUSO.tel = i % 4 < 2 ? 0 : [70000, G, -G][i % 3]; let t = T0, dati = 0, male = false;
    for (let j = 2 + tra(14); j > 0; j--) {
      t += 1000 + tra(3 * G); const d = caso() < .5 ? 'pc' : 'tel', v = caso() < .6, a = { ts: new Date(t + (FUSO[d] || 0)).toISOString(), corretto: v, livelloCertezza: caso() < .2 ? undefined : 1 + tra(3), tempoRispostaMs: 1 };
      if (vec && d === 'tel') vecchia(D[d], d, a); else Rigioco.segna(D[d], d, a, ''); salva(D[d], Date.parse(a.ts)); dati++;
      if (caso() < .4) { const w = JSON.parse(vista({ ...PRIMA(D.pc, D.tel), n: 0, ok: 0 })); if (!unisci(D, 'pc', 'tel')) out.ordine++; const u = JSON.parse(vista({ ...D.pc, n: 0, ok: 0 })); if (JSON.stringify(w) !== JSON.stringify(u)) { male = true; if (out.F[3].length < 1) out.F[3].push([vec, w, u]); } }
    }
    unisci(D, 'pc', 'tel'); out.F[0]++; if (male) out.F[1]++; if (D.pc.n !== dati) out.F[2]++;
  }
  delete FUSO.tel;
  // C: registro che non basta
  for (let i = 0; i < 3000; i++) {
    const tipo = i % 3, q = nuovo(), conti = []; let t = T0; if (tipo === 1) { q.neuro = { iv: 12, ease: 2.5, due: '2026-10-05', reps: 2, ultimoCaso: 'padronanza', d: 5, s: 12, ultimo: '2026-09-23' }; q.confidenceLog = [{ ts: '2026-09-23T10:00:00.000Z', corretto: true, livelloCertezza: 2, tempoRispostaMs: 1 }]; }
    const n = tipo === 0 ? 31 + tra(12) : 2 + tra(6); for (let j = 0; j < n; j++) { t += 86400000 * (1 + tra(5)); const v = caso() < .7; conti.push(Rigioco.segna(q, 'pc', { ts: new Date(t).toISOString(), corretto: v, livelloCertezza: 1 + tra(3), tempoRispostaMs: 1 }, '').conto); }
    if (tipo === 2) { q.neuro = { ...q.neuro, due: Neuro.piuGiorni(q.neuro.due, 3 + tra(9)) }; } if (tipo === 1) delete q.da;
    const c = conti[tipo === 0 ? tra(n - 30) : tra(n)], p0 = vista(q), due0 = q.neuro.due, prima = c.ok, altri = JSON.stringify((q.confidenceLog || []).filter(x => x.ts !== c.ts)), passo = v => { Rigioco.rivota(q, 'pc', c, v, ''); return vista(q); };
    const u = passo(!prima); const lontana = q.neuro.due > due0, d = passo(prima), t3 = passo(!prima); out.C[0]++;
    if (lontana) out.C[1]++; if (d !== p0 || t3 !== u || JSON.stringify((q.confidenceLog || []).filter(x => x.ts !== c.ts)) !== altri) { out.C[2]++; if (out.C[3].length < 2) out.C[3].push([tipo, p0, u, d, t3]); }
  }
  // D: annullata su un dispositivo, l'altro ce l'ha ancora; e una risposta data dopo sull'altro non si perde
  for (let i = 0; i < 3000; i++) {
    const D = { pc: nuovo(), tel: nuovo() }, R = nuovo(); let t = T0; const r = (d, v, cert, vale) => { t += 86400000 * (1 + tra(4)); const a = [{ ts: new Date(t).toISOString(), corretto: v, livelloCertezza: cert, tempoRispostaMs: 1 }, v ? '' : 'b']; if (vale) Rigioco.segna(R, d, ...a); const { conto } = Rigioco.segna(D[d], d, ...a); salva(D[d], t); return conto; };
    for (let j = tra(4); j > 0; j--) r('pc', caso() < .6, 1 + tra(3), true); const via = r('pc', caso() < .5, 1 + tra(3), false); unisci(D, 'pc', 'tel'); const dopo = tra(3); for (let j = 0; j < dopo; j++) r('tel', caso() < .6, 1 + tra(3), true);
    Rigioco.rivota(D.pc, 'pc', via, null, ''); salva(D.pc, t + 5000); const vecchia = cp(D.tel); unisci(D, 'pc', 'tel'); D.vecchia = vecchia; unisci(D, 'pc', 'vecchia'); out.D[0]++; if (vista(D.pc) !== vista(R)) { out.D[1]++; if (out.D[2].length < 2) out.D[2].push([dopo, vista(D.pc), vista(R)]); }
  }
  return out;
}"""
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_context(service_workers='block', bypass_csp=True).new_page(); pg.on('pageerror', lambda e: ok(False, 'errore di pagina ' + str(e)[:160])); pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    seme = int(sys.argv[1]) if len(sys.argv) > 1 else 24122026; r = pg.evaluate(JS, seme); print('seme', seme, '· correzioni', r['corrette'])
    for k, nome in (('A', 'un dispositivo'), ('B', 'due dispositivi, unione quando capita')): ok(r[k][0] >= 4000 and r[k][1] == 0, '%s %s: %d storie, diverse dalla chiave giusta dall’inizio: %d %s' % (k, nome, r[k][0], r[k][1], json.dumps(r[k][2], ensure_ascii=False)[:2500]))
    ok(r['corrette'] > 5000 and r['ordine'] == 0, 'D l’unione non dipende dall’ordine, in tutte le storie (%d casi diversi)' % r['ordine'])
    ok(r['E'][1] == 0, 'E un orologio sbagliato (−1 giorno, +70 s, +1, +3, +400 giorni): %d storie, diverse dalla chiave giusta %d %s' % (r['E'][0], r['E'][1], json.dumps(r['E'][2])[:1500]))
    ok(r['E'][3] == 6000 and r['E'][4] == 0, 'E una risposta datata nel futuro non vince per sempre: dopo l’unione la successiva è l’ultima su tutti e due (%d casi diversi)' % r['E'][4])
    ok(r['F'][1] == 0, 'F senza correzioni, anche con un’app di prima sull’altro dispositivo: vince la stessa copia di prima (%d storie, %d diverse) %s' % (r['F'][0], r['F'][1], json.dumps(r['F'][3])[:1800])); ok(r['F'][2] == 0, 'F nessuna risposta persa nei conteggi (%d)' % r['F'][2])
    ok(r['C'][1] == 0, 'C registro incompleto: data più lontana in %d casi su %d' % (r['C'][1], r['C'][0])); ok(r['C'][2] == 0, 'C corretta tre volte: stesso risultato, gli altri tentativi restano (%d diversi) %s' % (r['C'][2], json.dumps(r['C'][3])[:1500]))
    ok(r['D'][1] == 0, 'D risposta annullata: non rientra, e quelle date dopo sull’altro restano (%d storie, %d diverse) %s' % (r['D'][0], r['D'][1], json.dumps(r['D'][2])[:1500]))
    b.close()
srv.shutdown(); print('TUTTO OK' if not err else '%d FALLITI' % len(err)); raise SystemExit(1 if err else 0)
