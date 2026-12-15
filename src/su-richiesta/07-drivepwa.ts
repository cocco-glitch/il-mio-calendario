// 07-drivepwa.ts — 15/12 (allineamento del ponte, interventi I1–I2): corpo della scheda «Google Drive» della PWA collegata, uscito da
// 08-viste.ts per fare spazio in app.js (dentro Claude la scheda la disegna Artefatto.schedaDrive). Chunk drive-pwa.js, caricato
// all'apertura di Altro › I miei dati con Drive collegato. Testi, pulsanti e uscita sono quelli di prima; in più la riga del ponte.
const DrivePwa = (() => {
  /** I2: quando i dati sono andati a Claude (07-ponte.ts scrive «imc-ponte».t a ogni scrittura o controllo senza cambi). */
  function rigaPonte(): string {
    let t = 0;
    try { t = Number(JSON.parse(localStorage.getItem('imc-ponte') || '{}').t) || 0; } catch (_) { /* illeggibile: come mai mandati */ }
    if (!t) return 'Dati per Claude: partono con la prossima sincronizzazione.';
    const d = new Date(t), quando = ymd(d) === ymd(new Date()) ? 'alle ' + hm(d) : 'il ' + d.getDate() + '/' + (d.getMonth() + 1) + ' alle ' + hm(d);
    return 'Dati per Claude aggiornati ' + quando + '. Partono al massimo ogni 10 minuti; «Sincronizza ora» li manda subito.';
  }
  function scheda(box: HTMLElement): void {
    box.replaceChildren(
      h('div.tenue.piccolo', null, 'Account: ' + Drive.stato.email + '. Dati in "Calendario personale/dati", backup giornaliero in "backup" (ultimi 30). L\'app non elimina mai file: al massimo li sposta in "_cestino app".'),
      h('div.tenue.piccolo', { 'data-ponte': '' }, rigaPonte()),
      h('div.bottoni', null,
        h('button.btn', { onclick: () => Drive.syncOra() }, 'Sincronizza ora'),   // U-116: prima con lo stato diverso da «ok» (es. modifiche in attesa) apriva l'accesso a Google
        // U-168: un solo comando d'uscita (prima anche in «Dispositivi riconosciuti»)
        h('button.btn.neutro', { 'aria-label': 'Esci da questo dispositivo', onclick: () => chiedi('Uscire dall\'account su questo dispositivo?', [{ testo: 'Esci e cancella i dati da qui', valore: 'via', pericolo: true }, { testo: 'Esci soltanto', valore: 'esci' }], 'Prima l\'app invia a Drive le ultime modifiche; se non ci riesce, non cancella nulla.').then(s => { if (s) Privacy.esci(s === 'via'); }) }, 'Esci')),   // 🟡 1 del ponte: «Esci» sta sulla riga di «Sincronizza ora» a 360 px; il nome completo resta per i lettori di schermo
      Privacy.sezione());
  }
  /** Dopo una scrittura del ponte: la riga si aggiorna anche con la scheda già aperta. */
  function aggiornaRiga(): void { document.querySelectorAll('[data-ponte]').forEach(e => { e.textContent = rigaPonte(); }); }
  return { scheda, rigaPonte, aggiornaRiga };
})();
