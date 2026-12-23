// 07-ricalcola.ts — 23/12/2026 (ok dell'utente allo schizzo design/ricalcola/ e al chunk, 8 KB): l'anteprima di «Ricalcola».
// Prima di salvare si vede che cosa è già fatto (e perché), che cosa resta e che cosa resta fuori. Con più piani attivi le ore scritte sono
// della giornata: ogni giorno si dividono secondo il lavoro rimasto diviso i giorni che mancano. Tutto in memoria fino a «Conferma»;
// poi una transazione sola, con «Annulla». 0 token, tranne l'etichetta degli argomenti se si sceglie un «Ordine» che la chiede.
type StatoR = Awaited<ReturnType<typeof AdattaPiano.svolto>>;
interface RigaR { p: PkPianoAI; data: string; rim: Set<string>; s?: StatoR }
interface EsitoR { n: PkPianoAI; r: RigaR; fuori: UnitaAI[]; ore: number; disp: number }

const Ricalcola = (() => {
  const TAGLI: Record<number, string> = { 2: 'Senza mappe e carte: restano lezioni e quiz.', 4: 'Anche un solo ripasso per argomento.', 5: 'Anche senza ripassi: si dimentica prima.',
    6: 'I più importanti per intero, gli altri fuori dal piano.', 7: 'Tutti gli argomenti, con lezioni e quiz più corti.' };
  const BLOCCO = 45, oreIt = (m: number) => { const x = Math.round(m / 5) * 5; return x < 60 ? x + ' min' : Math.floor(x / 60) + ' h' + (x % 60 ? ' ' + pad2(x % 60) : ''); };
  const unita = (p: PkPianoAI) => (p.unita || []).concat(p.unitaFuori || []);

  /** 23/12: il lavoro svolto nei materiali di studio (Materiali), per «Ricalcola». Risposte e carte valgono dal loro ultimo giorno,
   *  non da modifiche dopo; `ok` = risposte giuste. */
  function svolti(l: { t: string; id: string; u: string }[]): Svolto[] {
    const quando = (g: string | undefined, r: Rec) => g ? Math.min(r.updatedAt, daYmd(g).getTime() + 864e5 - 1) : 0, per = new Map<string, { tt: number[]; due?: string }>();
    for (const v of Carte.voci()) { const m = Carte.mem(v), c = per.get(v.c.mazzo) || { tt: [] }; c.tt.push(m ? quando(m.ultimo, m) : 0); if (m && !(c.due! < m.due)) c.due = m.due; per.set(v.c.mazzo, c); }
    return l.filter(m => m.u && m.t !== 'app').map(({ t, id, u }) => {
      let ok = 0; const c = per.get(id), tt = t === 'lez' ? partiViste(Stato.prendi<LezioneRec>(id)!) : c ? c.tt : (ArchivioQuiz.quiz(id)?.domande || []).map(d => { const s = Stato.prendi<StatQ>('sq-' + d.id); if (s?.n && s.esito) ok++; return s?.n ? quando(s.ultima, s) : 0; });
      return { t, u, tt: tt.filter(Boolean), tot: tt.length, due: c?.due, ok };
    });
  }

  /** Divide i minuti di ogni giorno fra i piani con l'esame non ancora passato: peso = lavoro che manca ÷ giorni che mancano, contati fino
   *  all'inizio della settimana finale (dopo non entrano argomenti nuovi); almeno un'ora al giorno per i ripassi. `forza` alza chi al primo giro non ci sta. Una parte sotto i 45′ non contiene una lezione: resta in credito e quel giorno passa agli altri. */
  function dividi(oggi: string, l: { fine: string; nuovi: string; min: number; tetto: number; forza: number }[], minuti: (d: string) => number): Map<string, number>[] {
    const out = l.map(() => new Map<string, number>()), resto = l.map(x => x.min), credito = l.map(() => 0), giorni = (a: string, b: string) => Math.round((daYmd(b).getTime() - daYmd(a).getTime()) / 864e5);
    const ultimo = l.reduce((a, x) => x.fine > a ? x.fine : a, oggi);
    for (let d = oggi; d < ultimo; d = ymd(piuGiorni(daYmd(d), 1))) {
      const T = Math.max(0, minuti(d)), peso = l.map((x, i) => d < x.fine ? Math.max(60, x.forza * resto[i] / (d <= x.nuovi ? giorni(d, x.nuovi) + 1 : giorni(d, x.fine))) : 0), P = peso.reduce((a, b) => a + b, 0); if (!P || !T) continue;
      peso.forEach((x, i) => { credito[i] = peso[i] ? credito[i] + T * x / P : 0; });
      let vivi = l.map((_, i) => i).filter(i => peso[i] && credito[i] >= BLOCCO); if (!vivi.length) vivi = [credito.indexOf(Math.max(...credito.filter((_, i) => peso[i])))];
      const C = vivi.reduce((t, i) => t + credito[i], 0); let avanza = T;
      vivi.forEach((i, k) => { const a = Math.min(l[i].tetto, avanza, k === vivi.length - 1 ? avanza : Math.round(T * credito[i] / C / 5) * 5); avanza -= a; out[i].set(d, a); credito[i] -= a; resto[i] = Math.max(0, resto[i] - a * .85); });
    }
    return out;
  }

  /** Un giro di calcolo per tutti i piani, dal primo esame: ognuno vede gli orari di quelli già messi. Non salva niente. */
  async function giro(rr: RigaR[], T: number, vincoli: (r: RigaR) => VincoliPianoAI, occ: IntervalloOcc[]): Promise<EsitoR[]> {
    const oggi = ymd(new Date()), l = [...rr].sort((a, b) => a.data < b.data ? -1 : 1), vv = l.map(vincoli), forza = l.map(() => 1); let meglio: EsitoR[] = [], voto = Infinity;
    const min = (d: string) => T - PianiAI.minutiAltriPiani(d);
    // fino a 3 divisioni: chi ha attività fuori calendario pesa di più, si tiene quella che ne lascia meno (le lezioni contano dieci volte)
    for (let giri = l.length > 1 ? 3 : 1; giri && voto; giri--) {
    const messe = [...occ], out: EsitoR[] = [], parti = dividi(oggi, l.map((r, i) => ({ fine: r.data, nuovi: Pianificatore.finestraFinale(r.data, vv[i].giorniFinale).fineNuovi, forza: forza[i], tetto: vv[i].personalizzata ? 840 : Pianificatore.configLivello(vv[i].livelloIntensita || 3).oreRealiMax * 60,
      min: Pianificatore.daFare(vv[i], unita(r.p).map(u => ({ ...u, minutiBase: u.minutiBase * r.s!.ritmo })), r.s!.fatti) })), min);
    for (const [i, r] of l.entries()) {
      const x = await AdattaPiano.prepara(r.p, vv[i], undefined, { s: r.s, dip: { occupato: async () => messe, minutiAltriPiani: d => T - (parti[i].get(d) || 0) } }), n = x.n!;
      const via = new Set((n.lezioniFuori || []).concat((n.unitaFuori || []).map(u => u.uid)));
      for (const g of n.giorni) if (g.data >= oggi) for (const v of g.voci) if (v.ora && v.min && !Studio.stepFatto(v.k, r.p)) { const a = daDt(g.data + 'T' + v.ora); messe.push({ inizio: dtStr(a), fine: dtStr(piuMinuti(a, v.min)), pid: n.id }); }
      out.push({ n, r, fuori: unita(r.p).filter(u => via.has(u.uid)), ore: x.r.fatt.oreNecessarie, disp: x.r.fatt.oreDisponibili });
    }
    const resto = out.map(x => 10 * x.fuori.length + (+(/\((\d+)\)/.exec(x.n.nota || '') || [])[1]! || 0)), t = resto.reduce((a, b) => a + b, 0); if (t < voto) { voto = t; meglio = out; }
    resto.forEach((x, i) => { if (x) forza[i] *= 1.8; });
    }
    return meglio;
  }

  /** Perché un argomento conta: «Lezione finita, quiz 12 su 12». `peggio` = quota di risposte giuste, per mettere in alto i quiz andati male. */
  function perche(r: RigaR, uid: string): { testo: string; peggio: number } {
    const u = r.p.id.replace(/^ai-/, '') + '~' + uid, l = r.s!.mat.filter(m => m.u === u && m.tt.length), di = (t: string) => l.filter(m => m.t === t), n = (x: Svolto[], f: (m: Svolto) => number) => x.reduce((a, m) => a + f(m), 0), out: string[] = [];
    const lz = di('lez').sort((a, b) => b.tt.length / b.tot - a.tt.length / a.tot)[0], q = di('quiz'), fatte = n(q, m => m.tt.length), tot = n(q, m => m.tot), ok = n(q, m => m.ok || 0), c = n(di('carte'), m => m.tt.length);
    if (lz) out.push(lz.tt.length >= lz.tot ? 'lezione finita' : 'lezione, ' + lz.tt.length + ' parti su ' + lz.tot);
    if (fatte) out.push((fatte < tot ? 'quiz a ' + fatte + ' domande su ' + tot : 'quiz finito') + ', ' + ok + ' giuste su ' + fatte);
    if (c) out.push(plurale(c, 'carta vista', 'carte viste'));
    if (r.p.giorni.some(g => g.voci.some(v => v.uid === uid && !v.isRipassoFSRS && Studio.stepFatto(v.k)))) out.push('spuntato da te');
    return { testo: maiuscola(out.join(', ') || 'tempo di studio registrato'), peggio: fatte ? ok / fatte : 2 };
  }

  function apri(p0: PkPianoAI): void {
    const oggi = ymd(new Date()), domani = ymd(piuGiorni(new Date(), 1)), v0 = p0.vincoliAI, f0 = v0.finestreSettimanali[0] || { oraInizio: '15:00', oraFine: '19:00' };
    const tutti: RigaR[] = [p0, ...(Studio.pianiAttivi() as PkPianoAI[]).filter(p => PianiAI.eAI(p) && p.id !== p0.id && p.vincoliAI.dataTarget > oggi)].map(p => ({ p, data: p.vincoliAI.dataTarget, rim: new Set<string>() }));
    const ore0 = v0.giornata ? v0.maxOreGiorno : Math.max(...tutti.map(r => +r.p.vincoliAI.maxOreGiorno || 0));
    const ore = h('input', { type: 'number', min: '0.5', max: '14', step: '0.5', value: String(ore0), inputMode: 'decimal', 'aria-label': 'Ore al giorno' }) as HTMLInputElement;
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
    let fasce = false, livello = false, taglio = 0, ultimo: EsitoR[] = [], base: EsitoR[] = [], scala: { g: number; e: EsitoR[] }[] = [], giri = 0, attesa = 0, visto = false, chiesto = false, aperti = new Set<string>(), occ: Promise<IntervalloOcc[]> | undefined, pronto = Promise.resolve();
    const T = () => Math.min(14, Math.max(.5, Math.round((parseFloat(ore.value) || ore0) * 2) / 2)), fuori = (e: EsitoR[]) => e.reduce((t, x) => t + x.fuori.length, 0);

    function vincoli(r: RigaR, g: number): VincoliPianoAI {
      const v = r.p.vincoliAI, L = +liv.value, mio = livello || r.p === p0, pers = mio ? L === 4 : !!v.personalizzata || T() > 7, c = AdattaPiano.configPer(pers ? 4 : mio ? L : v.livelloIntensita || 2, T());
      const gf = giorni.filter(x => x.checked), fin = fasce && gf.length ? gf.map(x => ({ giornoSettimana: +x.value, oraInizio: da.value || '15:00', oraFine: a.value || '19:00' })) : v.finestreSettimanali;
      return { ...v, quota: undefined, gruppo: undefined, taglio: undefined, giornata: insieme.checked && tutti.length > 1 || undefined, maxOreGiorno: T(), dataTarget: r.data, finestreSettimanali: fin, limiteSera: fasce ? sera.limite() : v.limiteSera,
        giorniFinale: r.data === v.dataTarget ? v.giorniFinale : Pianificatore.giorniFinaleDi(oggi, r.data), livelloIntensita: pers ? c.livello : Pianificatore.applicaGuardRailBiologici(c.livello, prof()).livello, personalizzata: pers || undefined,
        logica: r.p === p0 ? ord.s.value as VincoliPianoAI['logica'] : v.logica, gradino: g || 1, oreFisse: g > 1 || undefined };
    }
    /** Ricalcola tutto: prima senza tagli; se qualcosa resta fuori prova i tagli dentro le ore scritte, dal più leggero al primo che tiene tutto. */
    async function calcola(io: number): Promise<void> {
      await AdattaPiano.pronto(); const rr = righe(), miei = new Set(rr.map(r => r.p.id)), vivo = () => io === giri && esito.isConnected;
      for (const r of rr) r.s = await AdattaPiano.svolto(r.p, r.rim);
      occ ??= PianiAI.dipendenze({ usaAI: false, pid: p0.id }).occupato!(oggi, tutti.reduce((x, r) => r.data > x ? r.data : x, oggi));
      const liberi = (await occ).filter(o => !o.pid || !miei.has(o.pid)), prova = (g: number) => giro(rr, T() * 60, r => vincoli(r, g), liberi);
      const e = await prova(0); if (!vivo()) return;
      const voluto = taglio, prima0 = fuori(ultimo); base = ultimo = e; scala = []; taglio = 0; disegna();
      if (!fuori(e)) return;
      const prima = p0.gradino?.g || 0;
      for (const g of [2, 4, 5, 7, 6]) { if (g !== prima && scala.some(x => !fuori(x.e))) continue; await new Promise(ok => setTimeout(ok)); const x = await prova(g); if (!vivo()) return; scala.push({ g, e: x }); }
      const v = scala.find(x => x.g === voluto); if (v) { taglio = voluto; ultimo = v.e; }   // il taglio scelto resta scelto
      if (fuori(ultimo) > prima0) visto = false;
      disegna();
    }
    function rifai(): void { const io = ++giri; esito.classList.add('ric-attesa'); clearTimeout(attesa); pronto = new Promise(ok => { attesa = setTimeout(() => void calcola(io).catch(e => { if (io === giri) { svuota(esito); esito.append(vuoto('Non riesco a calcolare: ' + (e as Error).message)); } }).finally(() => { if (io === giri) esito.classList.remove('ric-attesa'); ok(); }), 350) as unknown as number; }); }

    const piega = (id: string, t: string, n: number, ...x: Figlio[]) => h('details.og-piega', { 'data-ric': id, open: aperti.has(id), ontoggle: (e: Event) => { const d = e.target as HTMLDetailsElement; d.open ? aperti.add(id) : aperti.delete(id); if (d.open && id === 'fuori') visto = true; } }, h('summary', null, h('span', null, t + ' · ' + n), icona('dx', 18)), x);
    const arg = (t: string, sotto: string, az?: HTMLElement) => h('div.ric-arg', null, h('span', null, h('b', null, t), h('small', null, sotto)), az || null);
    /** I primi 20 e un pulsante per gli altri: con 200 argomenti il foglio resta leggero. */
    function elenco(l: HTMLElement[]): HTMLElement { const box = h('div', null, l.slice(0, 20)); if (l.length > 20) { const b = h('button.btn-testo', { type: 'button', onclick: () => b.replaceWith(...l.slice(20)) }, 'Mostra gli altri ' + (l.length - 20)); box.append(b); } return box; }
    function disegna(): void {
      const e = ultimo, piu = e.length > 1, fatti: [number, HTMLElement][] = [], iniziati: HTMLElement[] = []; let resta = 0, nFatti = 0;
      for (const x of e) for (const u of unita(x.r.p)) {
        const q = (l: number) => x.r.s!.fatti[u.uid + '~L' + l]?.quota || 0, rim = x.r.rim.has(u.uid), via = x.fuori.includes(u), fatto = q(1) >= 1;
        if (fatto) nFatti++; else if (!via) resta++;
        if (!rim && !fatto && ![1, 2, 3, 4].some(q)) continue;
        const w = perche(x.r, u.uid), manca = fatto ? x.n.giorni.reduce((t, g) => t + g.voci.reduce((m, v) => m + (v.uid === u.uid && !v.isRipassoFSRS && !Studio.stepFatto(v.k, x.n) ? v.min || 0 : 0), 0), 0) : 0;
        const el = arg(u.titolo, (piu ? nomeMateria(x.n.vincoliAI.materiaCodice) + '. ' : '') + (rim ? 'Rimesso da fare' : w.testo + (manca ? '. Restano ' + oreIt(manca) : '')),
          h('button.btn-testo', { type: 'button', 'aria-label': (rim ? 'Lascia come fatto: ' : 'Rimetti da fare: ') + u.titolo, onclick: () => { rim ? x.r.rim.delete(u.uid) : x.r.rim.add(u.uid); rifai(); } }, rim ? 'Annulla' : 'Da fare'));
        if (rim) fatti.push([-1, el]); else if (fatto) fatti.push([w.peggio, el]); else iniziati.push(el);
      }
      const nf = fuori(e), num = (n: number, t: string) => h('div', null, h('strong', null, String(n)), h('span', null, t)), servono = e.reduce((t, x) => t + x.ore, 0), hai = e.reduce((t, x) => t + x.disp, 0), h1 = (x: number) => String(Math.round(x)) + ' h', parziale = !nf && e.some(x => / · (Elaborazione|Applicazione|Transfer)/.test(x.n.nota || ''));
      const avvisi = +liv.value === 4 || T() > 7 ? AdattaPiano.guardia(4, T(), prof()).avvisi : [];
      const di = (x: EsitoR) => (x.n.giorni.find(g => g.data === domani)?.voci || []).reduce((t, v) => t + (v.min || 0), 0), tot = e.reduce((t, x) => t + di(x), 0), altri = Math.min(T() * 60, PianiAI.minutiAltriPiani(domani));
      const migliore = scala.length ? scala.reduce((m, x) => fuori(x.e) < fuori(m.e) ? x : m) : null, N = Pianificatore.NOMI_G, primaG = p0.gradino?.g;
      const passo = (x: { g: number; e: EsitoR[] }) => { const k = fuori(x.e), s = x.e.reduce((t, y) => t + y.ore, 0), d = x.e.reduce((t, y) => t + y.disp, 0), cons = x === migliore;
        return h('li', null, h('button.pai-gradino' + (cons ? '.consigliato' : ''), { type: 'button', 'data-stato': k ? 'critico' : 'ottimale', 'data-g': x.g, 'aria-pressed': String(taglio === x.g), onclick: () => { taglio = taglio === x.g ? 0 : x.g; ultimo = taglio ? x.e : base; visto = false; disegna(); } },
          h('span.pai-g-corpo', null, h('span.pai-g-testa', null, h('b', null, N[x.g]), h('span.pai-g-stato', null, [taglio === x.g ? 'Scelto' : cons ? 'Consigliato' : '', primaG === x.g ? 'scelto l’altra volta' : ''].filter(Boolean).join(' · '))),
            h('span.pai-g-ore', null, k ? plurale(k, 'argomento fuori', 'argomenti fuori') + ' · servono ' + h1(s) + ', ne hai ' + h1(d) : 'Ci stanno tutti gli argomenti · ' + h1(s) + ' di studio invece di ' + h1(base.reduce((t, y) => t + y.ore, 0))), h('span.pai-g-tolto', null, TAGLI[x.g])))); };
      const giornata = f0.oraInizio <= '08:00' && f0.oraFine >= '23:00' && T() >= 14;
      svuota(esito); esito.append(...[
        h('section.card', null, h('div.ric-num', null, num(nFatti, 'già fatti'), num(resta, 'restano'), num(nf, 'fuori')),
          h('p.ric-frase', null, h('b', null, nf ? 'Non ci sta tutto. ' : parziale ? 'Le lezioni ci stanno tutte, qualche quiz no. ' : 'Ci sta tutto. '), 'Servono ' + h1(servono) + ', ne hai ' + h1(hai) + ((nf || parziale) && servono <= hai ? ', ma ' + (+liv.value < 4 ? 'l’intensità scelta limita lezioni e quiz di ogni giorno' : 'non entrano tutte prima dell’esame') : '') + '.'), avvisi.map(t => h('p.tenue.piccolo', null, t))),
        h('section.card', null, h('h3.card-titolo', null, piu ? 'La giornata di domani' : 'Il piano'),
          piu && tot ? h('div.ric-quote', { role: 'img', 'aria-label': e.map(x => nomeMateria(x.n.vincoliAI.materiaCodice) + ' ' + oreIt(di(x))).join(', ') }, e.map(x => di(x) ? h('i', { style: { '--c': coloreMateria(x.n.vincoliAI.materiaCodice), flex: String(di(x)) } }) : null)) : null,
          e.map(x => { const cod = x.n.vincoliAI.materiaCodice, d = h('input', { type: 'date', value: x.r.data, min: domani, 'aria-label': 'Data dell’esame, ' + nomeMateria(cod), onchange: () => { if (d.value > oggi) { x.r.data = d.value; occ = undefined; rifai(); } else d.value = x.r.data; } }) as HTMLInputElement;
            return h('label.ric-piano', { style: { '--c': coloreMateria(cod) } }, h('i'), h('span', null, h('b', null, nomeMateria(cod)), h('small', null, 'Esame ', d)), h('span.ric-ore', null, di(x) ? oreIt(di(x)) : h('small', null, 'non domani'), piu || !di(x) ? null : h('small', null, ' domani'))); }),
          altri ? h('div.ric-piano', null, h('i'), h('span', null, h('b', null, 'Altri piani'), h('small', null, 'Corsi e piani a schede: occupano già una parte delle tue ore')), h('span.ric-ore', null, oreIt(altri))) : null),
        nf ? piega('fuori', 'Fuori', nf, elenco(e.flatMap(x => x.fuori.map(u => arg(u.titolo, (piu ? nomeMateria(x.n.vincoliAI.materiaCodice) + ', ' : '') + 'circa ' + oreIt(u.minutiBase * x.r.s!.ritmo)))))) : null,
        scala.length ? h('div.pai-scala', null, h('h3', null, 'Oppure togli qualcosa'), h('p.tenue', null, 'Restando nelle ' + String(T()).replace('.', ',') + ' ore al giorno che hai scritto.'), h('ol.pai-gradini', null, [migliore!, ...scala.filter(x => x !== migliore).sort((x, y) => x.g - y.g)].map(passo)),
          giornata ? null : h('button.btn.neutro', { type: 'button', onclick: () => { ore.value = '14'; liv.value = '4'; livello = fasce = true; da.value = '08:00'; a.value = '23:00'; sera.accendi(); rifai(); } }, 'Alza le ore: dalle 8 alle 23')) : null,
        fatti.length ? piega('fatti', 'Già fatti', nFatti, elenco(fatti.sort((x, y) => x[0] - y[0]).map(x => x[1]))) : null,
        iniziati.length ? piega('iniziati', 'Iniziati, contano per la parte fatta', iniziati.length, elenco(iniziati)) : null].filter(Boolean) as HTMLElement[]);
    }

    async function conferma(): Promise<void> {
      await pronto; const e = ultimo; if (!e.length || esito.classList.contains('ric-attesa')) return;
      const f = esito.querySelector<HTMLDetailsElement>('[data-ric=fuori]');
      if (f && !visto) { f.open = visto = true; f.scrollIntoView({ block: 'center' }); avviso('Guarda che cosa resta fuori, poi conferma.'); return; }
      const senza = !unita(p0).some(u => u.arg); if (senza && ord.s.value !== 'corso' && !chiesto) { chiesto = true; await ord.prima(); if (unita(p0).some(u => u.arg)) { rifai(); return conferma(); } }   // le etichette dell'AI cambiano l'ordine, non i numeri
      // un altro dispositivo ha cambiato un piano mentre l'anteprima era aperta: si rifà il conto, non si copre
      const ora = (r: RigaR) => Studio.pkPiani().find(x => x.id === r.p.id) as PkPianoAI | undefined;
      if (e.some(x => ora(x.r)?.aggiornato !== x.r.p.aggiornato)) { for (const r of tutti) r.p = ora(r) || r.p; avviso('Un piano è cambiato intanto: ho rifatto il conto.'); rifai(); return; }
      const copie = e.map(x => JSON.stringify(x.r.p)), ids = e.flatMap(x => { const pid = x.r.p.id.replace(/^ai-/, ''), di = x.r.p.giorni.flatMap(g => g.voci); return [...x.r.rim].flatMap(u => [1, 2, 3, 4].map(l => 'step-' + x.r.p.vincoliAI.materiaCodice + '~' + pid + '~' + u + '~L' + l).concat(di.filter(v => v.uid === u && !v.isRipassoFSRS).map(v => 'step-' + v.k))); });
      const segni = ids.map(id => JSON.stringify(Stato.prendi('prog-' + id) || null));
      const scrivi = (f: () => void) => Stato.atomico(f).catch(er => { console.warn('Ricalcola', er); });
      await scrivi(() => { for (const id of ids) Studio.segna(id, { fatta: false }); for (const x of e) { if (!taglio && !x.fuori.length && !x.n.nota) { delete x.n.gradino; delete x.n.vincoliAI.gradino; } PianiAI.salvaPiano(x.n); } });
      sh.chiudi(); window.disegna();
      avviso('↻ ' + (e.length > 1 ? e.length + ' piani ricalcolati' : 'Piano ricalcolato') + ' da oggi.', 10000, undefined, [{ testo: 'Annulla', fn: () => void scrivi(() => {
        ids.forEach((id, i) => { const r = JSON.parse(segni[i]) as Rec | null; if (r) void Stato.salva(r); else Stato.elimina('prog-' + id); }); for (const c of copie) PianiAI.salvaPiano(JSON.parse(c)); }).then(() => { window.disegna(); avviso('Piani rimessi com’erano.'); }) }]);
    }
    ore.oninput = () => { const L = +liv.value; if (L !== 4) { let l = L; while (l < 3 && T() > Pianificatore.configLivello(l).oreRealiMax) l++; if (T() > 7) l = 4; if (l !== L) { liv.value = String(l); nota.textContent = 'Per ' + ore.value + ' h al giorno l’intensità passa a «' + AdattaPiano.configPer(l, T()).nome + '».'; } } rifai(); };
    liv.onchange = () => { livello = true; const c = AdattaPiano.configPer(+liv.value, T()).oreRealiMax; if (T() > c) ore.value = String(c); nota.textContent = ''; rifai(); };
    insieme.onchange = rifai; ord.s.addEventListener('change', rifai); for (const x of [...giorni, da, a]) x.addEventListener('change', () => { fasce = true; rifai(); }); sera.el.addEventListener('change', () => { fasce = true; rifai(); });
    const corpo = h('div.ric', { 'data-non-bozza': '' }, h('div.ric-campi', null, h('div.gruppo', null, riga('Ore al giorno', ore), tutti.length > 1 ? riga('Tutti i piani attivi', insieme) : null), nota,
      h('details.pai-indice', null, h('summary', null, 'Avanzate: ordine, giorni, orari, intensità'), h('div.gruppo', null, ord.el, riga('Giorni', h('span', null, giorni.map((c, i) => h('label', { style: { marginRight: '8px' } }, c, maiuscola(GIORNI_BREVI[i]))))), riga('Dalle', da), riga('Alle', a), sera.el, riga('Intensità', liv)), rigaProf)), esito);
    const sh = foglio({ titolo: 'Ricalcola', corpo, etichettaSalva: 'Conferma', salva: () => { void conferma(); return false; }, allaChiusura: () => { giri++; clearTimeout(attesa); } });
    esito.append(scheletro('Conto che cosa hai già fatto')); rifai();
  }
  return { apri, dividi, giro, svolti };
})();
