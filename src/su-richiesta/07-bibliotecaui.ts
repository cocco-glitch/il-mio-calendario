// 07-bibliotecaui.ts — v0.73 (P0 della Biblioteca, chunk biblioteca-ui.js, al primo «📚 Biblioteca»).
// Foglio della Biblioteca e gestione dei file: cestino per singolo PDF con Annulla, eliminazione definitiva protetta
// (mai se il PDF serve ancora; byte locali liberati solo se nessun libro lo cita; Drive mai toccato), niente doppioni
// (stesso file = «già presente»; stesso titolo con un altro file = nuova versione o libro separato), versioni sostituite
// tenute in `precedenti`. Le funzioni pure sono qui sopra; Stato/PdfCache/Drive servono solo al foglio.

const BibliotecaUI = (() => {
  const { idLibro, unisci, elenco, libri, pdfDi, parteDi } = Biblioteca;
  /** Granularità P0: solo i PDF scelti vanno nel cestino del libro; gli altri PDF dello stesso libro restano. */
  function cestinaPdf(l: LibroRec, ids: Set<string>, quando: number): LibroRec {
    const via = l.pdf.filter(p => p.id && ids.has(p.id));
    return via.length ? { ...l, pdf: l.pdf.filter(p => !via.includes(p)), pdfCestino: [...(l.pdfCestino || []), ...via.map(p => ({ ...p, via: quando, pos: l.pdf.indexOf(p) }))] } : l;
  }
  function ripristinaPdf(l: LibroRec, id: string, quando = Date.now()): LibroRec {
    const c = (l.pdfCestino || []).find(p => p.id === id); if (!c) return l;
    const { via: _via, pos, ...p } = c, resto = l.pdf.filter(x => x.nome !== p.nome);   // torna al suo posto: l'ordine delle parti conta
    resto.splice(Math.min(pos ?? resto.length, resto.length), 0, p);
    return UnioneLibro.segna({ ...l, pdf: resto, pdfCestino: (l.pdfCestino || []).filter(x => x !== c) }, id, false, quando);
  }
  /** Dove il libro usa ancora il file `nome` (pagine confermate, letture del percorso): chiavi degli step. */
  function usiPdf(l: LibroRec, nome: string): string[] {
    const r = Object.entries(l.risoluzioniStudio || {}).filter(([, v]) => (v.intervalli || []).some(i => i.file === nome)).map(([k]) => k);
    const le = Object.entries(l.lettureStudio || {}).filter(([, v]) => v && v.ultima && v.ultima.file === nome).map(([k]) => k);
    return [...new Set([...r, ...le])];
  }
  /** Eliminazione definitiva di un PDF dal cestino del libro (mai dai PDF attivi). */
  const eliminaPdf = (l: LibroRec, id: string, quando = Date.now()): LibroRec => UnioneLibro.segna({ ...l, pdfCestino: (l.pdfCestino || []).filter(p => p.id !== id) }, id, true, quando);
  /** Un id di file è ancora citato da un libro (attivo, nel cestino o tra le versioni precedenti)? Allora i byte restano. */
  const citato = (libri: LibroRec[], id: string) => libri.some(l => [...(l.pdf || []), ...(l.pdfCestino || [])].some(p => p.id === id || (p.precedenti || []).some(v => v.id === id)));
  /** Tutti i libri, anche quelli eliminati interi: dal Cestino tornano, e i loro byte servono. */
  const tutti = () => [...Stato.rec.values()].filter(r => r.type === 'libro') as LibroRec[];
  /** Stesso file già nella Biblioteca (id uguale), attivo o nel cestino. */
  function giaPresente(libri: LibroRec[], id: string): { libro: LibroRec; cestino: boolean } | null {
    for (const l of libri) if (!l.deleted) {
      if ((l.pdf || []).some(p => p.id === id)) return { libro: l, cestino: false };
      if ((l.pdfCestino || []).some(p => p.id === id)) return { libro: l, cestino: true };
    }
    return null;
  }
  /** Libro separato con lo stesso titolo: «Titolo (2)», «Titolo (3)»… con un id libero. */
  function nomeLibero(esiste: (id: string) => boolean, materia: string, nome: string): string {
    for (let k = 2; ; k++) { const n = nome + ' (' + k + ')'; if (!esiste(idLibro(materia, n))) return n; }
  }

  /**
   * U-036: il file è una parte di un libro diviso? Sì se il nome ha un intervallo di pagine credibile: con il numero di pagine
   * del PDF noto deve combaciare (±5%, almeno ±3); senza, almeno 10 pagine e non due anni («Storia 1914-1918»).
   */
  type Aggiunta = AggiuntaPdf;
  /**
   * Un file nella Biblioteca senza doppioni: stesso id → «già presente» (o ripristinato dal cestino); stesso titolo con
   * un file diverso → `nuovaVersione(titolo)` decide tra nuova versione (true), libro separato «Titolo (2)» (false)
   * e niente (null, U-202: Annulla o Esc non aggiungono il file e ne tolgono i byte dalla cache).
   */
  type Versione = (titolo: string, ha?: number, questo?: number) => boolean | null | Promise<boolean | null>;
  /** `dentro` (U-052 I2, Studia › fonti): il libro dove vanno i file, già esistente (con id) o nuovo (solo nome); niente ricerca delle parti. */
  type Dentro = { id?: string; nome: string; materia?: string };
  async function aggiungi(out: Aggiunta, materia: string, cartella: string, pdf: PdfLibro, nuovaVersione: Versione, dentro?: Dentro): Promise<void> {
    const c = giaPresente(libri(), pdf.id!);
    if (c) {
      if (c.cestino) { await Stato.salva(ripristinaPdf(c.libro, pdf.id!)); out.note.push(pdf.nome + ': era nel cestino, ripristinato'); }
      else out.note.push(pdf.nome + ': già presente in «' + c.libro.nome + '»');
      out.ids.push(pdf.id!); return;
    }
    await caricaFontiStudio();
    const titolo = (x: string) => FontiStudio.esatto(x.replace(/\.pdf$/i, '')); let nome = titolo(pdf.nome), lid = FontiStudio.idPer(materia, nome, pdf.id!, pdf.nome);
    // U-036: «Titolo 1-300.pdf» e «Titolo 301-600.pdf» = parti dello stesso libro (nome base, segmentoDa), se quel libro è a parti
    const parte = parteDi(pdf.nome, pdf.pagine), idP = parte ? FontiStudio.idPer(materia, parte.libro, '', pdf.nome) : '', base = parte && FontiStudio.conCestino(idP);
    if (dentro) { nome = dentro.nome; materia = dentro.materia || materia; lid = dentro.id || FontiStudio.idPer(materia, nome, pdf.id!, pdf.nome); }
    else if (parte && (!base || base.pdf.every(p => p.segmentoDa))) { nome = parte.libro; lid = idP; pdf = { ...pdf, segmentoDa: parte.da }; }
    // 24/12 (D): il libro è nel cestino, intero: torna com'era (prima ne nasceva uno vuoto con lo stesso id, e i suoi dati si perdevano)
    const tolto = Stato.prendi(lid) ? undefined : FontiStudio.eliminato(lid), suo = tolto && giaPresente([tolto], pdf.id!), prec = tolto || Stato.prendi<LibroRec>(lid);
    const torna = () => out.note.push(pdf.nome + ': «' + tolto!.nome + '» era nel cestino, ripristinato com’era');
    if (suo) { await Stato.salva(suo.cestino ? ripristinaPdf(tolto!, pdf.id!) : tolto!); torna(); out.ids.push(pdf.id!); return; }
    // 25/12 (6g.1.e): «Lez.PDF», spazi doppi o accenti scritti in un altro modo: due file diversi finivano nello stesso libro senza la domanda
    const era = prec?.pdf.find(p => p.id && titolo(p.nome) === titolo(pdf.nome)), nv = era ? await nuovaVersione(nome, era.pagine, pdf.pagine) : !!prec || !FontiStudio.omonimi(materia, nome, pdf.nome).some(id => Stato.prendi(id));   // 25/12: due omonimi vivi, «nuova versione» di quale? Libro a parte
    if (nv === null) { if (!citato(tutti(), pdf.id!)) await liberaCache(pdf.id!); out.note.push(pdf.nome + ': annullato, non aggiunto'); return; }
    if (era && nv) pdf = { ...pdf, nome: era.nome };   // la versione nuova prende il posto di quella: il nome del file fa da chiave
    if (!nv) { nome = nomeLibero(b => [...Stato.rec.keys()].some(id => (id + '~').startsWith(b + '~')), materia, nome); lid = FontiStudio.idPer(materia, nome, pdf.id!); }
    await Stato.salva(unisci(FontiStudio.conCestino(lid), lid, materia, nome, '', pdf, Date.now()));
    if (tolto && nv) { torna(); out.tornati = (out.tornati || 0) + 1; }
    out.ids.push(pdf.id!);
    if (cartella) await Cartelle.sposta([lid], cartella);
  }
  // D5.8: dialogo dell'app al posto di confirm; U-202: Annulla/Esc = null, il file non entra
  // 25/12: le pagine dei due file, se si sanno per entrambi e sono diverse (di un file nuovo da Drive non si sanno, e non si scarica per contarle)
  const versione: Versione = async (titolo, ha = 0, questo = 0) => (r => r === null ? null : r === 's')(await chiedi('«' + titolo + '» è già nella Biblioteca con un altro file', [{ testo: 'È una nuova versione', valore: 's' }, { testo: 'È un libro diverso', valore: '' }],
    (ha && questo && ha !== questo ? 'Quello che hai ha ' + plurale(ha, 'pagina', 'pagine') + ', questo ' + questo + '. ' : '') + 'Con una nuova versione le pagine già confermate di questo file andranno ricontrollate.'));
  /** N34: finché legge e conserva i PDF è «lavoro in corso»: l'app non si ricarica da sola. */
  async function daDispositivo(files: File[], materia: string, cartella: string, nuovaVersione: Versione = versione, dentro?: Dentro, dove?: HTMLElement): Promise<Aggiunta> {
    const out: Aggiunta = { ids: [], note: [], no: [] }, testa = h('b'), riga = h('div', { 'aria-live': 'off' }), barra = h('progress', { max: files.length, value: 0, 'aria-label': 'PDF aggiunti', style: { width: '100%', accentColor: 'var(--accento)' } }) as HTMLProgressElement;
    dove?.replaceChildren(h('section.card', { style: { marginTop: '12px' } }, testa, riga, barra, h('p', null, 'Tieni l’app aperta: quelli finiti restano in Biblioteca.'),
      h('div.bottoni', null, h('button.btn.neutro', { type: 'button', onclick: () => { out.annullato = true; riga.textContent = 'Annullo…'; } }, 'Annulla'))));
    const dico = (i: number, t: string, q: number) => { testa.textContent = i + 1 + ' di ' + files.length + ' · «' + files[i].name.replace(/\.pdf$/i, '') + '»'; riga.textContent = t; barra.value = i + q * .9; };
    await Schermo.durante(caricaChunk('lettore-file.js', () => typeof AggiungiPdf !== 'undefined').then(() => AggiungiPdf.conserva(files, out, pdf => aggiungi(out, materia, cartella, pdf, nuovaVersione, dentro), dico)));
    dove?.replaceChildren(); return salvati(out);
  }
  /** N39 (24/12, segnalazione dell'utente: 37 PDF su 50, poi l'app ripartita da Oggi). Toccato «Fatto» l'app si credeva libera, e una versione nuova poteva ricaricarla a metà. I moduli si
   *  caricano prima di scegliere: se serve una ricarica succede lì, senza perdere niente. Dopo la scelta è «lavoro in corso» fino all'ultimo file. `dico(quanti fatti, totale)`. */
  async function daDrive(materia: string, cartella: string, dico?: (n: number, tot: number) => void): Promise<Aggiunta> {
    const out: Aggiunta = { ids: [], note: [], no: [] };
    if (serveGoogle()) return out;
    await caricaFontiStudio();
    const sc = await scegliFileDrive({ mime: 'application/pdf', multi: true, titolo: 'PDF da Drive per la Biblioteca' });
    await Schermo.durante((async () => {
      for (const [i, f] of sc.entries()) try { dico?.(i, sc.length); await aggiungi(out, materia, cartella, { nome: f.name, id: f.id }, versione); }
        catch (e) { console.warn(e); out.rimasti = sc.slice(i).filter(x => !out.ids.includes(x.id)).map(x => x.name); break; }
    })());
    return salvati(out);
  }
  /** 6g.1.l (24/12, D): un salvataggio che non riesce non dà errore (Stato ritenta da solo): a memoria piena si contavano come aggiunti anche i libri che alla chiusura si perdono. */
  async function salvati(out: Aggiunta): Promise<Aggiunta> {
    await Stato.scritto().catch(() => undefined); out.persi = libri().filter(l => Stato.inAttesa(l.id)).flatMap(l => l.pdf).filter(p => out.ids.includes(p.id!)).length; return out;
  }
  const fuori = (a: Aggiunta): string => { const l = a.rimasti || [], k = l.length - 3; return l.length ? 'Non aggiunti (' + l.length + '): ' + l.slice(0, 3).map(x => '«' + x + '»').join(', ') + (k > 0 ? k === 1 ? ' e un altro' : ' e altri ' + k : '') + '.' : ''; };
  const liberaCache = (id: string): Promise<void> => PdfCache.libera(id);   // al primo uso: i test Node caricano il chunk senza app.js

  /** Elementi salvati (piani, quiz, appunti…) che citano l'id del file. */
  /** Audit 17/12 n. 10: più id in una passata (usiLibro serializzava ogni record una volta per PDF). */
  const citatoDa = (id: string | string[]) => { const q = ([] as string[]).concat(id).map(x => '"' + x + '"'); return q.length ? [...Stato.rec.values()].filter(r => { if (r.deleted || r.type === 'libro') return false; const t = JSON.stringify(r); return q.some(x => t.includes(x)); }) : []; };
  /** Eliminazione definitiva: bloccata se il PDF serve ancora (pagine confermate, letture, piani salvati). Vero se eliminato. */
  async function eliminaPerSempre(l: LibroRec, p: PdfLibro, msg: (t: string) => void): Promise<boolean> {
    const file = () => [p.id!, ...(p.precedenti || []).map(v => v.id!).filter(Boolean)];   // con le versioni precedenti: si cancellano insieme, quindi conta anche chi cita quelle
    const serve = () => {
      const usi = l.pdf.some(x => x.nome === p.nome) ? [] : usiPdf(l, p.nome), piani = citatoDa(file()).length;
      if (usi.length || piani) { msg('«' + p.nome + '» serve ancora a ' + [usi.length ? plurale(usi.length, 'passo', 'passi') + ' del percorso di studio' : '', piani ? plurale(piani, 'piano o elemento salvato', 'piani o elementi salvati') : ''].filter(Boolean).join(' e ') + ': ripristinalo, oppure sostituiscilo con una nuova versione.'); return true; }
      return false;
    };
    if (serve()) return false;
    if (await chiedi('Eliminare per sempre «' + p.nome + '»?', [{ testo: 'Elimina', valore: 's', pericolo: true }], 'Non si può annullare.' + (p.id!.startsWith('locale-') ? ' La copia sul dispositivo viene cancellata.' : ' Il file su Drive resta dov’è.')) !== 's') return false;
    // 25/12: il libro com'è adesso, non com'era prima della domanda. Eliminato intanto (qui o altrove) non si riscrive: ricompariva
    const ora = Stato.prendi<LibroRec>(l.id), q = ora?.pdfCestino?.find(x => x.id === p.id); if (!q) return false;
    l = ora!; p = q; if (serve()) return false;
    await Stato.salva(eliminaPdf(l, p.id!));
    const resto = tutti();
    for (const id of file()) if (!citato(resto, id)) await liberaCache(id);
    msg('«' + p.nome + '» eliminato per sempre.'); return true;
  }

  /** 04/12 (A5, un solo modulo): materia scrivibile anche con l'app vuota, cartella, dispositivo e Drive. Usato dal foglio qui
   *  sotto e da «＋ Aggiungi» della pagina Biblioteca. `dopo` riceve gli id aggiunti e il testo da mostrare. */
  function moduloAggiungi(materia: string, cartella: string, dopo: (a: Aggiunta, testo: string) => void): { el: HTMLElement; stato: HTMLElement } {
    const mats = materieScelta(materia);   // U-035 M (R10): la sorgente unica (anche le materie dei libri)
    if (materia && !mats.some(o => stessaMateria(o[0], materia))) mats.unshift([materia, nomeMateria(materia)]);
    const mat = campoMateria(mats, materia, materiaPerNome, true);   // U-035: niente prima materia scelta in silenzio
    const stato = h('div.tenue.piccolo', { 'aria-live': 'polite' }, mats.length ? (cartella ? 'Vanno in «' + Cartelle.nome(cartella) + '». ' : '') + 'I PDF restano sul dispositivo o su Drive.' : 'Scrivi la materia del libro, poi scegli il PDF.');
    const quanti = (a: Aggiunta) => a.ids.length - a.note.length + (a.tornati || 0);
    const piena = (a: Aggiunta) => { const p = a.persi || 0, n = quanti(a);
      return p ? n - p + ' PDF salvat' + (n - p === 1 ? 'o' : 'i') + ' su ' + n + ': la memoria del dispositivo è piena. ' + (p === 1 ? 'L’altro si perde' : 'Gli altri ' + p + ' si perdono') + ' se chiudi l’app: libera spazio.' : ''; };
    const fatto = (a: Aggiunta, da: string) => { const n = quanti(a), k = libri().filter(l => l.pdf.some(p => a.ids.includes(p.id!))).length;   // «Trattato 1-20», «21-40»: più PDF in un libro, e si dice
      dopo(a, [a.persi ? piena(a) : n ? n + ' PDF aggiunt' + (n === 1 ? 'o ' : 'i ') + da + (k < n && !a.note.length ? ', in ' + k + (k === 1 ? ' libro' : ' libri') : '') + '.' : '', ...a.note.map(x => x + '.'), fuori(a)].filter(Boolean).join(' ')); };
    // «Fatto» toccato prima della fine: il lavoro continua, e l'esito arriva con un avviso
    const daDrv = async (m: string) => { let detto = false; const a = await daDrive(m, cartella, (n, tot) => { stato.textContent = 'Aggiungo ' + (n + 1) + ' di ' + tot + '… Tieni l’app aperta.';
      if (!detto && !stato.isConnected) { detto = true; avviso('Aggiungo ancora i PDF, ' + (n + 1) + ' di ' + tot + '. Ti avviso quando ho finito.', 6000); } }); fatto(a, 'da Drive'); if (!stato.isConnected && a.ids.length + (a.rimasti?.length || 0)) avviso(stato.textContent!, 12000); };
    const prova = (f: (m: string) => Promise<void>) => { const m = codiceMateria(mat.value); if (!m) { stato.textContent = mats.length ? 'Scegli o scrivi prima la materia.' : 'Scrivi prima la materia.'; return; } f(m).catch((e: any) => { stato.textContent = 'Errore: ' + (e && e.message || e); }); };
    const file = h('input', { type: 'file', accept: 'application/pdf', multiple: true, hidden: true, onchange: () => prova(async m => {
      const fs = [...file.files || []]; file.value = ''; if (fs.length) await leggi(fs, m);
    }) }) as HTMLInputElement;
    /** Legge i file e, se qualcuno resta fuori, dice quali e perché; «Riprova» solo dove può cambiare qualcosa. */
    const leggi = async (fs: File[], m: string): Promise<void> => {
      const a = await daDispositivo(fs, m, cartella, versione, undefined, stato), n = quanti(a) - (a.persi || 0), k = a.no.length, ri = a.no.filter(x => x[2]).map(x => x[0]); fatto(a, 'dal dispositivo'); if (!k) return;
      const pdf = n === 1 ? '1 PDF aggiunto' : n ? n + ' PDF aggiunti' : 'Nessun PDF aggiunto', altri = n ? ', ' + k + (k === 1 ? ' non aggiunto' : ' non aggiunti') : '';
      stato.replaceChildren(h('section.card', { style: { marginTop: '12px' } }, h('b', null, a.annullato ? 'Annullato: ' + (n ? pdf : pdf.toLowerCase().replace('pdf', 'PDF')) + altri : pdf + altri), a.persi ? h('p', null, piena(a)) : null, ...a.note.map(x => h('div', null, x + '.')),
        ...a.annullato ? n ? [h('p', null, n === 1 ? 'Quello finito resta in Biblioteca.' : 'I ' + n + ' finiti restano in Biblioteca.')] : [] : a.no.map(([f, t]) => h('div.voce-lista', null, h('span.voce-corpo', null, h('span.voce-titolo', null, f.name), h('span.voce-sotto', null, t)))),
        h('div.bottoni', null, ri.length && !a.annullato ? h('button.btn', { type: 'button', onclick: () => void leggi(ri, m) }, ri.length === 1 ? 'Riprova questo' : 'Riprova questi ' + ri.length) : null, h('button.btn.neutro', { type: 'button', onclick: () => stato.replaceChildren() }, 'Chiudi'))));
    };
    return { stato, el: h('div', null, h('div.gruppo', null, riga('Materia', mat.el)), h('div.bottoni', null, file,
      h('button.btn', { type: 'button', onclick: () => prova(async () => file.click()) }, '📱 Dal dispositivo'),   // U-035: la materia prima di scegliere i file
      h('button.btn.neutro', { type: 'button', onclick: () => prova(daDrv) }, '☁️ Da Drive')), stato) };
  }

  /** Foglio «📚 Biblioteca»: con `campo` (fonti di «Crea piano») la selezione multipla diventa la lista dei PDF del piano. */
  function apri(campo?: HTMLInputElement, materia = ''): void {
    const scelti = new Set((campo ? campo.value : '').split(/[,\s]+/).filter(Boolean));
    const cerca = h('input', { type: 'search', placeholder: 'Cerca per titolo, file, cartella o materia…', 'aria-label': 'Cerca nella Biblioteca', oninput: () => disegna() }) as HTMLInputElement;
    const lista = h('div.lista-file'), cestino = h('div.tenue.piccolo');
    const mod = moduloAggiungi(materia, '', (a, t) => { a.ids.forEach(id => scelti.add(id)); stato.textContent = t; disegna(); }), stato = mod.stato;
    function disegna(): void {
      svuota(lista);
      const gruppi = elenco(libri().map(l => ({ ...l, cartella: Cartelle.nome(Cartelle.di(l.id)) })), cerca.value, nomeMateria);
      if (!gruppi.length) lista.append(h('div.tenue.piccolo', null, cerca.value ? 'Nessun materiale trovato.' : 'Biblioteca vuota: aggiungi PDF dal dispositivo o da Drive.'));
      for (const g of gruppi) {
        lista.append(h('div.piccolo', null, h('b', null, '📁 ' + g.cartella)));
        let ultimo = '';
        for (const v of g.voci) {
          const delLibro = g.voci.filter(x => x.libro === v.libro);
          if (delLibro.length > 1 && v.libro !== ultimo) {   // libro a più file: una casella seleziona tutti i suoi PDF
            const tutti = h('input', { type: 'checkbox', 'aria-label': 'Tutto il libro ' + v.titolo, checked: delLibro.every(x => scelti.has(x.id)),
              onchange: () => { delLibro.forEach(x => tutti.checked ? scelti.add(x.id) : scelti.delete(x.id)); disegna(); } }) as HTMLInputElement;
            lista.append(h('label', { style: { display: 'block' } }, tutti, ' 📚 ' + v.titolo + ' — tutto il libro (' + delLibro.length + ' PDF)'));
          }
          ultimo = v.libro;
          const c = h('input', { type: 'checkbox', 'aria-label': 'PDF ' + v.pdf, checked: scelti.has(v.id), onchange: () => { if (c.checked) scelti.add(v.id); else scelti.delete(v.id); } }) as HTMLInputElement;
          const dove = h('span.tenue', null, v.id.startsWith('locale-') ? ' · 📱 dispositivo, versione ' + (v.versione || '').slice(0, 8) : ' · ☁️ Drive');
          if (v.id.startsWith('locale-')) void PdfCache.presente(v.id + '@' + v.versione).then(ok => { if (ok === false) dove.textContent += ' · ⚠ non più in cache: aggiungilo di nuovo'; });
          lista.append(h('label', { style: { display: 'block', marginLeft: delLibro.length > 1 ? '1.5em' : '' } }, c, ' 📄 ' + v.titolo + (v.pdf.replace(/\.pdf$/i, '') !== v.titolo ? ' (' + v.pdf + ')' : '') + (v.pagine ? ' · ' + v.pagine + ' pag.' : ''), dove));
        }
      }
      // 21/12 (allineamento L-C, ok utente): il Cestino doppio è uscito dal foglio; Ripristina ed Elimina stanno nella vista «Nel cestino»
      const via = [...Stato.rec.values()].filter(r => r.type === 'libro' && r.deleted).length + libri().reduce((n, l) => n + (l.pdfCestino || []).length, 0);
      cestino.textContent = via ? '🗑 ' + via + ' nel cestino: si ripristinano in Biblioteca, vista «Nel cestino».' : '';
    }
    const butta = () => { const ids = new Set([...scelti].filter(id => pdfDi(id))); if (!ids.size) { stato.textContent = 'Seleziona almeno un PDF.'; return; }
      const toccati = libri().filter(l => !l.deleted && l.pdf.some(p => p.id && ids.has(p.id)));
      for (const l of toccati) void Stato.salva(cestinaPdf(l, ids, Date.now()));
      ids.forEach(id => scelti.delete(id)); disegna();
      const detto = h('span'); seSalvato(detto, ids.size + ' PDF nel cestino; gli altri PDF dei libri restano. I file su Drive non si toccano. ');
      svuota(stato); stato.append(detto,
        h('button.btn.neutro', { type: 'button', onclick: () => { for (const l0 of toccati) { let l = Stato.prendi<LibroRec>(l0.id)!; ids.forEach(id => { l = ripristinaPdf(l, id); }); void Stato.salva(l); } ids.forEach(id => scelti.add(id)); svuota(stato); seSalvato(stato, 'Ripristinati.'); disegna(); } }, '↶ Annulla')); };
    foglio({ titolo: '📚 Biblioteca', etichettaSalva: campo ? 'Usa nel piano' : 'Chiudi', senzaBozza: true,
      corpo: h('div.modulo', null, cerca, lista, h('div.bottoni', null,
        h('button.btn.neutro', { type: 'button', onclick: butta }, '🗑 Nel cestino')),
        mod.el, cestino, h('div.tenue.piccolo', null, 'I PDF restano sul dispositivo o su Drive; al piano serve solo l’indice.')),
      salva: () => {
        if (!campo) return;
        const ids = [...scelti].filter(id => pdfDi(id) || (!id.startsWith('locale-') && !citato(libri(), id)));   // niente PDF nel cestino
        campo.value = ids.join(', '); campo.dispatchEvent(new Event('input'));
        avviso('📚 ' + ids.length + ' PDF nel piano.');
      } });
    disegna();
  }

  /** 06/12: cosa usa un libro (passi, elementi salvati, piani AI); qui e non in biblioteca-pagina.js, che era al tetto di 8 KB. */
  function usiLibro(l: LibroRec): { passi: string[]; elementi: Rec[]; piani: PkPianoAI[] } {
    const passi = [...new Set([...Object.keys(l.risoluzioniStudio || {}), ...Object.keys(l.lettureStudio || {})])], el = new Map<string, Rec>();
    citatoDa([...l.pdf, ...(l.pdfCestino || [])].map(p => p.id!).filter(Boolean)).forEach(r => el.set(r.id, r));
    const elementi = [...el.values()];
    const piani = elementi.filter(r => r.type === 'pacchetto' && (r as any).contenuto?.origine === 'ai_neuro').map(r => (r as any).contenuto as PkPianoAI)
      .sort((a, b) => String(a.aggiornato || '').localeCompare(String(b.aggiornato || '')));
    return { passi, elementi, piani };
  }
  /** «Usato da» del libro (sta qui per il tetto di biblioteca-pagina.js). */
  const voceUso = (t: string, f: (() => void) | null) => f ? h('button.voce-lista', { type: 'button', onclick: f }, h('span.voce-titolo', { style: { whiteSpace: 'normal' } }, t), icona('dx', 18)) : h('div.bib-sotto', null, t);
  function collegamenti(l: LibroRec): HTMLElement {
    const u = usiLibro(l);
    return h('div.bib-lista', null,
      h('h3', null, 'Passi del percorso di studio'), u.passi.length ? h('div.gruppo', null, u.passi.map(k => voceUso((() => { try { return Studio.etichetta(k); } catch (_) { return k; } })(), Studio.trovaSotto(k) ? () => vaiStudio('piano', { sub: k }) : null))) : h('p.tenue.piccolo', null, 'Nessun passo usa ancora questo libro.'),
      // U-095: ogni elemento si apre; il piano ha il titolo nel contenuto (prima si vedeva l'id)
      h('h3', null, 'Elementi salvati'), u.elementi.length ? h('div.gruppo', null, u.elementi.map((r: any) => voceUso((({ pacchetto: 'Piano', qcreato: 'Quiz', carta: 'Flashcard', mazzo: 'Mazzo', appunto: 'Appunto', esame: 'Esame' } as Record<string, string>)[r.type] || 'Elemento') + ' · ' + (r.titolo || r.contenuto?.titolo || r.nome || 'senza titolo'),
        r.contenuto?.tipo === 'piano' ? () => apriPianoDi(r.contenuto.id) : r.type === 'qcreato' ? () => CreaQuiz.apri(r) : r.type === 'appunto' ? () => apriAppunto(r) : /^(mazzo|carta)$/.test(r.type) ? () => vaiStudio('carte') : null))) : h('p.tenue.piccolo', null, 'Nessun piano, quiz o appunto cita i suoi file.'));
  }
  /** 21/12 (allineamento L-C, ok utente): riga della Panoramica che apre la vista «Lezioni» sul solo libro; qui per il tetto di biblioteca-pagina.js. */
  const lezioniDi = (l: LibroRec, f: () => void) => { const n = Stato.tutti<LezioneRec>('lezione').filter(z => z.fileId === l.id && z.schermate?.length).length;
    return n ? h('div.bib-scheda', null, h('b', null, 'Lezioni'), h('span', null, n === 1 ? '1 lezione creata in Claude' : n + ' lezioni create in Claude'),
      h('button.btn-testo', { type: 'button', onclick: f }, 'Lezioni di questo libro (' + n + ')')) : null; };
  return { lezioniDi, collegamenti, cestinaPdf, ripristinaPdf, usiPdf, eliminaPdf, citato, liberaCache, giaPresente, nomeLibero, daDispositivo, daDrive, fuori, citatoDa, usiLibro, eliminaPerSempre, apri, moduloAggiungi };
})();
