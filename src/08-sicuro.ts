// 08-sicuro.ts — R2 (23/12): avvio sicuro. Se la prima schermata cade per un dato, l'app riparte senza quel record e lo dice; se cade una schermata aperta dopo,
// il pannello dice quale record è e chiede se metterlo da parte (nasconderlo ovunque per una sola schermata lo decide chi usa l'app).
// Come si trova: si ridisegna nascondendo i record a metà a metà (14 prove con 12.000 record), senza salvare niente. Se cade anche senza dati è un difetto
// dell'app, non un record: resta il pannello di prima. Il record non si tocca: resta su Drive e nel backup, e torna con «Rimetti» o con una versione nuova.
// Limite: ciò che una schermata disegna più tardi (moduli su richiesta) non passa di qui. Test: avvio_sicuro.py
const Sicuro = (() => {
  const MASSIMO = 3, FERMI = new Set(['impostazioni', 'categoria', 'dispositivo', 'migrazione']);
  /** I record che fanno cadere `prova`, al più 3; [] = non dipende dai record, o ne servirebbero troppi. */
  function colpevoli(prova: () => void): Rec[] {
    const l = Stato.esporta().filter(r => !FERMI.has(r.type)).sort((a, b) => (a.updatedAt || 0) - (b.updatedAt || 0)), via = new Set<string>(), out: Rec[] = [];
    const passa = (n: number) => Stato.senza(new Set([...via, ...l.slice(0, n).map(r => r.id)]), prova);
    if (!passa(l.length)) return [];
    while (!passa(0)) {
      if (out.length === MASSIMO) return [];
      let no = 0, si = l.length; while (si - no > 1) { const m = (no + si) >> 1; if (passa(m)) si = m; else no = m; }   // il più piccolo gruppo da nascondere finisce con il colpevole
      out.push(l[si - 1]); via.add(l[si - 1].id);
    }
    return out;
  }
  const TIPI: Record<string, string> = { evento: 'evento', task: 'promemoria', appunto: 'appunto', nota: 'appunto', esame: 'esame', pacchetto: 'corso o piano', innesto: 'argomento', mappa: 'mappa', libro: 'libro', lezione: 'lezione', carta: 'flashcard', mazzo: 'mazzo', qcreato: 'quiz', memoria: 'ripasso', simulazione: 'simulazione' };
  function nome(r: Rec): string { const t = String(r.titolo || r.nome || r.contenuto?.titolo || r.f || '').slice(0, 50); return (TIPI[r.type] || 'dato «' + r.type + '»') + (t ? ' «' + t + '»' : ''); }
  /** Mette da parte e lo dice, con «Rimetti». */
  async function togli(l: Rec[]): Promise<void> {
    const p = l.map(r => { Registro.errore('dati', nome(r) + ' (' + r.id + ') messo da parte: faceva cadere una schermata', 'avviso'); return Stato.guasta(r.id); });   // fuori dalla memoria subito
    detto(l); await Promise.all(p);
  }
  async function rimetti(l: Rec[]): Promise<void> { for (const r of l) await Stato.rimetti(r.id); }
  /** Altro › Dati e backup: c'è solo se qualcosa è da parte. */
  function riga(): HTMLElement | null {
    const l = Stato.daParte(); return l.length ? scheda('Messi da parte', h('div', { 'data-da-parte': '' }, h('p.tenue.piccolo', null, 'Facevano cadere una schermata. Tornano da soli con una versione nuova dell’app.'),
      ...l.map(r => h('div.widget-riga', null, h('span.nome', null, nome(r)), h('button.btn-testo', { type: 'button', 'aria-label': 'Rimetti ' + nome(r), onclick: () => void rimetti([r]) }, 'Rimetti'))))) : null;
  }
  function detto(l: Rec[]): void {
    if (l.length) avviso('Messo da parte: ' + l.map(nome).join(', ') + '. Faceva cadere una schermata. Non è perso: resta su Drive e nel backup, e lo rimetti da Altro › Dati e backup.', 20000, undefined,
      [{ testo: 'Rimetti', fn: () => void rimetti(l) }]);
  }
  /** L'avvio è caduto prima della prima schermata: si cerca il colpevole nei passi che leggono tutti i dati, si mette da parte e si ricarica. Una volta al minuto: mai in ciclo. */
  async function riparti(): Promise<boolean> {
    const K = 'imc-ripartito'; let prima = 0; try { prima = Number(localStorage.getItem(K)) || 0; } catch (_) { return false; }
    if (Math.abs(Date.now() - prima) < 6e4) return false;
    const l = colpevoli(() => { Ripassi.inizializza(); vistaDi(); }); if (!l.length) return false;
    localStorage.setItem(K, String(Date.now())); localStorage.setItem('imc-ripartito-senza', JSON.stringify(l.map(r => r.id))); await Promise.all(l.map(r => Stato.guasta(r.id)));
    location.reload(); return true;
  }
  /** Dopo una ripartenza: dice che cosa è stato messo da parte. */
  function racconta(): void {
    const K = 'imc-ripartito-senza', ids = JSON.parse(localStorage.getItem(K) || '[]') as string[]; if (!ids.length) return;
    localStorage.removeItem(K); detto(Stato.daParte().filter(r => ids.includes(r.id)));
  }
  return { colpevoli, nome, togli, riparti, racconta, riga };
})();
