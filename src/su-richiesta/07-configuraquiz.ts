function configuraQuizComposto(pre: Partial<OpzComposto> | undefined, presenti: string[]): void {
  const o: OpzComposto = { tipo: 'deboli', materie: [], n: 18, esame: false, minuti: Simulazioni.minutiPredefiniti(), ...pre };
  const sim = !!o.piano || !!o.sim;
  const corpo = h('div.modulo');
  const passi = new Map<string, { titolo: string; micro: Set<string> }>();
  if (!sim) for (const x of tutteLeSchede()) {
    const p = passi.get(x.sub.k) || { titolo: nomeMateria(x.mat.m) + ' · ' + x.sub.titolo, micro: new Set<string>() };
    p.micro.add(x.mi.n); passi.set(x.sub.k, p);
  }
  // simulazione: i file della cartella Drive nello stesso foglio (decisione utente 27/11), con i minuti scelti qui; senza Google, un pulsante
  const drive = h('div.gruppo.misto-drive');
  if (sim && Drive.pronto) {
    drive.appendChild(h('div.tenue.piccolo', null, 'Cerco le simulazioni su Drive…'));
    Simulazioni.file().then(lista => {
      svuota(drive); if (!lista.length) return;
      const fatte = Simulazioni.tutte();
      drive.append(h('div.tenue.piccolo', null, 'Oppure una simulazione da Drive (stessi minuti):'), ...lista.map(x => {
        const nome = x.name.replace(/\.html?$/i, ''), prec = fatte.filter(z => z.fileId === x.id);
        return h('button.voce-lista', { type: 'button', onclick: () => { f.chiudi(); void avviaSimulazione(x.id, nome, o.minuti || Simulazioni.minutiPredefiniti()); } },
          h('span.voce-corpo', null, h('span.voce-titolo', { style: { whiteSpace: 'normal' } }, nome),
            h('span.voce-sotto', null, prec.length ? 'Fatta ' + prec.length + (prec.length === 1 ? ' volta' : ' volte') + (prec[0].pct != null ? ' · ultima ' + prec[0].pct + '%' : '') : 'Mai fatta')));
      }));
    }, e => { svuota(drive); console.warn('ComponiQuiz: simulazioni Drive', e); });
  } else if (sim) drive.appendChild(h('button.btn.neutro', { type: 'button', onclick: () => { f.chiudi(); void apriSimulazioni(); } }, 'Accedi a Google per le simulazioni su Drive'));
  const seg = <T>(voci: [T, string][], val: T, set: (v: T) => void) => h('div.segmenti', null, voci.map(([v, t]) => h('button' + (v === val ? '.attivo' : ''), { type: 'button', onclick: () => { set(v); disegna(); } }, t)));
  const num = (v: number, min: number, max: number, set: (n: number) => void, et: string) => {
    const i = h('input', { type: 'number', min: String(min), max: String(max), value: String(v), 'aria-label': et, inputmode: 'numeric' }) as HTMLInputElement;
    i.onchange = () => { const n = Math.round(+i.value); set(n >= min && n <= max ? n : v); i.value = String(n >= min && n <= max ? n : v); }; return i;
  };
  let av = false;
  function disegna(): void {
    svuota(corpo);
    const parti: (HTMLElement | null)[] = [
      sim ? h('p.tenue.piccolo', null, 'Domande di tutte le schede studiate, alternate tra le materie. Correzione alla fine' + (o.piano ? '; domani la revisione riapre solo le sbagliate.' : '.'))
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
      sim ? drive : null];
    for (const el of parti) if (el) corpo.appendChild(el);
  }
  const f = foglio({ titolo: sim ? '📝 Simulazione d\'esame' : '🧩 Componi un quiz', corpo });
  disegna();
}

function apriStoricoSimulazioni():void {
  const prove=Simulazioni.tutte() as SimulazioneApp[];
  const punteggi=prove.filter(p=>typeof p.pct==='number').slice(0,12).reverse();
  const t=(s:Simulazione)=>s.data+' · '+s.nome;
  const corpo=h('div.modulo',null,h('h3',null,'Ultimi punteggi'),punteggi.length?
    h('ol',null,punteggi.map(s=>h('li',null,h('span',null,t(s)+' · '+s.pct+'% '),h('meter',{'aria-label':t(s),min:0,max:100,value:s.pct}))))
    :h('p.tenue',null,'Nessun punteggio registrato.'));
  const daRifare=prove.filter(s=>s.errate?.length);
  const f=foglio({titolo:'Andamento e domande da rifare',corpo});
  corpo.append(h('h3',null,'Domande da rifare per simulazione'),daRifare.length?h('ul',null,daRifare.map(s=>h('li',null,
    h('button.btn-testo',{type:'button',onclick:()=>{f.chiudi();conMotoreStudio(()=>void ComponiQuiz.rivediSimulazione(s));}},
      t(s)+' · '+s.errate!.length+' da rifare')))):h('p.tenue',null,'Nessuna simulazione con domande da rifare registrate.'));
}


/** A169/A171/A172/A173: preferenze di lettura del quiz, solo su questo dispositivo (mai sincronizzate né legate alla padronanza). */
interface PrefQuiz { testo: number; senzaStat: boolean; calmo: boolean; vibra: boolean; pilota?: boolean }
/** Contenuto del pannello «Preferenze di lettura» della sessione quiz. K-15: la vibrazione compare solo dove esiste (non su iPhone). */
function pannelloLettura(d: HTMLElement, pref: PrefQuiz, cambia: (nuove: Partial<PrefQuiz>) => void): void {
  const testo = h('select', { 'aria-label': 'Dimensione del testo del quiz', onchange: () => cambia({ testo: +testo.value }) },
    ...['Normale', 'Grande', 'Molto grande'].map((t, i) => h('option', { value: String(i), selected: pref.testo === i }, t))) as HTMLSelectElement;
  const scelta = (t: string, k: 'senzaStat' | 'calmo' | 'vibra' | 'pilota') => {
    const c = h('input', { type: 'checkbox', checked: pref[k], onchange: () => cambia({ [k]: c.checked }) }) as HTMLInputElement;
    return h('label.qz-scelta', null, c, ' ' + t); };
  aggiungi(d, [h('p.tenue.piccolo', null, 'Solo su questo dispositivo; punteggio e padronanza non cambiano.'), testo,
    scelta('Nascondi punteggio e tempo medio durante lo studio', 'senzaStat'), scelta('Riduci le animazioni', 'calmo'),
    'vibrate' in navigator && scelta('Vibrazione leggera alla conferma della risposta', 'vibra'), scelta('Nuovo aspetto', 'pilota')]);
}
