// 07-altrui.ts — 22/12/2026: la parte di Privacy (06-privacy.ts) che serve di rado, fuori da app.js: record di un altro account (pulizia per chi non è
// il proprietario), uscita forzata di un dispositivo scollegato (C-6, D-12) ed elenco dei dispositivi. Ospite del chunk
// lettore-file.js, dove c'è spazio; si carica con Privacy.conAltrui(). Test: zerotoken.py, riparo_account.py.
const Altrui = (() => {
  /** Id delle schede, dei sotto-step e dei pacchetti del programma del proprietario (dal sito). */
  let idSito: Promise<{ pk: Set<string>; voci: Set<string>; titoli: Set<string> }> | null = null;
  function caricaIdSito() {
    if (!idSito) idSito = (async () => {
      const pk = new Set<string>(), voci = new Set<string>(), titoli = new Set<string>();
      try {
        const r = await fetch('studio/indice.json', { cache: 'no-cache' }); if (!r.ok) return { pk, voci, titoli };
        for (const f of await r.json() as string[]) {
          const p = await fetch('studio/' + f, { cache: 'no-cache' }); if (!p.ok) continue; const c = await p.json(); pk.add(c.id);
          for (const m of c.materie || []) for (const ss of m.sottostep || []) { voci.add(ss.k); for (const mi of ss.microstep || []) for (const s of mi.schede || []) { voci.add(s.id); titoli.add(norm(s.titolo)); } }
        }
      } catch (_) { /* offline */ }
      if (!pk.size) idSito = null;   // offline: riprovo la prossima volta
      return { pk, voci, titoli };
    })();
    return idSito;
  }
  /** Per un account NON proprietario: elimina (con lapide → anche dal suo Drive) ciò che è del proprietario. */
  async function pulisci(e: string): Promise<number> {
    const s = await caricaIdSito(); let n = 0;
    const togli = (r: Rec) => { Stato.elimina(r.id); n++; };
    for (const r0 of Stato.esporta()) {
      const r: any = r0; if (r.deleted) continue;
      if (r.type === 'impostazioni' || r.type === 'categoria') { if (r.acc && r.acc !== e && r.type === 'impostazioni') { const d0 = predefiniti()[0]; Stato.salva({ ...d0 }, false, d0); n++; } continue; }   // mai senza impostazioni
      if (r.acc && r.acc !== e) { togli(r); continue; }
      if (r.daSito) { togli(r); continue; }
      if (r.type === 'pacchetto' && r.contenuto && s.pk.has(r.contenuto.id)) { togli(r); continue; }
      if (['progresso', 'statq', 'modq', 'propq', 'ripasso', 'spostamento', 'notascheda'].includes(r.type)) {
        const chiave = String(r.sk || r.id || '').replace(/^(prog|rip|sp|nota|mq|pq|sq)-/, '');
        if (s.voci.has(chiave) || Array.from(s.voci).some(v => v.length > 4 && chiave.startsWith(v + '-') && /^[CBF]-/.test(v))) { togli(r); continue; }
      }
      if (r.type === 'spiegazione' && r.quiz && s.titoli.has(norm(String(r.quiz).split(' — ').pop() || ''))) { togli(r); continue; }
    }
    return n;
  }
  let chiesto = false;   // la domanda sull'audio, una volta per apertura
  /** D-12 (22/12): si svuota solo se su Drive c'è tutto: un'immagine o un PDF non caricato (Drive in errore) si perdeva. Ritorna che cosa manca ancora
   *  ('' = svuotato). L'audio che l'utente ha scelto di non caricare non partirà mai: lì decide lui. */
  async function scollega(): Promise<string> {
    await Privacy.conProteggi(); const q = await Proteggi.soloQui(), spento = imp().audioSuDrive === false; q.pdf = pdfDaCopiare() ? q.pdf : 0;   // non i PDF senza più un libro
    const cosa = Proteggi.elenco(spento ? { ...q, audio: 0 } : q); if (cosa) return cosa;
    if (q.audio) {
      const audio = Proteggi.elenco(q); if (chiesto) return audio; chiesto = true;
      if (await chiedi('Dispositivo scollegato', [{ testo: 'Cancella anche l’audio', valore: 'si', pericolo: true }], 'Il tuo account è stato scollegato da qui e i dati vanno cancellati. Solo su questo dispositivo c’è: ' + audio + ', perché il caricamento su Drive è spento. Per tenerlo, annulla e riaccendilo in Altro › Dati e backup.') !== 'si') return audio;
    }
    await Privacy.svuotaAccount(); localStorage.removeItem('imc-dispositivo');   // C-7 (22/12): chi rientra di proposito è un dispositivo nuovo nell'elenco; col vecchio id veniva cacciato a ogni accesso
    Drive.logout(); avviso('Questo dispositivo è stato scollegato dal tuo account: dati locali cancellati.', 10000); return '';
  }
  /** Altro → I miei dati: dispositivi riconosciuti. */
  function dispositivi(): HTMLElement {
    const mio = Privacy.idDispositivo();
    const lista = Stato.tutti<Dispositivo>('dispositivo').sort((a, b) => b.ultimo < a.ultimo ? -1 : 1);
    return scheda('Dispositivi riconosciuti',
      h('div.tenue.piccolo', null, 'Vedono i tuoi dati solo i dispositivi con il tuo account Google. Uno scollegato, alla prossima apertura, cancella i dati ed esce.'),
      ...lista.map(d => h('div.cq-fonte', null, h('span', null, d.id === mio ? '📍' : d.revocato ? '⛔' : '📱'),
        h('span', null, h('b', null, d.nome + (d.id === mio ? ' (questo)' : '')), h('span.tenue.piccolo', null, ' · ultimo accesso ' + new Date(d.ultimo).toLocaleString('it-IT', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }) + (d.revocato ? ' · scollegato' : '')),
          d.id !== mio && !d.revocato ? h('div', null, h('button.btn-testo', { onclick: async () => { if (await chiedi('Scollegare «' + d.nome + '»?', [{ testo: 'Scollega', valore: 'si', pericolo: true }], 'Alla prossima apertura cancellerà i tuoi dati ed uscirà dall\'account.') === 'si') { d.revocato = true; Stato.salva(d); disegna(); } } }, 'Scollega questo dispositivo')) : null))));
  }
  return { pulisci, scollega, dispositivi };
})();
