// 07-datapiano.ts — 26/12/2026: la data scelta in «Crea piano» (uscita da 07-pianiai.ts, spazio in app.js). Nel chunk piano-programma.js, che il wizard carica subito prima.
/** 22/12: con questa data non si crea un piano: lo dice e risponde true. Con una data passata rispondeva «Le ore non bastano» e proponeva di togliere unità. 26/12: qui da 07-pianiai.ts (spazio in app.js), lo usa solo il wizard. */
function dataPianoNo(d: string, giorni: number, chiudi?: () => void): boolean {
  const n = d && giorni ? giorniA(d) : NaN, no = isNaN(n) ? 'Scegli la data e almeno un giorno.' : n < 0 ? 'La data dell’esame è già passata (' + dataBreve(daYmd(d)) + '): scegline una fra almeno 3 giorni.'
    : n > 2 ? '' : 'L’esame è ' + ['oggi', 'domani', 'fra 2 giorni'][n] + ': un piano nuovo non fa in tempo a mettere lezioni, gli ultimi giorni servono a ripassare. Per un altro esame scegli una data fra almeno 3 giorni.';
  if (no) avviso(no, n >= 0 && chiudi ? 12000 : 4000, undefined, n >= 0 && chiudi ? [{ testo: 'Vai al ripasso', fn: () => { chiudi(); studioNuovo() ? vai('oggi') : vaiStudio('carte'); } }] : undefined); return !!no;
}
