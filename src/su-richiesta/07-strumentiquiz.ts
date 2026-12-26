// =====================================================================
// 07-strumentiquiz.ts — v0.59.2: UI dei due strumenti per i quiz fatti con un'AI esterna (Gemini, accessibile a tutti)
//  • «🧠 Prompt quiz per Gemini»: costruisce il master prompt su misura (materia, step, archetipo, modalità, materiale
//    trovato su Drive, indice di lettura dei PDF misurato qui, ID già usati, punti deboli). Logica in 07-masterprompt.ts.
//  • «🩺 Diagnostica quiz»: controlla il JSON restituito, ripara il riparabile, prepara il prompt di correzione
//    chirurgica e applica le patch, senza spendere token. Logica in 07-diagnosiquiz.ts.
// =====================================================================
interface FileDrvSQ { id: string; name: string; mimeType: string; file?: File; }   // file: PDF scelto dal dispositivo (solo per misurarlo)
interface GruppoLibroSQ { libro: LibroMP; files: FileDrvSQ[]; usa: boolean; }
/** Fonti scelte per uno step (solo nomi di file e misure dei libri): salvate nel record «creazione». */
interface FontiSQ { libri: LibroMP[]; slide: string[]; guide: string[]; indici: string[]; quiz: string[]; vietati: string[]; }

