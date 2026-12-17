// =====================================================================
// 07-creaquiz.ts — v0.42 QUIZ «CREATI IN APP» (quando Claude non c'è)
// Replica il metodo delle schede fatte da Claude (file DIRETTIVE, punti 3-7), in 6 fasi controllabili:
//   1) RICHIESTA guidata: argomento + materia + cosa vuoi (teoria/problemi/trabocchetti/misto) + parole
//      chiave facoltative (sinonimi, capitolo, autore del libro, nome del docente, «slide», «UD3»…).
//   2) FONTI: Trova.fonti cerca in TUTTO il Drive (testo dei PDF, Documenti, Presentazioni) e propone le
//      migliori con il perché; l'utente può togliere/aggiungere. Dai PDF si leggono solo le pagine
//      pertinenti (parole chiave per pagina), con il numero di pagina.
//   3) GENERAZIONE (modello «genera»): 12 multiple A–E + 6 completamenti, tipi Sbarramento/Applicativo/
//      Trabocchetto/Problema/Completamento, correzione passo-passo (Cosa chiede → Il concetto → Passaggi →
//      In sintesi), «perché è sbagliata» per ogni distrattore, citazioni VERBATIM con file e pagina.
//   4) CONTROLLI AUTOMATICI (codice, non AI): formato, 5 opzioni distinte, corretta MAI la più lunga,
//      completamenti digitabili da tastiera, citazioni davvero presenti nella fonte (parola per parola),
//      niente doppioni (anche con la banca esistente).
//   5) REVISIONE INDIPENDENTE (modello DIVERSO): risolve ogni domanda «alla cieca» con le opzioni mescolate,
//      segnala errori di contenuto, ambiguità, numeri/unità e italiano (ortografia, grammatica) e propone
//      correzioni. Le domande non superate si rigenerano (max 2 giri), poi si scartano.
//   6) SALVATAGGIO come scheda «✨ creata in app» (record 'qcreato'): si apre col motore quiz dell'app,
//      con statistiche, «Rifai gli errori», spiegazione AI. Le schede di Claude restano distinte.
// =====================================================================

/** 07/12 (misura della riparazione): una chiamata AI = fase, caratteri del prompt, caratteri della risposta (`uscita`), token veri del
 *  fornitore se dichiarati (`tokIn`/`tokOut`) e durata (`ms`). Una voce `fase: 'esito'` per giro: candidate, revisionate (passate ai controlli locali), pronte e bocciate per classe di motivo. */
interface MisuraQuiz { fase: string; caratteri: number; uscita?: number; tokIn?: number; tokOut?: number; ms?: number; candidate?: number; revisionate?: number; pronte?: number; riparate?: number; motivi?: Record<string, number>; altri?: string[]; }
interface DestinazioneQuiz { quiz: QCreato; applicazione?: string; sostituisci?: string; lotto?: boolean; rigenera?: string[] }
interface SchedaQuiz { micro: string; priorita: string; copertura: string; multiple: number; completamenti: number; }
interface RichiestaQuiz { pianoSchede?: SchedaQuiz[]; scheda?: number; argomento: string; materia: string; cosa: string; extra: string; testoIncollato?: string; fonti: Trovato[]; nMcq: number; nFill: number; vuotiF?: number; categoria?: CategoriaQ; pianoId?: string; voceId?: string; minuti?: number; }
interface QCreato extends Rec { firmaQD?: string; cursoreFonte?: number; uid?: string; codaId?: string; misure?: MisuraQuiz[]; pianoSchede?: SchedaQuiz[]; type: 'qcreato'; ripresa?: RichiestaQuiz; pianoId?: string; voceId?: string; minuti?: number; titolo: string; materia: string; argomento: string; cosa: string; fonti: { nome: string; id: string; pagine: string; mimeType?: string }[]; testoIncollato?: string; applicazioni?: string[]; domande: DomB[]; daRivedere?: { domanda: DomB; motivo: string; tentativi?: number }[]; creato: string; modelli: string[]; scartate: number; }

/** E (allineamento 06/12): domande per richiesta all'AI, una sola costante per Crea quiz (cervello) e coda dei piani.
 *  06/12: 6 è il valore che costa meno. quiz_venti (20 domande, 25% difettose): 6+6 richieste con 6, 7+7 con 5, 8+8 con 4.
 *  La taratura [I] del 05/12 (0,47 con 5, 0,39 con 6) non è monotona mentre il suo modello di difetto (0,08 + 0,03·(n−1)) lo è: rumore
 *  di 14 semi. 8 costerebbe ancora meno ma risposte più lunghe rischiano il troncamento: da provare con una chiave vera (registro per lotto). */
