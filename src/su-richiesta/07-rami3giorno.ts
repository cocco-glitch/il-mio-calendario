// 07-rami3giorno.ts — N59.4 (26/12/2026, sì dell'utente: «costruisci Studio così, con il cerchio verde acqua»). Chunk rami-giorno.js, chiesto da rami.js con rami-voci.js.
// Un giorno alla volta: la striscia dei giorni con gli anelli, la mappa di quel giorno, gli strumenti di un'attività aperti sul posto. Studio e Home › Oggi usano questa sola vista.
// Qui sta anche la risposta a «che faccio adesso?», una sola per tutte le schermate. Solo lettura: decidono Studio, StudiaOra e StudioNuovo.
const RamiGiorno = (() => {
  const { apri, blocco } = RamiPezzi;
  const { chiave, tutte, nomi, ripasso, minuti, unisci, materia, bVoce, basso, perOra, indietro, pulito, se, dentro, trova, scala, arriva, cfr, data } = RamiVoci;
  type V = { v: VocePiano; g: GiornoPiano; p: PkPiano };
  type Voce = VoceGiorno & { fatto?: boolean };

  const STILI = `
.rm-str { display: flex; overflow-x: auto; scrollbar-width: none; margin: 0 -14px; padding: 0 10px; } .rm-str::-webkit-scrollbar { display: none; } .rm-str .rm-g { flex: 0 0 48px; }
.rm-g { display: flex; flex-direction: column; align-items: center; gap: 2px; min-height: 72px; padding: 6px 0; border-radius: var(--r-m); } .rm-g small { font-size: min(var(--t-1), 15px); color: var(--tenue); } .rm-g[aria-pressed=true] { background: var(--sup2); } .rm-g.oggi small { color: var(--accento-testo); font-weight: 600; }
.rm-an { --an: var(--linea); --acqua: #128a91; } :root[data-tema=scuro] .rm-an { --acqua: #5cc8d2; } .rm-an text { font: 500 15px var(--font-base); fill: var(--testo); } .rm-an:is(.an-vuoto, .an-futuro) text { fill: var(--tenue); }
 .rm-an .p { stroke: color-mix(in srgb, var(--testo) 16%, var(--bg)); stroke-width: 3.2; } .rm-an .c { stroke: var(--an); stroke-width: 3.6; } .rm-an .c:first-child { stroke-width: 2.8; }
.rm-an.an-orario { --an: var(--acqua); } .rm-an.an-rosso { --an: var(--rosso); } .rm-an.an-giallo { --an: #c48a12; } .rm-an:is(.an-verde, .an-chiuso) { --an: var(--ok); } .rm-an.an-chiuso .c { stroke-width: 3.6; } .rm-an .s { fill: var(--ok); stroke: var(--bg); stroke-width: 2; }
 .rm-an .v { stroke: var(--su-ok); stroke-width: 1.8; stroke-linecap: round; stroke-linejoin: round; } .rm-an .es { stroke: var(--tenue); stroke-width: 2.4; }
.rm-mp { display: flex; flex-direction: column; gap: 12px; min-width: 0; } .rm-capo2 { display: flex; justify-content: space-between; gap: 12px; position: relative; } .rm-capo2 .rm-tronco { text-align: left; padding: 4px 0 8px; min-width: 0; }
 .rm-capo2:has(> .rm-pn) { padding-bottom: 8px; } .rm-capo2 h2, .rm-gr h2 { font: 500 min(var(--t-4), 26px) / 1.15 var(--font-tit); } .rm-tronco small { display: block; font-size: var(--t-1); margin-top: 2px; }
.rm-pn { position: relative; flex: none; max-width: 45%; display: flex; align-items: center; gap: 4px; min-height: 56px; padding: 8px 6px 8px 14px; border-radius: var(--r-m); background: color-mix(in srgb, var(--accento) 16%, var(--sup)); text-align: left; color: inherit; }
 .rm-capo2:has(> .rm-pn)::after { content: ""; position: absolute; inset: auto 0 0; border-top: 2px solid var(--filo); } .rm-pn::before { content: ""; position: absolute; left: 50%; top: 100%; height: 8px; border-left: 2px solid var(--filo); } .rm-pn b { display: block; font-weight: 600; } .rm-pn small { display: block; font-size: var(--t-1); }
.rm-rami.rm-gg { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px 36px; } .rm-gg > .rm-b:not(.capo) { min-height: 100px; background: var(--sup); box-shadow: var(--ombra); } .rm-gg > .rm-b.fatto { background: none; }
 .rm-gg > .on.rm-b:not(.capo), .rm-gg:not(:has(> .on)) > .pros.rm-b:not(.capo) { box-shadow: 0 0 0 2px var(--c, var(--accento)); } .rm-gg .rm-apri { padding: 12px; gap: 4px; container-type: inline-size; } @container (max-width: 120px) { .rm-gg .rm-k i { display: none; } } .rm-gg > .ultimo.sx:last-of-type { grid-column: 1; }
.rm-pt { display: block; width: fit-content; max-width: 100%; margin-top: 4px; padding: 1px 8px; border-radius: 8px; background: var(--sup2); font-style: normal; font-weight: 500; font-size: var(--t-1); line-height: 1.35; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; } .rm-pt.b { background: none; box-shadow: inset 0 0 0 1.5px var(--muto); }
.rm-lar { grid-column: 1 / -1; position: relative; } .rm-lar::before { content: ""; position: absolute; left: 50%; top: -12px; bottom: 0; margin-left: -1px; border-left: 2px solid var(--filo); } .rm-lar.fine::before { bottom: auto; height: 12px; } .rm-lar > * { position: relative; z-index: 1; }
.rm-rg { display: flex; align-items: center; gap: 10px; width: 100%; min-height: 48px; padding: 6px 14px; border-radius: var(--r-m); background: var(--bg); box-shadow: var(--ombra); text-align: left; color: inherit; } .rm-rg > span:not(.ico) { flex: 1; min-width: 0; overflow-wrap:anywhere; }
 .rm-rg b { display: block; font-weight: 500; } .rm-rg small { display: block; font-size: var(--t-1); color: var(--tenue); }
.rm-rg:is(.pre, .ora) { min-height: 56px; background: color-mix(in srgb, var(--accento) 16%, var(--bg)); box-shadow: none; } .rm-rg:is(.pre, .ora) small { color: var(--testo); } .rm-rg:is(.pre, .ora, .rp) > .ico:first-child { color: var(--accento-testo); }
 .rm-rg.rp { min-height: 44px; padding-block: 2px; box-shadow: none; background: var(--sup2); } .rm-rg.ind { box-shadow: none; outline: 1.5px dashed var(--muto); outline-offset: -1.5px; }
.rm-pan { display: grid; gap: 8px; padding: 12px; border-radius: 16px; background: color-mix(in srgb, var(--c) 9%, var(--bg)); box-shadow: 0 0 0 2px var(--c); }
 .rm-pan > .btn { display: flex; align-items: center; justify-content: center; gap: 8px; min-height: 48px; }
.rm-pan::before { content: ""; position: absolute; top: -12px; height: 10px; border-left: 2px solid var(--c); left: calc(25% - 9px); } .rm-pan.d::before { left: calc(75% + 9px); } .rm-lato .rm-pan::before { display: none; }
.rm-pet { container-type: inline-size; display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px 24px; position: relative; --f: color-mix(in srgb, var(--c) 60%, var(--bg)); } .rm-pet::before { content: ""; position: absolute; left: 50%; top: -8px; bottom: 27px; margin-left: -1px; border-left: 2px solid var(--f); }
.rm-nd { position: relative; display: flex; align-items: center; gap: 8px; min-height: 54px; padding: 4px 8px 4px 10px; border-radius: var(--r-m); background: var(--sup); box-shadow: var(--ombra); text-align: left; color: inherit; } .rm-nd > .ico { color: var(--accento-testo); }
 .rm-nd > span:not(.ico) { flex: 1; min-width: 0; } .rm-nd b { display: block; font-size: 15px; font-weight: 600; line-height: 1.2; } .rm-nd small { font-size: var(--t-1); line-height: 1.2; color: var(--tenue); overflow-wrap:anywhere; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.rm-nd::after { content: ""; position: absolute; top: 50%; width: 11px; margin-top: -1px; border-top: 2px solid var(--f); } .rm-nd:nth-child(odd)::after { right: -12px; } .rm-nd:nth-child(even)::after { left: -12px; }
 .rm-nd.manca { background: none; box-shadow: none; outline: 1.5px dashed var(--muto); outline-offset: -1.5px; } .rm-nd.manca b { font-weight: 500; } .rm-nd.manca > .ico { color: var(--tenue); }
@container (max-width: 17.5em) { .rm-nd { padding-left: 8px; } .rm-nd > .ico { display: none; } } .rm-cop { display: flex; flex-wrap: wrap; gap: 8px; }
 .rm-cop > .rm-rg { flex: 1 1 40%; width: auto; min-width: max-content; min-height: 52px; padding: 4px 10px; gap: 8px; } .rm-tre { display: flex; flex-wrap: wrap; gap: 8px; }
 .rm-sotto .rm-tre .btn { flex: 1 1 auto; width: auto; min-height: 44px; padding: 8px 10px; font-size: 15px; font-weight: 500; } .rm-pan .tendina-btn { min-height: 44px; background: var(--sup); box-shadow: var(--ombra); font-size: 15px; font-weight: 500; justify-content: center; }
.rm-radici { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 8px; position: relative; margin-top: 14px; } .rm-radici::before { content: ""; position: absolute; left: 12.5%; right: 12.5%; top: -10px; border-top: 2px solid var(--filo); }
 .rm-lar:has(> .rm-radici)::before { height: 16px; bottom: auto; } .rm-radici button { position: relative; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 4px; min-height: 64px; border-radius: 14px; background: var(--sup2); color: inherit; font-size: min(var(--t-1), 16px); font-weight: 500; }
 .rm-radici button::before { content: ""; position: absolute; left: 50%; top: -10px; height: 10px; border-left: 2px solid var(--filo); } .rm-radici .ico { color: var(--accento-testo); }
.rm-gr h2 + small, .rm-ti small { font: 400 var(--t-1) / 1.35 var(--font-base); } .rm-ti { display: block; font: 500 min(var(--t-4), 26px) / 1.15 var(--font-tit); } main[data-scheda^=studio] .rm-rami:not(.rm-gg) > .rm-b:not(.capo, .fatto, .tratteggio) { background: var(--sup); box-shadow: var(--ombra); }
.rm-wk { padding: 12px 4px 6px; border-radius: 16px; background: var(--sup); box-shadow: var(--ombra); } .rm-wk h3 { display: flex; justify-content: space-between; align-items: baseline; gap: 8px; margin: 0; padding: 0 12px; font-size: 16px; font-weight: 600; }
 .rm-wk h3 small { font-weight: 400; color: var(--tenue); font-size: var(--t-1); } .rm-wk > div { display: grid; grid-template-columns: repeat(7, minmax(0, 1fr)); } .rm-wk .rm-an { max-width: 100%; height: auto; }
@media (min-width: 760px) { .rm-str { margin: 0; padding: 0; } .rm-lg { display: grid; grid-template-columns: minmax(0, 1.35fr) minmax(0, 1fr); gap: 32px; align-items: start; } .rm-lato h2 { font: 500 24px/1.15 var(--font-tit); margin: 4px 0; }
 .rm-lato p { margin: 0 0 12px; } .rm-mp:only-child, .rm-gr, .rm-gr + .rm-gg { width: 100%; max-width: 640px; margin-inline: auto; } }`;
  const stili = () => {   // una volta sola, alla prima schermata: gli stili, e dalla barra si riparte da oggi
    if (document.getElementById('rm-stili-g')) return; document.head.append(h('style', { id: 'rm-stili-g' }, STILI));
    addEventListener('click', e => { if ((e.target as Element).closest?.('.tabbar button:not(.rm-wind)')) azzera(); }, true);
    matchMedia(LARGO).addEventListener('change', gira);
    // la scala accanto alla giornata parte all'altezza di ciò che si vede (segui); risalendo oltre il suo inizio viene su anche lei, così la colonna non resta vuota
    addEventListener('scroll', e => { if ((e.target as Element).tagName === 'MAIN') sali(); }, { capture: true, passive: true });
  };

  // ---------- L'anello di un giorno ----------
  type Colore = 'vuoto' | 'futuro' | 'chiuso' | 'orario' | 'rosso' | 'giallo' | 'verde';
  type Anello = { c: Colore; f: number; t: number; /** passato con qualcosa rimasto indietro */ tratto: boolean; /** oggi: quante hanno superato la loro ora di fine */ tardi: number };
  const minOra = (o?: string) => /^\d\d?:\d\d/.test(o || '') ? +o!.split(':')[0] * 60 + +o!.split(':')[1].slice(0, 2) : -1;
  /** La regola dei colori (utente, 26/12), una sola per Studio, Oggi e calendario. `d` e l'ora di `ora` sono del fuso di chi studia.
   *  Passati: sotto un terzo rosso, fino a due terzi giallo, poi verde. Oggi: verde acqua, rosso solo se un'attività ha superato la sua ora di fine; senza orario non scatta mai. Futuri: grigio. */
  function anello(l: { fatto?: boolean; ora?: string; min?: number }[], d: string, ora = new Date()): Anello {
    const q = l.filter(x => x.fatto !== undefined), t = q.length, f = q.filter(x => x.fatto).length, k = ymd(ora), m = ora.getHours() * 60 + ora.getMinutes();
    const tardi = d === k ? q.filter(x => !x.fatto && minOra(x.ora) >= 0 && m > minOra(x.ora) + (x.min || 0)).length : 0;
    return { f, t, tardi, tratto: d < k && f < t, c: !t ? 'vuoto' : d > k ? 'futuro' : f === t ? 'chiuso' : d === k ? tardi ? 'rosso' : 'orario' : f * 3 < t ? 'rosso' : f * 3 <= t * 2 ? 'giallo' : 'verde' };
  }
  const attivita = (n: number) => plurale(n, 'attività', 'attività');
  const quando = (d: string) => { const n = giorniA(d); return n ? n === 1 ? 'Domani' : maiuscola(fmt(daYmd(d), { weekday: 'long', day: 'numeric' })) : 'Oggi'; };
  const esame = (d: string) => esamiNoti().find(e => e.data === d);
  /** Il cerchio di un giorno: [disegno, come si dice a voce]. Il colore non è mai l'unico segno: quanto è pieno, il tratteggio, la spunta, e tutto detto a voce. */
  function cerchio(d: string): [Element, string] {
    const l = giorno(d).l, a = anello(l.map(x => ({ fatto: x.fatto, ora: x.v.ora, min: x.v.min })), d), es = esame(d), C = 100.5, n = +d.slice(8), t = document.createElement('template');
    const giro = (x: string) => '<circle cx="20" cy="20" r="16" ' + x + '/>';
    t.innerHTML = '<svg class="rm-an an-' + a.c + '" width="40" height="40" viewBox="0 0 40 40" fill="none" aria-hidden="true">' + (es ?
      '<rect x="4" y="4" width="32" height="32" rx="10" class="es"/>' : a.c === 'vuoto' ?
        '' : a.c === 'chiuso' ? giro('class="c"') : a.tratto ? giro('class="c" stroke-dasharray="5 4"') : giro('class="p"') + (a.c !== 'futuro' && a.f ? giro('class="c" stroke-linecap="round" stroke-dasharray="' + (C * a.f / a.t).toFixed(1) + ' ' + C + '" transform="rotate(-90 20 20)"') : a.c === 'rosso' ? giro('class="c" stroke-dasharray="5 4"') : ''))
      + '<text x="20" y="25.4" text-anchor="middle">' + n + '</text>' + (a.c === 'chiuso' ? '<circle cx="32" cy="8" r="7" class="s"/><path d="M29 8.2l2.1 2.1 4-4.2" class="v"/>' : '') + '</svg>';
    return [t.content.firstElementChild!, unisci((d === ymd(oggi()) ? 'Oggi, ' : '') + fmt(daYmd(d), { weekday: 'long', day: 'numeric', month: 'long' }), es && 'esame', !a.t ? !es && 'niente nel piano' : d > ymd(oggi()) ? attivita(a.t) : a.f + (a.f === 1 ? ' fatta su ' : ' fatte su ') + a.t,
      a.tratto && plurale(a.t - a.f, 'non fatta', 'non fatte'), a.tardi && a.tardi + ' in ritardo', a.c === 'orario' && 'in orario', a.c === 'chiuso' && 'tutto fatto')];
  }
  function tasto(d: string, scelto: boolean, f: () => void, corto = true): HTMLElement {
    const [segno, voce] = cerchio(d), oggiE = d === ymd(oggi());
    return h('button.rm-g' + (oggiE ? '.oggi' : ''), { type: 'button', 'data-g': d, 'aria-pressed': String(scelto), 'aria-label': voce, onclick: f }, h('small', null, oggiE ? 'oggi' : corto && esame(d) ? 'esame' : fmt(daYmd(d), { weekday: 'short' }).replace('.', '')), segno);
  }

  // ---------- Le attività di un giorno ----------
  let memo = { k: '', m: new Map<string, Voce[]>(), altre: new Map<string, Voce[]>() };
  /** Tutte le attività di studio, per giorno: una passata sola sui piani, rifatta quando cambiano i dati o il giorno. */
  function perGiorno(): Map<string, Voce[]> {
    const k = Stato.ver + ymd(oggi()); if (memo.k === k) return memo.m;
    const m = new Map<string, Voce[]>(), altre = new Map<string, Voce[]>();   // altre: riposi, giorni di riserva, voci di servizio. Non si contano mai; stanno in «Altro del piano»
    for (const { v, g, p } of tutte()) { const d = Studio.dataVoce(v, g, p.id), q = !eStudio(v) || DIP.test(v.k) ? altre : m, l = q.get(d) || [];
      // una simulazione passata e mai fatta conta come da fare; le speciali che non si avviano si vedono e non si contano, come in Oggi
      l.push({ v: Studio.conOra(v, p.id), g, p, spostata: g.data !== d, fatto: v.speciale ? Studio.svolta(v, p) ? true : voceAvviabile(v) && !eRevisione(v) ? false : undefined : Studio.stepFatto(v.k, p) }); q.set(d, l); }
    m.set(ymd(oggi()), studioDiOggi()); memo = { k, m, altre }; return m;
  }
  /** `conta` = le attività che si contano, le stesse di «Oggi»: è il numero dell'anello, del blocco «Studio» nel Calendario e della giornata a mappa. */
  function giorno(d: string): { d: string; l: Voce[]; fare: Voce[]; conta: Voce[]; altre: Voce[] } { const l = perOra(perGiorno().get(d) || []); return { d, l, fare: l.filter(x => x.fatto === false), conta: l.filter(x => x.fatto !== undefined), altre: perOra(memo.altre.get(d) || []) }; }
  /** Dal primo giorno con qualcosa all'ultimo, esami compresi. */
  function estremi(): [string, string] | null { const k = [...perGiorno()].filter(x => x[1].length).map(x => x[0]); if (!k.length) return null; k.push(ymd(oggi()), ...esamiNoti().map(e => e.data).filter(d => giorniA(d) >= 0 && giorniA(d) < 200)); k.sort(); return [k[0], k[k.length - 1]]; }
  const fila = (da: string, a: string) => { const l: string[] = []; for (let g = daYmd(da); ymd(g) <= a && l.length < 400; g = piuGiorni(g, 1)) l.push(ymd(g)); return l; };
  const tempo = (l: V[]) => { const m = l.reduce((t, x) => t + (x.v.min || 0), 0); return m < 60 ? minuti(m) : durata(m).trim(); };

  // ---------- Gli argomenti dei piani ----------
  /** Il piano di chi studia è l'insieme di quelli in corso: un esame può averne uno per materia. Finiti tutti, restano quelli finiti. */
  const piani = () => { const l = Studio.pianiAttivi(), vivi = l.filter(p => !Studio.esamePassato(p)); return vivi.length ? vivi : l; };
  type Arg = { t: string; m: string; col: string; l: V[]; fatto: boolean };
  let memoA = { v: -1, l: [] as Arg[] };
  /** Gli argomenti dei piani in corso: le voci della stessa unità insieme, senza i ripassi, che non finiscono mai. Fatto = fatte tutte le sue attività. */
  function argomenti(): Arg[] {
    if (memoA.v === Stato.ver) return memoA.l;
    const m = new Map<string, Arg>();
    for (const p of piani()) {
      const tit = new Map(((p as PkPianoAI).unita || []).map(u => [u.uid, u.titolo]));
      for (const g of p.giorni) for (const v of g.voci) {
        if (v.speciale || v.isRipassoFSRS || DIP.test(v.k)) continue;
        const x = { v, g, p }, k = p.id + '|' + (v.uid || v.k), a = m.get(k) || { t: tit.get(v.uid || '') || nomi(x)[0].replace(/ \(\d+\/\d+\)$/, ''), m: materiaUnica(materiaDi(v.k)), col: coloreChiave(v.k), l: [], fatto: true };
        a.l.push(x); a.fatto &&= Studio.stepFatto(v.k, p); m.set(k, a);
      }
    }
    memoA = { v: Stato.ver, l: [...m.values()] }; return memoA.l;
  }
  /** Le attività fatte e quelle in tutto, di alcuni piani o di tutti: lo stesso conto dei cerchi. */
  const avanti = (l?: PkPiano[]): [number, number] => { const v = [...perGiorno().values()].flat().filter(x => x.fatto !== undefined && (!l || l.some(p => p.id === x.p.id))); return [v.filter(x => x.fatto).length, v.length]; };
  const conto = (l: { fatto: boolean }[]): [number, number] => [l.filter(a => a.fatto).length, l.length];
  const su = ([f, t]: [number, number]) => f + ' su ' + t, arg = ([f, t]: [number, number]) => plurale(f, 'argomento', 'argomenti') + ' su ' + t;

  // ---------- Adesso ----------
  /** Perché il motore la propone, in breve: la prima parte del motivo; il resto («ricordo più basso: alto») serve a lui. */
  const perche = (u: VoceSessione) => { const l = ripasso(u.titolo)[1], m = (u.motivo || '').split(' · ')[0]; return maiuscola(unisci(l === 'Flashcard' || !m ? l : '', m) || pulito(u.sotto)); };
  type A = { min: number; titolo: string; sotto: string; voci: VoceSessione[]; prova?: VoceOggi; x?: Voce; /** la dà l'ordine del piano, non il motore */ piano?: boolean; poi: string };
  let fatto: { k: string; a: A } | null = null, scelti = 0;
  const lavoro = (l: VoceSessione[]) => l.filter(v => v.tipo !== 'pausa' && v.tipo !== 'richiamo');
  const daFare = () => giorno(ymd(oggi())).fare, stessa = (a?: V, b?: V) => !!a && !!b && chiave(a) === chiave(b);
  /** L'ordine del piano (utente, 26/12: «l'ordine stabilito dal piano»): la prima attività di oggi non fatta, come sta nella mappa, anche se la sua ora è passata; finito oggi, la più vecchia rimasta indietro.
   *  Se dello stesso argomento manca un livello più basso, di oggi o rimasto indietro, viene prima quello: lo sa SessioneStudioUI.daPiano. Senza un piano in corso, o senza più niente da fare, niente: decide il motore. */
  function delPiano(): Voce | undefined {
    if (!Studio.pianiAttivi().some(p => !Studio.esamePassato(p))) return undefined;
    const con = (x: V): Voce => ({ ...x, v: Studio.conOra(x.v, x.p.id), spostata: data(x) !== x.g.data, fatto: false }), ord = (x: V) => data(x) + (x.v.ora || '99');
    const da = daFare()[0] || indietro().map(con).sort((a, b) => cfr(ord(a), ord(b)))[0], x = da && typeof SessioneStudioUI !== 'undefined' ? SessioneStudioUI.daPiano(da).x : undefined;
    return x && !stessa(x, da) ? con(x) : da;
  }
  /** Una risposta sola a «che faccio adesso?», per Home, Oggi e Studio: l'ordine del piano, poi il motore, che per primo mette una simulazione del piano o la prima voce della sua sessione. */
  function calcola(): A {
    const q = delPiano(); if (q) { const s = q.v.speciale; return { min: !s && scelti || q.v.min || (s ? Simulazioni.minutiPredefiniti() : Timer.durate().studio), titolo: nomi(q)[0], sotto: s ? 'Dal tuo piano' : unisci(materia(q), basso(nomi(q)[1])), voci: [], x: q, piano: true, poi: daFare().filter(y => !stessa(y, q)).map(y => nomi(y)[0])[0] || '' }; }
    const a = StudiaOraUI.adesso(), min = a.minuti && !a.prova ? scelti || a.minuti : a.minuti, voci = a.minuti && !a.prova ? lavoro(StudiaOra.componi(min)) : [], u = voci[0], l = daFare();
    const x = a.prova || (u ? l.find(y => y.v.k === u.k) : l[0]), dopo = voci[1], poi = dopo ? ripasso(dopo.titolo)[0] : l.filter(y => !stessa(y, x)).map(y => nomi(y)[0])[0] || '';
    return a.prova ? { min, titolo: etichettaProva(a.prova), sotto: 'Dal tuo piano', voci, prova: a.prova, x, poi }
      : u ? { min, titolo: ripasso(u.titolo)[0], sotto: unisci(perche(u), voci.length > 1 && 'poi ' + (voci.length === 2 ? 'un’altra attività' : 'altre ' + (voci.length - 1) + ' attività')), voci, x, poi }
      : x ? { min: x.v.min || 0, titolo: nomi(x)[0], sotto: unisci(materia(x), nomi(x)[1]), voci, x, poi }
      : { min: 0, titolo: 'Niente in scadenza', sotto: 'Studia quello che vuoi, o riposa', voci, poi };
  }
  let senzaLivelli = false;   // il pezzo che sa quale livello viene prima non è arrivato: resta l'ordine della mappa
  function adesso(): A | null {
    if (typeof StudiaOraUI === 'undefined') { caricaMotoreStudio().then(() => setTimeout(disegnaDaDati, 0), (e: Error) => avviso('«Adesso» non si carica: ' + e.message)); return null; }
    if (typeof SessioneStudioUI === 'undefined' && !senzaLivelli) { caricaControlliSessione().then(disegnaDaDati, (e: Error) => { senzaLivelli = true; Registro.errore('vista', e); disegnaDaDati(); }); return null; }
    const k = Stato.ver + '|' + ymd(oggi()) + '|' + scelti; if (fatto?.k !== k) fatto = { k, a: calcola() }; return fatto.a;
  }
  let sveglia = 0, partita = '', fino = 0;   // fino = fino a quando un altro tocco su «Inizia» non vale: un secondo, o finché il primo non ha aperto
  /** «Adesso» se siamo nella sua fascia o è passata, «Prossima, 15:00» se deve ancora venire; poi, se non è di oggi, da quando. Al prossimo orario la schermata si aggiorna da sé. */
  function momento(x: Voce): [string, string] {
    const d = data(x), k = ymd(oggi()), o = x.v.ora || '', m = minOra(o), t = new Date(), ora = t.getHours() * 60 + t.getMinutes();
    const cambi = daFare().flatMap(y => { const i = minOra(y.v.ora); return i < 0 ? [] : [i, i + (y.v.min || 0) + 1]; }).filter(i => i > ora); clearTimeout(sveglia);
    if (cambi.length) sveglia = window.setTimeout(() => { if (document.querySelector('.pagina.rm')) disegnaDaDati(); }, (Math.min(...cambi) - ora) * 60000 - t.getSeconds() * 1000 + 500);
    return d !== k ? ['Adesso', 'rimasta indietro, era ' + dataRelativa(daYmd(d)).toLowerCase()] : [m < 0 ? 'Adesso' : m > ora ? 'Prossima, ' + o : 'Adesso, ' + (ora > m + (x.v.min || 0) ? 'era alle ' : '') + o, ''];
  }
  const cerca = (q: string) => document.querySelector<HTMLElement>(q);
  /** L'argomento in Studio, nel suo giorno: la sua scala, o in orizzontale la giornata con la scala accanto. Il pezzo di Studio può dover arrivare: si aspetta al più 15 secondi. */
  function inStudio(x: V): void {
    if (UI.scheda !== 'studio') vaiStudio('piano'); azzera(data(x)); if (!largo()) { RamiPezzi.vaiA([chiave(x)]); return; } S.on = chiave(x); RamiPezzi.vaiA([]);
    const vedi = (n: number): void => { const e = cerca('.rm-gg [data-v="' + CSS.escape(chiave(x)) + '"]'); if (e) { e.focus({ preventScroll: true }); e.scrollIntoView(); } else if (n) setTimeout(vedi, 200, n - 1); }; vedi(75);
  }
  /** Fa partire quell'attività: apre il suo primo passo, e il timer con la durata scritta parte solo quando qualcosa si è aperto davvero. Se c'è solo da creare o da segnare
   *  la mostra in Studio, senza timer (D, 26/12: restava la Home col timer acceso). */
  function parti(a: A, sa = typeof StudioNuovo !== 'undefined' && typeof RamiArgomento !== 'undefined'): void {
    const x = a.x!, id = chiave(x); if (x.v.speciale) { apriVoceGiorno(x); return; }
    // senza il pezzo che conosce i materiali il primo passo sarebbe un altro: il primo tocco dava la prova a freddo, il secondo il quiz
    if (!sa) { fino = Infinity; void arriva().then(() => { fino = 0; parti(a, true); }); return; }
    const z = dentro(id), v = x.v as VocePianoAI, [t, f] = z && typeof RamiArgomento !== 'undefined' && se(() => RamiArgomento.passo(z), null) || [z?.verbo || '', z?.f];
    if (!f || /^(Crea|Nuovo|Vedi|Segna)/.test(t)) { inStudio(x); return; }   // N92.d (1/1): l'ordine è quello della scala, uno solo
    fino = Infinity; f();
    // la prova a freddo prima chiede: finché chiede si aspetta, dopo un «Annulla» solo 2 secondi
    const guarda = (n: number): void => { if (!cerca('.visore, .foglio-sfondo')) { const d = cerca('.dialogo-sfondo'); if (d || n) setTimeout(guarda, 200, d ? 10 : n - 1); else fino = 0; return; }
      fino = 0; if (partita === id && Timer.attivo()) return; partita = id; scelti = 0;
      Timer.avvia({ m: x.p.vincoliAI ? x.p.vincoliAI.materiaCodice : materiaDi(v.k), k: v.k, titolo: a.titolo, durata: a.min, richiamo: richiamoLezione(v) ? RICHIAMO_LEZIONE.min : undefined }); }; guarda(75);
  }
  /** «Inizia»: dal piano parte l'attività scritta; se decide il motore, la sua sessione come sempre, o la durata scelta a mano. */
  const inizia = (a: A) => () => { if (Date.now() < fino) return; fino = Date.now() + 1000; if (a.piano) parti(a); else if (scelti && a.voci.length) { scelti = 0; conMotoreStudio(() => { StudiaOra.avvia(a.min); setTimeout(() => StudiaOraUI.sessione(), 50); }); } else if (a.x && !a.prova && !a.voci.length) bVoce(a.x).f();
    else conMotoreStudio(() => StudiaOraUI.studia()); };
  /** «Studia ora» detto a Wind: lo stesso «Inizia» di Home e Studio. */
  const studia = (n = 75): void => { const a = adesso(); if (a) inizia(a)(); else if (n) setTimeout(studia, 200, n - 1); };
  /** Sotto «Adesso», ciò che c'è da ripassare: chi ha molte lezioni indietro lo vede lo stesso. Numero e parole sono quelli di Ripassa («in scadenza» no: dentro ci sono anche le carte nuove). */
  const scadenza = (): HTMLElement | null => { stili(); const n = CodaRipasso.conta(); return n ? riga('.rp', icona('ripeti', 20), plurale(n, 'cosa', 'cose') + ' da ripassare', '', apri('ripassi')) : null; };
  /** L'attività da mettere in evidenza nel giorno: la stessa di «Adesso», o quella della sessione aperta. */
  function inEvidenza(): { x?: Voce; t?: string; s?: string; f?: () => void } {
    const s = sessioneAperta(), u = s && s.voci[voceDaRiprendere(s)]; if (u) return { x: daFare().find(y => y.v.k === u.k), t: ripasso(u.titolo)[0], s: s.pausaDal !== undefined ? 'Sessione in pausa' : 'Sessione in corso', f: apriSessione };
    const a = adesso(); return a?.x || a?.voci.length ? { x: a!.x, t: a!.titolo, s: a!.x && momento(a!.x)[1] || a!.sotto, f: inizia(a!) } : {};
  }

  /** Eventi e promemoria di un giorno, uguali in Home, Studio e Calendario; oggi anche gli scaduti (il Calendario li tiene in «Da fare»): [ordine, blocco]. */
  function impegni(d = ymd(oggi()), scaduti = true): [string, Blocco59][] {
    const g = daYmd(d);
    return [...(scaduti && d === ymd(oggi()) ? Stato.tutti<Task>('task').filter(t => !t.fatto && t.scadenza && taskScaduto(t) && t.scadenza.slice(0, 10) !== d).sort(ordinaTask) : []).map(t => ['0', { id: t.id, t: t.titolo, k: 'scaduto', s: 'Promemoria', ic: 'sveglia', f: () => apriTask(t), spunta: { fatto: false, f: () => spuntaTask(t) }, menu: () => MenuLungo.task(t) }] as [string, Blocco59]),
      ...occorrenzeDelGiorno(g).map(o => { const tutto = o.ev.tuttoIlGiorno || !stessoGiorno(o.inizio, g); return [tutto ? '1' : hm(o.inizio), { id: o.ev.id, t: o.ev.titolo, k: tutto ? orarioOcc(o, g).toLowerCase() : hm(o.inizio), s: o.ev.luogo || 'Evento', ic: 'cal', f: () => apriEvento(o.ev, o), menu: () => MenuLungo.evento(o.ev, o) }] as [string, Blocco59]; }),
      ...taskDelGiorno(g).map(t => { const ora = t.scadenza!.length > 10 ? hm(daDt(t.scadenza!)) : ''; return [ora || '98', { id: t.id, t: t.titolo, k: ora, s: 'Promemoria', ic: 'sveglia', f: () => apriTask(t), spunta: { fatto: false, f: () => spuntaTask(t) }, menu: () => MenuLungo.task(t) }] as [string, Blocco59]; })];
  }

  // ---------- La vista del giorno ----------
  /** `d` '' = oggi; `on` = l'attività toccata, che in orizzontale ha la scala accanto; `y` = da che altezza parte la scala; `fatte` e `gr` = gli elenchi raccolti che sono stati aperti. */
  let S = { d: '', on: '', y: 0, fatte: false, altre: false, gr: '' }, posto = -1;
  // due colonne solo su uno schermo largo e girato (utente, 31/12): in verticale e sul telefono, anche girato, la scala è una schermata intera
  const LARGO = '(min-width: 760px) and (min-height: 500px) and (orientation: landscape)', TANTE = 8, sel = () => S.d || ymd(oggi()), largo = () => matchMedia(LARGO).matches;
  const azzera = (d = '') => { S = { d: d === ymd(oggi()) ? '' : d, on: '', y: 0, fatte: false, altre: false, gr: '' }; posto = -1; };
  /** Quanto la giornata è scorsa sopra il bordo, nelle misure della pagina (col testo grande la pagina è ingrandita). */
  const sopra = (l: HTMLElement) => { const y = (cerca('main')!.getBoundingClientRect().top - l.parentElement!.getBoundingClientRect().top) / zoomDi(l); return y > 0 ? Math.round(y) + 12 : 0; };
  /** La scala parte da ciò che si vede: con 33 attività non si deve risalire (B, 31/12). Poi scorre con la pagina. */
  /** Anche dopo ogni disegno: lo scorrimento dello stesso fotogramma parte dalla pagina di prima e non arriva più. */
  const sali = () => { const l = S.y && cerca('.rm-lg > .rm-lato'); if (l) { const y = sopra(l); if (y < S.y) l.style.marginTop = (S.y = y) + 'px'; } };
  const segui = () => { const l = cerca('.rm-lg > .rm-lato'); if (l) l.style.marginTop = (S.y = sopra(l)) + 'px'; };
  /** Girato lo schermo si resta sullo stesso argomento, al punto dove si era. */
  function gira(): void {
    const passi = () => [...document.querySelectorAll<HTMLElement>('.rm-sc .rm-li')], alto = () => cerca('main')!.getBoundingClientRect().top, l = passi(), i = l.findIndex(e => e.getBoundingClientRect().bottom > alto()), y = i < 0 ? 0 : l[i].getBoundingClientRect().top - alto();
    const via = RamiPezzi.via(), id = via[via.length - 1] || '', prima = via[via.length - 2]; let mio = !!cerca('.rm-lg .rm-sc') && !!S.on;
    if (!mio && !id.startsWith('v|') && !cerca('.rm-gg')) return;
    if (largo() && id.startsWith('v|') && (prima ? /^(oggi|giornata)$/.test(prima) : UI.scheda === 'studio') && giorno(sel()).l.some(x => chiave(x) === id)) { S.on = id; S.y = 0; RamiPezzi.taglia(-1); mio = true; }
    else if (!largo() && mio) RamiPezzi.metti(UI.scheda, [...via, S.on]); else mio = id.startsWith('v|');
    disegna(); if (!mio) return; if (largo()) { cerca('.rm-gg [data-v="' + CSS.escape(S.on) + '"]')?.scrollIntoView({ block: 'nearest' }); segui(); }
    const e = passi()[i]; if (e && i + +(y < 0) > 0) cerca('main')!.scrollTop += e.getBoundingClientRect().top - alto() - y;
  }
  const vaiGiorno = (d: string) => () => { azzera(d); disegna(); const m = document.querySelector('main'); if (m) m.scrollTop = 0; document.querySelector<HTMLElement>('.rm-str [data-g="' + d + '"]')?.focus({ preventScroll: true }); };
  /** Cambia qualcosa nella mappa tenendo fermo sotto il dito il punto toccato. */
  function sul(id: string, f: () => void): () => void {
    return () => {
      const q = () => document.querySelector<HTMLElement>('.rm-gg [data-v="' + CSS.escape(id) + '"]'), y = q()?.getBoundingClientRect().top; f(); disegna();
      const n = q(), m = document.querySelector('main'); if (!n || !m || y === undefined) return;
      m.scrollTop += n.getBoundingClientRect().top - y; n.focus({ preventScroll: true });
    };
  }
  const tocca = (id: string) => () => { if (largo()) { sul(id, () => { S.on = id; })(); segui(); } else apri(id)(); };

  /** I piani in corso, per dire di quale è un'attività: serve solo se sono più d'uno, e se il nome dice qualcosa in più della materia. */
  const nomePiano = (p: PkPiano) => pulito(p.titolo).replace(/ entro .*$/, '');
  /** «Esame del 30 novembre» → «Esame»: le prime parole che stanno in un'etichetta, senza finire con «di» o un numero. */
  const corto = (n: string) => { if (n.length <= 14) return n; const w = n.split(' '); while (w.length > 1 && (w.join(' ').length > 14 || w[w.length - 1].length < 4)) w.pop(); return w.join(' '); };
  function etichetta(x: V): HTMLElement | null {
    const l = piani(), i = l.findIndex(p => p.id === x.p.id), t = i < 0 ? '' : nomePiano(l[i]), n = l.some((p, j) => j !== i && corto(nomePiano(p)) === corto(t)) ? t : corto(t); return l.length > 1 && n && n.replace(/^Piano (di )?/i, '') !== materia(x) ? h('em.rm-pt' + (i % 2 ? '.b' : ''), null, n) : null;
  }
  /** N78: argomenti con meno domande del necessario. Il conto sta in «Prepara la giornata»: si chiede dopo il disegno, e se cambia si ridisegna. */
  const corti = new Map<string, [number, Set<string>]>();
  function pochi(id: string): Set<string> {
    const c = corti.get(id), s = c ? c[1] : new Set<string>(), v = Stato.ver; if (c && c[0] === v) return s; corti.set(id, [v, s]);
    caricaChunk('giornata.js', () => typeof PreparaGiornata !== 'undefined').then(() => PreparaGiornata.corti(id)).then(n => { corti.set(id, [v, n]); if ([...n].join() !== [...s].join()) disegnaDaDati(); }).catch(() => undefined);
    return s;
  }
  /** Le unità di quel giorno a cui mancano quiz o flashcard, o che hanno meno domande del necessario. Lo sa Materiali, nel pezzo di StudioNuovo: finché non arriva la riga non c'è. */
  function daPreparare(l: Voce[]): Map<string, string[]> {
    const m = new Map<string, string[]>(); if (typeof Materiali === 'undefined') return m;
    for (const { v, p, fatto } of l) { if (fatto || !v.uid || v.speciale || !PianiAI.eAI(p)) continue; const t = new Set(Materiali.dellUnita(Materiali.di(p.id, v.uid)).map(x => x.t)), u = m.get(p.id) || [];
      if (!(t.has('quiz') && t.has('carte') && !pochi(p.id).has(v.uid)) && !u.includes(v.uid)) m.set(p.id, [...u, v.uid]); }
    return m;
  }
  async function prepara(m: Map<string, string[]>): Promise<void> {
    const k = [...m.keys()], id = k.length === 1 ? k[0] : await chiedi('Quale piano prepari?', k.map(x => ({ testo: nomePiano(Studio.pkPiani().find(p => p.id === x)!), valore: x, sotto: plurale(m.get(x)!.length, 'argomento', 'argomenti') }))); if (id) conGiornata(id, m.get(id));
  }
  const riga = (cl: string, ic: Figlio, t: string, s: string, f: () => void, freccia = 'dx', a: Record<string, string> = {}) => h('button.rm-rg' + cl, { type: 'button', onclick: f, ...a }, ic, h('span', null, h('b', null, t), s ? h('small', null, s) : null), icona(freccia, 18));

  /** «Prepara la giornata» e ciò che c'è da ripassare: insieme stanno su una riga, metà per uno (B, 26/12: lo spazio va alle attività); una sola la prende tutta. Se il testo non ci sta vanno a capo da sé. */
  function coppia(nm: number, f: () => void, eOggi: boolean): HTMLElement | null {
    const arg = plurale(nm, 'argomento', 'argomenti'), r = eOggi ? scadenza() : null, tutto = 'Quiz e flashcard per ' + arg; if (!nm) return r;
    if (!r) return riga('.pre', icona('carte', 20), 'Prepara la giornata', tutto, f);
    const n = CodaRipasso.conta(), meta = (e: HTMLElement, voce: string) => { e.setAttribute('aria-label', voce); e.lastElementChild!.remove(); return e; };
    return h('div.rm-cop', null, meta(riga('.pre', icona('carte', 20), 'Prepara', arg, f), 'Prepara la giornata: ' + tutto.toLowerCase()), meta(riga('.rp', icona('ripeti', 20), n + ' da ripassare', '', apri('ripassi')), plurale(n, 'cosa', 'cose') + ' da ripassare'));
  }
  /** «Il piano», o un suo livello: sta in Studio, e dalla Home ci si va. */
  /** Da Oggi si entra in Studio con vaiStudio(), che chiude lo step di un corso rimasto aperto: se no copriva il piano. */
  const nelPiano = (l?: string) => () => { if (UI.scheda !== 'studio') vaiStudio('piano'); RamiPezzi.vaiA(l ? ['piano', l] : ['piano']); };
  /** Ciò che una schermata aggiunge al giorno: la Home gli impegni e il saluto del mattino, Studio le sue quattro strade. */
  type Extra = { titolo: string; /** in cima; `lato` = la scala è accanto */ avviso?: (lato: boolean) => Figlio; impegni?: (d: string) => [string, Blocco59][]; prima?: (HTMLElement | null)[]; dopo?: (HTMLElement | null)[]; /** in fondo, qualunque giorno sia */ sempre?: HTMLElement[]; piedi?: Figlio };
  function livello(e: Extra): Livello59 {
    stili();
    const d = sel(), g = giorno(d), eOggi = d === ymd(oggi()), a = anello(g.l.map(x => ({ fatto: x.fatto, ora: x.v.ora, min: x.v.min })), d), ex = estremi(), es = esame(d), lar = largo(), ev = eOggi ? inEvidenza() : {}, imp0 = e.impegni?.(d) || [];
    if (typeof Materiali === 'undefined' && g.l.some(x => x.v.uid)) void caricaChunk('studio-nuovo.js', () => typeof StudioNuovo !== 'undefined').then(disegnaDaDati, (y: Error) => Registro.errore('vista', y));
    const idx = (x: V) => chiave(x), pros = ev.x ? idx(ev.x) : '';
    // i nodi, nell'ordine del piano; con tante attività le fatte stanno in una riga e i ripassi di fila in un nodo solo
    type Nodo = { id: string; b: Blocco59; x?: Voce };
    const tante = g.l.length + imp0.length > TANTE, fatte = tante ? g.l.filter(x => x.fatto) : [], nodi: Nodo[] = []; let gr: { id: string; l: Voce[] } | null = null;
    const tutto = [...g.l.map(x => ({ ora: x.v.ora || '96', x, b: undefined as Blocco59 | undefined })), ...imp0.map(([ora, b]) => ({ ora, x: undefined as Voce | undefined, b }))].sort((p, q) => cfr(p.ora, q.ora));
    for (const { x, b } of tutto) {
      if (!x) { gr = null; nodi.push({ id: '', b: b! }); continue; }
      const id = idx(x); if (tante && x.fatto && !S.fatte) continue;
      if (tante && x.v.isRipassoFSRS && !x.fatto && id !== pros) {
        if (gr) { gr.l.push(x); if (S.gr !== gr.id) continue; } else { gr = { id, l: [x] }; if (S.gr !== id) { nodi.push({ id: 'gr ' + id, b: null as unknown as Blocco59, x }); (nodi[nodi.length - 1] as Nodo & { l?: Voce[] }).l = gr.l; continue; } }
      } else gr = null;
      nodi.push({ id, x, b: bVoce(x, x.v.speciale ? {} : { f: tocca(id) }) });
    }
    for (const n of nodi) if (!n.b) { const l = (n as Nodo & { l: Voce[] }).l, id = n.id.slice(3);
      n.b = l.length === 1 ? bVoce(l[0], { f: tocca(id) }) : { t: l.length + ' ripassi', k: l[0].v.ora || '', s: tempo(l) + ' in tutto', pezzi: l.map(() => false), f: sul(id, () => { S.gr = id; }) }; n.id = id; if (l.length > 1) n.x = undefined; }
    const primo = nodi.find(n => n.x && !n.x.v.speciale && n.x.fatto === false) || nodi.find(n => n.x && !n.x.v.speciale), on = !lar ? '' : g.l.some(x => idx(x) === S.on) ? S.on : (nodi.find(n => n.id === pros && n.x && !n.x.v.speciale) || primo)?.id || '';
    const righe = Math.ceil(nodi.length / 2), griglia: (HTMLElement | null)[] = [];
    nodi.forEach((n, i) => {
      const ul = Math.floor(i / 2) === righe - 1, adesso = n.id === pros && !!n.x;
      const el = blocco({ ...n.b, k: adesso ? unisci(n.b.k, sessioneAperta() ? 'in corso' : !/^P/.test(momento(n.x!)[0]) && 'ora') : n.b.k }, (i % 2 ? '.dx' : '.sx') + (ul ? '.ultimo' : '') + (n.id && n.id === on ? '.on' : '') + (adesso ? '.pros' : '')), b = el.querySelector<HTMLElement>('.rm-apri')!;
      if (n.id) b.dataset.v = n.id; if (adesso) b.setAttribute('aria-current', 'step'); if (lar && n.x && !n.x.v.speciale) b.setAttribute('aria-expanded', String(n.id === on)); const q = n.x && etichetta(n.x); if (q) b.querySelector('.rm-tx')!.append(q); griglia.push(el);
    });
    const manca = d >= ymd(oggi()) ? se(() => daPreparare(g.l), new Map<string, string[]>()) : new Map<string, string[]>(), nm = [...manca.values()].reduce((t, x) => t + x.length, 0), rit = eOggi ? indietro().length : 0, inRiga = (x: HTMLElement | null) => x ? h('div.rm-lar', null, x) : null;
    const poi = g.l.length ? null : (() => { const k = [...perGiorno()].filter(x => x[0] > d && giorno(x[0]).conta.length).map(x => x[0]).sort()[0]; return k ? giorno(k) : null; })();
    const vuoto = es ? blocco({ capo: true, k: d === ymd(oggi()) ? 'È oggi' : 'Il giorno dell’esame', t: es.nome, f: () => apriPreparazione(Studio.pianiAttivi()[0]), sotto: h('button.btn', { type: 'button', onclick: () => apriPreparazione(Studio.pianiAttivi()[0]) }, 'Guarda la preparazione') })
      : g.l.length || imp0.length || g.altre.length ? null : blocco({ capo: true, stile: 'tratteggio', t: 'Niente nel piano', s: poi ? 'Si riprende ' + quando(poi.d).toLowerCase() + ' con ' + attivita(poi.conta.length) : 'Non c’è altro in programma', f: poi ? vaiGiorno(poi.d) : scegliPiano,
        sotto: h('button.btn.neutro', { type: 'button', onclick: poi ? vaiGiorno(poi.d) : scegliPiano }, poi ? 'Vedi ' + quando(poi.d).toLowerCase() : 'Crea un piano') });
    const vivi = piani(), cp = vivi.length === 1 ? avanti() : null, stato = g.l.length ? unisci(d > ymd(oggi()) || !a.t ? attivita(a.t || g.l.length) : a.f + (a.f === 1 ? ' fatta su ' : ' fatte su ') + a.t, a.tardi && a.tardi + ' in ritardo', tempo(g.l)) : es ? 'Il giorno dell’esame' : imp0.length ? plurale(imp0.length, 'impegno', 'impegni') : 'Giorno libero';
    const mappa = h('div.rm-mp', null, h('div.rm-capo2', null, h('div.rm-tronco', null, h('h2', null, maiuscola(fmt(daYmd(d), { weekday: 'long', day: 'numeric' }))), h('small', null, stato)),
        vivi.length ? lungo(h('button.rm-pn', { type: 'button', onclick: nelPiano() }, h('span', null, h('b', null, cp ? 'Il piano' : 'I piani'), h('small', null, cp ? cp[0] + ' su ' + cp[1] : vivi.length + ' attivi')), icona('dx', 18)),
          () => [{ t: 'Tutto il piano', ic: 'cal', f: nelPiano('tutto') }, { t: 'Progressi', ic: 'grafico', f: nelPiano('comevai') }, { t: 'Gestisci', ic: 'matita', f: nelPiano('gestisci') }], cp ? 'Il piano' : 'I piani') : null),
      h('div.rm-rami.rm-gg', null, ...(eOggi ? e.prima || [] : []).map(inRiga),
        // «Adesso» può non essere fra le attività di oggi (una rimasta indietro, una carta che scade): si dice qui, prima di loro
        ev.t && !nodi.some(n => n.id && n.id === pros) ? inRiga(riga('.ora', icona('play', 20), ev.t, 'Adesso: ' + ev.s!.charAt(0).toLowerCase() + ev.s!.slice(1), ev.f!, 'dx', { 'data-v': pros })) : null, inRiga(coppia(nm, () => void prepara(manca), eOggi)),
        fatte.length ? inRiga(riga('.fatte', h('i.rm-ok', { 'aria-hidden': 'true' }, segnoSpunta()), fatte.length + ' già ' + (fatte.length === 1 ? 'fatta' : 'fatte'), '', sul('fatte', () => { S.fatte = !S.fatte; }), S.fatte ? 'su' : 'giu', { 'aria-expanded': String(S.fatte), 'data-v': 'fatte' })) : null,
        ...griglia, vuoto, rit ? inRiga(riga('.ind', null, plurale(rit, 'attività rimasta indietro', 'attività rimaste indietro'), 'Trova un giorno nuovo', apri('indietro'))) : null, ...(eOggi ? e.dopo || [] : []).map(inRiga),
        ...(g.altre.length ? [riga('', null, 'Altro del piano', plurale(g.altre.length, 'voce', 'voci') + ' fuori dal conto', sul('altre', () => { S.altre = !S.altre; }), S.altre ? 'su' : 'giu', { 'aria-expanded': String(S.altre), 'data-v': 'altre' }),
          ...(S.altre ? g.altre.map(x => riga('.alt', null, nomi(x)[0], unisci(x.v.ora, minuti(x.v.min)), () => apriVoceGiorno(x))) : [])] : []).map(inRiga),
        ...(e.sempre || []).map(inRiga)), e.piedi || null);
    // in orizzontale: a sinistra la giornata, a destra la scala dell'argomento toccato (utente, 31/12: al posto della colonna degli strumenti)
    const lato = on ? trova(on) : null; if (lato && S.y) requestAnimationFrame(sali);
    return { titolo: eOggi ? e.titolo : UI.scheda === 'studio' ? e.titolo : quando(d), blocchi: [], corpo: [eOggi && e.avviso?.(!!lato) || null, ex ? striscia(ex, d) : null, lato ? h('div.rm-lg', null, mappa, h('aside.rm-lato', { 'aria-label': 'Argomento scelto', style: { marginTop: S.y + 'px' } }, scala(on, true))) : mappa] };
  }
  /** I giorni in fila, da oggi si va avanti e indietro col dito. Due settimane indietro, il resto è in «Tutto il piano». */
  function striscia([da, a]: [string, string], d: string): HTMLElement {
    const min = ymd(piuGiorni(oggi(), -14)), k = [da > min ? da : min, d].sort()[0], el = h('div.rm-str', { role: 'group', 'aria-label': 'Giorni del piano' }, fila(k, a > d ? a : d).map(x => tasto(x, x === d, vaiGiorno(x))));
    el.addEventListener('scroll', () => { posto = el.scrollLeft; }, { passive: true });
    queueMicrotask(() => { const b = el.querySelector<HTMLElement>('[aria-pressed=true]'); el.scrollLeft = posto >= 0 ? posto : b ? b.offsetLeft - el.offsetLeft - 108 : 0; }); return el;
  }
  /** Tutto il piano: una riga di cerchi per settimana. Il tocco porta a quel giorno. */
  function livTutto(elenco: () => void): Livello59 | null {
    stili(); const e = estremi(); if (!e) return null; const lun = (d: string) => ymd(piuGiorni(daYmd(d), -((daYmd(d).getDay() + 6) % 7))), l = fila(lun(e[0]), e[1]), sett: string[][] = []; l.forEach((d, i) => { if (i % 7) sett[sett.length - 1].push(d); else sett.push([d]); });
    const conta = (x: string[]) => { const v = x.flatMap(d => giorno(d).l).filter(y => y.fatto !== undefined), n = v.filter(y => y.fatto).length; return v.length ? n + (n === 1 ? ' fatta su ' : ' fatte su ') + v.length : x.some(esame) ? 'Esame' : 'Niente nel piano'; }, gm = (d: string) => fmt(daYmd(d), { day: 'numeric', month: 'long' });
    const dal = (d: string, corto: boolean, p: string) => (/-(08|11)$/.test(d) ? p + 'l’' : p + ' ') + (corto ? +d.slice(8) : gm(d));   // «dall’11 al 30 novembre»
    const vai1 = (d: string) => () => { azzera(d); RamiPezzi.taglia(0); vaiGiorno(d)(); };
    return { titolo: 'Tutto il piano', blocchi: [], corpo: [h('div.rm-tronco.rm-gr', null, h('h2', null, dal(e[0], e[0].slice(0, 7) === e[1].slice(0, 7), 'Dal') + ' ' + dal(e[1], false, 'al')), h('small', null, conta(l))),
      h('div.rm-rami.rm-gg', null, sett.map((s, i) => h('div.rm-lar' + (i === sett.length - 1 ? '.fine' : ''), null,
        h('section.rm-wk', null, h('h3', null, s[0].slice(5, 7) === s[s.length - 1].slice(5, 7) ? +s[0].slice(8) + (s.length > 1 ? '–' + +s[s.length - 1].slice(8) : '') + ' ' + fmt(daYmd(s[0]), { month: 'long' }) : gm(s[0]) + ' – ' + gm(s[s.length - 1]), h('small', null, conta(s))), h('div', null, s.map(d => tasto(d, false, vai1(d)))))))),
          h('button.btn.neutro', { type: 'button', onclick: elenco }, 'Giorno per giorno, in elenco')] };
  }
  return { anello, giorno, tasto, cerchio, impegni, scelto: sel, stili, livello, livTutto, azzera, adesso, momento, inizia, studia, scadenza, avanti, perche, scegli: (m: number) => { scelti = m; }, piani, argomenti, conto, su, arg, nomePiano, quando, attivita };
})();
