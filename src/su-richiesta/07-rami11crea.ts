// 07-rami11crea.ts — N75.1 e N74 (31/12/2026, schizzo approvato dall'utente via B). Chunk crea-rami.js, solo a layout nuovo acceso.
// «Crea» in un foglio: Quiz e Flashcard in alto, due voci (la giornata, un argomento del piano) e il resto in «Altri modi». Qui c'è solo la scelta:
// le domande le fa la coda (CodaQuizUI) come da «Prepara la giornata», capitolo e pagine il foglio di sempre (QuizPiano).

interface Arg59 { p: PkPianoAI; u: UnitaPianoCoda; v?: VocePianoAI; /** domande pronte, di qualunque quiz */ n: number; /** quelle che la coda conta e completa (N78) */ f: number; /** quante ne sono state chieste (N120) */ c?: number }

const CreaRami = (() => {
  // Che cosa preparo: '' = quiz (la prima volta), 'carte', 'due'. L'ultima scelta resta su questo dispositivo
  let scelta = ''; try { scelta = localStorage.getItem('imc-crea') || ''; } catch (_) { /* finestra senza memoria */ }
  const cosa = () => ({ quiz: scelta !== 'carte', carte: scelta !== '' });
  const CSS = `.qp-indice .voce-sotto { align-self: flex-start; } .cr { display: flex; flex-direction: column; gap: 12px; --filo: color-mix(in srgb, var(--accento) 60%, var(--bg)); }
.cr-cosa { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; } .cr-cosa button { min-height: 48px; padding: 8px 4px; border-radius: var(--r-m); background: var(--sup2); color: var(--tenue); font-weight: 500; display: flex; align-items: center; justify-content: center; flex-wrap: wrap; gap: 8px; overflow-wrap:anywhere; min-width: 0; }
.cr-cosa [aria-pressed=true] { background: color-mix(in srgb, var(--accento) 14%, var(--sup)); color: var(--testo); box-shadow: inset 0 0 0 2px var(--accento); } .cr-cosa [aria-pressed=true] .ico { color: var(--accento-testo); }
.cr-capo { position: relative; background: var(--sup); box-shadow: var(--ombra); border-radius: var(--r-l); } .cr-capo::before { content: ""; position: absolute; left: 50%; top: -12px; height: 12px; margin-left: -1px; border-left: 2px solid var(--filo); }
.cr-r { display: flex; align-items: center; gap: 12px; width: 100%; min-height: 56px; padding: 8px 14px; text-align: left; color: inherit; border-radius: inherit; } .cr-r > span { flex: 1; min-width: 0; overflow-wrap:anywhere; } .cr-r b { display: block; font-weight: 500; line-height: 1.3; }
.cr small { display: block; font-size: var(--t-1); line-height: 1.35; color: var(--tenue); } .cr-r > .ico { flex: none; color: var(--accento-testo); } .cr-r > .ico:last-child { color: var(--tenue); }
.cr-r:active { background: color-mix(in srgb, var(--accento) 14%, var(--sup)); } .cr-capo > .cr-r { padding: 18px 16px; } .cr-capo > .cr-r b, .cr-arg h3 { font: 500 22px/1.2 var(--font-tit); } .cr-capo > .cr-r small, .cr-arg small { font-size: 15px; }
.cr-l { background: var(--sup); box-shadow: var(--ombra); border-radius: var(--r-m); overflow: hidden; } .cr-l > * + * { border-top: 1px solid var(--linea); } .cr-l > .cr-r { border-radius: 0; } .cr-l > .voce-lista { padding: 8px 14px; } .cr-l > .riga { padding: 6px 14px; min-height: 56px; flex-wrap: wrap; } .cr-l > .riga select { min-height: 44px; max-width: 100%; }
.cr-arg { padding: 16px; display: flex; flex-direction: column; gap: 12px; } .cr-arg h3 { font-size: 25px; margin: 0; overflow-wrap:anywhere; } .cr-arg .btn { width: 100%; min-height: 48px; justify-content: center; } .cr-arg p { margin: 0; font-size: 17px; font-weight: 600; } .cr-arg .cr-l { background: var(--sup2); box-shadow: none; }
.cr :not(.conCarte) > .cr-pronti.sola { display: none; } .cr > :empty { display: none; } .cr > .crea-indietro { margin: -8px 0; align-self: flex-start; } .cr-alt { min-height: 48px; color: var(--tenue); font-size: 15px; padding-inline: 4px; } .cr [aria-expanded=true] > .ico:last-child { transform: rotate(180deg); }
.cr-fila { display: flex; flex-direction: column; gap: 8px; padding-left: 28px; } .cr-g { position: relative; } .cr-g::before { content: ""; position: absolute; left: -17px; top: -8px; bottom: 0; border-left: 2px solid var(--filo); } .cr-g:last-child::before { bottom: auto; height: 20px; }
.cr-g::after { content: ""; position: absolute; left: -17px; top: 0; width: 17px; height: 17px; border: solid var(--filo); border-width: 0 0 2px 2px; border-bottom-left-radius: 12px; }
.cr-g h3, .cr-g summary { margin: 0; padding: 4px 4px 8px; font: 500 15px/1.4 var(--font-base); color: var(--tenue); } .cr-g summary, .cr-st summary { min-height: 44px; cursor: pointer; } .cr-st summary { padding-top: 10px; font-size: 15px; color: var(--tenue); }`;

  const stili = () => { if (!document.getElementById('cr-stili')) document.head.append(h('style', { id: 'cr-stili' }, CSS)); };
  /** I due tasti: almeno uno resta acceso. `poi` ridisegna ciò che ne dipende. */
  function tasti(poi: () => void): HTMLElement {
    stili(); const el = h('div.cr-cosa', { role: 'group', 'aria-label': 'Che cosa preparo' }), fai = () => { const c = cosa();
      el.replaceChildren(...([['quiz', 'Quiz'], ['carte', 'Flashcard']] as const).map(([k, t]) => h('button', { type: 'button', 'data-cosa': k, 'aria-pressed': String(c[k]), onclick: () => {
        const n = { ...c, [k]: !c[k] }; if (!n.quiz && !n.carte) { avviso('Almeno una delle due resta accesa.'); return; }
        scelta = !n.carte ? '' : n.quiz ? 'due' : 'carte'; try { localStorage.setItem('imc-crea', scelta); } catch (_) { /* vale finché la pagina è aperta */ }
        fai(); el.querySelector<HTMLElement>('[data-cosa=' + k + ']')!.focus({ preventScroll: true }); poi(); } }, icona(c[k] ? 'spunta' : k, 18), t))); };
    fai(); return el;
  }
  const ricorda = (v?: string) => { try { if (v !== undefined) localStorage.setItem('imc-crea-altri', v); return localStorage.getItem('imc-crea-altri'); } catch (_) { return ''; } };
  const riga = (t: string, s: Figlio, f: () => void, ic = '', a: Record<string, string> = {}, fr = 'dx') => h('button.cr-r', { type: 'button', onclick: f, ...a }, ic ? icona(ic, 20) : null, h('span', null, h('b', null, t), s ? h('small', null, s) : null), icona(fr, 18));
  const cfr = (a: string, b: string) => a < b ? -1 : +(a > b);
  const piani = () => (Studio.pkPiani() as PkPianoAI[]).filter(p => PianiAI.eAI(p));

  const nomeP = (p: PkPiano) => p.titolo.replace(/ entro .*$/, '');
  /** Gli argomenti dei piani, per data: la stessa lista di «Prepara la giornata». */
  async function argomenti(): Promise<Arg59[]> {
    await Promise.all([caricaStrumentiQuiz(), caricaChunk('giornata.js', () => typeof PreparaGiornata !== 'undefined')]);
    return (await Promise.all(piani().map(async p => { const fatte = await CodaQuiz.coperti(CodaQuiz.accountAttuale(), p.id); return PianificazioneQuiz.daPianoAI(p, (v, g) => Studio.dataVoce(v, g, p.id)).filter(u => u.micro.pagine0 || u.micro.fileId || u.primaData).map((u): Arg59 => {
      const v = p.giorni.flatMap(g => g.voci).find(x => x.uid === u.micro.id && !x.isRipassoFSRS && !x.speciale);
      const z = fatte.get(u.micro.id), f = z?.pronte || 0; return { p, u, v, f, c: z?.chieste, n: Math.max(v ? domande(p, v).length : 0, f) };
    }); }))).flat().sort((a, b) => cfr(a.u.primaData || '9', b.u.primaData || '9'));
  }
  const domande = (p: PkPianoAI, v: VocePianoAI) => quizUnita(p, v).flatMap(q => q.domande);
  const pagine = (a: Arg59) => a.u.micro.pagine0 ? pagTesto(a.u.micro.pagine0[0], a.u.micro.pagine0[1]) : '';
  /** Quante domande servono all'argomento (N78, la stessa regola della giornata) e quante ne farebbe la coda: un quiz fatto a parte basta se le ha tutte, ma non si completa. */
  const nec = (a: Arg59, q = 2) => typeof PianificazioneQuiz === 'undefined' ? 0 : PianificazioneQuiz.calcola({ modalita: 'auto', intensita: q as IntensitaQuiz, microstep: [a.u.micro], gia: new Map([[a.u.micro.id, { pronte: a.f, chieste: a.c }]]) }).totale, manca = (a: Arg59, q = 2) => { const s = nec(a, q); return a.n >= s ? 0 : s - a.f; };
  const pronte = (n: number) => plurale(n, 'domanda pronta', 'domande pronte');

  function apri(p0?: PkPiano, v0?: VocePiano): void {
    const corpo = h('div.modulo.cr'), pila: (() => void)[] = []; let quanto = 2, tutti: Promise<Arg59[]> | null = null, giro = 0;
    const lista = () => tutti || (tutti = argomenti()), via = (f: () => void) => () => { fg.chiudi(); f(); };
    const male = (e: unknown) => { console.warn('Crea', e); corpo.append(h('p.tenue', { role: 'status' }, 'Crea non disponibile: controlla la connessione.')); };
    /** Una schermata del foglio: titolo, «Indietro» se si viene da un'altra, fuoco sul titolo. */
    function mostra(t: string, ...c: Figlio[]): void {
      giro++; svuota(corpo); const tit = corpo.closest('dialog')?.querySelector<HTMLElement>('.foglio-titolo');
      corpo.append(...[pila.length > 1 ? h('button.btn-testo.crea-indietro', { type: 'button', onclick: () => { pila.pop(); pila[pila.length - 1](); } }, '‹ Indietro') : null, ...c].filter(Boolean) as Node[]);
      if (tit) { tit.textContent = t; if (pila.length > 1 || giro > 1) tit.focus({ preventScroll: true }); }
    }
    const va = (f: () => void) => { pila.push(f); f(); };

    /** «Altri modi»: chiuso, con dentro tutto ciò che c'era nel foglio di prima. `a` = l'argomento da cui si parte. */
    function altri(a?: Arg59, conto?: () => void): HTMLElement {
      const base = a?.v ? { pianoId: a.p.id, voceId: a.v.k, materia: nomeMateria(a.p.vincoliAI?.materiaCodice || materiaDi(a.v.k)) } : { materia: '' }, tit = a?.u.titolo || '';
      const qp = (modo: 'indice' | 'manuale') => via(() => conFontiStudio(() => void caricaChunk('quiz-piano.js', () => typeof QuizPiano !== 'undefined').then(() => QuizPiano.modo(modo, a?.p, a?.v), () => avviso('Quiz non disponibile: controlla la connessione.'))));
      const q = selettore([['1', 'Poche'], ['2', 'Normale'], ['3', 'Tante'], ['4', 'In base al tempo']], String(quanto), () => { quanto = +q.value; conto?.(); });
      const l = h('div.cr-l', { hidden: !!a || !ricorda() }, h('div.riga', null, h('label.riga-eti', { for: 'cr-q' }, 'Quante domande'), q), a || piani().length ? riga('Un capitolo', 'Dall’indice di un libro o di un PDF', qp('indice'), 'libri') : null, riga('Pagine scelte da me', '', qp('manuale'), 'matita'),
        riga('Un appunto o una mappa', '', () => va(() => void testi(base, tit)), 'appunti'), riga('Domande scritte da me', '', via(() => void CreaQuiz.leggero({ ...base, titolo: tit })), 'quiz'), riga('Un quiz già pronto', 'Un file sul tuo Drive', via(() => conImportaQuiz(() => ImportaQuiz.apri())), 'carica')); q.id = 'cr-q';
      const b = riga('Altri modi', '', () => { l.hidden = !l.hidden; if (l.hidden) ricorda(''); b.setAttribute('aria-expanded', String(!l.hidden)); }, '', { 'aria-expanded': String(!l.hidden) }, 'giu'); b.classList.add('cr-alt');
      l.addEventListener('click', e => { if ((e.target as HTMLElement).closest('.cr-r')) ricorda('1'); });   // chi crea da qui lo ritrova aperto la volta dopo: un tocco in meno
      return h('div', null, b, l);
    }
    const capo = (...x: Parameters<typeof riga>) => h('div.cr-capo', null, riga(...x));

    function inizio(): void {
      const ps = piani(), sotto = h('span', null, '');
      mostra('Crea', tasti(() => { /* il conto sta nelle schermate dopo */ }), ps.length ? capo('Prepara la giornata', sotto, giornata, 'cal') : capo('Un capitolo', 'Dall’indice di un libro o di un PDF', via(() => apriModo('indice')), 'libri'),
        ps.length ? capo('Un argomento del piano', 'Scegli quale', () => va(scegli), 'libri') : capo('Crea un piano', 'Dal tuo libro ai giorni di studio, fino all’esame', via(scegliPiano), 'cal'), altri());
      const g = giro, oggi = ymd(new Date());
      if (ps.length) lista().then(l => { if (g !== giro) return; const n = l.filter(a => a.u.primaData === oggi && manca(a, quanto)).length; sotto.textContent = 'Oggi: ' + (n ? plurale(n, 'argomento', 'argomenti') + ' da preparare' : 'niente da preparare'); }, () => { /* la riga resta senza conto, il tasto funziona */ });
    }
    const apriModo = (m: 'indice' | 'manuale') => conFontiStudio(() => void caricaChunk('quiz-piano.js', () => typeof QuizPiano !== 'undefined').then(() => QuizPiano.modo(m)));
    async function giornata(): Promise<void> {
      const ps = piani(), id = ps.length === 1 ? ps[0].id : await chiedi('Quale piano prepari?', ps.map(p => ({ testo: nomeP(p), valore: p.id }))); if (id) { fg.chiudi(); conGiornata(id); }
    }

    function scegli(): void {
      const el = h('div.cr-fila', { role: 'status' }, 'Preparo l’elenco…'); mostra('Un argomento', el); const g = giro;
      lista().then(l => { if (g !== giro) return; el.removeAttribute('role');
        const oggi = ymd(new Date()), domani = ymd(piuGiorni(new Date(), 1)), piu = piani().length > 1, date = [...new Set(l.map(a => a.u.primaData || ''))], poi = date.filter(d => d >= oggi);
        const sotto = (a: Arg59) => [piu ? nomeP(a.p) : '', pagine(a) || (a.u.micro.fileId ? '' : 'Pagine da scegliere'), a.n ? a.f && manca(a, quanto) ? plurale(a.n, 'domanda', 'domande') + ' su ' + nec(a, quanto) : pronte(a.n) : pagine(a) ? 'da preparare' : ''].filter(Boolean).join(' · ');
        const di = (d: string) => h('div.cr-l', null, l.filter(a => (a.u.primaData || '') === d).map(a => riga(a.u.titolo, sotto(a), () => va(() => uno(a)))));
        const nome = (d: string) => d === oggi ? 'Oggi' : d === domani ? 'Domani' : d ? maiuscola(new Date(d + 'T12:00:00').toLocaleDateString('it-IT', { weekday: 'long', day: 'numeric', month: 'long' })) : 'Senza data';
        const gruppo = (d: string) => h('section.cr-g', null, h('h3', null, nome(d)), di(d)), chiuse = (t: string, ds: string[]) => ds.length ? h('details.cr-g', null, h('summary', null, t + ' (' + ds.length + ')'), ds.map(d => [h('h3', null, nome(d)), di(d)])) : null;
        el.replaceChildren(...[...poi.slice(0, 3).map(gruppo), chiuse('Altre giornate', [...poi.slice(3), ...date.filter(d => !d)]), chiuse('Giornate passate', date.filter(d => d && d < oggi).reverse())].filter(Boolean) as Node[]);
        if (!l.length) el.append(h('p.tenue', null, 'Questo piano non ha argomenti con pagine: i quiz nascono dalle pagine del libro.'));
      }, male);
    }

    /** Un argomento: quante domande servono, e un tasto solo. */
    function uno(a: Arg59): void {
      const altre = a.n && a.v ? pronti(a) : null, box = h('div'), pg = pagine(a), un = a.p.unita.find(x => x.uid === a.u.micro.id), fo = un && fonteUnita(a.p, un), dove = fo ? fo.l.nome + ', ' : un?.nomeFile ? un.nomeFile + ', ' : '';
      const nq = a.v ? quizUnita(a.p, a.v).length : 0, conto = (): void => { const c = cosa(), m = manca(a, quanto), z = !m && c.carte && senza(a);
        const piu = c.carte && !z ? ', più le flashcard' : '', st = m && typeof PreparaGiornata !== 'undefined' ? PreparaGiornata.testoStima(m) : '';
        const t = m ? c.quiz || a.f ? plurale(m, 'domanda', 'domande') + (a.f ? ' da aggiungere' : '') + piu : 'Flashcard dalle domande' : pronte(a.n) + piu;
        const s = m ? !c.quiz ? 'Nascono dalle domande: preparo anche quelle, le ritrovi nei quiz.' : a.f ? 'Ora sono ' + a.f + ' su ' + nec(a, quanto) + '.' : a.n ? 'Hai già ' + (nq > 1 ? nq + ' quiz' : 'un quiz di ' + plurale(a.n, 'domanda', 'domande')) + ' su «' + a.u.titolo + '»: questo ne crea uno nuovo.' : ''
          : z ? NIENTE : c.carte ? 'Nascono dalle domande già pronte: non consumano token.' : '';
        altre?.classList.toggle('conCarte', !!m || c.carte && !(z && c.quiz));   // se il tasto non fa il quiz pronto, quello resta a un tocco qui sotto
        const ds = m && c.quiz && typeof PreparaGiornata !== 'undefined' ? PreparaGiornata.testoTempo(m) : '', p = h('p', { role: 'status' }, t, [s, ds].filter(Boolean).map(x => h('small', { style: { fontWeight: '400' } }, x)));
        box.replaceChildren(p, st ? h('details.cr-st', { open: m > 100 }, h('summary', null, 'Quanto consuma'), h('small', null, st)) : '',
          z && !c.quiz ? '' : h('button.btn', { type: 'button', style: { marginTop: '12px' }, onclick: (e: Event) => void fai(a, e.currentTarget as HTMLButtonElement) }, m ? a.f ? 'Completa' : 'Genera' : c.carte && !z ? 'Prepara le flashcard' : 'Fai il quiz')); };
      const testa = h('div', null, h('h3', null, a.u.titolo), h('small', null, pg ? dove + pg : 'Non so in quali pagine sta. I capitoli più vicini:'));
      if (pg || a.n) conto(); else vicini(a, box);
      mostra('Crea', tasti(() => { if (pg || a.n) conto(); }), h('div.cr-capo.cr-arg', null, testa, box), altre, altri(a, () => { if (pg || a.n) conto(); }));
    }
    /** Domande già pronte: le altre strade per farle (livello, nuove o sbagliate, tutto), le stesse del foglio di prima. */
    function pronti(a: Arg59): HTMLElement {
      const el = h('div'); void caricaChunk('quiz-piano.js', () => typeof QuizPiano !== 'undefined').then(() => { const r = QuizPiano.pronti(a.p, a.v!, f => via(f), () => uno(a)); el.append(h('div.cr-l.cr-pronti' + (r.length > 1 ? '' : '.sola'), null, r)); }, () => { /* resta «Fai il quiz» */ });
      return el;
    }
    async function fai(a: Arg59, b: HTMLButtonElement): Promise<void> {
      await caricaStrumentiQuiz(); const c = cosa(); if (manca(a, quanto)) {   // N78: prima di spendere si guarda se le domande sono già arrivate da un altro dispositivo
        const g = giro; b.disabled = true; b.textContent = 'Sincronizzo…'; const si = await CodaQuizUI.puoPartire(), z = (await CodaQuiz.coperti(CodaQuiz.accountAttuale(), a.p.id)).get(a.u.micro.id), x = z?.pronte || 0; if (g !== giro || !corpo.isConnected) return;
        if (!si || x > a.f) { a.f = Math.max(a.f, x); a.c = z?.chieste; a.n = Math.max(a.n, x); pila[pila.length - 1](); return; }
        fg.chiudi(); CodaQuizUI.apri({ pianoId: a.p.id, unita: [a.u.micro.id], carte: c.carte, intensita: String(quanto) }); return; }
      if (!c.carte || senza(a)) { void caricaChunk('quiz-piano.js', () => typeof QuizPiano !== 'undefined').then(() => QuizPiano.pronti(a.p, a.v!, f => via(f), () => uno(a))[0]?.click()); return; }
      diCarte(CodaQuizQualita.carteUnita(a.p.id, a.u.micro.id, a.u.titolo, domande(a.p, a.v!)), a.u.titolo);
    }
    /** Senza pagine: i capitoli più vicini, in tutti i libri della materia (N74.a). */
    function vicini(a: Arg59, box: HTMLElement): void {
      void caricaChunk('indice-libro.js', () => typeof IndiceArgomenti !== 'undefined').then(() => { const m = a.p.vincoliAI?.materiaCodice || '', t = libriScelta({ materia: m }), ls = t.filter(l => (l.indice || []).length), { v } = IndiceArgomenti.vicini(a.u.titolo, ls), nome = nomiLibri(ls);
        const apre = (l: LibroRec, i: number) => via(() => conFontiStudio(() => void caricaChunk('quiz-piano.js', () => typeof QuizPiano !== 'undefined').then(() => QuizPiano.daVoce(l, i, a.p, a.v))));
        box.append(v.length ? h('div.cr-l', null, v.slice(0, 4).map(({ l, i }) => riga(l.indice![i].capitolo, (ls.length > 1 ? nome(l) + ', ' : '') + pagineArgomento(l.indice!, i, IndiceArgomenti.fine(l.indice!, i), l), apre(l, i)))) : h('small', null, 'Nessun capitolo parla di «' + a.u.titolo + '»: aprilo da «Altri modi».')); }, male);
    }
    /** Il testo di un appunto o di una mappa. */
    async function testi(base: { materia: string; pianoId?: string; voceId?: string }, tit: string): Promise<void> {
      const g = giro; try { await caricaChunk('crea.js', () => typeof Crea !== 'undefined'); } catch (e) { male(e); return; } if (g !== giro) return;
      const k = base.voceId, ap = Appunti.tutti().filter(x => (x.testo || '').trim()), suo = (x: Appunto) => !!k && !!x.sub && (x.sub === k || x.sub.split('~')[2] === k.split('~')[2]);
      const fa = (x: Appunto) => via(() => { if (IA.unaChiave && !Dominio.senzaAI()) CreaQuiz.daTesto({ ...base, materia: base.materia || 'Generale', argomento: x.titolo || tit || 'Appunto', testoIncollato: x.testo, carte: cosa().carte }); else void CreaQuiz.leggero({ ...base, titolo: x.titolo || tit, appunto: x.id }); });
      const voci = [...ap.filter(suo), ...ap.filter(x => !suo(x))].slice(0, 40).map(x => riga(x.titolo || 'Appunto senza titolo', suo(x) ? 'Di questo argomento' : 'Appunto', fa(x), 'appunti')), d = Crea.dati();
      const mappe = Crea.fonti('quiz', d).filter(f => f.k === 'mappa').map(f => riga(f.titolo, 'Mappa' + f.sotto.replace(/^[^·]*/, ' ').trimEnd(), via(() => Crea.esegui('quiz', f)), 'mappa'));
      mostra('Un appunto o una mappa', voci.length || mappe.length ? h('div.cr-l', null, voci, mappe) : h('p.tenue', null, 'Nessun appunto con del testo e nessuna mappa: scrivine uno, poi torna qui.'));
    }

    const fg = foglio({ titolo: 'Crea', corpo, senzaBozza: true });
    if (!p0) { va(inizio); return; }
    corpo.append(h('p.tenue', { role: 'status' }, 'Preparo l’elenco…'));
    lista().then(l => { const a = l.find(x => x.p.id === p0.id && x.u.micro.id === (v0 as VocePianoAI).uid); if (corpo.isConnected) va(a ? () => uno({ ...a, v: v0 as VocePianoAI, n: Math.max(a.n, domande(a.p, v0 as VocePianoAI).length) }) : inizio); }, male);
  }
  const NIENTE = 'Da queste domande non nascono flashcard: hanno senso solo con le loro opzioni.';
  /** Nessuna domanda pronta può diventare una carta: si sa prima del tocco (0 token), così il tasto non promette ciò che non può fare. */
  const senza = (a: Arg59) => { const d = a.v ? domande(a.p, a.v) : []; return !!d.length && typeof FineQuiz !== 'undefined' && !FineQuiz.daPronte(d).length; };
  const diCarte = (n: number, t: string) => avviso(n ? plurale(n, 'flashcard pronta', 'flashcard pronte') + ' per «' + t + '».' : NIENTE);
  /** Le flashcard di un quiz fatto fuori dalla coda (capitolo, pagine, appunto): nel mazzo dell'unità, se ne ha una; se no in uno col suo nome. */
  async function carteQuiz(r: QCreato): Promise<void> {
    await caricaStrumentiQuiz(); const u = r.pianoId && ArchivioQuiz.uidDi(r); if (u) { diCarte(CodaQuizQualita.carteUnita(r.pianoId!, u, r.titolo, r.domande), r.titolo); return; }
    const c = FineQuiz.daPronte(r.domande), id = 'mz-' + r.id;
    if (c.length) { if (!Stato.rec.get(id)) Carte.nuovoMazzo(r.titolo, undefined, { id }); Carte.riempi(id, c.map(x => ({ f: x.f, r: x.r, tag: 'quiz' }))); }
    diCarte(c.length, r.titolo);
  }
  return { apri, tasti, cosa, stili, carteQuiz };
})();
