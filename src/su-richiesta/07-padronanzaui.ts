// 07-padronanzaui.ts — motore unificato, blocco 7: vista «Padronanza per concetto» in Studio › Statistiche.
//
// Decisione utente 26/11 (Sessione 8): per materia «N di M concetti consolidati» con barra a 5 stati, poi scheda → concetti con lo
// stato e il MOTIVO, e un'azione (rifai il quiz). Scouting: le dashboard da sole non migliorano il rendimento (revisione di 38 studi,
// Kaliisa & Saqr 2023) [A]; un'autovalutazione accurata sì (Dunlosky & Rawson 2012) [B] → testo onesto + azione, niente percentuali
// inventate: un concetto mai verificato resta «non verificato», non 0%. Solo lettura: la vista non scrive nulla.

const PadronanzaUI = (() => {
  const VARI: StatoConcetto[] = ['da_studiare', 'da_consolidare', 'in_consolidamento', 'consolidato', 'non_verificato'];
  const COL: Record<StatoConcetto, string> = {
    da_studiare: 'var(--rosso)', da_consolidare: 'color-mix(in srgb, var(--rosso) 45%, var(--sup2))',
    in_consolidamento: 'color-mix(in srgb, var(--accento) 45%, var(--sup2))', consolidato: 'var(--accento)', non_verificato: 'var(--linea)',
  };
  const plur = (s: StatoConcetto, n: number) => n === 1 ? Concetti.NOMI[s] : s === 'consolidato' ? 'consolidati' : s === 'non_verificato' ? 'non verificati' : Concetti.NOMI[s];
  const ICO: Record<StatoConcetto, string> = { da_studiare: '●', da_consolidare: '◐', in_consolidamento: '◑', consolidato: '✔', non_verificato: '○' };

  function barra5(n: Record<StatoConcetto, number>, tot: number, nome: string): HTMLElement {
    const testo = VARI.filter(s => n[s]).map(s => n[s] + ' ' + plur(s, n[s])).join(', ');
    return h('div.pad-barra', { role: 'img', 'aria-label': nome + ': ' + testo },
      VARI.filter(s => n[s]).map(s => h('span', { style: { width: (n[s] / Math.max(1, tot)) * 100 + '%', background: COL[s] }, title: n[s] + ' ' + plur(s, n[s]) })));
  }
  function apriQuiz(sk: string): void {
    const t = trovaScheda(sk); if (!t) { avviso('Scheda non trovata nei corsi caricati.'); return; }
    void avviaQuizScheda(t.pk, t.m, t.micro, t.s);   // U-073 A1: ingresso unico (app con domande locali, altrimenti Drive)
  }
  const BUCO: Record<BucoCon, string> = { senza_domande: 'nessuna domanda: non si può verificare', poche_domande: 'meno di ' + Concetti.MIN_AFFIDABILE + ' domande: non si può verificare',
    debole: 'debole: verificalo', non_verificato: 'mai verificato', senza_pagine: 'nessuna pagina o slide citata dalle domande' };
  /** Fase 5: obiettivo → concetto → pagine → domande → risultato, con l'azione per il buco. Sola lettura. */
  async function matrice(det: HTMLDetailsElement, t: NonNullable<ReturnType<typeof trovaScheda>>, giorno: string): Promise<void> {
    const ul = det.querySelector('ul.pad-concetti'); if (!ul) return;
    // 14/12 allineamento 4: scheletro fermo finché arrivano le domande; poi la riga di stato e l'elenco in dissolvenza
    const stato = h('p.tenue.piccolo', { role: 'status' }), sk = scheletro('Carico le domande della scheda'); ul.before(sk);
    let b: Awaited<ReturnType<typeof Banca.scheda>>;
    try { b = await Banca.scheda(t.pk, t.m, t.micro, t.s); } catch (e) { console.warn('Padronanza: banca', e); sk.replaceWith(stato); stato.textContent = 'Domande non disponibili: resta l\'elenco dei concetti verificati.'; return; }
    const righe = Concetti.matrice(t.s.id, t.s.titolo, b.focus || '', b.domande.map(d => ({ id: d.id, q: d.q, giusta: d.t === 'mcq' && d.o ? d.o[0] : String(d.show || ''),
      spieg: Array.isArray(d.e) ? d.e.join(' ') : String(d.e || ''), concetto: (d as DomB & { concetto?: string }).concetto, cit: d.cit, sourceRef: d.sourceRef })), Stato.tutti<MemoriaCon>('memoria'), giorno, Locale, titoloCitato);
    // A108: concetto → pagina citata da una sua domanda (stesso controllo di libro, file e versione del quiz)
    const rif = (x: RigaMatrice) => b.domande.find(d => x.ids.includes(d.id) && d.sourceRef)?.sourceRef;
    async function pagina(r: SourceRefN): Promise<void> {
      try { await caricaStudioVerifica(); await apriPaginaCitata(t.pk, t.m, t.micro, t.s, r); } catch (e) { avviso(e instanceof Error ? e.message : String(e)); }
    }
    const buchi = righe.filter(x => x.buco && x.buco !== 'senza_pagine').length, ai = !t.pk.proprio && !Dominio.senzaAI();
    sk.replaceWith(arrivato(stato)); arrivato(ul);
    stato.textContent = buchi ? '⚠️ ' + buchi + (buchi === 1 ? ' concetto da sistemare' : ' concetti da sistemare') + ' su ' + righe.filter(x => !x.ripiego).length : '✔ Ogni concetto ha domande sufficienti ed è verificato';
    // poche domande: prima crearne altre (AI, se c'è) ma la verifica resta possibile con quelle che ci sono; nessun buco senza azione se ci sono domande
    const azione = (x: RigaMatrice) => h('span.chips', null,
      (x.buco === 'senza_domande' || x.buco === 'poche_domande') && ai ? h('button.btn.neutro', { 'aria-label': 'Domande AI per ' + x.etichetta, onclick: () => AIGen.avvia(t.pk, t.m, t.micro, t.s) }, '🤖 Domande AI') : null,
      x.domande && x.buco !== 'senza_pagine' && x.p.stato !== 'consolidato' ? h('button.btn.neutro', { 'aria-label': 'Verifica ' + x.etichetta, onclick: () => void VerificaConcetti.avvia(t.s.id, [x.etichetta]) }, '🧩 Verifica') : null,
      // intervento 13 (16/12): concetto debole → la lezione della scheda, aperta su di lui
      x.p.stato.startsWith('da_') ? h('button.btn.neutro', { 'aria-label': 'A lezione con Wind su ' + x.etichetta, onclick: () => conLezione('perConcetto', t.s, x.etichetta, b.focus) }, 'A lezione') : null);
    ul.replaceWith(h('ul.pad-concetti.pad-matrice', { 'aria-label': 'Matrice dei concetti di ' + t.s.titolo }, righe.map(x => h('li', null,
      h('span', { style: { color: x.p.stato === 'non_verificato' ? 'var(--tenue)' : COL[x.p.stato] }, 'aria-hidden': 'true' }, ICO[x.p.stato] + ' '),
      h(x.ripiego ? 'span.tenue' : 'strong', null, x.etichetta),
      h('div.tenue.piccolo', null, 'Pagine: ' + (x.pagine.length ? x.pagine.join(' · ') : 'nessuna') + ' · Domande: ' + x.domande
        + ' · ' + Concetti.NOMI[x.p.stato] + (x.p.stato !== 'non_verificato' ? ' (' + x.p.motivo + ')' : '')),
      ((r) => r ? h('button.btn-testo', { type: 'button', 'aria-label': 'Apri la pagina del libro per ' + x.etichetta, onclick: () => void pagina(r) }, '📖 Apri pagina ' + r.pagina) : null)(rif(x)),
      x.buco ? h('div.riga-tra.piccolo', null, h('span', null, '⚠️ ' + BUCO[x.buco]), azione(x)) : null))));
  }
  /** Riempie la sezione (il guscio lo crea vistaStatistiche nel bundle principale). */
  function riempi(el: HTMLElement): void {
    const g = ymd(new Date()), righe = Concetti.riepilogo(Stato.tutti<MemoriaCon>('memoria'), g);
    svuota(el);
    el.appendChild(h('h2.card-titolo', null, '🧩 Padronanza per concetto'));
    el.appendChild(h('p.tenue.piccolo', null, 'Conta solo i quiz: lettura e appunti non la cambiano. Consolidato = verificato in almeno 3 giorni su 7 o più, ultime 2 verifiche ≥ 80%.'));
    // fase 9 (27/11): quiz manuali sui deboli e cumulativi (ComponiQuiz), anche con le sole schede fatte senza quiz in app
    el.appendChild(h('div.chips', null, h('button.btn', { type: 'button', onclick: () => ComponiQuiz.apri({ tipo: 'deboli' }) }, '🎯 Quiz sui punti deboli'),
      h('button.btn.neutro', { type: 'button', onclick: () => ComponiQuiz.apri({ tipo: 'cumulativo' }) }, '📚 Quiz cumulativo')));
    if (!righe.length) { el.appendChild(h('p.tenue.piccolo', null, 'Nessun concetto verificato: fai il quiz di una scheda della banca.')); return; }
    const perM = new Map<string, typeof righe>();
    for (const r of righe) { const t = trovaScheda(r.sk), m = t ? materiaUnica(t.m) : '?'; const l = perM.get(m) || []; l.push(r); perM.set(m, l); }
    for (const [m, l] of perM) {
      const n = Object.fromEntries(VARI.map(s => [s, 0])) as Record<StatoConcetto, number>;
      let tot = 0;
      for (const r of l) { for (const c of r.concetti) n[c.p.stato]++; n.non_verificato += r.totale - r.concetti.length; tot += r.totale; }
      const nome = m === '?' ? 'Altro' : nomeMateria(m), debole = l.find(r => r.insieme !== 'consolidato');
      el.appendChild(h('div.pad-materia', null,
        h('h3.pad-nome', { style: { '--c': m === '?' ? 'var(--tenue)' : coloreMateria(m) } }, nome),
        h('div.tenue.piccolo', null, n.consolidato + ' di ' + tot + ' concetti consolidati · ' + l.length + (l.length === 1 ? ' scheda verificata' : ' schede verificate')),
        barra5(n, tot, nome),
        h('div.pad-legenda.tenue.piccolo', null, VARI.filter(s => n[s]).map(s => h('span', null, h('i', { style: { background: COL[s] }, 'aria-hidden': 'true' }), n[s] + ' ' + plur(s, n[s])))),
        debole ? h('button.btn.neutro', { onclick: () => apriQuiz(debole.sk) }, '▶ Inizia dalla più debole') : null,
        l.map(r => {
          const t = trovaScheda(r.sk), tit = t ? t.micro + ' · ' + t.s.titolo : r.sk;
          const ver = r.totale - r.nonVerificati;
          const det = h('details.pad-scheda', { 'data-chiave': 'pad-' + r.sk },   // 08/12: si riapre anche se il titolo cambia (09-main.ts)
            h('summary', null, ICO[r.insieme] + ' ' + tit, h('span.tenue.piccolo', null, ' — ' + Concetti.NOMI[r.insieme] + ' (' + ver + '/' + r.totale + ' verificati)')),
            h('ul.pad-concetti', null,
              r.concetti.map(c => h('li', null, h('span', { style: { color: c.p.stato === 'non_verificato' ? 'var(--tenue)' : COL[c.p.stato] }, 'aria-hidden': 'true' }, ICO[c.p.stato] + ' '),
                h('strong', null, c.etichetta), h('span.tenue.piccolo', null, ' — ' + Concetti.NOMI[c.p.stato] + ': ' + c.p.motivo))),
              r.totale > r.concetti.length ? h('li.tenue.piccolo', null, '○ ' + (r.totale - r.concetti.length) + ' concetti non ancora verificati') : null,
              r.ripiego ? h('li.tenue.piccolo', null, 'Domande senza concetto distinto: ' + Concetti.NOMI[r.ripiego.stato] + ' (' + r.ripiego.motivo + '). Correggile da «Modifica domanda» › Concetto.') : null),
            t ? h('button.btn.neutro', { onclick: () => apriQuiz(r.sk) }, '🧩 Rifai il quiz') : null) as HTMLDetailsElement;
          // fase 5: alla prima apertura la lista diventa la matrice (servono le domande della scheda: niente all'avvio di Statistiche)
          if (t) det.addEventListener('toggle', () => { if (det.open && !det.dataset.matrice) { det.dataset.matrice = '1'; void matrice(det, t, g); } });
          return det;
        })));
    }
  }
  return { riempi };
})();
