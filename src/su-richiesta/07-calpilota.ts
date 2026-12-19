// D5.2 (03/12/2026) pilota di Piani e Calendario, nato in direzione B «Vivace» (ritirata il 13/12/2026: aspetto dai token di A). Dietro «Nuovo aspetto (prova)», agganciato da oggi-pilota.js.
// Solo UI, dopo il disegno. Nel Piano: Studia · Quiz · Sposta di ogni step vanno in un menu ⋯ (regola ⭐: a 360 px schiacciavano il titolo);
// il menu clicca i pulsanti originali, nascosti ma presenti, quindi nessuna azione è riscritta. Per giorno il conto «fatti/totali».
// Nel Calendario la griglia entra dal lato verso cui si va. Mai dati, spostamenti, spunte o eventi.
const CalPilota = (() => {
  let prima: { v: string; t: number } | null = null, fatti: { p: string; n: number } | null = null;
  function calendario(pag: HTMLElement): void {
    const ora = { v: UI.vista, t: UI.data.getTime() }, corpo = pag.lastElementChild;
    if (prima && prima.v === ora.v && prima.t !== ora.t && corpo) corpo.classList.add(ora.t > prima.t ? 'cl-da-dx' : 'cl-da-sx');
    prima = ora;
    // D5.8 (U1/U2): in settimana al massimo 2 voci «giorno» per colonna + «+N» che apre il giorno (a 360 px erano 7 chip alti 15 px)
    if (UI.vista !== 'giorno') pag.querySelectorAll<HTMLElement>('.gr-fascia-col').forEach((c, i) => {
      const ch = Array.from(c.children) as HTMLElement[];
      if (ch.length < 4) return;
      ch.slice(2).forEach(x => x.style.display = 'none');
      c.append(h('button.mese-chip.cl-piu', { 'aria-label': 'Altre ' + (ch.length - 2) + ' voci: apri il giorno', onclick: () => pag.querySelectorAll<HTMLElement>('.gr-giorno')[i]?.click() }, '+' + (ch.length - 2)));
    });
  }
  function piano(ag: HTMLElement): void {
    let n = 0;
    // redesign Piano (14/12): anche i giorni dentro la riga dei giorni passati (details.piano-passati)
    ag.querySelectorAll<HTMLElement>('.agenda-giorno').forEach(g => {
      // U-056 (08/12): il ⋯ delle azioni ora nasce con la riga (MenuLungo.tendinaVoce), per tutti: qui resta solo il conteggio
      const sp = g.querySelectorAll('.spunta'), on = g.querySelectorAll('.spunta.on').length;
      n += on;
      // 14/12 effetti: il conto «fatti/totali» del giorno scorre quando una spunta lo cambia (rullo)
      if (sp.length) g.querySelector('.agenda-data')?.append(h('span.cl-conto' + (on === sp.length ? '.ok' : ''), null, rullo('cl-' + (UI.studioPiano || '') + (g.dataset.data || g.querySelector('.agenda-data')?.textContent || ''), on === sp.length ? '✓ fatto' : on + '/' + sp.length)));
    });
    const p = UI.studioPiano || '';
    if (fatti && fatti.p === p && n > fatti.n) Tocco.suono('giusta');
    fatti = { p, n };
  }
  return {
    disegna(main: HTMLElement): void {
      const pag = main.querySelector<HTMLElement>(':scope > .pagina.cal');
      if (UI.scheda !== 'cal') prima = null;
      if (UI.scheda === 'cal' && pag && !pag.classList.contains('cl-pilota')) { pag.classList.add('cl-pilota'); calendario(pag); }
      if (UI.scheda !== 'studio' || vistaStudioBase() !== 'piano') return;
      main.querySelectorAll<HTMLElement>('.agenda:not(.cl-piano)').forEach(ag => {
        if (!ag.querySelector('.voce-lista.task') || ag.parentElement?.closest('.agenda')) return;   // l'agenda annidata la conta quella esterna
        ag.classList.add('cl-piano'); piano(ag);
      });
    },
  };
})();
