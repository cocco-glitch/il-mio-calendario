// 07-registrazioni.ts — 25/12/2026 (revisione 3.3.i, schizzo approvato dall'utente; chunk registrazioni.js): «Registrazioni salvate (N)».
// Prima il menu di «🎙 Lezione audio» ne offriva solo due, «Butta» le cancellava tutte insieme, e senza chiave Groq non si raggiungevano.
const ElencoAudio = (() => {
  const quando = (m: Reg) => { const d = new Date(m.quando); return d.toLocaleDateString('it-IT', { weekday: 'short', day: 'numeric', month: 'short' }) + ', ' + d.getHours() + ':' + pad2(d.getMinutes()); };
  const nomeDi = (x: Reg[]) => x[0].app || x[0].nome;
  const sotto = (x: Reg[]) => quando(x[0]) + ' · ' + durata(Math.max(1, Math.round(x.reduce((n, m) => n + (m.ms || m.n * 1e4), 0) / 6e4))).trim().replace(' h 0', ' h ') + (x.length > 1 ? ' · ' + x.length + ' parti' : '');
  const giaDentro = (x: Reg[]) => x.every(m => m.agg);   // aspettano solo la copia su Drive: non si trascrivono, se no il testo entra due volte
  /** Copie su Drive morte a metà due volte o più (AudioDrive): non ripartono subito da sole. */
  const ferme = (x: Reg[]) => { try { const s = imp().audioSuDrive === false ? {} : JSON.parse(localStorage.getItem('imc-audio-prova') || '{}'); return x.filter(m => s[m.id]?.v > 1 && (m.agg || Proteggi.daCaricare(m))); } catch (_) { return []; } };
  /** La copia su Drive è in corso adesso, da questa finestra. */
  const inCopia = (x: Reg[]) => { try { const s = JSON.parse(localStorage.getItem('imc-audio-prova') || '{}'); return !!Proteggi.inCorso && x.some(m => s[m.id]?.via); } catch (_) { return false; } };
  /** La lezione com'è adesso: null se intanto un'altra finestra l'ha buttata o la sta trascrivendo. */
  const ancora = async (x: Reg[]) => (await libere(await Registrazioni.elenco())).find(y => y[0].id === x[0].id) || null;

  /** `trascrivi`: la porta avanti chi ha aperto l'elenco, nell'appunto aperto. */
  function apri(trascrivi: (x: Reg[]) => void): void {
    const zona = h('div'), f = foglio({ titolo: 'Registrazioni salvate', senzaBozza: true, etichettaSalva: 'Chiudi', corpo: zona });
    async function scarica(x: Reg[]): Promise<void> {
      const l: [Blob, string][] = []; for (const m of x) l.push([await Registrazioni.audio(m), nomeDi(x) + (x.length > 1 ? ' · parte ' + (l.length + 1) : '')]);
      if (l.some(([b]) => !b.size)) { avviso('Non riesco a leggere questa registrazione. Riprova.', 6000); return; }   // mai un file vuoto: sembrerebbe salvata
      await scaricaAudio(l);
    }
    async function butta(x: Reg[]): Promise<void> {
      const s = await chiedi('Buttare «' + nomeDi(x) + '»?', [{ testo: 'Butta', valore: 'si', pericolo: true }],
        (giaDentro(x) && x.some(Proteggi.daCaricare) ? 'Il testo è già nell’appunto. '
          + (inCopia(x) ? 'La copia su Drive non è finita: se butti ora, l’audio può andare perso.' : 'L’audio è solo su questo dispositivo: non si recupera.')
          : sotto(x) + '. ' + (x.some(Proteggi.daCaricare) ? 'È solo su questo dispositivo: non si recupera.' : 'Da qui si cancella; la copia su Drive resta.')));
      if (s !== 'si') return;
      const y = await ancora(x); if (y) { let si = true; for (const m of y) si = await Proteggi.togli(m.id) && si;   // subito, senza aspettare una copia in corso (fino a minuti): quella ha già i suoi byte, e arriva intera o non arriva
         if (si) avviso('Audio buttato.'); }
      await disegna();
    }
    async function riprova(x: Reg[]): Promise<void> {
      let si = true; for (const m of ferme(x)) si = !!await Proteggi.caricaAudio(m.id) && si;
      if (!si) Drive.avvisa(new Error('caricamento non riuscito'), () => void riprova(x), 'Audio non salvato su Drive. ');
      if (zona.isConnected) await disegna();
    }
    async function disegna(): Promise<void> {
      await Privacy.conProteggi(); const l = await libere(await Registrazioni.elenco()), chiave = await chiaveGroq();
      if (!l.length) { f.chiudi(); return; }
      const t = zona.closest('dialog')?.querySelector('.foglio-titolo'); if (t) t.textContent = 'Registrazioni salvate (' + l.length + ')';
      const tasto = (testo: string, x: Reg[], fn: () => void, c = '') => h('button.chip' + c, { type: 'button', 'aria-label': testo + ' «' + nomeDi(x) + '»', onclick: fn }, testo);
      zona.replaceChildren(chiave ? h('p.tenue.piccolo', null, 'Il testo va nell’appunto aperto. Ogni registrazione resta qui finché non la aggiungi o la butti.')
        : h('div.reg-chiave', null, h('p.piccolo', null, 'Per trascrivere serve la chiave Groq, gratuita. L’audio intanto resta salvato.'),
          h('button.btn', { type: 'button', onclick: (e: Event) => (e.currentTarget as HTMLElement).replaceWith(IA.campoChiave('groq', true, () => { if (IA.chiave('groq')) void disegna(); })) }, 'Inserisci la chiave')),
      ...l.map(x => h('div.lp-riga.reg-riga', null, h('strong', null, nomeDi(x)), h('p.tenue.piccolo', null, sotto(x), h('br'), giaDentro(x) ? 'Testo già nell’appunto. ' : '',
        ferme(x).length ? ['La copia su Drive si è interrotta più volte: l’audio resta qui. ', h('button.btn-testo', { type: 'button', 'aria-label': 'Riprova la copia di «' + nomeDi(x) + '»',
          onclick: (e: Event) => { (e.currentTarget as HTMLButtonElement).disabled = true; void riprova(x); } }, 'Riprova')]
        : giaDentro(x) ? (imp().audioSuDrive === false ? 'Solo su questo dispositivo.' : 'Si toglie da qui quando la copia è su Drive.') : x.some(Proteggi.daCaricare) ? 'Solo su questo dispositivo' : 'Copia anche su Drive'),
        h('div', null, chiave && !giaDentro(x) ? tasto('Trascrivi', x, async () => { const y = await ancora(x); if (!y) { await disegna(); return; } f.chiudi(); trascrivi(y.filter(m => !m.agg)); }, '.attivo') : null,
          tasto('Scarica', x, () => void scarica(x)), tasto('Butta', x, () => void butta(x), '.reg-butta')))));
    }
    void disegna();
  }
  return { apri };
})();
