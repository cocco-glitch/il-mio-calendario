// =====================================================================
// 07-backup.ts — U-007 (R1, 06/12): backup con le immagini e importazione che dice cosa fa (chunk backup.js).
// Decisione utente D16 (05/12): «Ripristina» esplicito, con conferma e riepilogo; «solo mancanti o eliminati» come opzione.
// Prima: il file aveva i soli riferimenti «imc-img:…» (immagini perse su un dispositivo nuovo) e «Importa» univa in silenzio,
// quindi un backup più vecchio non ripristinava nulla di ciò che era stato modificato dopo.
// =====================================================================
const Backup = (() => {
  const NOMI: Record<string, [string, string]> = {
    evento: ['evento', 'eventi'], task: ['promemoria', 'promemoria'], appunto: ['appunto', 'appunti'], nota: ['nota', 'note'],
    carta: ['flashcard', 'flashcard'], mazzo: ['mazzo', 'mazzi'], esame: ['esame', 'esami'], categoria: ['categoria', 'categorie'],
  };
  /** «120 eventi, 40 promemoria, 12 appunti e 300 altri dati» (solo elementi non eliminati). */
  function riepilogo(recs: Rec[]): string {
    const c = new Map<string, number>(); let altri = 0;
    for (const r of recs) if (r && !r.deleted) { if (NOMI[r.type]) c.set(r.type, (c.get(r.type) || 0) + 1); else altri++; }
    const parti = Object.keys(NOMI).filter(k => c.get(k)).map(k => c.get(k) + ' ' + NOMI[k][c.get(k) === 1 ? 0 : 1]);
    if (altri) parti.push(altri + (altri === 1 ? ' altro dato' : ' altri dati'));
    return parti.length ? parti.length > 1 ? parti.slice(0, -1).join(', ') + ' e ' + parti[parti.length - 1] : parti[0] : 'nessun elemento';
  }
  const immagini = (n: number) => n + (n === 1 ? ' immagine' : ' immagini');

  /** R1 allineamento (06/12): file e raccolta delle immagini sono quelli della copia d'emergenza (scaricaDati, 09-main.ts), senza tempo massimo. */
  async function esporta(): Promise<void> {
    const { recs, allegati, mancanti } = await scaricaDati('backup'), nImg = Object.keys(allegati).length;
    avviso('Backup: ' + riepilogo(recs) + (nImg || mancanti ? ' · ' + immagini(nImg) : '') + (mancanti ? ' (' + mancanti + ' non trovate su questo dispositivo)' : '') + '.', 7000);
  }

  async function importa(files: File[]): Promise<void> {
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
    if (!recs.length) { avviso(rotti ? 'File non valido: non è un backup di Il mio calendario.' : 'Il backup è vuoto.'); return; }
    const qui = Stato.esporta().filter(r => !r.deleted).length, nImg = Object.keys(allegati).length;
    const quando = data ? 'del ' + new Date(data).toLocaleDateString('it-IT', { day: 'numeric', month: 'long', year: 'numeric' }) : 'senza data';
    const scelta = await chiedi('Importare il backup?', [
      { testo: 'Unisci', valore: 'unisci' },
      { testo: 'Solo mancanti o eliminati', valore: 'mancanti' },
      { testo: 'Ripristina tutto', valore: 'ripristina', pericolo: true }],
      'Backup ' + quando + ': ' + riepilogo(recs) + (nImg ? ', ' + immagini(nImg) : '') + (rotti ? ' (' + rotti + ' file non leggibili)' : '') + '. Qui ora: ' + qui + ' elementi.\n\n' +
      '«Unisci»: per ogni elemento vince la versione più recente.\n«Solo mancanti o eliminati»: rimette ciò che qui non c’è più, il resto non cambia.\n' +
      '«Ripristina tutto»: riporta ogni elemento com’era nel backup, anche sopra modifiche più recenti fatte qui o su altri dispositivi. Ciò che hai creato dopo il backup resta.');
    if (scelta !== 'unisci' && scelta !== 'mancanti' && scelta !== 'ripristina') return;
    let img = 0;
    for (const [rif, d] of Object.entries(allegati)) if (d.startsWith('data:') && Allegati.rifDi(d) === rif && await Allegati.metti(d)) img++;
    const n = Stato.unisci(recs, scelta);
    applicaTema();
    avviso((scelta === 'ripristina' ? 'Ripristino completato: ' : 'Importazione completata: ') + n + (n === 1 ? ' elemento aggiornato' : ' elementi aggiornati') + (nImg ? ', ' + immagini(img) + ' su ' + nImg : '') + '.', 7000);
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
  return { esporta, importa, riepilogo, esportaMazzo };
})();
