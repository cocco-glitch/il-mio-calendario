// =====================================================================
// 07-backup.ts — U-007 (R1, 06/12): backup con le immagini e importazione che dice cosa fa (chunk backup.js).
// Decisione utente D16 (05/12): «Ripristina» esplicito, con conferma e riepilogo; «solo mancanti o eliminati» come opzione.
// Prima: il file aveva i soli riferimenti «imc-img:…» (immagini perse su un dispositivo nuovo) e «Importa» univa in silenzio,
// quindi un backup più vecchio non ripristinava nulla di ciò che era stato modificato dopo.
// =====================================================================
const Backup = (() => {
  const NOMI: Record<string, [string, string]> = {
    evento: ['evento', 'eventi'], task: ['promemoria', 'promemoria'], appunto: ['appunto', 'appunti'], nota: ['nota', 'note'],
    carta: ['flashcard', 'flashcard'], mazzo: ['mazzo', 'mazzi'], mappa: ['mappa', 'mappe'], esame: ['esame', 'esami'], categoria: ['categoria', 'categorie'],
  };
  /** «120 eventi, 40 promemoria, 12 appunti e 300 altri dati» (solo elementi non eliminati). */
  function riepilogo(recs: Rec[]): string {
    const c = new Map<string, number>(); let altri = 0;
    for (const r of recs) if (r && !r.deleted) { if (NOMI[r.type]) c.set(r.type, (c.get(r.type) || 0) + 1); else altri++; }
    const parti = Object.keys(NOMI).filter(k => c.get(k)).map(k => c.get(k) + ' ' + NOMI[k][c.get(k) === 1 ? 0 : 1]);
    if (altri) parti.push(altri + (altri === 1 ? ' altro dato' : ' altri dati'));
    return parti.join(', ').replace(/, ([^,]*)$/, ' e $1') || 'nessun elemento';   // «a, b e c» (14/12: più corta, spazio per le mappe nel tetto di 3 KB)
  }
  const immagini = (n: number) => n + (n === 1 ? ' immagine' : ' immagini');
  const quando = (data: string) => data ? 'del ' + new Date(data).toLocaleDateString('it-IT', { day: 'numeric', month: 'long', year: 'numeric' }) : 'senza data';

  /** R1 allineamento (06/12): file e raccolta delle immagini sono quelli della copia d'emergenza (scaricaDati, 09-main.ts), senza tempo massimo. */
  async function esporta(): Promise<void> {
    const { recs, allegati, mancanti } = await scaricaDati('backup'), nImg = Object.keys(allegati).length;
    avviso('Backup: ' + riepilogo(recs) + (nImg || mancanti ? ' · ' + immagini(nImg) : '') + (mancanti ? ' (' + mancanti + ' non trovate su questo dispositivo)' : '') + '.', 7000);
  }

  /** Record, immagini e data dei file scelti; null (detto) se nessuno è un backup. Anche per «Prendi da Claude». */
  async function leggiFile(files: File[]): Promise<{ recs: Rec[]; allegati: Record<string, string>; data: string; rotti: number } | null> {
    const recs: Rec[] = [], allegati: Record<string, string> = {}; let rotti = 0, data = '';
    for (const f of files) {
      try {
        const d = JSON.parse(await f.text()), lista = Array.isArray(d) ? d : d && Array.isArray(d.records) ? d.records : null;
        if (!lista) throw Error('nessun elenco di record');
        recs.push(...lista.map((r: Rec) => UnioneCampi.notifiche(r, imp())));
        Object.assign(allegati, d.allegati);
        if (typeof d.esportatoIl === 'string' && d.esportatoIl > data) data = d.esportatoIl;
      } catch (e) { rotti++; Registro.errore('import', e, 'avviso', ['backup non leggibile']); }
    }
    if (!recs.length) { avviso(rotti ? 'File non valido: non è un backup di Il mio calendario.' : 'Il backup è vuoto.'); return null; }
    const r = await perMe(recs); return r && { recs: r, allegati, data, rotti };
  }
  /** C-8 (22/12): un backup con record di un altro account. Importati così com'erano si vedevano solo qui: la sync li salta su ogni altro
   *  dispositivo. Si chiede: diventano di questo account, oppure restano fuori. null = annullato. */
  async function perMe(recs: Rec[]): Promise<Rec[] | null> {
    const io = Privacy.accLocale(), altrui = recs.filter((r: RecAcc) => io && r && r.acc && r.acc !== io); if (!altrui.length) return recs;
    const s = await chiedi('Dati di un altro account', [{ testo: 'Importa come miei', valore: 'miei' }, ...(altrui.length < recs.length ? [{ testo: 'Solo quelli già miei', valore: 'solo' }] : [])],
      altrui.length + ' elementi su ' + recs.length + ' sono di ' + (altrui[0] as RecAcc).acc + '. «Importa come miei» li copia nell’account ' + io + ', su tutti i suoi dispositivi; nell’altro account restano com’erano.');
    return s === 'miei' ? recs.filter(r => r?.type !== 'dispositivo' || !altrui.includes(r)).map(r => (r as RecAcc)?.acc ? { ...r, acc: io } : r) : s === 'solo' ? recs.filter(r => !altrui.includes(r)) : null;
  }
  async function importa(files: File[]): Promise<void> {
    const x = await leggiFile(files); if (x) await scegli(x.recs, x.allegati, x.data, x.rotti ? ' (' + x.rotti + ' file non leggibili)' : '');
  }
  /** Immagini dei fogli a mano del file (solo quelle con il riferimento giusto): quante messe. */
  async function metti(allegati: Record<string, string>): Promise<number> {
    let img = 0;
    for (const [rif, d] of Object.entries(allegati)) if (/^data:/.test(d) && Allegati.rifDi(d) === rif && await Allegati.metti(d)) img++;
    return img;
  }
  // Trasferimento sicuro (21/12, progetto approvato dall'utente via B): il percorso che l'utente ha fatto a mano (Esporta backup → file →
  // Importa), in due tasti certi. Nell'artefatto «Porta nella PWA» salva il backup con un nome riconoscibile; nella PWA «Prendi da Claude»
  // apre la scelta del file, mostra i 4 numeri PRIMA e unisce (mai «Ripristina»: vince la versione più recente, niente si perde).
  async function porta(): Promise<void> {
    const { recs } = await scaricaDati('per-la-PWA');
    Scambio.segna('m', recs.length);
    avviso('Salvato «calendario-per-la-PWA». Nell’app: Altro › Dati e backup › I miei dati, «Importa backup», «Prendi da Claude».', 9000);
  }
  async function prendi(files: File[]): Promise<void> {
    const x = await leggiFile(files); if (!x) return;
    const c = Riepilogo.conta(x.recs, 'unisci');
    if (await chiedi('Prendere i dati da Claude?', [{ testo: 'Unisci', valore: 'unisci' }], 'File ' + quando(x.data) + ': ' + Riepilogo.frase(c) + '.\n\nPer ogni elemento resta la versione più recente: ciò che hai fatto qui dopo non si perde.') !== 'unisci') return;
    const img = await metti(x.allegati);
    Stato.unisci(x.recs, 'unisci'); Drive.programma(); applicaTema(); Scambio.segna('r', x.recs.length);
    if (!await scritti(x.recs)) return;
    avviso('Da Claude: ' + Riepilogo.frase(c) + (img ? ', ' + immagini(img) : '') + '.', 8000);
  }
  /** 28/12 (E): «Importato» solo a dati scritti: oltre i 5 MB la copia d'emergenza non basta, e chi chiudeva subito perdeva tutto. false = non riuscita: lo dice già Stato, e «Importato» no. */
  async function scritti(recs: Rec[]): Promise<boolean> {
    const manca = () => recs.some(r => Stato.inAttesa(r.id)); await Stato.scritto();
    for (let i = 3; i-- && manca();) await Stato.scritto();   // in attesa può essere una modifica fatta adesso su un elemento importato: non è un guasto. Se il disco rifiuta non c'è niente da aspettare
    return !manca();
  }
  /** Scelta e unione, per un file di backup e per le copie automatiche (P0-5). */
  async function scegli(recs: Rec[], allegati: Record<string, string>, data: string, nota: string, cestino = false): Promise<void> {
    const qui = Stato.esporta().filter(r => !r.deleted).length, nImg = Object.keys(allegati).length;
    const scelta = await chiedi('Importare il backup?', [
      ...(cestino ? [] : [{ testo: 'Unisci', valore: 'unisci' }]),   // le lapidi magre sono più recenti: non rimetterebbe nulla
      { testo: 'Solo mancanti o eliminati', valore: 'mancanti' },
      { testo: 'Ripristina tutto', valore: 'ripristina', pericolo: true }],
      'Backup ' + quando(data) + ': ' + riepilogo(recs) + (nImg ? ', ' + immagini(nImg) : '') + nota + '. Qui ora: ' + qui + ' elementi.\n\n' +
      (cestino ? '' : '«Unisci»: per ogni elemento vince la versione più recente.\n') + '«Solo mancanti o eliminati»: rimette ciò che qui non c’è più, il resto non cambia.\n' +
      '«Ripristina tutto»: riporta com’era tutto ciò che è nel backup, anche sopra modifiche più recenti, fatte qui o su altri dispositivi. Restano ciò che hai creato dopo e le risposte ai quiz. Se copre qualcosa, prima l’app fa una copia di adesso.' +
      (cestino ? '' : '\n\nSu un telefono nuovo scegli «Ripristina tutto» o «Unisci»: con «Solo mancanti» le impostazioni non tornano.'));
    if (scelta !== 'unisci' && scelta !== 'mancanti' && scelta !== 'ripristina') return;
    let copia = false; const conta = () => Riepilogo.conta(recs, scelta), img = await metti(allegati);
    if (scelta === 'ripristina' && Stato.tutti('posto').concat(Stato.tutti('cartella')).length) { await caricaChunk('cartelle.js', () => typeof Cartelle !== 'undefined'); recs = recs.concat(Cartelle.comEra(recs)); }
    // 27/12: la copia di com'è adesso, prima di coprire anche un elemento solo; se non riesce si chiede
    if (scelta === 'ripristina' && conta().aggiornati && !(copia = await caricaChunk('unione.js', () => typeof Riepilogo !== 'undefined').then(() => Riepilogo.primaDiRipristinare())) && await chiedi('Copia non riuscita', [{ testo: 'Ripristina lo stesso', valore: 'si', pericolo: true }],
      'Non riesco a fare la copia di adesso: forse la memoria del dispositivo è piena. Se continui, ciò che cambia non si può riavere.') !== 'si') return;
    const c = conta();   // I3 del ponte: 4 numeri, contati prima dell'unione (unione.js, caricato da 08-viste.ts con backup.js)
    Stato.unisci(recs, scelta); Drive.programma();   // C-12 (22/12): l'unione da sola non parte, e il pallino diceva «ok»
    applicaTema(); if (!await scritti(recs)) return;
    avviso((scelta === 'ripristina' ? 'Ripristinato: ' : 'Importato: ') + Riepilogo.frase(c) + (nImg ? ', ' + immagini(img) + ' su ' + nImg : '') + nota + '.' + (copia ? ' Com’era prima: in «Copie automatiche».' : ''), 8000);
  }
  /** P0-5 audit 17/12: le copie automatiche di questo dispositivo (03-copielocali.ts), dalla più recente; «Ripristina…» chiede come per un backup. */
  const NO_COPIE = 'Non riesco a leggere le copie. Riprova.';   // 26/12: una lettura fallita diceva «Nessuna copia», e «Ripristina…» offriva un backup vuoto
  async function copie(): Promise<void> {
    const l = await CopieLocali.elenco();
    const { chiudi } = foglio({ titolo: 'Copie automatiche', senzaBozza: true, etichettaSalva: 'Chiudi', corpo: h('div', null,
      h('p.tenue.piccolo', null, 'Una al giorno (ultime 7), una prima di ogni grande unione e di ogni ripristino (ultime 3) e il cestino: solo su questo dispositivo, senza immagini.'),
      l?.length ? l.map(c => h('div.riga-copia', null,
        h('span', null, new Date(c.quando).toLocaleString('it-IT', { weekday: 'short', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }) + ' · ' + c.n + ' elementi' + c.nota),
        h('button.btn.neutro', { type: 'button', onclick: async () => { const [r, nota] = await CopieLocali.daRipristinare(c).catch((): [Rec[], string] => [[], '']); if (!r.length && !nota) { avviso(NO_COPIE, 6000); return; } chiudi(); await scegli(r, {}, new Date(c.quando).toISOString(), nota, c.tipo === 'cestino'); } }, 'Ripristina…')))
        : vuoto(l ? 'Nessuna copia: arriva poco dopo l’apertura.' : NO_COPIE)) });
  }
  /** U-009: senza Drive, cancellare i dati da questo dispositivo (prima si propone il backup: si perdono). */
  async function cancellaQui(): Promise<void> {
    await Privacy.conProteggi(); const no = () => Proteggi.ferma().catch(() => ''); if (await no()) return;
    // R49: prima si guarda su Drive, poi il conto, che si fida dei segni
    const cosa = await Privacy.conAltrui().then(() => CopieVere.dubbio(), () => ' Non riesco a controllare se le copie su Drive ci sono ancora: PDF, registrazioni e foto potrebbero essere solo qui.')
      + await Proteggi.soloQui().then(Proteggi.elenco).then(l => l && ' Solo qui ci sono anche: ' + l + '.', () => ' Foto, registrazioni e PDF non si riescono a leggere: se ce ne sono, si perdono.');
    const s = await chiedi('Cancellare i dati da questo dispositivo?', [{ testo: 'Esporta prima il backup', valore: 'bk' }, { testo: 'Cancella i dati', valore: 'via', pericolo: true }],
      'Senza Google Drive eventi, appunti, flashcard, quiz e piani sono solo qui: si perdono. Esporta prima il backup per tenerli. Il backup non contiene i PDF della Biblioteca né le registrazioni audio.' + cosa);
    if (s === 'bk') await esporta();
    if (s === 'via') await Privacy.svuotaAccount(() => true) ? location.reload() : await no();   // R54, R71: una lezione cominciata mentre la domanda era aperta, o fra il sì e la cancellazione
  }
  return { esporta, importa, porta, prendi, copie, riepilogo, cancellaQui };
})();
