// 07-pianocrea.ts — 08/12 (peso di app.js, margine sceso a 28 B dopo U-019/U-187): il wizard «✨ Crea Piano Intelligente»
// esce da app.js nel chunk piano-crea.js, caricato al primo tocco da PianiAI.apri. Codice invariato: cambiano solo i nomi
// interni di PianiAI, ora letti dall'oggetto (PianiAI.dipendenze, PianiAI.salvaPiano, ...).

const PianoCrea = (() => {
  const GIORNI = ['Dom', 'Lun', 'Mar', 'Mer', 'Gio', 'Ven', 'Sab'];
  const idDaLink = (s: string) => { const m = /[-\w]{25,}/.exec(s); return m ? m[0] : ''; };

  // ---------- wizard «✨ Crea Piano Intelligente» ----------
  /** `dalLibro` (04/12): «Parto dall'indice del libro» apre questo wizard col libro della Biblioteca già scelto (prima creava un corso). */
  /** `dalLibro`: true = il libro più adatto della Biblioteca; un id = proprio quel libro (D, 06/12: «Crea piano» dalla scheda del libro). */
  /** 14/12: il wizard usa la config unica delle intensità (AdattaPiano.configPer/guardia, chunk piano-adatta.js): si apre a chunk caricato. */
  function apri(dalLibro: boolean | string = false): void { void PianiAI.adatta(A => apri0(A, dalLibro)); }
  function apri0(A: typeof AdattaPiano, dalLibro: boolean | string): void {
    const tutti = () => libriScelta({ serve: 'uno' }), libri = tutti();   // U-052 (R10): l'unica sorgente dei libri
    const l0 = typeof dalLibro === 'string' ? libri.find(l => l.id === dalLibro) : dalLibro ? libri.find(l => (l.indice || []).length) || libri[0] : undefined;
    // K-08: una materia nuova ha il suo codice subito, ma il record nasce solo col piano salvato (prima: all'apertura e a ogni tentativo)
    const nomi = new Map<string, string>(), perNome = (nome: string) => { const c = materiaPerNome(nome, false); if (c && !Stato.prendi('mat-' + c)) nomi.set(c, nome.trim()); return c; };
    // U-035 M (R10): la sorgente unica (anche le materie dei libri); senza un libro di partenza «Scegli la materia…» (prima la prima, in silenzio)
    const l0m = l0 && l0.materia || '', opz = materieScelta(l0m);
    const materia = campoMateria(opz, l0m, perNome, true);   // v0.58.6 (U4): mai un elenco vuoto
    const data = h('input', { type: 'date', value: ymd(piuGiorni(new Date(), 21)), min: ymd(piuGiorni(new Date(), 2)) }) as HTMLInputElement;
    const partenza = selettore([['da_zero', 'Da zero'], ['ripasso', 'Ripasso'], ['raffinamento', 'Raffinamento']], 'da_zero');
    const obiettivo = selettore([['1', '1 · Comprensione'], ['2', '2 · Elaborazione'], ['3', '3 · Applicazione'], ['4', '4 · Transfer']], '4');
    const giorni = [1, 2, 3, 4, 5, 6, 0].map(g => { const c = h('input', { type: 'checkbox', checked: g !== 0 }) as HTMLInputElement; (c as any)._g = g; return c; });
    const oraDa = h('input', { type: 'time', value: '15:00' }) as HTMLInputElement, oraA = h('input', { type: 'time', value: '19:00' }) as HTMLInputElement;
    const sera = PianiAI.sceltaSera(oraA, false);   // U-186: limite serale detto sotto «Alle»
    // 04/12 (P1): il livello d'intensità si deduce dalle ore (il più basso che le contiene); si cambia in «Avanzate»
    const oreMax = h('input', { type: 'number', min: '0.5', max: '10', step: '0.5', value: '3', inputMode: 'decimal', 'aria-label': 'Ore al giorno', oninput: () => {
      const o = parseFloat(oreMax.value) || 3, l = Pianificatore.MATRICE_LIVELLI.find(c => o <= c.oreRealiMax); if (intensita.value !== '4') intensita.value = String(l ? l.livello : 3); avvisiBio(); } }) as HTMLInputElement;
    const primary = h('input', { type: 'checkbox', checked: !!imp().gcalLeggiPrimary }) as HTMLInputElement;
    const indice = h('textarea', { rows: 6, placeholder: 'Indice del libro (una riga per capitolo):\n1 Introduzione ..... 1\n2 La cellula ..... 15' }) as HTMLTextAreaElement;
    // 04/12 (intervento 4): un solo modo di scegliere il libro (menu Libro + «📚»); le fonti restano un dato interno
    const fonti = h('input', { type: 'hidden', placeholder: 'PDF dalla Biblioteca, o id/link Drive separati da virgola', oninput: () => {
      const ids = fonti.value.split(/[,\s]+/).filter(Boolean), dei = Stato.tutti<LibroRec>('libro').filter(l => !l.deleted && l.pdf.some(p => ids.includes(p.id!)));
      if (libro && dei.length === 1 && tutti().some(l => l.id === dei[0].id)) libro.value = dei[0].id;
      esito.textContent = ids.length ? 'Fonti del piano: ' + (dei.map(l => l.nome).join(', ') || ids.length + ' PDF') + '.' : ''; } }) as HTMLInputElement;
    const scegliLibri = h('button.btn.neutro', { type: 'button', 'aria-label': 'Apri la Biblioteca per scegliere o aggiungere libri', onclick: async () => { await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined'); Biblioteca.apri(fonti, materia.value); } }, '📚');
    // 04/12: il libro porta il PDF dell'indice (indice salvato + mappa → pagine da–a del PDF); senza PDF, l'indice salvato come testo
    const usaLibro = (id: string) => { const l = tutti().find(x => x.id === id); fonti.value = indice.value = ''; if (!l) return;
      const pdf = (l.pdf || []).map(p => p.id!).filter(Boolean), ids = l.indicePdf ? [l.indicePdf] : pdf.length === 1 ? pdf : [];
      if (!ids.length && (l.indice || []).length) indice.value = testoIndiceLibro(l);
      else fonti.value = (ids.length ? ids : pdf).join(', '); };
    const usaMappato = () => { const l = libroMappato(libro ? libro.value : '', materia.value); if (!l) return; if (libro) libro.value = l.id; return indice.value = testoIndiceLibro(l); };
    // U-052 (R10): l'unico selettore dei libri (gruppi per materia, «＋ Aggiungi un libro…»)
    const libro = libri.length ? campoLibro(tutti, l0 ? l0.id : '', { vuota: 'Nessuno', etichetta: 'Libro della Biblioteca del piano', materia: () => materia.value }) : null;
    if (libro) libro.addEventListener('change', () => usaLibro(libro.value));
    if (l0) usaLibro(l0.id);
    // A2: quanto scendere nell'indice per fare le unità (predefinito: tutte le voci più fini)
    const profondita = selettore([['', 'Tutte le voci (più fini)'], ['1', 'Solo capitoli'], ['2', 'Capitoli e paragrafi'], ['3', 'Fino ai sottoparagrafi']], '');
    profondita.setAttribute('aria-label', 'Profondità dell’indice');
    // A3: programma d'esame o syllabus in qualsiasi forma; abbinato all'indice senza AI, taglia le unità fuori programma
    const programma = h('textarea', { rows: 2, 'aria-label': 'Programma d’esame o syllabus', placeholder: 'Programma d’esame o syllabus (facoltativo): incollalo qui' }) as HTMLTextAreaElement;
    const senza = Dominio.senzaAI();
    const sommAI = h('summary'), scriviAI = () => { sommAI.textContent = 'Indice e AI · ' + (usaAI.checked ? 'mappa con l’AI' : 'senza AI'); };
    const usaAI = h('input', { type: 'checkbox', checked: !senza, disabled: senza, onchange: () => scriviAI() }) as HTMLInputElement;
    scriviAI();
    const esito = h('div.tenue.piccolo');
    // v0.56 (BP5) · D19: profilo a schede (chunk profilo-studio.js) · v0.60 «Taglio»: intensità a 3 livelli (Leggero, Standard, Intensivo)
    // 14/12: «4 · Personalizzata»: le ore le sceglie l'utente (fino a 14) e non cambiano più il livello
    const intensita = selettore(Pianificatore.MATRICE_LIVELLI.map(c => [String(c.livello), c.livello + ' · ' + c.nome + ' (' + c.oreRealiMin + '–' + c.oreRealiMax + ' h)'] as [string, string]).concat([A.PERS_VOCE]), '2', function () {
      oreMax.max = this.value === '4' ? '14' : '10'; oreMax.value = String(A.configPer(+this.value, parseFloat(oreMax.value)).oreRealiMax); avvisiBio();
    });
    // D19 (06/12): il profilo non sta più qui come 6 selettori: una riga con «Modifica»; al primo «Crea» si apre il questionario a schede
    const profilo = (): ProfiloBiopsicologico => PianiAI.profiloSalvato() || Pianificatore.normalizzaProfilo({});
    const boxAvvisi = h('div.tenue.piccolo'), rigaProfilo = h('div.prof-riga');
    function avvisiBio(): void {
      const o = parseFloat(oreMax.value) || 3, g = A.guardia(+intensita.value, o, profilo());
      boxAvvisi.textContent = (g.livello !== g.richiesto ? '🛡 Livello ' + g.richiesto + ' → ' + g.livello + '. ' : '') + g.avvisi.join(' ')
        + (intensita.value !== '4' && o > 7 ? ' Oltre 7 h al giorno il piano si ferma a 7: per tenere le tue ore scegli «4 · Personalizzata» in Avanzate.' : '');
      const p = PianiAI.profiloSalvato(); svuota(rigaProfilo);
      rigaProfilo.append(h('span.prof-riga-testo', null, p ? h('b', null, 'Profilo: ') : null, p ? Pianificatore.descriviProfilo(p) : 'Profilo di studio: te lo chiedo prima di creare il piano (7 tocchi, 1 minuto).'),
        h('button.btn-testo', { type: 'button', onclick: () => void PianiAI.chiediProfilo().then(avvisiBio) }, p ? 'Modifica' : 'Compila ora'));
    }

    let giorniFinale: number | null = null;
    const vincoli = (): VincoliPianoAI => {
      const m = codiceMateria(materia.value, perNome);   // U-035 M: una materia del libro scritta per nome diventa un codice
      return {
        materiaCodice: m, archetipo: Dominio.archetipoMateria(m), sorgentiDriveIds: fonti.value.split(/[,\s]+/).map(idDaLink).filter(Boolean),
        dataTarget: data.value, livelloPartenza: partenza.value as LivelloPartenzaAI, livelloObiettivo: (+obiettivo.value || 4) as 1 | 2 | 3 | 4,
        finestreSettimanali: giorni.filter(c => c.checked).map(c => ({ giornoSettimana: (c as any)._g, oraInizio: oraDa.value || '15:00', oraFine: oraA.value || '19:00' })),
        maxOreGiorno: parseFloat(oreMax.value) || 3, ...(giorniFinale != null ? { giorniFinale } : {}),
        ...(profondita.value ? { profonditaIndice: +profondita.value as 1 | 2 | 3 } : {}),
        ...(programma.value.trim() ? { programma: programma.value.trim().slice(0, 20000) } : {}),
        ...(sera.limite() ? { limiteSera: sera.limite() } : {}),
      };
    };
    /** v0.56: vincoli + intensità dopo i guard-rail e il profilo (D19); ore/giorno mai oltre il livello. */
    const vincoliBP5 = (): VincoliPianoAI => {
      const v = vincoli(), p = profilo(), pers = intensita.value === '4';
      let l = +intensita.value; if (!pers) while (l < 3 && v.maxOreGiorno > Pianificatore.configLivello(l).oreRealiMax) l++;   // 03/12: le ore chieste alzano il livello (14/12: non con la Personalizzata)
      const g = A.guardia(l, v.maxOreGiorno, p), cap = A.configPer(pers ? 4 : g.livello, v.maxOreGiorno).oreRealiMax;
      if (v.maxOreGiorno > cap && !pers) avviso('🛡 Ore/giorno ridotte a ' + cap + ' h: tetto del livello ' + g.livello + '. Per tenerle scegli «4 · Personalizzata» in Avanzate. ' + g.avvisi.join(' '), 8000);
      v.livelloIntensita = g.livello; v.profiloBio = p;
      v.maxOreGiorno = pers ? cap : Math.min(v.maxOreGiorno, cap);   // Personalizzata: le ore scelte (0,5–14), mai tagliate
      if (pers) v.personalizzata = true;
      return v;
    };
    const mostraRimedi = (f: FattibilitaAI) => {
      svuota(esito);
      esito.append(h('div', null, '⛔ Piano critico: servono ' + f.oreNecessarie + ' h, disponibili ' + f.oreDisponibili + ' h. Nessuna chiamata AI fatta.' +
        (f.taglioSera ? ' Le finestre arrivano alle ' + f.taglioSera + ', ma il piano si ferma alle 21:30.' : '')));
      for (const r of f.rimedi) esito.append(h('button.btn.neutro', { onclick: () => {
        if (r.livelloObiettivo) obiettivo.value = String(r.livelloObiettivo);
        // U-186: valori già calcolati sulla capacità vera (prima +minuti alle sole ore: con il tetto nelle finestre, ciclo senza uscita)
        if (r.maxOreGiorno) { oreMax.value = String(r.maxOreGiorno); oreMax.dispatchEvent(new Event('input')); }
        if (r.finestre && r.finestre[0]) { oraDa.value = r.finestre[0].oraInizio; oraA.value = r.finestre[0].oraFine; oraA.dispatchEvent(new Event('input')); }
        if (r.limiteSera) sera.accendi();
        if (r.nuovaData) data.value = r.nuovaData;
        if (r.giorniFinale != null) giorniFinale = r.giorniFinale;   // blocco 6: emergenza solo su conferma (questo tocco)
        avviso('Rimedio applicato: premi di nuovo «Crea».');
      } }, r.testo));
    };
    let inCorso = false;
    const crea = async (sh: { chiudi: () => void }) => {
      if (inCorso) return; inCorso = true;
      try {
        const v0 = vincoli();
        if (!v0.materiaCodice || !v0.dataTarget || !v0.finestreSettimanali.length) { avviso(!v0.materiaCodice ? 'Scegli la materia del piano (o scrivine una nuova).' : 'Scegli la data e almeno un giorno.'); return; }
        // D19: la prima volta il questionario a schede si apre prima del piano, dopo i controlli dei campi (chiuso senza salvare → niente piano)
        if (!PianiAI.profiloSalvato() && !(await PianiAI.chiediProfilo(true))) { esito.textContent = 'Piano non creato: compila il profilo o tocca «Salta» nel questionario.'; return; }
        avvisiBio();
        const v = vincoliBP5();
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
        await Studio.pronto();   // i piani del sito occupano minuti: senza, appena avviata l'app il piano nasceva diverso dal primo «Ricalcola»
        if (!indice.value.trim() && !v.sorgentiDriveIds.length) usaMappato();
        const crea = () => Pianificatore.creaPiano(v, PianiAI.dipendenze({ usaAI: usaAI.checked, testoIndice: indice.value, materia: nomeMateria(v.materiaCodice), titolo: PianiAI.titolo(v.materiaCodice, v.dataTarget) }));
        let r = await crea();
        if (!r.piano && r.fatt.stato !== 'critico' && !indice.value.trim() && usaMappato()) r = await crea();   // PDF dell'indice illeggibile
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
        const mc = v.materiaCodice, mn = nomi.get(mc);
        if (mn && !Stato.prendi('mat-' + mc)) Stato.salva({ id: 'mat-' + mc, type: 'materia', updatedAt: 0, codice: mc, nome: mn, colore: coloreMateria(mc) } as MateriaRec);
        A.conAvvisi(r.piano);
        PianiAI.salvaPiano(r.piano);
        annuncia(r);
        // 04/12 (simulazione studente): come il generatore classico, si apre il piano appena creato
        sh.chiudi(); vaiStudio('piano', { piano: r.piano.id });
      } catch (e) { esito.textContent = 'Piano non creato: ' + IA.leggibile(e) + '.'; }
      finally { inCorso = false; }
    };
    const stima = h('div.tenue.piccolo', null, senza ? 'Modalità 100% senza AI: mappa dall\'indice locale, 0 token.' : 'Con l\'AI: ~3.200 tok per blocco · 1–3 chiamate (catena genera). L\'indice resta la mappa; se l\'AI fallisce: indice locale, 0 token.');
    const sh = foglio({ titolo: '✨ Crea Piano Intelligente', etichettaSalva: 'Crea',
      corpo: h('div.modulo', null,
        // 04/12 (P1): 6 campi in vista: fonte (libro o indice), programma, materia, data, ore, giorni; l'intensità segue le ore
        h('div.gruppo.pai-base', null, libro ? riga('Libro', h('span', { style: { display: 'flex', gap: '6px' } }, libro, scegliLibri)) : h('div', null, indice, h('div.bottoni', null, h('button.btn.neutro', { type: 'button', onclick: () => scegliLibri.click() }, '📚 Aggiungi un libro'))), programma, riga('Materia', materia.el), riga('Data esame', data), riga('Ore al giorno', oreMax),
          riga('Giorni', h('span', null, ...giorni.map(c => h('label', { style: { marginRight: '6px' } }, c, GIORNI[(c as any)._g])))), rigaProfilo, boxAvvisi),
        h('details.pai-avanzate', null, h('summary', null, 'Avanzate (facoltative)'),
          h('div.gruppo', null, riga('Intensità', intensita), riga('Partenza', partenza), riga('Obiettivo', obiettivo)),
          h('div.gruppo', null, riga('Dalle', oraDa), riga('Alle', oraA), sera.el,
            riga('Leggi Google Calendar', h('label', null, primary, ' impegni di «primary» (solo lettura)'))),
          // U-188 (⭐ menu): aperte, «Avanzate» mostrava 8 impostazioni (9 con l'indice); indice e AI vanno in una riga piegata che dice se l'AI è accesa
          h('details.pai-indice', null, sommAI, libro ? indice : null, fonti, riga('Unità dall’indice', profondita),
            h('label', null, usaAI, ' Mappa gli argomenti con l\'AI'), stima)),
        esito,
        h('div.tenue.piccolo', null, 'Prima si calcola la fattibilità senza AI; se il piano è critico ti propongo i rimedi e non spendo token.')),
      salva: () => { crea(sh); return false; } });
    // 04/12: «dall'indice del libro» senza libri nella Biblioteca → campo indice aperto, niente vicolo cieco
    if (dalLibro && !l0) { for (let d = indice.closest('details'); d; d = d.parentElement!.closest('details')) d.open = true; esito.textContent = 'Nessun libro nella Biblioteca: incolla l’indice qui sotto o aggiungi il libro con 📚 Biblioteca.'; }
    avvisiBio();
    if (!navigator.webdriver || (window as unknown as { __aiutiAuto?: boolean }).__aiutiAuto) setTimeout(() => conAiuti(() => Aiuti.uno('paiavanzate'), true), 700);
  }

  /** B3 (dati da MappaPiano.letture, testo qui per il tetto di piano-mappa.js): «📖 Libro.pdf: indice a pag. 5–7 del PDF, scarto +12, 24 voci; il contenuto finisce a pag. 301 (Bibliografia)». */
  function descriviLetture(letture: ReturnType<typeof MappaPiano.letture>): string {
    const rng = (p: number[]) => p.length > 1 ? p[0] + '–' + p[p.length - 1] : String(p[0]);
    return letture.map(l => '📖 ' + l.nome + ': ' + (l.ocr ? '[OCR ita+eng] ' : '') + (l.esito === 'scansione' ? 'PDF senza testo (scansione' + (l.ocr ? ', nulla di leggibile con l’OCR' : ', OCR non riuscito: serve la connessione la prima volta') + '): incolla l’indice in «Avanzate» per dividerlo in capitoli'
      : l.esito === 'bib' ? 'indice della Biblioteca, ' + l.voci + ' argomenti' + (l.scarto != null ? ', pagine del PDF = pagine del libro ' + (l.scarto >= 0 ? '+' : '') + l.scarto : '')
      : l.esito === 'assente' ? 'indice non trovato, piano sull’intero file: incolla l’indice in «Avanzate» per dividerlo in capitoli'
      : 'indice ' + (l.esito === 'fine' ? 'in fondo, ' : '') + 'a pag. ' + rng(l.pagine!) + ' del PDF, ' + (l.scarto == null ? 'scarto non stimabile (pagine stampate)' : 'scarto ' + (l.scarto >= 0 ? '+' : '') + l.scarto)
        + ', ' + l.voci + ' voci' + (l.fine ? '; il contenuto finisce a pag. ' + l.fine + ' (' + (l.apparato === 'indice' ? 'poi l’indice' : l.apparato) + ')' : ''))).join(' · ');
  }
  /** Esito della creazione dal wizard (spostato da PianiAI.apri per il tetto di app.js; 14/12 da piano-adatta.js, che lo usava solo da qui). */
  function annuncia(r: Awaited<ReturnType<typeof Pianificatore.creaPiano>>): void {
    if (!r.piano) return;
    const pg = r.piano.programma;
    // B3: come è stato letto ogni PDF (pagine dell'indice, scarto, fine del contenuto, o perché non si è trovato)
    const lett = typeof MappaPiano !== 'undefined' ? descriviLetture(MappaPiano.letture()) : '';
    const testoProg = (pg ? ' · 📋 ' + (pg.applicato ? pg.escluse.length + ' unità fuori programma' : pg.motivo) : '') + (lett ? ' · ' + lett : '');
    avviso('🧠 Piano creato (' + r.piano.statoFattibilita + (r.piano.nota ? ' · ⚠ ' + r.piano.nota.slice(0, 200) : '') + ', fonte ' + (r.fonte === 'ai' ? 'AI · ' + r.chiamate + (r.chiamate > 1 ? ' chiamate' : ' chiamata') : 'indice locale · 0 token') + ')' + (r.segnali.attiva ? ' · +20% per le ipercorrezioni' : '') + (r.errore ? ' · AI non usata (' + IA.leggibile(r.errore) + '): piano dall\'indice locale' : '')
      + (r.piano.vincoliAI.personalizzata ? ' · Personalizzata, parametri L' : ' · L') + (r.piano.livelloIntensita || '?') + (r.piano.avvisiBio ? ' · 🛡 ' + r.piano.avvisiBio.join(' ') : '') + testoProg, lett ? 14000 : 9000);
  }

  return { apri };
})();
