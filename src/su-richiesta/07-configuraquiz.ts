function configuraQuizComposto(pre: Partial<OpzComposto> | undefined, presenti: string[], dalPiano?: string): void {
  const o: OpzComposto = { tipo: 'deboli', materie: [], n: 18, esame: false, minuti: Simulazioni.minutiPredefiniti(), ...pre };
  const sim = !!o.piano || !!o.sim;
  const corpo = h('div.modulo');
  const passi = new Map<string, { titolo: string; micro: Set<string> }>();
  if (!sim) for (const x of tutteLeSchede()) {
    const p = passi.get(x.sub.k) || { titolo: nomeMateria(x.mat.m) + ' · ' + x.sub.titolo, micro: new Set<string>() };
    p.micro.add(x.mi.n); passi.set(x.sub.k, p);
  }
  const seg = <T>(voci: [T, string][], val: T, set: (v: T) => void) => h('div.segmenti', null, voci.map(([v, t]) => h('button' + (v === val ? '.attivo' : ''), { type: 'button', onclick: () => { set(v); disegna(); } }, t)));
  const num = (v: number, min: number, max: number, set: (n: number) => void, et: string) => {
    const i = h('input', { type: 'number', min: String(min), max: String(max), value: String(v), 'aria-label': et, inputmode: 'numeric' }) as HTMLInputElement;
    i.onchange = () => { const n = Math.round(+i.value); set(n >= min && n <= max ? n : v); i.value = String(n >= min && n <= max ? n : v); }; return i;
  };
  let av = false;
  function disegna(): void {
    svuota(corpo);
    const parti: (HTMLElement | null)[] = [
      sim ? h('p.tenue.piccolo', null, (dalPiano || 'Domande di tutte le schede studiate, alternate tra le materie') + '. Correzione alla fine' + (o.piano ? '; domani la revisione riapre solo le sbagliate.' : '.'))
        : riga('Cosa', seg<TipoComposto>([['deboli', '🎯 Punti deboli'], ['cumulativo', '📚 Cumulativo']], o.tipo, v => { o.tipo = v; })),
      !sim && (!o.step || o.tipo === 'deboli') ? h('p.tenue.piccolo', null, o.tipo === 'deboli' ? 'Concetti da studiare, da consolidare o con la verifica scaduta: 3 domande per concetto, dal più debole.'
        : 'Una domanda per concetto da tutte le schede studiate, dal ricordo più basso, alternate tra le materie.') : null,
      !o.step && presenti.length > 1 ? riga('Materie', h('div.chips', null, h('button.chip' + (o.materie.length ? '' : '.on'), { type: 'button', onclick: () => { o.materie = []; disegna(); } }, 'Tutte'),
        presenti.map(m => h('button.chip' + (o.materie.includes(m) ? '.on' : ''), { type: 'button', onclick: () => { o.materie = o.materie.includes(m) ? o.materie.filter(x => x !== m) : o.materie.concat(m); disegna(); } }, nomeMateria(m))))) : null,
      passi.size ? riga('Step', h('select', { 'aria-label': 'Step del quiz', onchange: (e: Event) => {
        o.step = (e.target as HTMLSelectElement).value || undefined; o.micro = undefined;
        if (o.step) o.materie = [];
        disegna();
      } }, h('option', { value: '', selected: !o.step }, 'Tutti gli step'),
      [...passi].map(([k, p]) => h('option', { value: k, selected: k === o.step }, k + ' · ' + p.titolo)))) : null,
      o.step && passi.has(o.step) ? riga('Micro-step', h('select', { 'aria-label': 'Micro-step del quiz', onchange: (e: Event) => {
        o.micro = (e.target as HTMLSelectElement).value || undefined;
      } }, h('option', { value: '', selected: !o.micro }, 'Tutti i micro-step'),
      [...passi.get(o.step)!.micro].map(m => h('option', { value: m, selected: m === o.micro }, m)))) : null,
      riga('Domande', h('div.chips', null, [9, 18, 27, 36].map(n => h('button.chip' + (o.n === n ? '.on' : ''), { type: 'button', onclick: () => { o.n = n; disegna(); } }, String(n))),
        num(o.n, 3, 120, n => { o.n = n; }, 'Numero di domande'))),
      sim ? null : riga('Modo', seg<boolean>([[false, '🧠 Allenamento'], [true, '📝 Esame']], o.esame, v => { o.esame = v; })),
      o.esame ? riga('Minuti', h('div.chips', null, num(o.minuti, 0, 300, n => { o.minuti = n; }, 'Minuti a disposizione'), h('span.tenue.piccolo', null, '0 = senza limite'))) : null,
      o.esame ? riga('Tipo di prova', seg<FormatoEsameQ>([['quiz', 'Quiz'], ['orale', 'Orale'], ['scritta', 'Scritta']], o.formato || 'quiz', v => { o.formato = v; })) : null,
      o.esame && o.formato === 'orale' ? h('p.tenue.piccolo', null, 'Rispondi a voce e scrivi i punti che hai esposto. Alla consegna confrontali con la rubrica e conferma la valutazione.') : null,
      o.esame && o.formato === 'scritta' ? h('p.tenue.piccolo', null, 'Svolgi gli esercizi nello spazio dedicato e inserisci la risposta da consegnare.') : null,
      // 04/12 (Q2): penalità e libro consentito in «Avanzate» (chiuso; resta aperto tra un ridisegno e l'altro)
      o.esame ? h('details.cq-avanzate', { open: av, ontoggle: (e: Event) => { av = (e.target as HTMLDetailsElement).open; } }, h('summary', null, 'Avanzate (facoltative)'), riga('Penalità per risposta errata', h('select', { 'aria-label': 'Penalità per risposta errata',
        onchange: (e: Event) => { o.penalita = Number((e.target as HTMLSelectElement).value); } },
        [0, .25, .33, .5, 1].map(n => h('option', { value: n, selected: n === (o.penalita || 0) }, n ? '−' + n.toLocaleString('it-IT') + ' punti' : 'Nessuna')))),
      riga('Strumenti consentiti', h('div.chips', null, ...(['fonti'] as const).map(k => {   // v0.72: Calcolo e Note sono sempre a disposizione
        const i = h('input', { type: 'checkbox', checked: !!o.strumenti?.[k], onchange: () => { o.strumenti = { note: false, calcolo: false, ...o.strumenti, [k]: i.checked }; } }) as HTMLInputElement;
        return h('label', null, i, ' Libro');   // A166: libro solo se scelto
      })))) : null,
      h('button.btn', { type: 'button', onclick: () => { f.chiudi(); void ComponiQuiz.avvia(o); } }, sim ? '▶ Inizia la simulazione' : '▶ Inizia il quiz'),
      null];   // 18/12 (Fase 1): niente più simulazioni da file Drive
    for (const el of parti) if (el) corpo.appendChild(el);
  }
  const f = foglio({ titolo: sim ? '📝 Simulazione d\'esame' : '🧩 Componi un quiz', corpo });
  disegna();
}

