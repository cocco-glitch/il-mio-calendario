// 07-altrui.ts — 22/12/2026: la parte di Privacy (06-privacy.ts) che serve di rado, fuori da app.js: record di un altro account (pulizia per chi non è
// il proprietario), uscita forzata di un dispositivo scollegato (C-6, D-12) ed elenco dei dispositivi. Ospite del chunk
// fonti-indice.js, dove c'è spazio (dal 23/12; prima lettore-file.js); si carica con Privacy.conAltrui(). Test: zerotoken.py, riparo_account.py.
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
  async function scollega(subito = false): Promise<string> {
    if (!subito) { const manca = await daSalvare(); if (manca) return manca; }
    await Privacy.svuotaAccount(); localStorage.removeItem('imc-dispositivo');   // C-7 (22/12): chi rientra di proposito è un dispositivo nuovo nell'elenco; col vecchio id veniva cacciato a ogni accesso
    Drive.logout(); avviso('Questo dispositivo è stato scollegato dal tuo account: dati locali cancellati.', 10000); return '';
  }
  async function daSalvare(): Promise<string> {
    await Privacy.conProteggi(); const q = await Proteggi.soloQui(), spento = imp().audioSuDrive === false; q.pdf = pdfDaCopiare() ? q.pdf : 0;   // non i PDF senza più un libro
    const cosa = Proteggi.elenco(spento ? { ...q, audio: 0 } : q); if (cosa) return cosa;
    if (q.audio) {
      const audio = Proteggi.elenco(q); if (chiesto) return audio; chiesto = true;
      if (await chiedi('Dispositivo scollegato', [{ testo: 'Cancella anche l’audio', valore: 'si', pericolo: true }], 'Il tuo account è stato scollegato da qui e i dati vanno cancellati. Solo su questo dispositivo c’è: ' + audio + ', perché il caricamento su Drive è spento. Per tenerlo, annulla e riaccendilo in Altro › Dati e backup.') !== 'si') return audio;
    }
    return '';
  }
  /** S1 (23/12): due modi. «Subito» chiede una seconda conferma che dice che cosa si perde. */
  async function chiediScollega(d: Dispositivo): Promise<void> {
    let s = d.revocato ? 'subito' : await chiedi('Scollegare «' + d.nome + '»?', [
      { testo: 'Salva e scollega', valore: 'salva', consigliata: true, sotto: 'È tuo: manda tutto su Drive, poi cancella ed esce.' },
      { testo: 'Scollega subito', valore: 'subito', pericolo: true, sotto: 'È perso o rubato: cancella senza mandare niente.' }], 'Succede alla prossima apertura dell’app su quel dispositivo, con internet.');
    if (s === 'subito' && await chiedi('Scollegare subito «' + d.nome + '»?', [{ testo: 'Scollega subito', valore: 'si', pericolo: true }],
      'Si perde ciò che è stato fatto lì e non è ancora su Drive: modifiche, immagini, registrazioni. Ultimo accesso visto: ' + quando(d) + '. Se è rubato, chiudi anche la sessione Google di quel dispositivo dal tuo account Google: se resta aperta, chi lo ha può rientrare.') !== 'si') s = null;
    if (!s) return;
    d.revocato = s === 'subito' ? 'subito' : true; await Stato.salva(d); disegna();
  }
  const quando = (d: Dispositivo) => new Date(d.ultimo).toLocaleString('it-IT', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' });
  /** Altro → I miei dati: dispositivi riconosciuti. */
  function dispositivi(): HTMLElement {
    const mio = Privacy.idDispositivo();
    const lista = Stato.tutti<Dispositivo>('dispositivo').sort((a, b) => b.ultimo < a.ultimo ? -1 : 1);
    return scheda('Dispositivi riconosciuti',
      h('div.tenue.piccolo', null, 'Vedono i tuoi dati solo i dispositivi con il tuo account Google. Uno scollegato, alla prossima apertura, cancella i dati ed esce.'),
      ...lista.map(d => h('div.cq-fonte', null, h('span', null, d.id === mio ? '📍' : d.revocato ? '⛔' : '📱'),
        h('span', null, h('b', null, d.nome + (d.id === mio ? ' (questo)' : '')), h('span.tenue.piccolo', null, ' · ultimo accesso ' + quando(d) + (d.revocato ? ' · scollegato' + (d.revocato === true ? '' : ' subito') : '')),
          d.id !== mio && d.revocato !== 'subito' ? h('div', null, h('button.btn-testo', { 'data-scollega': '', onclick: () => void chiediScollega(d) }, d.revocato ? 'Scollega subito' : 'Scollega questo dispositivo')) : null))));
  }
  return { pulisci, scollega, dispositivi };
})();
