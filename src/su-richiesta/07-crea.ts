// 07-crea.ts — 03/12 (fase C): un solo percorso «＋ Crea» per quiz, flashcard e appunti (chunk crea.js, al primo tocco).
// Passo 1: cosa creare. Passo 2: da quale fonte (piano AI, libro della Biblioteca, appunto, argomento). Poi parte il flusso
// che già esiste e lavora da solo. Gli strumenti tecnici (Centro di creazione, coda, quote)
// non sono qui: il Centro di creazione resta in Studio › Altro › «Centro di creazione (avanzato)».

type CosaCrea = 'quiz' | 'carte' | 'appunti' | 'mappe';
interface FonteCrea { k: 'piano' | 'libro' | 'altro' | 'appunto' | 'argomento' | 'importa' | 'mazzo' | 'vuoto' | 'mappa' | 'concetti'; id?: string; titolo: string; sotto: string; }
interface DatiCrea { piani: { id: string; titolo: string }[]; libri: { id: string; nome: string; materia: string; /** blocco 3: la mappa nasce dall'indice */ indice?: boolean }[]; /** blocco 3: le mappe più recenti, fonte di quiz e flashcard */ mappe?: { id: string; titolo: string; /** 18/12: voto della revisione, mostrato fra le fonti del quiz (prima nel modulo «Crea un quiz», tolto) */ voto?: number }[]; appunti: { id: string; titolo: string }[]; /** U-052: altri libri oltre a quelli in elenco */ altri?: boolean; }

