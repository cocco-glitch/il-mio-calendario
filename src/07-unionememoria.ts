// 07-unionememoria.ts — 22/12: i ripassi fatti su due dispositivi si uniscono, non «vince l'ultimo» (SCOUT 18, proposta 15).
// Prima: dimenticata sull'iPad e fatta bene sull'iPhone prima della sync → il voto dell'iPad spariva e il ripasso andava a 262 giorni
// invece di 15. Lo usa Stato.unisci (03-modello.ts) per il tipo 'memoria'. Puro: niente DOM, Stato o rete. Test: test/memoria_unione.py.
//
// - Vince updatedAt (a parità: più ripassi, poi ordine canonico); al suo log si aggiungono i ripassi che non ha. Se cambia qualcosa la data è
//   la più alta + 1 ms, così l'unione riparte; se non cambia niente il record resta com'è (nessun rimbalzo fra dispositivi).
// - Sotto-step e concetti hanno UN voto al giorno (rifare lo stesso giorno lo sostituisce): si aggiungono solo i giorni mancanti. Carte, appunti
//   e pagine ne hanno quanti ne fai: per voci identiche si tiene il numero più alto dei due, mai la somma (i conteggi non si gonfiano).
// - Annulla e backup ripristinato: il record più recente è l'altro senza gli ultimi ripassi → tolti apposta, non tornano. Quindi nessuno deve riscrivere
//   una memoria senza un voto nuovo: sembrerebbe un annulla e cancellerebbe il ripasso dell'altro dispositivo (Studio.segna, Ripassi, Cattura).
// - 24/12, voti tolti (`tolti`, flashcard): «Annulla» e poi un altro voto fa tornare pari il conto, e il voto sbagliato rientrava dall'altra copia. La memoria tiene la chiave di ogni voto tolto: l'unione lo toglie
//   da tutte e due le copie prima di unirle, chiunque abbia scritto per ultimo. Tolto l'unico voto resta una lapide col registro vuoto. Test: test/voti_tolti.py
// - Stato FSRS: si rigioca il log unito. S = S salvata × (S rigiocata del log unito / S rigiocata del log salvato): con il log intero è il valore
//   esatto, con un log tagliato a 50 voci l'errore del taglio sta in entrambe e in gran parte si elide. La data del
//   prossimo ripasso non dipende dalle impostazioni del dispositivo che unisce, quindi è la stessa ovunque.
const UnioneMem = (() => {
  type Voce = [string, number, ...unknown[]];
  type M = Memoria & { prima?: MemoriaPrima | null; esposto?: boolean; schede?: string[]; ver?: [string, number, number, number][]; fortOggi?: number; acc?: string };
  const tutti = (a: M, b?: M | null) => [...new Set([a, b].flatMap(m => m?.tolti || []))].sort().slice(-100);   // in ordine di data: oltre 100 escono i più vecchi, uguali ovunque
  /** 31/12 (N91): l'ora vera di una memoria. Passata a un'altra carta è riscritta adesso senza voti nuovi: con la data di adesso il voto fatto intanto altrove sembrava annullato. Test: n91_ripasso_spostato.py */
  const spostata = (m: M) => !!m.sp && m.sp[0] === m.n, vera = (m: M) => spostata(m) && m.sp![1] || m.updatedAt || 0;
  const passa = (m: Memoria, id = m.id, er = m.er): Memoria => ({ ...m, id, er, sp: [m.n, vera(m as M)] });
  type Gioco = { d: number; s: number; lapsi: number };
  const DATA = /^\d{4}-\d{2}-\d{2}$/;
  const log = (m: M): Voce[] => (Array.isArray(m.log) ? m.log as unknown[] : []).filter(x => Array.isArray(x) && DATA.test(x[0])) as Voce[];
  const chiave = (x: unknown) => JSON.stringify(x), lim = (x: number, a: number, b: number) => Math.min(b, Math.max(a, x));
  const giorni = (a: string, b: string) => Math.round((Date.parse(b) - Date.parse(a)) / 864e5) || 0;

  /** Stato FSRS dopo un log (voto 0 = solo esposto, non è un ripasso); null se non c'è nessun voto. */
  function rigioca(l: Voce[]): Gioco | null {
    let st: { d: number; s: number } | null = null, u = '', lapsi = 0;
    for (const [g, v] of l) if (v > 0) { if (st && v === 1) lapsi++; st = Fsrs.passo(st, v, u ? Math.max(0, giorni(u, g)) : 0); u = g; }
    return st && { ...st, lapsi };
  }
  /** 24/12 (D): i ripassi credibili di un log, fino al giorno `max`. Il log si scrive in ordine di tempo: una data che va contro le altre è di un dispositivo con l'orologio sbagliato, avanti o indietro. Resta la fila
   *  ordinata più lunga (a parità, quella che finisce più tardi nel log). Gli altri voti restano nel registro, davanti, e non entrano nei calcoli: non si cancellano e non si ridatano, perché a sbagliare può essere
   *  l'orologio di adesso. */
  function credibili(l: Voce[], max: string): Voce[] {
    const p = l.filter(x => x[0] <= max); if (p.every((x, i) => !i || p[i - 1][0] <= x[0])) return p;
    const n = p.map(() => 1), da = p.map(() => -1); let f = 0;
    p.forEach((x, i) => { for (let j = 0; j < i; j++) if (p[j][0] <= x[0] && n[j] + 1 >= n[i]) { n[i] = n[j] + 1; da[i] = j; } if (n[i] >= n[f]) f = i; });
    const out: Voce[] = []; for (let i = f; i >= 0; i = da[i]) out.unshift(p[i]); return out;
  }
  const davanti = (l: Voce[], buoni: Voce[]) => l.filter(x => !buoni.includes(x)).concat(buoni);
  /** Una memoria come sarebbe senza i ripassi non credibili (oltre `max` = domani, un giorno per i fusi). `iv` = giorni fino al prossimo ripasso, dalla stabilità. Se il voto scartato era «Ripeti»,
   *  o non resta nessun ripasso, torna oggi. Il registro resta intero, i voti scartati davanti. La usa Ripassi.letta. Test: orologio_avanti.py, orologio_ripassi.py */
  function vista<T extends Memoria>(r: T, oggi: string, max: string, iv: (s: number) => number): T {
    const m = r as unknown as M, g = m.log as unknown as Voce[], avanti = (m.ultimo || '') > max;
    if (!avanti && (!Array.isArray(g) || g.every((x, i) => !i || g[i - 1]?.[0] <= x?.[0]))) return r;   // quasi sempre: niente da fare
    const l = log(m), b = credibili(l, max), f = b[b.length - 1], via = l.filter(x => !b.includes(x)), u = f && rigioca(b), reg = { ...r, log: via.concat(b) }, piu = (g: string, n: number) => new Date(Date.parse(g) + n * 864e5).toISOString().slice(0, 10);
    if (f ? f[0] === m.ultimo : !avanti) return reg as T;   // già salvata senza quei voti
    if (!u) return { ...reg, ultimo: f ? f[0] : piu(oggi, -1), due: oggi, ...(f ? { ...Fsrs.esposizione(), esposto: true } : {}) } as T;
    const st = m.n > l.length ? corretto(m, rigioca(l), u) : { d: u.d, s: u.s }, d = piu(f![0], f![1] === 1 ? 0 : iv(st.s));
    return { ...reg, ...st, ultimo: f![0], due: via.some(x => x[0] > max && x[1] === 1) && d > oggi ? oggi : d } as T;
  }
  /** Stato salvato + ciò che cambia tra il log salvato (q) e quello unito (u). */
  const corretto = (x: { d: number; s: number } | null | undefined, q: Gioco | null, u: Gioco): { d: number; s: number } =>
    x && q && x.s > 0 ? { d: lim(x.d + u.d - q.d, 1, 10), s: lim(x.s * u.s / q.s, 0.1, 36500) } : { d: u.d, s: u.s };

  /** Giorni al prossimo ripasso dalla stabilità s, con la ritenzione che spiega gli intervalli salvati nelle due copie (0,90 se li spiega; se
   *  no quella a metà fra le possibili); se nessuna li spiega, in proporzione. Non si legge la ritenzione di questo dispositivo: un altro, con
   *  un esame o una scelta diversa, darebbe un'altra data e le copie non convergerebbero. */
  function intervallo(r: M, x: M, s: number): number {
    const iv = (m: M) => giorni(m.ultimo || '', m.due), spiega = (m: M) => (q: number) => Fsrs.intervallo(m.s, q / 100) === iv(m);
    const q = Array.from({ length: 50 }, (_, i) => i + 50).filter(spiega(r)), due = q.filter(spiega(x)), l = due.length ? due : q;
    return l.length ? Fsrs.intervallo(s, (l.includes(90) ? 90 : l[l.length >> 1]) / 100) : lim(Math.round(iv(r) * s / r.s), 1, 365);
  }

  /** I ripassi dell'altra copia (o) che il vincitore (v) non ha. */
  function mancanti(v: M, o: M, lv: Voce[], lo: Voce[], certi = false): Voce[] {
    const via = o.n - v.n, resto = lo.length - via;
    if (!certi && via > 0 && resto > 0 && resto <= lv.length && lo.slice(0, resto).every((x, i) => chiave(x) === chiave(lv[lv.length - resto + i]))) return [];   // annullati (se sono scritti in `tolti` non si indovina: ciò che manca è dell'altro dispositivo)
    let l: Voce[];
    if (/^(sub|con):/.test(v.er)) {
      const g = new Set(lv.map(x => x[0]));
      l = lo.filter((x, i) => !g.has(x[0]) && !(!i && v.er[0] === 's' && lo.length === o.n));   // il primo voto di un sotto-step è l'apprendimento: ce n'è uno solo
    } else {
      const c = new Map<string, number>(); for (const x of lv) c.set(chiave(x), (c.get(chiave(x)) || 0) + 1);
      l = lo.filter(x => { const k = chiave(x), n = c.get(k) || 0; c.set(k, n - 1); return n <= 0; });
    }
    return v.n > lv.length ? l.filter(x => x[0] > credibili(lv, '9')[0][0]) : l;   // log tagliato: ciò che è più vecchio della sua prima voce era già contato
  }

  /** Un record malformato (backup modificato a mano) non deve fermare la sincronizzazione: decide «vince l'ultimo». */
  function unisci(a: Memoria, b: Memoria): Memoria | null {
    try { return conTolti(a, b); } catch (e) { console.warn('[UnioneMem]', e); return null; }
  }
  /** La memoria come sarebbe senza i voti `t`. */
  function senza(m: M, t: string[]): M {
    const l = log(m), q = l.filter(x => !t.includes(chiave(x))), b = credibili(q, '9'), f = b[b.length - 1], u = rigioca(b), prima = rigioca(credibili(l, '9')); if (q.length === l.length) return m;
    const st = u ? corretto(m, prima, u) : Fsrs.esposizione();
    return { ...m, ...st, log: q as Memoria['log'], n: m.n - l.length + q.length, lapsi: Math.max(0, m.lapsi - (prima?.lapsi || 0) + (u?.lapsi || 0)), ...(f ? { ultimo: f[0], due: new Date(Date.parse(f[0]) + (f[1] === 1 ? 0 : m.due > (m.ultimo || '') ? intervallo(m, m, st.s) : Fsrs.intervallo(st.s, .9)) * 864e5).toISOString().slice(0, 10) } : {}) };
  }
  function conTolti(a: Memoria, b: Memoria): Memoria | null {
    const t = tutti(a, b); if (!t.length || a.acc && b.acc && a.acc !== b.acc) return unione(a, b);
    const l = [a, b].sort((x, y) => (y.updatedAt || 0) - (x.updatedAt || 0) || (chiave(StatQC.canon(x)) < chiave(StatQC.canon(y)) ? 1 : -1)) as M[], [x, y] = l.map(m => senza(m, t)), vuota = (m: M) => !log(m).length;
    if (l.some(m => m.deleted && !(m.tolti && vuota(m)))) return null;   // eliminata davvero, o passata a un'altra carta: vince l'ultima
    const w = vuota(x) === vuota(y) ? vuota(x) ? x : unione(x, y, true)! : vuota(x) ? y : x, u = { ...w, tolti: t, updatedAt: l[0].updatedAt };
    return StatQC.uguali(u, l[0]) ? l[0] : { ...u, updatedAt: l[0].updatedAt + 1 };
  }
  /** Le due copie unite; null = decide «vince l'ultimo» (una è eliminata, o sono di due account). Se non c'è niente da aggiungere torna il vincitore. */
  function unione(a: Memoria, b: Memoria, certi = false): Memoria | null {
    const A = a as M, B = b as M;
    if (A.deleted || B.deleted || (A.acc && B.acc && A.acc !== B.acc)) return null;
    const diff = vera(A) - vera(B) || (A.n || 0) - (B.n || 0) || (A.updatedAt || 0) - (B.updatedAt || 0) || (chiave(StatQC.canon(A)) >= chiave(StatQC.canon(B)) ? 1 : -1);
    const [v, o] = diff > 0 ? [A, B] : [B, A], lv = log(v), lo = log(o);
    const nuovi = lv.length && lo.length ? mancanti(v, o, lv, lo, certi) : [];
    if (!nuovi.length) return (v.updatedAt || 0) >= (o.updatedAt || 0) ? v : { ...passa(v), updatedAt: o.updatedAt + 1 };   // vince, ma l'altra ha la data più nuova: deve arrivare ovunque
    // nello stesso giorno: prima i ripassi in comune, poi quelli dell'altra copia, poi i suoi
    const comuni = new Set(lo.map(chiave)), posto = (x: Voce) => nuovi.includes(x) ? 1 : comuni.has(chiave(x)) ? 0 : 2;
    // 24/12: un voto con la data sbagliata resta fuori dai calcoli anche se lo ha già scartato una copia sola; `lr` = i voti che lo stato salvato di r comprende
    const via = new Set([lv, lo].flatMap(l => { const b = credibili(l, '9'); return l.filter(x => !b.includes(x)).map(chiave); }));
    const buoni = (l: Voce[]) => credibili(l.filter(x => !via.has(chiave(x))), '9'), ult = (l: Voce[]) => l.length ? l[l.length - 1][0] : '';
    const bv = buoni(lv), bo = buoni(lo), r = ult(bo) > ult(bv) ? o : v, br = r === v ? bv : bo, lr = ult(br) === r.ultimo ? br : credibili(log(r), r.ultimo || '9');
    const l = credibili(bv.concat(nuovi.filter(x => bo.includes(x))).sort((x, y) => x[0] < y[0] ? -1 : x[0] > y[0] ? 1 : posto(x) - posto(y)), '9'), u = rigioca(l), fin = l[l.length - 1];
    const n = Math.max(v.n + nuovi.length, o.n > lo.length ? o.n : 0), lapsi = (v.lapsi || 0) + (u ? u.lapsi : 0) - (rigioca(bv)?.lapsi || 0);
    const m: M = { ...v, d: r.d, s: r.s, due: r.due, ultimo: fin[0], n, lapsi, log: davanti(lv.concat(nuovi), l).slice(v.er.startsWith('appunto:') ? -30 : -50) as Memoria['log'], updatedAt: Math.max(A.updatedAt || 0, B.updatedAt || 0) + 1 };
    if (spostata(A) || spostata(B)) m.sp = [n, Math.max(vera(A), vera(B)) + 1]; else delete m.sp;
    if (u) {
      Object.assign(m, corretto(r, rigioca(lr), u)); delete m.esposto;
      const iv = giorni(r.ultimo || '', r.due), dopo = fin[1] === 1 && iv <= 1 ? iv : intervallo(r, r === v ? o : v, m.s);
      m.due = new Date(Date.parse(fin[0]) + dopo * 864e5).toISOString().slice(0, 10);
    }
    if (/^(sub|con):/.test(v.er)) {   // `prima` = lo stato da cui si riparte se il voto di quel giorno si corregge
      const p = l.slice(0, -1), up = rigioca(p);
      if (p.length) m.prima = { ...(r.prima || { due: o.due }), ...(up ? corretto(r.prima, rigioca(lr.slice(0, -1)), up) : { ...Fsrs.esposizione(), esposto: true }), ultimo: p[p.length - 1][0], n: n - 1, lapsi: lapsi - (up && fin[1] === 1 ? 1 : 0) };
      if (up) delete m.prima!.esposto;
      if (o.schede) m.schede = o.schede.filter(x => !(v.schede || []).includes(x)).concat(v.schede || []).slice(-30);
      if (o.ver) {
        const g = new Set((v.ver || []).map(x => x[0]));
        m.ver = (v.ver || []).concat(o.ver.filter(x => !g.has(x[0]))).sort((x, y) => x[0] < y[0] ? -1 : 1).slice(-20); m.fortOggi = r.fortOggi;
      }
    }
    return m;
  }
  return { unisci, fondi: conTolti, passa, vera, tutti, senza, chiave, rigioca, credibili, davanti, log, vista };
})();
