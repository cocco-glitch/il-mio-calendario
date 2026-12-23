// 08-sicuro.ts — R2 (23/12): avvio sicuro. Se la prima schermata cade per un dato, l'app riparte senza quel record e lo dice; se cade una schermata aperta dopo,
// il pannello dice quale record è e chiede se metterlo da parte (nasconderlo ovunque per una sola schermata lo decide chi usa l'app).
// Come si trova: si ridisegna nascondendo i record a metà a metà (14 prove con 12.000 record), senza salvare niente. Se cade anche senza dati è un difetto
// dell'app, non un record: resta il pannello di prima. Il record non si tocca: resta su Drive e nel backup, e torna con «Rimetti» o con una versione nuova.
// Limite: ciò che una schermata disegna più tardi (moduli su richiesta) non passa di qui. Test: avvio_sicuro.py
const Sicuro = (() => {
  const K_BUILD = 'imc-build-ok', MASSIMO = 3, FERMI = new Set(['impostazioni', 'categoria', 'dispositivo', 'migrazione']);
  /** I record che fanno cadere `prova`, al più 3; [] = non dipende dai record, o ne servirebbero troppi. Restituisce anche se la colpa è certa.
   *  Rilievi di D: con pochi record la ricerca accusava dati sani. Certa vuol dire: è un record solo (un difetto legato alla data ne nascondeva tre sani); da
   *  solo fa cadere la schermata (se no il guasto sta fra due record e quello rotto può essere l'altro: `insieme`); non è l'unico del suo tipo (se no può essere
   *  l'app che non sa più disegnare quel tipo); e questa build ha già aperto proprio questa schermata (dopo un aggiornamento il primo sospetto è l'app). Nel dubbio si chiede. */
  function colpevoli(prova: () => void): { l: Rec[]; certi: boolean; insieme: boolean } {
    const ids = Stato.suCopie(() => cerca(prova)), l = ids.flatMap(id => Stato.prendi(id) || []), vivi = Stato.esporta().filter(r => !r.deleted);
    const daSoli = Stato.suCopie(() => ids.filter(id => !Stato.senza(new Set(vivi.filter(r => r.id !== id && !FERMI.has(r.type)).map(r => r.id)), prova))).length;
    return { l, insieme: l.length > 0 && !daSoli, certi: l.length === 1 && daSoli === 1 && vivi.some(r => r.type === l[0].type && r.id !== l[0].id) && aperte().includes(dove()) };
  }
  function cerca(prova: () => void): string[] {
    const l = Stato.esporta().filter(r => !FERMI.has(r.type)).sort((a, b) => (a.updatedAt || 0) - (b.updatedAt || 0)), via = new Set<string>(), out: string[] = [];
    const passa = (n: number) => Stato.senza(new Set([...via, ...l.slice(0, n).map(r => r.id)]), prova);
    if (!passa(l.length)) return [];
    while (!passa(0)) {
      if (out.length === MASSIMO) return [];
      let no = 0, si = l.length; while (si - no > 1) { const m = (no + si) >> 1; if (passa(m)) si = m; else no = m; }   // il più piccolo gruppo da nascondere finisce con il colpevole
      out.push(l[si - 1].id); via.add(l[si - 1].id);
    }
    return out;
  }
  const TIPI: Record<string, string> = { evento: 'evento', task: 'promemoria', appunto: 'appunto', nota: 'appunto', esame: 'esame', pacchetto: 'corso o piano', innesto: 'argomento', mappa: 'mappa', libro: 'libro', cartella: 'cartella', lezione: 'lezione', carta: 'flashcard', mazzo: 'mazzo', qcreato: 'quiz', memoria: 'ripasso', simulazione: 'simulazione' };
  function nome(r: Rec): string { const t = String(r.titolo || r.nome || r.contenuto?.titolo || r.f || '').slice(0, 50); return (TIPI[r.type] || 'dato «' + r.type + '»') + (t ? ' «' + t + '»' : ''); }
  /** Le schermate che questa build ha già aperto qui: aprirne un'altra non scagiona quella che cade. */
  const dove = () => UI.scheda + (UI.scheda === 'studio' ? '/' + UI.studioVista : '');
  function aperte(): string[] { try { const [b, ...l] = (localStorage.getItem(K_BUILD) || '').split(' '); return b === BUILD ? l : []; } catch (_) { return []; } }
  const provata = (): void => { const l = aperte(), d = dove(); if (!l.includes(d)) try { localStorage.setItem(K_BUILD, [BUILD, ...l, d].join(' ')); } catch (_) { /* si chiederà */ } };
  /** Come si nomina ciò che fa cadere la schermata. */
  const sospetti = (l: Rec[], insieme: boolean) => 'Il problema sembra in: ' + l.map(nome).join(', ') + (insieme ? ', insieme a un altro dato' : '');
  /** Un impegno da parte non fa partire le notifiche: va detto. */
  const zitti = (l: Rec[]) => l.some(r => r.type === 'evento' || r.type === 'esame' || r.type === 'task') ? ' Finché è da parte non ti avvisa.' : '';
  /** Mette da parte e lo dice, con «Rimetti». */
  async function togli(l: Rec[]): Promise<void> {
    const p = l.map(r => { Registro.errore('dati', nome(r) + ' (' + r.id + ') messo da parte: faceva cadere una schermata', 'avviso'); return Stato.guasta(r.id); });   // fuori dalla memoria subito
    detto(l); await Promise.all(p);
  }
  async function rimetti(l: Rec[]): Promise<void> { for (const r of l) await Stato.rimetti(r.id); }
  /** Altro › Dati e backup: c'è solo se qualcosa è da parte. */
  function riga(): HTMLElement | null {
    const l = Stato.daParte(); return l.length ? scheda('Messi da parte', h('div', { 'data-da-parte': '' }, h('p.tenue.piccolo', null, 'Facevano cadere una schermata. Tornano da soli con una versione nuova dell’app.' + zitti(l)),
      ...l.map(r => h('div.widget-riga', null, h('span.nome', null, nome(r)), h('button.btn-testo', { type: 'button', 'aria-label': 'Rimetti ' + nome(r), onclick: () => void rimetti([r]) }, 'Rimetti'))))) : null;
  }
  function detto(l: Rec[]): void {
    if (l.length) avviso('Messo da parte: ' + l.map(nome).join(', ') + '. Faceva cadere una schermata.' + zitti(l) + ' Non è perso: resta su Drive e nel backup, e lo rimetti da Altro › Dati e backup.', 20000, undefined,
      [{ testo: 'Rimetti', fn: () => void rimetti(l) }]);
  }
  /** L'avvio è caduto prima della prima schermata: si cerca il colpevole nei passi che leggono tutti i dati, si mette da parte e si ricarica. Una volta al minuto: mai in ciclo.
   *  null = sta ripartendo; se no i record sospetti ma non certi, da proporre nel pannello. */
  async function riparti(): Promise<{ l: Rec[]; insieme: boolean } | null> {
    const K = 'imc-ripartito'; let prima = 0; try { prima = Number(localStorage.getItem(K)) || 0; } catch (_) { return { l: [], insieme: false }; }
    const { l, certi, insieme } = colpevoli(() => { Ripassi.inizializza(); vistaDi(); }); if (!certi || Math.abs(Date.now() - prima) < 6e4) return { l, insieme };
    await senzaDi(l); return null;
  }
  async function senzaDi(l: Rec[]): Promise<void> {
    const K = 'imc-ripartito'; localStorage.setItem(K, String(Date.now())); localStorage.setItem('imc-ripartito-senza', JSON.stringify(l.map(r => r.id))); await Promise.all(l.map(r => Stato.guasta(r.id)));
    location.reload();
  }
  /** Dopo una ripartenza: dice che cosa è stato messo da parte. */
  function racconta(): void {
    const K = 'imc-ripartito-senza', ids = JSON.parse(localStorage.getItem(K) || '[]') as string[]; if (!ids.length) return;
    localStorage.removeItem(K); detto(Stato.daParte().filter(r => ids.includes(r.id)));
  }
  return { colpevoli, zitti, senzaDi, provata, sospetti, nome, togli, riparti, racconta, riga };
})();
