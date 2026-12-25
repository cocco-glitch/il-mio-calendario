// =====================================================================
// Fusione F5a (interventi 5, 6, 7, 15; B14 dell'altro artefatto): rituali della giornata, chunk rituali.js.
// - Mattino: sonno, energia, quando e dove studi (intenzione d'attuazione), step del piano di oggi con «sposta a domani».
// - Sera: la chiusura della giornata (spostata qui da app.js) con «Fallo adesso a libro chiuso» → richiamo serale.
//   Un solo record per giorno (Giorno, 'g-AAAA-MM-DD'): mattino e sera scrivono lo stesso sonno e lo stesso ripassoSerale.
// - Serie gentile: giorni con almeno un ripasso, fino a 2 giorni salvati al mese.
// - Concentrazione 1–5 a fine sessione; dopo 20 sessioni votate, durata e fascia oraria che rendono di più.
// - Il sonno medio degli ultimi 7 giorni, se cambia fascia, propone di aggiornare il profilo che legge il piano (PianiAI).
// =====================================================================
const Rituali = (() => {
  const LUOGHI: [string, string, string][] = [['casa', 'Casa', 'a casa'], ['biblioteca', 'Biblioteca', 'in biblioteca'], ['universita', 'Università', 'all’università'], ['altro', 'Altro', '']];
  const chipDi = (on: boolean, t: string, f: () => void, ridisegna: () => void) => h('button.chip' + (on ? '.attivo' : ''), { type: 'button', 'aria-pressed': String(on), onclick: () => { f(); ridisegna(); } }, t);
  const ore = (v: number) => (v === 5 ? '≤5' : v === 9 ? '9+' : String(v)) + ' h';
  const virgola = (x: number) => x.toFixed(1).replace('.', ',');
  const media = (l: number[]) => l.reduce((a, b) => a + b, 0) / l.length;

  /** Frase d'intenzione salvata nel giorno («Oggi alle 15:30, in biblioteca»): la mostra il riquadro di Oggi senza caricare questo chunk. */
  function intenzione(ora?: string, dove?: string): string {
    const d = (LUOGHI.find(l => l[0] === dove) || ['', '', ''])[2];
    return ora || d ? 'Oggi ' + [ora ? 'alle ' + ora : '', d].filter(Boolean).join(', ') + '.' : '';
  }

  // ---------- serie ----------
  function serie(): { n: number; salvati: number } {
    const attivi = new Set<string>();
    for (const m of Stato.tutti<Rec & { log?: [string, number][] }>('memoria', true)) for (const l of m.log || []) if (l && l[0]) attivi.add(String(l[0]));
    for (const s of Stato.tutti<SessioneRec>('sessioneora', true)) if (s.voci.some(v => v.fatto && !v.esclusa && v.tipo !== 'pausa')) attivi.add(ymd(new Date(s.inizio)));
    let d = new Date(), n = 0, attesa: string[] = [];
    if (!attivi.has(ymd(d))) d = piuGiorni(d, -1);   // oggi non ancora: la serie di ieri vale fino a stasera
    const usati = new Map<string, number>();
    for (let i = 0; i < 730; i++, d = piuGiorni(d, -1)) {
      const k = ymd(d), mese = k.slice(0, 7);
      if (attivi.has(k)) { n++; for (const m of attesa) usati.set(m, (usati.get(m) || 0) + 1); attesa = []; continue; }
      if ((usati.get(mese) || 0) + attesa.filter(m => m === mese).length >= 2) break;   // al massimo 2 giorni salvati per mese
      attesa.push(mese);
    }
    return { n, salvati: usati.get(ymd(new Date()).slice(0, 7)) || 0 };
  }
  function rigaSerie(): HTMLElement | null {
    const s = serie();
    return s.n < 2 ? null : h('div.tenue.piccolo.serie-gentile', null, 'Serie: ' + s.n + ' giorni con almeno un ripasso' + (s.salvati ? ' · ' + s.salvati + (s.salvati === 1 ? ' giorno salvato' : ' giorni salvati') + ' questo mese (massimo 2)' : ''));
  }

  // ---------- concentrazione ----------
  const votate = () => Stato.tutti<SessioneRec>('sessioneora').filter(s => s.chiusa && s.focus);
  function durataConsigliata(): string {
    const v = votate();
    if (v.length < 20) return v.length ? 'Concentrazione votata in ' + v.length + ' sessioni su 20: poi ti dico quale durata ti rende di più.' : '';
    const r = ([['25 min', 0, 35], ['50 min', 36, 70], ['90 min', 71, 999]] as [string, number, number][])
      .map(([n, a, b]) => { const l = v.filter(s => s.minuti >= a && s.minuti <= b).map(s => s.focus!); return { n, m: l.length >= 3 ? media(l) : -1, c: l.length }; })
      .filter(x => x.m >= 0).sort((a, b) => b.m - a.m);
    return r.length ? 'Ti concentri di più in sessioni da ' + r[0].n + ' (' + virgola(r[0].m) + '/5 su ' + r[0].c + ')' + (r[1] ? ', contro ' + virgola(r[1].m) + ' da ' + r[1].n : '') + '.' : '';
  }
  function consiglioFasce(): string {
    const v = votate();
    if (new Set(v.map(s => ymd(new Date(s.inizio)))).size < 14) return '';
    const r = ([['la mattina (6–12)', 6, 12], ['il pomeriggio (12–18)', 12, 18], ['la sera (18–24)', 18, 24]] as [string, number, number][])
      .map(([n, a, b]) => { const l = v.filter(s => { const o = new Date(s.inizio).getHours(); return o >= a && o < b; }).map(s => s.focus!); return { n, m: l.length >= 3 ? media(l) : -1 }; })
      .filter(x => x.m >= 0).sort((a, b) => b.m - a.m);
    return r.length > 1 && r[0].m - r[r.length - 1].m >= 0.5 ? 'Dai tuoi dati ti concentri meglio ' + r[0].n + ': ' + virgola(r[0].m) + '/5 contro ' + virgola(r[r.length - 1].m) + ' ' + r[r.length - 1].n.replace(/ \(.*/, '') + '. Mettici il materiale nuovo.' : '';
  }
  function chiediFocus(id: string): void {
    const s = Stato.prendi<SessioneRec>(id);
    if (!s || s.focus) return;
    const f = foglio({ titolo: 'Concentrazione', corpo: h('div.modulo', null, h('p.piccolo', null, 'Quanto eri concentrato in questa sessione? Dopo 20 sessioni votate ti dico quale durata ti rende di più.'),
      h('div.chips', null, [1, 2, 3, 4, 5].map(v => h('button.chip', { type: 'button', 'aria-label': 'Concentrazione ' + v + ' su 5', onclick: () => {
        const r = Stato.prendi<SessioneRec>(id); if (r) Stato.salva({ ...r, focus: v }, true); f.chiudi(); } }, String(v))))) });
  }

  // ---------- sonno → profilo del piano (intervento 6) ----------
  /** Fascia del profilo dalla media delle ultime 7 notti segnate (almeno 5); null se mancano dati o la fascia non cambia. */
  function fasciaSonno(): { media: number; fascia: ProfiloBiopsicologico['oreSonnoMedie'] } | null {
    const l = Stato.tutti<Giorno>('giorno').filter(g => g.sonno && g.data >= ymd(piuGiorni(new Date(), -6))).map(g => g.sonno!);
    if (l.length < 5 || typeof PianiAI === 'undefined') return null;
    const m = media(l), fascia = m < 6 ? '<6' : m < 7 ? '6-7' : m <= 9 ? '7-9' : '>9', p = PianiAI.profiloSalvato();
    return p && p.oreSonnoMedie !== fascia ? { media: m, fascia } : null;
  }
  function proponiProfilo(): void {
    const x = fasciaSonno(); if (!x) return;
    const p = PianiAI.profiloSalvato()!, t = x.fascia.replace('-', '–').replace('<', 'meno di ').replace('>', 'più di ');
    void chiedi('Negli ultimi 7 giorni hai dormito in media ' + virgola(x.media) + ' h. Aggiorno il profilo del piano a «' + t + ' h»?', [{ testo: 'Aggiorna', valore: 's' }],
      'Il piano usa il sonno per decidere quanto è intenso. Puoi cambiarlo quando vuoi dal profilo di studio.').then(r => { if (r && PianiAI.salvaProfilo({ ...p, oreSonnoMedie: x.fascia })) avviso('Profilo del piano aggiornato.'); });
  }

  /** 26/12: si scrive solo ciò che è cambiato in questo foglio (`era` = com'era all'apertura), sul record del giorno com'è ADESSO: riscrivendo tutti i campi, il foglio cancellava
   *  sonno, energia o ripasso segnati intanto altrove. Stesso campo cambiato nei due posti: vale quello toccato qui, che si vede. */
  function scrivi(k: string, era: Partial<Giorno>, mio: Partial<Giorno>, poi: (r: Giorno) => void): void {
    const r = { ...Giornata.rec(k) }; for (const c of riportaCampi<Partial<Giorno>>(era, mio, r)) Object.assign(r, { [c]: mio[c] });
    poi(r); Stato.salva(r);
  }
  // ---------- mattino ----------
  function apriMattino(): void {
    const k = ymd(oggi()), g = Giornata.rec(k), domani = ymd(piuGiorni(oggi(), 1)), prossima = new Date(), oraSua = g.ora;
    let sonno = g.sonno || 0, energia = g.energia || 0, dove = g.dove || '', sposta = '';
    prossima.setMinutes(prossima.getMinutes() < 30 ? 30 : 60, 0, 0);
    const ora = h('input.campo', { type: 'time', value: g.ora || String(prossima.getHours()).padStart(2, '0') + ':' + String(prossima.getMinutes()).padStart(2, '0'), 'aria-label': 'Quando inizi a studiare' }) as HTMLInputElement;
    const campi = () => ({ sonno: sonno || undefined, energia: energia || undefined, ora: ora.value || undefined, dove: dove || undefined }), era = campi();
    const daFare = studioDiOggi().filter(x => !x.fatto && x.p.modo !== 'raffinamento'), voci = daFare.filter(x => !x.prova);   // 26/12 (6g.1.bt): anche le prove; «Sposta a domani» resta degli step
    const corpo = h('div.modulo');
    const disegna = () => {
      svuota(corpo);
      const fasce = consiglioFasce(), ultima = voci[voci.length - 1];
      [rigaSerie(),
        h('div.gruppo-titolo', null, 'Ore di sonno stanotte'),
        h('div.chips', null, [5, 6, 7, 8, 9].map(v => chipDi(v === sonno, ore(v), () => { sonno = v; }, disegna))),
        sonno && sonno < 7 ? h('div.tenue.piccolo', null, 'Sotto le 7 ore la memoria di lavoro rende meno: oggi prima ripassi e quiz brevi, il materiale nuovo nelle ore migliori.') : null,
        h('div.gruppo-titolo', null, 'Energia adesso, da 1 a 5'),
        h('div.chips', null, [1, 2, 3, 4, 5].map(v => chipDi(v === energia, String(v), () => { energia = v; }, disegna))),
        h('div.gruppo-titolo', null, 'Quando e dove studi'),
        h('label.riga-campo-in', null, 'Inizio', ora),   // 15/12: etichetta staccata dal campo
        h('div.chips', null, LUOGHI.map(([k, n]) => chipDi(k === dove, n, () => { dove = dove === k ? '' : k; }, disegna))),
        h('div.tenue.piccolo', null, 'Decidere prima quando e dove rende più probabile cominciare davvero.'),
        fasce ? h('div.tenue.piccolo', null, fasce) : null,
        h('div.gruppo-titolo', null, 'Dal piano oggi'),
        daFare.length ? h('div.gruppo', null, daFare.filter(x => x.prova).map(x => h('div.widget-riga', null, h('span.nome', null, nomeProva(x.v) + ' · ' + (materiaProva(x.p) || x.p.titolo), x.v.min && h('div.tenue.piccolo', null, x.v.min + ' min')))), voci.map(x => h('div.widget-riga', null, h('span.nome', null, Studio.sigla(x.v.k), h('div.tenue.piccolo', null, x.v.t)),
          voci.length > 3 && x === ultima ? chipDi(sposta === x.v.k, sposta === x.v.k ? '→ domani' : 'Sposta a domani', () => { sposta = sposta === x.v.k ? '' : x.v.k; }, disegna) : null)))
          : h('div.tenue.piccolo', null, 'Niente di nuovo dal piano: giornata da ripassi e consolidamento.'),
        voci.length > 3 ? h('div.tenue.piccolo', null, voci.length + ' step in un giorno sono tanti: se l’energia è bassa, sposta l’ultimo a domani.') : null,
      ].forEach(el => { if (el) corpo.appendChild(el); });
    };
    disegna();
    foglio({ titolo: 'Inizia la giornata', corpo, etichettaSalva: 'Fatto', salva: () => {
      const x = voci.find(v => v.v.k === sposta);
      if (x) Studio.sposta(x.v.k, domani, x.p.id);
      let frase = '';
      scrivi(k, era, campi(), r => {
        if (!oraSua && !r.ora && ora.value === era.ora) r.ora = era.ora;   // l'ora proposta e lasciata lì vale, ma non copre quella scritta altrove
        frase = intenzione(r.ora || '', r.dove || ''); Object.assign(r, { mattino: true, intenzione: frase || undefined });
      });
      avviso(frase ? frase + ' Buono studio.' : 'Buono studio.', 5000);
      setTimeout(proponiProfilo, 600);
    } });
  }

  // ---------- sera ----------
  /** Schede studiate oggi (sessioni di Studia ora e progressi segnati), al massimo 5: sono gli spunti del richiamo serale. */
  function studiateOggi(): string[] {
    const g = ymd(Giornata.daChiudere()), ids = new Set<string>();
    for (const s of Stato.tutti<SessioneRec>('sessioneora')) if (ymd(new Date(s.inizio)) === g) for (const v of s.voci) if (v.fatto && v.id && trovaScheda(v.id)) ids.add(v.id);
    for (const p of Stato.tutti<Progresso>('progresso')) if (p.fatta && p.data === g && trovaScheda(p.id.slice(5))) ids.add(p.id.slice(5));
    return [...ids].slice(0, 5);
  }
  function segnaSerale(): void { const g = Giornata.rec(ymd(Giornata.daChiudere())); if (!g.ripassoSerale) Stato.salva({ ...g, ripassoSerale: true }); }
  // ---------- «A memoria» delle pagine (fusione F5b, intervento 9) ----------
  // Libro chiuso: scrivi tutto ciò che ricordi delle pagine di una scheda, poi confronti e dai un voto (Poco/Metà/Molto/Tutto = 1–4).
  // Stessa memoria FSRS dei ripassi (Ripassi.passo/intervallo/ritenzione), record 'mem-pag-<scheda>' con er 'pag:': la coda unica lo ripropone.
  const idMem = (sk: string) => 'mem-pag-' + sk;
  function valuta(sk: string, g: number): number {
    const oggiK = ymd(new Date()), m = Stato.prendi<Memoria>(idMem(sk));
    const t = m && m.ultimo ? Math.max(0, Math.round((daDt(oggiK).getTime() - daDt(m.ultimo).getTime()) / 864e5)) : 0;
    const st = Ripassi.passo(m && m.ultimo ? { d: m.d, s: m.s } : null, g, t), iv = g === 1 ? 1 : Ripassi.intervallo(st.s, Ripassi.ritenzione(oggiK)), d = daDt(oggiK);
    d.setDate(d.getDate() + iv);
    Stato.salva({ id: idMem(sk), type: 'memoria', updatedAt: 0, er: 'pag:' + sk, d: st.d, s: st.s, due: ymd(d), ultimo: oggiK,
      n: (m ? m.n : 0) + 1, lapsi: (m ? m.lapsi : 0) + (m && g === 1 ? 1 : 0), log: ((m && m.log) || []).concat([[oggiK, g]]).slice(-50) } as Memoria, true);
    return iv;
  }
  function memoria(sk: string, fatto?: () => void): void {
    const t = trovaScheda(sk); if (!t) { avviso('Scheda non trovata.'); return; }
    const pp = pagTesto(Studio.intervalli(Studio.pagineSet(t.s.pagine)));
    const campo = h('textarea.campo', { rows: 9, 'aria-label': 'Cosa ricordi delle pagine', placeholder: 'Concetti, legami, formule, esempi: tutto quello che ricordi, anche in disordine.' }) as HTMLTextAreaElement;
    const passo = h('p.piccolo', { role: 'status' }, 'Libro chiuso. In 3 minuti scrivi tutto ciò che ricordi di ' + pp + '. Il testo non si salva: conta lo sforzo di ricordare.');
    const voti = h('div.bottoni', { hidden: true }, ['Poco', 'Metà', 'Molto', 'Tutto'].map((n, i) => h('button.btn' + (i < 2 ? '.neutro' : ''), { type: 'button', onclick: () => {
      const iv = valuta(sk, i + 1); f.chiudi(); fatto?.();
      avviso('Pagine ' + pp + ': di nuovo ' + (iv <= 1 ? 'domani' : 'tra ' + iv + ' giorni') + '.', 5000); } }, n)));
    const confronta = h('button.btn', { type: 'button', onclick: () => {
      if (!campo.value.trim()) { avviso('Scrivi prima quello che ricordi: anche poco va bene.'); return; }
      confronta.hidden = true; passo.textContent = 'Ora riapri ' + pp + ' e confronta: quanto avevi ricordato?'; voti.hidden = false; } }, 'Ho finito: confronta') as HTMLButtonElement;
    const f = foglio({ titolo: 'A memoria · ' + Studio.etichetta(t.k), corpo: h('div.modulo', null, h('p', null, t.s.titolo + ' · ' + pp), passo, campo, confronta, voti) });
    setTimeout(() => campo.focus(), 50);
  }
  /** Richiamo serale: una scheda studiata oggi alla volta con «A memoria» (basta una); senza schede, i punti chiave a testo libero. `dopo`: appena il ripasso è segnato, anche se poi si annulla. */
  function apriSerale(dopo?: () => void): void {
    const ids = studiateOggi(), fatti = new Set<string>(), corpo = h('div.modulo');
    const t = h('textarea.campo', { rows: 6, 'aria-label': 'Cosa ricordi di oggi', placeholder: 'I punti chiave di oggi, a memoria' }) as HTMLTextAreaElement;
    const disegna = () => {
      svuota(corpo);
      corpo.append(h('p.piccolo', null, 'A libro chiuso, poco prima di dormire: richiama ciò che hai studiato oggi e il sonno lo consolida. 2–3 minuti a scheda.'));
      if (!ids.length) { corpo.append(h('p.tenue.piccolo', null, 'Oggi non risultano schede studiate nell’app: scrivi a memoria i punti chiave, poi controlla sui tuoi materiali.'), t); return; }
      corpo.append(h('div.gruppo', null, ids.map(id => { const x = trovaScheda(id)!, ok = fatti.has(id);
        return h('button.voce-lista', { type: 'button', disabled: ok, 'aria-label': (ok ? 'Fatto: ' : 'A memoria: ') + x.s.titolo, onclick: () => memoria(id, () => { fatti.add(id); segnaSerale(); dopo?.(); disegna(); }) },
          h('span.voce-corpo', null, h('span.voce-titolo', { style: { whiteSpace: 'normal' } }, (ok ? '✓ ' : '') + x.s.titolo), h('span.voce-sotto', null, x.m)), icona(ok ? 'spunta' : 'matita', 18)); })));
      if (fatti.size) corpo.append(h('div.tenue.piccolo', null, fatti.size + ' di ' + ids.length + ' fatte. Basta anche una sola: conta lo sforzo di ricordare.'));
      const r = rigaSerie(); if (r) corpo.append(r);
    };
    disegna();
    foglio({ titolo: 'Richiamo serale', etichettaSalva: 'Fatto', corpo, salva: () => {
      if (ids.length ? !fatti.size : !t.value.trim()) { avviso(ids.length ? 'Fai almeno una scheda a memoria: basta una.' : 'Scrivi prima qualcosa, anche poco: conta lo sforzo di ricordare.'); return false; }
      if (!ids.length) { segnaSerale(); dopo?.(); }
      avviso('Richiamo serale fatto.', 4000);
    } });
  }
  /** Chiusura della giornata (prima apriChiusura in app.js, 07-chiusura.ts): step di oggi, ripasso serale, concentrazione e sonno. */
  function chiusura(): void {
    // 22/12: dopo mezzanotte si chiude ancora ieri (Giornata.daChiudere) e lo step si sposta a oggi; +1 giorno, non +24 h (giorni di 25 ore)
    const gg = Giornata.daChiudere(), k = ymd(gg), g = Giornata.rec(k), domani = ymd(piuGiorni(gg, 1)), ieri = domani === ymd(oggi()),
      quale = ieri ? 'ieri' : 'oggi', dopo = ieri ? 'oggi' : 'domani';
    // step di oggi + quelli che questa chiusura aveva già spostato a domani (per poterli riportare)
    const voci = Studio.vociDelGiorno(gg).concat(Studio.vociDelGiorno(daDt(domani)).filter(x => (g.spostati || []).includes(x.v.k)))
      .filter(x => !x.v.speciale && x.p.modo !== 'raffinamento');
    const eranoVia = [...g.spostati || []], sposta = new Set<string>(eranoVia);
    let focus = g.focus || 0, sonno = g.sonno || 0, serale = !!g.ripassoSerale;
    const campi = () => ({ focus: focus || undefined, sonno: sonno || undefined, ripassoSerale: serale }), era = campi();
    const corpo = h('div.modulo');
    const chip = (val: number, att: number, testo: string, set: (v: number) => void) => h('button.chip' + (val === att ? '.attivo' : ''), { onclick: () => { set(val); disegnaC(); } }, testo);
    const disegnaC = () => {
      svuota(corpo);
      const righe = voci.map(x => {
        const fatto = Studio.stepFatto(x.v.k, x.p), n = Studio.trovaSotto(x.v.k) ? Studio.numeri(Studio.schedeDi(Studio.trovaSotto(x.v.k)!.sub)) : null;
        return h('div.widget-riga', null,
          h('span.nome', null, (fatto ? '✓ ' : '') + Studio.sigla(x.v.k), h('div.tenue.piccolo', null, n ? n.Pf + '/' + n.P + ' prioritarie' : x.v.t)),
          fatto ? h('span.tenue.piccolo', null, 'fatto') : h('button.chip' + (sposta.has(x.v.k) ? '.attivo' : ''), { onclick: () => { sposta.has(x.v.k) ? sposta.delete(x.v.k) : sposta.add(x.v.k); disegnaC(); } }, sposta.has(x.v.k) ? '→ ' + dopo : 'Sposta a ' + dopo));
      });
      [
        h('div.gruppo-titolo', null, 'Step di ' + quale),
        voci.length ? h('div.gruppo', null, righe) : h('div.tenue.piccolo', null, 'Nessuno step del piano ' + quale + '.'),
        // U-153: «potrai ripianificarlo» solo se dopo domani resta un giorno utile prima della chiusura del piano
        voci.some(x => !Studio.stepFatto(x.v.k, x.p)) ? h('div.tenue.piccolo', null, voci.some(x => !Studio.stepFatto(x.v.k, x.p) && Ripianifica.giorniUtili(domani, x.p).length)
          ? 'Se non lo sposti resta «in ritardo» e potrai ripianificarlo dopo.'
          : 'Se non lo sposti resta «in ritardo»: prima della chiusura del piano non restano giorni liberi per ripianificarlo.') : null,
        h('div.gruppo-titolo', null, 'Ripasso prima di dormire'),
        h('div.widget-riga', null, h('span.nome', null, '10–15 min di richiamo a memoria di ciò che hai studiato ' + quale, h('div.tenue.piccolo', null, 'Senza libro: scrivi o ripeti a voce i punti chiave, poi controlla. Il sonno fissa ciò che hai appena richiamato.')),
          h('label.interruttore', null, h('input', { type: 'checkbox', 'aria-label': 'Ripasso prima di dormire', checked: serale, onchange: (e: Event) => { serale = (e.target as HTMLInputElement).checked; } }), h('span'))),
        // fusione F5a (intervento 5): il richiamo serale dei rituali è questa riga, non un secondo richiamo
        serale ? null : h('div.bottoni', null, h('button.btn-testo', { type: 'button', onclick: () => apriSerale(() => { serale = era.ripassoSerale = true; if (corpo.isConnected) disegnaC(); }) }, 'Fallo adesso a libro chiuso')),
        h('div.gruppo-titolo', null, 'Concentrazione di ' + quale),
        h('div.chips', null, [1, 2, 3, 4, 5].map(v => chip(v, focus, ['😵', '😕', '😐', '🙂', '🔥'][v - 1] + ' ' + v, x => { focus = x; }))),
        h('div.gruppo-titolo', null, 'Ore di sonno la notte ' + (ieri ? 'prima' : 'scorsa')),
        h('div.chips', null, [5, 6, 7, 8, 9].map(v => chip(v, sonno, ore(v), x => { sonno = x; }))),
        g.mattino && g.sonno ? h('div.tenue.piccolo', null, 'Già segnato stamattina: cambialo solo se serve.') : null,
        rigaSerie(),
      ].forEach(el => { if (el) corpo.appendChild(el); });
    };
    disegnaC();
    foglio({ titolo: new Date().getHours() < 5 ? 'Chiudi ' + fmt(gg, { weekday: 'long', day: 'numeric' }) : 'Chiudi la giornata', corpo, etichettaSalva: 'Fatto', salva: () => {
      for (const x of voci) {
        const pid = x.p.id;
        if (sposta.has(x.v.k) && !Studio.stepFatto(x.v.k, x.p) && (!eranoVia.includes(x.v.k) || (Giornata.rec(k).spostati || []).includes(x.v.k))) Studio.sposta(x.v.k, domani, pid);   // riportato altrove: resta lì
        else if (eranoVia.includes(x.v.k) && !sposta.has(x.v.k)) Studio.sposta(x.v.k, null, pid);
      }
      scrivi(k, era, campi(), r => { r.chiuso = true; r.spostati = [...new Set([...(r.spostati || []).filter(x => sposta.has(x) || !eranoVia.includes(x)), ...[...sposta].filter(x => !eranoVia.includes(x))])]; });
      const dom = Studio.vociDelGiorno(daDt(domani)).map(x => x.v.speciale ? x.v.t : Studio.etichetta(x.v.k));
      avviso('Buonanotte. ' + maiuscola(dopo) + ': ' + (dom.length ? dom.join(' + ') : 'niente dal piano') + '.', 7000);
      setTimeout(proponiProfilo, 600);
    } });
  }
  return { intenzione, serie, rigaSerie, durataConsigliata, consiglioFasce, chiediFocus, fasciaSonno, apriMattino, studiateOggi, apriSerale, chiusura, memoria, valuta };
})();
