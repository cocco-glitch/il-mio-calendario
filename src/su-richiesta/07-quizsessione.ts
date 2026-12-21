// Checkpoint e strumenti locali del quiz. Nessuna chiamata AI o banca parallela.
const SessioneQuiz = (() => {
  const account = () => localStorage.getItem('imc-email') || '';
  const copia = <T>(x: T): T => JSON.parse(JSON.stringify(x));
  const propria = (r: SessioneQuizRec) => !r.acc || r.acc === String(JSON.parse(account() || '""')).toLowerCase();
  function leggi(id: string): SessioneQuizRec | undefined {
    const r = Stato.prendi<SessioneQuizRec>(id);
    return r && r.versione === 1 && r.dispositivo === Privacy.idDispositivo() && propria(r) ? copia(r) : undefined;
  }
  /** U-029: sessione non finita dello stesso quiz (scheda, micro, modo) su questo dispositivo: riaprire il quiz la riprende
   *  invece di ripartire da 1 con un tentativo nuovo. `ids`: le domande del quiz adesso; con altre domande (un sottoinsieme
   *  come «Domande 6–10», una domanda ripristinata o nascosta) è un altro quiz. */
  function aperta(scheda: string, micro: string, modo?: string, ids?: readonly string[]): SessioneQuizRec | undefined {
    const stesse = (r: SessioneQuizRec) => !ids || (r.dati.domande.length === ids.length && r.dati.domande.every(d => ids.includes(d.id)));
    const r = Stato.tutti<SessioneQuizRec>('quizsessione').filter(r => !r.deleted && r.versione === 1 && r.dispositivo === Privacy.idDispositivo() && propria(r)
      && r.scheda?.id === scheda && r.micro === micro && !r.info?.misto && Array.isArray(r.stato?.P) && r.stato.P.length > 0 && !r.stato.finito
      && (r.info?.modo || '') === (modo || '') && stesse(r)).sort((a, b) => b.updatedAt - a.updatedAt)[0];
    return r ? copia(r) : undefined;
  }
  async function riprendi(id: string): Promise<void> {
    const r = leggi(id); if (!r) { avviso('Sessione non disponibile su questo dispositivo.'); return; }
    if (r.info?.misto) {
      await caricaMotoreStudio();
      ComponiQuiz.riprendi(r); return;
    }
    await QuizApp.apri(r.pk, r.m, r.micro, r.scheda, r.generato ? () => r.dati.domande : undefined,
      { occh: r.info?.occh || 'Quiz ripreso', titolo: r.info?.titolo || r.scheda.titolo, ...r.info, sessione: r.id, strumenti: r.strumenti });
  }
  let attivo: HTMLElement | null = null, termina: (() => void) | undefined, rilascio = Promise.resolve();
  let avvisato = 0;
  /** Tiene «attivo» il quiz finché il suo visore resta nella pagina; `fine` scioglie il blocco. */
  const tieni = (el: HTMLElement, fine: () => void) => {
    attivo = el; const o = new MutationObserver(() => { if (!el.isConnected) termina?.(); });
    termina = () => { o.disconnect(); termina = undefined; attivo = null; fine(); };
    o.observe(document.body, { childList: true }); return true;
  };
  async function blocca(el: HTMLElement): Promise<boolean> {
    if (termina) { attivo?.remove(); termina(); await rilascio; }
    // U-203: senza Web Locks (pagina non sicura, iOS < 15.4) il quiz si apre lo stesso; manca solo il controllo tra finestre.
    if (!navigator.locks) { avvisato++ || avviso('Il browser non vede le altre finestre: un quiz alla volta.'); rilascio = new Promise(f => tieni(el, f)); return true; }
    return new Promise(ok => {
      rilascio = navigator.locks.request('imc-quiz-attivo-' + account(), { ifAvailable: true }, async lock => {
        if (!lock) return ok(false);
        await new Promise<void>(f => ok(tieni(el, f)));
      }).catch(e => { console.warn('Blocco quiz non disponibile', e); termina || ok(tieni(el, () => undefined)); });
    });
  }
  function collega(r: SessioneQuizRec, ctx: { leggi: () => StatoQuiz; vai: (n: number) => void; barra: HTMLElement; consegna: () => void }):
    { salva: (fai?: () => void) => void; aggiorna: () => void; disegna: () => void; nuova: () => void; } {
    const stato = h('span.tenue.piccolo', { role: 'status', 'aria-live': 'polite' }), barra = h('div.qz-strumenti.chips');
    // ⭐ Regola menu + tutorial (03/12): fuori restano Calcolo, Note, Tempo e Domande; il resto nel pannello «Strumenti», aperto o chiuso come l'hai lasciato.
    const altri = h('div.qz-strumenti.qz-altri.chips', { id: 'qz-altri' });
    const proprietario = account();
    if (!document.querySelector('[data-quiz-sessione]')) document.head.appendChild(h('link', { rel: 'stylesheet', href: 'quiz-sessione.css', 'data-quiz-sessione': '1' }));
    let dentro = false, revisione = 0;
    const salva = (fai?: () => void) => {
      if (dentro) { fai?.(); return; }
      if (account() !== proprietario) { stato.textContent = 'Account cambiato · riapri il quiz'; return; }
      dentro = true;
      const n = ++revisione; stato.textContent = 'Salvataggio…';
      const p = Stato.atomico(() => {
        if (fai) fai(); r.stato = copia(ctx.leggi()); Stato.salva(copia(r), true);
        const s=sessioneAperta(),i=s?.attiva,v=i===undefined?undefined:s?.voci[i];
        if(s && i!==undefined && v?.id===r.scheda.id && v.avviata!==undefined && !v.fatto && !v.esclusa && v.quizSessione!==r.id)
          Stato.salva({...s,voci:s.voci.map((x,k)=>k===i?{...x,quizSessione:r.id}:x)},true);
      });
      dentro = false;
      p.then(() => { if (n === revisione) { stato.textContent = 'Salvato'; riprova.hidden = true; } }, e => {
        console.warn('Checkpoint quiz non salvato', e);
        if (n === revisione) { stato.textContent = 'Non salvato · riprova'; riprova.hidden = false; }
      });
    };
    const bottone = (testo: string, fai: () => void) => h('button.chip', { type: 'button', onclick: fai }, testo) as HTMLButtonElement;
    const corrente = () => ctx.leggi().P[ctx.leggi().cur];
    const segna = bottone('Segna', () => { const x = corrente(); x.segnata = !x.segnata; salva(); aggiorna(); });
    function pannello(titolo: string, riempi: (d: HTMLDialogElement) => void): void {
      const prima = document.activeElement as HTMLElement | null;
      const d = h('dialog.qz-pannello', { 'aria-label': titolo }) as HTMLDialogElement;
      d.append(h('div.qz-pannello-testa', null, h('h2', null, titolo), bottone('Chiudi pannello', () => d.close())));
      riempi(d);
      d.addEventListener('close', () => { altri.insertBefore(stato, guida); d.remove(); salva(); if (prima?.isConnected) prima.focus(); }, { once: true });
      d.addEventListener('click', e => { if (e.target === d) { const b = d.getBoundingClientRect(); if (e.clientX < b.left || e.clientX > b.right || e.clientY < b.top || e.clientY > b.bottom) d.close(); } });
      document.body.appendChild(d); d.showModal();
    }
    function mostraNota(x: VoceQuiz, indice: number): void { pannello('Note rapide', d => {
      const campo = h('textarea', { rows: 8, 'aria-label': 'Nota della domanda', value: x.nota || '',
        oninput: () => { x.nota = campo.value; salva(); } }) as HTMLTextAreaElement;
      // v0.72: nota anche a penna (stessa pagina degli appunti a mano), modo ricordato sul dispositivo
      const penna = h('div.qz-nota-penna'); let pagina: ReturnType<typeof paginaMano> | null = null;
      const modi = schede('Modo della nota', [['testo', 'Tastiera'], ['penna', 'Penna']], 'imc-nota-modo', k => {
        campo.style.display = k === 'testo' ? '' : 'none'; penna.style.display = k === 'penna' ? '' : 'none';   // display: le regole dei pannelli battono [hidden]
        if (k === 'penna' && !pagina) void editorMano().then(() => { if (!pagina) pagina = paginaMano(penna, x.notaMano, () => { if (pagina) { x.notaMano = pagina.dati(); salva(); } }, 'quadretti'); });   // intervento G: editor al primo uso
      });
      const vuota = () => !campo.value.trim() && (!x.notaMano || manoVuota(x.notaMano));
      const promuovi = bottone('Salva come appunto', () => {
        if (vuota()) { avviso('Scrivi prima la nota.'); return; }
        if (x.appunto && Stato.prendi<Appunto>(x.appunto)) { avviso('Appunto già creato: le modifiche alla nota rapida non lo sovrascrivono.'); return; }
        const t = trovaScheda(x.d.sk), id = 'ap-' + r.id + '-' + indice;
        salva(() => {
          const a = Appunti.nuovo({ id, titolo: 'Dal quiz · ' + (t ? t.s.titolo : r.scheda.titolo), testo: campo.value,
            ...(x.notaMano && !manoVuota(x.notaMano) ? { mano: x.notaMano } : {}), ...(t ? { sub: t.k, micro: t.micro, subMano: 1 as const } : {}),
            origine: { tipo: 'quiz', scheda: x.d.sk, concetti: x.d.concetto ? [x.d.concetto] : [] } });
          // Scelta esplicita dell'appunto; nessuna carta implicita dal testo della nota.
          Stato.salva(a, true); x.appunto = id;
        });
        promuovi.textContent = 'Appunto creato';
      });
      d.append(h('p.tenue.piccolo', null, 'Si salva da sola. Diventa un appunto solo se lo chiedi.'), modi.barra, campo, penna, promuovi, stato);
      modi.avvia();
    }); }
    /** Schede a pillola (Tastiera/Penna, Tasti/Formule): l'ultima scelta resta su questo dispositivo. 144 allineamento 1: sono `.segmenti` (scivolo dell'evidenza). */
    function schede(nome: string, voci: [string, string][], chiave: string, mostra: (k: string) => void): { barra: HTMLElement; avvia: () => void } {
      const barra = h('div.segmenti.qz-schede', { role: 'tablist', 'aria-label': nome });
      const bt = voci.map(([k, t]) => h('button', { type: 'button', role: 'tab', onclick: () => scegli(k) }, t) as HTMLButtonElement);
      function scegli(k: string): void {
        localStorage.setItem(chiave, k);
        voci.forEach(([v], i) => { bt[i].setAttribute('aria-selected', String(v === k)); bt[i].classList.toggle('attivo', v === k); });
        mostra(k);
      }
      barra.append(...bt);
      return { barra, avvia: () => { const k = localStorage.getItem(chiave); scegli(voci.some(v => v[0] === k) ? k! : voci[0][0]); } };
    }
    const conNota = (x: VoceQuiz) => !!x.nota?.trim() || !!(x.notaMano && !manoVuota(x.notaMano));
    const icona = (simbolo: string, nome: string, fai: () => void) => h('button.chip.qz-icona', { type: 'button', 'aria-label': nome, title: nome, onclick: fai }, simbolo) as HTMLButtonElement;
    const note = icona('📝', 'Note rapide', () => mostraNota(corrente(), ctx.leggi().cur));
    const svolgimento = bottone('Svolgimento', () => pannello('Svolgimento dell’esercizio', d => {
      const x = corrente(); if (!x || ctx.leggi().consegnato) { d.close(); return; }
      const campo = h('textarea', { rows: 10, 'aria-label': 'Passaggi dello svolgimento', value: x.svolgimento || '', oninput: () => {
        if (ctx.leggi().consegnato) { campo.readOnly = true; campo.value = x.svolgimento || ''; return; }
        x.svolgimento = campo.value; salva();
      } }) as HTMLTextAreaElement;
      d.append(h('p.tenue.piccolo', null, 'Qui i passaggi; la risposta da consegnare va sotto la domanda.'), campo, stato);
    }));
    const istruzioneOrale = h('p.tenue.piccolo.qz-essenziale', null, 'Rispondi a voce e annota i punti esposti. Rubrica alla consegna.');
    const statoTasti: StatoCalcolatrice = { espr: '', sopra: '', fatto: false, sci: false };
    const calcolo = icona('🧮', 'Calcolo', () => pannello('Calcolo', d => {
      // v0.72: di base la calcolatrice a tasti (tipo iPhone); «Formule» = righe con variabili e unità
      const tasti = h('div'), formule = h('div');
      const modi = schede('Modo di calcolo', [['tasti', 'Tasti'], ['formule', 'Formule']], 'imc-calcolo-modo', k => {
        tasti.hidden = k !== 'tasti'; formule.hidden = k !== 'formule';
        if (k === 'tasti' && !tasti.childElementCount) caricaChunk('quiz-calcolatrice.js', () => typeof Calcolatrice < 'u')
          .then(() => Calcolatrice.monta(tasti, statoTasti), (e: Error) => { tasti.textContent = 'Calcolatrice non disponibile: ' + e.message; });
      });
      d.append(modi.barra, tasti, formule, stato); modi.avvia();
      d = formule as HTMLDialogElement;
      const campo = h('textarea', { rows: 7, 'aria-label': 'Espressioni di calcolo', value: r.calcolo,
        placeholder: 'm = 2\nm*9,81 =', oninput: () => { r.calcolo = campo.value; salva(); } }) as HTMLTextAreaElement;
      const esito = h('p.tenue.piccolo.calcolo-unita', { role: 'status', 'aria-live': 'polite' });
      const unita = () => { const x = campo.selectionStart === campo.selectionEnd ? Unita.diagnosi(campo.value, campo.selectionStart) : null; esito.textContent = x?.errore ? 'Conversione non eseguita: ' + x.errore + '.' : ''; };
      campo.addEventListener('input', unita); campo.addEventListener('click', unita);
      d.append(h('p.tenue.piccolo', null, 'Scrivi un’espressione con = e premi Invio. Gradi; unità: «72 km/h in m/s =».'),
        campo, calcoliInTesto(campo, () => { r.calcolo = campo.value; salva(); }, Unita.suggerisci), esito);
    }));
    const root=ctx.barra.closest<HTMLElement>('.visore'),corpo=root?.querySelector<HTMLElement>(':scope > .visore-dentro > .visore-corpo');
    const risposta = (x: VoceQuiz) => x.risposta !== undefined || (x.picked !== null && !x.daConf);
    const nomiCause = ['Non conoscevo il concetto', 'Ho confuso due formule', 'Ho letto male', 'Ho indovinato'];
    function causa(x: VoceQuiz, d: HTMLElement): void {
      const sel = h('select', { 'aria-label': 'Motivo dell’errore', 'data-libera': '', onchange: () => { x.causa = sel.value; salva(); } },
        h('option', { value: '' }, 'Scegli il motivo'), ...nomiCause.map(t => h('option', { value: t }, t))) as HTMLSelectElement;
      sel.value = x.causa || ''; d.appendChild(sel);
    }
    function riepilogo(soloDubbi = false): void {
      const s = ctx.leggi();
      pannello(soloDubbi ? 'Revisione dei dubbi' : 'Domande del quiz', d => {
        s.P.forEach((x, i) => {
          const dubbia = x.segnata || x.cert === 1 || x.cert === 2 || !!x.problema;
          if (soloDubbi && !dubbia) return;
          const et = (i + 1) + ' · ' + (risposta(x) ? 'Risposta salvata' : 'Da completare') + (dubbia ? ' · Dubbio' : '');
          if (!s.finito) d.appendChild(bottone(et + ' · ' + testoPiano(x.d.q), () => { d.close(); ctx.vai(i); }));
          else {
            const det = h('details', null, h('summary', null, et + ' · ' + testoPiano(x.d.q)),
              h('p', null, x.picked === null ? 'Senza risposta' : x.ok ? 'Risposta corretta' : 'Risposta errata'),
              h('p', null, 'Corretta: ' + (x.d.t === 'mcq' ? x.d.o![0] : x.d.show || 'Vedi rubrica')),
              h('p', null, Array.isArray(x.d.e) ? x.d.e.join('\n') : x.d.e));
            if (x.problema) det.appendChild(h('p', null, 'Segnalazione locale · ' + x.problema.tipo + ': ' + x.problema.testo));
            if (!x.ok && x.picked !== null) causa(x, det);
            d.appendChild(det);
          }
        });
      });
    }
    const naviga = bottone('Domande', () => riepilogo());
    const dubbi = bottone('Rivedi dubbi', () => riepilogo(true));
    const segnala = bottone('Segnala un problema', () => {
      const x = corrente(); if (!x) return;
      pannello('Segnala un problema', d => {
        const tipo = h('select', { 'aria-label': 'Tipo di problema' }, ...['Domanda ambigua', 'Risposta potenzialmente errata', 'Fonte o spiegazione', 'Altro']
          .map(t => h('option', { value: t }, t))) as HTMLSelectElement;
        const testo = h('textarea', { rows: 4, 'aria-label': 'Dettagli del problema', value: x.problema?.testo || '' }) as HTMLTextAreaElement;
        tipo.value = x.problema?.tipo || 'Domanda ambigua';
        d.append(h('p', null, 'Resta salvata in questo tentativo, solo su questo dispositivo.'), tipo, testo,
          bottone('Salva segnalazione', () => { x.problema = { tipo: tipo.value, testo: testo.value.trim() }; salva(); d.close(); aggiorna(); }),
          bottone('Rimuovi segnalazione', () => { delete x.problema; salva(); d.close(); aggiorna(); }));
      });
    });
    const evidenzia = bottone('Evidenzia selezione', () => {
      const p = root?.querySelector('.qz-domanda'), sel = window.getSelection(), x = corrente();
      if (!p || !sel?.rangeCount || sel.isCollapsed || !x) { avviso('Seleziona prima le parole nella domanda.'); return; }
      const range = sel.getRangeAt(0);
      if (!p.contains(range.startContainer) || !p.contains(range.endContainer)) { avviso('Seleziona solo il testo della domanda.'); return; }
      const prima = document.createRange(); prima.selectNodeContents(p); prima.setEnd(range.startContainer, range.startOffset);
      const da = prima.toString().length, a = da + range.toString().length;
      x.evidenze = [...(x.evidenze || []), { da, a }].sort((u, v) => u.da - v.da).reduce<{ da: number; a: number }[]>((v, t) => {
        const fine = v[v.length - 1]; if (fine && t.da <= fine.a) fine.a = Math.max(fine.a, t.a); else v.push({ ...t }); return v;
      }, []);
      sel.removeAllRanges(); salva(); disegna();
    });
    evidenzia.addEventListener('pointerdown', e => e.preventDefault());
    const cancellaEvidenze = bottone('Togli evidenziazioni', () => { delete corrente().evidenze; salva(); disegna(); });
    const pulito = bottone('Schermo pulito', () => { r.pulito = pulito.getAttribute('aria-pressed') !== 'true'; salva(); aggiorna(); });
    const tempo = bottone('Tempo', () => { r.timerChiuso = !r.timerChiuso; salva(); aggiornaTempo(); });
    tempo.classList.add('misto-tempo'); tempo.setAttribute('aria-label', 'Comprimi o espandi il timer');
    const media = h('span.tenue.piccolo.qz-media');
    const avvisati = new Set<number>();
    // 19/12 (Fase 1, 145.3): la simulazione a tempo tiene lo schermo acceso finché non è consegnata, come la vecchia da file;
    // si lascia alla consegna o a quiz chiuso (al più 1 s dopo). Chiave per sessione: un altro quiz aperto non lo rilascia; un blocco valido non si richiede.
    function aggiornaTempo(): void {
      const s = ctx.leggi(), corre = !!r.limite && !s.finito && !s.consegnato;
      Schermo.tieni('sim:' + r.id, corre);
      if (!s.P.length || account() !== proprietario) return;
      const secondi = Math.max(0, Math.ceil(((r.limite || Date.now()) - (r.limite ? Date.now() : r.inizio)) / 1000));
      tempo.textContent = r.timerChiuso ? 'Mostra tempo' : (r.limite ? 'Resta ' : '') + Math.floor(secondi / 60) + ':' + String(secondi % 60).padStart(2, '0');
      tempo.setAttribute('aria-expanded', String(!r.timerChiuso));
      if (corre) for (const k of [10, 1]) if (secondi < k * 60 && r.limite! - r.inizio > k * 60000 && !avvisati.has(k)) {
        avvisati.add(k); avviso(k === 1 ? 'Manca 1 minuto' : 'Mancano 10 minuti');
      }
      if (corre && !secondi) { avviso('Tempo scaduto: consegna automatica. Le non risposte contano come errate.'); ctx.consegna(); }
    }
    const tick = window.setInterval(() => { if (root?.isConnected) aggiornaTempo(); else { clearInterval(tick); Schermo.tieni('sim:' + r.id, false); } }, 1000);
    function disegna(): void {
      const p = root?.querySelector<HTMLElement>('.qz-domanda'), x = corrente(); if (!p || !x) return;
      // Gli offset riguardano il testo visibile, comprese formule con pedici/apici. Mai HTML da input.
      p.querySelectorAll('mark').forEach(m => m.replaceWith(...m.childNodes)); p.normalize();
      const walk = document.createTreeWalker(p, NodeFilter.SHOW_TEXT), nodi: { n: Text; da: number }[] = []; let n: Node | null, pos = 0;
      while ((n = walk.nextNode())) { nodi.push({ n: n as Text, da: pos }); pos += n.textContent?.length || 0; }
      for (const { n, da } of nodi.reverse()) for (const e of [...(x.evidenze || [])].reverse()) {
        const inizio = Math.max(0, e.da - da), fine = Math.min(n.length, e.a - da);
        if (fine <= inizio) continue;
        const testo = n.splitText(inizio); testo.splitText(fine - inizio); const m = document.createElement('mark'); testo.replaceWith(m); m.appendChild(testo);
      }
      const s = ctx.leggi();
      if (s.mq === 'esame' && !s.consegnato) {
        const campo = root?.querySelector<HTMLInputElement | HTMLTextAreaElement>('#qz-ans');
        if (campo && x.risposta !== undefined) campo.value = x.bozza || String(x.risposta);
      }
      if (x.picked !== null && x.ok === false && !root?.querySelector('[data-causa-quiz]')) {
        const box = h('div', { 'data-causa-quiz': '1' }, h('p', null, 'Cosa ti ha tratto in inganno? (facoltativo)')); causa(x, box);
        root?.querySelector('#qz-why')?.appendChild(box);
      }
      aggiorna();
      aggiornaTempo();
    }
    let fonte:HTMLElement|undefined,principale:HTMLElement|undefined,liberaFonte:(()=>void)|undefined,schedaFonte='';
    const libro=bottone('Libro',()=>{if(fonte)chiudiLibro();else apriLibro();});
    const citazione=bottone('Apri pagina citata',()=>{void apriCitazione();});
    async function apriCitazione():Promise<void> {
      const x=corrente(),rif=x?.d.sourceRef;if(!x || !rif)return;
      try{
        await caricaFontiStudio();if(!root?.isConnected || corrente()!==x)return;
        const id=r.info?.fontiStudio?.[x.d.sk]?.libro;
        const libri=Stato.tutti<LibroRec>('libro').filter(l=>l.id===id || l.id===rif.libro || l.nome.trim().toLowerCase()===rif.libro?.trim().toLowerCase());
        if(libri.length!==1)throw Error('Identifica un solo libro corrispondente alla citazione.');
        FontiStudio.paginaCitata(libri[0],rif);
        chiudiLibro(false);r.citazioneAperta={domanda:x.d.id,libro:libri[0].id,fonte:{...rif}};apriLibro();
      }catch(e){avviso(e instanceof Error?e.message:String(e));}
    }
    const aiutoFonte=h('span.tenue.piccolo');
    function annotaConsultazione():void {
      const s=ctx.leggi(),x=corrente();
      if(!s.finito && x && x.picked===null && !x.consultataFonte && fonte?.querySelector('canvas')){x.consultataFonte=true;salva();}
      aiutoFonte.textContent=x?.consultataFonte?'Con consultazione del libro · esclusa dalla padronanza autonoma':'';
    }
    function chiudiLibro(memoria=true):void {
      liberaFonte?.();liberaFonte=undefined;fonte?.remove();fonte=undefined;schedaFonte='';root?.classList.remove('qz-con-fonti');
      if(principale && corpo){while(principale.firstChild)corpo.insertBefore(principale.firstChild,principale);principale.remove();principale=undefined;}
      libro.setAttribute('aria-expanded','false');if(memoria){r.libroAperto=false;delete r.citazioneAperta;salva();if(libro.isConnected)libro.focus();}
    }
    function apriLibro():void {
      if(!root || !corpo || fonte || !corrente())return;
      const sk=corrente().d.sk,t=trovaScheda(sk),c=t || (r.pk?{pk:r.pk,m:r.m,micro:r.micro,s:r.scheda}:null);
      if(!c){avviso('Collega un PDF dalla scheda per consultarlo qui.');return;}
      schedaFonte=sk;principale=h('div.qz-corpo-principale');while(corpo.firstChild)principale.appendChild(corpo.firstChild);corpo.appendChild(principale);
      const larghezza = h('input', { type: 'range', min: 33, max: 60, value: 40, 'aria-label': 'Larghezza del pannello Libro' }) as HTMLInputElement;
      larghezza.oninput = () => corpo.style.setProperty('--qz-libro-larghezza', larghezza.value + '%');
      corpo.style.setProperty('--qz-libro-larghezza', larghezza.value + '%');
      const testata = h('div.qz-libro-testa', null, h('b', null, 'Libro'), h('label.qz-libro-larghezza', null, 'Larghezza ', larghezza), bottone('Chiudi libro', () => chiudiLibro()));
      const contenuto=h('div'),qui=h('aside.qz-libro',{'aria-label':'Libro di consultazione'},testata,contenuto);
      fonte=qui;corpo.appendChild(qui);root.classList.add('qz-con-fonti');libro.setAttribute('aria-expanded','true');r.libroAperto=true;salva();
      const rif=r.info?.fontiStudio?.[sk],cit=r.citazioneAperta?.domanda===corrente().d.id?r.citazioneAperta:undefined;
      caricaFontiStudio().then(()=>{
        if(fonte!==qui || !root.isConnected)return;
        liberaFonte=FontiStudioUI.apri(c.pk,c.m,c.micro,c.s,{contenitore:contenuto,soloFonte:true,libro:cit?.libro || rif?.libro,chiave:rif?.chiave,citazione:cit?.fonte,alPagina:annotaConsultazione,
          suLibro:id=>{if(!root.isConnected || fonte!==qui || r.info?.fontiStudio?.[sk]?.libro===id)return;
            r.info={occh:r.info?.occh || 'Quiz',titolo:r.info?.titolo || r.scheda.titolo,...r.info,fontiStudio:{...r.info?.fontiStudio,[sk]:{libro:id,chiave:rif?.chiave || sk}}};salva();}});
      }).catch(e=>{if(fonte===qui){chiudiLibro();avviso('Libro non disponibile: '+String(e));}});
    }
    const fineVista=new MutationObserver(()=>{if(!root?.isConnected){chiudiLibro(false);fineVista.disconnect();}});
    fineVista.observe(document.body,{childList:true});
    // allineamento R5 3 (16/12): il tocco sulla foto della pagina (quiz-foto.js) apre qui il pannello «Libro» su quella pagina
    root?.addEventListener('qz-pagina',e=>{const x=corrente();if(!x || libro.hidden)return;e.preventDefault();chiudiLibro(false);r.citazioneAperta={domanda:x.d.id,...(e as CustomEvent).detail};apriLibro();});
    const riprova = bottone('Riprova salvataggio', () => salva());
    // A169/A171/A172/A173: preferenze di lettura del dispositivo, mai sincronizzate né legate alla padronanza.
    type Pref = PrefQuiz;
    const leggiPref = (): Pref => { let p = {}; try { p = JSON.parse(localStorage.getItem('imc-quiz-preferenze') || '{}'); } catch (_) { /* predefinite */ } return { testo: 0, senzaStat: false, calmo: false, vibra: true, ...p }; };
    let pref = leggiPref(), risposte = -1;
    const applica = () => { if (!root) return; for (const k of [1, 2]) root.classList.toggle('qz-testo-' + k, pref.testo === k);
      root.classList.toggle('qz-senza-stat', pref.senzaStat); root.classList.toggle('qz-calmo', pref.calmo); };
    // K-15: il contenuto del pannello sta nel chunk quiz-configura (quiz-sessione.js è al tetto di 12 KB)
    const lettura = bottone('Lettura', () => pannello('Preferenze di lettura', d => void caricaChunk('quiz-configura.js', () => typeof pannelloLettura < 'u')
      .then(() => pannelloLettura(d, pref, nuove => { pref = { ...pref, ...nuove }; localStorage.setItem('imc-quiz-preferenze', JSON.stringify(pref)); applica(); }))));
    const apriAltri = (si: boolean) => { altri.hidden = !si; menu.setAttribute('aria-expanded', '' + si); localStorage.setItem('imc-quiz-strumenti', si ? '1' : ''); };
    const menu = icona('⋯', 'Strumenti', () => apriAltri(altri.hidden));
    menu.classList.add('qz-menu'); menu.setAttribute('aria-controls', 'qz-altri');
    const guida = bottone('Come si usa', () => conAiuti(() => Aiuti.uno('quizstrumenti', true)));
    apriAltri(!!localStorage.getItem('imc-quiz-strumenti'));
    for (const el of [naviga, dubbi, pulito, tempo, stato, riprova, segna, note, calcolo, libro, citazione, svolgimento, menu, guida, lettura]) el.classList.add('qz-essenziale');
    riprova.hidden = true;
    ctx.barra.append(barra, altri);
    // 14/12 (voce 79): «⋯» sulla riga del titolo, come il menu di una barra d'app: con timer oltre 10:00 o domande a 3 cifre andava a capo
    ctx.barra.before(menu);
    // Tutorial al primo uso, ancorato a «Strumenti»: Aiuti.uno salta se già visto; nei test automatici solo con __aiutiAuto, come gli altri aiuti
    const aiuto = (id: string) => { if (!navigator.webdriver || (window as unknown as { __aiutiAuto?: boolean }).__aiutiAuto) setTimeout(() => conAiuti(() => Aiuti.uno(id), true), 700); };
    aiuto('quizstrumenti');
    function aggiorna(): void {
      const s = ctx.leggi();
      const fatte = s.P.filter(risposta).length; applica();
      // D3: il pilota decora dopo il disegno (la promessa arriva a disegno finito, anche sul risultato). 19/12: sempre, niente più aspetto classico
      if (root) caricaChunk('quiz-pilota.js', () => typeof QuizPilota < 'u').then(() => QuizPilota.disegna(root, ctx.leggi()), () => undefined);
      if (risposte >= 0 && fatte > risposte && pref.vibra && !s.finito) try { navigator.vibrate?.(12); } catch (_) { /* non supportata */ }
      // 11/12 notte, variante L blocco 3: dopo una risposta il fumetto su «Perché ho sbagliato»; Aiuti.uno salta se il tasto non c'è (risposta giusta) o se è già visto
      if (risposte >= 0 && fatte > risposte) aiuto('perche');
      risposte = fatte;
      segna.textContent = corrente()?.segnata ? 'Togli contrassegno' : 'Segna';
      segna.setAttribute('aria-pressed', String(!!corrente()?.segnata));
      // v0.72 (decisione utente 03/12): Calcolo e Note sempre visibili, anche in esame
      const ammesso=s.finito || (r.strumenti.fonti ?? s.mq!=='esame');libro.hidden=!ammesso;
      citazione.hidden=!ammesso || !corrente()?.d.sourceRef?.pagina;
      if(r.citazioneAperta && corrente() && r.citazioneAperta.domanda!==corrente().d.id){delete r.citazioneAperta;chiudiLibro(false);}
      if(fonte && (!ammesso || schedaFonte!==corrente()?.d.sk))chiudiLibro(!ammesso);
      if(ammesso && r.libroAperto && !fonte && corrente())apriLibro();
      annotaConsultazione();
      const pulitoAttivo = r.pulito ?? (!!r.info?.misto?.esame && !s.finito);
      root?.classList.toggle('qz-pulito', pulitoAttivo); pulito.textContent = pulitoAttivo ? 'Mostra strumenti' : 'Schermo pulito';
      pulito.setAttribute('aria-pressed', String(pulitoAttivo));
      naviga.textContent = 'Domande · ' + s.P.filter(x => !risposta(x)).length;
      const nd = s.P.filter(x => x.segnata || x.cert === 1 || x.cert === 2 || x.problema).length;
      dubbi.textContent = 'Rivedi dubbi (' + nd + ')'; dubbi.disabled = !nd;
      const tempi = s.P.filter(x => risposta(x) && x.ms !== undefined);
      media.textContent = tempi.length ? 'Media: ' + Math.round(tempi.reduce((n, x) => n + (x.ms || 0), 0) / tempi.length / 1000) + ' s/domanda' : 'Media: nessuna risposta';
      tempo.hidden = s.finito || !!s.consegnato;
      svolgimento.hidden = s.finito || !!s.consegnato || r.info?.misto?.formato !== 'scritta';
      istruzioneOrale.hidden = s.finito || !!s.consegnato || r.info?.misto?.formato !== 'orale';
      for (const el of [evidenzia, cancellaEvidenze, segnala]) el.hidden = s.finito;
      barra.replaceChildren(calcolo, note, tempo, naviga, svolgimento, riprova, istruzioneOrale);
      // U-080: 4 gruppi con titolo (≤4 azioni ciascuno, regola ⭐ menu); un gruppo senza azioni visibili non mostra il titolo
      const g = (t: string, ...x: HTMLElement[]) => x.some(e => !e.hidden) ? [h('span.qz-gruppo', null, t), ...x] : x;
      altri.replaceChildren(...g('Domanda', ...(s.finito ? [] : [segna]), evidenzia, cancellaEvidenze, segnala),
        ...g('Rivedi', dubbi, ...(s.finito && s.P.some(x => conNota(x)) ? [bottone('Rivedi note', () => pannello('Note del quiz', d => {
          s.P.forEach((x, i) => { if (conNota(x)) d.appendChild(bottone('Domanda ' + (i + 1), () => { d.close(); mostraNota(x, i); })); });
        }))] : [])), ...g('Fonti', libro, citazione), aiutoFonte, ...g('Vista', pulito, lettura, guida), media, stato);
    }
    aggiorna();
    return { salva, aggiorna, disegna, nuova: () => {
      r.id = 'qs-' + uid(); r.inizio = Date.now(); r.calcolo = ''; avvisati.clear();
      r.limite = r.info?.misto?.esame && r.info.misto.minuti ? r.inizio + r.info.misto.minuti * 60000 : undefined;
    } };
  }
  return { leggi, aperta, riprendi, collega, blocca };
})();