const LOTTO_DOMANDE = 6;
/** Caratteri di fonte per lotto (tetto). Coda dei piani (`maxCaratteriFonte` 2.000–24.000, predefinito questo) e, dal 07/12, Crea quiz (finestra per lotto). */
const FONTE_LOTTO = 12000;
/** 07/12: testo incollato massimo in Crea quiz, con qualsiasi chiave: i lotti lo leggono a finestre (prima 120.000 solo con Gemini, 22.000 senza). */
const TESTO_MAX = 120000;
const CreaQuiz = (() => {
  const limiteTesto = (n: number) => Math.floor((IA.gemini ? TESTO_MAX : 22000) / Math.max(1, n));
  const LV = ['Sbarramento', 'Applicativo', 'Trabocchetto', 'Problema', 'Completamento'];
  const n2 = (s: string) => String(s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[«»"“”‘’']/g, '').replace(/\s+/g, ' ').trim();
  const parole = (s: string) => new Set(n2(s).replace(/[^a-z0-9 ]/g, ' ').split(' ').filter(w => w.length > 3));
  const tutti = () => ArchivioQuiz.quizTutti().sort((a, b) => b.creato < a.creato ? -1 : 1);

  // ---------- 2) lettura delle fonti ----------
  type Fonte = { nome: string; id: string; testo: string; pagine: string };
  async function leggi(f: Trovato, chiavi: string[], budget: number, passo: (t: string) => void, argomento = ''): Promise<Fonte | null> {
    // v0.43 memoria: pagine che in passato hanno dato citazioni buone per argomenti simili
    const utili = new Set<number>(); for (const x of MemoriaIA.migliori('ricerca', 'pagine', 5, argomento)) if (x.k.startsWith(f.id + '|')) for (const p of String(x.v || '').split(',')) if (+p) utili.add(+p);
    if (utili.size >= 2) budget = Math.round(budget * .65);   // so già dove guardare: mando meno testo all'AI
    try {
      if (f.mimeType === 'application/pdf') {
        passo('Leggo «' + f.name + '»…');
        const grezze: { i: number; t: string }[] = [], pulisci = (t: string) => t.replace(/[ \t]+/g, ' ').trim();
        try {
          await TestoPdf.con(await Drive.scaricaBlob(f.id), async doc => {   // blocco 1: prima il documento non veniva mai chiuso
            for (let i = 1; i <= Math.min(doc.numPages, 700); i++) {
              if (i % 25 === 0) passo('Leggo «' + f.name + '» · pagina ' + i + '/' + doc.numPages);
              grezze.push({ i, t: pulisci(await TestoPdf.pagina(doc, i, 'eol')) });
            }
          });
        } catch (e) {   // 17/12: in Claude un PDF oltre 10 MB non arriva: il testo salvato, nello stesso formato 'eol'
          grezze.length = 0; passo('Leggo «' + f.name + '» dal testo salvato…');
          (await testoAlPosto(f.id, f.name, e)).slice(0, 700).forEach((t, k) => grezze.push({ i: k + 1, t: pulisci(t) }));
        }
        // v0.44 locale: via intestazioni/piè di pagina ripetuti e righe spezzate (meno token), radici e sinonimi per trovare le pagine
        const pulite = Locale.pulisciPagine(grezze.map(x => x.t)), rad = Locale.espandi(chiavi).map(Locale.radice);
        const pag: { i: number; t: string; s: number }[] = [];
        grezze.forEach((g0, k) => { const t = pulite[k]; if (t.length < 40) return; const parole = n2(t).split(/[^a-z0-9]+/); let s = 0;
          for (const r of rad) { const c = parole.filter(w => w.startsWith(r)).length; s += c ? 3 + Math.min(c, 8) : 0; }
          pag.push({ i: g0.i, t, s: s + (utili.has(g0.i) ? 25 : 0) }); });
        const scelte = pag.filter(x => x.s > 0).sort((a, b) => b.s - a.s);
        const tieni: typeof pag = []; let tot = 0;
        for (const p of scelte) { if (tot + p.t.length > budget) break; tieni.push(p); tot += p.t.length; }
        if (!tieni.length) return null;
        tieni.sort((a, b) => a.i - b.i);
        return { nome: f.name.replace(/\.pdf$/i, ''), id: f.id, pagine: tieni.map(x => x.i).join(','), testo: tieni.map(x => '[[' + f.name.replace(/\.pdf$/i, '') + ', p. ' + x.i + ']]\n' + x.t).join('\n\n') };
      }
      const ex = f.mimeType.startsWith('application/vnd.google-apps.') ? await (await Drive.api('files/' + f.id + '/export', { query: { mimeType: 'text/plain' } })).text() : await Drive.scaricaTesto(f.id);
      // documenti lunghi: tengo i paragrafi con le parole chiave
      const par = ex.split(/\n\s*\n/).map((t: string, i: number) => ({ t: t.trim(), i, s: chiavi.reduce((a, w) => a + (n2(t).includes(w) ? 1 : 0), 0) })).filter((x: any) => x.t);
      const best = par.filter((x: any) => x.s).sort((a: any, b: any) => b.s - a.s); const tieni: any[] = []; let tot = 0;
      for (const p of best) { if (tot + p.t.length > budget) break; tieni.push(p); tot += p.t.length; }
      if (!tieni.length) return null;
      tieni.sort((a, b) => a.i - b.i);
      return { nome: f.name, id: f.id, pagine: '', testo: '[[' + f.name + ']]\n' + tieni.map(x => x.t).join('\n\n') };
    } catch (e) { passo('⚠️ «' + f.name + '» non letto. ' + Drive.leggibile(e)); return null; }
  }

  // ---------- 3) generazione ----------
  // ---------- 4) controlli automatici: in FiltroQuiz (su-richiesta/07-filtroquiz.ts, chunk quiz-cervello.js; 09/12) ----------

  /** Le fonti del quiz come le vuole crea(); Drive solo se il tipo del file non è stato salvato. */
  const fontiDi = (r: QCreato): Promise<Trovato[]> => Promise.all(r.fonti.filter(f => f.id !== 'testo-incollato').map(async f => {
    const mimeType = f.mimeType || (await Drive.api('files/' + encodeURIComponent(f.id), { query: { fields: 'mimeType' } })).mimeType;
    return { id: f.id, name: f.nome, mimeType, modifiedTime: '', punti: 0, perche: [] };
  }));
  const MAX_TENTATIVI = 3;
  // 04/12 motore unico: scrittura, revisore cieco, crea, rigenera e coda stanno nel chunk quiz-cervello.js (al primo uso)
  const cervello = () => ArchivioQuiz.pronto().then(() => caricaChunk('quiz-cervello.js', () => typeof CervelloQuiz !== 'undefined'));   // D5 (a): prima la scrittura per record
  async function crea(o: RichiestaQuiz, passo: (t: string) => void, destinazione?: DestinazioneQuiz): Promise<QCreato> { await cervello(); return CervelloQuiz.crea(o, passo, destinazione); }
  async function rigeneraTutte(r: QCreato, passo: (t: string) => void): Promise<QCreato> { await cervello(); return CervelloQuiz.rigeneraTutte(r, passo); }
  async function lotto(r: QCreato, passo: (t: string) => void): Promise<QCreato> { await cervello(); return CervelloQuiz.lotto(r, passo); }
  async function generaInCoda(o: RichiestaQuiz, r: QCreato, stato: HTMLElement): Promise<QCreato> { await cervello(); return CervelloQuiz.generaInCoda(o, r, stato); }

  // ---------- interfaccia ----------
  /** U-078: `ritorno` = dove porta «Chiudi» del quiz (dal piano: al piano). Senza, all'elenco «Quiz creati in app» come prima. */
  function apri(r: QCreato, ritorno?: () => void): void {
    r = ArchivioQuiz.quiz(r.id) || r;   // D5 (a): le domande dai loro record, da qualsiasi ingresso (Cerca, Biblioteca, piano)
    void ArchivioQuiz.pronto();         // la scrittura per record (chunk archivio-quiz.js) arriva prima di approva/modifica
    if (r.ripresa) {
      const v = visore(r.titolo);
      v.corpo.append(h('p', null, r.domande.length + ' pronte · ' + (r.daRivedere?.length || 0) + ' in coda'),
        h('button.btn', { onclick: () => { v.chiudi(); avvia(r.ripresa!, r); } }, 'Riprendi generazione'));
      return;
    }
    if (r.minuti || r.applicazioni?.length || r.daRivedere?.length) {
      const v = visore(r.titolo);
      let occupato = false;
      const stato = h('p.tenue', { role: 'status' });
      const generaDomanda = async (nome?: string, originale?: { domanda: DomB; motivo: string }) => {
        if (occupato) return;
        occupato = true;
        stato.textContent = 'Leggo le fonti…';
        try {
          const fonti = await fontiDi(r);
          const completamento = originale?.domanda.t === 'fill';
          const extra = originale ? [nome, 'Riscrivi questa domanda: ' + originale.domanda.q, 'Problema da correggere: ' + originale.motivo].filter(Boolean).join('\n') : nome || '';
          const aggiornato = await crea({ ...r, scheda: originale?.domanda.schedaQuiz ?? (nome && r.pianoSchede ? r.pianoSchede.findIndex(s => s.copertura === nome) : undefined), fonti, extra, nMcq: completamento ? 0 : 1, nFill: completamento ? 1 : 0 },
            t => { stato.textContent = t; }, { quiz: r, applicazione: nome, sostituisci: originale?.domanda.id });
          if (v.corpo.isConnected) { v.chiudi(); apri(aggiornato); }
        } catch (errore) {
          stato.textContent = maiuscola(IA.leggibile(errore));
        } finally { occupato = false; }
      };
      // 04/12: una riga di stato e un solo pulsante per tutta la coda; dopo 3 tentativi la domanda esce: «Scrivila tu» o «Elimina»
      const codaRivedere = (): (HTMLElement | null)[] => {
        const tutte = r.daRivedere || [];
        if (!tutte.length) return [];
        const coda = tutte.filter(x => (x.tentativi || 0) < MAX_TENTATIVI), mano = tutte.filter(x => (x.tentativi || 0) >= MAX_TENTATIVI);
        const salva = (via: string, nuova?: DomB) => {
          const attuale = ArchivioQuiz.quiz(r.id);
          if (!attuale || attuale.updatedAt !== r.updatedAt) { avviso('Riapri il quiz aggiornato.'); return; }
          const aggiornato = { ...attuale, domande: nuova ? attuale.domande.concat(nuova) : attuale.domande, daRivedere: (attuale.daRivedere || []).filter(x => x.domanda.id !== via) };
          void ArchivioQuiz.salvaQuiz(aggiornato); v.chiudi(); apri(aggiornato);
        };
        const rigenera = async (b: HTMLButtonElement) => {
          if (occupato) return;
          occupato = true; b.disabled = true;
          try { const nuovo = await rigeneraTutte(r, t => { stato.textContent = t; }); if (v.corpo.isConnected) { v.chiudi(); apri(nuovo, ritorno); } }
          catch (e) { stato.textContent = maiuscola(IA.leggibile(e)); }
          finally { occupato = false; b.disabled = false; }
        };
        return [
          h('p.cq-coda', null, r.domande.length + '/' + (r.domande.length + tutte.length) + ' pronte' + (coda.length ? ' · ' + coda.length + ' in coda' : '') + (mano.length ? ' · ' + mano.length + ' da rigenerare o scrivere a mano' : '')),
          // 06/12 (scelta dell'utente): «Rigenera» resta finché il quiz non è completo; dopo 3 tentativi si aggiungono «Scrivila tu / Elimina»
          tutte.length ? h('button.btn', { onclick: (e: Event) => void rigenera(e.currentTarget as HTMLButtonElement) }, 'Rigenera tutte (' + tutte.length + ')') : null,
          coda.length ? h('details', null, h('summary.piccolo', null, 'Perché sono in coda'), ...coda.map(x => h('p.piccolo', null, x.domanda.q + ' — ' + x.motivo + (x.tentativi ? ' · tentativo ' + x.tentativi + '/' + MAX_TENTATIVI : '')))) : null,
          ...mano.map(x => h('div.gruppo', null, h('p', null, x.domanda.q), h('p.piccolo.tenue', null, 'Dopo ' + MAX_TENTATIVI + ' tentativi: ' + x.motivo),
            h('div.bottoni', null,
              h('button.chip', { onclick: () => Editor.apri(x.domanda, r.id, nuova => { if (nuova) salva(x.domanda.id, nuova); }, true) }, 'Scrivila tu'),
              h('button.chip', { onclick: () => salva(x.domanda.id) }, 'Elimina')))),
        ];
      };
      const modalita = selettore([['neuro', 'Allenamento'], ['esame', 'Simulazione esame']], 'neuro');
      const sessioni: [string,string][] = [['0', 'Quiz intero']];
      const perSessione = Math.max(1, Math.floor((r.minuti || 10) / 2));
      if (r.domande.length > perSessione) for (let i = 0; i < r.domande.length; i += perSessione)
        sessioni.push([String(i + 1), 'Domande ' + (i + 1) + '–' + Math.min(r.domande.length, i + perSessione)]);
      const sessione = selettore(sessioni, '0');
      // fusione F4: con domande di entrambe le categorie si sceglie quali fare (senza categoria = prioritarie)
      const kc = CategoriaQuiz.conta(r.domande), filtroCat = selettore([['', 'Tutte (' + r.domande.length + ')'], ['P', 'Solo prioritarie (' + (kc.P + kc.senza) + ')'], ['R', 'Solo raffinamento (' + kc.R + ')']], '');
      const modifica = (d: DomB) => Editor.apri(d, r.id, nuova => {
        if (!nuova) return;
        if (Stato.prendi(r.id)?.updatedAt !== r.updatedAt) { avviso('Riapri il quiz aggiornato.'); return; }
        const aggiornato = { ...r, domande: r.domande.filter(x => x.id !== d.id),
          daRivedere: [...(r.daRivedere || []), { domanda: nuova, motivo: 'Contenuto modificato manualmente.' }] };
        void ArchivioQuiz.salvaQuiz(aggiornato); v.chiudi(); apri(aggiornato);
      }, true);
      v.corpo.append(h('div.pagina', null, stato,
        r.misure?.length ? h('details', null, h('summary', null, 'Richieste AI · ' + r.misure.reduce((n, m) => n + m.caratteri, 0) + ' caratteri totali · circa ' + r.misure.reduce((n, m) => n + Math.ceil(m.caratteri / 4), 0) + ' token'), ...r.misure.map((m, i) => h('p', null, (i + 1) + '. ' + m.fase + ' · ' + m.caratteri + ' caratteri · circa ' + Math.ceil(m.caratteri / 4) + ' token'))) : null,
        r.pianoSchede?.length ? h('section', null, h('h3', null, 'Piano confermato'), ...r.pianoSchede.map((s, i) => h('p', null, s.micro + ' · ' + s.priorita + ' · ' + s.copertura + ' · ' + r.domande.filter(d => d.schedaQuiz === i).length + '/' + (s.multiple + s.completamenti) + ' pronte'))) : null,
        r.applicazioni?.length ? h('section', null, h('h3', null, 'Mappa delle applicazioni'),
          ...r.applicazioni.map(nome => {
            const pronte = r.domande.filter(d => d.applicazione === nome);
            const sospese = (r.daRivedere || []).filter(x => x.domanda.applicazione === nome);
            return h('details', null, h('summary', null, nome + ' · ' + (pronte.length ? 'Coperta' : 'Scoperta')),
              h('p', null, pronte.length + ' pronte · ' + sospese.length + ' in coda'),
              pronte.length ? null : h('button.btn', { onclick: () => generaDomanda(nome) }, 'Aggiungi una domanda su questa applicazione'),
              ...pronte.map(d => h('p', null, d.q)), ...sospese.map(x => h('p', null, x.domanda.q + ' · ' + x.motivo)));
          })) : null,
        ...codaRivedere(),
        r.domande.length ? h('details', null, h('summary', null, 'Anteprima e banca delle domande'),
          ...r.domande.map(d => h('details', null, h('summary', null, CategoriaQuiz.chip(d, true), ' ', d.q), h('p', null, (d.o || d.a || []).join(' · ')),
            h('p', null, Array.isArray(d.e) ? d.e.join(' ') : d.e), h('p', null, d.r),
            h('button.chip', { onclick: () => modifica(d) }, 'Modifica domanda'),
            h('button.chip', { onclick: () => generaDomanda(d.applicazione, { domanda: d, motivo: 'Genera una variante dello stesso livello.' }) }, 'Rigenera domanda pronta'))),
          h('button.chip', { onclick: () => QuizApp.esporta(r.domande, 'tutti', r.titolo, Dominio.archetipoMateria(r.materia)) }, 'Esporta quiz')) : null,
        r.domande.length ? h('label', null, 'Modalità', modalita) : null,
        sessioni.length > 1 ? h('label', null, 'Sessione', sessione) : null,
        kc.R && kc.P + kc.senza ? h('label', null, 'Categoria', filtroCat) : null,
        r.domande.length ? h('button.btn', { onclick: () => { v.chiudi();
          const inizio = Number(sessione.value), scelte = filtroCat.value ? CategoriaQuiz.filtra(r.domande, filtroCat.value as 'P' | 'R') : r.domande;
          avviaTentativo(r, inizio ? scelte.slice(inizio - 1, inizio - 1 + perSessione) : scelte, modalita.value === 'esame' ? 'esame' : 'neuro', ritorno);
        } }, 'Inizia con ' + r.domande.length + ' domande pronte') : null));
      return;
    }
    avviaTentativo(r, r.domande, undefined, ritorno);
  }
  function avviaTentativo(r: QCreato, domande = r.domande, modo?: 'neuro' | 'esame', ritorno?: () => void): void {
    // U-028: le domande della coda salvate con v0.74.0 avevano gen:true (trattate come esercizi a numeri)
    domande = domande.map(d => d.gen && d.id.startsWith('q-drv-') ? (({ gen: _g, ...x }) => x as DomB)(d) : d);
    const pk = { tipo: 'step', id: 'qc', step: 0, titolo: '', aggiornato: '', risorse: { libri: {}, quiz: {} }, materie: [] } as unknown as PkStep;
    const s = { id: r.id, k: 1, n: 1, titolo: r.titolo, tipo: 'P', problemi: false, pagine: '', quizFile: '' } as SchedaS;
    QuizApp.apri(pk, r.materia, r.titolo, s, () => domande, { statiche: true, modo, occh: r.materia + ' · ✨ creato in app · ' + new Date(r.creato).toLocaleDateString('it-IT'), titolo: r.titolo, chiudi: ritorno || (() => elenco()) });
  }
  // 06/12: l'elenco «I miei quiz» sta nel chunk crea.js (si apre solo a richiesta)
  function elenco(): void { conCrea(() => Crea.quizCreati()); }
  function paginePdf(testo: HTMLTextAreaElement) {
    // 04/12 (intervento 2): niente più scarto pagina a mano né selettori di file doppi: i PDF arrivano dalla Biblioteca
    // (mappa delle pagine automatica) o dal dispositivo con lo stesso selettore degli Appunti (Biblioteca.perAppunti)
    const intervalli = h('input.campo', { value: '1', placeholder: '2-4, 8' }) as HTMLInputElement;
    const file = h('input', { type: 'file', multiple: true, accept: '.pdf,application/pdf', hidden: true, onchange: () => { const fs = Array.from(file.files || []); if (fs.length) void tanti(fs.map(f => ({ n: f.name, b: async () => f }))); file.value = ''; } }) as HTMLInputElement;   // regola utente 27/11: mai un solo file
    const stato = h('p.piccolo', { role: 'status' }), stima = h('p.piccolo');
    const aggiorna = () => { stima.textContent = testo.value.length + ' caratteri · circa ' + Math.ceil(testo.value.length / 4) + ' token di fonte'; };
    testo.addEventListener('input', aggiorna); aggiorna();
    let occupato = false;
    /** `alPosto` (17/12, PDF di Drive): se il PDF non arriva (in Claude oltre 10 MB) le pagine vengono dal testo salvato, senza OCR. */
    const estrai = async (nome: string, apri: () => Promise<Blob>, alPosto?: (e: unknown) => Promise<string[]>) => {
      if (occupato) return false;
      occupato = true;
      try {
        let doc: Awaited<ReturnType<typeof TestoPdf.apri>> | null = null, salvate: string[] = [];
        try { doc = await TestoPdf.apri(await apri()); } catch (e) { if (!alPosto) throw e; salvate = await alPosto(e); }
        const nPag = doc ? doc.numPages : salvate.length;
        try {
          const pagine = new Set<number>();
          for (const parte of /^\s*tutte\s*$/i.test(intervalli.value) ? ['1-' + nPag] : intervalli.value.split(',')) {
            const m = /^\s*(\d+)\s*(?:-\s*(\d+))?\s*$/.exec(parte);
            const a = Number(m?.[1]), b = Number(m?.[2] || a);
            if (!m || a < 1 || b < a || b > nPag) throw new Error('Scegli pagine PDF tra 1 e ' + nPag + '.');
            for (let i = a; i <= b; i++) pagine.add(i);
          }
          const brani: string[] = [], lacune: number[] = [];
          for (const i of pagine) {
            stato.textContent = 'Lettura pagina ' + i;
            let t = (doc ? await TestoPdf.pagina(doc, i, 'spazi') : TestoPdf.spaziDaEol(salvate[i - 1])).trim();
            if (doc && t.replace(/\s/g, '').length < 25) {
              const pagina = await doc.getPage(i);   // solo per l'OCR locale della pagina scansionata
              const Detector = (window as Window & { TextDetector?: new () => { detect(c: HTMLCanvasElement): Promise<{ rawValue: string }[]> } }).TextDetector;
              if (Detector) {
                const canvas = document.createElement('canvas');
                try {
                  const base = pagina.getViewport({ scale: 1 });
                  const viewport = pagina.getViewport({ scale: Math.min(2, 2200 / Math.max(base.width, base.height)) });
                  canvas.width = Math.ceil(viewport.width); canvas.height = Math.ceil(viewport.height);
                  await pagina.render({ canvasContext: canvas.getContext('2d'), viewport }).promise;
                  const riconosciuto = (await new Detector().detect(canvas)).map(r => r.rawValue).join('\n');
                  if (riconosciuto.trim().length > t.length) t = riconosciuto.trim();
                } catch { stato.textContent = 'OCR locale non disponibile.'; }
                finally { canvas.width = canvas.height = 0; }
              }
              if (t.replace(/\s/g, '').length < 25) lacune.push(i);
            }
            brani.push('[[' + nome + ', p. ' + i + ']]\n' + t);
          }
          testo.value = [testo.value, ...brani].filter(Boolean).join('\n\n'); aggiorna();
          stato.textContent = lacune.length ? 'Testo insufficiente. Trascrivi o correggi le pagine ' + lacune.join(', ') : 'Pagine estratte: ' + Array.from(pagine).join(', ');
          return true;
        } finally { await TestoPdf.chiudi(doc); }
      } catch (e) { stato.textContent = e instanceof Error ? e.message : 'PDF illeggibile.'; return false; }
      finally { occupato = false; }
    };
    const drive = (id: string, nome: string) => estrai(nome, () => Drive.scaricaBlob(id), e => testoAlPosto(id, nome, e));
    const tanti = async (fs: { n: string; b: () => Promise<Blob> }[]) => { let ok = 0; for (const f of fs) if (await estrai(f.n, f.b)) ok++; if (fs.length > 1) stato.textContent = 'PDF letti: ' + ok + ' di ' + fs.length + (ok < fs.length ? ' (gli altri: pagine fuori dal file o illeggibili)' : ''); };
    const daLibro = async () => {
      await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined');
      const r = await Biblioteca.perAppunti().catch(e => { stato.textContent = e instanceof Error ? e.message : String(e); return null; }); if (!r) return; if (r === 'dev') { file.click(); return; }
      // 17/12 allineamento 4: in Claude, oltre 10 MB, il libro arriva come testo salvato (r.pagine): le stesse pagine da lì
      const p = r.pagine;
      intervalli.value = r.da + (r.max > 1 ? '-' + (r.da + r.max - 1) : ''); await estrai(r.f.name.replace(/txt$/, 'pdf'), async () => p ? Promise.reject(r) : r.f, p && (async () => p));
    };
    const el = h('fieldset', null, h('legend', null, 'Estratti PDF'), h('label', null, 'Pagine PDF da leggere (per i PDF del Drive; «tutte» = l’intero file)', intervalli),
      h('button.chip', { type: 'button', onclick: () => void daLibro() }, '📚 Pagine da un libro o dal dispositivo'), file, stato, stima);
    return { el, drive, occupato: () => occupato };
  }

  async function nuovo(pre: Partial<RichiestaQuiz> = {}): Promise<void> {

    const arg = h('input.campo', { type: 'text', value: pre.argomento || '', placeholder: 'Argomento preciso (es. «leve del corpo umano e guadagno meccanico»)' }) as HTMLInputElement;
    // v0.58.6 (U4): niente più «Studio» d'ufficio: elenco vuoto → si scrive il nome, che crea la materia (riappare la volta dopo)
    // U-035 M (R10): la sorgente unica (prima Chimica, Biologia, Fisica fisse per il proprietario); senza contesto «Scegli la materia…».
    // Il quiz salva il nome, come prima (PianiAI.materiaDiSk lo riporta al codice).
    const mat = campoMateria(materieScelta(pre.materia).map(([, n]) => [n, n] as [string, string]), pre.materia || '', nome => { materiaPerNome(nome); return nome.trim(); }, true);
    if (pre.materia && !mat.value) mat.value = pre.materia;
    let cosa = pre.cosa || 'misto';
    const cose: [string, string][] = [['misto', 'Misto (come le schede)'], ['teoria', 'Teoria e definizioni'], ['problemi', 'Problemi con calcoli'], ['trabocchetti', 'Trabocchetti']];
    const chips = h('div.chips', null, ...cose.map(([k, t]) => h('button.chip' + (k === cosa ? '.attivo' : ''), { type: 'button', onclick: (e: Event) => { cosa = k; chips.querySelectorAll('.chip').forEach(c => c.classList.remove('attivo')); (e.target as HTMLElement).classList.add('attivo'); } }, t)));
    const extra = h('input.campo', { type: 'text', value: pre.extra || '', placeholder: 'Parole chiave in più (sinonimi, capitolo, libro, docente, «slide UD2»)' }) as HTMLInputElement;
    const quantita = (n: number) => h('input.campo', { type: 'number', min: 0, max: 200, value: n }) as HTMLInputElement;
    const multiple = quantita(pre.nMcq ?? 12), completamenti = quantita(pre.nFill ?? 6);
    const piano = h('textarea.campo', { rows: 3, placeholder: 'Una scheda per riga: microstep | prioritaria o raffinamento | applicazione attesa' }) as HTMLTextAreaElement;
    const preset = selettore([['libero', 'Quantità libere'], ['claude', 'Modello Claude per step']], 'libero');
    const campiPiano = h('label', null, 'Schede in ordine di progressione. Le quantità sotto valgono per ogni scheda.', piano);
    campiPiano.hidden = true;
    preset.onchange = () => { campiPiano.hidden = preset.value !== 'claude'; if (!campiPiano.hidden) { multiple.value = '12'; completamenti.value = '6'; } };
    const minuti = h('input.campo', { type:'number', min:1, max:480, value: pre.minuti || 20 }) as HTMLInputElement;
    const riferimento = selettore([['','Nessuno'], ...tutti().filter(r => r.domande.length).map(r => [r.id, r.titolo] as [string,string])], '');
    const categoria = CategoriaQuiz.selettore();   // fusione F4: prioritarie, raffinamento o entrambe (preferenza unica)
    const difficolta = selettore([['', 'Adatta al materiale'], ['base', 'Base'], ['intermedia', 'Intermedia'], ['avanzata', 'Avanzata']], '');
    // 04/12 (intervento 1): i libri vengono dalla Biblioteca (un solo archivio): si apre il quiz dal libro, con indice e pagine
    const libri = libriScelta({ materia: pre.materia });   // U-052 (R10): l'unica sorgente dei libri
    // 04/12 (Q1): un solo selettore «Fonte» al posto di tre (appunto, file del corso, domande di un quiz): ognuna aggiunge al testo
    const gruppo = (eti: string, pre: string, v: [string, string][]) => v.length ? h('optgroup', { label: eti }, ...v.map(([id, t]) => h('option', { value: pre + id }, t))) : null;
    const fonte = h('select.campo', { 'aria-label': 'Fonte', onchange: async () => {
      const [k, id] = [fonte.value.slice(0, 2), fonte.value.slice(2)]; fonte.value = '';
      if (k === 'q:') { const q = ArchivioQuiz.quiz(id); if (q) testo.value = [testo.value, '[[' + q.titolo + ']]', ...q.domande.map(d =>
        [d.q, d.o?.[0] || d.show || d.a?.join(' / '), Array.isArray(d.e) ? d.e.join(' ') : d.e].filter(Boolean).join('\n'))].filter(Boolean).join('\n\n'); }
      if (k === 'a:') { const a = Stato.prendi<Appunto>(id); if (a) { testo.value = [testo.value, '[[' + a.titolo + ']]\n' + a.testo].filter(Boolean).join('\n\n'); if (!arg.value) arg.value = a.titolo; } }
      if (k === 'b:') { const l = Stato.prendi<LibroRec>(id); if (l) { fs.chiudi(); await caricaChunk('quiz-piano.js', () => typeof QuizPiano !== 'undefined'); QuizPiano.daLibro(l, arg.value.trim()); } }
      // blocco 3 (14/12): una mappa concettuale come fonte, col suo testo (elenco con legami e pagine): il motore usa solo le FONTI
      if (k === 'm:') { const m = Stato.prendi<MappaRec>(id); if (m) { await conMappe(); testo.value = [testo.value, '[[' + m.titolo + ']]\n' + MappaModello.testo(m)].filter(Boolean).join('\n\n'); if (!arg.value) arg.value = m.titolo; stimaCosto(); } }
    } }, h('option', { value: '' }, 'Testo qui sotto (incolla o scrivi)'),
      gruppo('Appunti', 'a:', Appunti.tutti().map(a => [a.id, a.titolo] as [string, string])),
      gruppo('Libri della Biblioteca (indice e pagine)', 'b:', libri.map(l => [l.id, l.nome] as [string, string])),
      gruppo('Mappe', 'm:', Stato.tutti<MappaRec>('mappa').filter(m => !m.deleted && m.nodi.length > 1).map(m => [m.id, m.titolo + (m.revisione ? ' · revisionata ' + m.revisione.voto + '/30' : ' · non revisionata')] as [string, string])),   // blocco 4, intervento 7
      gruppo('Domande di un quiz', 'q:', tutti().filter(q => q.domande.length).map(q => [q.id, q.titolo] as [string, string]))) as HTMLSelectElement;
    // «Quante domande»: 2/3 risposte multiple e 1/3 completamenti; le due quantità si regolano a parte in «Avanzate»
    const quante = h('input.campo', { type: 'number', min: 1, max: 200, value: (pre.nMcq ?? 12) + (pre.nFill ?? 6), 'aria-label': 'Quante domande', oninput: () => {
      const n = Math.max(0, Math.min(200, quante.valueAsNumber || 0)); multiple.value = String(Math.round(n * 2 / 3)); completamenti.value = String(n - Math.round(n * 2 / 3)); stimaCosto(); } }) as HTMLInputElement;
    const testo = h('textarea.campo', { rows: 5, value: pre.testoIncollato || '', oninput: () => stimaCosto() }) as HTMLTextAreaElement;
    // A4b (04/12): stima prima di creare. Lotti da 6 (+1/3 per rimpiazzare le scartate) × 3 richieste (scrittura, revisione, correzioni),
    // ciascuna con una finestra delle fonti (07/12: al massimo FONTE_LOTTO caratteri per lotto, non più tutto il testo) + ~1500 token di istruzioni.
    // Token = caratteri / 3,5 come il router. È un tetto, non una misura.
    const costo = h('p.piccolo.tenue', { 'data-stima-ai': '' });
    const stimaCosto = () => { const n = Math.max(0, quante.valueAsNumber || 0), lotti = Math.ceil(n / LOTTO_DOMANDE), giri = lotti + Math.ceil(lotti / 3), richieste = giri * 3;
      const tok = richieste * (Math.ceil(Math.min(testo.value.trim().length || FONTE_LOTTO, FONTE_LOTTO) / 3.5) + 1500);
      costo.textContent = n ? 'Stima: fino a ' + richieste + ' richieste AI · circa ' + (tok >= 1000 ? Math.round(tok / 1000) + ' mila' : tok) + ' token' : ''; };
    stimaCosto();
    const lettore = paginePdf(testo), vedi = () => { const d = lettore.el.closest('details'); if (d) d.open = true; };   // stato della lettura PDF
    const box = h('div.cq-fonti'), stato = h('div.tenue.piccolo');
    let fonti: (Trovato & { usa: boolean })[] = [];
    const cercaFonti = async () => {
      if (arg.value.trim().length < 4) { avviso('Scrivi l\'argomento.'); return; }
      svuota(box); stato.textContent = 'Cerco le fonti in tutto il tuo Drive…';
      try { fonti = (await Trova.fonti(arg.value + ' ' + mat.value, extra.value.split(/[,;]/).map(x => x.trim()).filter(Boolean), 10)).map((f, i) => ({ ...f, usa: i < 3 })); }
      catch (e) { stato.textContent = Drive.leggibile(e); return; }
      stato.textContent = fonti.length ? 'Fonti trovate (le prime 3 sono già scelte; tocca per cambiare):' : 'Nessuna fonte trovata: prova con altre parole chiave (sinonimi, nome del capitolo o del libro).';
      box.append(...fonti.map(f => h('label.cq-fonte', null, h('input', { type: 'checkbox', checked: f.usa, onchange: (e: Event) => f.usa = (e.target as HTMLInputElement).checked }),
        h('span', null, h('b', null, f.name), h('span.tenue.piccolo', null, ' · ' + (f.cartella ? '«' + f.cartella + '» · ' : '') + f.perche.slice(0, 3).join(', '))), f.mimeType === 'application/pdf' ? h('button.chip', { type: 'button', onclick: async (e: Event) => { e.preventDefault(); const input = (e.currentTarget as HTMLElement).closest('label')?.querySelector('input'); vedi(); if (await lettore.drive(f.id, f.name)) { f.usa = false; if (input) input.checked = false; } } }, 'Estrai pagine') : null)));
    };
    const fs = foglio({ titolo: '✨ Crea un quiz', etichettaSalva: 'Crea', corpo: h('div.modulo', null,
      // 04/12 (Q1): in vista argomento, materia, fonte, quante domande; il resto in «Avanzate», chiuso, senza togliere nulla
      h('label', null, 'Argomento', arg), h('label', null, 'Materia', mat.el), h('label', null, 'Fonte', fonte),
      h('label', null, 'Testo o appunti da usare come fonte', testo), h('label', null, 'Quante domande', quante), costo,
      h('button.btn.neutro', { type: 'button', onclick: cercaFonti }, '🔎 Cerca le fonti nel Drive'), stato, box,
      h('button.chip', { onclick: () => { fs.chiudi(); leggero({ titolo: arg.value, materia: mat.value, testo: testo.value, pianoId: pre.pianoId, voceId: pre.voceId }); } }, 'Scrivi o importa domande'),
      h('details.cq-avanzate', null, h('summary', null, 'Avanzate (facoltative)'),
        h('div', null, h('div.piccolo', null, 'Cosa vuoi'), chips), h('label', null, 'Aiuta la ricerca (facoltativo)', extra),
        h('div.tenue.piccolo', null, '💡 Più l\'argomento è preciso, migliori sono le fonti e le domande: nomina il capitolo o la lezione, aggiungi sinonimi e il nome del libro o del docente.'),
        h('label', null, 'Risposte multiple', multiple), h('label', null, 'Completamenti', completamenti), h('label', null, 'Tipo di domande', categoria), h('label', null, 'Difficoltà', difficolta),
        h('label', null, 'Durata indicativa della sessione (minuti)', minuti), h('label', null, 'Quiz di riferimento per lo stile', riferimento),
        h('label', null, 'Modello dello step', preset), campiPiano, lettore.el)),
      salva: () => {
        const scelte: Trovato[] = fonti.filter(f => f.usa);
        if (scelte.some(f => f.mimeType === 'application/pdf')) { avviso('Estrai prima le pagine dei PDF selezionati.'); return false; }
        if (!arg.value.trim()) { avviso('Scrivi l’argomento del quiz.'); return false; }
        if (!mat.value) { avviso('Scegli la materia del quiz (o scrivine una nuova).'); return false; }   // U-035 M: mai «Studio» d'ufficio
        if (!scelte.length && !testo.value.trim()) { avviso('Incolla un testo o scegli una fonte da Drive.'); return false; }
        if (testo.value.trim().length > TESTO_MAX) { avviso('Riduci il testo a ' + TESTO_MAX.toLocaleString('it-IT') + ' caratteri.'); return false; }   // 07/12: lo leggono i lotti a finestre, con qualsiasi chiave
        if (lettore.occupato()) { avviso('Attendi la lettura del PDF.'); return false; }
        if (!IA.unaChiave || Dominio.senzaAI()) { avviso('Per generare configura un provider AI, oppure scegli Scrivi o importa domande.'); return false; }
        const nM = multiple.valueAsNumber, nF = completamenti.valueAsNumber;
        if (![nM,nF].every(n => Number.isInteger(n) && n >= 0) || nM+nF < 1 || nM+nF > 200) { avviso('Scegli da 1 a 200 domande totali.'); return false; }
        if (!Number.isInteger(minuti.valueAsNumber) || minuti.valueAsNumber < 1 || minuti.valueAsNumber > 480) { avviso('Scegli da 1 a 480 minuti.'); return false; }
        let pianoSchede: SchedaQuiz[] | undefined;
        if (preset.value === 'claude') {
          const righe = piano.value.trim().split(/\r?\n/).map(r => r.split('|').map(s => s.trim()));
          if (righe.some(r => r.length !== 3 || !r[0] || !/^(prioritaria|raffinamento)$/i.test(r[1]) || !r[2])) { avviso('Indica microstep, prioritaria o raffinamento e copertura per ogni scheda.'); return false; }
          if (righe.length * (nM + nF) > 200) { avviso('Il piano supera 200 domande. Riduci quantità o schede.'); return false; }
          pianoSchede = righe.map(([micro, priorita, copertura]) => ({ micro, priorita, copertura, multiple: nM, completamenti: nF }));
        }
        const parti = () => {
        const modello = ArchivioQuiz.quiz(riferimento.value);
        const stile = modello?.domande.slice(0, 2).map(d => JSON.stringify({ q:d.q, lv:d.lv, opzioni:d.o, spiegazione:d.e })).join('\n');
        avvia({ minuti: minuti.valueAsNumber, pianoId: pre.pianoId, voceId: pre.voceId, argomento: arg.value.trim(), materia: mat.value, cosa: ({ misto: 'mix di teoria, applicazioni, trabocchetti e problemi come nelle schede', teoria: 'soprattutto teoria e definizioni (Sbarramento), qualche applicativa', problemi: 'soprattutto problemi con calcoli (Problema), con passaggi numerici completi', trabocchetti: 'soprattutto trabocchetti sugli errori tipici' } as any)[cosa], extra: [extra.value.trim(), stile && 'Esempi solo di stile, verifica il contenuto sulle fonti: ' + stile.slice(0, 3000), difficolta.value && 'Difficoltà ' + difficolta.value].filter(Boolean).join(' · '), testoIncollato: testo.value.trim(), categoria: CategoriaQuiz.valida(categoria.value), fonti: scelte, pianoSchede, nMcq: nM * (pianoSchede?.length || 1), nFill: nF * (pianoSchede?.length || 1) });
        };
        // D5.8: dialogo dell'app al posto di confirm; il foglio resta aperto finché non confermi
        if (pianoSchede) { const n = pianoSchede.length; void chiedi('Confermi ' + n + ' schede e ' + n * (nM + nF) + ' domande?', [{ testo: 'Genera', valore: 's' }], piano.value).then(r => { if (r) { fs.chiudi(); parti(); } }); return false; }
        parti();
      } });
    void fs;

  }
  const lavori = new Set<string>();
  /** All'apertura dell'app riprende da solo i quiz la cui generazione era in coda (non quelli fermati da un errore). */
  async function riprendiInterrotte(): Promise<void> {
    const aperti = tutti().filter(r => r.ripresa && !lavori.has(r.id));
    if (!aperti.length || !IA.unaChiave) return;
    await caricaStrumentiQuiz();
    const acc = CodaQuiz.accountAttuale();
    await CodaQuiz.recuperaInterrotti(acc);
    const vivi = new Set((await CodaQuiz.lista(acc)).filter(l => l.sorgente.tipo === 'qcreato' && (l.stato === 'in_coda' || l.stato === 'in_esecuzione')).map(l => l.sorgente.id));
    for (const r of aperti) if (vivi.has(r.id)) void avvia(r.ripresa!, r);
  }
  /** U-034: la coda dei piani prosegue da sola (all'avvio, al ritorno sull'app, alla chiusura del foglio della coda).
   *  Qui solo i controlli economici (foglio aperto, nessuna chiave AI); il lavoro sta in CodaQuizUI.prosegui (chunk strumenti-quiz). */
  async function proseguiPiani(): Promise<void> {
    if (document.querySelector('[data-coda-aperta]')) return;
    if (!IA.unaChiave) return;
    try { await caricaStrumentiQuiz(); await CodaQuizUI.prosegui(); } catch (e) { console.warn('Coda dei piani: ripresa rimandata', e); }
  }
  async function avvia(o: RichiestaQuiz, bozza?: QCreato): Promise<void> {
    let r: QCreato = bozza || { id: 'qc-' + uid(), type: 'qcreato', updatedAt: 0, titolo: o.argomento, argomento: o.argomento, materia: o.materia,
      pianoSchede: o.pianoSchede, applicazioni: o.pianoSchede?.map(s => s.copertura), cosa: o.cosa, creato: new Date().toISOString(), minuti: o.minuti, pianoId: o.pianoId, voceId: o.voceId, ripresa: o, testoIncollato: o.testoIncollato,
      fonti: [...(o.testoIncollato ? [{id:'testo-incollato', nome:'Testo incollato', pagine:''}] : []),
        ...o.fonti.map(f => ({id:f.id, nome:f.name, mimeType:f.mimeType, pagine:''}))], domande: [], scartate: 0, modelli: [] };
    if (lavori.has(r.id)) { avviso('Generazione già in corso.'); return; }
    lavori.add(r.id);
    await ArchivioQuiz.pronto();
    if (!bozza) await ArchivioQuiz.salvaQuiz(r);
    const stato = h('span.audio-stato', null, 'Preparo…'), pill = h('div.audio-pillola.lavora', { role: 'status' }, h('span.audio-giro'), stato);
    radice().appendChild(pill);
    try {
      r = await generaInCoda(o, r, stato);
      // in coda restano solo le sospese che mancano al numero richiesto (per scheda e tipo)
      const quante = new Map<string, number>(), serve = (x: DomB) => { const s = x.schedaQuiz === undefined ? undefined : o.pianoSchede?.[x.schedaQuiz];
        return x.t === 'mcq' ? s?.multiple ?? o.nMcq : s?.completamenti ?? o.nFill; };
      r.domande.forEach(d => { const c = d.schedaQuiz + d.t; quante.set(c, (quante.get(c) || 0) + 1); });
      const coda = (r.daRivedere || []).filter(x => { const c = x.domanda.schedaQuiz + x.domanda.t, n = quante.get(c) || 0; if (n >= serve(x.domanda)) return false; quante.set(c, n + 1); return true; });
      if (coda.length !== (r.daRivedere || []).length) { r = { ...r, daRivedere: coda }; await ArchivioQuiz.salvaQuiz(r); r = ArchivioQuiz.quiz(r.id) || r; }
      // 04/12: un giro automatico di «Rigenera tutte» prima di avvisare; se fallisce restano in coda col pulsante.
      // 07/12 (allineamento 4): il motivo del fallimento va nella pillola (prima l'errore era inghiottito e la coda restava senza spiegazione)
      const inCoda = (r.daRivedere || []).length; let motivo = '';
      if (inCoda) try { r = await rigeneraTutte(r, t => { stato.textContent = 'Rigenero le ' + inCoda + ' in coda · ' + t; }); } catch (e) { r = ArchivioQuiz.quiz(r.id) || r; motivo = ' · ' + IA.leggibile(e); }
      // 12/12 (FINALE.md, seme 332): tutte scartate e nessuna in coda → «0/N pronte — Apri» apriva un quiz vuoto; ora il motivo, Riprova e Chiudi
      if (!r.domande.length && !(r.daRivedere || []).length) throw new Error('Nessuna domanda valida da questo testo: prova con più pagine o un altro paragrafo');
      svuota(pill); pill.classList.remove('lavora'); pill.classList.add('pronta');
      pill.append(h('button.audio-fine', { type: 'button', onclick: () => { pill.remove(); apri(r); } }, r.domande.length + '/' + Math.max(o.nMcq + o.nFill, r.domande.length) + ' pronte' + (r.daRivedere?.length ? ' · ' + r.daRivedere.length + ' in coda' + motivo : '') + ' — Apri'));
      try { Tocco.clic(1); } catch (_) { /* */ }
    } catch (e) {
      // U-084 (08/12): i lotti riusciti sono già nel record: la pillola li dice e li apre; «Riprova» riprende la stessa bozza
      const x = ArchivioQuiz.quiz(r.id) || r, n = x.domande.length, tot = Math.max(o.nMcq + o.nFill, n);
      pill.querySelector('.audio-giro')?.remove();
      stato.textContent = '⚠️ ' + (n ? n + '/' + tot + ' pronte · ' + (tot - n) + ' non riuscite. ' : '') + maiuscola(IA.leggibile(e));
      pill.append(...[n ? h('button', { type: 'button', onclick: () => { pill.remove(); apri(x); } }, 'Apri') : null,
        h('button', { type: 'button', onclick: () => { pill.remove(); void avvia(o, ArchivioQuiz.quiz(r.id) || x); } }, 'Riprova'),
        h('button', { type: 'button', 'aria-label': 'Chiudi', onclick: () => pill.remove() }, '✕')].filter(Boolean) as HTMLElement[]);
    } finally { lavori.delete(r.id); }
  }

  // ---------- v0.54 (BP3 §3): Creaquiz Leggero — 3 click, zero attrito, zero token per import/cloze/dedup ----------
  /** Tutte le domande già in archivio (quiz creati in app), per la deduplicazione. */
  const archivio = (): DomB[] => tutti().flatMap(r => r.domande || []);
  const statoPipe = (stepId: string): PipeStep => {
    const r = Stato.prendi<PipeStep>('ps-' + stepId);
    return r && !r.deleted ? r : { id: 'ps-' + stepId, type: 'pipestep', updatedAt: 0, stepId, schedaProlissa: 'bozza', schedaCondensata: 'bozza' };
  };
  const ICONA_PIPE: Record<StatoPipe, string> = { bozza: 'bozza', pronta: 'pronta', verificata: 'verificata' };
  /** BP3 §3.2: indicatori della pipeline di uno step (scheda prolissa → condensata → quiz bank con copertura Bloom). */
  function pannelloPipeline(stepId: string): HTMLElement {
    const box = h('div.gruppo.cq-pipe');
    const disegna = () => {
      svuota(box);
      if (!stepId) { box.hidden = true; return; }
      box.hidden = false;
      const p = statoPipe(stepId), dom = archivio().filter(d => Neuro.stepDi(d) === stepId || d.sk === stepId || d.subtopic === stepId), cop = Neuro.copertura(dom);
      const giro = (k: 'schedaProlissa' | 'schedaCondensata') => { const r = statoPipe(stepId); (r as any)[k] = Neuro.prossimoStato(r[k]); Stato.salva(r, true); disegna(); };
      box.append(h('div.gruppo-titolo', null, 'Pipeline di studio · ' + stepId),
        h('div.chips', null,
          h('button.chip', { type: 'button', title: 'Tocca per cambiare stato', onclick: () => giro('schedaProlissa') }, 'Scheda prolissa: ' + ICONA_PIPE[p.schedaProlissa]),
          h('button.chip', { type: 'button', title: 'Tocca per cambiare stato', onclick: () => giro('schedaCondensata') }, 'Scheda condensata: ' + ICONA_PIPE[p.schedaCondensata])),
        h('div.piccolo', null, 'Banca quiz: ' + cop.quizBankCount + ' domande · Bloom ' + ([1, 2, 3, 4] as BloomN[]).map(b => b + ':' + cop.bloom[b]).join(' ') + ' · copertura ' + cop.pct + '%'
          + (cop.mancanti.length && cop.quizBankCount ? ' (mancano i livelli ' + cop.mancanti.join(', ') + ')' : '')));
    };
    disegna();
    return box;
  }
  function leggiFile(accetta: string): Promise<string[]> {
    return new Promise(ok => {
      const i = h('input', { type: 'file', multiple: true, accept: accetta, style: { display: 'none' } }) as HTMLInputElement;
      i.onchange = () => { const fs = Array.from(i.files || []); i.remove(); Promise.all(fs.map(f => f.text().catch(() => ''))).then(ok); };
      document.body.appendChild(i); i.click();
    });
  }
  /** U-074 (11/12, redesign unslop): 4 campi e 2 azioni in vista. «Leggi» importa il JSON o, senza JSON, fa i completamenti;
   *  le altre fonti (file, Drive, appunto, domanda a mano, AI) stanno in «Altre fonti» e, tenendo premuto «Leggi», nelle scorciatoie.
   *  Le pagine di riferimento sono piegate. L'export dall'archivio è tolto: era identico a quello di «I miei quiz» (07-crea.ts). */
  function leggero(pre: { materia?: string; stepId?: string; titolo?: string; appunto?: string; pianoId?: string; voceId?: string; testo?: string } = {}): void {
    const v = visore('Scrivi o importa domande', () => { /* */ });
    const campo = (nome: string, el: HTMLElement) => h('label.cql-campo', null, h('span', null, nome), el);
    // U-035 M (R10): lo stesso selettore delle altre schermate (prima un testo libero «Es. Biologia»); si salva il nome, come prima
    const materia = campoMateria(materieScelta(pre.materia).map(([, n]) => [n, n] as [string, string]), pre.materia || '', nome => { materiaPerNome(nome); return nome.trim(); }, true);
    if (pre.materia && !materia.value) materia.value = pre.materia;
    const codMat = () => codiciMaterie().find(c => stessaMateria(c, materia.value)) || materia.value;   // il tipo di materia scelto dall'utente vale anche qui
    const titolo = h('input.campo', { type: 'text', value: pre.titolo || '', placeholder: 'Es. Enzimi, ripasso lampo' }) as HTMLInputElement;
    const step = h('input.campo', { type: 'text', value: pre.stepId || '', placeholder: 'Facoltativo, es. B-2.1' }) as HTMLInputElement;
    const testo = h('textarea.campo', { rows: 6, value: pre.testo || '', 'aria-label': 'Domande in JSON o testo', placeholder: 'Incolla il JSON delle domande o un testo' }) as HTMLTextAreaElement;
    const app = Appunti.tutti().filter(a => (a.testo || '').trim()).slice(0, 60);
    const badge = h('div.cq-badge'), anteprima = h('div.tenue.piccolo');
    const elencoDomande = h('div.cql-domande'), escluse = new Set<string>();
    const testa = h('div.cql-testa'), elenco = h('div.gruppo.cql-elenco', { hidden: true }, testa, badge, anteprima, elencoDomande);
    const estratti = h('textarea.campo', { rows: 4, value: pre.testo || '' }) as HTMLTextAreaElement;
    const lettore = paginePdf(estratti);
    const pipe = h('div');
    let pronte: DomB[] = [];
    const idQuiz = 'qc-' + uid();
    const conta = h('span.cql-conta'), salvaBtn = h('button.btn.cql-salva', { type: 'button', onclick: () => void salva() }, conta) as HTMLButtonElement;
    const leggiBtn = h('button.btn.cql-leggi', { type: 'button', onclick: () => daTesto(testo.value) }, 'Leggi') as HTMLButtonElement;
    const disegna = () => {
      svuota(elencoDomande); svuota(testa);
      for (const [i, d] of pronte.entries()) {
        elencoDomande.append(h('div.cql-domanda', null,
          h('label', null, h('input', { type: 'checkbox', checked: !escluse.has(d.id), onchange: (e: Event) => { if ((e.target as HTMLInputElement).checked) escluse.delete(d.id); else escluse.add(d.id); disegna(); } }), h('span', null, d.q)),
          h('button.btn-ico', { type: 'button', 'aria-label': 'Modifica domanda', title: 'Modifica domanda', onclick: () => Editor.apri(d, idQuiz, nuova => {
            if (!nuova) return;
            if (!Neuro.deduplica([nuova], archivio().concat(pronte.filter(x => x !== d))).nuove.length) { avviso('Domanda già presente.'); return; }
            pronte[i] = { ...nuova, id: d.id }; disegna();
          }, true) }, icona('matita', 18))));
      }
      const n = pronte.filter(d => !escluse.has(d.id)).length;
      elenco.hidden = !pronte.length;
      if (pronte.length) testa.append(h('span', null, 'Pronte da salvare: ', h('span.cql-conta', null, String(n))),
        h('button.btn-testo', { type: 'button', onclick: async () => { if (await chiedi('Svuotare l’elenco?', [{ testo: 'Svuota', valore: '1', pericolo: true }], 'Le domande non salvate vanno perse.')) { pronte = []; escluse.clear(); badge.textContent = ''; anteprima.textContent = ''; disegna(); } } }, 'Svuota'));
      // la firma: il numero delle domande pronte sul tasto principale; l'accento passa da «Leggi» a «Salva» quando c'è qualcosa da salvare
      conta.textContent = n ? 'Salva ' + n + (n === 1 ? ' domanda' : ' domande') + ' e apri' : 'Salva e apri il quiz';
      leggiBtn.classList.toggle('neutro', !!pronte.length); salvaBtn.classList.toggle('neutro', !pronte.length);
    };
    const mostra = (dom: any[], extra: string[]) => {
      const d = Neuro.deduplica(dom, archivio().concat(pronte));
      pronte = pronte.concat(d.nuove.map(x => ({ ...x, id: idQuiz + '-' + uid(), sk: idQuiz, gen: true })));
      badge.textContent = d.badge; anteprima.textContent = extra.filter(Boolean).join(' · ');
      disegna();
    };
    const daTesto = (t: string) => {
      if (!t.trim()) { avviso('Incolla prima qualcosa.'); return; }
      if (!/[[{]/.test(t)) { avviso('Non vedo JSON: uso il testo per le domande automatiche.'); return daCloze(t); }
      const r = Neuro.importa(t, idQuiz);
      if (r.errore && !r.domande.length) { avviso(r.errore, 6000); return; }
      mostra(r.domande, [r.riparazioni.length ? 'Riparato: ' + r.riparazioni.join(', ') : '', r.scartate ? r.scartate + ' scartate (incomplete)' : '']);
    };
    const daCloze = async (t: string) => {
      if (!t.trim()) { avviso('Incolla prima qualcosa.'); return; }
      // le domande dal testo le fa il cantiere (chunk); senza il chunk (offline la prima volta) restano «domanda :: risposta» e {{parola}}
      const cantiere = await caricaChunk('quiz-cantiere.js', () => typeof CantiereQuiz !== 'undefined').then(() => CantiereQuiz, () => undefined);
      const c = Neuro.cloze(t, { sk: idQuiz, stepId: step.value.trim() || undefined, max: 12, cantiere });
      if (!c.length) { avviso(cantiere ? 'Non ho trovato frasi adatte (servono frasi complete; **grassetto** sui termini aiuta).' : 'Per le domande dal testo serve la connessione la prima volta.', 6000); return; }
      mostra(c, [c.length + ' domande dal testo, senza AI']);
    };
    const caricaFile = async () => { for (const t of await leggiFile('.json,.imcpack,application/json')) if (t) daTesto(t); };
    const daDrive = async () => { try { for (const f of await scegliFileDrive({ titolo: 'Scegli uno o più quiz JSON o .imcpack', multi: true })) daTesto(await Drive.scaricaTesto(f.id)); } catch { avviso('Impossibile leggere il quiz da Drive.'); } };
    const usaAppunto = (a: Appunto) => { if (!step.value.trim() && (a.micro || a.sub)) { step.value = String(a.micro || a.sub); aggiornaPipe(); } daCloze(a.testo); };
    const daAppunto = () => {
      if (!app.length) { avviso('Nessun appunto con del testo.'); return; }
      const fg = foglio({ titolo: 'Da un appunto', corpo: h('div.modulo', null, h('div.tenue.piccolo', null, 'Completamenti dai punti chiave dell’appunto, senza AI.'),
        h('div.gruppo', null, app.map(a => h('button.voce-lista', { type: 'button', onclick: () => { fg.chiudi(); usaAppunto(a); } }, icona('appunti', 18), h('span.voce-corpo', null, h('span.voce-titolo', null, a.titolo || 'Appunto senza titolo')))))) });
    };
    const aMano = () => Editor.apri(null, idQuiz, d => { if (d) mostra([d], ['Domanda scritta a mano']); }, true);
    // Livello 3 (circuit breaker): oltre 15 domande niente chiamate multiple dall'app → prompt per un chatbot sul web e incolla
    const nAI = h('input.campo', { type: 'number', min: 1, max: 60, value: 10, style: { width: '6em' } }) as HTMLInputElement;
    const breaker = h('div');
    const generaAI = async () => {
      const n = Math.max(1, Math.min(60, parseInt(nAI.value, 10) || 10)), arg = titolo.value.trim() || step.value.trim() || 'il testo incollato';
      const prompt = Neuro.promptGemini({ argomento: arg, materia: materia.value || undefined, archetipo: Dominio.archetipoMateria(codMat()), n, testo: testo.value.trim() || undefined, stepId: step.value.trim() || undefined });
      svuota(breaker);
      if (Neuro.serveBreaker(n) && !Dominio.senzaAI() && IA.unaChiave) {
        nuovo({ argomento: arg, materia: materia.value, testoIncollato: testo.value.trim(), nMcq: n, nFill: 0 });
        return;
      }
      if (Dominio.senzaAI() || !IA.unaChiave) {
        breaker.append(h('div.qz-neuro', null,
          h('b', null, 'AI dell\'app non disponibile: usa un chatbot sul web'),
          h('p.piccolo', null, '1) Copia il prompt · 2) incollalo in un chatbot (Gemini, ChatGPT, Claude…) · 3) incolla qui sopra il JSON che ti restituisce e premi «Leggi».'),
          // U-074: appunti negati → il prompt va in un riquadro suo, selezionato; il testo incollato dallo studente resta com'era
          h('button.btn', { type: 'button', onclick: async () => { try { await navigator.clipboard.writeText(prompt); avviso('Prompt copiato: incollalo nel chatbot.'); } catch (_) {
            const r = h('textarea.campo', { rows: 4, readOnly: true, 'aria-label': 'Prompt da copiare', value: prompt }) as HTMLTextAreaElement; breaker.querySelector('textarea')?.remove(); breaker.append(r); r.focus(); r.select();
            avviso('Appunti non disponibili: il prompt è nel riquadro sotto, selezionato: copialo da lì.', 6000); } } }, 'Copia il prompt')));
        return;
      }
      breaker.append(h('div.tenue.piccolo', null, 'Genero ' + n + ' domande con una sola chiamata…'));
      try {
        const g = await IA.testo([{ role: 'user', content: prompt }], 'genera', { temp: 0.5, archetipo: Dominio.archetipoMateria(codMat()) });
        svuota(breaker); daTesto(g.testo); breaker.append(h('div.tenue.piccolo', null, 'Generate con ' + g.modello + '. Controllale prima di salvarle.'));
      } catch (e) { svuota(breaker); breaker.append(h('div.tenue.piccolo', null, maiuscola(IA.leggibile(e)))); }
    };
    const conAI = () => foglio({ titolo: 'Genera con l’AI', senzaBozza: true, etichettaSalva: 'Genera domande', salva: () => { void generaAI(); },
      corpo: h('div.modulo', null, h('div.tenue.piccolo', null, 'Sul titolo, la materia e il testo incollato. Le domande arrivano nell’elenco, da controllare prima di salvare.'), campo('Quante domande', nAI)) });
    let salvataggio = false;
    const salva = async () => {
      if (salvataggio) return;
      if (lettore.occupato()) { avviso('Attendi la lettura delle pagine.'); return; }
      const selezionate = Neuro.deduplica(pronte.filter(d => !escluse.has(d.id)), archivio()).nuove;
      if (!selezionate.length) { avviso(pronte.length ? 'Nessuna domanda nuova da salvare.' : 'Prima leggi o scrivi qualche domanda.'); return; }
      if (!materia.value) { avviso('Scegli la materia: serve a ritrovare il quiz e a scegliere il tipo di domande.', 6000); (materia.el.querySelector('select') || materia.el as HTMLElement).focus(); return; }   // U-074: mai «Studio» d'ufficio
      const t = titolo.value.trim() || 'Quiz leggero ' + new Date().toLocaleDateString('it-IT'), st = step.value.trim();
      const domande = selezionate.map(d => { const x: any = { ...d, sk: idQuiz }; if (st) x.stepId = st; return x as DomB; });
      const rec: QCreato = { id: idQuiz, type: 'qcreato', updatedAt: 0, titolo: t, pianoId:pre.pianoId, voceId:pre.voceId, materia: materia.value, argomento: st || t, cosa: 'leggero', testoIncollato: estratti.value.trim(), fonti: estratti.value.trim() ? [{ id: 'testo-incollato', nome: 'Estratti selezionati', pagine: '' }] : [], domande, creato: new Date().toISOString(), modelli: [], scartate: 0 };
      salvataggio = true;
      try { await ArchivioQuiz.pronto(); await ArchivioQuiz.salvaQuiz(rec); } catch { salvataggio = false; avviso('Salvataggio interrotto. Riprova.'); return; }
      avviso('Salvato: ' + domande.length + (domande.length === 1 ? ' domanda.' : ' domande.'));
      v.chiudi(); apri(rec);
    };
    const aggiornaPipe = () => { svuota(pipe); pipe.append(pannelloPipeline(step.value.trim())); };
    step.addEventListener('change', aggiornaPipe);
    // ⭐ tasti multifunzione: tocco = leggi (JSON o completamenti); tenuto premuto = le altre fonti, raggiungibili anche da «Altre fonti»
    lungo(leggiBtn, () => [
      { t: 'Domande dal testo', ic: 'tratteggio', f: () => daCloze(testo.value) },
      { t: 'Carica file .json o .imcpack', ic: 'cartella', f: () => void caricaFile() },
      { t: 'Importa quiz da Drive', ic: 'nuvola', f: () => void daDrive() },
      { t: 'Da un appunto', ic: 'appunti', f: daAppunto },
    ], 'Leggi');
    const altre = tendina('Altre fonti', () => [
      { testo: 'Carica file .json o .imcpack', azione: () => void caricaFile() },
      { testo: 'Importa quiz da Drive', azione: () => void daDrive() },
      { testo: 'Da un appunto…', azione: daAppunto },
      { testo: 'Domande dal testo', azione: () => daCloze(testo.value) },
      { testo: 'Scrivi una domanda', azione: aMano },
      { testo: 'Genera con l’AI…', azione: conAI },
    ], 'Altre fonti');
    altre.classList.add('cql-altre');
    v.corpo.append(h('div.pagina.modulo.cql', null,
      h('p.tenue.piccolo', null, 'Sul dispositivo, senza AI: le domande già presenti vengono saltate. Controlla le altre sulle fonti del corso prima di salvare.'),
      h('div.cql-campi', null, campo('Materia', materia.el), campo('Titolo', titolo), campo('Step', step)),
      testo,
      h('div.cql-azioni', null, leggiBtn, altre), breaker,
      elenco,
      h('details.cq-avanzate.cql-pagine', null, h('summary', null, 'Pagine di riferimento (facoltative)'), campo('Pagine o estratti', estratti), lettore.el),
      h('div.bottoni', null, salvaBtn),
      pipe));
    disegna(); aggiornaPipe();
    // v0.58 (Q5): «🎯 Quiz da questo appunto» dal menu ⋯ dell'appunto → completamenti già pronti dai suoi punti chiave
    if (pre.appunto) {
      const a = app.find(x => x.id === pre.appunto) || Stato.prendi<Appunto>(pre.appunto);
      if (a && !a.deleted) usaAppunto(a);
    }
    if (!navigator.webdriver || (window as unknown as { __aiutiAuto?: boolean }).__aiutiAuto) setTimeout(() => conAiuti(() => Aiuti.uno((imp().aiutiVisti || []).includes('cqlaltre') ? 'lungoleggi' : 'cqlaltre'), true), 700);   // un fumetto per visita
  }

  function sessioniDalPiano(p: PkPiano, v: VocePiano): SessioneMicroQuiz<DomB>[] {
    const t = Studio.trovaSotto(v.k.replace(/^G2-/, '')); if (!t) return [];
    const banche = t.sub.microstep.map(micro => ({ microstep: micro.n, domande: micro.schede.flatMap(s => Dominio.domandeDi(s.id) || []) }));
    const livello = Number((p as PkPianoAI).livelloIntensita) || 2;
    return Pianificatore.sessioniQuiz(banche, livello);
  }
  function apriSessioneDalPiano(p: PkPiano, v: VocePiano, sessione: SessioneMicroQuiz<DomB>): void {
    const t = Studio.trovaSotto(v.k.replace(/^G2-/, '')); if (!t || !sessione.domande.length) return;
    const titolo = v.t + ' · ' + sessione.microstep;
    const s = { id: sessione.domande[0].sk, k: 1, n: 1, titolo, tipo: 'P', problemi: false, pagine: '', quizFile: '' } as SchedaS;
    void QuizApp.apri(t.pk, t.mat.m, sessione.microstep, s, () => sessione.domande.map(d => ({ ...d })), {
      occh: 'Sessione breve · ' + sessione.domande.length + '/' + sessione.richieste + ' pronte · banca ' + sessione.disponibili, titolo, modo: 'neuro',
    });
  }
  /** 03/12: il «Quiz» del piano è il foglio nuovo (chunk quiz-piano.js): domande pronte, poi i modi per crearne. */
  function dalPiano(p: PkPiano, v: VocePiano): void {
    qp(() => QuizPiano.apri(p, v));
  }
  /** 03/12 (S1): da Crea e dall'assistente si entra nello stesso foglio del piano, non più nel vecchio «Crea un quiz». */
  const qp = (f: () => void) => conFontiStudio(() => caricaChunk('quiz-piano.js', () => typeof QuizPiano !== 'undefined').then(f, () => avviso('Quiz non disponibile: controlla la connessione.')));
  function perLibro(l: LibroRec): void { qp(() => QuizPiano.daLibro(l)); }
  function perArgomento(t: string, materia?: string): void {
    if (t) { qp(() => QuizPiano.perArgomento(t, materia)); return; }
    void chiedi('Su che argomento?', [{ testo: 'Avanti', valore: '' }], 'Es. «Membrane cellulari» o il titolo di un capitolo.', '').then(x => { if (x && x.trim()) perArgomento(x.trim(), materia); });
  }
  return { tentativo: avviaTentativo, sessioniDalPiano, sessione: apriSessioneDalPiano, dalPiano, perLibro, perArgomento, nuovo, avvia, elenco, apri, tutti, crea, lotto, riprendiInterrotte, proseguiPiani, interni: { n2, parole, LV, limiteTesto, leggi, fontiDi, MAX_TENTATIVI }, leggero };
})();
