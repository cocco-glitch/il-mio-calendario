/* Mascotte «Bussola» · secondo catalogo (mockup statico, 14/12/2026). Non fa parte dell'app.
   Un solo costruttore per le 3 forme scelte e gli 11 stati; icone dal set dell'app (r13); testata con tema e movimento;
   menu tenuto premuto come lungo() di src/08-lungo.ts (tocco prolungato, tasto destro, Maiusc+F10, tasto Menu). */
(function () {
  'use strict';

  // ---------- Stati: i 10 richiesti + «indica» (solo per «Fammelo vedere») ----------
  // ms = durata della reazione breve (catena di passi ≤ 300 ms); assente = stato che dura finché dura la causa.
  const STATI = [
    { id: 'neutra', nome: 'Neutra', quando: 'A riposo nel tasto di ogni schermata; sbatte le palpebre quando la tocchi.', dice: 'Pronta', passi: '2 passi · 280 ms', ms: 300 },
    { id: 'ascolto', nome: 'In ascolto', quando: 'Microfono acceso: «Parla» dal menu o il microfono della chat.', dice: 'Ti ascolto…', passi: 'onde ogni 300 ms, finché il microfono è acceso' },
    { id: 'pensa', nome: 'Pensa', quando: 'Ha mandato la domanda a Claude e aspetta la risposta.', dice: 'Ci penso…', passi: 'puntini ogni 300 ms, finché arriva la risposta' },
    { id: 'parla', nome: 'Parla', quando: 'Legge la risposta ad alta voce (voce accesa nelle impostazioni).', dice: 'Sto leggendo la risposta', passi: 'bocca ogni 180 ms, finché legge' },
    { id: 'felice', nome: 'Felice', quando: 'Risposta giusta nel quiz, evento salvato, azione riuscita.', dice: 'Giusta', passi: '3 passi · 420 ms', ms: 420 },
    { id: 'confusa', nome: 'Confusa', quando: 'Non ha capito la richiesta o il microfono non ha sentito bene.', dice: 'Non ho capito: me lo riscrivi?', passi: '2 passi · 560 ms', ms: 560 },
    { id: 'errore', nome: 'Errore', quando: 'Rete assente, chiave Claude mancante o rifiutata.', dice: 'Errore: non c\'è rete. Riprovo quando torna', passi: '2 passi · 340 ms', ms: 340 },
    { id: 'incoraggia', nome: 'Incoraggia', quando: 'Dopo una risposta sbagliata nel quiz o «Di nuovo» in una flashcard.', dice: 'Quasi. La rivediamo tra poco', passi: '2 passi · 440 ms', ms: 440 },
    { id: 'traguardo', nome: 'Traguardo', quando: 'Obiettivo del giorno raggiunto o step del piano finito. Unico stato con i coriandoli.', dice: 'Obiettivo di oggi raggiunto', passi: '4 passi · 620 ms', ms: 620 },
    { id: 'dorme', nome: 'Dorme', quando: 'Mascotte spenta, o 2 minuti senza attività sulla schermata.', dice: 'In pausa. Toccami per svegliarmi', passi: 'una «z» ogni 1,2 s (passi di 290 ms)' },
  ];
  const EXTRA = [{ id: 'indica', nome: 'Indica', quando: '«Fammelo vedere»: indica il controllo illuminato.', dice: 'Tocca qui', passi: '2 passi · 400 ms', ms: 400 }];
  const TUTTI = STATI.concat(EXTRA);
  const PER_ID = Object.fromEntries(TUTTI.map(s => [s.id, s]));

  // ---------- Le 3 forme scelte dal primo catalogo ----------
  const FORME = [
    { id: 'segnalibro', nome: 'Segnalibro', breve: 'Il rombo sotto diventa un nastro giallo da libro.',
      perche: 'È l\'unica forma che dice «studio» da sola: il nastro è il segnalibro dei PDF e ha il giallo dell\'evidenziatore. Il nastro si muove (dondola quando è felice, cade quando dorme) senza aggiungere segni.' },
    { id: 'robusta', nome: 'Robusta', breve: 'Anello spesso e stella più piccola.',
      perche: 'La più leggibile a 24–28 px, dove vive quasi sempre (tasto, intestazioni, menu). Tratti spessi, nessun dettaglio fine: tiene anche sui telefoni con lo schermo poco nitido.' },
    { id: 'manine', nome: 'Manine', breve: 'Due mani al posto dei rombi laterali.',
      perche: 'La più espressiva: le mani fanno metà del lavoro (all\'orecchio quando ascolta, al mento quando pensa, indicano nel «Fammelo vedere»). Utile se la mascotte deve insegnare.' },
  ];
  const SCARTATE = [
    ['Originale', 'è la base di Segnalibro e Robusta, che la migliorano ciascuna in una direzione'],
    ['Leggera', 'la stella grande e l\'anello sottile si perdono a 24 px'],
    ['Occhi tondi', 'perde il sorriso a mezzaluna, il tratto più riconoscibile del concept'],
    ['Punta di matita', 'a 24 px la matita diventa una goccia scura'],
    ['Monolinea', 'resta come icona da menu, non regge le espressioni'],
  ];

  // ---------- Palette (resa Carta) ----------
  const PALETTE = {
    petrolio: { nome: '11 Carta petrolio', nota: 'predefinita del primo catalogo',
      chiaro: { viso: '#fdfbf7', corpo: '#0f6e78', occhi: '#1f1b16', acc: '#ffe27a', dett: '#5fb9c1', linea: '#1f1b16', segno: '#0f6e78', bolla: '#fdfbf7', err: '#b3261e' },
      scuro: { viso: '#262421', corpo: '#5fb9c1', occhi: '#efe9de', acc: '#ffe27a', dett: '#0f6e78', linea: '#0b0a09', segno: '#5fb9c1', bolla: '#262421', err: '#ff8f84' } },
    inchiostro: { nome: '12 Inchiostro', nota: 'nuova, da confermare',
      chiaro: { viso: '#fdfbf7', corpo: '#1f1b16', occhi: '#1f1b16', acc: '#ffe27a', dett: '#0f6e78', linea: '#1f1b16', segno: '#1f1b16', bolla: '#fdfbf7', err: '#b3261e' },
      scuro: { viso: '#262421', corpo: '#efe9de', occhi: '#efe9de', acc: '#ffe27a', dett: '#5fb9c1', linea: '#0b0a09', segno: '#efe9de', bolla: '#262421', err: '#ff8f84' } },
    teal: { nome: '07 Teal petrolio · Carta', nota: 'la 07 del concept, tolto il neon',
      chiaro: { viso: '#f2fbfa', corpo: '#00777a', occhi: '#003b4d', acc: '#b3ffe6', dett: '#58e0d0', linea: '#003b4d', segno: '#00777a', bolla: '#f2fbfa', err: '#b3261e' },
      scuro: { viso: '#10292c', corpo: '#58e0d0', occhi: '#e0ffff', acc: '#b3ffe6', dett: '#00777a', linea: '#061a1e', segno: '#58e0d0', bolla: '#10292c', err: '#ff8f84' } },
  };
  function palette(el, id, tema) {
    const v = PALETTE[id][tema];
    Object.entries(v).forEach(([k, x]) => el.style.setProperty('--m-' + k, x));
  }

  // ---------- Disegno ----------
  const VB = '-10 -8 120 114', VB_STRETTA = '8 4 84 100';
  const STELLA = 'M50 9Q52.4 28.6 66 31Q52.4 33.4 50 49Q47.6 33.4 34 31Q47.6 28.6 50 9Z';
  function mano(destra) {
    return '<rect class="m-mano" x="-6" y="-6" width="12" height="12" rx="5"/>' +
      '<rect class="m-mano" x="' + (destra ? -3.3 : -1.3) + '" y="-9.5" width="4.6" height="7.5" rx="2.3"/>' +
      (destra ? '<rect class="m-mano" data-v="indica" x="3" y="-2.3" width="11" height="4.6" rx="2.3"/>' : '');
  }
  const CORIANDOLI = [[-0.4, 32.6, 33.6, 4.2, 'r', 'c1'], [12, 6, 26.6, 23.8, 'c', 'c2'], [27.6, -5.4, 14, 30.8, 'r', 'c3'], [70, -5, -14, 31.5, 'c', 'c1'],
    [87.6, 20.6, -28, 12.6, 'r', 'c2'], [104, 50, -37.8, -7, 'c', 'c3'], [94.6, 78.6, -32.9, -28, 'r', 'c1'], [3, 78, 32.9, -26.6, 'c', 'c2']]
    .map(([x, y, dx, dy, t, c]) => t === 'r'
      ? '<rect class="x-cor ' + c + '" data-v="traguardo" x="' + x + '" y="' + y + '" width="4.8" height="2.8" rx=".6" style="--dx:' + dx + 'px;--dy:' + dy + 'px"/>'
      : '<circle class="x-cor ' + c + '" data-v="traguardo" cx="' + x + '" cy="' + y + '" r="2" style="--dx:' + dx + 'px;--dy:' + dy + 'px"/>').join('');

  function svg(stato, o) {
    o = o || {};
    const forma = o.forma || 'segnalibro', misura = o.misura || 64, piccola = o.piccola != null ? o.piccola : misura <= 40;
    const nome = (PER_ID[stato] || PER_ID.neutra).nome;
    let s = '<g class="m-tutta">';
    if (forma === 'segnalibro') s += '<g class="m-nastro-g"><path class="m-nastro" d="M43 76h14v28l-7-5.5-7 5.5Z"/></g>';
    s += '<circle class="m-bordo" cx="50" cy="57" r="29"/><circle class="m-viso" cx="50" cy="57" r="26"/><circle class="m-anello" cx="50" cy="57" r="29"/>';
    if (forma !== 'manine') s += '<path class="m-f1" d="M11 57 21 50.5 29 57 21 63.5Z"/><path class="m-f1" d="M89 57 79 50.5 71 57 79 63.5Z"/>';
    if (forma !== 'segnalibro') s += '<path class="m-f1" d="M50 78 56 87.5 50 97 44 87.5Z"/><path class="m-f2" d="M44 87.5H56L50 97Z"/>';
    s += '<g' + (forma === 'robusta' ? ' style="transform-box:view-box;transform-origin:0 0" transform="translate(50 32) scale(.8) translate(-50 -29)"' : '') + '><g class="m-stella"><path class="m-st" d="' + STELLA + '"/></g></g>';
    s += '<g class="m-occhi">' +
      '<path class="m-oc" data-v="neutra parla felice incoraggia traguardo confusa" d="M32 61Q39 50.5 46 61"/>' +
      '<path class="m-oc" data-v="neutra parla felice incoraggia traguardo" d="M54 61Q61 50.5 68 61"/>' +
      '<circle class="m-oc m-pieno" data-v="ascolto errore indica" cx="39" cy="58" r="4.4"/><circle class="m-oc m-pieno" data-v="ascolto errore indica" cx="61" cy="58" r="4.4"/>' +
      '<circle class="m-oc m-pieno" data-v="pensa" cx="41.5" cy="55" r="4"/><circle class="m-oc m-pieno" data-v="pensa" cx="63.5" cy="55" r="4"/>' +
      '<path class="m-oc" data-v="confusa" d="M54 59q3.5-5 7 0t7 0"/>' +
      '<path class="m-oc" data-v="dorme" d="M32 59Q39 64 46 59M54 59Q61 64 68 59"/>' +
      '</g>';
    s += '<path class="m-oc" style="stroke-width:3.4" data-v="felice incoraggia" d="M44.5 68.5Q50 73.5 55.5 68.5"/>' +
      '<path class="m-pieno" data-v="traguardo" d="M43 67.5Q50 77.5 57 67.5Z"/>' +
      '<ellipse class="m-pieno m-bocca-p" data-v="parla" cx="50" cy="70" rx="3.6" ry="3"/>' +
      '<path class="m-oc" style="stroke-width:2.8" data-v="errore" d="M43.5 71.5q1.6-2.4 3.25 0t3.25 0t3.25 0t3.25 0"/>' +
      '<path class="m-oc" style="stroke-width:3" data-v="pensa" d="M47 70.5h7"/>' +
      '<path class="m-oc" style="stroke-width:3" data-v="confusa" d="M45 71.5l9-2.2"/>' +
      '<path class="m-guance" data-v="felice incoraggia traguardo" d="M29 67a4.5 2.6 0 1 0 9 0a4.5 2.6 0 1 0-9 0M62 67a4.5 2.6 0 1 0 9 0a4.5 2.6 0 1 0-9 0"/>';
    if (forma === 'manine') {
      s += '<g transform="translate(86 70)"><g class="m-posa mp-d"><g class="ma-d">' + mano(true) + '</g></g></g>' +
        '<g transform="translate(14 70)"><g class="m-posa mp-s"><g class="ma-s">' + mano(false) + '</g></g></g>';
    }
    s += '</g>';
    // segni attorno: dicono lo stato anche a 24 px
    s += '<path class="m-x x-onda" data-v="ascolto" d="M5 48Q.5 57 5 66M95 48Q99.5 57 95 66"/>' +
      '<path class="m-x x-onda x-onda2" data-v="ascolto" d="M-2 42Q-8.5 57-2 72M102 42Q108.5 57 102 72"/>' +
      '<circle class="m-x m-pieno x-p" data-v="pensa" cx="82" cy="13" r="2.8"/><circle class="m-x m-pieno x-p x-p2" data-v="pensa" cx="90.5" cy="7.5" r="3.2"/><circle class="m-x m-pieno x-p x-p3" data-v="pensa" cx="99.5" cy="1.5" r="3.6"/>' +
      '<path class="m-x x-voce" data-v="parla" d="M94 50q3.5 7 0 14"/><path class="m-x x-voce x-voce2" data-v="parla" d="M101 45q6 12 0 24"/>' +
      '<path class="m-sc x-s x-s1" data-v="felice traguardo" d="M6 15Q7.3 20.7 13 22Q7.3 23.3 6 29Q4.7 23.3 -1 22Q4.7 20.7 6 15Z"/>' +
      '<path class="m-sc x-s x-s2" data-v="felice traguardo" d="M93 1Q94.4 7.6 101 9Q94.4 10.4 93 17Q91.6 10.4 85 9Q91.6 7.6 93 1Z"/>' +
      '<path class="m-sc x-s x-s3 x-fine" data-v="felice traguardo" d="M103 31Q103.9 35.1 108 36Q103.9 36.9 103 41Q102.1 36.9 98 36Q102.1 35.1 103 31Z"/>' +
      '<g class="x-domanda" data-v="confusa"><path class="m-x" d="M85.5 5c0-6.5 11-6.5 11 0 0 4.4-5.5 4.9-5.5 9"/><circle class="m-x m-pieno" cx="91" cy="19.5" r="2"/></g>' +
      '<g class="x-esclama" data-v="errore"><path class="m-bolla" d="M85.9 12.1 80 20 89.6 14.4A10 10 0 1 0 85.9 12.1Z"/><path class="m-esc" d="M93-.5v6"/><circle class="m-esc m-pieno" cx="93" cy="10" r="1.8"/></g>' +
      '<path class="m-sc x-cuore" data-v="incoraggia" d="M92 19C85 14.5 82 11 82 7.2A5 5 0 0 1 92 5.6A5 5 0 0 1 102 7.2C102 11 99 14.5 92 19Z"/>' +
      CORIANDOLI +
      '<path class="m-x x-z" data-v="dorme" d="M78 12h6l-6 7h6"/><path class="m-x x-z x-z2" data-v="dorme" d="M89-3h8.5L89 7h8.5"/>' +
      '<path class="m-x x-freccia" data-v="indica" d="M43 101l7 5 7-5"/>';
    const aria = o.decor ? ' aria-hidden="true" focusable="false"' : ' role="img" aria-label="Bussola, ' + nome.toLowerCase() + '"';
    return '<svg class="m2 f-' + forma + (piccola ? ' m2--piccola' : '') + (o.gioca ? ' gioca' : '') + '" data-stato="' + stato + '" style="--m:' + misura + 'px" viewBox="' +
      (piccola ? VB_STRETTA : VB) + '"' + aria + '>' + s + '</svg>';
  }

  // visibilità delle parti per stato (una regola per stato)
  const stile = document.createElement('style');
  stile.textContent = TUTTI.map(x => '.m2[data-stato=' + x.id + '] [data-v~=' + x.id + ']').join(',') + '{display:inline}';
  document.head.append(stile);

  // ---------- Animazione ----------
  const ridotto = () => document.documentElement.classList.contains('ridotto') || matchMedia('(prefers-reduced-motion: reduce)').matches;
  const timer = new WeakMap();
  function gioca(el, on) {
    const lista = el.classList && el.classList.contains('m2') ? [el] : Array.from(el.querySelectorAll('.m2'));
    lista.forEach(s => {
      clearTimeout(timer.get(s));
      s.classList.remove('gioca');
      if (on === false) return;
      s.getBoundingClientRect();
      s.classList.add('gioca');
      const d = (PER_ID[s.dataset.stato] || {}).ms;
      if (d) timer.set(s, setTimeout(() => s.classList.remove('gioca'), d + 160));
    });
  }
  function cambia(el, stato, anima) {
    const lista = el.classList && el.classList.contains('m2') ? [el] : Array.from(el.querySelectorAll('.m2'));
    lista.forEach(s => {
      s.dataset.stato = stato;
      if (s.hasAttribute('aria-label')) s.setAttribute('aria-label', 'Bussola, ' + PER_ID[stato].nome.toLowerCase());
    });
    if (anima !== false) gioca(el); else lista.forEach(s => s.classList.remove('gioca'));
  }
  /** Sostituisce i segnaposto <span data-m2="stato" data-forma data-misura data-piccola data-decor data-gioca data-tocco>. */
  function monta(root) {
    (root || document).querySelectorAll('[data-ico]').forEach(el => { el.insertAdjacentHTML('afterbegin', ico(el.dataset.ico)); el.removeAttribute('data-ico'); });
    (root || document).querySelectorAll('[data-m2]').forEach(el => {
      const o = { forma: el.dataset.forma, misura: +el.dataset.misura || 64, decor: el.hasAttribute('data-decor'), gioca: el.hasAttribute('data-gioca') };
      if (el.hasAttribute('data-piccola')) o.piccola = el.dataset.piccola !== 'no';
      el.innerHTML = svg(el.dataset.m2, o);
      el.removeAttribute('data-m2');
      el.classList.add('m2-posto');
      if (el.hasAttribute('data-tocco')) el.addEventListener('click', () => gioca(el.firstChild));
    });
  }

  // ---------- Icone (set dell'app, tratto 1.6) ----------
  const ICO = {
    oggi: '<path d="M4 11l8-7 8 7v8a1 1 0 0 1-1 1h-4v-6h-6v6H5a1 1 0 0 1-1-1z"/>',
    cal: '<rect x="3.5" y="5" width="17" height="15" rx="2.5"/><path d="M3.5 10h17M8 3v4M16 3v4"/>',
    studio: '<path d="M3 8.5l9-4.5 9 4.5-9 4.5z"/><path d="M7 11v5c1.5 1.6 3.2 2.3 5 2.3s3.5-.7 5-2.3v-5M21 8.5V14"/>',
    appunti: '<path d="M5 4.5h11.5l2.5 2.5v12.5H5z"/><path d="M8.5 9h7M8.5 12.5h7M8.5 16h4"/>',
    altro: '<circle cx="12" cy="12" r="3"/><path d="M12 2.5v3M12 18.5v3M2.5 12h3M18.5 12h3M5.3 5.3l2.1 2.1M16.6 16.6l2.1 2.1M5.3 18.7l2.1-2.1M16.6 7.4l2.1-2.1"/>',
    cerca: '<circle cx="11" cy="11" r="6.5"/><path d="M16 16l4.5 4.5"/>',
    campana: '<path d="M6 16.5V11a6 6 0 0 1 12 0v5.5l1.5 2h-15zM10 20.5a2 2 0 0 0 4 0"/>',
    x: '<path d="M6 6l12 12M18 6L6 18"/>',
    dx: '<path d="M9.5 5l7 7-7 7"/>',
    sx: '<path d="M14.5 5l-7 7 7 7"/>',
    giu: '<path d="M6 9.5l6 6 6-6"/>',
    indietro: '<path d="M19 12H5M11 6l-6 6 6 6"/>',
    sole: '<circle cx="12" cy="12" r="4"/><path d="M12 2.5v2M12 19.5v2M2.5 12h2M19.5 12h2M5.3 5.3l1.4 1.4M17.3 17.3l1.4 1.4M5.3 18.7l1.4-1.4M17.3 6.7l1.4-1.4"/>',
    luna: '<path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5Z"/>',
    moto: '<path d="M3 12h3l2-5 4 10 2-5h7"/>',
    fermo: '<path d="M3 12h18"/>',
    play: '<path d="M8 5.5v13l10.5-6.5Z"/>',
    stop: '<rect x="6.5" y="6.5" width="11" height="11" rx="2"/>',
    mic: '<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21"/>',
    invia: '<path d="M5 12h14M13 6l6 6-6 6"/>',
    voce: '<path d="M4 9.5h3.5L12 5.5v13l-4.5-4H4z"/><path d="M15.5 9a4 4 0 0 1 0 6M18 6.5a7.5 7.5 0 0 1 0 11"/>',
    matita: '<path d="M4 20l1-4.5L15.5 5a2.1 2.1 0 0 1 3 3L8 18.5z"/><path d="M13.5 7l3 3"/>',
    quiz: '<rect x="4" y="4" width="16" height="16" rx="3"/><path d="M9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.6.3-1 .8-1 1.5v.4M12 16.6v.1"/>',
    carte: '<rect x="3.5" y="7" width="13" height="13" rx="2.5"/><path d="M7.5 7V5.5A1.5 1.5 0 0 1 9 4h10a1.5 1.5 0 0 1 1.5 1.5v10A1.5 1.5 0 0 1 19 17h-2.5"/>',
    salvagente: '<circle cx="12" cy="12" r="8.5"/><circle cx="12" cy="12" r="3.5"/><path d="M6 6l3.5 3.5M18 6l-3.5 3.5M6 18l3.5-3.5M18 18l-3.5-3.5"/>',
    libro: '<path d="M4 5.5A1.5 1.5 0 0 1 5.5 4H19v14H5.5A1.5 1.5 0 0 0 4 19.5z"/><path d="M4 19.5A1.5 1.5 0 0 0 5.5 21H19v-3"/>',
    piu: '<path d="M12 5v14M5 12h14"/>',
    spunta: '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
    chiave: '<circle cx="8" cy="15" r="4"/><path d="M11 12l8.5-8.5M16.5 6.5l2.5 2.5M14.5 8.5l2 2"/>',
    rete: '<path d="M3 9.5a14 14 0 0 1 18 0M6.5 13a9 9 0 0 1 11 0M10 16.5a4 4 0 0 1 4 0"/><path d="M4 4l16 16"/>',
    errori: '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5v5.5M12 16.3v.2"/>',
    timer: '<circle cx="12" cy="13" r="7.5"/><path d="M12 9v4l2.5 2M9.5 3h5"/>',
    evidenzia: '<path d="M9 15l-3 3h4l1.5-1.5M9 15l7.5-7.5a2 2 0 0 1 3 3L12 18z"/><path d="M4 21h16"/>',
    copia: '<rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V5.5A1.5 1.5 0 0 0 14.5 4h-9A1.5 1.5 0 0 0 4 5.5v9A1.5 1.5 0 0 0 5.5 16H8"/>',
    lista: '<path d="M9 6.5h11M9 12h11M9 17.5h11M4.5 6.5h.1M4.5 12h.1M4.5 17.5h.1"/>',
    ripeti: '<path d="M4 12a8 8 0 0 1 14-5l2 2M20 12a8 8 0 0 1-14 5l-2-2M20 4v5h-5M4 20v-5h5"/>',
    scarica: '<path d="M12 4v11M7 10.5l5 5 5-5M5 20h14"/>',
    occhio: '<path d="M2.5 12s3.5-6.5 9.5-6.5S21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12z"/><circle cx="12" cy="12" r="3"/>',
    tastiera: '<rect x="3" y="6" width="18" height="12" rx="2"/><path d="M7 10h.1M10.5 10h.1M14 10h.1M17 10h.1M8 14.5h8"/>',
  };
  function ico(n, cls) { return '<svg class="icona' + (cls ? ' ' + cls : '') + '" viewBox="0 0 24 24" aria-hidden="true">' + ICO[n] + '</svg>'; }

  // ---------- Tema e movimento (testata) ----------
  const q = new URLSearchParams(location.search);
  function tema(t) {
    document.documentElement.dataset.tema = t;
    document.querySelectorAll('[data-segue-tema]').forEach(el => { el.dataset.tema = t; });
    const b = document.getElementById('b-tema');
    if (b) { b.setAttribute('aria-pressed', t === 'scuro'); b.setAttribute('aria-label', t === 'scuro' ? 'Tema chiaro' : 'Tema scuro'); b.innerHTML = ico(t === 'scuro' ? 'sole' : 'luna'); }
    document.querySelectorAll('[data-scegli-tema]').forEach(x => x.setAttribute('aria-pressed', x.dataset.scegliTema === t));
    document.dispatchEvent(new CustomEvent('m2:tema', { detail: t }));
  }
  function moto(rid) {
    document.documentElement.classList.toggle('ridotto', rid);
    const b = document.getElementById('b-moto');
    if (b) { b.setAttribute('aria-pressed', rid); b.innerHTML = ico(rid ? 'fermo' : 'moto'); }
    document.querySelectorAll('[data-scegli-moto]').forEach(x => x.setAttribute('aria-pressed', (x.dataset.scegliMoto === 'ridotto') === rid));
    document.querySelectorAll('[data-moto-stato]').forEach(x => { x.textContent = rid ? 'Movimento ridotto: le facce cambiano all\'istante, senza animazione.' : 'Movimento normale: ogni cambio di stato si anima per al massimo 300 ms a passo.'; });
    document.dispatchEvent(new CustomEvent('m2:moto', { detail: rid }));
  }
  function avvia() {
    tema(q.get('tema') === 'scuro' ? 'scuro' : 'chiaro');
    moto(q.get('moto') === 'ridotto');
    const bt = document.getElementById('b-tema'), bm = document.getElementById('b-moto');
    if (bt) bt.addEventListener('click', () => tema(document.documentElement.dataset.tema === 'scuro' ? 'chiaro' : 'scuro'));
    if (bm) bm.addEventListener('click', () => moto(!document.documentElement.classList.contains('ridotto')));
    document.querySelectorAll('[data-scegli-tema]').forEach(x => x.addEventListener('click', () => tema(x.dataset.scegliTema)));
    document.querySelectorAll('[data-scegli-moto]').forEach(x => x.addEventListener('click', () => moto(x.dataset.scegliMoto === 'ridotto')));
    // tendine della pagina: si chiudono dopo la scelta, toccando fuori o con Esc
    document.querySelectorAll('details.tendina').forEach(d => {
      d.addEventListener('click', e => { if (e.target.closest('.voce')) d.open = false; });
      document.addEventListener('click', e => { if (d.open && !d.contains(e.target)) d.open = false; });
      d.addEventListener('keydown', e => { if (e.key === 'Escape' && d.open) { d.open = false; d.querySelector('summary').focus(); } });
    });
    monta(document);
  }

  // ---------- Menu tenuto premuto (come lungo() di src/08-lungo.ts) ----------
  let aperto = null;
  function chiudiMenu(rifocus) {
    if (!aperto) return;
    const { m, el } = aperto; aperto = null; m.remove();
    if (rifocus) el.focus();
  }
  function apriMenu(el, voci, titolo) {
    chiudiMenu();
    const box = el.closest('.tel') || document.body;
    const r = el.getBoundingClientRect(), rb = box.getBoundingClientRect();
    const m = document.createElement('div');
    m.className = 'menu-lungo'; m.setAttribute('role', 'menu'); m.setAttribute('aria-label', titolo);
    m.innerHTML = '<div class="tit">' + svg('neutra', { misura: 24, decor: true }) + titolo + '</div>' +
      voci.slice(0, 6).map((v, i) => '<button type="button" role="menuitem" data-i="' + i + '">' + ico(v.ic) + v.t + '</button>').join('');
    box.append(m);
    const sopra = r.top - rb.top > rb.height / 2, destra = r.left - rb.left > rb.width / 2;
    const w = 260, h = m.offsetHeight;
    let x = destra ? r.right - rb.left - w : r.left - rb.left;
    x = Math.max(8, Math.min(x, rb.width - w - 8));
    const y = sopra ? r.top - rb.top - h - 8 : r.bottom - rb.top + 8;
    m.style.left = x + 'px'; m.style.top = Math.max(8, y) + 'px';
    m.style.setProperty('--da', (sopra ? 'bottom ' : 'top ') + (destra ? 'right' : 'left'));
    m.addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; const v = voci[+b.dataset.i]; chiudiMenu(true); if (v.f) v.f(); });
    m.addEventListener('keydown', e => {
      const bs = Array.from(m.querySelectorAll('button')), i = bs.indexOf(document.activeElement);
      if (e.key === 'Escape') { e.preventDefault(); chiudiMenu(true); }
      else if (e.key === 'ArrowDown') { e.preventDefault(); bs[(i + 1) % bs.length].focus(); }
      else if (e.key === 'ArrowUp') { e.preventDefault(); bs[(i - 1 + bs.length) % bs.length].focus(); }
    });
    aperto = { m, el };
    m.querySelector('button').focus();
  }
  document.addEventListener('pointerdown', e => { if (aperto && !aperto.m.contains(e.target) && e.target !== aperto.el) chiudiMenu(); });
  function lungo(el, voci, titolo) {
    let t = 0, fatto = false;
    const vv = () => (typeof voci === 'function' ? voci() : voci);
    el.addEventListener('pointerdown', () => { fatto = false; clearTimeout(t); t = setTimeout(() => { fatto = true; apriMenu(el, vv(), titolo); }, 480); });
    ['pointerup', 'pointerleave', 'pointercancel'].forEach(n => el.addEventListener(n, () => clearTimeout(t)));
    el.addEventListener('click', e => { if (fatto) { e.preventDefault(); e.stopImmediatePropagation(); fatto = false; } }, true);
    el.addEventListener('contextmenu', e => { e.preventDefault(); clearTimeout(t); apriMenu(el, vv(), titolo); });
    el.addEventListener('keydown', e => { if ((e.shiftKey && e.key === 'F10') || e.key === 'ContextMenu') { e.preventDefault(); apriMenu(el, vv(), titolo); } });
  }

  window.M2 = { STATI, EXTRA, TUTTI, PER_ID, FORME, SCARTATE, PALETTE, palette, svg, gioca, cambia, monta, ico, ICO, tema, moto, avvia, lungo, apriMenu, chiudiMenu, ridotto };
})();