const StrumentiQuiz = (() => {
  // v0.63: fonti escluse modificabili nelle impostazioni del Centro (prefisso imc-: cancellata al cambio account).
  const K_CENTRO_ESCLUSI = 'imc-centro-esclusi', ESCLUSI_BASE = ['Testbusters', 'Alpha Test', 'Editest'];
  function esclusi(): string[] {
    try { const x = JSON.parse(localStorage.getItem(K_CENTRO_ESCLUSI) || 'null'); return Array.isArray(x) ? x.filter(v => typeof v === 'string' && v.trim()).map(v => v.trim()) : ESCLUSI_BASE.slice(); }
    catch (e) { console.warn('[centro] lista esclusi illeggibile', e); return ESCLUSI_BASE.slice(); }
  }
  /** Salva la lista (null = torna ai predefiniti). false = la memoria del dispositivo l'ha rifiutata. */
  function salvaEsclusi(xs: string[] | null): boolean {
    try { if (xs) localStorage.setItem(K_CENTRO_ESCLUSI, JSON.stringify([...new Set(xs.map(v => v.trim()).filter(Boolean))].slice(0, 50))); else localStorage.removeItem(K_CENTRO_ESCLUSI); return true; }
    catch (e) { console.warn('[centro] lista esclusi non salvata', e); return false; }
  }
  const reNome = (v: string) => new RegExp(v.replace(/[.*+?^${}()|[\]\\]/g, '\\$&').replace(/\s+/g, ' ?'), 'i');
  /** Un file è vietato come fonte: sigla TB o un nome della lista esclusi («Alpha Test» trova anche «alphatest»). */
  const vietato = (n: string) => /\bTB\b|TB\.pdf/i.test(n) || esclusi().some(v => reNome(v).test(n));
  const RE_GUIDE = /syllabus|programma|appell|esame|prova|simulazion/i;
  const RE_SLIDE = /slide|lezion|dispens|presentaz/i;
  const RE_INDICE = /indice|sommario|toc\b/i;

  async function copia(t: string, ta?: HTMLTextAreaElement): Promise<void> {
    try { await navigator.clipboard.writeText(t); avviso('Copiato: incollalo in Gemini.'); }
    catch (_) { if (ta) { ta.focus(); ta.select(); } avviso('Appunti non disponibili: seleziona e copia dal riquadro.', 5000); }
  }
  const area = (etichetta: string, righe: number, sola = false) => h('textarea', { rows: righe, 'aria-label': etichetta, readonly: sola || undefined, spellcheck: 'false' }) as HTMLTextAreaElement;

  // 03/12: «🩺 Diagnostica quiz» e «🧠 Prompt quiz per Gemini» tolti (scelta utente); DiagnosiQuiz resta per Centro e coda.
  // ================== MASTER PROMPT ==================
  /**
   * Un PDF (di Drive o dal dispositivo) → indice di lettura su pagine campione e mappa pagine PDF ↔ stampata a tratti:
   * etichette del PDF (fonte A), se no numeri stampati letti su TUTTE le pagine (mai un solo scostamento stimato).
   */
  type MisuraSQ = { lettura: LetturaPdfMP; mappa: MappaPag | null; pagine: number };
  const etichette = async (doc: { getPageLabels(): Promise<Array<string | null> | null> }) => { try { return await doc.getPageLabels(); } catch (e) { console.warn('[misura] etichette pagine', e); return null; } };
  async function misuraPdf(dati: Blob, avanza?: (msg: string) => void): Promise<MisuraSQ> {
    return TestoPdf.con(dati, async doc => misuraDa(doc.numPages, await etichette(doc), i => TestoPdf.pagina(doc, i, 'eol'), avanza));
  }
  /** 17/12: un PDF di Drive che non arriva (in Claude oltre 10 MB): il testo di ogni pagina dal testo salvato (stesso formato 'eol'),
   *  le etichette dai blocchi da 9 MB se la PWA li ha preparati (pdf.js legge solo l'inizio del file). */
  async function misuraSalvata(f: FileDrvSQ, e: unknown, avanza?: (msg: string) => void): Promise<MisuraSQ> {
    const testi = await testoAlPosto(f.id, f.name, e), pz = await paginaAPezzi({ id: f.id, nome: f.name }, 1);
    return misuraDa(testi.length, pz ? await etichette(pz.doc) : null, async i => testi[i - 1] || '', avanza);
  }
  /** Lettura e mappa delle pagine da etichette e testo di ogni pagina (PDF aperto o testo salvato). */
  async function misuraDa(tot: number, et: Array<string | null> | null, testo: (i: number) => Promise<string>, avanza?: (msg: string) => void): Promise<MisuraSQ> {
    const campione = new Set(MasterPrompt.pagineCampione(tot));
    const conEtichette = !!(et && MappaPagine.daEtichette(et));
    const testi: string[] = [], numeri: number[][] = [];
    for (let i = 1; i <= tot; i++) {
      if (conEtichette && !campione.has(i)) continue;
      if (avanza && !conEtichette && i % 20 === 0) avanza('Leggo i numeri di pagina: ' + i + '/' + tot + '…');
      const t = await testo(i);
      if (campione.has(i)) testi.push(t);
      numeri[i - 1] = conEtichette ? [] : MasterPrompt.numeroStampato(t);
    }
    return { lettura: MasterPrompt.indiceLettura(testi), mappa: Centro.mappaAuto(et, numeri), pagine: tot };
  }
  /** Tutti i PDF di un libro (anche a segmenti) → lettura peggiore e mappa unica in pagine PDF assolute. */
  async function misura(g: GruppoLibroSQ, avanza: (msg: string) => void): Promise<{ lettura: LetturaPdfMP | null; mappa: MappaPag | null }> {
    let lettura: LetturaPdfMP | null = null;
    const segmenti: Array<{ mappa: MappaPag | null; base: number }> = [];
    for (const [k, f] of g.files.entries()) {
      const pre = g.files.length > 1 ? 'PDF ' + (k + 1) + '/' + g.files.length + ': ' : '';
      avanza(pre + (f.file ? 'leggo il file…' : 'scarico da Drive…'));
      const passo = (m: string) => avanza(pre + m);
      const r = f.file ? await misuraPdf(f.file, passo) : await Drive.scaricaBlob(f.id).then(b => misuraPdf(b, passo), e => misuraSalvata(f, e, passo));
      if (!lettura || r.lettura.pct < lettura.pct) lettura = r.lettura;
      segmenti.push({ mappa: r.mappa, base: g.libro.segmenti ? (MasterPrompt.segmentoDa(f.name, g.libro.pdf) || 1) - 1 : 0 });
    }
    return { lettura, mappa: Centro.unisciSegmenti(segmenti) };
  }
  // ================== DOSSIER STUDENTE (v0.62) — raccolta dati; il calcolo è in 07-dossier.ts ==================
  const K_ESCLUSE = 'imc-dossier-escluse';   // prefisso imc-: cancellata al cambio account (Privacy.pulisciLocalStorage)
  function escluseLette(): string[] {
    try { const x = JSON.parse(localStorage.getItem(K_ESCLUSE) || '[]'); return Array.isArray(x) ? x.filter(v => typeof v === 'string') : []; }
    catch (e) { console.warn('[dossier] voci escluse illeggibili', e); return []; }
  }
  /** Legge da Stato solo ciò che serve al dossier di questa materia (niente identificativi: qid e sk sono id didattici). */
  function datiDossier(nome: string, codice: string): DatiDossier {
    const ms = MasterPrompt.slug(nome), cod = codice.toLowerCase(), nuovo = VecchieSchede.nuovo(codice).toLowerCase();
    const testi = new Map<string, DomB>();
    for (const v of ArchivioQuiz.locali()) testi.set(v.d.id, v.d);   // U-030 A2: anche le domande aggiunte e le modifiche ai pacchetti
    const stat: StatD[] = [];
    for (const s of Stato.tutti<StatQ>('statq')) {
      const sk = String(s.sk || '').toLowerCase();
      if (!sk || !(sk.includes(ms) || sk.startsWith(cod + '-') || sk.startsWith(nuovo + '-'))) continue;
      const qid = s.id.replace(/^sq-/, ''), d = testi.get(qid), nr = s.neuro;
      stat.push({ qid, sk: s.sk, n: s.n || 0, ok: s.ok || 0, scelte: s.scelte, testo: d ? d.q : undefined,
        caso: nr && nr.ultimoCaso, tag: nr && nr.tag, ease: nr && nr.ease, reps: nr && nr.reps,
        livello: d ? Neuro.bloom(d) : undefined,   // un solo calcolo del livello (allineamento U-082, 13/12)
        aperta: d && d.t === 'risposta_aperta_rubrica' ? true : undefined,
        log: (s.confidenceLog || []).map(t => ({ ts: t.ts, corretto: t.corretto, certezza: t.livelloCertezza, ms: t.tempoRispostaMs })) });
    }
    const oggiY = ymd(new Date()), t0 = Date.parse(oggiY + 'T00:00:00');
    const esami = Stato.tutti<Esame>('esame').filter(e => e.data >= oggiY && (!e.materie || !e.materie.length || traMaterie(e.materie, codice))).sort((a, b) => a.data < b.data ? -1 : 1);
    const giorniEsame = esami.length ? Math.round((Date.parse(esami[0].data + 'T00:00:00') - t0) / 86400000) : null;
    const da = ymd(new Date(t0 - 14 * 86400000)), perG = new Map<string, number>();
    for (const s of tempoStudiato()) if (traMaterie([s.m || ''], codice) && s.data >= da && s.data <= oggiY) perG.set(s.data, (perG.get(s.data) || 0) + (s.minuti || 0));
    const minutiGiorno = perG.size ? [...perG.values()].reduce((a, b) => a + b, 0) / perG.size : null;
    return { stat, giorniEsame, minutiGiorno };
  }
  function idGiaUsati(): string[] {
    const out: string[] = [];
    for (const b of Stato.tutti<BancaImcRec>('bancaimc', true)) for (const d of b.domande || []) if (d && d.id) out.push(d.id);
    return out;
  }

  // ================== RACCOLTA FONTI (v0.63: condivisa da «🧠 Prompt quiz» e dal Centro di creazione) ==================
  /** Nomi di un file → categoria (libro, slide, guide, indici, quiz, vietati). Solo nomi: niente contenuto. */
  function classifica(fs: FileDrvSQ[], altriNomi: string[] = []): { libri: Map<string, FileDrvSQ[]>; altri: Record<'slide' | 'guide' | 'quiz' | 'vietati' | 'indici', FileDrvSQ[]> } {
    const altri = { slide: [] as FileDrvSQ[], guide: [] as FileDrvSQ[], quiz: [] as FileDrvSQ[], vietati: [] as FileDrvSQ[], indici: [] as FileDrvSQ[] };
    const libri = new Map<string, FileDrvSQ[]>(), chiavi = new Map<string, string>(), tutti = [...altriNomi, ...fs.map(f => f.name)];
    for (const f of fs) {
      const n = f.name, pdf = /\.pdf$/i.test(n) || f.mimeType === 'application/pdf';
      if (vietato(n)) altri.vietati.push(f);
      else if (/\.json$/i.test(n) || /quiz/i.test(n)) altri.quiz.push(f);
      else if (RE_INDICE.test(n)) altri.indici.push(f);
      else if (RE_GUIDE.test(n)) altri.guide.push(f);
      else if (RE_SLIDE.test(n) || /presentation|powerpoint/i.test(f.mimeType)) altri.slide.push(f);
      else if (pdf) { const k0 = MasterPrompt.nomeLibro(n, tutti), u = MasterPrompt.ugNome(k0), k = chiavi.get(u) || k0; chiavi.set(u, k); libri.set(k, (libri.get(k) || []).concat(f)); }
      else altri.slide.push(f);
    }
    return { libri, altri };
  }
  /**
   * Blocco «Fonti»: con Drive collegato cerca il materiale della materia; senza Drive (ospite) si scrivono i nomi
   * dei file o si scelgono dal dispositivo (l'app ne legge solo il nome: i file li allega lo studente all'AI).
   */
  function raccoltaFonti(nomeMateria: () => string, iniziali?: FontiSQ): { el: HTMLElement; valori: () => FontiSQ; nomiNoti: () => string[] } {
    const stato = h('p.piccolo.tenue', { role: 'status', 'aria-live': 'polite' });
    const elenco = h('div');
    let gruppi: GruppoLibroSQ[] = [];
    let altri = classifica([]).altri;
    const scelti = new Set<string>();
    const incollate = area('Fonti senza Drive: un nome di file per riga (libro, syllabus, slide…)', 3);
    if (iniziali) incollate.value = [...iniziali.libri.flatMap(l => l.pdf), ...iniziali.guide, ...iniziali.slide, ...iniziali.indici, ...iniziali.quiz].join('\n');
    const daFile = h('input', { type: 'file', multiple: true, 'aria-label': 'Scegli i file delle fonti dal dispositivo (si usa solo il nome)' }) as HTMLInputElement;
    daFile.addEventListener('change', () => {
      const nomi = Array.from(daFile.files || []).map(f => f.name), gia = new Set(incollate.value.split('\n').map(x => x.trim()).filter(Boolean));
      incollate.value = [...gia, ...nomi.filter(n => !gia.has(n))].join('\n'); daFile.value = ''; diciDodici();
    });

    async function cercaDrive(): Promise<void> {
      if (serveGoogle()) return;
      const nome = nomeMateria();
      if (!nome) { avviso('Scegli o scrivi la materia.'); return; }
      stato.textContent = 'Cerco su Drive…'; elenco.textContent = '';
      const visti = new Map<string, FileDrvSQ>(), CARTELLA = 'application/vnd.google-apps.folder', lasciati: string[] = []; let fuori = false;
      /** I primi `max` file; gli altri si contano: restano fuori solo se non arrivano da un'altra ricerca. */
      const aggiungi = (fs: FileDrvSQ[], max = 1e9) => fs.filter(f => f.mimeType !== CARTELLA).forEach((f, i) => { if (i >= max) lasciati.push(f.id); else if (!visti.has(f.id)) visti.set(f.id, f); });
      try {
        aggiungi(await Drive.cerca(nome, '', false, 41), 40);   // il 41° dice solo che ce ne sono altri
        const cartelle = await Drive.cercaCartelle(nome), lette = cartelle.slice(0, 6); fuori = cartelle.length > 6;
        for (const c of lette) { const fs = await Drive.elencaCompleti(c.id); aggiungi(fs, 200); if (fs.some(f => f.mimeType === CARTELLA && !lette.some(x => x.id === f.id))) fuori = true; }   // le sottocartelle non si leggono: si dice
        for (const t of ['syllabus', 'programma', 'appell']) aggiungi((await Drive.cerca(t)).filter(f => new RegExp(MasterPrompt.slug(nome).slice(0, 5), 'i').test(MasterPrompt.slug(f.name)) || /syllabus/i.test(f.name)));
      } catch (e) { stato.textContent = '⚠️ Ricerca non riuscita: ' + (e instanceof Error ? e.message : String(e)); return; }
      const fs = [...visti.values()], c = classifica(fs);
      altri = c.altri;
      gruppi = [...c.libri.entries()].map(([nomeL, files]) => gruppoLibro(nomeL, files));
      scelti.clear(); [...altri.slide, ...altri.guide, ...altri.quiz, ...altri.indici].forEach(f => scelti.add(f.id));
      stato.textContent = fs.length ? 'Trovati ' + fs.length + ' file: togli la spunta a quelli da non usare e misura i libri.' : 'Nessun file trovato con il nome della materia: il prompt chiederà all\'AI di cercarli.';
      if (fuori || lasciati.some(id => !visti.has(id))) { stato.textContent += ' Su Drive c\'è altro, rimasto fuori: se ti serve, scrivi i nomi dei file più sotto, in «Fonti senza Drive».'; aMano.open = true; }
      disegnaElenco();
    }
    /** Misura e mappa già salvate nel record `libro` di questa materia, se c'è. */
    function daRecord(libro: LibroMP): LibroMP {
      const rec = Stato.prendi<LibroRec>(Centro.idLibro(nomeMateria(), libro.nome, libro.pdf));
      if (rec && !rec.deleted) { if (rec.lettura) libro.lettura = rec.lettura; libro.mappa = rec.mappa; }
      return libro;
    }
    /** PDF dello stesso libro → gruppo (segmenti in ordine). */
    function gruppoLibro(nomeL: string, files: FileDrvSQ[]): GruppoLibroSQ {
      const nomi = files.map(f => f.name), da = (f: FileDrvSQ) => MasterPrompt.segmentoDa(f.name, nomi), fs = files.slice().sort((a, b) => (da(a) || 0) - (da(b) || 0));
      return { usa: true, files: fs, libro: daRecord({ nome: nomeL, pdf: fs.map(f => f.name), segmenti: fs.some(f => da(f) !== null) }) };
    }
    /** PDF scelti dal dispositivo (ospite o senza Drive): misurati qui sul telefono; il file non viene salvato né inviato. */
    const daPdf = h('input', { type: 'file', accept: 'application/pdf,.pdf', multiple: true, 'aria-label': 'Scegli i PDF del libro da misurare' }) as HTMLInputElement;
    daPdf.addEventListener('change', () => {
      const fs: FileDrvSQ[] = Array.from(daPdf.files || []).map((file, i) => ({ id: 'loc-' + i + '-' + file.name, name: file.name, mimeType: 'application/pdf', file }));
      daPdf.value = '';
      for (const [nomeL, files] of classifica(fs).libri) gruppi = gruppi.filter(g => MasterPrompt.ugNome(g.libro.nome) !== MasterPrompt.ugNome(nomeL)).concat(gruppoLibro(nomeL, files));
      disegnaElenco();
    });
    function disegnaElenco(): void {
      elenco.textContent = '';
      if (gruppi.length) elenco.appendChild(h('p', null, h('b', null, '📚 Libri')));
      gruppi.forEach(g => {
        const c = h('input', { type: 'checkbox', checked: g.usa || undefined, 'aria-label': 'Usa ' + g.libro.nome }) as HTMLInputElement;
        c.addEventListener('change', () => { g.usa = c.checked; });
        const esito = h('span.piccolo.tenue', { role: 'status', 'aria-live': 'polite' }, g.libro.lettura || g.libro.mappa ? descrivi(g) : g.files.length + ' PDF' + (g.libro.segmenti ? ' a segmenti' : ''));
        const b = h('button.chip', { type: 'button', 'aria-label': 'Misura pagine e leggibilità di ' + g.libro.nome }, '📏 Misura pagine') as HTMLButtonElement;
        b.addEventListener('click', async () => {
          b.disabled = true;
          try {
            const r = await misura(g, m => { esito.textContent = m; });
            g.libro.lettura = r.lettura; g.libro.mappa = r.mappa; delete g.libro.offset;
            // U-189: la misura resta in memoria fino ad «Avanti» del Centro (prima salvava subito un libro senza file, anche annullando)
            const mat = nomeMateria(), prec = mat ? Stato.prendi<LibroRec>(Centro.idLibro(mat, g.libro.nome, g.libro.pdf)) : null;
            if (prec && !prec.deleted) g.libro.mappa = Centro.libroDa(mat, g.libro, prec).mappa;   // una fonte B/C/D scelta prima resta
            esito.textContent = descrivi(g);
          } catch (e) { esito.textContent = '⚠️ ' + (e instanceof Error ? e.message : String(e)); }
          b.disabled = false;
        });
        const bp = h('button.chip', { type: 'button', 'aria-label': 'Pagine di ' + g.libro.nome + ': fonte, ancore, indice e prova', onclick: () => foglioPagine(g, esito) }, '⚙️ Pagine');
        elenco.appendChild(h('div.riga', null, h('label', null, c, ' ' + g.libro.nome), h('div', null, esito, ' ', b, ' ', bp)));
      });
      const sez = (titolo: string, xs: FileDrvSQ[], nota?: string) => {
        if (!xs.length) return;
        const conto = h('span.piccolo.tenue', { role: 'status' }), conta = () => { conto.textContent = xs.length > 25 ? ' ' + xs.filter(f => scelti.has(f.id)).length + ' scelti su ' + xs.length + ', compresi quelli non mostrati' : ''; }; conta();
        elenco.append(...aBlocchi('fonti' + titolo, nomeMateria() + xs.length, [{ voci: xs, sezione: () => { const s = h('div', null, h('p', null, h('b', null, titolo), nota ? h('span.piccolo.tenue', null, ' ' + nota) : null, conto)); return [s, s]; } }], f => {
          const c = h('input', { type: 'checkbox', checked: scelti.has(f.id) || undefined, 'aria-label': 'Usa ' + f.name }) as HTMLInputElement;
          c.addEventListener('change', () => { if (c.checked) scelti.add(f.id); else scelti.delete(f.id); conta(); });
          return h('label.riga-tra.piccolo', null, f.name, c);
        }, { primo: 25, passo: 100 }));
      };
      sez('🎞️ Slide e dispense', altri.slide); sez('🧭 Syllabus e appelli', altri.guide); sez('📑 Indici', altri.indici);
      sez('🧩 Quiz già fatti', altri.quiz, '(l\'AI non li duplicherà)');
      if (altri.vietati.length) elenco.appendChild(h('p.piccolo', null, '🚫 Esclusi come fonte (eserciziari commerciali): ' + altri.vietati.map(f => f.name).slice(0, 8).join(', ')));
    }
    function descrivi(g: GruppoLibroSQ): string {
      const r = g.libro.lettura, sim = !r ? '' : r.giudizio === 'testo pieno' ? '🟢' : r.giudizio === 'parziale' ? '🟡' : '🔴';
      const rec = nomeMateria() ? Stato.prendi<LibroRec>(Centro.idLibro(nomeMateria(), g.libro.nome, g.libro.pdf)) : null;
      return (r ? sim + ' lettura ' + r.pct + '% (' + r.giudizio + ') · ' : '') + (rec && !rec.deleted ? Centro.descriviLibro(rec) : Centro.descriviMappa(g.libro.mappa || null));
    }
    /** Record `libro` aggiornato con il gruppo (misura compresa) e salvato; null senza materia. */
    function recordDi(g: GruppoLibroSQ): LibroRec | null {
      const mat = nomeMateria();
      if (!mat) return null;
      const prec = Stato.prendi<LibroRec>(Centro.idLibro(mat, g.libro.nome, g.libro.pdf)), nuovo = Centro.libroDa(mat, g.libro, prec);
      if (!prec || JSON.stringify(prec) !== JSON.stringify(nuovo)) Stato.salva(nuovo, true);
      return nuovo;
    }
    const blobLibro = new Map<string, Blob>();
    /** Pagina PDF assoluta del libro → canvas (sceglie il segmento giusto; il file resta sul dispositivo). */
    async function disegnaPagina(g: GruppoLibroSQ, pdf: number, tela: HTMLCanvasElement, nota: HTMLElement): Promise<void> {
      const conBase = g.files.map(f => ({ f, base: g.libro.segmenti ? (MasterPrompt.segmentoDa(f.name, g.libro.pdf) || 1) - 1 : 0 })).sort((a, b) => a.base - b.base);
      const x = conBase.filter(c => c.base < pdf).pop();
      if (!x) { nota.textContent = 'Apri tu il PDF alla pagina ' + pdf + ' e leggi il numero stampato.'; tela.hidden = true; return; }
      nota.textContent = 'Carico la pagina ' + pdf + '…';
      const sk = h('span.scheletro.blocco', { 'aria-hidden': 'true' }); tela.before(sk);   // 14/12 allineamento 4: posto della pagina, fermo
      try {
        let b = x.f.file || blobLibro.get(x.f.id), pz: Awaited<ReturnType<typeof paginaAPezzi>> = null;
        const n = pdf - x.base;
        // 17/12: in Claude un PDF oltre 10 MB non arriva: la pagina vera dai blocchi da 9 MB; senza blocchi, le righe del testo salvato
        if (!b) try { b = await Drive.scaricaBlob(x.f.id); blobLibro.set(x.f.id, b); } catch (e) {
          pz = await paginaAPezzi({ id: x.f.id, nome: x.f.name }, n);
          if (!pz) {
            const r = ((await testoAlPosto(x.f.id, x.f.name, e))[n - 1] || '').split('\n').map(s => s.trim()).filter(Boolean);
            nota.textContent = r.length ? 'In Claude la pagina ' + pdf + ' c’è solo come testo. Inizia con «' + r[0].slice(0, 80) + '» e finisce con «' + r[r.length - 1].slice(0, 80) + '»: quale numero è stampato?'
              : 'La pagina ' + pdf + ' non ha testo: apri tu il PDF e leggi il numero stampato.';
            tela.hidden = true; return;
          }
        }
        const doc = pz ? pz.doc : await TestoPdf.apri(b!);
        try {
          if (n > doc.numPages) { nota.textContent = 'Il PDF ha solo ' + (doc.numPages + x.base) + ' pagine.'; tela.hidden = true; return; }
          const pag = await doc.getPage(n), base = pag.getViewport({ scale: 1 });
          const dpr = Math.min(window.devicePixelRatio || 1, 2), larg = Math.min(560, (tela.parentElement?.clientWidth || 320) - 8);
          const vp = pag.getViewport({ scale: (larg / base.width) * dpr });
          tela.width = vp.width; tela.height = vp.height; tela.style.width = vp.width / dpr + 'px'; sk.remove(); tela.hidden = false; arrivato(tela);
          await pag.render({ canvasContext: tela.getContext('2d'), viewport: vp }).promise;
          nota.textContent = 'Pagina ' + pdf + ' del PDF: quale numero è stampato (in alto o in basso)?';
        } finally { if (!pz) await TestoPdf.chiudi(doc); }   // il documento a blocchi resta di PdfPezzi
      } catch (e) { nota.textContent = '⚠️ Pagina non mostrata: ' + (e instanceof Error ? e.message : String(e)); tela.hidden = true; }
      finally { sk.remove(); }
    }
    /** Foglio «Pagine» di un libro: fonte A–D, ancore B guidate, indice C, prova a 3 pagine. */
    function foglioPagine(g: GruppoLibroSQ, esito: HTMLElement): void {
      let rec = recordDi(g);
      if (!rec) { avviso('Scegli o scrivi la materia.'); return; }
      const riga = h('p', { role: 'status', 'aria-live': 'polite' });
      // 25/12: `f` lavora sul libro di adesso, non su quello di quando il foglio si è aperto (può essere cambiato o eliminato su un altro dispositivo)
      const salva = (f: (r: LibroRec) => LibroRec): boolean => { const r0 = Stato.prendi<LibroRec>(rec!.id); if (!r0) return nonCe('libro'); const r = rec = f(r0); Stato.salva(r, true);
        riga.textContent = Centro.descriviLibro(r); disegnaAncore(); sceltaFonte?.querySelectorAll<HTMLInputElement>('input[type=radio]').forEach(x => { x.checked = x.value === r.fonte; }); return true; };   // U-150 (R2): i radio A–D seguono la fonte vera
      riga.textContent = Centro.descriviLibro(rec);
      const FONTI: Array<[LibroRec['fonte'], string]> = [['auto', 'A · 📏 automatica (misura del PDF)'], ['mano', 'B · ✍️ guidata: leggo io i numeri stampati'], ['indice', 'C · 📑 dall’indice del libro'], ['nessuna', 'D · ⚪ senza numeri di pagina (capitoli e paragrafi)']];
      const sceltaFonte = h('fieldset', null, h('legend', null, 'Da dove prendo le pagine'), ...FONTI.map(([v, t]) => {
        const r = h('input', { type: 'radio', name: 'fonte-pagine', value: v, checked: rec!.fonte === v || undefined }) as HTMLInputElement;
        r.addEventListener('change', () => { if (r.checked) salva(r => MappaLibro.conFonte(r, v)); });
        return h('label.riga', null, r, ' ' + t);
      }));
      // --- B guidata ---
      const tela = h('canvas.pdf-tela', { hidden: true }) as HTMLCanvasElement, notaB = h('p.piccolo.tenue', { 'aria-live': 'polite' });
      const pagPdf = h('input', { type: 'number', min: '1', value: '10', 'aria-label': 'Pagina del PDF da guardare' }) as HTMLInputElement;
      const stampata = h('input', { type: 'text', inputmode: 'numeric', 'aria-label': 'Numero stampato su questa pagina' }) as HTMLInputElement;
      const elencoAncore = h('ul.piccolo');
      function disegnaAncore(): void {
        elencoAncore.textContent = '';
        (rec!.ancore || []).forEach(a => elencoAncore.appendChild(h('li', null, 'PDF ' + a.pdf + ' → pagina ' + a.stampata)));
        // allineamento 3 (11/12): le ancore sospese con una versione vecchia del PDF si riprendono in un posto solo (Biblioteca)
        const n = rec!.sospesa ? rec!.sospesa.ancore.length : 0;
        if (n) elencoAncore.appendChild(h('li.tenue', { 'data-sospese': String(n) }, (n === 1 ? '1 pagina confermata' : n + ' pagine confermate') + ' sulla versione precedente del PDF ' + (n === 1 ? 'è sospesa' : 'sono sospese') + ': riprendi o scarta da Biblioteca › libro › Panoramica.'));
      }
      disegnaAncore();
      const righeB = area('Oppure una riga per ancora: «pagina 5 = PDF 9»', 2);
      const sezB = h('details', null, h('summary', null, '✍️ B · leggo io i numeri (ancore)'),
        h('div.riga', null, pagPdf, h('button.chip', { type: 'button', 'aria-label': 'Mostra la pagina del PDF', onclick: () => { disegnaPagina(g, Number(pagPdf.value) || 1, tela, notaB); } }, '👁️ Mostra')),
        notaB, tela,
        h('div.riga', null, stampata, h('button.chip', { type: 'button', 'aria-label': 'Aggiungi ancora', onclick: () => {
          const p = Number(pagPdf.value), s = stampata.value.trim();
          if (!(p >= 1) || !s) { avviso('Scrivi la pagina del PDF e il numero stampato.'); return; }
          if (salva(r => MappaLibro.conAncore(r, { pdf: p, stampata: s }))) stampata.value = '';
        } }, '➕ Aggiungi ancora')),
        righeB, h('button.chip', { type: 'button', 'aria-label': 'Salva le ancore scritte', onclick: () => {
          const l: { stampata: string; pdf: number }[] = [];
          for (const t of righeB.value.split('\n')) {
            const m = /^\s*(?:pagina|pag\.?|p\.?)?\s*([0-9]+|[ivxlcdm]+)\s*=\s*(?:pdf\s*)?([0-9]+)\s*$/i.exec(t);
            if (m) l.push({ stampata: m[1], pdf: Number(m[2]) });
          }
          if (!l.length) { avviso('Nessuna riga «pagina N = PDF M» riconosciuta.'); return; }
          if (salva(r => l.reduce(MappaLibro.conAncore, r))) righeB.value = '';
        } }, '💾 Salva righe'), elencoAncore);
      // --- C indice ---
      const testoIndice = area('Incolla qui l’indice del libro (una voce per riga, con il numero di pagina)', 5);
      if ((rec.indice || []).length) (testoIndice as HTMLTextAreaElement).value = testoIndiceLibro(rec);   // 17/12: l'indice già mappato in Biblioteca, da correggere qui
      const notaC = h('p.piccolo.tenue', { 'aria-live': 'polite' }, rec.indice ? rec.indice.length + ' voci dell’indice salvate.' : '');
      const sezC = h('details', null, h('summary', null, '📑 C · indice del libro'), testoIndice,
        h('button.chip', { type: 'button', 'aria-label': 'Leggi l’indice', onclick: async () => {
          await caricaChunk('indice-libro.js', () => typeof IndiceArgomenti !== 'undefined');   // 04/12: stessa pulizia della Biblioteca (solo argomenti)
          const v = IndiceArgomenti.daTesto(testoIndice.value);
          if (!v.length) { notaC.textContent = 'Nessuna voce con numero di pagina riconosciuta.'; return; }
          if (salva(r => ({ ...r, indice: v }))) seSalvato(notaC, v.length + ' voci dell’indice salvate.');
        } }, '📑 Leggi indice'), notaC);
      // --- prova a 3 pagine ---
      const sezProva = h('div');
      const avviaProva = () => {
        sezProva.textContent = '';
        const camp = MappaPagine.campioneProva(rec!.mappa, 3, Date.now() % 997 + 1);
        if (!camp.length) { sezProva.appendChild(h('p.piccolo.tenue', null, 'Prima serve la corrispondenza delle pagine (misura, ancore o indice).')); return; }
        sezProva.appendChild(h('p.piccolo.tenue', null, 'Apri ogni pagina e correggi il numero se sul libro è diverso.'));
        const campi = camp.map(c => {
          const inp = h('input', { type: 'text', inputmode: 'numeric', value: String(c.stampata), 'aria-label': 'Numero stampato sulla pagina ' + c.pdf + ' del PDF' }) as HTMLInputElement;
          const t = h('canvas.pdf-tela', { hidden: true }) as HTMLCanvasElement, n = h('p.piccolo.tenue', { 'aria-live': 'polite' });
          sezProva.appendChild(h('div', null, h('div.riga', null, h('span', null, 'PDF ' + c.pdf + ': '), inp,
            h('button.chip', { type: 'button', 'aria-label': 'Mostra la pagina ' + c.pdf + ' del PDF', onclick: () => { disegnaPagina(g, c.pdf, t, n); } }, '👁️')), n, t));
          return { c, inp };
        });
        sezProva.appendChild(h('button.btn', { type: 'button', 'aria-label': 'Conferma la prova', onclick: () => {
          salva(r => MappaLibro.conProva(r, campi.map(x => ({ pdf: x.c.pdf, stampata: x.c.stampata, letta: x.inp.value })), ymd(new Date())));
          sezProva.textContent = '';
        } }, '✅ Conferma prova'));
      };
      const corpo = h('div', null, riga, sceltaFonte, sezB, sezC,
        h('button.chip', { type: 'button', 'aria-label': 'Prova la corrispondenza su 3 pagine', onclick: avviaProva }, '🧪 Prova a 3 pagine'), sezProva);
      foglio({ titolo: '📄 Pagine di ' + g.libro.nome, corpo, allaChiusura: () => {
        if (rec) { if (rec.lettura) g.libro.lettura = rec.lettura; g.libro.mappa = rec.mappa; }
        esito.textContent = descrivi(g);
      } });
    }
    /** Nomi scritti a mano o scelti da file → stesse categorie della ricerca su Drive. */
    function daIncollate(): ReturnType<typeof classifica> {
      const fs = incollate.value.split('\n').map(x => x.trim()).filter(Boolean).map((name, i) => ({ id: 'man-' + i, name, mimeType: '' }));
      return classifica(fs, gruppi.filter(g => g.usa).flatMap(g => g.libro.pdf));
    }
    function valori(): FontiSQ {
      // prima i nomi scritti a mano (il prompt ne cita 12 per tipo e conta gli altri), ognuno una volta sola
      const m = daIncollate(), nomi = (t: keyof typeof altri) => [...new Set([...m.altri[t], ...altri[t].filter(f => scelti.has(f.id))].map(f => f.name))];
      const libriMan: LibroMP[] = [...m.libri.entries()].map(([nome, files]) => daRecord({ nome, pdf: files.map(f => f.name) }));
      // le parti scritte a mano di un libro trovato su Drive si aggiungono alle sue, in ordine di pagina (prima sparivano)
      const { ugNome, segmentoDa } = MasterPrompt, mano = new Map([...m.libri].map(([n, f]) => [ugNome(n), f] as const)), libriDrv = gruppi.filter(g => g.usa).map(({ libro: l }) => {
        const pdf = [...new Map([...(mano.get(ugNome(l.nome)) || []).map(f => f.name), ...l.pdf].map(n => [ugNome(n), n] as const)).values()], seg = (n: string) => segmentoDa(n, pdf) || 0;   // due volte lo stesso nome: vale quello di Drive
        return pdf.length === l.pdf.length ? l : { ...l, pdf: pdf.sort((a, b) => seg(a) - seg(b)), segmenti: pdf.some(seg) };
      }), visti = new Set(libriDrv.map(l => ugNome(l.nome)));
      return { libri: [...libriDrv, ...libriMan.filter(l => !visti.has(ugNome(l.nome)))],
        slide: nomi('slide'), guide: nomi('guide'), indici: nomi('indici'), quiz: nomi('quiz'),
        vietati: [...altri.vietati, ...m.altri.vietati].map(f => f.name) };
    }
    const nomiNoti = () => [...gruppi.flatMap(g => g.files), ...altri.slide, ...altri.guide, ...altri.quiz, ...altri.indici, ...altri.vietati].map(f => f.name)
      .concat(incollate.value.split('\n').map(x => x.trim()).filter(Boolean));
    // il prompt cita 12 nomi per tipo (non i libri) e conta gli altri: si dice solo quando quelli scritti a mano sono di più
    const dodici = h('p.piccolo.tenue', { role: 'status' }), diciDodici = () => { const { slide, guide, indici, quiz } = daIncollate().altri; dodici.textContent = [slide, guide, indici, quiz].some(x => x.length > 12) ? 'L\'AI legge i primi 12 nomi di ogni tipo: metti in cima quelli che contano.' : ''; };
    incollate.addEventListener('input', diciDodici); diciDodici();
    const aMano = h('details', { open: (!Drive.pronto && !!iniziali) || undefined }, h('summary', null, '📎 Fonti senza Drive (nomi dei file da allegare all\'AI)'),
      h('p.piccolo.tenue', null, 'Scrivi un nome per riga o scegli i file: l\'app legge solo il nome, i file li alleghi tu alla chat dell\'AI.'), incollate, dodici, chipFile(daFile, 'Scegli i file'),
      h('p.piccolo.tenue', null, 'Misura le pagine di un libro dal dispositivo: l\'app legge i numeri di pagina del PDF qui (il file non viene salvato né inviato).'), chipFile(daPdf, 'Scegli i PDF')) as HTMLDetailsElement;
    const el = h('div.fonti', null,
      h('button.btn.neutro', { type: 'button', onclick: () => { cercaDrive(); } }, '🔎 Cerca materiale su Drive'), stato, elenco, aMano);
    return { el, valori, nomiNoti };
  }
  /** Regole del dossier di una materia/step (se lo step non ha risposte: tutta la materia) e controllo privacy. */
  function regoleDossier(nome: string, codice: string, stepV: string, nomiFile: string[], escl = escluseLette()): { d: DossierS | null; regole: string[]; problemi: string[] } {
    if (!nome) return { d: null, regole: [], problemi: [] };
    const dati = datiDossier(nome, codice), oggiY = ymd(new Date());
    const d0 = Dossier.calcola(dati, { materia: nome, step: stepV, oggi: oggiY });
    const d = d0.tentativi || !d0.step ? d0 : Dossier.calcola(dati, { materia: nome, oggi: oggiY });
    const regole = Dossier.regole(d, escl);
    return { d, regole, problemi: Dossier.controllaPrivacy(regole.join('\n'), { email: Privacy.accLocale(), dispositivo: Privacy.idDispositivo(), nomiFile }) };
  }

  return { raccoltaFonti, datiDossier, regoleDossier, idGiaUsati, copia, esclusi, salvaEsclusi, vietato };
})();