/** I7 (23/12): i punteggi di una simulazione come linea, dalla prima prova all'ultima (distanza uguale fra le prove, non proporzionale ai giorni).
 *  Una serie sola: niente legenda, il titolo dice che cos'è. Sotto, la prova toccata; i numeri di tutte restano nell'elenco. */
function graficoPunteggi(l: Simulazione[]): HTMLElement {
  const y = (s: Simulazione) => 100 - Math.max(0, Math.min(100, s.pct!)), x = (i: number) => i * 100 / (l.length - 1);
  const detto = h('p.piccolo.an-detto', { 'aria-live': 'polite' }) as HTMLElement, linea = h('div.an-linea', { 'aria-hidden': 'true' }) as HTMLElement;
  linea.innerHTML = '<svg viewBox="0 0 100 100" preserveAspectRatio="none"><path d="M0 0H100M0 50H100M0 100H100"/><polyline points="' + l.map((s, i) => x(i) + ',' + y(s)).join(' ') + '"/></svg>';
  const mostra = (i: number) => { detto.textContent = testoProva(l[i]); punti.forEach((b, k) => b.classList.toggle('on', k === i)); };
  const punti = l.map((s, i) => h('button.an-punto', { type: 'button', 'aria-label': testoProva(s), style: { left: x(i) + '%', top: y(s) + '%' }, onclick: () => mostra(i), onfocus: () => mostra(i), onpointerenter: () => mostra(i) }) as HTMLElement);
  mostra(l.length - 1);
  return h('div.an-grafico', null, h('div.an-campo', null, ['100%', '50%', '0%'].map(q => h('span.an-asse', { 'aria-hidden': 'true' }, q)), h('div.an-area', null, linea, punti)), detto) as HTMLElement;
}
const testoProva = (s: Simulazione) => fmt(daYmd(s.data), { day: 'numeric', month: 'long', year: 'numeric' }) + ' · ' + Math.round(s.pct!) + '%' + (s.giuste != null && s.totale ? ' · ' + s.giuste + ' giuste su ' + s.totale : '');

