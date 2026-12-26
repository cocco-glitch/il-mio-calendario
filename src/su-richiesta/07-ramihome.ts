// 07-ramihome.ts — N59.2 (26/12/2026): la Home come mappa che si scompone. Chunk home-nuova.js, chiesto da rami.js.
// Quattro blocchi (Adesso, Oggi, Esame, Rimaste indietro); toccandone uno si aprono i suoi rami, dal grande al piccolo.
// La logica è quella di sempre: qui si leggono Studio, StudiaOra, CodaRipasso e MenuLungo, niente viene ricalcolato.
const RamiHome = (() => {
  const { apri } = RamiPezzi;
  const { chiave, ripasso, minuti, unisci, perOra, indietro, ripassi } = RamiVoci;
  const { adesso, inizia, perche } = RamiGiorno;

  // ---------- Adesso ----------
  function bAdesso(): Blocco59 {
    const s = sessioneAperta(), extra = () => [quizDaRiprendere()];
    if (s) {
      const v = s.voci.filter(x => !x.esclusa), u = s.voci[voceDaRiprendere(s)];
      return { capo: true, k: s.pausaDal !== undefined ? 'Sessione in pausa' : 'Sessione in corso', t: u ? ripasso(u.titolo)[0] : 'Sessione finita', s: v.filter(x => x.fatto).length + ' di ' + plurale(v.length, 'attività', 'attività'), pezzi: v.map(x => !!x.fatto), f: apriSessione,
        sotto: [h('button.btn', { type: 'button', onclick: apriSessione }, icona('play', 18), u ? 'Riprendi' : 'Apri'), quizDaRiprendere()] };
    }
    const a = adesso(); if (!a) return { capo: true, k: 'Adesso', t: 'Preparo la sessione', f: apriStudiaOra, sotto: extra() };
    const durate = a.voci.length ? h('div.rm-min', { role: 'group', 'aria-label': 'Quanto tempo hai' }, [25, 50, 90].map(m => h('button', { type: 'button', 'aria-pressed': String(a.min === m), 'aria-label': m + ' minuti', onclick: () => { RamiGiorno.scegli(m); disegna(); } }, String(m))),
      h('button', { type: 'button', 'aria-label': 'Altra durata', onclick: apriStudiaOra }, 'altro')) : null;
    const u = a.voci[0], k = u ? u.k : a.x && !a.x.v.speciale ? a.x.v.k : '', ora = a.x?.v.ora || '';
    return { capo: true, k: 'Adesso' + (ora ? (ora < hm(new Date()) ? ', era alle ' : ', ') + ora : ''), t: a.titolo, s: u ? maiuscola(unisci(k && nomeMateria(materiaDi(k)), ripasso(u.titolo)[1].toLowerCase() || perche(u), minuti(u.min))) : unisci(a.sotto, minuti(a.min)),
      // il tocco apre l'argomento, come nella bozza; ciò che non è nel piano di oggi apre l'elenco della sessione, che si trova anche tenendo premuto
      f: a.x && !a.x.v.speciale ? apri(chiave(a.x)) : a.voci.length ? apri('adesso') : inizia(a), menu: a.voci.length ? () => [{ t: 'Le attività della sessione', ic: 'play', f: apri('adesso') }] : undefined, c: k ? coloreChiave(k) : undefined,
      sotto: [durate, h('button.btn', { type: 'button', onclick: inizia(a) }, icona('play', 18), a.x || a.min ? 'Inizia' : 'Studio libero'), ...extra()] };
  }
  /** Dentro «Adesso»: le attività della sessione, una per una. */
  function livAdesso(): Livello59 | null {
    const a = adesso(); if (!a || !a.voci.length) return null;
    return { titolo: 'Adesso', stato: 'Adesso, ' + minuti(a.min) + ' in tutto', fila: true, blocchi: a.voci.map((v, i) => ({ capo: !i, t: ripasso(v.titolo)[0], k: minuti(v.min), s: perche(v), c: v.k ? coloreChiave(v.k) : undefined, f: () => eseguiVoce(v),
      sotto: i ? undefined : h('button.btn', { type: 'button', onclick: inizia(a) }, icona('play', 18), 'Inizia tutto') })) };
  }

  // ---------- Oggi ----------
  function bOggi(): Blocco59 {
    const l = perOra(studioDiOggi()), [f, tot, , previste] = stepDiOggi(), chiusa = !!tot && f === tot, poi = chiusa ? '' : (sessioneAperta() ? '' : adesso()?.poi || ''), imp0 = impegni().length;
    const pieno = avvisiOggi()[0] && 'Giornata piena';
    return { k: 'Oggi', t: tot ? f + ' su ' + tot : previste ? plurale(previste, 'voce', 'voci') : 'Libero', s: chiusa ? unisci('Tutto fatto', imp0 && plurale(imp0, 'impegno', 'impegni')) : poi ? unisci(pieno, (pieno ? 'poi ' : 'Poi ') + poi) : pieno || (tot ? plurale(tot - f, 'attività da fare', 'attività da fare') : imp0 ? plurale(imp0, 'impegno', 'impegni') : 'Niente in programma'), ok: chiusa, ...(tot > 12 ? { barra: [f, tot] as [number, number] } : { pezzi: l.filter(x => x.fatto !== undefined).map(x => !!x.fatto) }), f: () => { RamiGiorno.azzera(); apri('oggi')(); } };
  }
  /** Eventi e promemoria di un giorno; oggi anche gli scaduti: [ordine, blocco]. */
  function impegni(d = ymd(oggi())): [string, Blocco59][] {
    const g = daYmd(d);
    return [...(d === ymd(oggi()) ? Stato.tutti<Task>('task').filter(t => !t.fatto && t.scadenza && taskScaduto(t) && t.scadenza.slice(0, 10) !== d).sort(ordinaTask) : []).map(t => ['0', { t: t.titolo, k: 'scaduto', s: 'Promemoria', ic: 'sveglia', f: () => apriTask(t), spunta: { fatto: false, f: () => spuntaTask(t) }, menu: () => MenuLungo.task(t) }] as [string, Blocco59]),
      ...occorrenzeDelGiorno(g).map(o => { const tutto = o.ev.tuttoIlGiorno || !stessoGiorno(o.inizio, g); return [tutto ? '1' : hm(o.inizio), { t: o.ev.titolo, k: tutto ? 'tutto il giorno' : hm(o.inizio), s: o.ev.luogo || 'Evento', ic: 'cal', f: () => apriEvento(o.ev, o), menu: () => MenuLungo.evento(o.ev, o) }] as [string, Blocco59]; }),
      ...taskDelGiorno(g).map(t => { const ora = t.scadenza!.length > 10 ? hm(daDt(t.scadenza!)) : ''; return [ora || '98', { t: t.titolo, k: ora, s: 'Promemoria', ic: 'sveglia', f: () => apriTask(t), spunta: { fatto: false, f: () => spuntaTask(t) }, menu: () => MenuLungo.task(t) }] as [string, Blocco59]; })];
  }
  /** La stessa vista di Studio, un giorno alla volta; qui ci sono anche gli impegni, il saluto del mattino e della sera, i ripassi in scadenza. */
  function livOggi(): Livello59 {
    const r = ripassi(), riga = (ic: string, t: string, s: string, f: () => void) => h('button.rm-rg', { type: 'button', onclick: f }, icona(ic, 20), h('span', null, h('b', null, t), h('small', null, s)), icona('dx', 18));
    // la mattina «Inizia la giornata», la sera «Chiudi»: quando e quale lo decide rigaRituali(), qui diventa una riga
    const g = rigaRituali(), gt = g?.querySelector('button'), sera = /^\s*Chiudi/.test(gt?.textContent || ''), rito = gt ? riga('luna', sera ? 'Chiudi la giornata' : 'Come hai dormito?', sera ? 'Com’è andata, 2 minuti' : 'Inizia la giornata', () => gt.click()) : null;
    return RamiGiorno.livello({ titolo: 'Oggi', avviso: avvisiOggi()[0], impegni, prima: [sera ? null : rito],
      dopo: [r.length ? riga('carte', 'Da ripassare', plurale(CodaRipasso.conta(), 'cosa', 'cose') + ', ' + minuti(Math.round(r.reduce((t, e) => t + (e.tutti || e.min), 0))) + ', prima il più a rischio', apri('ripassi')) : null, sera ? rito : null], piedi: [gt ? null : g, Rami.wind('') ? null : campoRapido()] });
  }

  // ---------- Esame ----------
  /** L'esame appena fatto chiede com'è andato: resta in Home. «Modalità esame» (ultimi 3 giorni) si dice nel blocco Esame, intera dentro. */
  const esito = () => !!avvisiOggi()[1]?.matches('.oggi-esito'), modo = () => esito() ? null : avvisiOggi()[1];
  /** I piani che portano a quell'esame, dalla loro data; il conto è quello degli step fatti. */
  function pianiDi(data: string): PkPiano[] { return Studio.pianiAttivi().filter(p => (p.vincoliAI?.dataTarget || (p as PkPiano & { generato?: { esame?: string } }).generato?.esame) === data); }
  function conto(l: PkPiano[]): [number, number] { const v = l.flatMap(p => p.giorni.flatMap(g => g.voci.filter(x => !x.speciale).map(x => Studio.stepFatto(x.k, p)))); return [v.filter(Boolean).length, v.length]; }
  const fra = (n: number) => n ? plurale(n, 'giorno', 'giorni') : 'Oggi';
  function bEsame(): Blocco59 {
    const e = esameVicino(); if (!e) return { k: 'Esame', t: 'Nessuno', s: 'Aggiungi la data', stile: 'tratteggio', f: () => vaiStudio('esami') };
    const [f, t] = conto(pianiDi(e.data));
    return { k: 'Esame', t: fra(giorniA(e.data)), s: modo() ? 'Solo ripasso, niente carte nuove' : unisci(e.nome, t && f + ' attività su ' + t), f: apri('esame'), menu: () => MenuLungo.esame(Stato.prendi<Esame>(e.id || '')) };
  }
  function livEsame(): Livello59 | null {
    const e = esameVicino(); if (!e) return null;
    const l = pianiDi(e.data), c = conto(l), rec = Stato.prendi<Esame>(e.id || ''), n = giorniA(e.data), altri = esamiNoti().filter(x => giorniA(x.data) >= 0).length - 1;
    return { titolo: 'Esame', stato: e.nome + ', ' + (n ? 'tra ' + plurale(n, 'giorno', 'giorni') : 'oggi'), barra: c[1] ? c : undefined, blocchi: [
      { capo: true, k: maiuscola(fmt(daYmd(e.data), { weekday: 'long', day: 'numeric', month: 'long' })), t: 'Come sei messo', s: 'Argomenti coperti, ricordo, cosa manca', f: () => apriPreparazione(l[0]), sotto: h('button.btn', { type: 'button', onclick: () => apriPreparazione(l[0]) }, 'Guarda la preparazione') },
      { ic: 'cronometro', t: 'Simulazione', s: 'Prova l’esame, col tempo', f: () => nuovaSimulazione() },
      { ic: 'avvertenza', t: 'Errori', s: 'Le domande da rivedere', f: () => vaiStudio('errori') },
      l.length ? { ic: 'cal', t: l.length > 1 ? 'I piani' : 'Il piano', s: c[0] + ' attività su ' + c[1], f: () => vaiStudio('piano', { piano: l[0].id }) } : null,
      rec ? { ic: 'matita', t: 'Modifica', s: 'Data, ora, materie', f: () => editorEsame(rec), menu: () => MenuLungo.esame(rec) } : null,
      altri > 0 ? { ic: 'bersaglio', t: plurale(altri, 'altro esame', 'altri esami'), f: () => vaiStudio('esami') } : null], piedi: modo() };
  }

  // ---------- Rimaste indietro ----------
  function bIndietro(): Blocco59 | null { const l = indietro(); return l.length ? { k: 'Rimaste indietro', t: plurale(l.length, 'attività', 'attività'), va: 'Sposta', stile: 'tratteggio', f: apri('indietro') } : null; }

  const home = (): Livello59 => ({ titolo: 'Home', stato: maiuscola(fmt(oggi(), { weekday: 'long', day: 'numeric', month: 'long' })), blocchi: [bAdesso(), bOggi(), bEsame(), bIndietro()], piedi: esito() ? avvisiOggi()[1] : null });
  const LIVELLI: Record<string, () => Livello59 | null> = { adesso: livAdesso, oggi: livOggi, esame: livEsame };
  /** Nessun dato: resta «Inizia in 3 passi» (stessa domanda di vistaOggi). */
  const vuota = () => !Studio.pkStep().length && !Studio.pkPiani().length && !CodaRipasso.conta() && !['evento', 'task', 'nota', 'appunto', 'mazzo', 'mappa'].some(t => Stato.tutti<Rec>(t).some(r => !r.deleted));
  return { nome: 'Home', vuota, radice: home, livello: (id: string): Livello59 | null => RamiVoci.livello(id) || LIVELLI[id]?.() || null };
})();
