// D5.4 (03/12/2026) pilota degli Appunti, nato in direzione B «Vivace» (ritirata il 13/12/2026: aspetto dai token di A), dietro «Nuovo aspetto (prova)». Caricato da oggi-pilota all'apertura di un appunto.
// Solo UI, regola «menu + tutorial»: barra del testo da 7 a 5 pulsanti (✨ e 🎙 passano nel menu ▾; i pulsanti restano nascosti, li tocca
// il menu e l'assistente vocale). La barra della penna a gruppi (cerchio dei colori, penna toccata di nuovo) è passata nella barra vera
// (intervento F, 09/12): qui non si tocca più. Non cambia tratti, testo, salvataggi né preferenze.
const AppuntiPilota = (() => {
  function testo(v: HTMLElement): void {
    const b = v.querySelector<HTMLElement>('.appunto-barra');
    if (!b || b.classList.contains('mp')) return;
    b.classList.add('mp');
    // 11/12: ✨ e 🎙 sono nella ▾ della barra vera per tutti (07-appunti.ts); qui resta solo il segno «mp» (il tutorial «apstrumenti» lo apre l'editor)
  }
  return {
    /** `v` = visore dell'appunto: decora subito e a ogni ridisegno delle barre (cambio modo, colore, strumento). */
    aggancia(v: HTMLElement): void {
      const tutto = () => testo(v);
      tutto();
      new MutationObserver(tutto).observe(v, { childList: true, subtree: true });
    },
  };
})();
