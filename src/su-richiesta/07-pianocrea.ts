// 07-pianocrea.ts — il wizard «Crea piano» (chunk piano-crea.js, caricato al primo tocco da PianiAI.apri; tetto 12 KB dal 17/12).
// 156 (17/12): più materie insieme (una data, ore condivise divise per bisogno, un piano per materia con pid distinti), programma
// da file per materia (lettore unico lettore-file.js: PDF, foto, testo, Word), bozza sul dispositivo a ogni modifica, e al posto
// del vicolo cieco «Piano critico» la scala dei 7 gradini (Pianificatore.scala): l'utente sceglie cosa togliere e il piano nasce.
// Redesign unslop (direzione del 13/12): campi raggruppati per materia, linguetta delle pagine del libro, giorni su una riga.

const PianoCrea = (() => {
  const GIORNI = ['Dom', 'Lun', 'Mar', 'Mer', 'Gio', 'Ven', 'Sab'], BOZZA = 'imc-bozza-piano';
  const idDaLink = (s: string) => { const m = /[-\w]{25,}/.exec(s); return m ? m[0] : ''; };
  type Blocco = { el: HTMLElement; materia: { el: HTMLElement; value: string }; libro: HTMLSelectElement | null; indice: HTMLTextAreaElement; fonti: HTMLInputElement;
    programma: HTMLTextAreaElement; usaMappato: () => string | undefined; stato: () => StatoBlocco; ripristina: (x: StatoBlocco) => void; };
  /** Bozza: materia scelta (m) o nuova (n), libro, indice, fonti, programma e nomi dei file di ogni blocco; poi i campi comuni. */
  type StatoBlocco = { m: string; n: string; l: string; i: string; f: string; p: string; file: string[] };
  type Bozza = { quando: number; blocchi: StatoBlocco[]; data: string; ore: string; giorni: boolean[];
    av: { int?: string; par?: string; ob?: string; da?: string; a?: string; sera?: string; prof?: string; lg?: string; ai?: boolean; gf?: number | null } };
  const leggiBozza = (): Bozza | null => { try { return JSON.parse(localStorage.getItem(BOZZA) || 'null'); } catch (_) { return null; } };
  const viaBozza = () => { try { localStorage.removeItem(BOZZA); } catch (_) { /* privata */ } };

  const STATO: Record<string, string> = { ottimale: 'Ci sta', serrato: 'Stretto', critico: 'Non ci sta' };
  const oreIt = (x: number) => String(Math.round(x * 10) / 10).replace('.', ',');
  /** Barra delle ore: parte da 0 e si riempie fino alla quota (transition di .pai-g-barra i, spenta con prefers-reduced-motion). */
  const barra = (q: number) => { const i = h('i', { style: { transform: 'scaleX(0)' } }); requestAnimationFrame(() => requestAnimationFrame(() => { i.style.transform = 'scaleX(' + q.toFixed(3) + ')'; })); return i; };
  /** La scala dei gradini (wizard e Ricalcola): ore che servono e che ci sono, cosa toglie ognuno; il consigliato è il primo che ci sta. */
  function listaScala(sc: ScalaPiano, f: FattibilitaAI, n: number, scegli: (g: number) => void, coda: Node | null, testa = 'Le ore non bastano: scegli cosa togliere'): HTMLElement {
    const riga = (x: GradinoScala) => { const quota = Math.min(1, x.disponibili / Math.max(0.1, x.ore)), cons = x.g === sc.primo;
      return h('li', null, h('button.pai-gradino' + (cons ? '.consigliato' : ''), { type: 'button', 'data-stato': x.stato, onclick: () => scegli(x.g) },
        h('span.pai-g-num', null, String(x.g)),
        h('span.pai-g-corpo', null,
          h('span.pai-g-testa', null, h('b', null, x.nome), h('span.pai-g-stato', null, (cons ? 'Consigliato · ' : '') + STATO[x.stato])),
          h('span.pai-g-barra', { role: 'img', 'aria-label': x.disponibili + ' ore disponibili su ' + x.ore + ' necessarie' }, barra(quota)),
          h('span.pai-g-ore', null, oreIt(x.ore) + ' h servono · ' + oreIt(x.disponibili) + ' h ci sono'),
          h('span.pai-g-tolto', null, x.tolto + (x.fuori && x.fuori.length ? ' Fuori: ' + x.fuori.slice(0, 6).join(', ') + (x.fuori.length > 6 ? ' e altre ' + (x.fuori.length - 6) : '') + '.' : '')))));
    };
    return h('div.pai-scala', null, h('h3', null, testa),
      h('p.tenue', null, (n > 1 ? 'Per le ' + n + ' materie insieme servono ' : 'Servono ') + oreIt(sc.gradini[0].ore) + ' h, ne hai ' + oreIt(sc.gradini[0].disponibili) + ' h fino all’esame.'
        + (f.taglioSera ? ' Le finestre arrivano alle ' + f.taglioSera + ', ma il piano si ferma alle 21:30: puoi studiare fino alle ' + f.taglioSera + ' qui sotto.' : '')
        + ' Ogni gradino toglie qualcosa in più: il consigliato è il primo che ci sta. Nessuna chiamata AI.'),
      h('ol.pai-gradini', null, ...sc.gradini.map(riga)), coda);
  }
  /** 156: Ricalcola che non ci sta più (AdattaPiano.ricalcola) → la stessa scala in un foglio; il gradino scelto si riapplica al piano.
   *  `deload`: giorno di ripresa se era un de-load (niente scala: il de-load non si applica). `altro` assente: si viene da «Ore e livello»,
   *  il cui foglio resta sotto (A, 17/12). Si risolve con l'esito del ricalcolo scelto, false se si chiude senza scegliere. */
  function critico(r: { fatt: FattibilitaAI; scala?: ScalaPiano }, deload: string, scegli: (g: number) => Promise<boolean>, altro?: () => void): Promise<boolean> {
    if (deload || !r.scala) { avviso((deload ? 'Servirebbe un de-load di 48 h, ma dal ' + deload + ' il piano non regge: niente de-load. ' : 'Il piano non ci sta: ') + r.fatt.rimedi.map(x => x.testo).join(' · '), 12000); return Promise.resolve(false); }
    const sc = r.scala;
    return new Promise(fine => {
      let scelto = false;
      const sh = foglio({ titolo: 'Ricalcola il piano', allaChiusura: () => { if (!scelto) fine(false); },
        corpo: listaScala(sc, r.fatt, 1, g => { scelto = true; sh.chiudi(); void scegli(g).then(fine); },
          altro ? h('div.bottoni', null, h('button.btn.neutro', { type: 'button', onclick: () => { sh.chiudi(); altro(); } }, 'Cambia ore e livello')) : null,
          altro ? 'Da oggi le ore non bastano: scegli cosa togliere' : 'Con queste ore non ci sta: scegli cosa togliere') });
    });
  }

  /** B (17/12): Gestisci › «Gradino N: cosa è tolto»: cosa toglie, unità fuori (G6) o compresse (G7), e «Cambia gradino» con la stessa scala
   *  ricalcolata da oggi senza gradino; il gradino 1 che ci sta riporta al piano intero (gradino tolto). */
  function gradino(p: PkPianoAI, A: typeof AdattaPiano): void {
    const gr = p.gradino; if (!gr) return;
    const elenco = (t: string, x?: string[]) => x && x.length ? h('p', null, h('b', null, t + ' (' + x.length + '): '), x.join(', ') + '.') : null;
    const cambia = async () => {
      sh.chiudi();
      const s = A.stato(p), tutte = (p.unita || []).concat(p.unitaFuori || []), v = PianiAI.gruppoVivo({ ...p.vincoliAI, profiloBio: PianiAI.profiloSalvato() || p.vincoliAI.profiloBio, gradino: undefined, taglio: undefined }, p.id);
      const r = await Pianificatore.creaPiano(v, { ...PianiAI.dipendenze({ usaAI: false, unita: tutte.map(u => ({ ...u, minutiBase: Math.round(u.minutiBase * s.ritmo) })), pid: p.id, titolo: p.titolo }), fatti: s.fatti, soloStima: true });
      const sc = r.scala; if (!sc) { avviso('Nessuna unità da pianificare da oggi.'); return; }
      const f2 = foglio({ titolo: 'Cambia gradino', corpo: listaScala(sc, r.fatt, 1, g => {
        f2.chiudi(); p.vincoliAI.gradino = g > 1 || sc.gradini[0].stato === 'critico' ? g : undefined; void A.ricalcola(p);
      }, null, 'Ora il piano è al gradino ' + gr.g + ': scegli quanto togliere') });
    };
    // «Come sopra» della scala qui non ha un sopra: si dicono i gradini precedenti per nome (tagli cumulativi)
    const N = Pianificatore.NOMI_G, tolto = gr.tolto.replace(/^Come sopra,\s*(e\s+)?/, () => 'Con i tagli ' + (gr.g > 3 ? 'dei gradini 2–' + (gr.g - 1) : 'del gradino 2') + ' (' + N.slice(2, gr.g).join(', ').toLowerCase() + '), ');
    const sh = foglio({ titolo: 'Gradino ' + gr.g, corpo: h('div.pai-gr-tolto', null, h('h3', null, N[gr.g]), h('p', null, tolto), elenco('Fuori dal piano', gr.fuori), elenco('Compresse', gr.compresse),
      h('p.tenue.piccolo', null, 'Se le ore o la data cambiano, puoi scegliere un altro gradino: il piano si ricalcola da oggi.'),
      h('div.bottoni', null, h('button.btn', { type: 'button', onclick: () => void cambia() }, 'Cambia gradino'))) });
  }

  /** `dalLibro`: true = il libro più adatto della Biblioteca; un id = proprio quel libro (dalla scheda del libro). */
  function apri(dalLibro: boolean | string = false): void { void PianiAI.adatta(A => apri0(A, dalLibro)); }
  function apri0(A: typeof AdattaPiano, dalLibro: boolean | string): void {
    const tutti = () => libriScelta({ serve: 'uno' }), libri = tutti();   // U-052 (R10): l'unica sorgente dei libri
    const l0 = typeof dalLibro === 'string' ? libri.find(l => l.id === dalLibro) : dalLibro ? libri.find(l => (l.indice || []).length) || libri[0] : undefined;
    // K-08: una materia nuova ha il suo codice subito, ma il record nasce solo col piano salvato
    const nomi = new Map<string, string>(), perNome = (nome: string) => { const c = materiaPerNome(nome, false); if (c && !Stato.prendi('mat-' + c)) nomi.set(c, nome.trim()); return c; };
    const lettore = () => caricaChunk('lettore-file.js', () => typeof LettoreFile !== 'undefined');
    void lettore().catch(() => undefined);   // l'accept del selettore di file serve subito (iOS: il click deve restare nel gesto)
    const esito = h('div.pai-esito', { 'aria-live': 'polite' });
    const blocchi: Blocco[] = [], zona = h('div.pai-materie');

    // ---------- un blocco per materia: materia, libro (linguetta delle pagine) o indice, programma con i file ----------
    function blocco(lb?: LibroRec): Blocco {
      const m0 = lb && lb.materia || '', materia = campoMateria(materieScelta(m0), m0, perNome, true);   // il selettore unico delle materie
      const indice = h('textarea', { rows: 5, 'aria-label': 'Indice del libro', placeholder: 'Indice del libro, un capitolo per riga:\n1 Introduzione ..... 1\n2 La cellula ..... 15' }) as HTMLTextAreaElement;
      const pagine = h('span.linguetta.pai-pagine');
      const fonti = h('input', { type: 'hidden', placeholder: 'PDF dalla Biblioteca, o id/link Drive separati da virgola', oninput: () => {
        const ids = fonti.value.split(/[,\s]+/).filter(Boolean), dei = Stato.tutti<LibroRec>('libro').filter(l => !l.deleted && l.pdf.some(p => ids.includes(p.id!)));
        if (libro && dei.length === 1 && tutti().some(l => l.id === dei[0].id)) { libro.value = dei[0].id; tab(dei[0]); } } }) as HTMLInputElement;
      const tab = (l?: LibroRec) => { const p = (l && l.indice || []).map(x => +x.pagina).filter(n => n > 0); pagine.textContent = p.length ? pagTesto(Math.min(...p), Math.max(...p)) : ''; pagine.hidden = !p.length; };
      const usaLibro = (id: string) => { const l = tutti().find(x => x.id === id); fonti.value = indice.value = ''; tab(l); if (!l) return;
        const pdf = (l.pdf || []).map(p => p.id!).filter(Boolean), ids = l.indicePdf ? [l.indicePdf] : pdf.length === 1 ? pdf : [];
        if (!ids.length && (l.indice || []).length) indice.value = testoIndiceLibro(l); else fonti.value = (ids.length ? ids : pdf).join(', '); };
      const libro = libri.length ? campoLibro(tutti, lb ? lb.id : '', { vuota: 'Nessuno', etichetta: 'Libro della Biblioteca del piano', materia: () => materia.value }) : null;
      if (libro) libro.addEventListener('change', () => usaLibro(libro.value));
      if (lb) usaLibro(lb.id); else tab();
      const biblio = h('button.btn.neutro.pai-ico', { type: 'button', 'aria-label': 'Apri la Biblioteca per scegliere o aggiungere libri', onclick: async () => {
        await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined'); Biblioteca.apri(fonti, materia.value); } }, icona('libri'));
      const programma = h('textarea', { rows: 3, 'aria-label': 'Programma d’esame o syllabus', placeholder: 'Programma d’esame (facoltativo): incollalo o aggiungi i file' }) as HTMLTextAreaElement;
      const elenco = h('ul.pai-file');
      // un file = una sezione «## nome» del programma: «Togli» la toglie, il resto del testo resta modificabile
      const sezione = (nome: string) => new RegExp('(^|\\n)## ' + nome.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '\\n[^]*?(?=\\n## |$)');
      const voceFile = (nome: string, nota = '') => h('li', null, h('span.pai-file-nome', null, nome), nota ? h('span.tenue', null, nota) : null,
        h('button.btn-testo', { type: 'button', onclick: (e: Event) => { programma.value = programma.value.replace(sezione(nome), '').trim(); (e.target as HTMLElement).closest('li')!.remove(); programma.dispatchEvent(new Event('input', { bubbles: true })); } }, 'Togli'));
      const scegli = h('input', { type: 'file', multiple: true, hidden: true, onchange: async () => {
        const fs = Array.from(scegli.files || []); scegli.value = ''; await lettore();
        for (const f of fs) {
          const li = h('li', null, h('span.pai-file-nome', null, f.name), h('span.tenue', null, 'leggo…')); elenco.append(li);
          try { const t = await LettoreFile.testo(f); if (!t) throw new Error('nessun testo trovato');
            programma.value = (programma.value.trim() ? programma.value.trim() + '\n\n' : '') + '## ' + f.name + '\n' + t; li.replaceWith(voceFile(f.name, t.length.toLocaleString('it') + ' caratteri'));
          } catch (e) { li.replaceWith(h('li.pai-file-errore', null, f.name + ': non letto (' + (e instanceof Error ? e.message : e) + ')')); }
        }
        if (programma.value.length > 20000) avviso('Il programma supera 20.000 caratteri: il piano usa i primi 20.000. Togli i file che non servono.', 8000);
        programma.dispatchEvent(new Event('input', { bubbles: true }));
      } }) as HTMLInputElement;
      void lettore().then(() => { scegli.accept = LettoreFile.ACCETTA; }, () => undefined);
      const togli = h('button.btn-testo.pai-togli', { type: 'button', onclick: () => { blocchi.splice(blocchi.indexOf(b), 1); b.el.remove(); aggiorna(); } }, 'Togli materia');
      const sel = () => materia.el.querySelector('select'), nuova = () => (materia.el.matches('input') ? materia.el : materia.el.querySelector('input')) as HTMLInputElement;   // senza materie salvate il campo è solo il testo
      const b: Blocco = { materia, libro, indice, fonti, programma,
        el: h('section.pai-materia', null, h('div.pai-materia-testa', null, riga('Materia', materia.el), togli),
          libro ? h('div.pai-libro', null, h('div.pai-libro-eti', null, h('span.riga-eti', null, 'Libro'), pagine), h('div.pai-libro-campo', null, libro, biblio)) : h('div', null, indice, h('div.bottoni', null, h('button.btn.neutro', { type: 'button', onclick: () => biblio.click() }, icona('libri'), ' Aggiungi un libro'))),
          libro ? h('details.pai-blk-indice', null, h('summary', null, 'Indice incollato'), indice) : null, fonti,
          programma, h('div.pai-file-barra', null, h('button.btn.neutro', { type: 'button', onclick: () => scegli.click() }, icona('graffetta'), ' Aggiungi file'), h('span.tenue', null, 'PDF, foto, testo o Word')), scegli, elenco),
        usaMappato: () => { const l = libroMappato(libro ? libro.value : '', materia.value); if (!l) return; if (libro) { libro.value = l.id; tab(l); } return indice.value = testoIndiceLibro(l); },
        stato: () => ({ m: sel()?.value || '', n: nuova()?.value || '', l: libro ? libro.value : '', i: indice.value, f: fonti.value, p: programma.value, file: [...elenco.querySelectorAll('.pai-file-nome')].map(x => x.textContent || '') }),
        ripristina: x => { const s = sel(); if (s) { if (![...s.options].some(o => o.value === x.m)) s.append(h('option', { value: x.m }, x.m)); s.value = x.m; nuova().hidden = x.m !== '__nuova__'; } if (nuova()) nuova().value = x.n || '';
          if (libro) { libro.value = x.l; tab(tutti().find(l => l.id === x.l)); } indice.value = x.i || ''; fonti.value = x.f || ''; programma.value = x.p || '';
          elenco.replaceChildren(...(x.file || []).map((n: string) => voceFile(n))); } };
      return b;
    }
    const aggiungi = (lb?: LibroRec) => { const b = blocco(lb); blocchi.push(b); zona.append(b.el); aggiorna(); return b; };
    const piu = h('button.btn.neutro.pai-piu', { type: 'button', onclick: () => { const b = aggiungi(); (b.materia.el.matches('input') ? b.materia.el : b.materia.el.querySelector('select,input') as HTMLElement | null)?.focus(); } }, icona('piu'), ' Aggiungi un’altra materia');
    function aggiorna(): void {
      zona.classList.toggle('pai-piu-materie', blocchi.length > 1);
      notaOre.textContent = blocchi.length > 1 ? 'In tutto, divise tra le ' + blocchi.length + ' materie secondo quanto serve a ciascuna' : '';
    }

    // ---------- data, ore, giorni ----------
    const data = h('input', { type: 'date', value: ymd(piuGiorni(new Date(), 21)), min: ymd(piuGiorni(new Date(), 2)), oninput: () => quando() }) as HTMLInputElement;
    const traQuanto = h('span.tenue.pai-quando');
    const quando = () => { const d = data.value ? daYmd(data.value) : null, n = d ? Math.round((d.getTime() - oggi().getTime()) / 864e5) : 0;
      traQuanto.textContent = d && n > 0 ? 'tra ' + plurale(n, 'giorno', 'giorni') + ' · ' + fmt(d, { weekday: 'short', day: 'numeric', month: 'short' }) : ''; };
    const partenza = selettore([['da_zero', 'Da zero'], ['ripasso', 'Ripasso'], ['raffinamento', 'Raffinamento']], 'da_zero');
    const obiettivo = selettore([['1', '1 · Comprensione'], ['2', '2 · Elaborazione'], ['3', '3 · Applicazione'], ['4', '4 · Transfer']], '4');
    const giorni = [1, 2, 3, 4, 5, 6, 0].map(g => { const c = h('input', { type: 'checkbox', checked: g !== 0, 'aria-label': GIORNI[g], 'data-g': String(g) }) as HTMLInputElement; return c; });
    const oraDa = h('input', { type: 'time', value: '15:00' }) as HTMLInputElement, oraA = h('input', { type: 'time', value: '19:00' }) as HTMLInputElement;
    const sera = PianiAI.sceltaSera(oraA, false);   // U-186: limite serale detto sotto «Alle»
    // l'intensità si deduce dalle ore (il più basso che le contiene); si cambia in «Avanzate»
    const oreMax = h('input', { type: 'number', min: '0.5', max: '10', step: '0.5', value: '3', inputMode: 'decimal', 'aria-label': 'Ore al giorno', oninput: () => {
      const o = parseFloat(oreMax.value) || 3, l = Pianificatore.MATRICE_LIVELLI.find(c => o <= c.oreRealiMax); if (intensita.value !== '4') intensita.value = String(l ? l.livello : 3); avvisiBio(); } }) as HTMLInputElement;
    const notaOre = h('span.tenue.pai-nota-ore');
    const primary = h('input', { type: 'checkbox', checked: !!imp().gcalLeggiPrimary }) as HTMLInputElement;
    const profondita = selettore([['', 'Tutte le voci (più fini)'], ['1', 'Solo capitoli'], ['2', 'Capitoli e paragrafi'], ['3', 'Fino ai sottoparagrafi']], '');
    profondita.setAttribute('aria-label', 'Profondità dell’indice');
    // voce 4b: logica dei materiali; senza AI (o se l'AI non risponde) il piano segue l'ordine del corso
    const senza = Dominio.senzaAI();
    const sommAI = h('summary'), scriviAI = () => { sommAI.textContent = 'Indice e AI · ' + (usaAI.checked ? 'mappa con l’AI' : 'senza AI'); };
    const usaAI = h('input', { type: 'checkbox', checked: !senza, disabled: senza, onchange: () => scriviAI() }) as HTMLInputElement;
    scriviAI(); const logica = PianiAI.sceltaOrdine('argomento', usaAI);   // 4c: senza AI solo «Ordine del corso»
    const intensita = selettore(Pianificatore.MATRICE_LIVELLI.map(c => [String(c.livello), c.livello + ' · ' + c.nome + ' (' + c.oreRealiMin + '–' + c.oreRealiMax + ' h)'] as [string, string]).concat([A.PERS_VOCE]), '2', function () {
      oreMax.max = this.value === '4' ? '14' : '10'; oreMax.value = String(A.configPer(+this.value, parseFloat(oreMax.value)).oreRealiMax); avvisiBio();
    });
    const profilo = (): ProfiloBiopsicologico => PianiAI.profiloSalvato() || Pianificatore.normalizzaProfilo({});
    const boxAvvisi = h('div.tenue.piccolo'), rigaProfilo = h('div.prof-riga');
    function avvisiBio(): void {
      const o = parseFloat(oreMax.value) || 3, g = A.guardia(+intensita.value, o, profilo());
      boxAvvisi.textContent = (g.livello !== g.richiesto ? 'Livello ' + g.richiesto + ' → ' + g.livello + '. ' : '') + g.avvisi.join(' ')
        + (intensita.value !== '4' && o > 7 ? ' Oltre 7 h al giorno il piano si ferma a 7: per tenere le tue ore scegli «4 · Personalizzata» in Avanzate.' : '');
      const p = PianiAI.profiloSalvato(); svuota(rigaProfilo);
      rigaProfilo.append(h('span.prof-riga-testo', null, p ? h('b', null, 'Profilo: ') : null, p ? Pianificatore.descriviProfilo(p) : 'Profilo di studio: te lo chiedo prima di creare il piano (7 tocchi, 1 minuto)'),
        h('button.btn-testo', { type: 'button', onclick: () => void PianiAI.chiediProfilo().then(avvisiBio) }, p ? 'Modifica' : 'Compila ora'));
    }

    let giorniFinale: number | null = null;
    const vincoli = (b: Blocco): VincoliPianoAI => {
      const m = codiceMateria(b.materia.value, perNome);   // U-035 M: una materia del libro scritta per nome diventa un codice
      return {
        materiaCodice: m, archetipo: Dominio.archetipoMateria(m), sorgentiDriveIds: b.fonti.value.split(/[,\s]+/).map(idDaLink).filter(Boolean),
        dataTarget: data.value, livelloPartenza: partenza.value as LivelloPartenzaAI, livelloObiettivo: (+obiettivo.value || 4) as 1 | 2 | 3 | 4,
        finestreSettimanali: giorni.filter(c => c.checked).map(c => ({ giornoSettimana: +c.dataset.g!, oraInizio: oraDa.value || '15:00', oraFine: oraA.value || '19:00' })),
        maxOreGiorno: parseFloat(oreMax.value) || 3,
        // B2: settimana finale proporzionale ai giorni rimasti, salvata col piano; quella d'emergenza (3 giorni) solo se scelta dai rimedi
        giorniFinale: giorniFinale != null ? giorniFinale : Pianificatore.giorniFinaleDi(ymd(new Date()), data.value),
        ...(profondita.value ? { profonditaIndice: +profondita.value as 1 | 2 | 3 } : {}),
        ...(b.programma.value.trim() ? { programma: b.programma.value.trim().slice(0, 20000) } : {}),
        ...(sera.limite() ? { limiteSera: sera.limite() } : {}), logica: logica.value as VincoliPianoAI['logica'],
      };
    };
    /** v0.56: vincoli + intensità dopo i guard-rail e il profilo (D19); ore/giorno mai oltre il livello (avviso una volta). */
    const vincoliBP5 = (v: VincoliPianoAI, dire: boolean): VincoliPianoAI => {
      const p = profilo(), pers = intensita.value === '4';
      let l = +intensita.value; if (!pers) while (l < 3 && v.maxOreGiorno > Pianificatore.configLivello(l).oreRealiMax) l++;
      const g = A.guardia(l, v.maxOreGiorno, p), cap = A.configPer(pers ? 4 : g.livello, v.maxOreGiorno).oreRealiMax;
      if (dire && v.maxOreGiorno > cap && !pers) avviso('Ore al giorno ridotte a ' + cap + ' h: tetto del livello ' + g.livello + '. Per tenerle scegli «4 · Personalizzata» in Avanzate. ' + g.avvisi.join(' '), 8000);
      v.livelloIntensita = g.livello; v.profiloBio = p; v.maxOreGiorno = pers ? cap : Math.min(v.maxOreGiorno, cap);
      if (pers) v.personalizzata = true;
      return v;
    };
    const dipDi = (b: Blocco, v: VincoliPianoAI, pid?: string, solo = false) => ({ ...PianiAI.dipendenze({ usaAI: usaAI.checked, testoIndice: b.indice.value, materia: nomeMateria(v.materiaCodice), titolo: PianiAI.titolo(v.materiaCodice, v.dataTarget), pid }), soloStima: solo });

    // ---------- la scala dei gradini (il momento del wizard): ore necessarie contro disponibili, cosa toglie ognuno ----------
    function mostraScala(sh: { chiudi: () => void }, sc: ScalaPiano, f: FattibilitaAI, n: number): void {
      svuota(esito);
      esito.append(listaScala(sc, f, n, g => void crea(sh, g),
        f.rimedi.length ? h('details.pai-rimedi', { open: !!f.taglioSera }, h('summary', null, 'Oppure allunga il tempo'), ...f.rimedi.map(r => h('button.btn.neutro', { type: 'button', onclick: () => {
          if (r.livelloObiettivo) obiettivo.value = String(r.livelloObiettivo);
          if (r.maxOreGiorno) { oreMax.value = String(r.maxOreGiorno); oreMax.dispatchEvent(new Event('input', { bubbles: true })); }
          if (r.finestre && r.finestre[0]) { oraDa.value = r.finestre[0].oraInizio; oraA.value = r.finestre[0].oraFine; oraA.dispatchEvent(new Event('input', { bubbles: true })); }
          if (r.limiteSera) sera.accendi();
          if (r.nuovaData) { data.value = r.nuovaData; quando(); }
          if (r.giorniFinale != null) giorniFinale = r.giorniFinale;   // blocco 6: emergenza solo su conferma (questo tocco)
          avviso('Fatto: tocca di nuovo «Crea».');
        } }, r.testo))) : null));
      esito.scrollIntoView({ block: 'start', behavior: 'smooth' });
      if (!navigator.webdriver || (window as unknown as { __aiutiAuto?: boolean }).__aiutiAuto) setTimeout(() => conAiuti(() => Aiuti.uno('paigradini'), true), 600);
    }
    /** Scale delle materie sommate gradino per gradino: lo stato è il peggiore, il consigliato il primo in cui ci stanno tutte. */
    const somma = (sc: ScalaPiano[], nomi: string[]): ScalaPiano => {
      const peso: Record<string, number> = { ottimale: 0, serrato: 1, critico: 2 }, st = ['ottimale', 'serrato', 'critico'] as StatoFattibilita[];
      const gradini = sc[0].gradini.map((x, i) => ({ ...x, ore: sc.reduce((s, y) => s + y.gradini[i].ore, 0), disponibili: sc.reduce((s, y) => s + y.gradini[i].disponibili, 0),
        stato: st[Math.max(...sc.map(y => peso[y.gradini[i].stato]))], fuori: sc.flatMap((y, k) => (y.gradini[i].fuori || []).map(t => nomi[k] + ': ' + t)) }));
      const ok = gradini.find(x => x.stato !== 'critico'); return { gradini, primo: ok ? ok.g : 7 };
    };

    let inCorso = false, creato = false;
    /** `g`: gradino scelto nella scala (assente = prova senza tagli; se non ci sta, mostra la scala). */
    const crea = async (sh: { chiudi: () => void }, g?: number) => {
      if (inCorso) return; inCorso = true;
      try {
        const v0 = blocchi.map(vincoli), cod = v0.map(v => v.materiaCodice);
        if (cod.some(c => !c)) { avviso('Scegli la materia ' + (blocchi.length > 1 ? 'di ogni blocco' : 'del piano') + ' (o scrivine una nuova).'); return; }
        if (new Set(cod).size < cod.length) { avviso('Ogni materia una volta sola: togli il blocco doppio.'); return; }
        if (!data.value || !v0[0].finestreSettimanali.length) { avviso('Scegli la data e almeno un giorno.'); return; }
        // D19: la prima volta il questionario a schede si apre prima del piano (chiuso senza salvare → niente piano)
        if (!PianiAI.profiloSalvato() && !(await PianiAI.chiediProfilo(true))) { esito.textContent = 'Piano non creato: compila il profilo o tocca «Salta» nel questionario.'; return; }
        avvisiBio();
        if (!!imp().gcalLeggiPrimary !== primary.checked) {
          const i = imp(), attiva = primary.checked; i.gcalLeggiPrimary = attiva || undefined; Stato.salva(i);
          // v0.56.1: consenso incrementale subito; se negato si torna indietro (U-047: senza Google collegato non si tiene acceso)
          if (attiva && !Drive.collegato) { i.gcalLeggiPrimary = undefined; Stato.salva(i); primary.checked = false; avviso('Per leggere Google Calendar collega prima Google (Altro › Dati e backup): per ora il piano non ne terrà conto.', 7000); }
          else if (attiva && !(await Drive.ampliaPermessi())) { i.gcalLeggiPrimary = undefined; Stato.salva(i); primary.checked = false; avviso('Accesso in lettura a Google Calendar non concesso: il piano non terrà conto di «primary».', 6000); }
        }
        esito.textContent = 'Calcolo la fattibilità (0 token)…';
        await caricaChunk('piano-mappa.js', () => typeof MappaPiano !== 'undefined'); await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined');
        await caricaChunk('piano-programma.js', () => typeof ProgrammaPiano !== 'undefined');   // M3: anche senza programma (pagina dove finisce la sezione)
        await Studio.pronto();   // i piani del sito occupano minuti
        const vs = v0.map((v, i) => vincoliBP5(v, !i)), stime: Awaited<ReturnType<typeof Pianificatore.creaPiano>>[] = [];
        const stima = (i: number) => Pianificatore.creaPiano(vs[i], dipDi(blocchi[i], vs[i], undefined, true));
        for (let i = 0; i < blocchi.length; i++) {
          const b = blocchi[i]; if (!b.indice.value.trim() && !vs[i].sorgentiDriveIds.length) b.usaMappato();
          let r = await stima(i); if (!r.scala && !b.indice.value.trim() && b.usaMappato()) r = await stima(i);   // PDF dell'indice illeggibile
          if (!r.scala) {   // v0.58.6 (U4): materia senza argomenti → niente vicolo cieco: il campo dell'indice di quel blocco
            esito.textContent = 'Per ' + nomeMateria(vs[i].materiaCodice) + ' mi serve l’indice: incollalo nel suo blocco, un capitolo per riga, e tocca di nuovo Crea.';
            const d = b.indice.closest('details') as HTMLDetailsElement | null; if (d) d.open = true; b.indice.focus(); b.indice.scrollIntoView({ block: 'center' }); return;
          }
          stime.push(r);
        }
        if (blocchi.length > 1) {   // ore condivise: il totale si divide secondo le ore che servono a ogni materia, poi si ristima
          const tot = vs[0].maxOreGiorno, nec = stime.map(r => Math.max(0.1, r.fatt.oreNecessarie)), s = nec.reduce((a, x) => a + x, 0);
          // piani-equità: anche la quota dei minuti liberi di ogni giorno, che vale a ogni gradino (dal 3 le ore diventano la giornata intera)
          for (let i = 0; i < vs.length; i++) { vs[i].maxOreGiorno = Math.max(0.5, Math.floor(tot * nec[i] / s * 4) / 4); vs[i].quota = Math.round(nec[i] / s * 1000) / 1000; stime[i] = await stima(i); }
        }
        const sc = blocchi.length > 1 ? somma(stime.map(r => r.scala!), vs.map(v => nomeMateria(v.materiaCodice))) : stime[0].scala!;
        if (g == null && stime.some(r => r.fatt.stato === 'critico')) { mostraScala(sh, sc, stime.find(r => r.fatt.stato === 'critico')!.fatt, blocchi.length); return; }
        esito.textContent = blocchi.length > 1 ? 'Creo ' + blocchi.length + ' piani…' : 'Creo il piano…';
        const fatti: Awaited<ReturnType<typeof Pianificatore.creaPiano>>[] = [], base = Date.now().toString(36), n = blocchi.length;
        const gruppo = n > 1 ? blocchi.map((_, i) => 'ai-' + base + i) : undefined;   // piani-equità: i minuti liberi si contano senza il gruppo
        for (let i = 0; i < n; i++) {   // in sequenza: il secondo vede gli orari del primo (altriAI), con la sua quota
          const pid = 'ai-' + base + (n > 1 ? i : ''), v = { ...vs[i], ...(g ? { gradino: g } : {}), ...(gruppo ? { gruppo } : {}) };
          let r = await Pianificatore.creaPiano(v, dipDi(blocchi[i], v, pid));
          if (!r.piano && r.scala) r = await Pianificatore.creaPiano({ ...v, gradino: r.scala.primo }, dipDi(blocchi[i], v, pid));   // sempre generabile
          if (!r.piano) continue;
          if (r.fonte === 'ai' && r.struttura) {   // Blocco 7: doppioni e argomenti mancanti della mappa AI (avvisi, 0 token)
            try { await caricaMotoreStudio(); const c = Copertura.analizza(r.piano.unita, r.struttura, { radice: Locale.radice, espandi: Locale.espandi }); if (c.avvisi.length) r.piano.avvisiCopertura = c.avvisi; }
            catch (e) { console.warn('Copertura non calcolata:', e); }
          }
          const mc = v.materiaCodice, mn = nomi.get(mc);
          if (mn && !Stato.prendi('mat-' + mc)) Stato.salva({ id: 'mat-' + mc, type: 'materia', updatedAt: 0, codice: mc, nome: mn, colore: coloreMateria(mc) } as MateriaRec);
          A.conAvvisi(r.piano); PianiAI.salvaPiano(r.piano); fatti.push(r);
        }
        if (!fatti.length) { esito.textContent = 'Piano non creato: riprova o cambia le ore.'; return; }
        creato = true; viaBozza();
        annuncia(fatti);
        sh.chiudi(); vaiStudio('piano', { piano: fatti[0].piano!.id });
      } catch (e) { esito.textContent = 'Piano non creato: ' + IA.leggibile(e) + '.'; }
      finally { inCorso = false; }
    };

    const stimaAI = h('div.tenue.piccolo', null, senza ? 'Modalità 100% senza AI: mappa dall’indice locale, 0 token' : 'Con l’AI: 1–3 chiamate da circa 6.000 token. Se non risponde: indice locale e ordine del corso, 0 token.');
    const giorniEl = h('div.pai-giorni', { role: 'group', 'aria-label': 'Giorni di studio' }, ...giorni.map(c => h('label', null, c, h('span', null, GIORNI[+c.dataset.g!]))));
    const bozza0 = leggiBozza();
    const barraBozza = bozza0 && bozza0.blocchi && bozza0.blocchi.length ? h('div.pai-bozza', null,
      h('span', null, 'Bozza del ' + fmt(new Date(bozza0.quando), { day: 'numeric', month: 'short' }) + ', ' + new Date(bozza0.quando).toTimeString().slice(0, 5)
        + (bozza0.blocchi.length > 1 ? ' · ' + bozza0.blocchi.length + ' materie' : '')),
      h('span.bottoni', null, h('button.btn', { type: 'button', onclick: () => riprendi(bozza0) }, 'Riprendi'),
        h('button.btn.neutro', { type: 'button', onclick: () => { viaBozza(); barraBozza!.remove(); } }, 'Ricomincia'))) : null;
    const corpo = h('div.modulo', null, barraBozza,
      h('div.gruppo.pai-base', null, zona, piu,
        h('label.riga.pai-riga-data', null, h('span.riga-eti', null, 'Data esame'), h('span.riga-campo.pai-data', null, data, traQuanto)), riga('Ordine', logica),
        h('label.riga', null, h('span.riga-eti', null, 'Ore al giorno'), h('span.riga-campo', null, oreMax, notaOre)),
        h('div.pai-giorni-riga', null, h('span.riga-eti', null, 'Giorni'), giorniEl), rigaProfilo, boxAvvisi),
      h('details.pai-avanzate', null, h('summary', null, 'Avanzate (facoltative)'),
        h('div.gruppo', null, riga('Intensità', intensita), riga('Partenza', partenza), riga('Obiettivo', obiettivo)),
        h('div.gruppo', null, riga('Dalle', oraDa), riga('Alle', oraA), sera.el,
          riga('Leggi Google Calendar', h('label', null, primary, ' impegni di «primary» (solo lettura)'))),
        // U-188 (⭐ menu): indice e AI in una riga piegata che dice se l'AI è accesa
        h('details.pai-indice', null, sommAI, riga('Unità dall’indice', profondita), h('label', null, usaAI, ' Mappa gli argomenti con l’AI'), stimaAI)),
      esito,
      h('p.tenue.piccolo.pai-piede', null, 'Se le ore non bastano ti mostro cosa togliere per farcela, senza spendere token.'));
    // ---------- bozza: salvata a ogni modifica, ripresa dopo che iOS ha ricaricato l'app; via col piano creato o con Annulla ----------
    let toccato = false, salvaT = 0;
    const statoBozza = (): Bozza => ({ quando: Date.now(), blocchi: blocchi.map(b => b.stato()), data: data.value, ore: oreMax.value, giorni: giorni.map(c => c.checked),
      av: { int: intensita.value, par: partenza.value, ob: obiettivo.value, da: oraDa.value, a: oraA.value, sera: sera.limite() || '', prof: profondita.value, lg: logica.value, ai: usaAI.checked, gf: giorniFinale } });
    const segna = () => { toccato = true; clearTimeout(salvaT); salvaT = window.setTimeout(() => { if (!creato) try { localStorage.setItem(BOZZA, JSON.stringify(statoBozza())); } catch (_) { /* memoria piena o privata */ } }, 250); };
    corpo.addEventListener('input', segna); corpo.addEventListener('change', segna);
    function riprendi(x: Bozza): void {
      blocchi.splice(0).forEach(b => b.el.remove());
      for (const s of x.blocchi) aggiungi().ripristina(s);
      data.value = x.data || data.value; quando(); oreMax.value = x.ore || oreMax.value; x.giorni.forEach((v, i) => { if (giorni[i]) giorni[i].checked = v; });
      const a = x.av || {}; intensita.value = a.int || intensita.value; partenza.value = a.par || partenza.value; obiettivo.value = a.ob || obiettivo.value;
      oraDa.value = a.da || oraDa.value; oraA.value = a.a || oraA.value; if (a.sera) sera.accendi(); profondita.value = a.prof || ''; if (!usaAI.disabled) usaAI.checked = !!a.ai; usaAI.dispatchEvent(new Event('change')); logica.value = a.lg || logica.value;
      giorniFinale = a.gf == null ? null : a.gf; avvisiBio(); barraBozza?.remove();
      corpo.dispatchEvent(new Event('input', { bubbles: true }));   // ripresa = modifica: Annulla chiede prima di buttarla
      avviso('Bozza ripresa.');
    }
    const sh = foglio({ titolo: 'Crea piano', etichettaSalva: 'Crea', corpo, salva: () => { void crea(sh); return false; },
      allaChiusura: () => { clearTimeout(salvaT); if (toccato && !creato) viaBozza(); } });
    aggiungi(l0); quando();
    // 04/12: «dall'indice del libro» senza libri nella Biblioteca → campo indice in vista, niente vicolo cieco
    if (dalLibro && !l0) esito.textContent = 'Nessun libro nella Biblioteca: incolla l’indice nel blocco della materia o aggiungi il libro dalla Biblioteca.';
    avvisiBio();
    // 156: il tutorial di «Avanzate» quando la riga entra in vista (col blocco materia più alto sta sotto la piega a 360 px)
    if (!navigator.webdriver || (window as unknown as { __aiutiAuto?: boolean }).__aiutiAuto) {
      const s = corpo.querySelector('.pai-avanzate > summary')!, io = new IntersectionObserver(e => { if (e[0].intersectionRatio >= 1) { io.disconnect(); setTimeout(() => conAiuti(() => Aiuti.uno('paiavanzate'), true), 400); } }, { threshold: 1 });
      setTimeout(() => io.observe(s), 300);
    }
  }

  /** B3 (dati da MappaPiano.letture): «Libro.pdf: indice a pag. 5–7 del PDF, scarto +12, 24 voci; il contenuto finisce a pag. 301 (Bibliografia)». */
  function descriviLetture(letture: ReturnType<typeof MappaPiano.letture>): string {
    const rng = (p: number[]) => p.length > 1 ? p[0] + '–' + p[p.length - 1] : String(p[0]);
    return letture.map(l => l.nome + ': ' + (l.ocr ? '[OCR ita+eng] ' : '') + (l.esito === 'scansione' ? 'PDF senza testo (scansione' + (l.ocr ? ', nulla di leggibile con l’OCR' : ', OCR non riuscito: serve la connessione la prima volta') + '): incolla l’indice nel blocco della materia'
      : l.esito === 'bib' ? 'indice della Biblioteca, ' + l.voci + ' argomenti' + (l.scarto != null ? ', pagine del PDF = pagine del libro ' + (l.scarto >= 0 ? '+' : '') + l.scarto : '')
      : l.esito === 'assente' ? 'indice non trovato, piano sull’intero file: incolla l’indice nel blocco della materia'
      : 'indice ' + (l.esito === 'fine' ? 'in fondo, ' : '') + 'a pag. ' + rng(l.pagine!) + ' del PDF, ' + (l.scarto == null ? 'scarto non stimabile (pagine stampate)' : 'scarto ' + (l.scarto >= 0 ? '+' : '') + l.scarto)
        + ', ' + l.voci + ' voci' + (l.fine ? '; il contenuto finisce a pag. ' + l.fine + ' (' + (l.apparato === 'indice' ? 'poi l’indice' : l.apparato) + ')' : ''))).join(' · ');
  }
  /** Esito della creazione: un piano con i dettagli di sempre, più piani in una riga per materia. Il gradino scelto si dice. */
  function annuncia(rr: Awaited<ReturnType<typeof Pianificatore.creaPiano>>[]): void {
    const gr = (p: PkPianoAI) => p.gradino ? ' · gradino ' + p.gradino.g + (p.gradino.compresse ? ', ' + p.gradino.compresse.length + ' unità compresse' : '') + (p.gradino.fuori ? ', ' + p.gradino.fuori.length + ' fuori' : '') : '';
    // 19/12 (allineamento a): dopo «Crea» si arriva su oggi e l'avviso del carico resta sopra lo schermo: lo dice qui, con un pulsante per vederlo
    const fc = PianiAI.fraseCarico(), vedi = fc ? [{ testo: 'Vedi l’avviso', fn: () => document.querySelector('.pai-carico:not(.pai-carico-oggi)')?.scrollIntoView({ block: 'center', behavior: 'smooth' }) }] : [];
    if (rr.length > 1) { avviso(rr.length + ' piani creati: ' + rr.map(r => nomeMateria(r.piano!.vincoliAI.materiaCodice) + ' (' + r.piano!.statoFattibilita + gr(r.piano!) + ')').join(', ') + (fc ? '. ' + fc : '') + '.', fc ? 14000 : 9000, undefined, vedi.length ? vedi : undefined); return; }
    const r = rr[0], p = r.piano!, pg = p.programma;
    const lett = typeof MappaPiano !== 'undefined' ? descriviLetture(MappaPiano.letture()) : '';
    const az = [...(pg?.voci?.length ? [{ testo: 'Rapporto', fn: () => PianiAI.programma(p) }] : []), ...vedi];   // 157 allineamento 3
    const testoProg = (pg ? ' · programma: ' + (pg.applicato ? pg.escluse.length + ' unità fuori programma' : pg.motivo) : '') + (lett ? ' · ' + lett : '');
    avviso('Piano creato (' + p.statoFattibilita + gr(p) + (p.nota ? ' · ' + p.nota.slice(0, 200) : '') + ', fonte ' + (r.fonte === 'ai' ? 'AI · ' + r.chiamate + (r.chiamate > 1 ? ' chiamate' : ' chiamata') : 'indice locale · 0 token') + ')' + (r.segnali.attiva ? ' · +20% per le ipercorrezioni' : '') + (r.errore ? ' · AI non usata (' + IA.leggibile(r.errore) + '): piano dall’indice locale' : '')
      + (p.vincoliAI.personalizzata ? ' · Personalizzata, parametri L' : ' · L') + (p.livelloIntensita || '?') + (p.avvisiBio ? ' · ' + p.avvisiBio.join(' ') : '') + testoProg + (fc ? ' · ' + fc : ''), lett || fc ? 14000 : 9000, undefined,
      az.length ? az : undefined);
  }

  return { apri, critico, gradino };
})();
