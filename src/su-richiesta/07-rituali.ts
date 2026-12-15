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
    for (const m of Stato.tutti<Rec & { log?: [string, number][] }>('memoria')) for (const l of m.log || []) if (l && l[0]) attivi.add(String(l[0]));
    for (const s of Stato.tutti<SessioneRec>('sessioneora')) if (s.voci.some(v => v.fatto && !v.esclusa && v.tipo !== 'pausa')) attivi.add(ymd(new Date(s.inizio)));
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
      'Il piano usa il sonno per decidere quanto è intenso. Puoi cambiarlo quando vuoi dal profilo di studio.').then(r => { if (r) { PianiAI.salvaProfilo({ ...p, oreSonnoMedie: x.fascia }); avviso('Profilo del piano aggiornato.'); } });
  }

  // ---------- mattino ----------
  function apriMattino(): void {
    const g = Giornata.rec(), domani = ymd(new Date(Date.now() + 864e5)), prossima = new Date();
    let sonno = g.sonno || 0, energia = g.energia || 0, dove = g.dove || '', sposta = '';
    prossima.setMinutes(prossima.getMinutes() < 30 ? 30 : 60, 0, 0);
    const ora = h('input.campo', { type: 'time', value: g.ora || String(prossima.getHours()).padStart(2, '0') + ':' + String(prossima.getMinutes()).padStart(2, '0'), 'aria-label': 'Quando inizi a studiare' }) as HTMLInputElement;
    const voci = Studio.vociDelGiorno(oggi()).filter(x => !x.v.speciale && x.p.modo !== 'raffinamento' && !Studio.stepFatto(x.v.k, x.p));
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
        h('label', null, 'Inizio', ora),
        h('div.chips', null, LUOGHI.map(([k, n]) => chipDi(k === dove, n, () => { dove = dove === k ? '' : k; }, disegna))),
        h('div.tenue.piccolo', null, 'Decidere prima quando e dove rende più probabile cominciare davvero.'),
        fasce ? h('div.tenue.piccolo', null, fasce) : null,
        h('div.gruppo-titolo', null, 'Dal piano oggi'),
        voci.length ? h('div.gruppo', null, voci.map(x => h('div.widget-riga', null, h('span.nome', null, Studio.sigla(x.v.k), h('div.tenue.piccolo', null, x.v.t)),
          voci.length > 3 && x === ultima ? chipDi(sposta === x.v.k, sposta === x.v.k ? '→ domani' : 'Sposta a domani', () => { sposta = sposta === x.v.k ? '' : x.v.k; }, disegna) : null)))
          : h('div.tenue.piccolo', null, 'Niente di nuovo dal piano: giornata da ripassi e consolidamento.'),
        voci.length > 3 ? h('div.tenue.piccolo', null, voci.length + ' step in un giorno sono tanti: se l’energia è bassa, sposta l’ultimo a domani.') : null,
      ].forEach(el => { if (el) corpo.appendChild(el); });
    };
    disegna();
    foglio({ titolo: 'Inizia la giornata', corpo, etichettaSalva: 'Fatto', salva: () => {
      const x = voci.find(v => v.v.k === sposta);
      if (x) Studio.sposta(x.v.k, domani, x.p.id);
      const frase = intenzione(ora.value, dove);
      Stato.salva(Object.assign(Giornata.rec(), { mattino: true, sonno: sonno || undefined, energia: energia || undefined, ora: ora.value || undefined, dove: dove || undefined, intenzione: frase || undefined }) as Giorno);
      avviso(frase ? frase + ' Buono studio.' : 'Buono studio.', 5000);
      setTimeout(proponiProfilo, 600);
    } });
  }

  // ---------- sera ----------
  /** Schede studiate oggi (sessioni di Studia ora e progressi segnati), al massimo 5: sono gli spunti del richiamo serale. */
  function studiateOggi(): string[] {
    const g = ymd(new Date()), ids = new Set<string>();
    for (const s of Stato.tutti<SessioneRec>('sessioneora')) if (ymd(new Date(s.inizio)) === g) for (const v of s.voci) if (v.fatto && v.id && trovaScheda(v.id)) ids.add(v.id);
    for (const p of Stato.tutti<Progresso>('progresso')) if (p.fatta && p.data === g && trovaScheda(p.id.slice(5))) ids.add(p.id.slice(5));
    return [...ids].slice(0, 5);
  }
  function segnaSerale(): void { const g = Giornata.rec(); if (!g.ripassoSerale) Stato.salva(Object.assign(g, { ripassoSerale: true })); }
  function apriSerale(dopo?: () => void): void {
    const ids = studiateOggi();
    const t = h('textarea.campo', { rows: 6, 'aria-label': 'Cosa ricordi di oggi', placeholder: 'I punti chiave di oggi, a memoria' }) as HTMLTextAreaElement;
    const f = foglio({ titolo: 'Richiamo serale', etichettaSalva: 'Fatto', corpo: h('div.modulo', null,
      h('p.piccolo', null, 'A libro chiuso, poco prima di dormire: richiama ciò che hai studiato oggi e il sonno lo consolida. 2–3 minuti a scheda.'),
      ids.length ? h('div.gruppo', null, h('div.gruppo-titolo', null, 'Oggi hai studiato'), ...ids.map(id => { const x = trovaScheda(id)!; return h('div.widget-riga', null, h('span.nome', null, x.s.titolo, h('div.tenue.piccolo', null, x.m))); }))
        : h('p.tenue.piccolo', null, 'Oggi non risultano schede studiate nell’app: scrivi a memoria i punti chiave, poi controlla sui tuoi materiali.'),
      t, rigaSerie()),
      salva: () => {
        if (!t.value.trim()) { avviso('Scrivi prima qualcosa, anche poco: conta lo sforzo di ricordare.'); return false; }
        segnaSerale(); avviso('Richiamo serale fatto.', 4000); if (dopo) setTimeout(dopo, 0);
      } });
    void f;
  }
  /** Chiusura della giornata (prima apriChiusura in app.js, 07-chiusura.ts): step di oggi, ripasso serale, concentrazione e sonno. */
  function chiusura(): void {
    const k = ymd(new Date()), g = Giornata.rec(k), domani = ymd(new Date(Date.now() + 86400000));
    // step di oggi + quelli che questa chiusura aveva già spostato a domani (per poterli riportare)
    const voci = Studio.vociDelGiorno(oggi()).concat(Studio.vociDelGiorno(daDt(domani)).filter(x => (g.spostati || []).includes(x.v.k)))
      .filter(x => !x.v.speciale && x.p.modo !== 'raffinamento');
    const sposta = new Set<string>(g.spostati || []);
    let focus = g.focus || 0, sonno = g.sonno || 0, serale = !!g.ripassoSerale, fg: ReturnType<typeof foglio> | undefined;
    const corpo = h('div.modulo');
    const chip = (val: number, att: number, testo: string, set: (v: number) => void) => h('button.chip' + (val === att ? '.attivo' : ''), { onclick: () => { set(val); disegnaC(); } }, testo);
    const disegnaC = () => {
      svuota(corpo);
      const righe = voci.map(x => {
        const fatto = Studio.stepFatto(x.v.k, x.p), n = Studio.trovaSotto(x.v.k) ? Studio.numeri(Studio.schedeDi(Studio.trovaSotto(x.v.k)!.sub)) : null;
        return h('div.widget-riga', null,
          h('span.nome', null, (fatto ? '✓ ' : '') + Studio.sigla(x.v.k), h('div.tenue.piccolo', null, n ? n.Pf + '/' + n.P + ' prioritarie' : x.v.t)),
          fatto ? h('span.tenue.piccolo', null, 'fatto') : h('button.chip' + (sposta.has(x.v.k) ? '.attivo' : ''), { onclick: () => { sposta.has(x.v.k) ? sposta.delete(x.v.k) : sposta.add(x.v.k); disegnaC(); } }, sposta.has(x.v.k) ? '→ domani' : 'Sposta a domani'));
      });
      [
        h('div.gruppo-titolo', null, 'Step di oggi'),
        voci.length ? h('div.gruppo', null, righe) : h('div.tenue.piccolo', null, 'Nessuno step del piano oggi.'),
        // U-153: «potrai ripianificarlo» solo se dopo domani resta un giorno utile prima della chiusura del piano
        voci.some(x => !Studio.stepFatto(x.v.k, x.p)) ? h('div.tenue.piccolo', null, voci.some(x => !Studio.stepFatto(x.v.k, x.p) && Ripianifica.giorniUtili(domani, x.p).length)
          ? 'Se non lo sposti resta «in ritardo» e potrai ripianificarlo dopo.'
          : 'Se non lo sposti resta «in ritardo»: prima della chiusura del piano non restano giorni liberi per ripianificarlo.') : null,
        h('div.gruppo-titolo', null, 'Ripasso prima di dormire'),
        h('div.widget-riga', null, h('span.nome', null, '10–15 min di richiamo a memoria di ciò che hai studiato oggi', h('div.tenue.piccolo', null, 'Senza libro: scrivi o ripeti a voce i punti chiave, poi controlla. Il sonno fissa ciò che hai appena richiamato.')),
          h('label.interruttore', null, h('input', { type: 'checkbox', 'aria-label': 'Ripasso prima di dormire', checked: serale, onchange: (e: Event) => { serale = (e.target as HTMLInputElement).checked; } }), h('span'))),
        // fusione F5a (intervento 5): il richiamo serale dei rituali è questa riga, non un secondo richiamo
        serale ? null : h('div.bottoni', null, h('button.btn-testo', { type: 'button', onclick: () => apriSerale(() => { serale = true; if (corpo.isConnected) disegnaC(); }) }, 'Fallo adesso a libro chiuso')),
        h('div.gruppo-titolo', null, 'Concentrazione di oggi'),
        h('div.chips', null, [1, 2, 3, 4, 5].map(v => chip(v, focus, ['😵', '😕', '😐', '🙂', '🔥'][v - 1] + ' ' + v, x => { focus = x; }))),
        h('div.gruppo-titolo', null, 'Ore di sonno la notte scorsa'),
        h('div.chips', null, [5, 6, 7, 8, 9].map(v => chip(v, sonno, ore(v), x => { sonno = x; }))),
        g.mattino && g.sonno ? h('div.tenue.piccolo', null, 'Già segnato stamattina: cambialo solo se serve.') : null,
        rigaSerie(),
      ].forEach(el => { if (el) corpo.appendChild(el); });
    };
    disegnaC();
    fg = foglio({ titolo: 'Chiudi la giornata', corpo, etichettaSalva: 'Fatto', salva: () => {
      for (const x of voci) {
        const pid = x.p.id;
        if (sposta.has(x.v.k) && !Studio.stepFatto(x.v.k, x.p)) Studio.sposta(x.v.k, domani, pid);
        else if ((g.spostati || []).includes(x.v.k) && !sposta.has(x.v.k)) Studio.sposta(x.v.k, null, pid);
      }
      Stato.salva(Object.assign(Giornata.rec(k), { chiuso: true, focus: focus || undefined, sonno: sonno || undefined, ripassoSerale: serale, spostati: Array.from(sposta) }) as Giorno);
      const dom = Studio.vociDelGiorno(daDt(domani)).map(x => x.v.speciale ? x.v.t : Studio.etichetta(x.v.k));
      avviso('Buonanotte. Domani: ' + (dom.length ? dom.join(' + ') : 'niente dal piano') + '.', 7000);
      setTimeout(proponiProfilo, 600);
    } });
    void fg;
  }
  return { intenzione, serie, rigaSerie, durataConsigliata, consiglioFasce, chiediFocus, fasciaSonno, apriMattino, studiateOggi, apriSerale, chiusura };
})();