const Crea = (() => {
  const COSE: [CosaCrea, string, string][] = [
    ['quiz', 'Quiz', 'Scelta multipla e completamenti'],
    ['carte', 'Flashcard', 'Domanda e risposta, con i ripassi'],
    ['appunti', 'Appunti', 'Una pagina, anche scritta a penna'],
    ['mappe', 'Mappa', 'Rettangoli e legami: li scrivi tu'],   // mappe concettuali, blocco 3 (14/12)
  ];
  /** Le fonti proposte per ciascun tipo, in ordine (modulo puro rispetto al DOM: testato nella suite). */
  function fonti(cosa: CosaCrea, d: DatiCrea): FonteCrea[] {
    const piani = d.piani.map(p => ({ k: 'piano' as const, id: p.id, titolo: p.titolo, sotto: 'Scegli giornate o argomenti, con le flashcard' }));
    const libri: FonteCrea[] = d.libri.map(l => ({ k: 'libro' as const, id: l.id, titolo: l.nome, sotto: 'Libro della Biblioteca · ' + l.materia }));
    if (d.altri) libri.push({ k: 'altro', titolo: 'Un altro libro…', sotto: 'Tutta la Biblioteca' });   // U-052: un libro vecchio resta raggiungibile
    const appunti = d.appunti.map(a => ({ k: 'appunto' as const, id: a.id, titolo: a.titolo || 'Appunto senza titolo', sotto: 'Dal testo del tuo appunto' }));
    // blocco 3: una mappa è una fonte come un appunto. Quiz: l'AI usa solo il testo della mappa (la regola «solo le FONTI» del motore quiz);
    // flashcard: nascono dai rettangoli e dai legami, senza AI.
    const mappe = (s: string, rev = false) => (d.mappe || []).map(m => ({ k: 'mappa' as const, id: m.id, titolo: m.titolo || 'Mappa senza titolo',
      sotto: s + (!rev ? '' : m.voto !== undefined ? ' · revisionata ' + m.voto + '/30' : ' · non revisionata') }));
    if (cosa === 'mappe') return [{ k: 'vuoto', titolo: 'Mappa vuota', sotto: 'Parti dall’argomento centrale' }, { k: 'concetti', titolo: 'Dai concetti dei quiz', sotto: 'Scegli il libro: la mappa nasce già colorata' },
      ...libri.filter(l => l.k === 'altro' || d.libri.some(x => x.id === l.id && x.indice)).map(l => l.k === 'altro' ? l : ({ ...l, sotto: 'Dai titoli dell’indice · ' + l.sotto.split(' · ')[1] }))];
    if (cosa === 'quiz') return [...piani, ...libri, ...mappe('Dal testo della tua mappa', true), { k: 'argomento', titolo: 'Un argomento', sotto: 'Dall’indice, dalle pagine o dal tuo Drive' }, { k: 'importa', titolo: 'Quiz già pronti su Drive', sotto: 'File «… quiz» fatti fuori dall’app' }];
    if (cosa === 'carte') return [...appunti, ...mappe('Un concetto per carta, senza AI'), { k: 'mazzo', titolo: 'Le scrivo io', sotto: 'Un mazzo nuovo, carta per carta' }, { k: 'importa', titolo: 'Da file', sotto: 'Anki, Quizlet, Markdown o JSON' }];
    return [{ k: 'vuoto', titolo: 'Pagina nuova', sotto: 'Vuota o da un modello' }, ...libri.map(l => l.k === 'altro' ? l : ({ ...l, sotto: 'Appunti sul libro · ' + l.sotto.split(' · ')[1] }))];
  }
  const voce = (titolo: string, sotto: string, via: () => void, ico?: string) => h('button.voce-lista', { type: 'button', onclick: via },
    ico ? icona(ico, 20) : null, h('span.voce-corpo', null, h('span.voce-titolo', null, titolo), h('span.voce-sotto', null, sotto)));
  function dati(): DatiCrea {
    const piani = Studio.pkPiani().filter(p => (p as PkPiano).origine === 'ai_neuro');
    const tutti = libriScelta(), libri = tutti.slice(0, tutti.length > 6 ? 5 : 6);   // U-052: l'unica sorgente (prima anche i PDF senza id)
    const appunti = Stato.tutti<Appunto>('appunto').filter(a => !a.deleted && a.testo.trim()).sort((a, b) => (b.updatedAt || 0) - (a.updatedAt || 0)).slice(0, 6);
    const mappe = Stato.tutti<MappaRec>('mappa').filter(m => !m.deleted && m.nodi.some(n => n.padre !== null && n.t.trim())).sort((a, b) => (b.updatedAt || 0) - (a.updatedAt || 0)).slice(0, 3);
    return { piani, libri: libri.map(l => ({ id: l.id, nome: nomiLibri(tutti)(l), materia: nomeMateria(l.materia), indice: !!(l.indice || []).length })), appunti, altri: tutti.length > libri.length,
      mappe: mappe.map(m => ({ id: m.id, titolo: m.titolo, voto: m.revisione ? m.revisione.voto : undefined })) };
  }
  function esegui(cosa: CosaCrea, f: FonteCrea): void {
    if (f.k === 'altro') { void caricaBibliotecaUI().then(() => Biblioteca.scegli('Scegli il libro')).then(l => { if (l) esegui(cosa, { k: 'libro', id: l.id, titolo: l.nome, sotto: '' }); }); return; }   // U-052
    const libro = f.id ? Stato.prendi<LibroRec>(f.id) : undefined, ap = f.id ? Stato.prendi<Appunto>(f.id) : undefined, mp = f.k === 'mappa' && f.id ? Stato.prendi<MappaRec>(f.id) : undefined;
    if (cosa === 'mappe' && f.k === 'concetti') { void caricaBibliotecaUI().then(() => Biblioteca.scegli('Concetti di quale libro?')).then(l => { if (l) { vai('appunti'); apriMappaConcetti(l.id); } }); return; }   // intervento 7
    if (cosa === 'mappe') { vai('appunti'); if (f.k === 'libro' && libro) apriMappaLibro(libro.id); else apriMappa(); return; }
    if (mp) { daMappa(cosa, mp); return; }
    if (cosa === 'quiz') {
      if (f.k === 'piano') conGiornata(f.id!);   // G-3 (16/12, scelta dell'utente): dal piano si passa per «Prepara la giornata»
      else if (f.k === 'libro' && libro) CreaQuiz.perLibro(libro);
      else if (f.k === 'importa') conImportaQuiz(() => ImportaQuiz.apri());
      else CreaQuiz.perArgomento('');
    } else if (cosa === 'carte') {
      if (f.k === 'appunto' && ap) void aiDomande(ap, righe => { const a = Stato.prendi<Appunto>(ap.id) || ap; a.testo = a.testo.replace(/\s*$/, '') + '\n\n## Domande\n' + righe.join('\n') + '\n'; const r = Appunti.salva(a); avviso('🃏 ' + (r[0] || righe.length) + ' flashcard create da «' + (a.titolo || 'appunto') + '».'); disegna(); });
      else if (f.k === 'mazzo') void chiedi('Nome del mazzo', [{ testo: 'Crea', valore: '' }], 'Es. «2.2.4 Calore latente» per collegarlo allo step.', '').then(n => { if (n) { const m = Carte.nuovoMazzo(n); disegna(); editorCarta(m.id); } });
      else void importaCarte();
    } else apriAppunto(undefined, libro ? { titolo: 'Appunti · ' + (libro.nome || 'libro') } : {});
  }
  /** Blocco 3: la mappa come fonte. Quiz: il testo della mappa (con le pagine del libro) è l'unica fonte del motore quiz, che usa solo le FONTI
   *  e copia le citazioni dal testo; flashcard: una carta per concetto dalla struttura della mappa, 0 token. */
  function daMappa(cosa: CosaCrea, m: MappaRec): void {
    const l = m.fonte ? Stato.prendi<LibroRec>(m.fonte.libro) : undefined;
    if (cosa === 'quiz') void conMappe().then(() => {
      if (m.nodi.filter(n => n.t.trim()).length < 3) { avviso('La mappa è troppo corta per un quiz: scrivi almeno due concetti oltre al centro.'); return; }
      CreaQuiz.daTesto({ argomento: m.titolo, testoIncollato: MappaModello.testo(m), materia: l ? l.materia : '', carte: !!rami() && typeof CreaRami !== 'undefined' && CreaRami.cosa().carte });
    }, () => avviso('Mappa non disponibile: controlla la connessione.'));
    else void conMappaConcetti().then(() => {
      const n = MappaConcetti.ricorda(m, m.nodi.map(x => x.id));
      avviso(n ? plurale(n, 'flashcard', 'flashcard') + ' dalla mappa «' + m.titolo + '»: le trovi in Flashcard › Mappe.' : 'La mappa è vuota: scrivi prima qualche concetto.');
    }, () => avviso('Mappa non disponibile: controlla la connessione.'));
  }
  /** Il foglio: passo 1 (cosa) e passo 2 (fonte) nello stesso foglio; «Indietro» torna al passo 1. */
  function apri(cosa?: CosaCrea): void {
    // N75.1: col layout nuovo «quiz» è il foglio nuovo; il «+» resta com'è (B, 31/12: nessuna strada può costare più di un tocco in più)
    const nuovo = () => void caricaChunk('crea-rami.js', () => typeof CreaRami !== 'undefined').then(() => CreaRami.apri(), (e: Error) => avviso(e.message));
    if (rami() && cosa === 'quiz') { nuovo(); return; }
    const corpo = h('div.modulo.crea'); let fg: { chiudi: () => void };
    const passo1 = () => { svuota(corpo); corpo.append(h('div.tenue.piccolo', null, 'Cosa vuoi creare?'), h('div.gruppo', null, COSE.map(([k, t, s]) => voce(t, s, () => passo2(k), k === 'quiz' ? 'ai' : k === 'carte' ? 'carte' : k === 'mappe' ? 'mappa' : 'appunti')))); };
    const passo2 = (k: CosaCrea) => {
      if (rami() && k === 'quiz') { fg.chiudi(); nuovo(); return; }
      svuota(corpo);
      const nome = COSE.find(c => c[0] === k)![1], lista = fonti(k, dati());
      corpo.append(h('button.btn-testo.crea-indietro', { type: 'button', onclick: passo1 }, '‹ ' + nome + ' · cambia'),
        h('div.tenue.piccolo', null, 'Da dove parto?'),
        h('div.gruppo', null, lista.map(f => voce(f.titolo, f.sotto, () => { fg.chiudi(); esegui(k, f); }))));
    };
    fg = foglio({ titolo: 'Crea', corpo });
    if (cosa) passo2(cosa); else passo1();
  }
  /** Strumenti tecnici dei quiz, fuori dal percorso di tutti i giorni. 18/12 (Fase 1, 145.5–6): resta solo il Centro di creazione,
   *  aperto direttamente; il vecchio foglio della coda era un doppione di «Prepara la giornata» e del piano. */
  function avanzati(): void { conStrumentiQuiz(() => CentroUI.apri()); }
  /** «I miei quiz» (era CreaQuiz.elenco, spostato qui il 06/12 per il peso di app.js). */
  /** 06/12 (⭐ tasti multifunzione): le stesse azioni dal tocco prolungato e dal ⋯ visibile della riga; anche in Materiali (22/12). */
  const menuQuiz = (r: QCreato, fatto: () => void): (VoceLungo | null)[] => [
    r.domande.length ? { t: 'Esporta quiz', ic: 'carica', f: () => QuizApp.esporta(r.domande, 'tutti', r.titolo, Dominio.archetipoMateria(r.materia)) } : null,
    { t: 'Rinomina', ic: 'matita', f: () => r.ripresa ? avviso('Rinominalo quando la generazione è finita.') : void chiedi('Rinomina il quiz', [{ testo: 'Salva', valore: '' }], '', r.titolo).then(t => {
      const x = Stato.prendi<QCreato>(r.id);   // il record fresco: mai sovrascrivere domande arrivate nel frattempo
      if (x && t?.trim()) { void Stato.salva({ ...x, titolo: t.trim() }); fatto(); } }) },
    { t: 'Elimina…', ic: 'cestino', pericolo: true, f: () => void chiedi('Eliminare «' + r.titolo + '»?', [{ testo: 'Elimina', valore: '1', pericolo: true }]).then(s => { if (s) { Stato.elimina(r.id); void ArchivioQuiz.migra(); fatto(); } }) }];   // D5 (a): via anche le sue domande
  function quizCreati(): void {
    const v = visore('✨ Quiz creati in app', () => { /* */ });
    const lista = CreaQuiz.tutti();
    const menu = (r: QCreato) => menuQuiz(r, () => { v.chiudi(); quizCreati(); });
    v.corpo.append(h('div.pagina', null,

      h('div.bottoni', null, h('button.btn', { onclick: () => { v.chiudi(); apri('quiz'); } }, '＋ Crea un quiz')),   // U-074: lo stesso «Crea» di sempre, non il vecchio modulo
      lista.length ? h('div.chips', null, h('span.piccolo', null, 'Esporta:'), ...([['errori', 'Errori'], ['illusione', 'Illusioni'], ['bloom3', 'Bloom ≥ 3']] as const).map(([fx, n]) => h('button.chip', { onclick: () => QuizApp.esporta(lista.flatMap(r => r.domande), fx, 'Quiz creati in app', Dominio.archetipoMateria(lista[0] ? lista[0].materia : '')) }, n))) : null,
      lista.length ? h('div.lista', null, ...lista.map(r => { const st = QuizApp.stat(r.id); const ultima = st.length ? { ok: st.filter(x => x.esito).length, n: st.length } : null;   // U-151: StatQ è per domanda (prima si mostrava il conto di una sola domanda: «1/1»)
        return h('div.qc-riga', null, lungo(h('button.voce-lista', { onclick: () => { v.chiudi(); CreaQuiz.apri(r); } }, h('span.voce-corpo', null, h('span.voce-titolo', null, '✨ ' + r.titolo),
          h('span.voce-sotto', null, r.materia + (r.ripresa ? ' · Generazione da riprendere' : '') + ' · ' + r.domande.length + (r.domande.length === 1 ? ' domanda' : ' domande') + (r.daRivedere?.length ? ' · ' + r.daRivedere.length + ' in coda' : '')
            // U-151: «ultime risposte: 3 giuste su 5» (l'ultimo esito di ogni domanda risposta) invece di «ultima: 1/1»; niente «fonti:» vuoto né data non valida
            + (r.creato && !isNaN(Date.parse(r.creato)) ? ' · ' + new Date(r.creato).toLocaleDateString('it-IT') : '')
            + (ultima ? ' · ultime risposte: ' + ultima.ok + (ultima.ok === 1 ? ' giusta' : ' giuste') + ' su ' + ultima.n : '')
            + ((r.fonti || []).length ? ' · fonti: ' + r.fonti.map(f => f.nome + (f.pagine ? ' p. ' + f.pagine.split(',').slice(0, 4).join(',') + (f.pagine.split(',').length > 4 ? '…' : '') : '')).join('; ') : '')))), () => menu(r), r.titolo),
          tendina('⋯', () => menu(r).map(x => x && { testo: x.t, azione: x.f, pericolo: x.pericolo }), 'Azioni: ' + r.titolo)); })) : vuoto('Nessun quiz creato in app per ora.')));
  }
  return { COSE, fonti, dati, esegui, apri, avanzati, quizCreati, menuQuiz };
})();
