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
interface RichiestaQuiz { pianoSchede?: SchedaQuiz[]; scheda?: number; argomento: string; materia: string; cosa: string; extra: string; testoIncollato?: string; fonti: Trovato[]; nMcq: number; nFill: number; vuotiF?: number;
  /** 22/12: domande di collegamento (07-cervellocollega.ts), al posto di altrettante multiple */ nAbb?: number; vuotiA?: number; /** M3 23/12: problemi con calcolo (07-problemi.ts), idem */ nNum?: number; vuotiP?: number; categoria?: CategoriaQ; pianoId?: string; voceId?: string; minuti?: number; }
interface QCreato extends Rec { firmaQD?: string; cursoreFonte?: number; uid?: string; codaId?: string; misure?: MisuraQuiz[]; pianoSchede?: SchedaQuiz[]; type: 'qcreato'; ripresa?: RichiestaQuiz; pianoId?: string; voceId?: string; minuti?: number; titolo: string; materia: string; argomento: string; cosa: string; fonti: { nome: string; id: string; pagine: string; mimeType?: string }[]; testoIncollato?: string; applicazioni?: string[]; domande: DomB[]; daRivedere?: { domanda: DomB; motivo: string; tentativi?: number }[]; creato: string; modelli: string[]; scartate: number; }

/** E (allineamento 06/12): domande per richiesta all'AI, una sola costante per Crea quiz (cervello) e coda dei piani.
 *  06/12: 6 è il valore che costa meno. quiz_venti (20 domande, 25% difettose): 6+6 richieste con 6, 7+7 con 5, 8+8 con 4.
 *  La taratura [I] del 05/12 (0,47 con 5, 0,39 con 6) non è monotona mentre il suo modello di difetto (0,08 + 0,03·(n−1)) lo è: rumore
 *  di 14 semi. 8 costerebbe ancora meno ma risposte più lunghe rischiano il troncamento: da provare con una chiave vera (registro per lotto). */
