// 07-ricalcola.ts — 23/12/2026 (ok dell'utente allo schizzo design/ricalcola/ e al chunk, 8 KB): l'anteprima di «Ricalcola».
// Prima di salvare si vede che cosa è già fatto (e perché), che cosa resta e che cosa resta fuori. Con più piani attivi le ore scritte sono
// della giornata: ogni giorno si dividono secondo il lavoro rimasto diviso i giorni che mancano. Tutto in memoria fino a «Conferma»;
// poi una transazione sola, con «Annulla». 0 token, tranne l'etichetta degli argomenti se si sceglie un «Ordine» che la chiede.
interface ProvaCorta { nome: string; materia: string; data: string; min: number; era: number }
interface EsitoR { n: PkPianoAI; r: RigaR; fuori: UnitaAI[]; ore: number; disp: number; fatt: FattibilitaAI }

const Ricalcola = (() => {
  const DEBOLI = ', tranne 2 brevi per quelli sotto il 60% di risposte giuste.';
  const TAGLI: Record<number, string> = { 2: 'Senza mappe e carte: restano lezioni e quiz.', 4: 'Un solo ripasso per argomento' + DEBOLI, 5: 'Senza ripassi' + DEBOLI + ' Si dimentica prima.',
    6: 'I più importanti, senza ripassi' + DEBOLI, 7: 'Lezioni e quiz più corti, senza ripassi' + DEBOLI };
  const BLOCCO = 45, oreIt = (m: number) => { const x = Math.round(m / 5) * 5; return x < 60 ? x + ' min' : Math.floor(x / 60) + ' h' + (x % 60 ? ' ' + pad2(x % 60) : ''); };
  const unita = (p: PkPianoAI) => (p.unita || []).concat(p.unitaFuori || []);

  /** Divide i minuti di ogni giorno fra i piani con l'esame non ancora passato: peso = lavoro che manca ÷ giorni che mancano, contati fino
   *  all'inizio della settimana finale (dopo non entrano argomenti nuovi); almeno un'ora al giorno per i ripassi. `forza` alza chi al primo giro non ci sta. Una parte sotto i 45′ non contiene una lezione: resta in credito e quel giorno passa agli altri. */
  function dividi(oggi: string, l: { fine: string; nuovi: string; min: number; tetto: number; forza: number; prova?: false | ((d: string) => number) }[], minuti: (d: string) => number): Map<string, number>[] {
    const out = l.map(() => new Map<string, number>()), resto = l.map(x => x.min), credito = l.map(() => 0), giorni = (a: string, b: string) => Math.round((daYmd(b).getTime() - daYmd(a).getTime()) / 864e5);
    const ultimo = l.reduce((a, x) => x.fine > a ? x.fine : a, oggi);
    for (let d = oggi; d < ultimo; d = ymd(piuGiorni(daYmd(d), 1))) {
      let T = Math.max(0, minuti(d));
      l.forEach((x, i) => { const p = Math.min(T, x.prova ? x.prova(d) : 0); out[i].set(d, p); T -= p; });
      const peso = l.map((x, i) => d < x.fine ? Math.max(60, x.forza * resto[i] / (d <= x.nuovi ? giorni(d, x.nuovi) + 1 : giorni(d, x.fine))) : 0), P = peso.reduce((a, b) => a + b, 0); if (!P || !T) continue;
      peso.forEach((x, i) => { credito[i] = peso[i] ? credito[i] + T * x / P : 0; });
      let vivi = l.map((_, i) => i).filter(i => peso[i] && credito[i] >= BLOCCO); if (!vivi.length) vivi = [credito.indexOf(Math.max(...credito.filter((_, i) => peso[i])))];
      const C = vivi.reduce((t, i) => t + credito[i], 0); let avanza = T;
      vivi.forEach((i, k) => { const a = Math.min(l[i].prova && giorni(d, l[i].fine) < 2 ? 60 : l[i].tetto, avanza, k === vivi.length - 1 ? avanza : Math.round(T * credito[i] / C / 5) * 5); avanza -= a; out[i].set(d, a + out[i].get(d)!); credito[i] -= a; resto[i] = Math.max(0, resto[i] - a * .85); });
    }
    return out;
  }

  /** I giorni della settimana finale, da domani a due giorni prima dell'esame, rimasti senza la loro prova. Si contano sul piano nuovo e non sul confronto con quello di prima:
   *  se no «Ricalcola» premuto due volte di fila giudicava la stessa divisione in due modi e il calendario cambiava (26/12, CI). */
  const perse = (x: EsitoR) => prove([x]).filter(p => !p.min).length;
  /** Le prove di ogni giorno finale, coi minuti che hanno (0 = senza posto) e quelli previsti. */
  const finali = (e: EsitoR[]): ProvaCorta[] => e.flatMap(({ n }) => { const v = n.vincoliAI, { inizio } = Pianificatore.finDi(v), oggi = ymd(new Date()), out: ProvaCorta[] = [];
    for (let k = 2; ; k++) { const d = ymd(piuGiorni(daYmd(v.dataTarget), -k)); if (d < inizio || d <= oggi) return out;
      const min = n.giorni.find(g => g.data === d)?.voci.find(y => /~FIN~/.test(y.k))?.min || 0, era = k % 3 ? 90 : 120; out.unshift({ nome: ['Simulazione d’esame', 'Quiz cumulativo', 'Revisione degli errori'][k % 3], materia: v.materiaCodice, data: d, min, era }); } });
  /** Solo quelle più corte del previsto o senza posto. Le stesse righe qui e in «Scegli tu gli argomenti» (N96). */
  const prove = (e: EsitoR[]) => finali(e).filter(p => p.min < p.era);
  const meta = (p: ProvaCorta) => p.min * 2 < p.era, detta = (p: ProvaCorta): string => `${p.nome}, ${dataBreve(daYmd(p.data))}: ${p.min ? p.min + ' minuti invece di ' + p.era + (meta(p) ? ', meno della metà' : '') : 'senza posto'}`;
  const quante = (l: ProvaCorta[]): string => { const c = l.filter(p => p.min).length, s = l.length - c; return [s && s + ' senza posto', c && c + ' più ' + (c > 1 ? 'corte' : 'corta')].filter(Boolean).join(', '); };
  /** Quanto resta fuori: una lezione conta come dieci attività, una prova più di tutto. */
  const resta = (x: EsitoR) => 1000 * perse(x) + 10 * x.fuori.length + (+(/\((\d+)\)/.exec(x.n.nota || '') || [])[1]! || 0), voti = (e: EsitoR[]) => e.reduce((t, x) => t + resta(x), 0);
  /** Un giro di calcolo per tutti i piani, dal primo esame: ognuno vede gli orari di quelli già messi. Non salva niente. */
  async function giro(rr: RigaR[], T: number, vincoli: (r: RigaR) => VincoliPianoAI, occ: IntervalloOcc[], cede?: () => Promise<void>): Promise<EsitoR[]> {
    const oggi = ymd(new Date()), l = [...rr].sort((a, b) => a.data < b.data ? -1 : 1), vv = l.map(vincoli), forza = l.map(() => 1); let meglio: EsitoR[] = [], voto = Infinity;
    const min = (d: string) => T - PianiAI.minutiAltriPiani(d);
    let riserva = false;
    // fino a 3 divisioni: chi ha attività fuori calendario pesa di più, si tiene quella che ne lascia meno (le lezioni contano dieci volte)
    for (let giri = l.length > 1 ? 3 : 1; giri && voto; giri--) {
    const messe = [...occ], out: EsitoR[] = [], parti = dividi(oggi, l.map((r, i) => ({ fine: r.data, prova: riserva && ((d: string) => Pianificatore.riservaDi({ ...vv[i], nuovi: 0 }, d)), nuovi: Pianificatore.finDi(vv[i]).fineNuovi, forza: forza[i], tetto: vv[i].personalizzata ? 840 : Pianificatore.configLivello(vv[i].livelloIntensita || 3).oreRealiMax * 60,
      min: Pianificatore.daFare(vv[i], unita(r.p).filter(u => !vv[i].fuori?.includes(u.uid)).map(u => ({ ...u, minutiBase: u.minutiBase * r.s!.ritmo })), r.s!.fatti) })), min);
    for (const [i, r] of l.entries()) {
      await cede?.();   // N93: a fette, il dito passa in mezzo; se rifiuta il conto si ferma
      const x = await AdattaPiano.prepara(r.p, vv[i], undefined, { s: r.s, dip: { occupato: async () => messe, minutiAltriPiani: d => T - (parti[i].get(d) || 0) } }), n = x.n!, fatt = x.r.fatt;
      for (const g of n.giorni) if (g.data >= oggi) for (const v of g.voci) if (v.ora && v.min && !Studio.stepFatto(v.k, r.p)) { const a = daDt(g.data + 'T' + v.ora); messe.push({ inizio: dtStr(a), fine: dtStr(piuMinuti(a, v.min)), pid: n.id }); }
      out.push({ n, r, fuori: Pianificatore.nonEntrati(n, unita(r.p), fatt, r.s!, oggi, Studio.stepFatto), ore: fatt.oreNecessarie, fatt, disp: Pianificatore.oreUsabili(n.vincoliAI, fatt) });
    }
    const resto = out.map(resta), t = resto.reduce((a, b) => a + b, 0); if (t < voto) { voto = t; meglio = out; }
    resto.forEach((x, i) => { if (x) forza[i] *= 1.8; });
    // 26/12 (R45): una prova sparirebbe ancora: altre 3 divisioni che mettono da parte prima i minuti delle prove di ogni giorno, dall'esame più vicino. Senza, un piano poteva avere zero minuti il giorno della sua simulazione
    if (giri < 2 && !riserva && l[1] && meglio.some(perse) && vv.some(v => v.nuovi! > -1)) { riserva = true; giri = 4; forza.fill(1); }
    }
    return meglio;
  }

  const respiro = () => new Promise(ok => setTimeout(ok)), conScelta = () => caricaChunk('scegli-argomenti.js', () => typeof SceltaArgomenti !== 'undefined');
  /** `subito` (N93): va dritto a «Scegli tu gli argomenti», col taglio del piano e un conto solo; chiusa la scelta resta l'anteprima. */
  function apri(p0: PkPianoAI, subito = false): void {
    const oggi = ymd(new Date()), domani = ymd(piuGiorni(new Date(), 1)), v0 = p0.vincoliAI, f0 = v0.finestreSettimanali[0] || { oraInizio: '15:00', oraFine: '19:00' };
    const tutti: RigaR[] = [p0, ...(Studio.pianiAttivi() as PkPianoAI[]).filter(p => PianiAI.eAI(p) && p.id !== p0.id && p.vincoliAI.dataTarget > oggi)].map(p => ({ p, data: p.vincoliAI.dataTarget || oggi, rim: new Set<string>(), via: p.vincoliAI.fuori, ore: p.vincoliAI.oreScelte }));
    const ore0 = v0.giornata ? v0.maxOreGiorno : Math.max(...tutti.map(r => +r.p.vincoliAI.maxOreGiorno || 0));
    const ore = h('input.campo-num', { type: 'text', value: scriviNumero(ore0), inputMode: 'decimal', 'aria-label': 'Ore al giorno' }) as HTMLInputElement;
    const insieme = h('input', { type: 'checkbox', checked: tutti.length > 1 }) as HTMLInputElement, righe = () => insieme.checked ? tutti : tutti.slice(0, 1);
    // Avanzate: valgono per tutti i piani scelti solo se toccate; se no ognuno tiene le sue
    const giorni = [1, 2, 3, 4, 5, 6, 0].map(g => h('input', { type: 'checkbox', value: g, checked: v0.finestreSettimanali.some(f => f.giornoSettimana === g) }) as HTMLInputElement);
    const da = h('input', { type: 'time', value: f0.oraInizio, 'aria-label': 'Dalle' }) as HTMLInputElement, a = h('input', { type: 'time', value: f0.oraFine, 'aria-label': 'Alle' }) as HTMLInputElement, sera = PianiAI.sceltaSera(a, !!v0.limiteSera);
    const liv = selettore(Pianificatore.MATRICE_LIVELLI.map(c => [String(c.livello), c.livello + ' · ' + c.nome + ' (fino a ' + c.oreRealiMax + ' h)'] as [string, string]).concat([AdattaPiano.PERS_VOCE]),
      v0.personalizzata ? '4' : String(Pianificatore.configLivello(p0.livelloIntensita || v0.livelloIntensita || 2).livello)); liv.setAttribute('aria-label', 'Intensità');
    const ord = PianiAI.ordine(p0), prof = () => PianiAI.profiloSalvato() || v0.profiloBio, rigaProf = h('div.prof-riga'), nota = h('p.tenue.piccolo'), esito = h('div.ric-esito', { 'aria-live': 'polite' });
    const disegnaProf = () => { svuota(rigaProf); rigaProf.append(h('span.prof-riga-testo', null, h('b', null, 'Profilo: '), Pianificatore.descriviProfilo(Pianificatore.normalizzaProfilo(prof()))),
      h('button.btn-testo', { type: 'button', onclick: () => void PianiAI.chiediProfilo().then(() => { disegnaProf(); rifai(); }) }, 'Modifica')); };
    disegnaProf();
    let serve: ServeR | null = null, alza = 0, fasce = false, livello = false, taglio = 0, scelto = false, mano = subito,
      ultimo: EsitoR[] = [], base: EsitoR[] = [], scala: { g: number; e: EsitoR[] }[] = [], giri = 0, attesa = 0, stretti = new Set<RigaR>(), visti = new Set<string>(), cieco = true, chiesto = false, aperti = new Set<string>(), occ: Promise<IntervalloOcc[]> | undefined, pronto = Promise.resolve();
    const T = () => Math.min(14, Math.max(.5, Math.round((leggiNumero(ore.value) || ore0) * 2) / 2)), fuori = (e: EsitoR[]) => e.reduce((t, x) => t + x.fuori.length, 0);

    /** L'esame è così vicino che non entrano più argomenti nuovi: né i tagli né le ore cambiano qualcosa. */
    const passato = (x: EsitoR) => x.r.data <= oggi, senza = (r: RigaR) => r.data === oggi && !r.p.vincoliAI.dataTarget,   // 26/12: diceva «è oggi» anche quando la data non c'è
      dettoPassato = (x: EsitoR) => 'L’esame di ' + nomeMateria(x.n.vincoliAI.materiaCodice) + (senza(x.r) ? ' non ha una data: mettila per ricalcolare.' : x.r.data === oggi ? ' è oggi: non c’è più niente da ricalcolare. Se è spostato metti la data nuova.' : ' è passato: per ricalcolare metti la data nuova.');
    const vicino = (x: EsitoR) => x.fuori[0] && Pianificatore.chiuso(x.n, oggi);
    /** 24/12: un piano in cui non entra niente resta com'è e non ferma gli altri. */
    const restano = (e: EsitoR[]) => e.filter(x => !vicino(x) && x.fuori[0] && ContiRicalcolo.vuoto(x.r, x.n));
    const dettoVuoti = (l: EsitoR[], altri: boolean) => ContiRicalcolo.nessuna(l.map(x => nomeMateria(x.n.vincoliAI.materiaCodice))) + (altri ? ' Resta com’è e può accavallarsi con gli altri.' : '');
    /** L'intensità che regge le ore: sale da sola, oltre le 7 ore è «Personalizzata». */
    const livPer = (l: number, o: number) => { while (l < 4 && o > Pianificatore.configLivello(l).oreRealiMax) l++; return l; };
    /** Le ore di una giornata di studio: la fascia più lunga fra i giorni scelti, di tutti i piani contati. Più di così non si può proporre. */
    const fascia = (larga: boolean, quale = Math.max) => ContiRicalcolo.fascia(righe().map(r => vincoli(r, 0, .5, larga)), quale);
    /** N128: `t` = -1, «Com’è in ogni piano»; se no il taglio scelto per tutti. */
    const gDi = (r: RigaR, t: number) => t < 0 ? Pianificatore.gradinoScelta(r.p) : t;
    /** `o` = ore da provare, `larga` = fascia dalle 8 alle 23, `Lp` = intensità da provare (gli altri piani salgono almeno a quella), `corto` = giorni senza lezioni nuove contati da oggi. */
    /** Data cambiata: finale come alla creazione, ma mai così corto da togliere la simulazione di tre giorni prima. Oltre i 9 giorni è intero: se manca posto ci pensa `nuovi`. */
    const finaleN = (d: string) => giorniA(d) > 9 ? 7 : Math.max(giorniA(d) > 3 ? 3 : 0, Pianificatore.giorniFinaleDi(oggi, d));
    function vincoli(r: RigaR, t: number, o = T(), larga = false, Lp = 0, corto = false): VincoliPianoAI {
      const g = gDi(r, t), v = r.p.vincoliAI, l0 = livello || r.p === p0 ? Lp || +liv.value : Math.max(Lp || alza, v.personalizzata ? 4 : v.livelloIntensita || 2), L = o === T() && r.p === p0 ? l0 : livPer(l0, o), pers = L === 4, c = AdattaPiano.configPer(L, o);
      const gf = giorni.filter(x => x.checked), fin = larga ? v.finestreSettimanali.map(f => ({ ...f, oraInizio: '08:00', oraFine: '23:00' })) : fasce && gf.length ? gf.map(x => ({ giornoSettimana: +x.value, oraInizio: da.value || '15:00', oraFine: a.value || '19:00' })) : v.finestreSettimanali;
      return { ...v, quota: undefined, gruppo: undefined, taglio: undefined, giornata: insieme.checked && tutti.length > 1 || undefined, maxOreGiorno: o, dataTarget: r.data, finestreSettimanali: fin, limiteSera: larga ? '23:00' : fasce ? sera.limite() : v.limiteSera,
        giorniFinale: r.data === v.dataTarget ? v.giorniFinale : finaleN(r.data), fuori: r.via, oreScelte: r.ore, nuovi: corto || mano || stretti.has(r) ? Pianificatore.giorniFinaleDi(oggi, r.data) : undefined, livelloIntensita: pers ? c.livello : Pianificatore.applicaGuardRailBiologici(c.livello, prof()).livello, personalizzata: pers || undefined,
        logica: r.p === p0 ? ord.s.value as VincoliPianoAI['logica'] : v.logica, gradino: g || 1, oreFisse: g > 1 || undefined };
    }
    /** Ricalcola tutto: prima senza tagli; se qualcosa resta fuori prova i tagli dentro le ore scritte, dal più leggero al primo che tiene tutto. */
    async function calcola(io: number): Promise<void> {
      await AdattaPiano.pronto(); const conto = mano ? await conScelta().then(() => SceltaArgomenti.giroMano) : giro, rr = righe(), miei = new Set(rr.map(r => r.p.id)), vivo = () => io === giri && esito.isConnected;
      for (const r of rr) r.s = await AdattaPiano.svolto(r.p, r.rim);
      occ ??= PianiAI.dipendenze({ usaAI: false, pid: p0.id }).occupato!(oggi, tutti.reduce((x, r) => r.data > x ? r.data : x, oggi));
      const liberi = (await occ).filter(o => !o.pid || !miei.has(o.pid)), prova = (g: number, o = T(), larga = false, L = 0, corto = false) => conto(rr, o * 60, r => vincoli(r, g, o, larga, L, corto), liberi);
      const g0 = mano ? taglio : 0; stretti.clear(); let e = await prova(g0); if (!vivo()) return;   // N93: dopo la scelta a mano il taglio resta quello, non se ne propongono altri, e le prove prendono il posto per prime (D, 31/12)
      // 28/12 (R43): i giorni senza lezioni nuove erano quelli decisi alla creazione, con l'esame lontano: a 7 giorni ne restavano zero. Se così resta fuori qualcosa, o si perde una prova già in calendario,
      // si contano da oggi e le prove prendono il posto per prime. Si tiene solo se entra di più
      const l = e.filter(x => !passato(x) && resta(x));
      if (l[0]) { l.forEach(x => stretti.add(x.r)); const e1 = await prova(g0); if (!vivo()) return; if (voti(e1) < voti(e)) e = e1; else stretti.clear(); }
      // N158: il piano riparte dal taglio che ha e lo toglie solo chi lo tocca. Prima si perdeva con «Conferma», e tornavano da fare quiz e mappe di chi è già studiato
      const tiene = mano ? 0 : Pianificatore.taglioDei(rr.map(r => r.p)), voluto = scelto ? taglio : tiene, via = e.some(passato), ci = !fuori(e.filter(x => !vicino(x))), no = !tiene || !voluto;
      base = ultimo = e; scala = []; taglio = no ? g0 : voluto; serve = null; if (no || via) disegna(); cieco = false;
      if (mano || via || ci && no) return;   // esame alle porte: niente da togliere né ore che bastino
      const prima = p0.gradino?.g || 0;
      for (const g of [-1, 2, 4, 5, 7, 6]) { if (g !== voluto && (ci || (g < 0 ? tiene > g : g !== prima && scala.some(x => !fuori(x.e))))) continue; await respiro(); let x = await prova(g); if (!vivo()) return;
        if (x.some(perse)) { await respiro(); const y = await prova(g, T(), false, 0, true), b = finali(y); if (!vivo()) return;
          // N96 (01/01/2027): il taglio perde una prova, il conto si rifà con le prove per prime. Vale solo se ne torna una, se nessuna scende sotto la metà, se non escono più argomenti delle prove che tornano e nessuno dei prioritari
          const somma = (f: (z: EsitoR) => number) => x.reduce((t, z, i) => t + f(y[i]) - f(z), 0);   // di quanto cambia col conto nuovo
          if (somma(z => z.fuori.length + perse(z)) <= 0 && somma(z => z.fuori.filter(u => u.priorita).length) <= 0 && somma(perse) < 0 && finali(x).every((p, i) => b[i].min >= Math.min(p.min, p.era / 2))) x = y; }
        scala.push({ g, e: x }); }
      const v = scala.find(x => x.g === voluto); if (v) { taglio = voluto; ultimo = v.e; }   // il taglio scelto resta scelto
      disegna(); if (ci) return;
      // 26/12: che cosa serve davvero, provato sul calendario: l'intensità più bassa che basta, poi le ore a metà a metà, mai più della fascia. Prima con gli orari scritti, poi 8-23.
      // Prima si alzavano solo le ore: con 4 ore di fascia diceva «7 ore e mezza», ma a far entrare le lezioni era l'intensità, salita senza dirlo
      const L0 = +liv.value, cerca = async (da: number, larga: boolean, L: number): Promise<[number, EsitoR[]] | null> => {
        let b = Math.min(fascia(larga), L < 4 ? Pianificatore.configLivello(L).oreRealiMax : 14) * 2, a = Math.min(da * 2, b - (L > L0 ? 1 : 0)), si: EsitoR[] | null = null; if (a >= b) return null;
        const va = async (x: number) => { await respiro(); const e = vivo() && await prova(0, x / 2, larga, L, true); return e && !fuori(e) && (si = e); };
        if (!await va(b)) return null; while (b - a > 1) { const m = (a + b) >> 1; if (await va(m)) b = m; else a = m; } return [b / 2, si!]; };
      if (!e.some(vicino)) {
        for (const larga of [false, true]) for (let L = L0; L < 5 && !serve; L++) { const x = await cerca(larga ? 0 : T() - (L > L0 ? .5 : 0), larga, L); if (!vivo()) return; if (!x) continue;
          serve = { o: x[0], L, larga, quiz: !x[1].some(ContiRicalcolo.monco), pieno: ContiRicalcolo.pieno(x[1].map(y => y.n)), corti: fascia(larga, Math.min) < x[0] }; }
        serve ||= { o: 0 };
      }
      if (vivo()) disegna();
    }
    /** Campi da correggere: si dice quale, e finché è così non c'è un conto da confermare. */
    const campi = () => ContiRicalcolo.campi({ ore: ore.value, giorni: giorni.filter(x => x.checked).length, ...(fasce ? { da: da.value, a: a.value, sera: sera.limite() } : {}) });
    /** Finché il conto non è finito si legge, e la voce lo dice una volta sola (con più tasti di fila il testo non cambia). */
    const stato = h('p.tenue.ric-stato', { role: 'status' }), attende = (si: boolean) => { esito.classList.toggle('ric-attesa', si); const t = si ? 'Sto calcolando…' : ''; if (stato.textContent !== t) stato.textContent = t; };
    function rifai(): void { const io = ++giri, no = campi(); cieco = !no;
      if (no) { clearTimeout(attesa); ultimo = []; pronto = Promise.resolve(); attende(false); svuota(esito); esito.append(h('p.ric-frase.ric-no', null, no)); return; }
      attende(true); clearTimeout(attesa);
      pronto = new Promise(ok => { attesa = setTimeout(() => void calcola(io).catch(e => { if (io === giri) { ultimo = []; svuota(esito); esito.append(vuoto('Non riesco a calcolare: ' + (e as Error).message)); } }).finally(() => { if (io === giri) attende(false); ok(); }), 350) as unknown as number; }); }

    const piega = (id: string, t: string, n: number | string, ...x: Figlio[]) => h('details.og-piega', { 'data-ric': id, open: aperti.has(id), ontoggle: (e: Event) => { const d = e.target as HTMLDetailsElement; d.open ? aperti.add(id) : aperti.delete(id); } }, h('summary', { onclick: () => { if (id === 'fuori' && !aperti.has(id)) vede(); } }, h('span', null, t + ' · ' + n), icona('dx', 18)), x);
    const arg = (t: string, sotto: string, az?: HTMLElement) => h('div.ric-arg', null, h('span', null, h('b', null, t), h('small', null, sotto)), az || null);
    /** I primi 20 e un pulsante per gli altri: con 200 argomenti il foglio resta leggero. */
    function elenco(l: HTMLElement[]): HTMLElement { const box = h('div', null, l.slice(0, 20)); if (l.length > 20) { const b = h('button.btn-testo', { type: 'button', onclick: () => b.replaceWith(...l.slice(20)) }, 'Mostra gli altri ' + (l.length - 20)); box.append(b); } return box; }
    function disegna(): void {
      const e = ultimo, piu = e.length > 1, pc = prove(e), fatti: [number, HTMLElement][] = [], iniziati: HTMLElement[] = [], miei: HTMLElement[] = []; let resta = 0, nFatti = 0;
      for (const x of e) for (const u of unita(x.r.p)) {
        const q = (l: number) => x.r.s!.fatti[u.uid + '~L' + l]?.quota || 0, rim = x.r.rim.has(u.uid), mio = x.r.ore === 0 || !!x.r.via?.includes(u.uid), via = mio || x.fuori.includes(u), fatto = q(1) >= 1;
        if (mio) miei.push(arg(u.titolo, (piu ? nomeMateria(x.n.vincoliAI.materiaCodice) + ', ' : '') + 'circa ' + oreIt(u.minutiBase * x.r.s!.ritmo)));
        if (fatto) nFatti++; else if (!via) resta++;
        if (!rim && !fatto && ![1, 2, 3, 4].some(q)) continue;
        const w = ContiRicalcolo.perche(x.r, u.uid), manca = fatto ? x.n.giorni.reduce((t, g) => t + g.voci.reduce((m, v) => m + (v.uid === u.uid && !v.isRipassoFSRS && !Studio.stepFatto(v.k, x.n) ? v.min || 0 : 0), 0), 0) : 0;
        const el = arg(u.titolo, (piu ? nomeMateria(x.n.vincoliAI.materiaCodice) + '. ' : '') + (rim ? 'Rimesso da fare' : w.testo + (manca ? '. Restano ' + oreIt(manca) : '')),
          h('button.btn-testo', { type: 'button', 'aria-label': (rim ? 'Lascia come fatto: ' : 'Rimetti da fare: ') + u.titolo, onclick: () => { rim ? x.r.rim.delete(u.uid) : x.r.rim.add(u.uid); rifai(); } }, rim ? 'Annulla' : 'Da fare'));
        if (rim) fatti.push([-1, el]); else if (fatto) fatti.push([w.peggio, el]); else iniziati.push(el);
      }
      const somma = (l: EsitoR[]) => l.reduce((t, y) => t + y.ore, 0), nf = fuori(e), num = (n: number, t: string) => h('div', null, h('strong', null, n), h('span', null, t)), servono = somma(e), hai = e.reduce((t, x) => t + x.disp, 0), h1 = (x: number) => Math.round(x) + '\u00a0h', parziale = !nf && e.some(ContiRicalcolo.monco), finiti = e.filter(ContiRicalcolo.finito);
      const avvisi = +liv.value === 4 || T() > 7 ? AdattaPiano.guardia(4, T(), prof(), ContiRicalcolo.coda(e.map(x => x.n), T())).avvisi : [];
      const di = (x: EsitoR) => (x.n.giorni.find(g => g.data === domani)?.voci || []).reduce((t, v) => t + (v.min || 0), 0), tot = e.reduce((t, x) => t + di(x), 0), altri = Math.min(T() * 60, PianiAI.minutiAltriPiani(domani));
      const tempo = (x: { e: EsitoR[] }) => somma(x.e) / Math.max(1, somma(base));
      /** Minuti di lezione per argomento, dei soli argomenti in calendario. */
      const lezioni = (l: EsitoR[]) => l.flatMap(y => { const m = new Map<string, number>(), via = new Set(y.fuori.map(u => u.uid)); for (const g of y.n.giorni) for (const v of g.voci) if (v.livelloCognitivo === 1 && !v.isRipassoFSRS && !via.has(v.uid!) && !Studio.stepFatto(v.k, y.n)) m.set(v.uid!, (m.get(v.uid!) || 0) + v.min!); return [...m.values()]; });
      const media = (l: number[]) => Math.round(l.reduce((t, x) => t + x, 0) / l.length);
      // consigliato: il più leggero che tiene tutti gli argomenti, mai sotto la metà del tempo di studio. Se non c'è, si dice quante ore servono
      const migliore = scala.find(x => !fuori(x.e) && tempo(x) >= .5 && ContiRicalcolo.tiene(x.e, base)), N = Pianificatore.NOMI_G, primaG = p0.gradino?.g;
      const corte = (l: EsitoR[]) => { const a = lezioni(l), b = lezioni(base); return a[0] && b[0] ? 'in media ' + media(a) + ' minuti a lezione invece di ' + media(b) + ', la più corta ' + Math.min(...a) : h1(somma(l)) + ' invece di ' + h1(somma(base)); };
      const passo = (x: { g: number; e: EsitoR[] }) => { const k = fuori(x.e), s = somma(x.e), d = x.e.reduce((t, y) => t + y.disp, 0), cons = x === migliore;
        return h('li', null, h('button.pai-gradino' + (cons ? '.consigliato' : ''), { type: 'button', 'data-stato': k ? 'critico' : 'ottimale', 'data-g': x.g, 'aria-pressed': String(taglio === x.g), onclick: () => { scelto = true; taglio = taglio === x.g ? 0 : x.g; ultimo = taglio ? x.e : base; visti.clear(); disegna(); } },
          h('span.pai-g-corpo', null, h('span.pai-g-testa', null, h('b', null, N[x.g]), h('span.pai-g-stato', null, [taglio === x.g ? 'Scelto' : cons ? 'Consigliato' : '', primaG === x.g ? 'scelto l’altra volta' : ''].filter(Boolean).join(' · '))),
            h('span.pai-g-ore', null, k ? plurale(k, 'argomento fuori', 'argomenti fuori') + ' · servono ' + h1(s) + ', ne hai ' + h1(d) : 'Tutti gli argomenti' + (tempo(x) < .5 ? ', ma col ' + Math.round(tempo(x) * 100) + '% del tempo: ' + corte(x.e) : ' · ' + h1(s) + ' di studio invece di ' + h1(somma(base)))),
            h('span.pai-g-tolto', null, (TAGLI[x.g] || Pianificatore.tagliDei(x.e.map(y => y.r.p))) + ' ' + ContiRicalcolo.perse(x.e))))); };
      const fermi = restano(e), andato = e.find(passato);   // esame oggi o già passato: solo la data da cambiare, niente numeri
      svuota(esito); esito.append(...[
        andato ? h('section.card', null, h('p.ric-frase', null, dettoPassato(andato))) : h('section.card', null, h('div.ric-num', null, num(nFatti, 'già fatti'), num(resta, 'restano'), num(nf, 'fuori')),
          !e[finiti.length] ? h('p.ric-frase', null, h('b', null, ContiRicalcolo.tuttoFatto(e))) : h('p.ric-frase', null, h('b', null, nf ? 'Non ci sta tutto. ' : parziale ? 'Le lezioni ci stanno tutte, qualche quiz no. ' : 'Ci sta tutto' + (miei[0] ? ' quello che hai scelto' : '') + '. '), ContiRicalcolo.ore(e, servono, hai, +liv.value)),
          e.filter(x => !fermi.includes(x) && !finiti.includes(x)).map(x => { const t = ContiRicalcolo.limiti(x.n, !!vicino(x)); return t ? h('p.tenue', null, t) : null; }), fermi[0] ? h('p.tenue', null, dettoVuoti(fermi, fermi.length < e.length)) : null,
          ContiRicalcolo.avanti(e).map(t => h('p.tenue', null, t)),
          !taglio && ContiRicalcolo.perse(e) ? h('p.tenue', null, ContiRicalcolo.perse(e)) : null,   // coi tagli lo dice ognuno, sotto
          avvisi.map(t => h('p.tenue.piccolo', null, t))),
        h('section.card', null, h('h3.card-titolo', null, piu ? 'La giornata di domani' : 'Il piano'),
          piu && tot ? h('div.ric-quote', { role: 'img', 'aria-label': e.map(x => nomeMateria(x.n.vincoliAI.materiaCodice) + ' ' + oreIt(di(x))).join(', ') }, e.map(x => di(x) ? h('i', { style: { '--c': coloreMateria(x.n.vincoliAI.materiaCodice), flex: String(di(x)) } }) : null)) : null,
          e.map(x => { const cod = x.n.vincoliAI.materiaCodice, d = h('input', { type: 'date', value: senza(x.r) ? '' : x.r.data, min: domani, 'aria-label': 'Data dell’esame, ' + nomeMateria(cod), onchange: async () => { if (d.value > oggi && await ContiRicalcolo.lontana(d.value)) { x.r.data = d.value; occ = undefined; rifai(); } else {
              if (d.value <= oggi) avviso('La data dell’esame deve essere da domani in poi' + (senza(x.r) ? '.' : ': resta ' + dataBreve(daYmd(x.r.data)) + '.')); d.value = senza(x.r) ? '' : x.r.data; } } }) as HTMLInputElement;
            return h('label.ric-piano', { style: { '--c': coloreMateria(cod) } }, h('i'), h('span', null, h('b', null, nomeMateria(cod)), h('small', null, 'Esame ', d)), h('span.ric-ore', null, di(x) ? oreIt(di(x)) : h('small', null, 'non domani'), piu || !di(x) ? null : h('small', null, ' domani'))); }),
          altri ? h('div.ric-piano', null, h('i'), h('span', null, h('b', null, 'Altri piani'), h('small', null, 'Corsi e piani a schede: occupano già una parte delle tue ore')), h('span.ric-ore', null, oreIt(altri))) : null),
        nf && !andato ? piega('fuori', 'Fuori', nf, elenco(e.flatMap(x => x.fuori.map(u => arg(u.titolo, (piu ? nomeMateria(x.n.vincoliAI.materiaCodice) + ', ' : '') + 'circa ' + oreIt(u.minutiBase * x.r.s!.ritmo)))))) : null,
        pc[0] && !andato ? piega('prove', 'Simulazioni e revisioni', quante(pc), pc.map(p => h('p.ric-prova' + (meta(p) ? '.in-ritardo' : ''), null, (piu ? nomeMateria(p.materia) + '. ' : '') + detta(p)))) : null,
        miei[0] ? piega('scelta', 'Fuori per tua scelta', miei.length, elenco(miei)) : null,
        !andato && !e.every(x => Pianificatore.chiuso(x.n, oggi)) ? h('button.btn' + (e.some(x => x.fuori[0] && giorniA(x.r.data) <= 14) ? '' : '.neutro'), { type: 'button', onclick: scegli }, 'Scegli tu gli argomenti') : null,
        nf && serve && !taglio ? h('section.card.ric-serve', null, h('p.ric-frase', null, ContiRicalcolo.serve(serve, +liv.value)),
          serve.o ? h('button.btn', { type: 'button', onclick: () => { if (serve!.larga) { fasce = true; da.value = '08:00'; a.value = '23:00'; sera.accendi(); } ore.value = scriviNumero(serve!.o);
            sale(alza = Math.max(alza, serve!.L!)); } }, ContiRicalcolo.passa(serve, +liv.value)) : null) : null,
        scala.length ? h('div.pai-scala', null, h('h3', null, 'Oppure togli qualcosa'), h('p.tenue', null, 'Restando nelle ' + String(T()).replace('.', ',') + ' ore al giorno che hai scritto.'), h('ol.pai-gradini', null, [...scala].sort((x, y) => +(y === migliore) - +(x === migliore) || x.g - y.g).map(passo))) : null,
        fatti.length ? piega('fatti', 'Già fatti', nFatti, elenco(fatti.sort((x, y) => x[0] - y[0]).map(x => x[1]))) : null,
        iniziati.length ? piega('iniziati', 'Iniziati, contano per la parte fatta', iniziati.length, elenco(iniziati)) : null].filter(Boolean) as HTMLElement[]);
    }

    /** N93: la scelta a mano (scegli-argomenti.js). Torna qui e si rifà il conto; niente si salva prima di «Conferma». */
    const scegli = () => void Promise.all([pronto, conScelta()])
      .then(() => { const era = taglio; taglio ||= -1; mano = true; return SceltaArgomenti.apri(righe(), T(), occ!, (r, o) => ({ ...vincoli(r, taglio, o), fuori: undefined }), 
        (o, m) => { mano = m; if (!m) taglio = era; ore.value = scriviNumero(o); sale(livPer(+liv.value, o)); return pronto.then(() => ultimo); }, () => { vede(); return conferma(); }, taglio, g => { taglio = g; }); }, e => avviso(String(e)));

    // 26/12 (R46): un «Conferma» alla volta, e mezzo secondo di pausa. Due tocchi mentre calcolava aprivano l'elenco dei fuori e salvavano subito, senza il tempo di leggerlo.
    // `cieco`: i numeri di questo conto non sono ancora a schermo (all'apertura, o cambiate le ore): si salverebbe un piano mai visto
    // D (27/12): si guarda QUALI argomenti restano fuori, non quanti: uno mai visto fa riaprire l'elenco. Mezzo secondo anche per chi lo apre a mano. Il ridisegno di un elenco aperto non conta come visto
    const esclusi = () => ultimo.flatMap(x => x.fuori.map(u => x.r.p.id + u.uid)), pausa = () => { const c = corpo.classList; c.add('ric-fermo'); setTimeout(() => c.remove('ric-fermo'), 500); };
    const vede = () => { esclusi().forEach(u => visti.add(u)); pausa(); };
    const tocca = () => { const c = corpo.classList; if (cieco || c.contains('ric-fermo')) return; c.add('ric-fermo'); void conferma().finally(pausa); };
    async function conferma(): Promise<boolean | void> {
      const no = campi(); if (no) { avviso(no); return; }
      const io = giri; await pronto; let e = ultimo; if (io !== giri || !e.length || esito.classList.contains('ric-attesa')) return;
      const finito = e.find(passato); if (finito) { avviso(dettoPassato(finito)); return; }   // se no il piano si svuoterebbe
      const fermi = restano(e); if (fermi.length === e.length) { avviso(dettoVuoti(fermi, false)); return; }
      const f = esito.querySelector<HTMLDetailsElement>('[data-ric=fuori]');
      if (f && esclusi().some(u => !visti.has(u))) { f.open = true; vede(); f.scrollIntoView({ block: 'center' }); avviso('Guarda che cosa resta fuori, poi conferma.'); return; }
      const senza = !unita(p0).some(u => u.arg); if (senza && ord.s.value !== 'corso' && !chiesto) { chiesto = true; await ord.prima(); if (unita(p0).some(u => u.arg)) { rifai(); return conferma(); } }   // le etichette dell'AI cambiano l'ordine, non i numeri
      // un altro dispositivo ha cambiato un piano mentre l'anteprima era aperta: si rifà il conto, non si copre
      const ora = (r: RigaR) => Studio.pkPiani().find(x => x.id === r.p.id) as PkPianoAI | undefined;
      if (e.some(x => { const p = ora(x.r); return p?.aggiornato !== x.r.p.aggiornato || p?.vincoliAI.fuori !== x.r.p.vincoliAI.fuori; })) {
        if (!ora(tutti[0])) { nonCe('piano'); sh.chiudi(); return; }
        for (const r of [...tutti]) { const p = ora(r); if (p) { if (r.via === r.p.vincoliAI.fuori) { r.via = p.vincoliAI.fuori; r.ore = p.vincoliAI.oreScelte; } r.p = p; } else tutti.splice(tutti.indexOf(r), 1); } avviso('Un piano è cambiato intanto: ho rifatto il conto.'); rifai(); return; }
      e = e.filter(x => !fermi.includes(x));
      const copie = e.map(x => JSON.stringify(x.r.p)), idsDi = e.map(x => { const pid = x.r.p.id.replace(/^ai-/, ''), di = x.r.p.giorni.flatMap(g => g.voci); return [...x.r.rim].flatMap(u => [1, 2, 3, 4].map(l => 'step-' + x.r.p.vincoliAI.materiaCodice + '~' + pid + '~' + u + '~L' + l).concat(di.filter(v => v.uid === u && !v.isRipassoFSRS).map(v => 'step-' + v.k))); }), ids = idsDi.flat();
      const segni = new Map(ids.map(id => [id, JSON.stringify(Stato.prendi('prog-' + id) || null)]));
      // N93: la scelta a mano ha il suo record e la sua ora; si scrive solo se è cambiata, un «Ricalcola» normale non la nomina. «Annulla» rimette quella di prima
      const sce = e.filter(({ r }) => r.via && JSON.stringify([r.via, r.ore]) !== JSON.stringify([r.p.vincoliAI.fuori, r.p.vincoliAI.oreScelte])).map(({ r }) => [r.p.id, [r.via, r.ore], r.p.vincoliAI.fuori && [r.p.vincoliAI.fuori, r.p.vincoliAI.oreScelte]] as const);
      const mie = new Map<string, number>(), scelte = (nuova: boolean) => sce.forEach(([pid, dopo, prima]) => { const id = 'sce-' + pid, x = nuova ? dopo : prima;
        if (!nuova && Stato.rec.get(id)?.updatedAt !== mie.get(id)) return;   // intanto è arrivata una scelta più nuova: resta
        if (x) void Stato.salva({ id, type: 'sceltapiano', updatedAt: 0, fuori: x[0], ore: x[1] } as unknown as Rec); else Stato.elimina(id);
        mie.set(id, Stato.rec.get(id)?.updatedAt!); });
      // true = sul dispositivo. Se no l'avviso fisso «N modifiche non salvate» ritenta da solo: qui non si dice «fatto»
      const scrivi = (f: () => void) => Stato.atomico(f).then(() => true, er => { console.warn('Ricalcola', er); return false; }), NON = ', ma non ancora salvato sul dispositivo: lascia aperta l’app.';
      const salvo = await scrivi(() => { for (const id of ids) Studio.segna(id, { fatta: false }); for (const x of e) { if (!gDi(x.r, taglio) && !x.fuori.length && !/Piano parziale/.test(x.n.nota || '')) { delete x.n.gradino; delete x.n.vincoliAI.gradino; } PianiAI.salvaPiano(x.n); } scelte(true); });
      sh.chiudi(); window.disegna();
      const resto = fermi[0] ? ' ' + dettoVuoti(fermi, true) : '';
      avviso(salvo ? '↻ ' + (e.length > 1 ? e.length + ' piani ricalcolati' : 'Piano ricalcolato') + ' da oggi.' + resto : 'Ricalcolato' + NON, 10000, undefined, [{ testo: 'Annulla', fn: () => { const l: string[][] = [[], []]; void scrivi(() => { scelte(false); e.forEach((x, i) => {   // le spunte tornano solo con il loro piano
        const ok = PianiAI.rimetti(JSON.parse(copie[i]), x.n, e.length > 1); l[+!ok].push(nomeMateria(x.n.vincoliAI.materiaCodice)); if (!ok) return;
        for (const id of idsDi[i]) { const r = JSON.parse(segni.get(id)!) as Rec | null; if (r) void Stato.salva(r); else Stato.elimina('prog-' + id); } }); }).then(si => { window.disegna(); if (!si) avviso('Rimesso com’era' + NON); else if (!l[1][0]) avviso('Piani rimessi com’erano.'); else if (e.length > 1) PianiAI.diRimessi(l[0], l[1]); }); } }]);
      return true;
    }
    /** L'intensità sale con le ore, o con il pulsante di ciò che serve: si dice sempre. */
    const sale = (l: number) => { if (l > +liv.value) { liv.value = String(l); nota.textContent = ContiRicalcolo.sale(l, T()); } rifai(); };
    ore.oninput = () => { if (campi()) { nota.textContent = ''; rifai(); return; } sale(livPer(+liv.value, T())); };
    liv.onchange = () => { livello = true; const c = AdattaPiano.configPer(+liv.value, T()).oreRealiMax; if (T() > c) ore.value = scriviNumero(c); nota.textContent = ''; rifai(); };
    insieme.onchange = rifai; ord.s.addEventListener('change', rifai); for (const x of [...giorni, da, a, sera.el]) x.addEventListener('change', () => { fasce = true; rifai(); });
    const corpo = h('div.ric', { 'data-non-bozza': '' }, h('div.ric-campi', null, h('div.gruppo', null, riga('Ore al giorno', ore), tutti.length > 1 ? riga('Tutti i piani attivi', insieme) : null), nota,
      h('details.pai-indice', null, h('summary', null, 'Avanzate: ordine, giorni, orari, intensità'), h('div.gruppo', null, ord.el, riga('Giorni', h('span', null, giorni.map((c, i) => h('label', { style: { marginRight: '8px' } }, c, maiuscola(GIORNI_BREVI[i]))))), riga('Dalle', da), riga('Alle', a), sera.el, riga('Intensità', liv)), rigaProf)), stato, esito);
    const sh = foglio({ titolo: 'Ricalcola', corpo, etichettaSalva: 'Conferma', salva: () => { tocca(); return false; }, allaChiusura: () => { giri++; clearTimeout(attesa); } });
    esito.append(scheletro('Conto che cosa hai già fatto')); if (subito) taglio = -1; rifai(); if (subito) scegli();
  }
  return { apri, dividi, giro, resta, voti, prove, meta, detta, quante, TAGLI };
})();
