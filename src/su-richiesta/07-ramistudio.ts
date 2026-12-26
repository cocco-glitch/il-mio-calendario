// 07-ramistudio.ts — N59.4 (26/12/2026): Studio come mappa che si scompone, sul modello della bozza scelta dall'utente. Chunk studio-rami.js, chiesto da rami.js.
// Il tuo piano, poi Materie, Ripassa, Materiali e Crea; dal piano al giorno, dal giorno all'argomento (RamiVoci), dall'argomento ai materiali.
// Solo vista: le viste intere di sempre (piano, statistiche, mazzi) restano, un passo più in basso (ramo «vista»).
const RamiStudio = (() => {
  const { apri, via, metti } = RamiPezzi;
  const { pulito, chiave, nomi, minuti, unisci, materia, bVoce, perOra, indietro, ripassi, MAX } = RamiVoci;
  type V = { v: VocePiano; g: GiornoPiano; p: PkPiano };
  /** Una vista intera di Studio, aperta da qui: «Indietro» riporta al ramo da cui si è partiti. Con «Studio unico» alcune stanno in Progressi: allora il ramo resta quello di prima. */
  const intera = (v: typeof UI.studioVista, o: { piano?: string } = {}) => () => { const p = via(); metti('studio', [...p, 'vista']); vaiStudio(v, o); if (UI.scheda !== 'studio') metti('studio', p); };
  const progressi = (v: typeof UI.progVista) => () => { UI.progVista = v; vai('progressi'); };
  const btn = (t: string, f: () => void, ic?: string, cl = '') => h('button.btn' + cl, { type: 'button', onclick: f }, ic ? icona(ic, 18) : null, t);

  // ---------- Il piano ----------
  /** Il piano di chi studia è l'insieme di quelli in corso: un esame può averne uno per materia. Finiti tutti, restano quelli finiti. */
  const piani = () => { const l = Studio.pianiAttivi(), vivi = l.filter(p => !Studio.esamePassato(p)); return vivi.length ? vivi : l; };
  type Arg = { t: string; m: string; col: string; l: V[]; fatto: boolean };
  let memo = { v: -1, l: [] as Arg[] };
  /** Gli argomenti dei piani in corso: le voci della stessa unità insieme, senza i ripassi, che non finiscono mai. Fatto = fatte tutte le sue attività. */
  function argomenti(): Arg[] {
    if (memo.v === Stato.ver) return memo.l;
    const m = new Map<string, Arg>();
    for (const p of piani()) {
      const tit = new Map(((p as PkPianoAI).unita || []).map(u => [u.uid, u.titolo]));
      for (const g of p.giorni) for (const v of g.voci) {
        if (v.speciale || v.isRipassoFSRS || DIP.test(v.k)) continue;
        const x = { v, g, p }, k = p.id + '|' + (v.uid || v.k), a = m.get(k) || { t: tit.get(v.uid || '') || nomi(x)[0].replace(/ \(\d+\/\d+\)$/, ''), m: materiaUnica(materiaDi(v.k)), col: coloreChiave(v.k), l: [], fatto: true };
        a.l.push(x); a.fatto &&= Studio.stepFatto(v.k, p); m.set(k, a);
      }
    }
    memo = { v: Stato.ver, l: [...m.values()] }; return memo.l;
  }
  const conto = (l: { fatto: boolean }[]): [number, number] => [l.filter(a => a.fatto).length, l.length];
  const su = ([f, t]: [number, number]) => f + ' su ' + t, arg = ([f, t]: [number, number]) => plurale(f, 'argomento', 'argomenti') + ' su ' + t;
  const quando = (d: string) => { const g = daYmd(d), n = giorniA(d); return n ? n === 1 ? 'Domani' : maiuscola(fmt(g, { weekday: 'long', day: 'numeric' })) : 'Oggi'; };
  const cose = (n: number) => plurale(n, 'attività', 'attività');
  type Giorno = { d: string; l: (VoceGiorno & { fatto?: boolean })[]; fare: (VoceGiorno & { fatto?: boolean })[] };
  /** Le attività di studio di un giorno, in ordine d'orario: le stesse di Oggi e del calendario. */
  function giorno(d: string): Giorno {
    const l = perOra<VoceGiorno & { fatto?: boolean }>(d === ymd(oggi()) ? studioDiOggi() : Studio.vociDelGiorno(daYmd(d)).filter(x => eStudio(x.v) && !DIP.test(x.v.k)).map(x => ({ ...x, fatto: x.v.speciale ? undefined : Studio.stepFatto(x.v.k, x.p) })));
    return { d, l, fare: l.filter(x => x.fatto === false) };
  }
  /** I prossimi giorni con qualcosa da fare, da domani; al massimo due settimane avanti. */
  function prossimi(n: number): Giorno[] {
    const out: Giorno[] = []; for (let i = 1; i <= 14 && out.length < n; i++) { const g = giorno(ymd(piuGiorni(oggi(), i))); if (g.l.length) out.push(g); } return out;
  }
  const tempo = (l: V[]) => { const m = l.reduce((t, x) => t + (x.v.min || 0), 0); return m < 60 ? minuti(m) : durata(m); };
  const nomePiano = (p: PkPiano) => pulito(p.titolo).replace(/ entro .*$/, '');
  /** Il nome da mettere in grande: l'esame a cui portano i piani, o il piano se è uno solo. */
  function titolo(): string { const e = esameVicino(), l = piani(); return e && (l.length > 1 || l[0]?.vincoliAI?.dataTarget === e.data) ? e.nome : l.length > 1 ? l.length + ' piani di studio' : nomePiano(l[0]); }
  const manca = () => { const e = esameVicino(), n = e ? giorniA(e.data) : 0; return e ? n ? (n === 1 ? 'manca ' : 'mancano ') + plurale(n, 'giorno', 'giorni') : 'l’esame è oggi' : ''; };
  function bPiano(): Blocco59 {
    const l = piani();
    if (!l.length) { const fermi = Studio.pkPiani().length; return fermi ? { capo: true, k: 'Il tuo piano', t: 'In pausa', s: 'Non compare in Oggi né nel calendario', f: apri('gestisci'), sotto: btn('Riprendi o cambia', apri('gestisci')) }
      : { capo: true, k: 'Il tuo piano', t: 'Ancora da creare', s: 'Dal tuo libro ai giorni di studio, fino all’esame', f: scegliPiano, sotto: btn('Crea piano', scegliPiano, 'piu') }; }
    const c = conto(argomenti()), g = giorno(ymd(oggi())), x = g.fare[0], poi = x ? undefined : prossimi(1)[0], riga = x || poi?.l[0];
    // la riga del giorno: la prossima attività con ora e durata; a giornata finita, il giorno in cui si riprende
    const ora = riga ? h('button.rm-ora', { type: 'button', onclick: x && !x.v.speciale ? apri(chiave(x)) : apri('g|' + (poi?.d || g.d)) }, h('time', null, x ? x.v.ora || 'Oggi' : quando(poi!.d).split(' ')[0]),
      h('span', null, h('small', null, x ? unisci(x.v.ora && 'Oggi', maiuscola(fmt(oggi(), { weekday: 'long', day: 'numeric' })).toLowerCase(), minuti(x.v.min)) : g.l.length ? 'Per oggi hai finito' : 'Oggi è libero'), h('b', null, x ? nomi(x)[0] : cose(poi!.l.length))), icona('dx', 18)) : null;
    return { capo: true, k: 'Il tuo piano', t: titolo(), s: unisci(c[1] && arg(c), manca()), barra: c[1] ? c : undefined, f: apri('piano'), sotto: ora, menu: () => MenuLungo.sezione('studio') };
  }
  function livPiano(): Livello59 | null {
    const l = piani(); if (!l.length) return null;
    const c = conto(argomenti()), g = giorno(ymd(oggi())), x = g.fare[0], poi = prossimi(1)[0], rit = indietro().length;
    return { titolo: titolo(), stato: unisci(c[1] && arg(c), manca()) || 'Il tuo piano', barra: c[1] ? c : undefined, blocchi: [
      { capo: true, k: 'Oggi, ' + fmt(oggi(), { weekday: 'long', day: 'numeric' }), t: g.fare.length ? cose(g.fare.length) + ' da fare' : g.l.length ? 'Tutto fatto' : 'Giorno libero', s: x ? unisci((x.v.ora ? 'Prossima alle ' + x.v.ora : 'Prossima') + ': ' + nomi(x)[0], minuti(x.v.min)) : poi ? 'Si riprende ' + quando(poi.d).toLowerCase() : 'Non c’è altro in programma', pezzi: g.l.filter(y => y.fatto !== undefined).map(y => !!y.fatto), f: apri(g.l.length ? 'g|' + g.d : 'giorni') },
      { k: 'Prossimi giorni', t: poi ? quando(poi.d) : 'Niente', s: poi ? cose(poi.l.length) : 'Il piano finisce qui', f: apri('giorni') },
      rit ? { k: 'Rimaste indietro', t: cose(rit), s: 'Trova un giorno nuovo', stile: 'tratteggio', f: apri('indietro') } : null,
      { k: 'Come vai', t: c[1] ? su(c) : 'Progressi', s: 'Memoria, punti deboli, esami', f: apri('comevai') },
      { k: 'Gestisci', t: 'Cambia il piano', s: 'Ricalcola, pausa, altri piani', f: apri('gestisci') }] };
  }
  /** Un giorno: le attività una per una. I ripassi, se sono tanti, stanno in un blocco solo. */
  function livGiorno(d: string, soloRipassi = false): Livello59 | null {
    const g = giorno(d), rp = g.l.filter(x => x.v.isRipassoFSRS), l = soloRipassi ? rp : g.l; if (!l.length) return null;
    const prima = soloRipassi ? undefined : g.fare[0], uno = !soloRipassi && l.length > MAX && rp.length > 1, q = l.filter(x => x.fatto !== undefined), c = conto(q as { fatto: boolean }[]);
    return { titolo: soloRipassi ? 'Ripassi' : quando(d), stato: unisci(giorniA(d) ? '' : maiuscola(fmt(oggi(), { weekday: 'long', day: 'numeric' })), q.length ? su(c) + (giorniA(d) ? '' : ' fatte') : '', tempo(l)), barra: giorniA(d) || !q.length ? undefined : c, fila: true,
      blocchi: l.flatMap((x): Blocco59[] => x === prima && !giorniA(d) ? [bVoce(x, { capo: true, sotto: btn('Apri l’argomento', apri(chiave(x))) })] : !uno || !rp.includes(x) || x === prima ? [bVoce(x)]
        : x === rp.find(y => y !== prima) ? [{ t: plurale(rp.length, 'ripasso', 'ripassi'), ic: 'ripeti', k: tempo(rp), pezzi: rp.map(y => !!y.fatto), f: apri('gr|' + d) }] : []) };
  }
  function livGiorni(): Livello59 {
    const l = prossimi(MAX);
    return { titolo: 'Prossimi giorni', stato: l.length ? 'Da ' + quando(l[0].d).toLowerCase() + ' a ' + quando(l[l.length - 1].d).toLowerCase() : 'Niente nelle prossime due settimane', fila: true,
      blocchi: [...l.map((g): Blocco59 => ({ t: quando(g.d), s: unisci(cose(g.l.length), [...new Set(g.l.map(materia).filter(Boolean))].slice(0, 3).join(', ')), k: tempo(g.l), f: apri('g|' + g.d) })), { t: 'Tutto il piano', s: 'Giorno per giorno, anche quelli passati', ic: 'cal', stile: 'lieve', f: intera('piano') }] };
  }
  function livComeVai(): Livello59 {
    const c = conto(argomenti()), nuova = studioNuovo(), prep = () => apriPreparazione(piani()[0]);
    return { titolo: 'Come vai', stato: c[1] ? arg(c) : 'Come vai', barra: c[1] ? c : undefined, blocchi: [
      { capo: true, t: 'Come sei messo', s: 'Argomenti coperti, ricordo, che cosa manca', f: prep, sotto: btn('Guarda la preparazione', prep) },
      { ic: 'grafico', t: nuova ? 'Punti deboli' : 'Memoria e numeri', s: nuova ? 'Materia per materia' : 'Ricordo, tempo, punti deboli', f: nuova ? progressi('ora') : intera('statistiche') },
      nuova ? { ic: 'cervello', t: 'Memoria', s: 'Ricordo, tempo, sonno', f: progressi('memoria') } : null,
      { ic: 'bersaglio', t: 'Esami', s: 'Date, esiti, simulazioni', f: intera('esami') }] };
  }
  const fine = (p: PkPiano) => p.giorni.length ? 'Fino al ' + fmt(daYmd(p.giorni[p.giorni.length - 1].data), { day: 'numeric', month: 'long' }) : '';
  /** Che cosa fa ogni azione del piano, in una riga. */
  const COSA: [RegExp, string][] = [[/Ricalcola|Rigenera/, 'Rifà i giorni con quello che hai fatto'], [/Pausa|Nascondi/, 'Sparisce da Oggi finché non lo riprendi'], [/Riprendi|Mostra/, 'Torna in Oggi e nel calendario'], [/Libro/, 'Da dove studi'], [/Programma|copertura/, 'Che cosa è coperto e che cosa manca']];
  /** Le azioni sono quelle di vociPiano (menu «Gestisci»), una per blocco; «Elimina» sta sola, in fondo. Con più piani prima si sceglie quale. */
  function livGestisci(id?: string): Livello59 | null {
    const tutti = Studio.pkPiani(), p = id ? tutti.find(x => x.id === id) : tutti.length === 1 ? tutti[0] : undefined; if (id && !p) return null;
    const nuovo: Blocco59 = { t: 'Crea un piano', s: 'Da un libro, dall’indice o dai corsi', ic: 'piu', stile: 'tratteggio', f: scegliPiano };
    if (!p) return { titolo: 'I tuoi piani', stato: plurale(tutti.length, 'piano', 'piani'), fila: true, blocchi: [...tutti.map((x): Blocco59 => ({ t: nomePiano(x), s: Studio.nascosto(x.id) ? 'In pausa' : fine(x), c: x.vincoliAI ? coloreMateria(x.vincoliAI.materiaCodice) : undefined, k: x.vincoliAI ? nomeMateria(x.vincoliAI.materiaCodice) : '', f: apri('gp|' + x.id) })), nuovo] };
    const v = vociPiano(p).filter(Boolean) as { testo: string; azione: () => void; pericolo?: boolean }[], el = v.find(x => x.pericolo);
    return { titolo: id ? nomePiano(p) : 'Cambia il piano', stato: id ? fine(p) || 'Il tuo piano' : nomePiano(p), fila: true, blocchi: [...v.filter(x => x !== el && !/Crea piano|^Preparazione/.test(x.testo)).map((x): Blocco59 => ({ t: pulito(x.testo).replace('…', ''), s: COSA.find(y => y[0].test(x.testo))?.[1], f: x.azione })), { t: 'Vedi tutto il piano', ic: 'cal', f: intera('piano', { piano: p.id }) }, id ? null : nuovo],
      piedi: el ? btn('Elimina il piano', el.azione, '', '.pericolo') : null };
  }

  // ---------- Materie ----------
  /** Gli argomenti dei corsi a schede che nessun piano ha in calendario. */
  const corsi = (m?: string) => { const gia = new Set(argomenti().flatMap(a => a.l.map(x => x.v.k))); return Studio.pkStep().flatMap(k => k.materie).filter(x => !m || materiaUnica(x.m) === m).flatMap(x => x.sottostep.filter(s => !gia.has(s.k)).map(s => ({ m: materiaUnica(x.m), s, fatto: Studio.stepFatto(s.k) }))); };
  function bMaterie(): Blocco59 { const l = materieStudiate(), c = conto([...argomenti(), ...corsi()]); return { ic: 'studio', t: 'Materie', s: l.length ? unisci(plurale(l.length, 'materia', 'materie'), c[1] && su(c)) : 'Arrivano col primo piano', f: l.length ? apri('materie') : scegliPiano }; }
  function livMaterie(): Livello59 | null {
    const l = materieStudiate(); if (!l.length) return null;
    const x = giorno(ymd(oggi())).fare[0], ad = x && materiaUnica(materiaDi(x.v.k)), ord = [...l.filter(m => m === ad), ...l.filter(m => m !== ad)];
    return { titolo: 'Materie', stato: plurale(l.length, 'materia', 'materie'), blocchi: ord.map((m, i): Blocco59 => { const c = conto([...argomenti().filter(a => a.m === m), ...corsi(m)]);
      return { capo: !i, k: !i && ad ? 'Quella di adesso' : 'Materia', t: nomeMateria(m), s: c[1] ? arg(c) : 'Solo ripassi', barra: c[1] ? c : undefined, c: coloreMateria(m), f: apri('mt|' + m) }; }) };
  }
  function livMateria(m: string, fatti = false): Livello59 | null {
    if (!materieStudiate().includes(m)) return null;
    const l = argomenti().filter(a => a.m === m), co = corsi(m), c = conto([...l, ...co]), prossima = (a: Arg) => a.l.find(x => !Studio.stepFatto(x.v.k, x.p)) || a.l[a.l.length - 1];
    const data = (a: Arg) => { const x = prossima(a); return Studio.dataVoce(x.v, x.g, x.p.id); }, ora = giorno(ymd(oggi())).fare.find(x => materiaUnica(materiaDi(x.v.k)) === m), k = ora && chiave(ora),
      ord = (a: Arg) => a.l.some(x => chiave(x) === k) ? '' : data(a), fare = l.filter(a => !a.fatto).sort((a, b) => ord(a) < ord(b) ? -1 : ord(a) > ord(b) ? 1 : 0), fatte = l.filter(a => a.fatto);
    const riga = (a: Arg, i: number): Blocco59 => { const x = prossima(a), d = data(a), n = conto(a.l.map(y => ({ fatto: Studio.stepFatto(y.v.k, y.p) }))), rit = !a.fatto && giorniA(d) < 0;
      return { t: a.t, c: a.col, ok: a.fatto, stile: a.fatto ? 'fatto' : undefined, s: a.fatto ? 'Fatto' : unisci(rit ? 'rimasto indietro' : ora && a.l.some(y => chiave(y) === k) ? ora.v.ora ? 'alle ' + ora.v.ora : minuti(ora.v.min) : quando(d).toLowerCase(), n[0] && cose(n[0]) + ' su ' + n[1]).replace(/^./, y => y.toUpperCase()), f: apri(chiave(x)), menu: () => MenuLungo.voce(x.v, x.p, x.g), ...(i || a.fatto ? {} : { capo: true, k: a.l.some(y => chiave(y) === k) ? 'Quello di oggi' : 'Il prossimo' }) }; };
    const schede = co.map((y): Blocco59 => ({ t: y.s.titolo, c: coloreMateria(m), s: 'Corso a schede', ok: y.fatto, stile: y.fatto ? 'fatto' : undefined, f: () => { UI.studioSub = y.s.k; disegna(); } }));
    if (fatti) return fatte.length ? { titolo: 'Fatti', c: coloreMateria(m), stato: nomeMateria(m) + ', ' + fatte.length + ' fatti', fila: true, blocchi: fatte.map(riga) } : null;
    return { titolo: nomeMateria(m), c: coloreMateria(m), stato: c[1] ? arg(c) : 'Solo ripassi', barra: c[1] ? c : undefined, fila: true,
      blocchi: [...fare.map(riga), ...schede, fatte.length > 2 && fare.length ? { t: fatte.length + ' argomenti fatti', ok: true, stile: 'fatto', f: apri('mf|' + m) } : null, ...(fatte.length > 2 && fare.length ? [] : fatte.map(riga))],
      piedi: co.length || Studio.pkStep().some(k => k.proprio) ? btn('Corsi a schede', intera('schede'), '', '.neutro') : null };
  }

  // ---------- Ripassa ----------
  const inScadenza = () => { const n = CodaRipasso.conta(), q = QuizRifare.conta(); return unisci(n && plurale(n, 'cosa', 'cose') + ' oggi', q && plurale(q, 'domanda da rifare', 'domande da rifare')); };
  const suMisura = () => void caricaChunk('carte-ripasso.js', () => typeof RipassoCarte !== 'undefined').then(() => RipassoCarte.apri(), (e: Error) => avviso('Il ripasso su misura non si apre: ' + e.message));
  function livRipassa(): Livello59 {
    const r = ripassi(), q = QuizRifare.conta(), n = CodaRipasso.conta();
    return { titolo: 'Ripassa', stato: inScadenza() || 'Niente in scadenza', blocchi: [
      r.length ? { capo: true, k: 'Da ripassare oggi', t: plurale(n, 'cosa', 'cose'), s: minuti(Math.max(1, Math.round(r.reduce((t, e) => t + (e.tutti || e.min), 0)))) + ', prima il più a rischio', f: apri('ripassi'), sotto: btn('Ripassa la prima', () => r[0].apri(), 'play') }
        : { capo: true, t: 'Niente per oggi', s: 'I ripassi tornano da soli, quando servono', f: suMisura, sotto: btn('Ripassa lo stesso', suMisura, 'play', '.neutro') },
      { ic: 'avvertenza', t: 'Da rifare', s: q ? plurale(q, 'domanda', 'domande') : 'Le domande sbagliate', f: intera('errori') }, r.length ? { ic: 'bersaglio', t: 'Su misura', s: 'Scegli quali carte', f: suMisura } : null,
      { ic: 'carte', t: 'Mazzi', s: plurale(Carte.conta().totale, 'carta', 'carte'), f: intera('carte') }] };
  }

  // ---------- Materiali ----------
  /** Lezioni e cose senza argomento le conosce Materiali, nel pezzo di StudioNuovo: finché arriva, il resto si vede già. */
  let guasto = false;
  function materialiTutti(): Materiale[] | null {
    if (typeof Materiali !== 'undefined') return Materiali.tutto().l;
    if (!guasto) caricaChunk('studio-nuovo.js', () => typeof StudioNuovo !== 'undefined').then(disegnaDaDati, () => { guasto = true; disegnaDaDati(); }); return null;
  }
  const appuntiCi = () => studioNuovo() || !(imp().tabNascoste || []).includes('appunti');
  function livMateriali(): Livello59 {
    const na = Appunti.tutti().length, nm = Stato.tutti<Rec>('mappa').filter(m => !m.deleted).length, l = materialiTutti(), lez = l?.filter(m => m.t === 'lez').length, soli = l?.filter(m => !m.u).length, app = () => vai('appunti'), nq = CreaQuiz.tutti().length;
    return { titolo: 'Materiali', stato: 'Tutto quello che hai creato', blocchi: [
      appuntiCi() ? { capo: true, t: 'Appunti e mappe', s: na + nm ? unisci(na && plurale(na, 'appunto', 'appunti'), nm && plurale(nm, 'mappa', 'mappe')) : 'Scrivi il primo', f: app, menu: () => MenuLungo.sezione('appunti'), sotto: h('div.rm-due', null, btn('Apri', app, 'appunti'), btn('Nuovo', () => { app(); apriAppunto(); }, '', '.neutro')) } : null,
      { ic: 'quiz', t: 'I miei quiz', s: nq ? plurale(nq, 'quiz', 'quiz') : 'Nessuno, per ora', f: () => CreaQuiz.elenco() }, { ic: 'carte', t: 'Mazzi', s: plurale(Carte.conta().totale, 'carta', 'carte'), f: intera('carte') },
      lez ? { ic: 'ai', t: 'Lezioni', s: plurale(lez, 'lezione', 'lezioni'), f: apri('t|lez') } : null, soli ? { ic: 'cartella', t: 'Senza argomento', s: plurale(soli, 'cosa', 'cose'), f: apri('t|') } : null,
      Studio.pkStep().length ? { ic: 'libro', t: 'Corsi a schede', s: plurale(Studio.pkStep().length, 'corso', 'corsi'), f: intera('schede') } : null] };
  }
  /** Le lezioni, o ciò che non ha un argomento: i più recenti prima. */
  function livElenco(t: string): Livello59 | null {
    const l = materialiTutti()?.filter(m => t ? m.t === t : !m.u); if (!l?.length) return null;
    return { titolo: t ? 'Lezioni' : 'Senza argomento', stato: t ? plurale(l.length, 'lezione', 'lezioni') : plurale(l.length, 'cosa', 'cose') + ' fuori dal piano', fila: true, blocchi: l.slice(0, 30).map(m => ({ t: m.tit, s: maiuscola(m.sotto.replace(/ · /g, ', ')), ic: { lez: 'ai', quiz: 'quiz', carte: 'carte', app: m.mappa ? 'mappa' : 'appunti' }[m.t], f: () => StudioNuovo.apri(m), menu: () => StudioNuovo.menu(m) })),
      piedi: l.length > 30 ? h('p.tenue.piccolo', null, 'Le altre ' + (l.length - 30) + ' si trovano con Cerca') : null };
  }

  // ---------- Crea ----------
  function livCrea(): Livello59 {
    const c = (cosa: CosaCrea, ic: string, t: string, s: string): Blocco59 => ({ ic, t, s, f: () => apriCrea(cosa) });
    return { titolo: 'Crea', stato: 'Che cosa ti serve?', blocchi: [{ ...c('quiz', '', 'Quiz', 'Domande dai tuoi libri o dal piano'), capo: true, sotto: btn('Crea un quiz', () => apriCrea('quiz'), 'piu') }, c('carte', 'carte', 'Flashcard', 'Domanda e risposta'), c('appunti', 'appunti', 'Appunto', 'Scritto o a mano'), c('mappe', 'mappa', 'Mappa', 'Concetti e legami'),
      { ic: 'ai', t: 'Lezione', s: 'Scegli l’argomento', f: materieStudiate().length ? apri('materie') : () => vai('biblioteca') }],
      piedi: tendina('Altre azioni', () => [{ testo: 'Crea un piano', azione: scegliPiano }, { testo: 'Nuovo mazzo', azione: () => apriCrea('carte') }, { testo: 'Nuovo corso a schede', azione: () => editorCorso() }, { testo: 'Importa flashcard', azione: () => void importaCarte() }, { testo: 'Importa appunti', azione: () => void importaAppunti() }, { testo: 'Sposta quiz importati', azione: () => conImportaQuiz(() => ImportaQuiz.gestisci()) }, { testo: 'Centro di creazione', azione: () => conCrea(() => Crea.avanzati()) }], 'Altre cose da creare o importare') };
  }

  const radice = (): Livello59 => { const e = esameVicino(), n = e ? giorniA(e.data) : 0; cercaPacchetti();
    return { titolo: 'Studio', stato: e ? n ? plurale(n, 'giorno', 'giorni') + ' all’esame' : 'L’esame è oggi' : 'Il tuo studio', blocchi: [bPiano(), bMaterie(), { ic: 'carte', t: 'Ripassa', s: inScadenza() || 'Niente in scadenza', f: apri('ripassa') }, { ic: 'appunti', t: 'Materiali', s: appuntiCi() ? 'Appunti, quiz, mazzi' : 'Quiz, mazzi, lezioni', f: apri('materiali'), menu: appuntiCi() ? () => MenuLungo.sezione('appunti') : undefined }, { ic: 'piu', t: 'Crea', s: 'Quiz, carte, mappa', f: apri('crea') }] }; };
  const LIVELLI: Record<string, () => Livello59 | null> = { piano: livPiano, giorni: livGiorni, comevai: livComeVai, gestisci: () => livGestisci(), materie: livMaterie, ripassa: livRipassa, materiali: livMateriali, crea: livCrea };
  const CON: Record<string, (x: string) => Livello59 | null> = { g: x => livGiorno(x), gr: x => livGiorno(x, true), gp: livGestisci, mt: x => livMateria(x), mf: x => livMateria(x, true), t: livElenco };
  return { nome: 'Studio', vuota: () => false, radice, livello: (id: string): Livello59 | null => { const i = id.indexOf('|'); return RamiVoci.livello(id) || (i < 0 ? LIVELLI[id]?.() : CON[id.slice(0, i)]?.(id.slice(i + 1))) || null; } };
})();
