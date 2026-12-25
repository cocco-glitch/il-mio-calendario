// Blocco 4: lettura dei dati esistenti, senza nuovi punteggi o previsioni d'esame.
const Preparazione = (() => {
  type Scheda = ReturnType<typeof tutteLeSchede>[number];
  type Riga = { scheda: Scheda; concetto: RigaMatrice };
  const account = () => localStorage.getItem('imc-email') || '';
  const lavoro = (v: VoceSessione) => v.tipo !== 'pausa';
  function secondi(s: SessioneRec, ora = Date.now()): number {
    return [...s.voci, ...s.differite || []].filter(lavoro).reduce((n, v) => n + Math.min((v.minPrevisti || v.min) * 180, (v.sec || 0)
      + (!s.chiusa && s.pausaDal === undefined && v.avviata !== undefined ? Math.max(0, Math.round((ora - v.avviata) / 1000)) : 0)), 0);
  }
  /** Redesign 15/12: «verifiche di concetto/giorno: N» sembrava una media al giorno; è un totale in cui ogni concetto conta una volta al giorno (07-concetti, `ver`). */
  const settimanaTesto = (n: number, dove = '') => 'Negli ultimi 7 giorni: ' + (n ? n + (n === 1 ? ' verifica' : ' verifiche') + ' di concetto' + dove + ' (ogni concetto conta una volta al giorno).' : 'nessuna verifica di concetto' + dove + '.');
  function riempiOggi(el: HTMLElement): void {
    if (!el.isConnected) return;
    const acc = account(), g = ymd(oggi()), da = ymd(piuGiorni(oggi(), -6));
    const n = Stato.tutti<MemoriaCon>('memoria').filter(m => m.er?.startsWith('con:') && !m.ripiego)
      .reduce((n, m) => n + (m.ver || []).filter(v => v[0] >= da && v[0] <= g).length, 0);
    el.appendChild(h('p.tenue.piccolo', { 'data-prep': 'settimana-oggi' }, settimanaTesto(n)));
    const s = sessioneAperta(); if (!s) return;
    const tempo = h('p.tenue.piccolo', { 'data-prep': 'tempo-oggi' }); el.appendChild(tempo);
    const aggiorna = () => {
      const r = sessioneAperta(); if (!el.isConnected || account() !== acc || r?.id !== s.id) { clearInterval(timer); return; }
      const sec = secondi(r); tempo.textContent = 'Tempo attivo: ' + Math.floor(sec / 60) + ' min ' + sec % 60 + ' s · ' + (r.pausaDal !== undefined ? 'in pausa' : 'pause escluse');
    };
    const timer = window.setInterval(aggiorna, 1000); aggiorna();
  }
  /** A144–A147: dai tentativi registrati (statq.confidenceLog, ultimi 30 per domanda dal 06/12, prima 10). Il primo tentativo conta solo se il registro è completo. */
  function statistiche(st: StatQ[], ids: Set<string>, g: string) {
    const qs = st.filter(x => !x.deleted && ids.has(x.sk) && x.n > 0), primo = [0, 0], ultimo = [0, 0], tempi = new Map<string, number[]>(), giorni: [string, number, number][] = [];
    for (let i = 13; i >= 0; i--) giorni.push([ymd(piuGiorni(daDt(g), -i)), 0, 0]);
    for (const q of qs) {
      const log = q.confidenceLog || [];
      if (log.length && log.length === q.n) { primo[1]++; if (log[0].corretto) primo[0]++; }
      ultimo[1]++; if (q.esito) ultimo[0]++;
      for (const t of log) { if (t.tempoRispostaMs > 0) { const l = tempi.get(q.sk) || []; l.push(t.tempoRispostaMs); tempi.set(q.sk, l); }
        const d = giorni.find(x => x[0] === t.ts.slice(0, 10)); if (d) { d[2]++; if (!t.corretto) d[1]++; } }
    }
    return { primo, ultimo, giorni, tempi: [...tempi.entries()].map(([sk, l]) => ({ sk, s: Math.round(l.reduce((a, b) => a + b, 0) / l.length / 1000), n: l.length })).sort((a, b) => b.s - a.s) };
  }
  function apri(piano?: PkPiano): void {
    const acc = account(), corpo = h('div.modulo.preparazione'), stato = h('p.tenue', { role: 'status' });
    const pianiAttuali = () => piano ? [Studio.pkPiani().find(p => p.id === piano.id) || piano] : [...Studio.pianiAttivi(), ...Studio.pianiVirtuali()];
    // 24/12 (N16): nei piani intelligenti ogni argomento ha molte voci (lezione a parti, quiz, ripassi): `a` è l'argomento, e si conta quello. Negli altri piani voce = argomento
    const vociPiano = (piani: PkPiano[]) => piani.flatMap(p => p.giorni.flatMap(g => g.voci.filter(v => !v.speciale).map(v => ({ v, p, a: PianiAI.eAI(p) && v.uid ? chiaveArg(v.k) : v.k, data: Studio.dataVoce(v, g, p.id) }))));
    const chiaveArg = (k: string) => k.split('~').slice(0, 3).join('~');
    /** Argomenti dei piani intelligenti: anche quelli senza voci (non ci stavano), se la lezione è finita (come i «già fatti» di Ricalcola) e se hanno le pagine. */
    const argomentiAI = (piani: PkPiano[]) => piani.filter(PianiAI.eAI).flatMap(p => {
      const uu = p.unita.concat(p.unitaFuori || []), via = new Set((p.lezioniFuori || []).concat((p.unitaFuori || []).map(u => u.uid))), lez = new Map<string, boolean>(); let base = p.vincoliAI.materiaCodice + '~' + p.id.replace(/^ai-/, '');
      for (const g of p.giorni) for (const v of g.voci) if (v.uid) { base = v.k.split('~').slice(0, 2).join('~'); if (v.livelloCognitivo === 1 && !v.isRipassoFSRS) lez.set(v.uid, lez.get(v.uid) !== false && Studio.stepFatto(v.k, p)); }
      return uu.map(u => ({ a: base + '~' + u.uid, fatto: !via.has(u.uid) && lez.get(u.uid) !== false, pagine: !!u.fileId }));
    });
    const pianiIniziali = pianiAttuali();
    const materie = [...new Set([...tutteLeSchede().map(x => x.mat.m), ...vociPiano(pianiIniziali).map(x => materiaDi(x.v.k)),
      ...pianiIniziali.flatMap(p => (p.copertura || []).map(r => r.m))].filter(Boolean).map(materiaUnica))];
    const esami = esamiNoti().filter(e => giorniA(e.data) >= 0).sort((a, b) => a.data.localeCompare(b.data));
    const esame = esami[0];
    const sel = h('select', { 'aria-label': 'Materia della preparazione' }, h('option', { value: '' }, 'Tutte le materie'),
      materie.map(m => h('option', { value: m }, nomeMateria(m)))) as HTMLSelectElement;
    const mia = (m: string) => !sel.value || materiaUnica(m) === sel.value, m0 = esame?.materie?.length === 1 ? materiaUnica(esame.materie[0]) : '';
    if (materie.includes(m0)) sel.value = m0;
    const dati = h('div.preparazione-dati'); let giro = 0, ver = Stato.ver;
    let smetti = () => {};
    const fs = foglio({ titolo: 'Preparazione e programma', etichettaSalva: 'Chiudi', senzaBozza: true, salva: () => {}, corpo, allaChiusura: () => { giro++; smetti(); } });
    smetti = Stato.ascolta(() => {
      if (account() !== acc) { fs.chiudi(); return; }
      // 04/12: un salvataggio DURANTE la lettura (sync, statistiche) rilegge da solo (max 3 volte), non lascia il foglio vuoto
      if (ver !== Stato.ver) { if (leggo && rifai < 3) { rifai++; rileggi(); return; }
        // 09/12: aperta all'avvio prima che i dati siano caricati, mostrava «Nessuna scheda» e poi restava su «Dati cambiati»: un riepilogo vuoto si rilegge da solo
        if (vuoto && !leggo) { rileggi(); return; }
        ver = Stato.ver; giro++; dati.replaceChildren(); stato.textContent = 'Dati cambiati: aggiorna il riepilogo.'; }
    });
    let leggo = false, rifai = 0, vuoto = false;
    const attuale = (n: number) => n === giro && account() === acc && corpo.isConnected;
    async function aggiorna(): Promise<void> {
      const n = ++giro; ver = Stato.ver;
      if (account() !== acc) { fs.chiudi(); return; }
      dati.replaceChildren(); stato.textContent = 'Leggo le domande disponibili…'; leggo = true;
      const piani = pianiAttuali(), voci = vociPiano(piani);
      const argAI = argomentiAI(piani).filter(x => mia(materiaDi(x.a))), fattiAI = new Set(argAI.filter(x => x.fatto).map(x => x.a));
      const chiavi = new Set(voci.map(x => x.a).concat(argAI.map(x => x.a)));
      const schede = tutteLeSchede().filter(x => mia(x.mat.m) && (!piano || chiavi.has(x.sub.k)));
      const senzaSchede = [...chiavi].filter(k => mia(materiaDi(k)) && !schede.some(x => x.sub.k === k)).length;
      const mem = Stato.tutti<MemoriaCon>('memoria').filter(m => m.er?.startsWith('con:'));
      const g = ymd(oggi()), righe: Riga[] = [], domande = new Map<string, DomB[]>(); let ignote = 0, senzaConcetti = 0, primaIgnota: [string, unknown] | undefined;
      for (const x of schede) {
        if (!attuale(n)) return;
        try {
          const b = await Banca.scheda(x.pk, x.mat.m, x.mi.n, x.s, true);
          if (!attuale(n)) return;
          domande.set(x.s.id, b.domande);
          const rr = Concetti.matrice(x.s.id, x.s.titolo, b.focus || '', b.domande.map(d => ({ id: d.id, q: d.q,
            giusta: d.t === 'mcq' && d.o ? d.o[0] : String(d.show || ''), spieg: Array.isArray(d.e) ? d.e.join(' ') : String(d.e || ''), concetto: d.concetto, cit: d.cit, sourceRef: d.sourceRef })), mem, g, Locale, titoloCitato).filter(r => !r.ripiego);
          if (!rr.length) senzaConcetti++;
          rr.forEach(concetto => righe.push({ scheda: x, concetto }));
        } catch (e) { if (!ignote++) primaIgnota = [x.s.id, e]; }   // U-140: un solo avviso alla fine, non uno per scheda
      }
      if (!attuale(n)) return;
      if (primaIgnota) console.warn('Preparazione: ' + ignote + ' schede senza domande disponibili qui (prima: ' + primaIgnota[0] + ')', primaIgnota[1]);
      // I dati possono cambiare durante la lettura della banca: non presentare una fotografia mista.
      if (ver !== Stato.ver) {
        if (rifai++ < 3) { rileggi(); return; }
        leggo = false; stato.textContent = 'Le verifiche sono cambiate: aggiorna il riepilogo.'; return;
      }
      leggo = false; rifai = 0; vuoto = !schede.length && !argAI.length;
      const tot = righe.length, consolidati = righe.filter(r => r.concetto.p.stato === 'consolidato').length;
      const mai = righe.filter(r => r.concetto.p.stato === 'non_verificato').length;
      const deboli = righe.filter(r => ['da_studiare', 'da_consolidare'].includes(r.concetto.p.stato)).length;
      const coperti = righe.filter(r => r.concetto.domande >= Concetti.MIN_AFFIDABILE).length;
      const incomplete = ignote + senzaConcetti + senzaSchede;
      const programma = new Set([...chiavi].filter(k => mia(materiaDi(k))));
      const materiali = new Set(argAI.filter(x => x.pagine).map(x => x.a));
      for (const x of schede) {
        programma.add(x.sub.k);
        if (x.s.pagine?.trim() || x.s.slide?.trim() || x.s.file || x.s.altri?.length || x.s.sorgenteRef) materiali.add(x.sub.k);
      }
      const pochi = righe.filter(r => r.concetto.domande < Concetti.MIN_AFFIDABILE);
      const stati = new Map<StatoConcetto, number>();
      for (const { concetto } of righe) stati.set(concetto.p.stato, (stati.get(concetto.p.stato) || 0) + 1);
      const barra = (nome: string, valore: number, massimo: number) => h('progress', { 'aria-label': nome, value: valore, max: massimo });
      stato.textContent = !schede.length && !argAI.length ? 'Nessuna scheda in questo ambito.' : 'Riepilogo dei dati disponibili, senza previsione del voto.';
      dati.append(h('p', { 'data-prep': 'programma' }, [schede.length || !argAI.length ? 'Programma: ' + schede.filter(x => Studio.fatta(x.s.id)).length + ' di ' + schede.length + ' schede segnate fatte.' : '',
        argAI.length ? 'Piani intelligenti: ' + fattiAI.size + ' di ' + argAI.length + ' argomenti già studiati.' : ''].filter(Boolean).join(' ')),
        h('p', { 'data-prep': 'padronanza' }, 'Padronanza verificata: ' + consolidati + ' di ' + tot + ' concetti individuati consolidati; ' + mai + ' mai verificati.'),
        h('p', { 'data-prep': 'copertura' }, 'Copertura della banca: ' + coperti + ' di ' + tot + ' concetti con almeno ' + Concetti.MIN_AFFIDABILE + ' domande presenti.'),
        h('p.tenue.piccolo', null, 'Le domande presenti non attestano da sole la correttezza scientifica. Lettura, spunte e appunti non aumentano la padronanza.'),
        h('p', { 'data-prep': 'rischio' }, tot ? 'Lacune osservate — concetti deboli: ' + deboli + '; mai verificati: ' + mai + '. Non è una probabilità di superare l’esame.' : 'Preparazione non valutabile: mancano concetti identificati.'),
        ...incomplete ? [h('p.tenue', { 'data-prep': 'incompleta' }, 'Copertura incompleta — schede con banca non disponibile: ' + ignote + ' (in locale); senza concetti distinti: ' + senzaConcetti
          + '; argomenti pianificati senza schede: ' + senzaSchede + '. Il resto del programma non è valutabile.')] : []);
      if (programma.size) dati.append(h('div', { 'data-prep': 'materiali' },
        h('p', null, 'Materiali dichiarati per ' + materiali.size + ' di ' + programma.size + ' argomenti del programma caricato.'),
        barra('Argomenti con pagine, slide o allegati dichiarati', materiali.size, programma.size)));
      for (const p of piani) {
        const sillabo = (p.copertura || []).filter(c => mia(c.m));
        if (!sillabo.length) continue;
        const quanti = (stato: Copertura['stato']) => sillabo.filter(c => c.stato === stato).length;
        const collegati = sillabo.filter(c => materiali.has(c.k)).length;
        dati.append(h('details', { 'data-prep': 'syllabus' }, h('summary', null, 'Copertura del syllabus · ' + p.titolo),
          h('p', null, sillabo.length + ' voci · ' + quanti('E') + ' con schede esistenti · ' + quanti('I') + ' da integrare · ' + quanti('N') + ' da creare.'),
          h('p', null, collegati + ' di ' + sillabo.length + ' voci rimandano a uno step con materiali dichiarati.'),
          barra('Voci del syllabus collegate a materiali', collegati, sillabo.length),
          sillabo.map(c => {
            const voce = h('details', { 'data-prep': 'obiettivo' }, h('summary', null, c.a + ' · ' + c.k)) as HTMLDetailsElement;
            voce.addEventListener('toggle', () => {
              if (!voce.open || voce.childElementCount > 1) return;
              const stessoStep = (x: Scheda) => x.sub.k === c.k && x.mat.m === c.m;
              const collegate = schede.filter(stessoStep), concetti = righe.filter(r => stessoStep(r.scheda));
              const schedeIndice = new Set(concetti.map(r => r.scheda.s.id));
              const carte = Stato.tutti<Carta>('carta').filter(x => x.origine && !x.deleted);
              const appunti = Stato.tutti<Appunto>('appunto').filter(x => x.origine && !x.deleted);
              const conConcetti = concetti.map(({ scheda: x, concetto: r }) => {
                const id = x.s.id, chiave = Concetti.chiave(id, r.etichetta);
                const stesso = (etichetta?: string) => Concetti.chiave(id, etichetta || null) === chiave;
                const haCarta = carte.some(({ origine, concetto }) => origine &&
                  (origine.scheda === id && stesso(concetto) ||
                   (!origine.scheda || origine.scheda === id) && origine.domande?.some(q => r.ids.includes(q))));
                const haAppunto = appunti.some(({ origine }) => origine?.scheda === id && origine.concetti?.some(stesso));
                const legame = 'syllabus-' + sha256Hex(JSON.stringify([p.id, c.m, c.ud, c.k, c.a, chiave]));
                const conferma = h('input', { type: 'checkbox', checked: !!Stato.prendi(legame) }) as HTMLInputElement;
                const esito = h('span.piccolo', { role: 'status' });
                const salva = async () => {
                  if (!attuale(n) || conferma.disabled) return;
                  conferma.disabled = true;
                  const scrittura = Stato.atomico(() => { Stato.salva({ id: legame, type: 'syllabusconcetto', updatedAt: 0, deleted: !conferma.checked }, true); });
                  ver = Stato.ver;
                  try { await scrittura; esito.textContent = conferma.checked ? ' Collegamento confermato.' : ' Collegamento rimosso.'; }
                  catch (e) {
                    console.warn('Collegamento syllabus', e);
                    esito.replaceChildren(' Salvataggio in sospeso. ', h('button.chip', { type: 'button', onclick: salva }, 'Riprova'));
                  }
                  finally { conferma.disabled = false; }
                };
                conferma.onchange = salva;
                return h('li', null, h('strong', null, r.etichetta),
                  stesso(c.a) ? h('div.piccolo', null, 'Titolo coincidente con l’obiettivo del syllabus') : null,
                  h('div.piccolo', null, h('label', null, conferma, ' Collega ' + r.etichetta + ' all’obiettivo'), esito),
                  h('div.piccolo', null, 'Micro-step ' + x.mi.n + ' · ' + x.s.titolo),
                  h('div.piccolo', null, r.pagine.length ? 'Fonti citate: ' + r.pagine.join(' · ') : 'Pagine e fonti da verificare per questo concetto.'),
                  h('div.piccolo', null, (r.domande ? 'Quiz · ' + r.domande + (r.domande === 1 ? ' domanda' : ' domande') : 'Quiz da generare') + ' · ' + Concetti.NOMI[r.p.stato]),
                  haCarta || haAppunto ? h('div.piccolo', null, [haCarta ? 'Flashcard collegata' : '', haAppunto ? 'Appunto collegato' : ''].filter(Boolean).join(' · ')) : null);
              });
              const senzaConcetti = collegate.filter(x => !schedeIndice.has(x.s.id)).map(x => h('li', null,
                'Micro-step ' + x.mi.n + ' · ' + x.s.titolo + (domande.has(x.s.id) ? ' · concetti non identificati' : ' · banca non disponibile')));
              voce.append(h('p.tenue.piccolo', null, collegate.length ? 'Concetti e fonti delle schede collegate allo step.' : 'Nessuna scheda collegata all’obiettivo.'));
              if (collegate.length) voce.append(h('ul', null, conConcetti, senzaConcetti));
            });
            return voce;
          })));
      }
      if (tot) dati.append(h('ul', { 'data-prep': 'stati', 'aria-label': 'Padronanza per concetto' }, [...stati].map(([s, quanti]) =>
        h('li', null, h('span', null, Concetti.NOMI[s] + ': ' + quanti + ' di ' + tot + ' '), barra(Concetti.NOMI[s], quanti, tot)))));
      if (pochi.length) dati.append(h('details', { 'data-prep': 'poche-domande' },
        h('summary', null, pochi.length + ' concetti con meno di ' + Concetti.MIN_AFFIDABILE + ' domande distinte'),
        h('ul', null, pochi.map(({ scheda, concetto }) => h('li', null, scheda.s.titolo + ' · ' + concetto.etichetta + ' · ' + concetto.domande)))));
      if (tot) {
        const esito = h('div', { role: 'status' });
        const conta = h('button.btn.neutro', { type: 'button', onclick: async () => {
          conta.setAttribute('disabled', ''); esito.textContent = 'Controllo le attestazioni locali…';
          try {
            await conMappe();   // QualitaFonteStudio sta lì
            if (!attuale(n)) return;
            const confermate = new Map<string, Set<string>>();
            for (const [sk, qs] of domande) confermate.set(sk, new Set(qs.filter(q => q.verificaStudio
              && QualitaFonteStudio.attestazioneAttuale(q, Stato.prendi<LibroRec>(q.verificaStudio.fonte.libro))).map(q => q.id)));
            const mancanti = righe.flatMap(({ scheda, concetto }) => {
              const k = concetto.ids.filter(id => confermate.get(scheda.s.id)?.has(id)).length;
              return k < Concetti.MIN_AFFIDABILE ? [h('li', null, scheda.s.titolo + ' · ' + concetto.etichetta + ' · ' + k + ' attestate')] : [];
            });
            esito.replaceChildren(h('p', null, mancanti.length + ' concetti con meno di ' + Concetti.MIN_AFFIDABILE + ' domande attestate sulla fonte corrente.'), h('ul', null, mancanti));
          } catch (e) { console.warn('Preparazione: attestazioni', e); if (attuale(n)) esito.textContent = 'Attestazioni non disponibili. Riprova.'; }
          finally { conta.removeAttribute('disabled'); }
        } }, 'Controlla le domande attestate');
        dati.append(h('div', { 'data-prep': 'attestate' }, conta, esito));
      }

      const scadenza = esami.find(e => !sel.value || !e.materie?.length || e.materie.some(mia));
      const vociResidue = new Set([...programma].filter(k => {
        if (fattiAI.has(k)) return false;
        const perVoce = schede.filter(x => x.sub.k === k);
        return !perVoce.length || perVoce.some(x => !Studio.fatta(x.s.id));
      }));
      const lacune = new Set(righe.filter(r => r.concetto.p.stato !== 'consolidato').map(r => r.scheda.sub.k));
      if (scadenza && programma.size) {
        const capienza = new Map<string, number>();
        for (const { v, a, p, data } of voci) {
          if (!vociResidue.has(a) && !lacune.has(a) || PianiAI.eAI(p) && Studio.stepFatto(v.k, p)) continue;
          if (data >= g && data < scadenza.data && v.min && v.min > 0) capienza.set(a, (capienza.get(a) || 0) + v.min);
        }
        const daCoprire = new Set([...vociResidue, ...lacune]);
        const scoperti = [...daCoprire].filter(k => !capienza.has(k)).length;
        const minPiano = [...capienza.values()].reduce((a, b) => a + b, 0);
        const stima = h('input', { type: 'number', min: 1, step: 1, value: 15, 'aria-label': 'Minuti ipotizzati per argomento' }) as HTMLInputElement;
        const risultato = h('p', { 'data-prep': 'scenario', role: 'status' });
        const calcola = () => {
          if (!stima.checkValidity() || !stima.value) { risultato.textContent = 'Inserisci un numero intero positivo di minuti.'; return; }
          const conTempo = [...capienza.values()].filter(min => min >= stima.valueAsNumber).length;
          risultato.textContent = 'Con ' + stima.value + ' min per argomento, ' + conTempo + ' di ' + daCoprire.size + ' hanno tempo sufficiente nel piano prima dell’esame.';
        };
        stima.oninput = calcola; calcola();
        dati.append(h('section', { 'aria-label': 'Scenario prima dell’esame' }, h('h3', null, 'Scenario prima dell’esame'),
          h('p', { 'data-prep': 'rischio-piano' }, scadenza.nome + ' · ' + minPiano + ' min in calendario sugli argomenti da affrontare. '
            + scoperti + ' di ' + daCoprire.size + ' senza minuti registrati prima della scadenza.'),
          h('label', null, 'Minuti ipotizzati per argomento ', stima), risultato,
          h('p.tenue.piccolo', null, 'Lo scenario confronta il calendario con un tempo ipotetico. La padronanza si aggiorna con le verifiche.')));
      }
      const settimana = ymd(piuGiorni(oggi(), -6)), ids = new Set(schede.map(x => x.s.id));
      const verifiche = mem.filter(m => ids.has(m.sk) && !m.ripiego).reduce((n, m) => n + (m.ver || []).filter(v => v[0] >= settimana && v[0] <= g).length, 0);
      dati.append(h('p.tenue.piccolo', { 'data-prep': 'settimana' }, settimanaTesto(verifiche, ' in questo ambito')));
      const sq = statistiche(Stato.tutti<StatQ>('statq'), ids, g), pc = (x: number[]) => x[1] ? Math.round(x[0] / x[1] * 100) + '% (' + x[0] + '/' + x[1] + ')' : 'nessun dato';
      const maxE = Math.max(1, ...sq.giorni.map(x => x[1]));
      dati.append(h('h3', null, 'Andamento dei quiz'),
        h('p', { 'data-prep': 'primo' }, 'Giuste al primo tentativo: ' + pc(sq.primo) + ' · all’ultimo tentativo: ' + pc(sq.ultimo) + '.'),
        h('div', { 'data-prep': 'errori', role: 'img', 'aria-label': 'Errori negli ultimi 14 giorni: ' + sq.giorni.reduce((n, x) => n + x[1], 0) + ' su ' + sq.giorni.reduce((n, x) => n + x[2], 0) + ' risposte',
          style: { display: 'flex', alignItems: 'flex-end', gap: '3px', height: '48px' } }, sq.giorni.map(x => h('span', { title: x[0] + ': ' + x[1] + ' errori su ' + x[2],
          style: { flex: '1', height: Math.max(2, Math.round(x[1] / maxE * 46)) + 'px', background: x[1] ? 'var(--rosso, #c44)' : 'var(--bordo, #ccc)', borderRadius: '2px' } }))),
        h('p.tenue.piccolo', null, 'Errori al giorno negli ultimi 14 giorni (registro degli ultimi 10 tentativi per domanda).'),
        h('p', { 'data-prep': 'tempo-arg' }, sq.tempi.length ? 'Tempo medio per risposta: ' + sq.tempi.slice(0, 5).map(t => Studio.etichetta(trovaScheda(t.sk)?.k || t.sk) + ' ' + t.s + ' s').join(' · ') : 'Tempo medio per argomento: nessun tempo registrato.'));
      const s = sessioneAperta();
      if (s) dati.append(h('p', { 'data-prep': 'tempo' }, 'Sessione: ' + Math.floor(secondi(s) / 60) + ' min attivi rilevati, pause escluse; ' + s.minuti + ' min previsti. Aggiorna per rileggere il tempo.'));
      const priorita = StudiaOra.proposta(50).voci.find(v => v.tipo !== 'pausa' && v.tipo !== 'richiamo');
      if (priorita) dati.append(h('p.tenue.piccolo', null, 'Priorità generale di Oggi: ' + priorita.titolo + ' · ' + priorita.motivo));
      const ordine: Record<StatoConcetto, number> = { da_studiare: 0, da_consolidare: 1, non_verificato: 2, in_consolidamento: 3, consolidato: 4 };
      const lacuneOrdinate = righe.filter(r => r.concetto.p.stato !== 'consolidato' || r.concetto.domande < Concetti.MIN_AFFIDABILE)
        .sort((a, b) => ordine[a.concetto.p.stato] - ordine[b.concetto.p.stato] || a.scheda.s.id.localeCompare(b.scheda.s.id) || a.concetto.etichetta.localeCompare(b.concetto.etichetta));
      const lista = h('ol');
      for (const r of lacuneOrdinate.slice(0, 10)) {
        const x = r.scheda, c = r.concetto;
        lista.append(h('li', null, h('strong', null, c.etichetta), h('p.tenue.piccolo', null, Studio.etichetta(x.sub.k) + ' · ' + Concetti.NOMI[c.p.stato] + ' · ' + c.p.motivo + ' · ' + c.domande + (c.domande === 1 ? ' domanda' : ' domande')),
          // redesign 15/12: il nome del concetto è già nel titolo della voce; i pulsanti dicono l'azione (il nome intero resta nell'aria-label)
          h('div.chips', null,
            h('button.chip', { type: 'button', 'aria-label': 'Studia ' + c.etichetta, onclick: () => { fs.chiudi(); conFontiStudio(() => FontiStudioUI.daVoce({ k: x.sub.k, t: x.sub.titolo, min: 10 })); } }, 'Studia'),
            c.domande ? h('button.chip', { type: 'button', 'aria-label': 'Verifica ' + c.etichetta, onclick: () => { fs.chiudi(); void VerificaConcetti.avvia(x.s.id, [c.etichetta]); } }, 'Verifica') : null)));
      }
      dati.append(h('h3', null, 'Lacune da affrontare'), lista, h('p.tenue.piccolo', null, 'Mostrate ' + Math.min(10, lacuneOrdinate.length) + ' di ' + lacuneOrdinate.length + ' lacune individuate. Priorità: prima le debolezze osservate, poi i concetti mai verificati.'));
    }
    const rileggi = () => { void aggiorna().catch(e => { console.warn('Preparazione', e); if (account() === acc && corpo.isConnected) stato.textContent = 'Riepilogo non disponibile: riprova con Aggiorna.'; }); };
    sel.onchange = rileggi;
    corpo.append(esame ? h('p', null, 'Prossimo esame: ' + esame.nome + ' · ' + dataBreve(daYmd(esame.data)) + ' · tra ' + giorniA(esame.data) + ' giorni') : h('p.tenue', null, 'Nessuna data d’esame futura impostata.'),
      ...piano ? [h('p', null, 'Programma del piano: ' + piano.titolo)] : [],
      riga('Materia', sel), h('button.btn.neutro', { onclick: rileggi }, 'Aggiorna riepilogo'), stato, dati);
    rileggi();
  }
  /** A177–A178: ricerca globale anche in step («Fisica 4.1»), appunti e concetti (le domande da U-030 in ArchivioCerca). Solo testo locale, nessuna AI. */
  function cerca(q: string): HTMLElement | null {
    const voce = (t: string, s: string, f?: () => void) => h('button.voce-lista', { onclick: f, disabled: !f }, h('span.voce-corpo', null, h('span.voce-titolo', null, t), h('span.voce-sotto', null, s)));
    const passi: HTMLElement[] = [], ap: HTMLElement[] = [], co: HTMLElement[] = [], visti = new Set<string>();
    for (const pk of Studio.pkStep()) for (const mat of pk.materie) for (const sub of mat.sottostep) for (const mi of sub.microstep) {
      const nome = nomeMateria(mat.m), et = nome + ' ' + mi.n, s = mi.schede[0];
      if (s && passi.length < 8 && !visti.has(et) && norm(et).startsWith(q)) { visti.add(et); passi.push(voce('Vai a ' + et, Studio.etichetta(sub.k), () => apriScheda(pk, mat.m, mi.n, s))); }
    }
    for (const a of Stato.tutti<Appunto>('appunto')) if (!a.deleted && ap.length < 30 && norm(a.titolo + ' ' + a.testo).includes(q)) ap.push(voce(a.titolo || '(senza titolo)', a.testo.replace(/[#*`>-]/g, '').slice(0, 90), () => apriAppunto(a)));
    for (const m of Stato.tutti<MemoriaCon>('memoria')) if (!m.deleted && co.length < 30 && m.er?.startsWith('con:') && norm(m.etichetta || '').includes(q)) {
      const t = trovaScheda(m.sk); co.push(voce(m.etichetta, t ? Studio.etichetta(t.k) : m.sk, t ? () => apriScheda(t.pk, t.m, t.micro, t.s) : undefined));
    }
    // U-030: le domande dei quiz le cerca ArchivioCerca (chunk archivio-quiz.js), su tutti gli archivi
    // U-061: anche libri della Biblioteca e flashcard
    const li: HTMLElement[] = [], ca: HTMLElement[] = [];
    for (const l of Stato.tutti<LibroRec>('libro')) if (!l.deleted && (l.pdf || []).length && li.length < 30 && norm(l.nome + ' ' + (l.materia || '')).includes(q))
      li.push(voce(l.nome, (l.materia ? nomeMateria(l.materia) + ' · ' : '') + (l.pdf || []).length + ' PDF', () => { UI.bibLibro = l.id; vai('biblioteca'); }));
    if (Carte.mazzi().length) for (const c of Carte.carte()) if (ca.length < 30 && norm(c.f + ' ' + c.r).includes(q)) {
      const m = Stato.prendi<Mazzo>(c.mazzo); ca.push(voce(c.f.slice(0, 120), (m ? m.nome + ' · ' : '') + c.r.slice(0, 80), () => editorCarta(c.mazzo, c)));
    }
    const parti = ([['Vai a', passi], ['Appunti', ap], ['Libri', li], ['Flashcard', ca], ['Concetti', co]] as [string, HTMLElement[]][]).filter(x => x[1].length);
    return parti.length ? h('div', { 'data-cerca-studio': '' }, ...parti.map(([t, l]) => scheda(t + ' · ' + l.length, l))) : null;
  }
  return { apri, secondi, riempiOggi, statistiche, cerca };
})();
