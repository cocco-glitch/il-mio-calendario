// ============================================================
// 07-pianiai.ts — v0.55 (BP4) Interfaccia del Pianificatore Neuro-Algoritmico Ibrido.
// Collega il modulo puro Pianificatore (07-pianificatore.ts) a: Google Calendar `primary` (sola lettura, opt-in),
// Drive (PDF delle fonti), IA (catena «genera», 1 chiamata JSON ≤1800 token), statq (ipercorrezioni), IndexedDB.
// Opt-in puro: un piano 'ai_neuro' nasce solo da «✨ Crea Piano Intelligente»; gli altri piani non vengono toccati.
// v0.56 (BP5): intensità 1–5 + questionario 6+3 (6 domande locali, 3 dall'AI con 1 micro-call ≤600 token sulla catena
// «genera», fallback per archetipo a 0 token), avvisi dei guard-rail biologici, Burnout Circuit Breaker post-quiz (0 token).
// ============================================================

const PianiAI = (() => {
  const GIORNI = ['Dom', 'Lun', 'Mar', 'Mer', 'Gio', 'Ven', 'Sab'];
  const eAI = (p: any): p is PkPianoAI => !!p && p.origine === 'ai_neuro';
  const pianiAI = (): PkPianoAI[] => Studio.pkPiani().filter(eAI) as PkPianoAI[];

  function codiciMaterie(): string[] {
    const s = new Set<string>([...Stato.tutti<MateriaRec>('materia').map(m => m.codice), ...Studio.pkStep().flatMap(p => p.materie.map(m => m.m))]);
    return Array.from(s).filter(Boolean);
  }
  /** v0.58 (Q4): codice materia di un quiz creato in app (sk «qc-…»), dal campo materia del record qcreato. */
  function materiaDiSk(sk: string): string | undefined {
    if (/^[A-Z]+-\d/.test(sk || '')) return sk.split('-')[0];   // v0.58.3: schede importate da Drive («B-3.3.1-5»)
    if (!/^qc-/.test(sk || '')) return undefined;
    const r = Stato.prendi<QCreato>(sk); if (!r || r.deleted || !r.materia) return undefined;
    const n = (x: string) => String(x || '').trim().toLowerCase();
    return codiciMaterie().find(c => n(c) === n(r.materia) || n(nomeMateria(c)) === n(r.materia)) || r.materia;
  }
  /** I record statq con la materia dei quiz creati (materiaQ), per segnaliIper/monitoraAffaticamento. */
  const statqConMateria = (): Array<StatQ & { materiaQ?: string }> => Stato.tutti<StatQ>('statq').map(s => { const m = materiaDiSk(s.sk); return m ? { ...s, materiaQ: m } : s; });
  /** Minuti già occupati quel giorno dagli altri piani attivi (non AI): v.min se c'è, altrimenti 45 per voce. */
  function minutiAltriPiani(data: string): number {
    let tot = 0;
    for (const p of Studio.pianiAttivi()) {
      if (eAI(p)) continue;
      for (const g of p.giorni) for (const v of g.voci) if (!v.speciale && Studio.dataVoce(v, g, p.id) === data && !Studio.stepFatto(v.k, p)) tot += (v as any).min || 45;
    }
    return tot;
  }
  const idDaLink = (s: string) => { const m = /[-\w]{25,}/.exec(s); return m ? m[0] : ''; };

  function dipendenze(o: { usaAI: boolean; testoIndice?: string; unita?: UnitaAI[]; pid?: string; titolo?: string; materia?: string }): DipPianificatore {
    return {
      oggi: ymd(new Date()), adesso: new Date().toTimeString().slice(0, 5),
      occupato: (da, a) => GCal.occupatoPrimary(da, a),
      minutiAltriPiani, statq: statqConMateria, leggiFonte: id => Biblioteca.leggiFonte(id, false, undefined, undefined, o.materia),   // C1: chunk biblioteca.js, caricato prima di creaPiano
      ia: o.usaAI && !Dominio.senzaAI() ? (m, x) => IA.testo(m as any, 'genera', { maxOut: x.maxOut, archetipo: x.archetipo } as any).then(r => r.testo) : undefined,
      testoIndice: o.testoIndice, unita: o.unita, pid: o.pid, titolo: o.titolo,
      ritenzione: min => Ripassi.ritenzione(ymd(new Date()), min), intervallo: Ripassi.intervallo,   // v0.57 (A16): unica fonte
    };
  }

  function salvaPiano(p: PkPianoAI): boolean { p.aggiornato = new Date().toISOString(); return Studio.importa(p, false, true); }   // K-17

  // ---------- v0.56 (BP5): profilo biopsicologico (solo su questo dispositivo) ----------
  const CHIAVE_PROFILO = 'imc-profilo-bio';
  function profiloSalvato(): ProfiloBiopsicologico | null {
    try { const x = localStorage.getItem(CHIAVE_PROFILO); return x ? Pianificatore.normalizzaProfilo(JSON.parse(x)) : null; } catch (_) { return null; }
  }
  function salvaProfilo(p: ProfiloBiopsicologico): void { try { localStorage.setItem(CHIAVE_PROFILO, JSON.stringify(p)); } catch (_) { /* memoria piena o privata */ } }
  /** Micro-call del Blocco B: catena «genera» di 07-ia (ordine e fornitori definiti in 07-ia.ts), max_tokens 450. */
  const iaCalibrazione = (): DipPianificatore['ia'] => Dominio.senzaAI() ? undefined : (m, x) => IA.testo(m as any, 'genera', { maxOut: x.maxOut } as any).then(r => r.testo);

  // ---------- wizard «✨ Crea Piano Intelligente» ----------
  /** `dalLibro` (04/12): «Parto dall'indice del libro» apre questo wizard col libro della Biblioteca già scelto (prima creava un corso). */
  /** `dalLibro`: true = il libro più adatto della Biblioteca; un id = proprio quel libro (D, 06/12: «Crea piano» dalla scheda del libro). */
  function apri(dalLibro: boolean | string = false): void {
    const libri = Stato.tutti<LibroRec>('libro').filter(l => !l.deleted && ((l.pdf || []).some(p => p.id) || (l.indice || []).length)).sort((a, b) => (b.updatedAt || 0) - (a.updatedAt || 0));
    const l0 = typeof dalLibro === 'string' ? libri.find(l => l.id === dalLibro) : dalLibro ? libri.find(l => (l.indice || []).length) || libri[0] : undefined;
    const mats = codiciMaterie(), opz = mats.map(c => [c, nomeMateria(c)] as [string, string]);
    let m0 = mats[0] || '';
    if (l0 && l0.materia) { const c = mats.find(c => c === l0.materia || norm(nomeMateria(c)) === norm(l0.materia)); if (c) m0 = c; else opz.unshift([m0 = materiaPerNome(l0.materia), l0.materia]); }
    const materia = campoMateria(opz, m0, materiaPerNome);   // v0.58.6 (U4): mai un elenco vuoto
    const data = h('input', { type: 'date', value: ymd(piuGiorni(new Date(), 21)), min: ymd(piuGiorni(new Date(), 2)) }) as HTMLInputElement;
    const partenza = selettore([['da_zero', 'Da zero'], ['ripasso', 'Ripasso'], ['raffinamento', 'Raffinamento']], 'da_zero');
    const obiettivo = selettore([['1', '1 · Comprensione'], ['2', '2 · Elaborazione'], ['3', '3 · Applicazione'], ['4', '4 · Transfer']], '4');
    const giorni = [1, 2, 3, 4, 5, 6, 0].map(g => { const c = h('input', { type: 'checkbox', checked: g !== 0 }) as HTMLInputElement; (c as any)._g = g; return c; });
    const oraDa = h('input', { type: 'time', value: '15:00' }) as HTMLInputElement, oraA = h('input', { type: 'time', value: '19:00' }) as HTMLInputElement;
    // 04/12 (P1): il livello d'intensità si deduce dalle ore (il più basso che le contiene); si cambia in «Avanzate»
    const oreMax = h('input', { type: 'number', min: '0.5', max: '10', step: '0.5', value: '3', inputMode: 'decimal', 'aria-label': 'Ore al giorno', oninput: () => {
      const o = parseFloat(oreMax.value) || 3, l = Pianificatore.MATRICE_LIVELLI.find(c => o <= c.oreRealiMax); intensita.value = String(l ? l.livello : 3); avvisiBio(); } }) as HTMLInputElement;
    const primary = h('input', { type: 'checkbox', checked: !!imp().gcalLeggiPrimary }) as HTMLInputElement;
    const indice = h('textarea', { rows: 6, placeholder: 'Indice del libro (una riga per capitolo):\n1 Introduzione ..... 1\n2 La cellula ..... 15' }) as HTMLTextAreaElement;
    // 04/12 (intervento 4): un solo modo di scegliere il libro (menu Libro + «📚»); le fonti restano un dato interno
    const fonti = h('input', { type: 'hidden', placeholder: 'PDF dalla Biblioteca, o id/link Drive separati da virgola', oninput: () => {
      const ids = fonti.value.split(/[,\s]+/).filter(Boolean), dei = Stato.tutti<LibroRec>('libro').filter(l => !l.deleted && l.pdf.some(p => ids.includes(p.id!)));
      if (libro && dei.length === 1 && libri.some(l => l.id === dei[0].id)) libro.value = dei[0].id;
      esito.textContent = ids.length ? 'Fonti del piano: ' + (dei.map(l => l.nome).join(', ') || ids.length + ' PDF') + '.' : ''; } }) as HTMLInputElement;
    const scegliLibri = h('button.btn.neutro', { type: 'button', 'aria-label': 'Apri la Biblioteca per scegliere o aggiungere libri', onclick: async () => { await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined'); Biblioteca.apri(fonti, materia.value); } }, '📚');
    // 04/12: il libro porta il PDF dell'indice (indice salvato + mappa → pagine da–a del PDF); senza PDF, l'indice salvato come testo
    const usaLibro = (id: string) => { const l = libri.find(x => x.id === id); fonti.value = indice.value = ''; if (!l) return;
      const pdf = (l.pdf || []).map(p => p.id!).filter(Boolean), ids = l.indicePdf ? [l.indicePdf] : pdf.length === 1 ? pdf : [];
      if (!ids.length && (l.indice || []).length) indice.value = l.indice!.map(v => v.capitolo + ' ..... ' + v.pagina).join('\n');
      else fonti.value = (ids.length ? ids : pdf).join(', '); };
    const libro = libri.length ? selettore([['', 'Nessuno'] as [string, string]].concat(libri.map(l => [l.id, l.nome] as [string, string])), l0 ? l0.id : '', function () { usaLibro(this.value); }) : null;
    if (libro) libro.setAttribute('aria-label', 'Libro della Biblioteca del piano');
    if (l0) usaLibro(l0.id);
    // A2: quanto scendere nell'indice per fare le unità (predefinito: tutte le voci più fini)
    const profondita = selettore([['', 'Tutte le voci (più fini)'], ['1', 'Solo capitoli'], ['2', 'Capitoli e paragrafi'], ['3', 'Fino ai sottoparagrafi']], '');
    profondita.setAttribute('aria-label', 'Profondità dell’indice');
    // A3: programma d'esame o syllabus in qualsiasi forma; abbinato all'indice senza AI, taglia le unità fuori programma
    const programma = h('textarea', { rows: 2, 'aria-label': 'Programma d’esame o syllabus', placeholder: 'Programma d’esame o syllabus (facoltativo): incollalo qui' }) as HTMLTextAreaElement;
    const senza = Dominio.senzaAI();
    const usaAI = h('input', { type: 'checkbox', checked: !senza, disabled: senza }) as HTMLInputElement;
    const esito = h('div.tenue.piccolo');
    // v0.56 (BP5): questionario 6+3 · v0.60 «Taglio»: intensità a 3 livelli (Leggero, Standard, Intensivo)
    const intensita = selettore(Pianificatore.MATRICE_LIVELLI.map(c => [String(c.livello), c.livello + ' · ' + c.nome + ' (' + c.oreRealiMin + '–' + c.oreRealiMax + ' h)'] as [string, string]), '2', function () {
      oreMax.value = String(Pianificatore.configLivello(+this.value).oreRealiMax); avvisiBio();
    });
    const prof0 = profiloSalvato() || Pianificatore.normalizzaProfilo({});
    const campiBio = Pianificatore.DOMANDE_UNIVERSALI.map(d => ({ d, s: selettore(d.opzioni, String((prof0 as any)[d.campo]), () => avvisiBio()) }));
    const profilo = (): ProfiloBiopsicologico => Pianificatore.normalizzaProfilo(Object.fromEntries(campiBio.map(x => [x.d.campo, x.s.value])));
    const boxAvvisi = h('div.tenue.piccolo');
    function avvisiBio(): void {
      const g = Pianificatore.applicaGuardRailBiologici(+intensita.value, profilo());
      boxAvvisi.textContent = (g.livello !== g.richiesto ? '🛡 Livello ' + g.richiesto + ' → ' + g.livello + '. ' : '') + g.avvisi.join(' ');
    }
    let domandeB: DomandaCalibrazione[] = [], scelteB: HTMLSelectElement[] = [];
    const boxB = h('div');
    const calibra = <HTMLButtonElement>h('button.btn.neutro', { onclick: async () => {
      const m = materia.value; if (!m) { avviso('Scrivi il nome della materia.'); return; }
      calibra.disabled = true; boxB.textContent = 'Preparo 3 domande sulla materia…';
      try {
        let testo = indice.value;
        const ids = fonti.value.split(/[,\s]+/).map(idDaLink).filter(Boolean);
        if (!testo.trim() && ids.length) { try { await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined'); const f = await Biblioteca.leggiFonte(ids[0]); if (f) testo = f.pagine.join('\n'); } catch (_) { /* fonte illeggibile */ } }
        const seg = Pianificatore.segnaliIper(statqConMateria(), m);
        const r = await Pianificatore.generaDomandeCalibrazione({ materia: nomeMateria(m), archetipo: Dominio.archetipoMateria(m), keyword: Pianificatore.paroleChiaveBM25(testo, 8), errori: seg.topErrori.slice(0, 3) }, usaAI.checked ? iaCalibrazione() : undefined);
        domandeB = r.domande; svuota(boxB);
        scelteB = r.domande.map(d => selettore([['', '—'] as [string, string]].concat(d.opzioni.map((o, i) => [String(i), o.testo] as [string, string])), ''));
        r.domande.forEach((d, i) => boxB.append(riga(d.testo, scelteB[i])));
        boxB.append(h('div.tenue.piccolo', null, r.fonte === 'ai' ? '~' + r.tokenStimati + ' tok · 1 chiamata (≤600).' : 'Domande pronte per l\'archetipo · 0 token' + (r.errore ? ' (AI non disponibile: ' + r.errore + ')' : '') + '.'));
      } finally { calibra.disabled = false; }
    } }, '🎯 3 domande sulla materia');

    let giorniFinale: number | null = null;
    const vincoli = (): VincoliPianoAI => {
      const m = materia.value;
      return {
        materiaCodice: m, archetipo: Dominio.archetipoMateria(m), sorgentiDriveIds: fonti.value.split(/[,\s]+/).map(idDaLink).filter(Boolean),
        dataTarget: data.value, livelloPartenza: partenza.value as LivelloPartenzaAI, livelloObiettivo: (+obiettivo.value || 4) as 1 | 2 | 3 | 4,
        finestreSettimanali: giorni.filter(c => c.checked).map(c => ({ giornoSettimana: (c as any)._g, oraInizio: oraDa.value || '15:00', oraFine: oraA.value || '19:00' })),
        maxOreGiorno: parseFloat(oreMax.value) || 3, ...(giorniFinale != null ? { giorniFinale } : {}),
        ...(profondita.value ? { profonditaIndice: +profondita.value as 1 | 2 | 3 } : {}),
        ...(programma.value.trim() ? { programma: programma.value.trim().slice(0, 20000) } : {}),
      };
    };
    /** v0.56: vincoli + intensità dopo i guard-rail, profilo e pesi (Blocco A + B); ore/giorno mai oltre il livello. */
    const vincoliBP5 = (): VincoliPianoAI => {
      const v = vincoli(), p = profilo();
      let l = +intensita.value; while (l < 3 && v.maxOreGiorno > Pianificatore.configLivello(l).oreRealiMax) l++;   // 03/12: le ore chieste alzano il livello
      const g = Pianificatore.applicaGuardRailBiologici(l, p), cap = Pianificatore.configLivello(g.livello).oreRealiMax;
      if (v.maxOreGiorno > cap) avviso('🛡 Ore/giorno ridotte a ' + cap + ' h: tetto del livello ' + g.livello + '. ' + g.avvisi.join(' '), 8000);
      salvaProfilo(p);
      v.livelloIntensita = g.livello; v.profiloBio = p;
      v.pesi = Pianificatore.applicaRisposte(Pianificatore.pesiIniziali(p), domandeB, scelteB.map(s => s.value === '' ? null : +s.value));
      v.maxOreGiorno = Math.min(v.maxOreGiorno, cap);
      return v;
    };
    const mostraRimedi = (f: FattibilitaAI) => {
      svuota(esito);
      esito.append(h('div', null, '⛔ Piano critico: servono ' + f.oreNecessarie + ' h, disponibili ' + f.oreDisponibili + ' h. Nessuna chiamata AI fatta.'));
      for (const r of f.rimedi) esito.append(h('button.btn.neutro', { onclick: () => {
        if (r.livelloObiettivo) obiettivo.value = String(r.livelloObiettivo);
        if (r.minutiExtra) oreMax.value = String(Math.min(10, (parseFloat(oreMax.value) || 3) + r.minutiExtra / 60));
        if (r.nuovaData) data.value = r.nuovaData;
        if (r.giorniFinale != null) giorniFinale = r.giorniFinale;   // blocco 6: emergenza solo su conferma (questo tocco)
        avviso('Rimedio applicato: premi di nuovo «Crea».');
      } }, r.testo));
    };
    let inCorso = false;
    const crea = async (sh: { chiudi: () => void }) => {
      if (inCorso) return; inCorso = true;
      try {
        const v = vincoliBP5();
        if (!v.materiaCodice || !v.dataTarget || !v.finestreSettimanali.length) { avviso(!v.materiaCodice ? 'Scrivi il nome della materia.' : 'Scegli la data e almeno un giorno.'); return; }
        if (!!imp().gcalLeggiPrimary !== primary.checked) {
          const i = imp(), attiva = primary.checked; i.gcalLeggiPrimary = attiva || undefined; Stato.salva(i);
          // v0.56.1: opt-in → consenso incrementale subito (prima del calcolo); se negato si torna indietro, così il rinnovo
          // silenzioso del token Drive non chiede mai uno scope non concesso.
          // U-047 (R16): senza Google collegato l'opzione non può funzionare: lo dico e non la tengo accesa (prima: ignorata in silenzio)
          if (attiva && !Drive.collegato) { i.gcalLeggiPrimary = undefined; Stato.salva(i); primary.checked = false; avviso('Per leggere Google Calendar collega prima Google (Altro › Dati e backup): per ora il piano non ne terrà conto.', 7000); }
          else if (attiva && !(await Drive.ampliaPermessi())) {
            i.gcalLeggiPrimary = undefined; Stato.salva(i); primary.checked = false;
            avviso('Accesso in lettura a Google Calendar non concesso: il piano non terrà conto di «primary».', 6000);
          }
        }
        esito.textContent = 'Calcolo la fattibilità (0 token)…';
        await caricaChunk('piano-mappa.js', () => typeof MappaPiano !== 'undefined'); await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined');
        if (v.programma) await caricaChunk('piano-programma.js', () => typeof ProgrammaPiano !== 'undefined');
        const r = await Pianificatore.creaPiano(v, dipendenze({ usaAI: usaAI.checked, testoIndice: indice.value, materia: nomeMateria(v.materiaCodice), titolo: '🧠 ' + nomeMateria(v.materiaCodice) + ' entro ' + v.dataTarget }));
        if (!r.piano) { if (r.fatt.stato === 'critico') mostraRimedi(r.fatt); else {
          // v0.58.6 (U4): materia nuova senza argomenti → niente vicolo cieco: apro «Avanzate» sul campo indice
          esito.textContent = 'Per questa materia mi serve l’indice: incollalo qui sotto, un capitolo per riga, e tocca di nuovo Crea.';
          const av = indice.closest('details') as HTMLDetailsElement | null; if (av) av.open = true;
          indice.focus(); indice.scrollIntoView({ block: 'center' });
        } return; }
        // Blocco 7: doppioni e argomenti mancanti della mappa AI (solo avvisi, 0 token; con l'indice locale le unità SONO le voci)
        if (r.fonte === 'ai' && r.struttura) {
          try { await caricaMotoreStudio(); const c = Copertura.analizza(r.piano.unita, r.struttura, { radice: Locale.radice, espandi: Locale.espandi }); if (c.avvisi.length) r.piano.avvisiCopertura = c.avvisi; }
          catch (e) { console.warn('Copertura non calcolata:', e); }
        }
        salvaPiano(r.piano);
        void adatta(A => A.annuncia(r));
        // 04/12 (simulazione studente): come il generatore classico, si apre il piano appena creato
        sh.chiudi(); UI.studioVista = 'piano'; UI.studioPiano = r.piano.id; vai('studio');
      } catch (e) { esito.textContent = 'Piano non creato: ' + IA.leggibile(e) + '.'; }
      finally { inCorso = false; }
    };
    const stima = h('div.tenue.piccolo', null, senza ? 'Modalità 100% senza AI: mappa dall\'indice locale, 0 token.' : 'Con l\'AI: ~3.200 tok per blocco · 1–3 chiamate (catena genera). L\'indice resta la mappa; se l\'AI fallisce: indice locale, 0 token.');
    const sh = foglio({ titolo: '✨ Crea Piano Intelligente', etichettaSalva: 'Crea',
      corpo: h('div.modulo', null,
        // 04/12 (P1): 6 campi in vista: fonte (libro o indice), programma, materia, data, ore, giorni; l'intensità segue le ore
        h('div.gruppo.pai-base', null, libro ? riga('Libro', h('span', { style: { display: 'flex', gap: '6px' } }, libro, scegliLibri)) : h('div', null, indice, h('div.bottoni', null, h('button.btn.neutro', { type: 'button', onclick: () => scegliLibri.click() }, '📚 Aggiungi un libro'))), programma, riga('Materia', materia.el), riga('Data esame', data), riga('Ore al giorno', oreMax),
          riga('Giorni', h('span', null, ...giorni.map(c => h('label', { style: { marginRight: '6px' } }, c, GIORNI[(c as any)._g])))), boxAvvisi),
        h('details.pai-avanzate', null, h('summary', null, 'Avanzate (facoltative)'),
          h('div.gruppo', null, riga('Intensità', intensita), riga('Partenza', partenza), riga('Obiettivo', obiettivo)),
          h('div.gruppo', null, riga('Dalle', oraDa), riga('Alle', oraA),
            riga('Leggi Google Calendar', h('label', null, primary, ' impegni di «primary» (solo lettura)'))),
          h('div.gruppo', null, h('div.tenue.piccolo', null, 'Questionario facoltativo: affina intensità e pesi.'), ...campiBio.map(x => riga(x.d.testo, x.s))),
          h('div.gruppo', null, calibra, boxB),
          libro ? indice : null, fonti, riga('Unità dall’indice', profondita), 
          h('label', null, usaAI, ' Mappa gli argomenti con l\'AI'), stima),
        esito,
        h('div.tenue.piccolo', null, 'Prima si calcola la fattibilità senza AI; se il piano è critico ti propongo 3 rimedi e non spendo token.')),
      salva: () => { crea(sh); return false; } });
    // 04/12: «dall'indice del libro» senza libri nella Biblioteca → campo indice aperto, niente vicolo cieco
    if (dalLibro && !l0) { const av = indice.closest('details') as HTMLDetailsElement | null; if (av) av.open = true; esito.textContent = 'Nessun libro nella Biblioteca: incolla l’indice qui sotto o aggiungi il libro con 📚 Biblioteca.'; }
    avvisiBio();
  }

  // ---------- hook post-quiz (Stadio 5, 0 token) ----------
  /** v0.57.1 (Q3): restituisce una funzione che rimette i piani com'erano prima dell'anticipo («Annulla» del quiz). */
  function dopoQuiz(sk: string, caso: string): () => void {
    const oggi = ymd(new Date()), prima: PkPianoAI[] = [];
    for (const p of pianiAI()) {
      if (Studio.nascosto(p.id)) continue;
      const copia = JSON.parse(JSON.stringify(p)) as PkPianoAI;
      const r = Pianificatore.hookIpercorrezione(p, { oggi, sk, caso, materia: materiaDiSk(sk) });
      if (!r) continue;
      salvaPiano(r.piano); prima.push(copia);
      avviso('🧠 ' + (caso === 'illusione_competenza' ? 'Illusione di competenza' : 'Risposta fortunata') + ': anticipo l\'applicazione dal ' + r.da.slice(8, 10) + '/' + r.da.slice(5, 7) + ' al ' + r.a.slice(8, 10) + '/' + r.a.slice(5, 7) + '.', 6000);
    }
    return () => { for (const p of prima) salvaPiano(p); };
  }

  // ---------- v0.56 (BP5 §4.2): Burnout Circuit Breaker, 0 token ----------
  /** Dopo un errore nel quiz (e all'apertura dei piani): chiude i de-load scaduti e, se la fatica scatta, attiva il de-load 48 h. */
  function controllaFatica(): () => void {
    const oggi = ymd(new Date()), prima = new Map<string, PkPianoAI>(); let stats: any[] | null = null;
    for (const p0 of pianiAI()) {
      let p: PkPianoAI = p0;
      const agg = Pianificatore.aggiornaDeload(p, oggi);
      if (agg) { prima.set(p0.id, JSON.parse(JSON.stringify(p0))); salvaPiano(agg); p = agg; if (!agg.deload!.attivo) avviso('🌱 De-load finito: torno al livello ' + agg.livelloIntensita + '.', 5000); }
      if (!p.livelloIntensita || Studio.nascosto(p.id) || (p.deload && p.deload.attivo)) continue;
      stats = stats || statqConMateria();
      const f = Pianificatore.monitoraAffaticamento(stats, { oggi, materia: p.vincoliAI.materiaCodice });
      if (!f.trigger) continue;
      const d = Pianificatore.attivaDeload(p, { oggi, motivo: f.condA ? 'errori +' + Math.round((f.tasso2g - f.mediaStorica) * 100) + '% in 2 giorni' : 'ipercorrezioni ×2 in 48 h' });
      if (!d) continue;
      if (!prima.has(p0.id)) prima.set(p0.id, JSON.parse(JSON.stringify(p0))); salvaPiano(d);
      avviso('🛌 Circuit breaker: ' + d.deload!.motivo + '. Per 48 h livello ' + d.deload!.livelloRidotto + ': solo ripasso FSRS leggero + Wakeful Rest.', 9000);
    }
    return () => { prima.forEach(p => salvaPiano(p)); };
  }

  // ---------- azioni sul piano ----------
  /** 03/12: ore/livello, ricalcolo e timer → piano stanno nel chunk piano-adatta.js. */
  const adatta = (f: (A: typeof AdattaPiano) => void) => caricaChunk('piano-adatta.js', () => typeof AdattaPiano !== 'undefined').then(() => f(AdattaPiano), e => avviso(String(e)));
  function bottoni(p?: PkPiano): HTMLElement | null {
    if (!eAI(p)) return null;   // v0.57: si crea da «＋ Crea piano» (scegliPiano), qui solo le azioni del piano
    const nas = Studio.nascosto(p.id);
    const dl = p.deload && p.deload.attivo ? p.deload : null;
    // 05/12 (simulazione studente, intervento 2): erano fino a 7 pulsanti allo stesso livello (regola ⭐ dei menu: > 5 → tendina).
    // In vista resta l'azione che serve per l'esame, «Prepara i quiz dell'esame» (tutte le unità in programma già spuntate);
    // avvisi, programma, pausa, ore, ricalcolo ed eliminazione vanno nel menu «⋯ Altre azioni del piano» (aiuto «pianoaltro»).
    const cop = p.avvisiCopertura && p.avvisiCopertura.length ? p.avvisiCopertura.length : 0;
    return h('span', null,
      p.livelloIntensita ? h('span.tenue.piccolo', { title: (p.avvisiBio || []).join(' ') }, dl ? ' 🛌 De-load fino al ' + dl.fino.slice(8, 10) + '/' + dl.fino.slice(5, 7) + ' (L' + dl.livelloRidotto + ' → L' + dl.livelloTarget + ') ' : ' L' + p.livelloIntensita + ' ') : null,
      h('button.btn', { 'aria-label': 'Prepara i quiz dell’esame', title: 'Genera i quiz di tutte le unità del piano, in ordine di calendario', onclick: () => conStrumentiQuiz(() => CodaQuizUI.apri({ pianoId: p.id, tutte: true })) }, '🧩 Prepara i quiz dell’esame'),
      tendina('⋯', () => [
        cop ? { testo: '🕳 ' + cop + ' avvisi di copertura', azione: () => adatta(A => A.copertura(p)) } : null,
        p.programma && p.programma.applicato ? { testo: '📋 Programma d’esame', azione: () => adatta(A => A.programma(p)) } : null,
        { testo: nas ? '▶ Riprendi il piano' : '⏸ Pausa del piano', azione: () => { Studio.nascondiPiano(p.id, !nas); disegna(); } },
        { testo: '⚙ Ore e livello', azione: () => adatta(A => A.modifica(p)) },
        { testo: '↻ Ricalcola da oggi', azione: () => adatta(A => void A.ricalcola(p)) },
        { testo: '🗑 Elimina il piano', pericolo: true, azione: () => adatta(A => void A.elimina(p)) }], 'Altre azioni del piano'));
  }

  return { apri, dopoQuiz, controllaFatica, bottoni, minutiAltriPiani, eAI, dipendenze, salvaPiano, adatta };
})();
