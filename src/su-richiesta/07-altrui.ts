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
  let chiesto = false, chiestoPdf = false, visti = '';   // la domanda sull'audio e quella sui PDF, una volta per apertura; `visti` = i PDF per cui ha detto sì
  /** D-12 (22/12): si svuota solo se su Drive c'è tutto: un'immagine o un PDF non caricato (Drive in errore) si perdeva. Ritorna che cosa manca ancora
   *  ('' = svuotato). L'audio che l'utente ha scelto di non caricare non partirà mai: lì decide lui. */
  /** `file`, `dir` = dati.json su Drive e la sua cartella, letti prima di svuotare. */
  async function scollega(file: string, dir: string, subito = false): Promise<string> {
    const io = Privacy.idDispositivo();
    if (!subito) { const manca = await daSalvare(); if (manca) return manca; }
    // 25/12: l'ultimo controllo è dentro la cancellazione, come in «Esci e cancella»; se qualcosa è cambiato si rispedisce. «Subito» butta via tutto, di proposito
    const P = typeof Proteggi !== 'undefined' ? Proteggi : null;   // c'è: lo carica daSalvare; se mancasse non si svuota
    const e = Drive.stato.email; if (!subito) { salvaAperti(); if (Drive.nonSpediti(e)) return P?.modifiche(e) || 'una modifica'; }   // l'appunto aperto: prima si spedisce, senza fermare chi scrive
    fermaTocchi(true);
    try { if (!await Privacy.svuotaAccount(subito ? undefined : () => !!P && !Drive.nonSpediti(e) && !P.registra())) return P?.modifiche(e) || 'la registrazione in corso'; } finally { fermaTocchi(false); }
    localStorage.removeItem('imc-dispositivo');   // C-7 (22/12): chi rientra di proposito è un dispositivo nuovo nell'elenco; col vecchio id veniva cacciato a ogni accesso
    Blocco.svuotato(); await conferma(io, file, dir);
    Drive.logout(); avviso('Questo dispositivo è stato scollegato dal tuo account: dati locali cancellati. Se vedi ancora un programma di studio, è quello pubblicato nel sito.', 12000); return '';
  }
  /** A dati già cancellati: una riga nella propria scheda su Drive («cancellato il…»), sul file di Drive com'è. Da qui non parte nessun dato. Se non riesce, l'elenco resta «in attesa». */
  async function conferma(io: string, file: string, dir: string): Promise<void> {
    if (file) for (let n = 0; n < 3; n++) {   // rilievo di D: con un 412 o un 503 non riprovava più, e l'elenco restava per sempre in attesa
      if (n) await new Promise(r => setTimeout(r, n * 2500));
      try {
        const firma = await Drive.firmaDati(file), j = JSON.parse(await Drive.scaricaTesto(file)), d = (Array.isArray(j) ? j : j.records).find((r: Rec) => r.id === io) as Dispositivo | undefined; if (!d) return;
        d.vuoto = new Date().toISOString(); d.updatedAt = Math.max(Date.now(), (d.updatedAt || 0) + 1);
        if (await Drive.firmaDati(file) !== firma) continue;   // un altro dispositivo ha appena scritto: si riparte dal suo
        await Drive.carica('dati.json', dir, JSON.stringify(j), 'application/json', file); return;
      } catch (e) { console.warn('Scollegato, conferma non scritta', e); }
    }
  }
  async function daSalvare(): Promise<string> {
    await Privacy.conProteggi(); if (await Proteggi.aperta()) return 'la registrazione in corso';
    if (!await CopieVere.sicure()) return 'la copia dei PDF';   // R49: si guarda su Drive, non il segno del libro
    const f = CopieVere.frase();   // PDF presi da Drive che lì non ci sono più: non saliranno mai, quindi decide chi studia, una volta per apertura (come per l'audio)
    if (f && f !== visti) {
      const s = !chiestoPdf && await chiedi('Dispositivo scollegato', [{ testo: 'Cancella i dati', valore: 'si', pericolo: true }], 'Il tuo account è stato scollegato da qui e i dati vanno cancellati. ' + f); chiestoPdf = true;
      if (s !== 'si') return CopieVere.persi + ' PDF di cui su Drive non c’è più una copia uguale'; visti = f;
    }
    const q = await Proteggi.soloQui(), spento = imp().audioSuDrive === false;
    for (const { p } of q.pdf ? pdfSenzaCopia() : []) if (p.vecchia && await PdfCache.presente(p.id + '@' + p.versione)) localStorage.removeItem('imc-pdf-provato:' + p.id);   // R10: segnato «altrove» quando la memoria non si apriva, ma è qui: si copia
    q.pdf = pdfDaCopiare() ? q.pdf : 0;   // non i PDF senza più un libro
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
      'Si perde ciò che è stato fatto lì e non è su Drive (ultimo accesso: ' + quando(d.ultimo) + '). '
        + 'Succede solo se l’app si apre lì con internet e l’accesso Google valido: aspetta di leggere qui «cancellato», poi chiudi la sua sessione Google. Fino ad allora bloccalo con Dov’è o Trova il mio dispositivo. Se lì l’app non è aggiornata, prima manda tutto su Drive.') !== 'si') s = null;
    if (!s) return;
    d.revocato = s === 'subito' ? 'subito' : true; d.chiesto = new Date().toISOString(); await Stato.salva(d); disegna();
  }
  /** Dopo 3 giorni la conferma può non arrivare più (l'app non si apre, o la scrittura è fallita): chi aspetta per chiudere la sessione deve saperlo. */
  const attesa = (d: Dispositivo) => Date.now() - (Date.parse(d.chiesto || '') || d.updatedAt) > 3 * 864e5 ? ' · conferma non arrivata: puoi chiudere la sua sessione Google. I dati già lì possono esserci ancora' : ' · da scollegare: aspetto che apra l’app';
  const quando = (g: string) => new Date(g).toLocaleString('it-IT', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' });
  /** Altro → I miei dati: dispositivi riconosciuti. */
  function dispositivi(): HTMLElement {
    const mio = Privacy.idDispositivo();
    const lista = Stato.tutti<Dispositivo>('dispositivo').sort((a, b) => b.ultimo < a.ultimo ? -1 : 1);
    const cb = h('input', { type: 'checkbox', 'aria-label': 'Chiedi di entrare dopo 14 giorni', checked: Blocco.acceso(), onchange: () => void Blocco.accendi(cb.checked) }) as HTMLInputElement;
    const blocco = h('div', { 'data-blocco': '' }, h('div.widget-riga', null, h('span.nome', null, 'Chiedi di entrare dopo 14 giorni'), h('label.interruttore', null, cb, h('span'))),
      h('div.tenue.piccolo', null, 'Se per 14 giorni non riesce un accesso a Google, l’app nasconde i dati finché non entri. Non cancella niente. Vale per tutti i tuoi dispositivi. Senza internet resti fuori anche tu. È una barriera, non una cifratura: chi è esperto può aggirarla, e se la sessione Google è aperta si entra.'));
    return scheda('Dispositivi riconosciuti',
      h('div.tenue.piccolo', null, 'Vedono i tuoi dati solo i dispositivi con il tuo account Google. Uno scollegato, alla prossima apertura, cancella i dati ed esce.'),
      ...lista.map(d => h('div.cq-fonte', null, h('span', null, d.id === mio ? '📍' : d.revocato ? '⛔' : '📱'),
        h('span', null, h('b', null, d.nome + (d.id === mio ? ' (questo)' : '')), h('span.tenue.piccolo', null, ' · ultimo accesso ' + quando(d.ultimo) + (d.vuoto ? ' · cancellato il ' + quando(d.vuoto) : d.revocato ? attesa(d) : '')),
          d.id !== mio && d.revocato !== 'subito' && !d.vuoto ? h('div', null, h('button.btn-testo', { 'data-scollega': '', onclick: () => void chiediScollega(d) }, d.revocato ? 'Scollega subito' : 'Scollega questo dispositivo')) : null))), blocco);
  }
  return { pulisci, scollega, dispositivi };
})();
