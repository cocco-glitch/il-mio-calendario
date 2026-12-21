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
        if (!lista) throw new Error('nessun elenco di record');
        recs.push(...lista);
        if (d.allegati && typeof d.allegati === 'object') for (const [k, v] of Object.entries(d.allegati)) if (typeof v === 'string') allegati[k] = v;
        if (typeof d.esportatoIl === 'string' && d.esportatoIl > data) data = d.esportatoIl;
      } catch (e) { rotti++; Registro.errore('import', e, 'avviso', ['backup non leggibile']); }
    }
    if (!recs.length) { avviso(rotti ? 'File non valido: non è un backup di Il mio calendario.' : 'Il backup è vuoto.'); return null; }
    return { recs, allegati, data, rotti };
  }
  async function importa(files: File[]): Promise<void> {
    const x = await leggiFile(files); if (x) await scegli(x.recs, x.allegati, x.data, x.rotti);
  }
  /** Immagini dei fogli a mano del file (solo quelle con il riferimento giusto): quante messe. */
  async function metti(allegati: Record<string, string>): Promise<number> {
    let img = 0;
    for (const [rif, d] of Object.entries(allegati)) if (d.startsWith('data:') && Allegati.rifDi(d) === rif && await Allegati.metti(d)) img++;
    return img;
  }
  // Trasferimento sicuro (21/12, progetto approvato dall'utente via B): il percorso che l'utente ha fatto a mano (Esporta backup → file →
  // Importa), in due tasti certi. Nell'artefatto «Porta nella PWA» salva il backup con un nome riconoscibile; nella PWA «Prendi da Claude»
  // apre la scelta del file, mostra i 4 numeri PRIMA e unisce (mai «Ripristina»: vince la versione più recente, niente si perde).
  async function porta(): Promise<void> {
    const { recs } = await scaricaDati('per-la-PWA');
    Scambio.segna('m', recs.length);
    avviso('Salvato «calendario-per-la-PWA». Nell’app installata: Altro › Dati e backup › I miei dati, «Prendi da Claude», e scegli questo file.', 9000);
  }
  async function prendi(files: File[]): Promise<void> {
    const x = await leggiFile(files); if (!x) return;
    const c = Riepilogo.conta(x.recs, 'unisci');
    if (await chiedi('Prendere i dati da Claude?', [{ testo: 'Unisci', valore: 'unisci' }], 'File ' + quando(x.data) + ': ' + Riepilogo.frase(c) + '.\n\nPer ogni elemento resta la versione più recente: ciò che hai fatto qui dopo non si perde.') !== 'unisci') return;
    const img = await metti(x.allegati);
    Stato.unisci(x.recs, 'unisci'); applicaTema(); Scambio.segna('r', x.recs.length);
    avviso('Da Claude: ' + Riepilogo.frase(c) + (img ? ', ' + immagini(img) : '') + '.', 8000);
  }
  /** Scelta e unione, per un file di backup e per le copie automatiche (P0-5). */
  async function scegli(recs: Rec[], allegati: Record<string, string>, data: string, rotti: number): Promise<void> {
    const qui = Stato.esporta().filter(r => !r.deleted).length, nImg = Object.keys(allegati).length;
    const scelta = await chiedi('Importare il backup?', [
      { testo: 'Unisci', valore: 'unisci' },
      { testo: 'Solo mancanti o eliminati', valore: 'mancanti' },
      { testo: 'Ripristina tutto', valore: 'ripristina', pericolo: true }],
      'Backup ' + quando(data) + ': ' + riepilogo(recs) + (nImg ? ', ' + immagini(nImg) : '') + (rotti ? ' (' + rotti + ' file non leggibili)' : '') + '. Qui ora: ' + qui + ' elementi.\n\n' +
      '«Unisci»: per ogni elemento vince la versione più recente.\n«Solo mancanti o eliminati»: rimette ciò che qui non c’è più, il resto non cambia.\n' +
      '«Ripristina tutto»: riporta ogni elemento com’era nel backup, anche sopra modifiche più recenti fatte qui o su altri dispositivi. Ciò che hai creato dopo il backup resta.');
    if (scelta !== 'unisci' && scelta !== 'mancanti' && scelta !== 'ripristina') return;
    const img = await metti(allegati);
    const c = Riepilogo.conta(recs, scelta);   // I3 del ponte: 4 numeri, contati prima dell'unione (unione.js, caricato da 08-viste.ts con backup.js)
    Stato.unisci(recs, scelta);
    applicaTema();
    avviso((scelta === 'ripristina' ? 'Ripristinato: ' : 'Importato: ') + Riepilogo.frase(c) + (nImg ? ', ' + immagini(img) + ' su ' + nImg : '') + '.', 8000);
  }
  /** Mazzo di flashcard per Anki/Quizlet (spostato qui dalla Preparazione per il peso dei chunk). K-13: le carte a completamento
   *  vanno in un secondo file per il tipo «Cloze» di Anki, con {{c1::…}} al posto di {{…}} (tutti i buchi in c1: una sola carta
   *  che li nasconde insieme, come nell'app). Nome del file senza caratteri vietati. */
  function esportaMazzo(m: Mazzo): number {
    const riga = (a: string[]) => a.map(x => (x || '').replace(/[\t\r\n]+/g, ' ')).join('\t'), carte = Carte.carteDi(m.id);
    const nome = (m.nome || '').replace(/[\\/:*?"<>|\x00-\x1f]+/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 80) || 'Mazzo';
    const salva = (righe: string[], file: string) => (h('a', { download: file + '.txt',
      href: URL.createObjectURL(new Blob([righe.join('\n')], { type: 'text/plain' })) }) as HTMLAnchorElement).click();
    const base = carte.filter(c => c.tipo !== 'cloze').map(c => riga([c.f, c.r]));
    const buchi = carte.filter(c => c.tipo === 'cloze').map(c => riga([c.f.replace(/\{\{((?:[^{}]|\{[^{}]*\})+)\}\}/g, '{{c1::$1}}'), c.r]));
    if (base.length || !buchi.length) salva(['#separator:tab', '#html:false', '#columns:Fronte\tRetro', ...base], nome);
    if (buchi.length) salva(['#separator:tab', '#html:false', '#notetype:Cloze', '#columns:Testo\tExtra', ...buchi], nome + ' (completamento)');
    if (base.length && buchi.length) avviso('Scaricati 2 file: «' + nome + '» (carte base) e «' + nome + ' (completamento)» da importare in Anki con il tipo «Cloze».');
    return (base.length || !buchi.length ? 1 : 0) + (buchi.length ? 1 : 0);
  }
  /** P0-5 audit 17/12: le copie automatiche di questo dispositivo (03-copielocali.ts), dalla più recente; «Ripristina…» chiede come per un backup. */
  async function copie(): Promise<void> {
    const l = await CopieLocali.elenco();
    const { chiudi } = foglio({ titolo: 'Copie automatiche', senzaBozza: true, etichettaSalva: 'Chiudi', corpo: h('div', null,
      h('p.tenue.piccolo', null, 'Una al giorno (le ultime 7), una prima di ogni grande unione (le ultime 3) e il cestino di ciò che hai eliminato da oltre 30 giorni, solo su questo dispositivo, senza le immagini dei fogli.'),
      l.length ? l.map(c => h('div.riga-copia', null,
        h('span', null, new Date(c.quando).toLocaleString('it-IT', { weekday: 'short', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }) + ' · ' + c.n + ' elementi' + (c.tipo === 'unione' ? ', prima di un’unione' : c.tipo === 'cestino' ? ' eliminati da oltre 30 giorni' : '')),
        h('button.btn.neutro', { type: 'button', onclick: async () => { const r = (await CopieLocali.leggi(c.k)).map(x => c.tipo === 'cestino' ? { ...x, deleted: false } : x); chiudi(); await scegli(r, {}, new Date(c.quando).toISOString(), 0); } }, 'Ripristina…')))
        : vuoto('Ancora nessuna copia: la prima arriva poco dopo l’apertura.')) });
  }
  /** U-009: senza Drive, cancellare i dati da questo dispositivo (prima si propone il backup: si perdono). */
  async function cancellaQui(): Promise<void> {
    const s = await chiedi('Cancellare i dati da questo dispositivo?', [{ testo: 'Esporta prima il backup', valore: 'bk' }, { testo: 'Cancella i dati', valore: 'via', pericolo: true }],
      'Senza Google Drive eventi, appunti, flashcard, quiz e piani sono solo qui: si perdono. Esporta prima il backup per tenerli.');
    if (s === 'bk') await esporta();
    else if (s === 'via') { await Privacy.svuotaAccount(); location.reload(); }
  }
  return { esporta, importa, porta, prendi, copie, riepilogo, esportaMazzo, cancellaQui };
})();
