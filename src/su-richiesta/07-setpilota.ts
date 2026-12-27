// D5.7 (03/12/2026) pilota delle Impostazioni, nato in direzione B «Vivace» (ritirata il 13/12/2026: aspetto dai token di A). Sempre attivo dal 19/12.
// Solo UI: Altro › Studio e AI mostrava 10 impostazioni insieme, Altro › Calendario 15 (3 campi per categoria).
// Qui il raro si piega (tipo di materia, spiegazioni AI) e ogni categoria diventa una riga che apre un foglio
// con gli stessi campi di prima, spostati e non rifatti: gestori e salvataggio invariati.
const SetPilota = (() => {
  const aperte = new Set<string>();
  const aiuto = (id: string) => { if (!navigator.webdriver || (window as any).__aiutiAuto) setTimeout(() => conAiuti(() => Aiuti.uno(id), true), 700); };
  /** Piega un blocco sotto un titolo apribile; il riassunto dice cosa c'è dentro. */
  function piega(el: Element, t: string, sotto: string): void {
    const d = h('details.og-piega.set-piega', { open: aperte.has(t), ontoggle: () => { d.open ? aperte.add(t) : aperte.delete(t); } },
      h('summary', null, h('span', null, t, h('small.tenue', null, sotto)), icona('dx', 18))) as HTMLDetailsElement;
    el.replaceWith(d); d.append(el);
  }
  function studio(pag: HTMLElement): void {
    const mat = pag.querySelector('#sez-materie');   // D3: ganci per id, non per testo o posizione
    if (mat) { mat.querySelector('.gruppo-titolo')?.remove(); piega(mat, 'Tipo di materia', mat.querySelectorAll('select').length + ' materie · guida AI e controlli'); }
    const ai = pag.querySelector('#sez-ai');
    if (ai) { ai.querySelector(':scope > h2')?.remove(); piega(ai, 'Spiegazioni AI', IA.claude ? (IN_ARTEFATTO ? 'Claude dal tuo piano' : 'chiave Claude salvata') : IA.chiave('groq') ? 'chiave salvata' : 'nessuna chiave'); }
    aiuto('setpiega');
  }
  /** N59 (26/12): il layout nuovo si prova su questo dispositivo soltanto. Sta nel foglio «Barra e vista iniziale»: Studio e AI e Aspetto hanno già 7 impostazioni in vista. */
  function layout(): void {
    const f = document.querySelector('dialog.foglio-sfondo[open] .foglio .riga')?.parentElement; if (!f || f.querySelector('[data-layout]')) return;
    const r = riga('Nuovo layout (in prova)', selettore([['no', 'Spento'], ['si', 'Acceso']], vuoleRami() ? 'si' : 'no', function (this: HTMLSelectElement) {
      const si = this.value === 'si'; try { si ? localStorage.setItem('imc-rami', '1') : localStorage.removeItem('imc-rami'); } catch (_) { avviso('Questa finestra non permette di salvare la scelta.'); return; }
      (si ? caricaChunk('rami.js', () => typeof Rami !== 'undefined') : Promise.resolve()).then(disegna, (e: Error) => avviso('Non riesco a caricarlo: ' + e.message)); }));
    r.dataset.layout = ''; r.querySelector('select')!.style.flexShrink = '0'; f.prepend(r); aiuto('layout');   // col testo grande va a capo il nome, non si taglia «Spento»
  }
  function categorie(pag: HTMLElement): void {
    pag.querySelectorAll<HTMLElement>('.cat-riga').forEach(r => {
      const [col, nome] = r.querySelectorAll<HTMLInputElement>('input'), vis = r.querySelector<HTMLInputElement>('.interruttore input')!, via = r.querySelector<HTMLButtonElement>('.btn-ico')!;
      const voce = h('button.voce-lista.cat-voce', { type: 'button', onclick: () => {
        const f = foglio({ titolo: 'Categoria', corpo: h('div.gruppo', null, riga('Nome', nome), riga('Colore', col), riga('Nel calendario', vis.parentElement!)),
          elimina: () => { f.chiudi(); via.click(); }, allaChiusura: () => disegna() });
      } }, h('span.barra', { style: { background: col.value } }), h('span.voce-corpo', null, h('span.voce-titolo', null, nome.value), vis.checked ? null : h('span.voce-sotto', null, 'nascosta')), icona('dx', 18));
      r.replaceWith(voce);
    });
    if (pag.querySelector('.cat-voce')) aiuto('setcat');
  }
  return {
    disegna(main: HTMLElement): void {
      const pag = main.querySelector<HTMLElement>(':scope > .pagina.sotto');
      if (pag && UI.altroSez === 'aspetto') { const b = pag.querySelector<HTMLElement>('[aria-label^="Barra e vista iniziale"]'); if (b && !b.dataset.layout) { b.dataset.layout = '1'; b.addEventListener('click', layout); } return; }
      if (!pag || pag.classList.contains('set-pilota')) return;
      pag.classList.add('set-pilota');
      if (UI.altroSez === 'studio') studio(pag); else categorie(pag);
    },
  };
})();
