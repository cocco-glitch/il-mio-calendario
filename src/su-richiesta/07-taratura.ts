// =====================================================================
// M4 (23/12/2026, ok dell'utente): taratura del ricordo sulle flashcard. FSRS usa pesi medi: chi dimentica più in fretta o più piano della
// media riceve i ripassi nel giorno sbagliato. Qui un solo numero k moltiplica la stabilità, SOLO quando si leggono giorni e ricordo
// (Carte.forza): la stabilità salvata e il registro non cambiano, quindi si torna indietro senza perdere niente.
// Si propone solo se valgono tutte e tre (provato su studenti inventati, test/taratura.mjs):
//  1. le previsioni sono per certo sbagliate, su almeno 400 ripassi utili;
//  2. un k stimato solo sul passato prevede meglio i ripassi venuti dopo (origine mobile, limite del 95%);
//  3. k fuori da 0,8-1,25: dentro, i giorni cambierebbero troppo poco.
// Si accende solo se lo studente dice sì. Conta il richiamo con voto proprio: «Scelta» no (si riconosce, non si ricorda) e i quiz no (si indovina 1 su 5).
// Si decide ogni 100 ripassi, sui primi 400, 500, 600…: riaprire la pagina non è un altro tentativo e due dispositivi dicono la stessa cosa.
// =====================================================================
type OssT = { id: string; g: string; t: number; s: number; y: number };
interface EsitoT { n: number; su: number; esito: 'pochi' | 'tara' | 'bene' | 'incerto'; k: number }

