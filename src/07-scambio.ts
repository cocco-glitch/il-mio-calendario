// 07-scambio.ts — trasferimento sicuro (21/12/2026, progetto approvato dall'utente, via B): UNA riga di stato, uguale nella PWA e
// nell'artefatto, per i due modi di passare i dati: il ponte su Drive (07-ponte.ts) e il file («Porta nella PWA» nell'artefatto,
// «Prendi da Claude» nella PWA, 07-backup.ts). «Ultimo scambio con l'artefatto: ricevuti N alle hh:mm, mandati M alle hh:mm.»
// Prende il posto di «Dati per Claude aggiornati…» (PWA) e «Ultimo invio alla PWA…» (artefatto): prima erano due righe diverse e
// l'utente non capiva cosa fosse arrivato. Nel bundle principale: la leggono drive-pwa.js e fonti-drive.js, la scrivono anche backup.js.
const Scambio = (() => {
  const K = 'imc-scambio';
  type Lato = { n: number; t: number };
  const leggi = (): Record<string, Lato> => { try { return JSON.parse(localStorage.getItem(K) || '{}') || {}; } catch (_) { return {}; } };
  /** r = ricevuti, m = mandati: quanti record e quando (ponte e file insieme: vale l'ultimo). */
  function segna(k: 'r' | 'm', n: number, t = Date.now()): void {
    const s = leggi(); s[k] = { n, t };
    try { localStorage.setItem(K, JSON.stringify(s)); } catch (_) { /* memoria piena: la riga resta quella di prima */ }
    // le righe già a schermo si aggiornano da sole (scheda Google Drive aperta mentre arriva o parte qualcosa)
    document.querySelectorAll('.ponte-esito').forEach(x => { x.textContent = typeof Ponte !== 'undefined' ? Ponte.esito() : riga(); });
    if (typeof DrivePwa !== 'undefined') DrivePwa.aggiornaRiga();
  }
  const detto = (t: number): string => { const d = new Date(t); return (ymd(d) === ymd(new Date()) ? '' : 'il ' + d.getDate() + '/' + (d.getMonth() + 1) + ' ') + 'alle ' + hm(d); };
  function riga(): string {
    const s = leggi(), con = IN_ARTEFATTO ? 'la PWA' : 'l’artefatto';
    const p = ([['r', 'ricevuti'], ['m', 'mandati']] as const).filter(([k]) => s[k] && s[k].t).map(([k, w]) => w + ' ' + s[k].n + ' ' + detto(s[k].t));
    return p.length ? 'Ultimo scambio con ' + con + ': ' + p.join(', ') + '.' : 'Ancora nessuno scambio con ' + con + '.';
  }
  return { segna, riga, quando: (k: 'r' | 'm'): number => leggi()[k]?.t || 0 };
})();