function apriStoricoSimulazioni():void {
  const prove=Simulazioni.tutte() as SimulazioneApp[];
  const t=(s:Simulazione)=>dataBreve(daYmd(s.data))+' · '+s.nome;
  // una linea per piano («Simulazione 1», «2»… sono la stessa serie), le altre per nome; esami diversi non si uniscono mai, neanche con lo stesso titolo
  const gruppi=new Map<string,{nome:string;l:Simulazione[]}>(), piani=Studio.pkPiani();
  for(const s of prove)if(typeof s.pct==='number'){const nome=s.nome.replace(/^(Simulazione) \d+$/,'$1'),k=s.piano?'p:'+s.piano:'n:'+nome;
    const g=gruppi.get(k) || {nome:s.piano?piani.find(p=>p.id===s.piano)?.titolo || 'Piano eliminato':nome,l:[]};g.l.unshift(s);gruppi.set(k,g);}
  const breve=(s:Simulazione)=>fmt(daYmd(s.data),{day:'numeric',month:'short',year:'numeric'}), serie=[...gruppi.values()];
  const etichetta=(g:{nome:string;l:Simulazione[]})=>g.nome+(g.nome==='Piano eliminato' || serie.filter(x=>x.nome===g.nome).length>1?' · '+[...new Set([breve(g.l[0]),breve(g.l[g.l.length-1])])].join(' – '):'');
  const corpo=h('div.modulo',null,h('h3',null,'Punteggi'),gruppi.size?serie.map(({l},i)=>h('section.an-prova',null,h('b',null,etichetta(serie[i])),
    l.length>1?graficoPunteggi(l.slice(-12)):h('p.piccolo',null,testoProva(l[0])),
    l.length>1?h('details',null,h('summary',null,'Tutti i '+l.length+' punteggi'),h('ul',null,[...l].reverse().map(s=>h('li',null,testoProva(s))))):null))
    :h('p.tenue',null,'Nessun punteggio registrato.'));
  const daRifare=prove.filter(s=>s.errate?.length);
  const f=foglio({titolo:'Andamento e domande da rifare',corpo});
  corpo.append(h('h3',null,'Domande da rifare per simulazione'),daRifare.length?h('ul',null,daRifare.map(s=>h('li',null,
    h('button.btn-testo',{type:'button',onclick:()=>{f.chiudi();conMotoreStudio(()=>void ComponiQuiz.rivediSimulazione(s));}},
      t(s)+' · '+s.errate!.length+' da rifare')))):h('p.tenue',null,'Nessuna simulazione con domande da rifare registrate.'));
}


