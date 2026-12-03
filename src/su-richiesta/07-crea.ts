// 07-crea.ts — 03/12 (fase C): un solo percorso «＋ Crea» per quiz, flashcard e appunti (chunk crea.js, al primo tocco).
// Passo 1: cosa creare. Passo 2: da quale fonte (piano AI, libro della Biblioteca, appunto, argomento). Poi parte il flusso
// che già esiste e lavora da solo. Gli strumenti tecnici (Centro di creazione, coda, prompt per Gemini, diagnostica, quote)
// non sono qui: restano in Studio → «⋯» → «Strumenti avanzati».

type CosaCrea = 'quiz' | 'carte' | 'appunti';
interface FonteCrea { k: 'piano' | 'libro' | 'appunto' | 'argomento' | 'importa' | 'mazzo' | 'vuoto'; id?: string; titolo: string; sotto: string; }
interface DatiCrea { piani: { id: string; titolo: string }[]; libri: { id: string; nome: string; materia: string }[]; appunti: { id: string; titolo: string }[]; }

const Crea = (() => {
  const COSE: [CosaCrea, string, string][] = [
    ['quiz', 'Quiz', 'Scelta multipla e completamenti'],
    ['carte', 'Flashcard', 'Domanda e risposta, con i ripassi'],
    ['appunti', 'Appunti', 'Una pagina, anche scritta a penna'],
  ];
  /** Le fonti proposte per ciascun tipo, in ordine (modulo puro rispetto al DOM: testato nella suite). */
  function fonti(cosa: CosaCrea, d: DatiCrea): FonteCrea[] {
    const piani = d.piani.map(p => ({ k: 'piano' as const, id: p.id, titolo: p.titolo, sotto: 'Tutte le unità, con pagine e livelli' }));
    const libri = d.libri.map(l => ({ k: 'libro' as const, id: l.id, titolo: l.nome, sotto: 'Libro della Biblioteca · ' + l.materia }));
    const appunti = d.appunti.map(a => ({ k: 'appunto' as const, id: a.id, titolo: a.titolo || 'Appunto senza titolo', sotto: 'Dal testo del tuo appunto' }));
    if (cosa === 'quiz') return [...piani, ...libri, { k: 'argomento', titolo: 'Un argomento', sotto: 'Le fonti le cerco io nel tuo Drive' }, { k: 'importa', titolo: 'Quiz già pronti su Drive', sotto: 'File «… quiz» fatti fuori dall’app' }];
    if (cosa === 'carte') return [...appunti, { k: 'mazzo', titolo: 'Le scrivo io', sotto: 'Un mazzo nuovo, carta per carta' }, { k: 'importa', titolo: 'Da file', sotto: 'Anki, Quizlet, Markdown o JSON' }];
    return [{ k: 'vuoto', titolo: 'Pagina nuova', sotto: 'Vuota o da un modello' }, ...libri.map(l => ({ ...l, sotto: 'Appunti sul libro · ' + l.sotto.split(' · ')[1] }))];
  }
  const voce = (titolo: string, sotto: string, via: () => void, ico?: string) => h('button.voce-lista', { type: 'button', onclick: via },
    ico ? icona(ico, 20) : null, h('span.voce-corpo', null, h('span.voce-titolo', null, titolo), h('span.voce-sotto', null, sotto)));
  function dati(): DatiCrea {
    const piani = Studio.pkPiani().filter(p => (p as PkPiano).origine === 'ai_neuro');
    const libri = Stato.tutti<LibroRec>('libro').filter(l => !l.deleted && (l.pdf || []).length).sort((a, b) => (b.updatedAt || 0) - (a.updatedAt || 0)).slice(0, 6);
    const appunti = Stato.tutti<Appunto>('appunto').filter(a => !a.deleted && a.testo.trim()).sort((a, b) => (b.updatedAt || 0) - (a.updatedAt || 0)).slice(0, 6);
    return { piani, libri: libri.map(l => ({ id: l.id, nome: l.nome, materia: nomeMateria(l.materia) })), appunti };
  }
  function esegui(cosa: CosaCrea, f: FonteCrea): void {
    const libro = f.id ? Stato.prendi<LibroRec>(f.id) : undefined, ap = f.id ? Stato.prendi<Appunto>(f.id) : undefined;
    if (cosa === 'quiz') {
      if (f.k === 'piano') conStrumentiQuiz(() => CodaQuizUI.apri({ pianoId: f.id }));
      else if (f.k === 'libro' && libro) void CreaQuiz.nuovo({ argomento: libro.nome, materia: nomeMateria(libro.materia), extra: libro.nome });
      else if (f.k === 'importa') ImportaDrive.apri();
      else void CreaQuiz.nuovo();
    } else if (cosa === 'carte') {
      if (f.k === 'appunto' && ap) void aiDomande(ap, righe => { const a = Stato.prendi<Appunto>(ap.id) || ap; a.testo = a.testo.replace(/\s*$/, '') + '\n\n## Domande\n' + righe.join('\n') + '\n'; const r = Appunti.salva(a); avviso('🃏 ' + (r[0] || righe.length) + ' flashcard create da «' + (a.titolo || 'appunto') + '».'); disegna(); });
      else if (f.k === 'mazzo') void chiedi('Nome del mazzo', [{ testo: 'Crea', valore: '' }], 'Es. «2.2.4 Calore latente» per collegarlo allo step.', '').then(n => { if (n) { const m = Carte.nuovoMazzo(n); disegna(); editorCarta(m.id); } });
      else void importaCarte();
    } else apriAppunto(undefined, libro ? { titolo: 'Appunti · ' + libro.nome } : {});
  }
  /** Il foglio: passo 1 (cosa) e passo 2 (fonte) nello stesso foglio; «Indietro» torna al passo 1. */
  function apri(cosa?: CosaCrea): void {
    const corpo = h('div.modulo.crea'); let fg: { chiudi: () => void };
    const passo1 = () => { svuota(corpo); corpo.append(h('div.tenue.piccolo', null, 'Cosa vuoi creare?'), h('div.gruppo', null, COSE.map(([k, t, s]) => voce(t, s, () => passo2(k), k === 'quiz' ? 'ai' : k === 'carte' ? 'carte' : 'appunti')))); };
    const passo2 = (k: CosaCrea) => {
      svuota(corpo);
      const nome = COSE.find(c => c[0] === k)![1], lista = fonti(k, dati());
      corpo.append(h('button.btn-testo.crea-indietro', { type: 'button', onclick: passo1 }, '‹ ' + nome + ' · cambia'),
        h('div.tenue.piccolo', null, 'Da dove parto?'),
        h('div.gruppo', null, lista.map(f => voce(f.titolo, f.sotto, () => { fg.chiudi(); esegui(k, f); }))));
    };
    fg = foglio({ titolo: 'Crea', corpo });
    if (cosa) passo2(cosa); else passo1();
  }
  /** Strumenti tecnici dei quiz, fuori dal percorso di tutti i giorni. */
  function avanzati(): void {
    const via = (f: () => void) => () => { fg.chiudi(); conStrumentiQuiz(f); };
    const fg = foglio({ titolo: 'Strumenti avanzati', corpo: h('div.modulo', null, h('div.tenue.piccolo', null, 'Per chi vuole controllare ogni passo. Per creare e basta usa «Crea».'), h('div.gruppo', null,
      ([['🏗️ Centro di creazione', 'I quiz di uno step con l’AI, passo per passo', () => CentroUI.apri()], ['⚙️ Genera quiz in app', 'Coda di generazione, quote e provider AI', () => CodaQuizUI.apri()],
        ['🧠 Prompt quiz per Gemini', 'Prompt da usare fuori dall’app', () => StrumentiQuiz.prompt()], ['🩺 Diagnostica quiz', 'Controlla e ripara un JSON di quiz', () => StrumentiQuiz.diagnostica()]] as [string, string, () => void][])
        .map(([t, s, f]) => h('button.voce-lista', { type: 'button', onclick: via(f) }, h('span.voce-corpo', null, h('span.voce-titolo', null, t), h('span.voce-sotto', null, s)))))) });
  }
  return { COSE, fonti, apri, avanzati };
})();