const LOTTO_DOMANDE = 6;
/** Tipo contato nelle quote: un problema con calcolo (M3) è una risposta scritta con in più `num`. */
const tipoQuiz = (d: { t: string; num?: unknown }): string => d.num ? 'num' : d.t;
const CAMPO_TIPO = { mcq: 'nMcq', fill: 'nFill', abbinamento: 'nAbb', num: 'nNum' } as const, TIPI_QUIZ = Object.keys(CAMPO_TIPO) as (keyof typeof CAMPO_TIPO)[];
const contaTipo = (l: { t: string; num?: unknown }[], t: string): number => l.filter(d => tipoQuiz(d) === t).length;
const chiesteTipo = (o: RichiestaQuiz, t: string): number => o[CAMPO_TIPO[t as keyof typeof CAMPO_TIPO]] || 0;
/** Collegamenti e problemi non escono da ogni testo (4 coppie chiare, qualcosa da calcolare): dopo 2 lotti senza, il loro posto va a multiple e quelli in coda escono. */
function ripiegoTipi(rip: RichiestaQuiz, domande: DomB[], q: QCreato, o: RichiestaQuiz, passo: (t: string) => void): RichiestaQuiz {
  for (const [t, v, nome] of [['abbinamento', 'vuotiA', 'collegamenti'], ['num', 'vuotiP', 'problemi con calcolo']] as const) {
    if (!chiesteTipo(o, t) || contaTipo(domande, t)) continue;
    const k = contaTipo(q.domande, t); rip = { ...rip, [v]: (rip[v] || 0) + 1 };
    if (rip[v]! >= 2) {
      passo('Da queste pagine non escono ' + nome + ': scrivo multiple al loro posto…');
      rip = { ...rip, nMcq: rip.nMcq + chiesteTipo(rip, t) - k, [CAMPO_TIPO[t]]: k }; q.daRivedere = (q.daRivedere || []).filter(x => tipoQuiz(x.domanda) !== t);
    }
    q.ripresa = rip;
  }
  return rip;
}
/** Unita sta in quiz-sessione.js, con la calcolatrice del quiz. */
const caricaProblemi = () => caricaChunk('quiz-sessione.js', () => typeof Unita !== 'undefined').then(() => caricaChunk('quiz-problemi.js', () => typeof Problemi !== 'undefined')).then(() => Problemi);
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
          const tipo = originale && tipoQuiz(originale.domanda), altro = !!tipo && tipo !== 'mcq';
          const extra = originale ? [nome, 'Riscrivi questa domanda: ' + originale.domanda.q, 'Problema da correggere: ' + originale.motivo].filter(Boolean).join('\n') : nome || '';
          const aggiornato = await crea({ ...r, scheda: originale?.domanda.schedaQuiz ?? (nome && r.pianoSchede ? r.pianoSchede.findIndex(s => s.copertura === nome) : undefined), fonti, extra, nMcq: altro ? 0 : 1, nFill: tipo === 'fill' ? 1 : 0, nAbb: tipo === 'abbinamento' ? 1 : 0, nNum: tipo === 'num' ? 1 : 0 },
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
              x.domanda.coppieOk ? null : h('button.chip', { onclick: () => Editor.apri(x.domanda, r.id, nuova => { if (nuova) salva(x.domanda.id, nuova); }, true) }, 'Scrivila tu'),   // 22/12: l'editor non ha le coppie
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
          ...r.domande.map(d => h('details', null, h('summary', null, CategoriaQuiz.chip(d, true), ' ', d.q), h('p', null, d.coppieOk ? d.show : (d.o || d.a || []).join(' · ')),
            h('p', null, Array.isArray(d.e) ? d.e.join(' ') : d.e), h('p', null, d.r),
            d.coppieOk ? null : h('button.chip', { onclick: () => modifica(d) }, 'Modifica domanda'),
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

  /** 18/12 (Fase 1, 145.4, scelta dell'utente): il modulo libero «✨ Crea un quiz» non c'è più. Da un testo già pronto (mappa,
   *  pagine del lettore, più di 15 domande da «Scrivi o importa») il quiz parte diretto, con la stessa richiesta che il modulo
   *  mandava di predefinito: «Misto», 2/3 risposte multiple e 1/3 completamenti, 20 minuti. La materia è quella del contesto. */
  function quizDaTesto(pre: { argomento: string; testoIncollato: string; materia?: string; nMcq?: number; nFill?: number; pianoId?: string; voceId?: string }): void {
    const testo = pre.testoIncollato.trim();
    if (!IA.unaChiave || Dominio.senzaAI()) { avviso('Per generare configura un provider AI, oppure usa «Scrivi o importa domande».'); return; }
    if (!testo) { avviso('Non c\u2019è testo da cui fare il quiz.'); return; }
    void avvia({ argomento: pre.argomento.trim() || 'Quiz', materia: pre.materia || '', cosa: 'mix di teoria, applicazioni, trabocchetti e problemi come nelle schede', extra: '',
      testoIncollato: testo.slice(0, TESTO_MAX), fonti: [], nMcq: pre.nMcq ?? 12, nFill: pre.nFill ?? 6, minuti: 20, pianoId: pre.pianoId, voceId: pre.voceId });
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
    const chieste = o.nMcq + o.nFill + (o.nAbb || 0) + (o.nNum || 0), stato = h('span.audio-stato', null, 'Preparo…'), pill = h('div.audio-pillola.lavora', { role: 'status' }, h('span.audio-giro'), stato);
    radice().appendChild(pill);
    try {
      r = await generaInCoda(o, r, stato);
      // in coda restano solo le sospese che mancano al numero richiesto (per scheda e tipo)
      const quante = new Map<string, number>(), serve = (x: DomB) => { const s = x.schedaQuiz === undefined ? undefined : o.pianoSchede?.[x.schedaQuiz];
        return x.t === 'mcq' ? s?.multiple ?? o.nMcq : x.num || x.t === 'abbinamento' ? chiesteTipo(o, tipoQuiz(x)) : s?.completamenti ?? o.nFill; };
      r.domande.forEach(d => { const c = d.schedaQuiz + tipoQuiz(d); quante.set(c, (quante.get(c) || 0) + 1); });
      const coda = (r.daRivedere || []).filter(x => { const c = x.domanda.schedaQuiz + tipoQuiz(x.domanda), n = quante.get(c) || 0; if (n >= serve(x.domanda)) return false; quante.set(c, n + 1); return true; });
      if (coda.length !== (r.daRivedere || []).length) { r = { ...r, daRivedere: coda }; await ArchivioQuiz.salvaQuiz(r); r = ArchivioQuiz.quiz(r.id) || r; }
      // 04/12: un giro automatico di «Rigenera tutte» prima di avvisare; se fallisce restano in coda col pulsante.
      // 07/12 (allineamento 4): il motivo del fallimento va nella pillola (prima l'errore era inghiottito e la coda restava senza spiegazione)
      const inCoda = (r.daRivedere || []).length; let motivo = '';
      if (inCoda) try { r = await rigeneraTutte(r, t => { stato.textContent = 'Rigenero le ' + inCoda + ' in coda · ' + t; }); } catch (e) { r = ArchivioQuiz.quiz(r.id) || r; motivo = ' · ' + IA.leggibile(e); }
      // 12/12 (FINALE.md, seme 332): tutte scartate e nessuna in coda → «0/N pronte — Apri» apriva un quiz vuoto; ora il motivo, Riprova e Chiudi
      if (!r.domande.length && !(r.daRivedere || []).length) throw new Error('Nessuna domanda valida da questo testo: prova con più pagine o un altro paragrafo');
      svuota(pill); pill.classList.remove('lavora'); pill.classList.add('pronta');
      pill.append(h('button.audio-fine', { type: 'button', onclick: () => { pill.remove(); apri(r); } }, r.domande.length + '/' + Math.max(chieste, r.domande.length) + ' pronte' + (r.daRivedere?.length ? ' · ' + r.daRivedere.length + ' in coda' + motivo : '') + ' — Apri'));
      try { Tocco.clic(1); } catch (_) { /* */ }
    } catch (e) {
      // U-084 (08/12): i lotti riusciti sono già nel record: la pillola li dice e li apre; «Riprova» riprende la stessa bozza
      const x = ArchivioQuiz.quiz(r.id) || r, n = x.domande.length, tot = Math.max(chieste, n);
      pill.querySelector('.audio-giro')?.remove();
      stato.textContent = '⚠️ ' + (n ? n + '/' + tot + ' pronte · ' + (tot - n) + ' non riuscite. ' : '') + maiuscola(IA.leggibile(e));
      pill.append(...[n ? h('button', { type: 'button', onclick: () => { pill.remove(); apri(x); } }, 'Apri') : null,
        h('button', { type: 'button', onclick: () => { pill.remove(); void avvia(o, ArchivioQuiz.quiz(r.id) || x); } }, 'Riprova'),
        h('button', { type: 'button', 'aria-label': 'Chiudi', onclick: () => pill.remove() }, '✕')].filter(Boolean) as HTMLElement[]);
    } finally { lavori.delete(r.id); }
  }

  /** «Scrivi o importa domande», senza AI: chunk quiz-scrivi.js. */
  const leggero = (pre: Parameters<typeof QuizScrivi.apri>[0] = {}): Promise<void> => caricaChunk('quiz-scrivi.js', () => typeof QuizScrivi !== 'undefined').then(() => QuizScrivi.apri(pre), (e: Error) => avviso(e.message));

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
  return { tentativo: avviaTentativo, sessioniDalPiano, sessione: apriSessioneDalPiano, dalPiano, perLibro, perArgomento, daTesto: quizDaTesto, avvia, elenco, apri, tutti, crea, lotto, riprendiInterrotte, proseguiPiani, interni: { n2, parole, LV, limiteTesto, leggi, fontiDi, MAX_TENTATIVI }, leggero };
})();
