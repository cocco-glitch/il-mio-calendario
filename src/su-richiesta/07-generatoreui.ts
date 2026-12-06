// =====================================================================
// 07-generatoreui.ts — procedura guidata del generatore di piani (chunk generatore-ui.js).
// 06/12 (accorgimento 6): fuori da app.js per restare sotto il tetto di peso; l'ingresso resta apriGeneratore() in 07-generatore.ts.
// =====================================================================
function apriGeneratoreUI(base?: Partial<OpzGen>, sostituisci?: string): void {
  const oggiK = ymd(new Date()), esami = Stato.tutti<Esame>('esame').filter(e => e.data > oggiK).sort((a, b) => a.data < b.data ? -1 : 1);
  const cat = Generatore.catalogo();
  // Proposta iniziale: con due appelli futuri → raffinamento tra il primo e il secondo, prima i deboli.
  const due = esami.length >= 2;
  const o: OpzGen = {
    titolo: due ? 'Raffinamento verso ' + esami[1].nome : esami.length ? 'Piano per ' + esami[0].nome : 'Nuovo piano',
    esame: due ? esami[1].data : esami.length ? esami[0].data : ymd(new Date(Date.now() + 30 * 864e5)),
    inizio: due ? (() => { const d = daDt(esami[0].data); d.setDate(d.getDate() + 1); return ymd(d); })() : (() => { const d = new Date(); d.setDate(d.getDate() + 1); return ymd(d); })(),
    modo: due ? 'raffinamento' : 'teoria', argomenti: cat.map(x => x.k), deboliPrima: true,
    giorniSett: [0, 1, 2, 3, 4, 5, 6], ore: 6, minArg: due ? 100 : 120, riservaOgni: 7, simulazioni: due ? 3 : 2, finale: 7, riposo: true, secondoGiro: true,
    ...(base || {}),
  };
  const PASSI = ['Esame', 'Argomenti', 'Tempo', 'Struttura', 'Anteprima'];
  let passo = 0, incolla = false, testoIncollato = '';
  const v = visore('✨ Genera un piano');
  const testa = h('div.gen-passi'), corpo = h('div.gen-corpo'), piede = h('div.gen-piede');
  v.corpo.append(testa, corpo, piede);
  const campo = (eti: string, el: HTMLElement, nota?: string) => h('label.gen-campo', null, h('span.gen-eti', null, eti), el, nota ? h('span.tenue.piccolo', null, nota) : null);
  const num = (val: number, min: number, max: number, pas: number, set: (n: number) => void) => h('input', { type: 'number', min, max, step: pas, value: String(val), oninput: (e: Event) => { const n = +(e.target as HTMLInputElement).value; if (!isNaN(n)) set(n); } });
  const interr = (val: boolean, set: (b: boolean) => void) => h('span.interruttore', null, h('input', { type: 'checkbox', checked: val, onchange: (e: Event) => set((e.target as HTMLInputElement).checked) }), h('span'));

  function disegnaPasso(): void {
    svuota(testa); svuota(corpo); svuota(piede);
    PASSI.forEach((p, i) => testa.appendChild(h('button.gen-passo' + (i === passo ? '.attivo' : i < passo ? '.fatto' : ''), { onclick: () => { if (i < passo) { passo = i; disegnaPasso(); } } }, h('b', null, String(i + 1)), h('span', null, p))));
    if (passo === 0) {
      corpo.append(
        esami.length ? h('div.chips', null, esami.map(e => h('button.chip' + (o.esame === e.data ? '.attivo' : ''), { onclick: () => { o.esame = e.data; o.titolo = (o.modo === 'raffinamento' ? 'Raffinamento verso ' : 'Piano per ') + e.nome; disegnaPasso(); } }, '🎓 ' + e.nome + ' · ' + giornoBreve(e.data)))) : h('div.tenue.piccolo', null, 'Nessun esame salvato: scegli la data qui (puoi aggiungerli in Studio → Esami).'),
        campo('Data dell\'esame', h('input', { type: 'date', value: o.esame, onchange: (e: Event) => { o.esame = (e.target as HTMLInputElement).value; } })),
        campo('Inizio del piano', h('input', { type: 'date', value: o.inizio, onchange: (e: Event) => { o.inizio = (e.target as HTMLInputElement).value; } })),
        campo('Tipo', h('div.segmenti', null, ([['teoria', 'Prima passata (teoria)'], ['raffinamento', 'Raffinamento']] as const).map(([m, t]) => h('button' + (o.modo === m ? '.attivo' : ''), { onclick: () => { o.modo = m; if (m === 'raffinamento') { o.deboliPrima = true; o.minArg = Math.min(o.minArg, 100); } disegnaPasso(); } }, t))),
          o.modo === 'raffinamento' ? 'Uno step è completo quando hai rifatto le sbagliate e fatto le schede di raffinamento.' : 'Uno step è completo quando hai fatto tutte le prioritarie.'),
        campo('Nome', h('input', { type: 'text', value: o.titolo, oninput: (e: Event) => { o.titolo = (e.target as HTMLInputElement).value; } })));
    }
    if (passo === 1) {
      corpo.append(h('div.segmenti', null,
        h('button' + (!incolla ? '.attivo' : ''), { onclick: () => { incolla = false; disegnaPasso(); } }, 'Dagli step'),
        h('button' + (incolla ? '.attivo' : ''), { onclick: () => { incolla = true; disegnaPasso(); } }, 'Incolla un elenco')));
      if (incolla) {
        corpo.append(h('textarea.campo', { rows: 10, placeholder: 'Un argomento per riga (es. dal syllabus del corso)…', oninput: (e: Event) => { testoIncollato = (e.target as HTMLTextAreaElement).value; } }, testoIncollato),
          h('div.tenue.piccolo', null, 'Gli argomenti incollati diventano voci del piano (senza schede collegate). Per legarli alle schede crea un corso in Studio.'));
      } else {
        const scelti = new Set(o.argomenti);
        corpo.append(h('div.bottoni', null,
          h('button.btn.neutro', { onclick: () => { o.argomenti = cat.map(x => x.k); disegnaPasso(); } }, 'Tutti'),
          h('button.btn.neutro', { onclick: () => { o.argomenti = cat.filter(x => x.dati ? x.w >= .4 : true).map(x => x.k); disegnaPasso(); } }, 'Deboli + mai provati'),
          h('button.btn.neutro', { onclick: () => { o.argomenti = []; disegnaPasso(); } }, 'Nessuno')),
          h('label.widget-riga', null, h('span.nome', null, 'Prima i più deboli', h('div.tenue.piccolo', null, 'Dentro ogni materia; le materie si alternano ogni giorno.')), interr(o.deboliPrima, b => o.deboliPrima = b)),
          h('div.tenue.piccolo', null, o.argomenti.length + ' scelti. La barra stima la debolezza. Il secondo giro richiede verifiche precedenti.'));
        const mats = Array.from(new Set(cat.map(x => x.m)));
        for (const m of mats) corpo.appendChild(h('section.card', null, h('h2.card-titolo', { style: { color: coloreMateria(m) } }, formaMateria(m) + ' ' + nomeMateria(m)),
          cat.filter(x => x.m === m).map(x => h('label.gen-arg', null,
            h('input', { type: 'checkbox', checked: scelti.has(x.k), onchange: (e: Event) => { const on = (e.target as HTMLInputElement).checked; o.argomenti = on ? o.argomenti.concat(x.k) : o.argomenti.filter(y => y !== x.k); } }),
            h('span.voce-corpo', null, h('span.voce-titolo', { style: { whiteSpace: 'normal' } }, Studio.etichetta(x.k) + ' · ' + x.t),
              h('span.gen-debole', null, h('i', { style: { width: Math.round(x.w * 100) + '%', background: coloreRicordo(1 - x.w) } }))),
            x.dati ? h('b.piccolo', { style: { color: coloreRicordo(1 - x.w) } }, Math.round(x.w * 100) + '%') : h('span.tenue.piccolo', { title: 'Nessun punteggio ancora: stima neutra' }, 'n.d.')))));
      }
    }
    if (passo === 2) {
      const nomi = ['D', 'L', 'M', 'M', 'G', 'V', 'S'], ordine = [1, 2, 3, 4, 5, 6, 0];
      const resa = h('div.gen-resa');
      const aggiorna = () => { const c = Generatore.capienza(o); resa.textContent = '= ' + c + (c === 1 ? ' argomento' : ' argomenti') + ' al giorno (' + o.ore + ' h ÷ ' + o.minArg + ' min)'; };
      corpo.append(
        campo('Giorni in cui studi', h('div.gen-sett', null, ordine.map(d => h('button.gen-giorno' + (o.giorniSett.includes(d) ? '.attivo' : ''), { 'aria-pressed': String(o.giorniSett.includes(d)), onclick: (e: Event) => {
          o.giorniSett = o.giorniSett.includes(d) ? o.giorniSett.filter(x => x !== d) : o.giorniSett.concat(d); (e.currentTarget as HTMLElement).classList.toggle('attivo'); } }, nomi[d])))),
        campo('Ore di studio al giorno', num(o.ore, 1, 12, .5, n => { o.ore = n; aggiorna(); })),
        campo('Minuti per argomento', num(o.minArg, 30, 300, 10, n => { o.minArg = n; aggiorna(); }), o.modo === 'raffinamento' ? 'Raffinamento: rifai le sbagliate + schede R. Di solito 80–110 min.' : 'Prima passata: lettura + prioritarie. Di solito 100–150 min.'),
        resa);
      aggiorna();
    }
    if (passo === 3) {
      corpo.append(
        campo('Giorno di riserva ogni', h('div.segmenti', null, [0, 5, 6, 7].map(n => h('button' + (o.riservaOgni === n ? '.attivo' : ''), { onclick: () => { o.riservaOgni = n; disegnaPasso(); } }, n ? n + ' giorni' : 'mai'))), 'Un giorno vuoto che assorbe i ritardi: i piani senza margine saltano alla prima influenza.'),
        campo('Simulazioni a tempo', h('div.segmenti', null, [0, 1, 2, 3, 4].map(n => h('button' + (o.simulazioni === n ? '.attivo' : ''), { onclick: () => { o.simulazioni = n; disegnaPasso(); } }, String(n)))), 'Nell\'ultima parte del piano, ognuna seguita dalla revisione degli errori.'),
        campo('Settimana finale (giorni di calendario; 3 = emergenza)', h('div.segmenti', null, [0, 3, 7].map(n => h('button' + (o.finale === n ? '.attivo' : ''), { onclick: () => { o.finale = n; disegnaPasso(); } }, String(n))))),
        h('label.widget-riga', null, h('span.nome', null, 'Vigilia di riposo', h('div.tenue.piccolo', null, 'Il sonno prima dell\'esame consolida più di un\'ultima nottata.')), interr(o.riposo, b => o.riposo = b)),
        h('label.widget-riga', null, h('span.nome', null, 'Secondo giro sui deboli', h('div.tenue.piccolo', null, 'Gli argomenti deboli tornano almeno 7 giorni dopo: ripetizione distanziata.')), interr(o.secondoGiro, b => o.secondoGiro = b)));
    }
    if (passo === 4) {
      if (incolla) { const righe = testoIncollato.split('\n').map(s => s.trim()).filter(Boolean); o.argomenti = righe.map((_r, i) => 'TXT-' + (i + 1)); o.testi = Object.fromEntries(righe.map((r, i) => ['TXT-' + (i + 1), r])); }
      const r = Generatore.genera(o), p = r.piano;
      if (typeof SessioneStudioUI !== 'undefined') SessioneStudioUI.metodiPiano(p);
      const nArg = p.giorni.reduce((a, g) => a + g.voci.filter(x => !x.speciale).length, 0);
      corpo.append(
        h('section.card', null, h('h2.card-titolo', null, p.titolo),
          h('div.numeri', null, numero(String(p.giorni.length), 'giorni'), numero(String(nArg), 'argomenti'), numero(String(p.giorni.filter(g => g.voci.some(x => /^SIM/.test(x.k))).length), 'simulazioni')),
          h('div.tenue.piccolo', null, giornoBreve(o.inizio) + ' → esame ' + giornoBreve(o.esame) + ' · ' + p.nota)),
        r.avvisi.length ? h('div.gen-avvisi', null, r.avvisi.map(a => h('div', null, '⚠️ ' + a))) : h('span'),
        h('section.card.gen-anteprima', null, p.giorni.map(g => h('div.gen-giorno-riga', null,
          h('span.gen-data', null, giornoBreve(g.data)),
          h('span.gen-voci', null, g.voci.map(x => h('span.gen-voce' + (x.speciale ? '.speciale' : ''), { style: x.speciale ? {} : { '--c': coloreChiave(x.k) } as any },
            x.speciale ? x.t : formaChiave(x.k) + ' ' + Studio.etichetta(x.k), x.metodi?.length ? ' · ' + x.d : '')))))));
      (corpo as any)._r = r;
    }
    piede.append(
      passo ? h('button.btn.neutro', { onclick: () => { passo--; disegnaPasso(); } }, '‹ Indietro') : h('span'),
      passo < PASSI.length - 1
        ? h('button.btn', { onclick: () => { if (passo === 1 && !incolla && !o.argomenti.length) { avviso('Scegli almeno un argomento.'); return; } if (passo === 0 && !(o.inizio < o.esame)) { avviso('L\'inizio deve essere prima dell\'esame.'); return; } passo++; disegnaPasso(); } }, 'Avanti ›')
        : h('button.btn', { onclick: () => {
          const r = (corpo as any)._r as ReturnType<typeof Generatore.genera>;
          if (sostituisci) {   // i giorni già passati del vecchio piano restano (storico e ritardi)
            const vecchio = Studio.pkPiani().find(x => x.id === sostituisci), oggiK2 = ymd(new Date());
            r.piano.id = sostituisci;
            if (vecchio) { r.piano.giorni = vecchio.giorni.filter(g => g.data < oggiK2).concat(r.piano.giorni.filter(g => g.data >= oggiK2)); r.piano.giorni.forEach((g, i) => g.n = i + 1); }
          }
          Generatore.salva(r.piano); v.chiudi();
          const ini = r.piano.giorni[0] ? r.piano.giorni[0].data : '', fin = r.piano.giorni.length ? r.piano.giorni[r.piano.giorni.length - 1].data : '';
          const sovr = Studio.pianiAttivi().filter(x => x.id !== r.piano.id && (x.modo || '') === (r.piano.modo || '') && x.giorni.some(g => g.data >= ini && g.data <= fin));
          if (sovr.length) setTimeout(() => chiedi('Nascondere ' + sovr.map(x => '«' + x.titolo + '»').join(', ') + '?', [{ testo: 'Sì, nascondi', valore: 'si' }],
            'Copre gli stessi giorni del nuovo piano: in Oggi vedresti gli argomenti due volte. Non viene cancellato: lo rimostri da Studio → Piano.').then(s => { if (s) { sovr.forEach(x => Studio.nascondiPiano(x.id, true)); disegna(); } }), 400);
          UI.studioVista = 'piano'; UI.studioPiano = r.piano.id; vai('studio');
          avviso((sostituisci ? 'Piano rigenerato: ' : 'Piano creato: ') + r.piano.giorni.length + ' giorni. Lo trovi in Studio → Piano, in Oggi e nel calendario.', 6000);
        } }, sostituisci ? '✓ Sostituisci il piano' : '✓ Crea il piano'));
    corpo.scrollTop = 0;
  }
  disegnaPasso();
}