/** A169/A171/A172/A173: preferenze di lettura del quiz, solo su questo dispositivo (mai sincronizzate né legate alla padronanza). */
interface PrefQuiz { testo: number; senzaStat: boolean; calmo: boolean; vibra: boolean }
/** Contenuto del pannello «Preferenze di lettura» della sessione quiz. K-15: la vibrazione compare solo dove esiste (non su iPhone). */
function pannelloLettura(d: HTMLElement, pref: PrefQuiz, cambia: (nuove: Partial<PrefQuiz>) => void): void {
  const testo = h('select', { 'aria-label': 'Dimensione del testo del quiz', onchange: () => cambia({ testo: +testo.value }) },
    ...['Normale', 'Grande', 'Molto grande'].map((t, i) => h('option', { value: String(i), selected: pref.testo === i }, t))) as HTMLSelectElement;
  const scelta = (t: string, k: 'senzaStat' | 'calmo' | 'vibra') => {
    const c = h('input', { type: 'checkbox', checked: pref[k], onchange: () => cambia({ [k]: c.checked }) }) as HTMLInputElement;
    return h('label.qz-scelta', null, c, ' ' + t); };
  aggiungi(d, [h('p.tenue.piccolo', null, 'Solo su questo dispositivo; punteggio e padronanza non cambiano.'), testo,
    scelta('Nascondi punteggio e tempo medio durante lo studio', 'senzaStat'), scelta('Riduci le animazioni', 'calmo'),
    'vibrate' in navigator && scelta('Vibrazione leggera alla conferma della risposta', 'vibra')]);
}
/** «Segnala un problema» su una domanda (24/12: uscito da quiz-sessione.js, al tetto). `fatto` salva, chiude e ridisegna. */
function pannelloSegnala(d: HTMLElement, x: VoceQuiz, fatto: () => void): void {
  const tipo = h('select', { 'aria-label': 'Tipo di problema' }, ...['Domanda ambigua', 'Risposta potenzialmente errata', 'Fonte o spiegazione', 'Altro']
    .map(t => h('option', { value: t }, t))) as HTMLSelectElement;
  const testo = h('textarea', { rows: 4, 'aria-label': 'Dettagli del problema', value: x.problema?.testo || '' }) as HTMLTextAreaElement;
  const tasto = (t: string, fai: () => void) => h('button.chip', { type: 'button', onclick: () => { fai(); fatto(); } }, t);
  tipo.value = x.problema?.tipo || 'Domanda ambigua';
  d.append(h('p', null, 'Resta salvata in questo tentativo, solo su questo dispositivo.'), tipo, testo,
    tasto('Salva segnalazione', () => { x.problema = { tipo: tipo.value, testo: testo.value.trim() }; }), tasto('Rimuovi segnalazione', () => { delete x.problema; }));
}
/** «Svolgimento»: i passaggi, bloccati dopo la consegna. */
function pannelloSvolgimento(d: HTMLElement, x: VoceQuiz, consegnato: () => boolean, salva: () => void, stato: HTMLElement): void {
  const campo = h('textarea', { rows: 10, 'aria-label': 'Passaggi dello svolgimento', value: x.svolgimento || '', oninput: () => {
    if (consegnato()) { campo.readOnly = true; campo.value = x.svolgimento || ''; return; }
    x.svolgimento = campo.value; salva();
  } }) as HTMLTextAreaElement;
  d.append(h('p.tenue.piccolo', null, 'Qui i passaggi; la risposta da consegnare va sotto la domanda.'), campo, stato);
}
/** «Domande» e «Rivedi dubbi»: durante il quiz porta alla domanda, a quiz finito la mostra con la risposta e il motivo dell'errore. */
function pannelloDomande(d: HTMLElement, s: StatoQuiz, soloDubbi: boolean, risposta: (x: VoceQuiz) => boolean, causa: (x: VoceQuiz, d: HTMLElement) => void, vai: (i: number) => void): void {
  s.P.forEach((x, i) => {
    const dubbia = x.segnata || x.cert === 1 || x.cert === 2 || !!x.problema;
    if (soloDubbi && !dubbia) return;
    const et = (i + 1) + ' · ' + (x.annullata ? 'Annullata' : risposta(x) ? 'Risposta salvata' : 'Da completare') + (dubbia ? ' · Dubbio' : '') + ' · ' + testoPiano(x.d.q);
    if (!s.finito) d.appendChild(h('button.chip', { type: 'button', onclick: () => vai(i) }, et));
    else {
      const det = h('details', null, h('summary', null, et),
        h('p', null, x.picked === null ? 'Senza risposta' : x.ok ? 'Risposta corretta' : 'Risposta errata'),
        h('p', null, 'Corretta: ' + (x.d.t === 'mcq' ? x.d.o![0] : x.d.show || 'Vedi rubrica')),
        h('p', null, [x.d.e].flat().join('\n')));
      if (x.problema) det.appendChild(h('p', null, 'Segnalazione locale · ' + x.problema.tipo + ': ' + x.problema.testo));
      if (!x.ok && x.picked !== null) causa(x, det);
      d.appendChild(det);
    }
  });
}