const Taratura = (() => {
  const MINIMO = 400, BASTANO = 1000, PASSO = 100, MARGINE = .05, ALTO = .85, POCHI = 100, MIN_K = .5, MAX_K = 2;
  const gg = (a: string, b: string) => Math.round((Date.parse(b + 'T12:00:00Z') - Date.parse(a + 'T12:00:00Z')) / 864e5);
  /** Caso ripetibile (mulberry32): stessi ripassi, stessa risposta. */
  const caso = (seme: number) => { let a = seme >>> 0; return () => { a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; };

  /** Ripassi utili delle carte: dal secondo in poi, almeno un giorno dopo. Il registro si rigioca e deve ridare la stabilità salvata: se no è
   *  tagliato o incompleto, e che cosa prevedeva l'app allora non si sa. */
  function osservazioni(recs: Memoria[]): OssT[] {
    const out: OssT[] = [];
    for (const m of recs) {
      if (m.deleted || !String(m.er).startsWith('carta:') || !Array.isArray(m.log)) continue;
      if ((m.log as unknown[]).some(x => !Array.isArray(x) || !/^\d{4}-\d\d-\d\d$/.test(x[0]) || typeof x[1] !== 'number')) continue;   // una voce rovinata: la storia della carta non è affidabile
      let st: { d: number; s: number } | null = null, u = ''; const oss: OssT[] = [];
      for (const x of m.log as unknown as [string, number, unknown?, unknown?, string?][]) {
        const [g, v] = x; if (!(v > 0)) continue;
        const t = u ? Math.max(0, gg(u, g)) : 0;
        if (st && t > 0 && x[4] !== 'scelta') oss.push({ id: m.id, g, t, s: st.s, y: v > 1 ? 1 : 0 });
        st = Fsrs.passo(st, v, t); u = g;
      }
      if (st && m.s > 0 && Math.abs(Math.log(st.s / m.s)) <= .05) out.push(...oss);
    }
    return out.sort((a, b) => a.g < b.g ? -1 : a.g > b.g ? 1 : a.id < b.id ? -1 : a.id > b.id ? 1 : 0);
  }
  /** Scarto fra ricordo vero e previsto: in tutto, dove l'app prevede meno di 85% e dove prevede di più. Si ricampionano le CARTE, non i ripassi:
   *  quelli della stessa carta si somigliano. Tre confronti insieme, quindi 98,33% ciascuno. */
  function giudizio(oss: OssT[]): 'storto' | 'bene' | 'incerto' {
    const rnd = caso(7), per = new Map<string, number[]>(), quanti = [oss.length, 0, 0];
    for (const o of oss) {
      const p = Fsrs.recuperabilita(o.t, o.s), a = p >= ALTO ? 1 : 0; let c = per.get(o.id); if (!c) per.set(o.id, c = [0, 0, 0, 0]);
      c[a] += o.y - p; c[2 + a]++; quanti[1 + a]++;
    }
    const cl = [...per.values()], boot: number[][] = [[], [], []];
    for (let b = 0; b < 1000; b++) {
      const s = [0, 0, 0, 0]; for (let k = 0; k < cl.length; k++) { const c = cl[Math.floor(rnd() * cl.length)]; for (let j = 0; j < 4; j++) s[j] += c[j]; }
      [(s[0] + s[1]) / (s[2] + s[3]), s[0] / s[2], s[1] / s[3]].forEach((x, j) => { if (Number.isFinite(x)) boot[j].push(x); });
    }
    const ic = boot.map((v, j) => { v.sort((a, b) => a - b); const q = (a: number) => v[Math.round(a * (v.length - 1))]; return quanti[j] < POCHI ? [-1, 1] : [q(.00833), q(.99167)]; });
    const entro = (i: number[]) => i[0] > -MARGINE && i[1] < MARGINE;
    return ic.some(i => (i[0] > 0 || i[1] < 0) && !entro(i)) ? 'storto' : entro(ic[0]) && entro(ic[2]) ? 'bene' : 'incerto';
  }
  const GRIGLIA = Array.from({ length: 41 }, (_, i) => 2 ** ((i - 20) / 8));
  const perdita = (o: OssT, k: number) => { const p = Math.min(.999, Math.max(.001, Fsrs.recuperabilita(o.t, o.s * k))); return -Math.log(o.y ? p : 1 - p); };
  /** Il k che spiega meglio i ripassi, con un freno verso 1 (nessuna taratura). */
  function stima(l: OssT[]): number {
    let k = 1, b = Infinity;
    for (const x of GRIGLIA) { let v = 5 * Math.log(x) ** 2; for (const o of l) v += perdita(o, x); if (v < b) { b = v; k = x; } }
    return k;
  }
  /** Guadagno per certo? L'ultimo 60% dei ripassi in 6 blocchi, ognuno previsto con un k stimato solo sui giorni prima. */
  function guadagna(oss: OssT[]): boolean {
    const n = oss.length, per = new Map<string, number[]>(), rnd = caso(1), bs: number[] = [];
    for (let b = 0; b < 6; b++) {
      const i0 = Math.floor(n * (.4 + .1 * b)), i1 = Math.floor(n * (.5 + .1 * b)), prima = oss.filter(o => o.g < oss[i0].g);
      if (prima.length < 30) return false;
      const k = stima(prima);
      for (const o of oss.slice(i0, i1)) { let c = per.get(o.id); if (!c) per.set(o.id, c = [0, 0]); c[0] += perdita(o, 1) - perdita(o, k); c[1]++; }
    }
    const c = [...per.values()];
    for (let i = 0; i < 300; i++) { let a = 0, q = 0; for (let j = 0; j < c.length; j++) { const x = c[Math.floor(rnd() * c.length)]; a += x[0]; q += x[1]; } bs.push(a / q); }
    return bs.sort((x, y) => x - y)[15] > 0;
  }
  function valuta(tutte: OssT[]): EsitoT {
    const n = tutte.length, su = Math.floor(n / PASSO) * PASSO; if (n < MINIMO) return { n, su: 0, esito: 'pochi', k: 1 };
    const oss = tutte.slice(0, su), g = giudizio(oss), k = Math.min(MAX_K, Math.max(MIN_K, stima(oss)));
    if (g === 'storto' && (k < .8 || k > 1.25) && guadagna(oss)) return { n, su, esito: 'tara', k: Math.round(k * 100) / 100 };
    return { n, su, esito: g === 'bene' && su >= BASTANO ? 'bene' : 'incerto', k: 1 };
  }

  let ultimo = { firma: '', e: null as EsitoT | null };
  /** null = c'è un conto da fare (0,2 s su 3000 ripassi, di più su un telefono): prima si disegna la pagina. */
  function ora(attesa: boolean): EsitoT | null {
    const o = osservazioni(Stato.tutti<Memoria>('memoria')), su = Math.floor(o.length / PASSO) * PASSO, firma = su + '|' + Carte.hash(o.slice(0, su).map(x => x.id + x.g + x.y).join());
    if (attesa && su >= MINIMO && ultimo.firma !== firma) return null;
    if (!ultimo.e || ultimo.firma !== firma) ultimo = { firma, e: valuta(o) };
    return { ...ultimo.e!, n: o.length };
  }
  const volte = (x: number) => x.toFixed(2).replace('.', ',').replace(/,?0+$/, '');
  const giorni = (k: number) => Math.max(1, Math.round(10 * k));
  function metti(t: Impostazioni['taratura']): void { const i = imp(); i.taratura = t; Stato.salva(i); disegna(); }
  /** La riga in fondo a Studio › Flashcard. */
  function riga(attesa = true): HTMLElement {
    const e = ora(attesa); if (!e) { const p = h('div'); setTimeout(() => { if (p.isConnected) p.replaceWith(riga(false)); }, 300); return p; }
    const t = imp().taratura, attiva = Carte.forza(1) !== 1 ? t! : null, nuova = e.esito === 'tara' && !(t?.no && e.su < t.no * 1.5) && (!attiva || Math.abs(Math.log(e.k / attiva.k!)) > .14);
    const box = (titolo: string, testo: string, ...tasti: HTMLElement[]) => h('section.card.taratura', { 'aria-label': 'Tempi dei ripassi' }, h('h2.card-titolo', null, titolo), h('p.tenue', null, testo), tasti.length ? h('div.bottoni', null, tasti) : null);
    const medi = (primo = false) => h('button.btn' + (primo ? '' : '.neutro'), { onclick: () => { metti({ no: e.su }); avviso('Ripassi con i tempi medi.'); } }, 'Torna ai tempi medi');
    const usa = (testo: string, piena = true) => h('button.btn' + (piena ? '' : '.neutro'), { onclick: () => { metti({ k: e.k, n: e.su, dal: ymd(new Date()) }); avviso('Ora i ripassi seguono i tuoi tempi.'); } }, testo);
    if (nuova) return box(e.k < 1 ? 'Dimentichi un po’ prima del previsto' : 'Ricordi un po’ più a lungo del previsto',
      'Lo indicano ' + e.su + ' tuoi ripassi. Una carta che ' + (attiva ? 'con i tempi medi tornerebbe' : 'ora torna') + ' dopo 10 giorni tornerebbe dopo ' + giorni(e.k) + '. Vale dal prossimo ripasso di ogni carta e puoi tornare indietro quando vuoi.',
      usa(attiva ? 'Aggiorna i miei tempi' : 'Usa i miei tempi'),
      attiva ? medi() : h('button.btn.neutro', { onclick: () => metti({ no: e.su }) }, 'Non ora'));
    if (attiva && e.esito === 'bene') return box('Ora i tuoi ripassi sono nella media', 'Lo indicano ' + e.su + ' tuoi ripassi. La taratura accesa (' + volte(attiva.k!) + ' volte i tempi medi) non serve più.', medi(true));
    if (attiva) return box('Ripassi con i tuoi tempi', 'Gli intervalli sono ' + volte(attiva.k!) + ' volte quelli medi, secondo ' + (attiva.n || e.su) + ' tuoi ripassi.', medi());
    if (e.esito === 'tara') return box('Ripassi con i tempi medi', 'Li hai scelti tu. I tuoi ripassi ne suggeriscono di ' + (e.k < 1 ? 'più brevi.' : 'più lunghi.'), usa('Usa i miei tempi', false));
    return h('p.tenue.piccolo.taratura', null, e.esito === 'pochi' ? 'Tempi dei ripassi: ' + e.n + ' risposte utili su ' + MINIMO + '. Da lì l’app controlla se dimentichi più in fretta o più piano della media.'
      : e.esito === 'bene' ? 'Tempi dei ripassi: su ' + e.su + ' risposte i tempi medi vanno bene per te.'
      : 'Tempi dei ripassi: su ' + e.su + ' risposte non c’è un motivo certo per cambiare i tempi medi.');
  }
  return { osservazioni, valuta, riga, MINIMO };
})();
