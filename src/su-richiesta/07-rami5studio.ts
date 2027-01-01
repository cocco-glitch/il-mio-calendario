// 07-rami5studio.ts — N59.4 (26/12/2026): Studio come mappa che si scompone, sul modello della bozza scelta dall'utente. Chunk studio-rami.js, chiesto da rami.js.
// Il tuo piano, poi Materie, Ripassa, Materiali e Crea; dal piano al giorno, dal giorno all'argomento (RamiVoci), dall'argomento ai materiali.
// Solo vista: le viste intere di sempre (piano, statistiche, mazzi) restano, un passo più in basso (ramo «vista»).
const RamiStudio = (() => {
  const { apri, via, metti } = RamiPezzi;
  const { pulito, se, chiave, minuti, unisci, indietro, ripassi } = RamiVoci;
  const { giorno, piani, argomenti, conto, avanti, su, arg, nomePiano, quando, attivita: cose } = RamiGiorno;
  type Arg = ReturnType<typeof argomenti>[number];
  /** Una vista intera di Studio, aperta da qui: «Indietro» riporta al ramo da cui si è partiti. Con «Studio unico» alcune stanno in Progressi: allora il ramo resta quello di prima. */
  const intera = (v: typeof UI.studioVista, o: { piano?: string } = {}) => () => { const p = via(); metti('studio', [...p, 'vista']); vaiStudio(v, o); if (UI.scheda !== 'studio') metti('studio', p); };
  const progressi = (v: typeof UI.progVista) => () => { UI.progVista = v; vai('progressi'); };
  const btn = (t: string, f: () => void, ic?: string, cl = '') => h('button.btn' + cl, { type: 'button', onclick: f }, ic ? icona(ic, 18) : null, t);

  // ---------- Avvisi del piano ----------
  /** Ciò che la pagina «Piano» di oggi mostra da sola, con gli stessi testi e pulsanti: li fanno PianiAI e righelloPiano, qui si raccolgono. Studio e «Il piano» leggono questa.
   *  27/12: la pagina intera era finita in fondo a «Gestisci» e gli avvisi con lei. Tabella: docs/scouting/un-solo-cervello/26-avvisi.md. Prova: avvisi_rami.py */
  function avvisi() {
    const ai = Studio.pianiAttivi().filter(p => PianiAI.eAI(p) && !Studio.esamePassato(p)), scelto = pianoScelto(), primo = ai.find(p => p === scelto) || ai[0];
    const note = (p: PkPiano, carico: boolean) => [...(PianiAI.bottoni(p)?.querySelectorAll<HTMLElement>('.pai-carico') || [])].filter(e => !!e.querySelector('.chips') === carico);
    const col = (p: PkPiano, e: HTMLElement) => { if (ai[1]) e.prepend(h('small.tenue', null, nomePiano(p))); return e; };
    const cari = primo ? note(primo, true) : [], fuori = ai.filter(p => p.nota), passati = Studio.pianiAttivi().filter(Studio.esamePassato).map(p => ({ p, t: righelloPiano(p).querySelector('.righello-stato > span')!.textContent! })).filter(x => /non fatti/.test(x.t));
    let att = 0, sim = 0; for (const p of fuori) { const n = /calendario \((\d+)\)/.exec(p.nota!); n ? att += +n[1] : sim++; }
    return { pdf: ai.flatMap(p => note(p, false).map(e => col(p, e))), giorni: [...fuori.map(p => col(p, h('div.pai-carico', { role: 'note' }, h('p', null, p.nota)))), ...cari], passati,
      /** gli stessi, in due parole, per la riga di Studio che ci porta */
      breve: unisci(cari[0] && plurale(PianiAI.carico().giorni.length, 'giorno pesante', 'giorni pesanti'), att && att + ' attività fuori calendario', sim && (sim > 1 ? sim + ' simulazioni' : 'simulazione') + ' senza posto', !ai.length && passati[0]?.t) };
  }
  const colonna = (...x: (HTMLElement | null)[]) => { const l = x.filter(Boolean) as HTMLElement[]; for (const b of l.flatMap(e => [...e.querySelectorAll('button')])) b.style.minHeight = '44px'; return l.length ? h('div.rm-avv', { style: { display: 'grid', gap: '8px' } }, l) : null; };

  // ---------- Il piano ----------
  const nomeCorto = (n: number) => n === 1 ? 'Il piano' : 'I tuoi piani';
  /** Il nome da mettere in grande: l'esame a cui portano i piani, o il piano se è uno solo. */
  function titolo(): string { const e = esameVicino(), l = piani(); return e && (l.length > 1 || l[0]?.vincoliAI?.dataTarget === e.data) ? e.nome : l.length > 1 ? l.length + ' piani attivi' : nomePiano(l[0]); }
  const manca = () => { const e = esameVicino(), n = e ? giorniA(e.data) : 0; return e ? n ? (n === 1 ? 'manca ' : 'mancano ') + plurale(n, 'giorno', 'giorni') : 'l’esame è oggi' : ''; };
  const ricalcoli = () => piani().flatMap(p => { const v = vociPiano(p).find(y => y && /Ricalcola|Rigenera/.test(y.testo)); return v ? [{ p, f: v.azione }] : []; });
  /** N93: la scelta a mano; `ora` = in evidenza: esame entro 14 giorni e attività rimaste indietro. Non si guarda se alla nascita ci stava tutto: chi resta indietro dopo perdeva l'invito (D, 01/01); uno di troppo è innocuo. */
  function aMano(ora?: boolean): (() => void) | null { const p = piani().find((x): x is PkPianoAI => PianiAI.eAI(x) && !Studio.esamePassato(x)); return !p || ora && !(indietro().length && giorniA(p.vincoliAI.dataTarget) < 15) ? null : () => PianiAI.adatta(A => A.modifica(p, true)); }
  /** Le pagine di Progressi, a un tocco: «Punti deboli» era a quattro tocchi, qui è a tre (B, 26/12). */
  const pagine = () => h('div.rm-tre', null, studioNuovo() ? [btn('Punti deboli', progressi('ora'), '', '.neutro'), btn('Memoria', progressi('memoria'), '', '.neutro')] : [btn('Preparazione', () => apriPreparazione(piani()[0]), '', '.neutro'), btn('Memoria', intera('statistiche'), '', '.neutro')], btn('Esami', intera('esami'), '', '.neutro'));
  /** «Il piano»: a che punto è, poi tutti i giorni, i progressi, le modifiche. Con più piani, ognuno col suo avanzamento. */
  function livPiano(): Livello59 | null {
    const l = piani(); if (!l.length) return null; const c = conto(argomenti()), rit = indietro().length, r = ricalcoli(), av = avvisi(), fermi = Studio.pkPiani().filter(p => Studio.nascosto(p.id)), mano = aMano();
    return { titolo: nomeCorto(l.length), stato: h('span.rm-ti', null, titolo(), h('small', null, unisci(c[1] && arg(c), manca()) || 'In corso')), barra: c[1] ? c : undefined, avviso: colonna(...av.pdf, ...av.giorni),
      blocchi: [{ capo: true, t: 'Progressi', s: avanti(l).join(' attività su '), f: apri('comevai'), sotto: pagine() },
      ...(l.length > 1 ? l.map((p): Blocco59 => { const q = conto(argomenti().filter(a => a.l[0].p.id === p.id)); return { t: nomePiano(p), k: p.vincoliAI ? nomeMateria(p.vincoliAI.materiaCodice) : undefined, c: p.vincoliAI ? coloreMateria(p.vincoliAI.materiaCodice) : undefined, s: q[1] ? arg(q) : fine(p), barra: q[1] ? q : undefined, f: apri('gp|' + p.id) }; }) : []),
      { ic: 'cal', t: 'Tutto il piano', s: 'Ogni giorno, ' + (fine(l.slice().sort((a, b) => ultimo(a) < ultimo(b) ? 1 : -1)[0]) || 'dal primo all’ultimo').toLowerCase(), f: apri('tutto') },
      ...av.passati.map(({ p, t }): Blocco59 => ({ ic: 'avvertenza', t, s: nomePiano(p), f: apri('gp|' + p.id) })),
      { ic: 'matita', t: 'Gestisci', s: fermi.length ? 'In pausa: ' + fermi.map(nomePiano).join(', ') : 'Libro e pagine, pausa, altri piani', f: apri('gestisci') },
      r.length ? { ic: 'ripeti', t: 'Ricalcola', s: rit ? 'Rimette in calendario ' + (rit === 1 ? 'quella indietro' : 'le ' + rit + ' indietro') : 'Rifà i giorni con quello che hai fatto', f: r.length === 1 ? r[0].f : apri('ricalcola') } : null, mano ? { ic: 'task', t: 'Scegli tu gli argomenti', s: 'Che cosa resta nel piano', f: mano } : null] };
  }
  const livRicalcola = (): Livello59 | null => { const r = ricalcoli(); return r.length ? { titolo: 'Ricalcola', stato: 'Quale piano?', fila: true, blocchi: r.map(({ p, f }) => ({ t: nomePiano(p), s: fine(p), c: p.vincoliAI ? coloreMateria(p.vincoliAI.materiaCodice) : undefined, f })) } : null; };
  function livComeVai(): Livello59 {
    const c = conto(argomenti()), nuova = studioNuovo(), prep = () => apriPreparazione(piani()[0]);
    return { titolo: 'Progressi', stato: c[1] ? arg(c) : 'Come vai', barra: c[1] ? c : undefined, blocchi: [
      { capo: true, t: 'Come sei messo', s: 'Argomenti coperti, ricordo, che cosa manca', f: prep, sotto: btn('Guarda la preparazione', prep) },
      { ic: 'grafico', t: nuova ? 'Punti deboli' : 'Memoria e numeri', s: nuova ? 'Materia per materia' : 'Ricordo, tempo, punti deboli', f: nuova ? progressi('ora') : intera('statistiche') },
      nuova ? { ic: 'cervello', t: 'Memoria', s: 'Ricordo, tempo, sonno', f: progressi('memoria') } : null,
      { ic: 'bersaglio', t: 'Esami', s: 'Date, esiti, simulazioni', f: intera('esami') }] };
  }
  const ultimo = (p: PkPiano) => p.giorni[p.giorni.length - 1]?.data || '';
  const fine = (p: PkPiano) => p.giorni.length ? 'Fino al ' + fmt(daYmd(p.giorni[p.giorni.length - 1].data), { day: 'numeric', month: 'long' }) : '';
  /** Che cosa fa ogni azione del piano, in una riga. */
  const COSA: [RegExp, string][] = [[/Ricalcola|Rigenera/, 'Rifà i giorni con quello che hai fatto'], [/Pausa|Nascondi/, 'Sparisce da Oggi finché non lo riprendi'], [/Riprendi|Mostra/, 'Torna in Oggi e nel calendario'], [/Libro/, 'Da dove studi'], [/Programma|copertura/, 'Che cosa è coperto e che cosa manca']];
  /** Le azioni sono quelle di vociPiano (menu «Gestisci»), una per blocco; «Elimina» sta sola, in fondo. Con più piani prima si sceglie quale. */
  function livGestisci(id?: string): Livello59 | null {
    const tutti = Studio.pkPiani(), p = id ? tutti.find(x => x.id === id) : tutti.length === 1 ? tutti[0] : undefined; if (id && !p) return null;
    const nuovo: Blocco59 = { t: 'Crea un piano', s: 'Da un libro, dall’indice o dai corsi', ic: 'piu', stile: 'tratteggio', f: scegliPiano };
    if (!p) return { titolo: 'I tuoi piani', stato: plurale(tutti.length, 'piano', 'piani'), fila: true, blocchi: [...tutti.map((x): Blocco59 => ({ t: nomePiano(x), s: Studio.nascosto(x.id) ? 'In pausa' : fine(x), c: x.vincoliAI ? coloreMateria(x.vincoliAI.materiaCodice) : undefined, k: x.vincoliAI ? nomeMateria(x.vincoliAI.materiaCodice) : '', f: apri('gp|' + x.id) })), nuovo] };
    const v = vociPiano(p).filter(Boolean) as { testo: string; azione: () => void; pericolo?: boolean }[], el = v.find(x => x.pericolo);
    return { titolo: id ? nomePiano(p) : 'Cambia il piano', stato: id ? fine(p) || 'Il tuo piano' : nomePiano(p), fila: true,
      blocchi: [...v.filter(x => x !== el && !/Crea piano|^Preparazione/.test(x.testo)).map((x): Blocco59 => ({ t: pulito(x.testo).replace('…', ''), s: COSA.find(y => y[0].test(x.testo))?.[1], f: x.azione })), { t: 'Vedi tutto il piano', ic: 'cal', f: intera('piano', { piano: p.id }) }, id ? null : nuovo],
      piedi: el ? btn('Elimina il piano', el.azione, '', '.pericolo') : null };
  }

  // ---------- Materie ----------
  const fuori = (m: string) => fuoriPiano(...Studio.pianiAttivi().filter(p => materiaUnica((p as PkPianoAI).vincoliAI?.materiaCodice || '') === m));
  /** Gli argomenti dei corsi a schede che nessun piano ha in calendario. */
  const corsi = (m?: string) => { const gia = new Set(argomenti().flatMap(a => a.l.map(x => x.v.k))); return Studio.pkStep().flatMap(k => k.materie).filter(x => !m || materiaUnica(x.m) === m).flatMap(x => x.sottostep.filter(s => !gia.has(s.k)).map(s => ({ m: materiaUnica(x.m), s, fatto: Studio.stepFatto(s.k) }))); };
  function bMaterie(): Blocco59 { const l = materieStudiate(), c = conto([...argomenti(), ...corsi()]); return { ic: 'studio', t: 'Materie', s: l.length ? unisci(plurale(l.length, 'materia', 'materie'), c[1] && su(c)) : 'Arrivano col primo piano', f: l.length ? apri('materie') : scegliPiano }; }
  function livMaterie(): Livello59 | null {
    const l = materieStudiate(); if (!l.length) return null;
    const x = giorno(ymd(oggi())).fare[0], ad = x && materiaUnica(materiaDi(x.v.k)), ord = [...l.filter(m => m === ad), ...l.filter(m => m !== ad)];
    return { titolo: 'Materie', stato: plurale(l.length, 'materia', 'materie'), blocchi: ord.map((m, i): Blocco59 => { const c = conto([...argomenti().filter(a => a.m === m), ...corsi(m)]);
      return { capo: !i, k: !i && ad ? 'Quella di adesso' : 'Materia', t: nomeMateria(m), s: unisci(c[1] ? arg(c) : 'Solo ripassi', fuori(m)), barra: c[1] ? c : undefined, c: coloreMateria(m), f: apri('mt|' + m) }; }) };
  }
  function livMateria(m: string, fatti = false): Livello59 | null {
    if (!materieStudiate().includes(m)) return null;
    const l = argomenti().filter(a => a.m === m), co = corsi(m), c = conto([...l, ...co]), prossima = (a: Arg) => a.l.find(x => !Studio.stepFatto(x.v.k, x.p)) || a.l[a.l.length - 1];
    const data = (a: Arg) => { const x = prossima(a); return Studio.dataVoce(x.v, x.g, x.p.id); }, ora = giorno(ymd(oggi())).fare.find(x => materiaUnica(materiaDi(x.v.k)) === m), k = ora && chiave(ora),
      ord = (a: Arg) => a.l.some(x => chiave(x) === k) ? '' : data(a), fare = l.filter(a => !a.fatto).sort((a, b) => ord(a) < ord(b) ? -1 : ord(a) > ord(b) ? 1 : 0), fatte = l.filter(a => a.fatto);
    const riga = (a: Arg, i: number): Blocco59 => { const x = prossima(a), d = data(a), n = conto(a.l.map(y => ({ fatto: Studio.stepFatto(y.v.k, y.p) }))), rit = !a.fatto && giorniA(d) < 0;
      return { t: a.t, c: a.col, ok: a.fatto, stile: a.fatto ? 'fatto' : undefined, s: a.fatto ? 'Fatto' : unisci(rit ? 'rimasto indietro' : ora && a.l.some(y => chiave(y) === k) ? ora.v.ora ? 'alle ' + ora.v.ora : minuti(ora.v.min) : quando(d).toLowerCase(), n[0] && cose(n[0]) + ' su ' + n[1]).replace(/^./, y => y.toUpperCase()),
        f: apri(chiave(x)), menu: () => MenuLungo.voce(x.v, x.p, x.g), ...(i || a.fatto ? {} : { capo: true, k: a.l.some(y => chiave(y) === k) ? 'Quello di oggi' : 'Il prossimo' }) }; };
    const schede = co.map((y): Blocco59 => ({ t: pulito(y.s.titolo), c: coloreMateria(m), s: 'Corso a schede', ok: y.fatto, stile: y.fatto ? 'fatto' : undefined, f: () => { UI.studioSub = y.s.k; disegna(); } }));
    if (fatti) return fatte.length ? { titolo: 'Fatti', c: coloreMateria(m), stato: nomeMateria(m) + ', ' + fatte.length + ' fatti', fila: true, blocchi: fatte.map(riga) } : null;
    return { titolo: nomeMateria(m), c: coloreMateria(m), stato: unisci(c[1] ? arg(c) : 'Solo ripassi', fuori(m)), barra: c[1] ? c : undefined, fila: true,
      blocchi: [...fare.map(riga), ...schede, fatte.length > 2 && fare.length ? { t: fatte.length + ' argomenti fatti', ok: true, stile: 'fatto', f: apri('mf|' + m) } : null, ...(fatte.length > 2 && fare.length ? [] : fatte.map(riga))],
      piedi: co.length || Studio.pkStep().some(k => k.proprio) ? btn('Corsi a schede', intera('schede'), '', '.neutro') : null };
  }

  // ---------- Ripassa ----------
  const inScadenza = () => { const n = CodaRipasso.conta(), q = QuizRifare.conta(); return unisci(n && plurale(n, 'cosa', 'cose') + ' oggi', q && plurale(q, 'domanda da rifare', 'domande da rifare')); };
  const suMisura = () => void caricaChunk('carte-ripasso.js', () => typeof RipassoCarte !== 'undefined').then(() => RipassoCarte.apri(), (e: Error) => avviso('Il ripasso su misura non si apre: ' + e.message));
  function livRipassa(): Livello59 {
    const r = ripassi(), q = QuizRifare.conta(), n = CodaRipasso.conta(), orf = MazziPiani.orfani().length;
    // le carte tolte per errore si rimettono entro 30 giorni: la riga di Flashcard sta anche qui, senza cercarla fra i mazzi (27/12)
    const tolte = [...Stato.rec.values()].some(x => { const c = x as Carta; return c.type === 'carta' && c.deleted && c.f && !c.verso && !c.esito; }) ? rigaDa(caricaChunk('studio-verifica.js', () => typeof ImportaCarte !== 'undefined').then(() => ImportaCarte.rigaTolte())) : null;
    return { titolo: 'Ripassa', stato: inScadenza() || 'Niente in scadenza', avviso: tolte, blocchi: [
      r.length ? { capo: true, k: 'Da ripassare oggi', t: plurale(n, 'cosa', 'cose'), s: minuti(Math.max(1, Math.round(r.reduce((t, e) => t + (e.tutti || e.min), 0)))) + ', prima il più a rischio', f: apri('ripassi'), sotto: btn('Ripassa la prima', () => r[0].apri(), 'play') }
        : { capo: true, t: 'Niente per oggi', s: 'I ripassi tornano da soli, quando servono', f: suMisura, sotto: btn('Ripassa lo stesso', suMisura, 'play', '.neutro') },
      { ic: 'avvertenza', t: 'Da rifare', s: q ? plurale(q, 'domanda', 'domande') : 'Le domande sbagliate', f: intera('errori') }, r.length ? { ic: 'bersaglio', t: 'Su misura', s: 'Scegli quali carte', f: suMisura } : null,
      { ic: 'carte', t: 'Mazzi', s: orf ? plurale(orf, 'mazzo di un piano eliminato', 'mazzi di piani eliminati') : plurale(Carte.conta().totale, 'carta', 'carte'), f: intera('carte') }] };
  }

  // ---------- Materiali ----------
  /** Lezioni e cose senza argomento le conosce Materiali, nel pezzo di StudioNuovo: finché arriva, il resto si vede già. */
  let guasto = false;
  function materialiTutti(): Materiale[] | null {
    if (typeof Materiali !== 'undefined') return se(() => Materiali.tutto().l, []);
    if (!guasto) caricaChunk('studio-nuovo.js', () => typeof StudioNuovo !== 'undefined').then(disegnaDaDati, () => { guasto = true; disegnaDaDati(); }); return null;
  }
  const appuntiCi = () => studioNuovo() || !(imp().tabNascoste || []).includes('appunti');
  function livMateriali(): Livello59 {
    const na = Appunti.tutti().length, nm = Stato.tutti<Rec>('mappa').filter(m => !m.deleted).length, l = materialiTutti(), lez = l?.filter(m => m.t === 'lez').length, soli = l?.filter(m => !m.u).length, app = () => vai('appunti'), nq = CreaQuiz.tutti().length;
    const np = AIGen.proposte().length;
    return { titolo: 'Materiali', stato: 'Tutto quello che hai creato', blocchi: [
      appuntiCi() ? { capo: true, t: 'Appunti e mappe', s: na + nm ? unisci(na && plurale(na, 'appunto', 'appunti'), nm && plurale(nm, 'mappa', 'mappe')) : 'Scrivi il primo', f: app, menu: () => MenuLungo.sezione('appunti'), sotto: h('div.rm-due', null, btn('Apri', app, 'appunti'), btn('Nuovo', () => { app(); apriAppunto(); }, '', '.neutro')) } : null,
      { ic: 'quiz', t: 'I miei quiz', s: nq ? plurale(nq, 'quiz', 'quiz') : 'Nessuno, per ora', f: () => CreaQuiz.elenco() },
      np ? { ic: 'ai', t: plurale(np, 'domanda', 'domande') + ' da approvare', s: 'Scritte dall’AI, non ancora usate', f: () => void AIGen.coda() } : null, { ic: 'carte', t: 'Mazzi', s: plurale(Carte.conta().totale, 'carta', 'carte'), f: intera('carte') },
      lez ? { ic: 'ai', t: 'Lezioni', s: plurale(lez, 'lezione', 'lezioni'), f: apri('t|lez') } : null, soli ? { ic: 'cartella', t: 'Senza argomento', s: plurale(soli, 'cosa', 'cose'), f: apri('t|') } : null,
      Studio.pkStep().length ? { ic: 'libro', t: 'Corsi a schede', s: plurale(Studio.pkStep().length, 'corso', 'corsi'), f: intera('schede') } : null] };
  }
  /** Le lezioni, o ciò che non ha un argomento: i più recenti prima. */
  function livElenco(t: string): Livello59 | null {
    if (typeof StudioNuovo === 'undefined') return null;
    const l = materialiTutti()?.filter(m => t ? m.t === t : !m.u); if (!l?.length) return null;
    return { titolo: t ? 'Lezioni' : 'Senza argomento', stato: t ? plurale(l.length, 'lezione', 'lezioni') : plurale(l.length, 'cosa', 'cose') + ' fuori dal piano', fila: true,
      blocchi: l.slice(0, 30).map(m => ({ t: m.tit, s: maiuscola(m.sotto.replace(/ · /g, ', ')), ic: { lez: 'ai', quiz: 'quiz', carte: 'carte', app: m.mappa ? 'mappa' : 'appunti' }[m.t], f: () => StudioNuovo.apri(m), menu: () => StudioNuovo.menu(m) })),
      piedi: l.length > 30 ? h('p.tenue.piccolo', null, 'Le altre ' + (l.length - 30) + ' si trovano con Cerca') : null };
  }

  // ---------- Crea ----------
  function livCrea(): Livello59 {
    const c = (cosa: CosaCrea, ic: string, t: string, s: string): Blocco59 => ({ ic, t, s, f: () => apriCrea(cosa) });
    return { titolo: 'Crea', stato: 'Che cosa ti serve?', blocchi: [{ ...c('quiz', '', 'Quiz', 'Domande dai tuoi libri o dal piano'), capo: true, sotto: btn('Crea un quiz', () => apriCrea('quiz'), 'piu') }, c('carte', 'carte', 'Flashcard', 'Domanda e risposta'), c('appunti', 'appunti', 'Appunto', 'Scritto o a mano'), c('mappe', 'mappa', 'Mappa', 'Concetti e legami'),
      { ic: 'ai', t: 'Lezione', s: 'Scegli l’argomento', f: materieStudiate().length ? apri('materie') : () => vai('biblioteca') }],
      piedi: tendina('Altre azioni', () => [{ testo: 'Crea un piano', azione: scegliPiano }, { testo: 'Nuovo mazzo', azione: () => apriCrea('carte') }, { testo: 'Nuovo corso a schede', azione: () => editorCorso() }, { testo: 'Importa flashcard', azione: () => void importaCarte() },
        { testo: 'Importa appunti', azione: () => void importaAppunti() }, { testo: 'Sposta quiz importati', azione: () => conImportaQuiz(() => ImportaQuiz.gestisci()) }, { testo: 'Centro di creazione', azione: () => conCrea(() => Crea.avanzati()) }], 'Altre cose da creare o importare') };
  }

  /** Le quattro strade di Studio, sotto la mappa del giorno. */
  function radici(): HTMLElement {
    const n = CodaRipasso.conta(), b = (ic: string, t: string, f: () => void, menu?: () => (VoceLungo | null)[], a = '') => { const e = h('button', { type: 'button', onclick: f, 'aria-label': a || null }, h('span.tab-ico', null, icona(ic), a ? h('span.badge', null, String(n)) : null), t); return menu ? lungo(e, menu, t) : e; };
    return h('div.rm-radici', null, b('studio', 'Materie', materieStudiate().length ? apri('materie') : scegliPiano), b('carte', 'Ripassa', apri('ripassa'), undefined, n ? 'Ripassa, ' + plurale(n, 'cosa', 'cose') + ' oggi' : ''), b('appunti', 'Materiali', apri('materiali'), appuntiCi() ? () => MenuLungo.sezione('appunti') : undefined), b('piu', 'Crea', apri('crea')));
  }
  /** Con un piano, il giorno; senza, da dove cominciare. */
  function radice(): Livello59 {
    cercaPacchetti();
    if (piani().length) {
      const a = avvisi(), mano = aMano(true), rg = (ic: string, t: string, s: string, f: () => void) => h('button.rm-rg.ind', { type: 'button', onclick: f }, icona(ic, 20), h('span', null, h('b', null, t), h('small', null, s)), icona('dx', 18));
      return RamiGiorno.livello({ titolo: 'Studio', sempre: [radici()], avviso: (lato, t = avvisoTolti()) => colonna(t, ...a.pdf, a.breve ? rg('avvertenza', 'Da guardare nel piano', a.breve, apri('piano')) : null,
        // con la scala accanto il pulsante pieno è uno solo, il prossimo passo dell'argomento (G e B, 1/1); con l'avviso in cima la scelta è già lì
        t || !mano ? null : lato ? rg('task', 'Scegli tu gli argomenti', 'Che cosa resta nel piano', mano) : btn('Scegli tu gli argomenti', mano)) });
    }
    const fermi = Studio.pkPiani().length;
    return { titolo: 'Studio', stato: 'Il tuo studio', avviso: fermi ? null : avvisoDatiLocali(), blocchi: [fermi ? { capo: true, k: 'Il tuo piano', t: 'In pausa', s: 'Non compare in Oggi né nel calendario', f: apri('gestisci'), sotto: btn('Riprendi o cambia', apri('gestisci')) } : { capo: true, k: 'Il tuo piano', t: 'Ancora da creare',
      s: 'Dal tuo libro ai giorni di studio, fino all’esame', f: scegliPiano, sotto: btn('Crea piano', scegliPiano, 'piu') },
      bMaterie(), { ic: 'carte', t: 'Ripassa', s: inScadenza() || 'Niente in scadenza', f: apri('ripassa') }, { ic: 'appunti', t: 'Materiali', s: appuntiCi() ? 'Appunti, quiz, mazzi' : 'Quiz, mazzi, lezioni', f: apri('materiali') }, { ic: 'piu', t: 'Crea', s: 'Quiz, carte, mappa', f: apri('crea') }, { ic: 'grafico', t: 'Progressi', s: 'Memoria e punti deboli', f: apri('comevai') }] };
  }
  const LIVELLI: Record<string, () => Livello59 | null> = { piano: livPiano, tutto: () => RamiGiorno.livTutto(intera('piano')), ricalcola: livRicalcola, comevai: livComeVai, gestisci: () => livGestisci(), materie: livMaterie, ripassa: livRipassa, materiali: livMateriali, crea: livCrea };
  const CON: Record<string, (x: string) => Livello59 | null> = { gp: livGestisci, mt: x => livMateria(x), mf: x => livMateria(x, true), t: livElenco };
  return { nome: 'Studio', vuota: () => false, radice, livello: (id: string): Livello59 | null => { const i = id.indexOf('|'); return RamiVoci.livello(id) || (i < 0 ? LIVELLI[id]?.() : CON[id.slice(0, i)]?.(id.slice(i + 1))) || null; } };
})();
