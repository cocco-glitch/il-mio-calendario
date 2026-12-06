// 07-profilostudio.ts — D19 (06/12/2026): profilo di studio a schede (chunk profilo-studio.js), una domanda per schermata.
// Solo domande con prove che cambiano il piano: rMEQ (Adan & Almirall 1991) per il cronotipo, ore di sonno, pausa preferita.
// Tolte età, canale preferito (stili di apprendimento, Pashler 2008), reazione agli errori. Scheda: docs/scouting/2026-12-06-questionario-piano.md.
// Le risposte restano su questo dispositivo (PianiAI.salvaProfilo). Si apre da sola al primo piano, poi da «Modifica».

interface DomandaProfilo { tit: string; perche: string; nonSo: number | string | null; scelte: [string, string, number | string][]; }

const ProfiloStudio = (() => {
  const R = 'domanda del questionario rMEQ (Adan e Almirall, 1991), che stima il tuo cronotipo: lo studio più impegnativo va nelle ore in cui rendi di più.';
  const DOMANDE: DomandaProfilo[] = [
    { tit: 'Se fossi libero di organizzarti la giornata, a che ora ti alzeresti?', perche: R, nonSo: null,
      scelte: [['🌄', '5:00 – 6:30', 5], ['🌅', '6:30 – 7:45', 4], ['☀️', '7:45 – 9:45', 3], ['🌤️', '9:45 – 11:00', 2], ['🛌', '11:00 – 12:00', 1]] },
    { tit: 'Nella prima mezz’ora dopo il risveglio, come ti senti?', perche: R, nonSo: null,
      scelte: [['😩', 'Molto stanco', 1], ['🥱', 'Abbastanza stanco', 2], ['😊', 'Abbastanza riposato', 3], ['😃', 'Molto riposato', 4]] },
    { tit: 'A che ora di sera ti senti stanco e hai bisogno di dormire?', perche: R, nonSo: null,
      scelte: [['🌆', '20:00 – 21:00', 5], ['🌇', '21:00 – 22:15', 4], ['🌃', '22:15 – 0:45', 3], ['🌌', '0:45 – 2:00', 2], ['🦉', '2:00 – 3:00', 1]] },
    { tit: 'In quale momento della giornata ti senti al massimo?', perche: R, nonSo: null,
      scelte: [['🌄', '5:00 – 8:00', 5], ['☀️', '8:00 – 10:00', 4], ['🌤️', '10:00 – 17:00', 3], ['🌆', '17:00 – 22:00', 2], ['🌙', '22:00 – 5:00', 1]] },
    { tit: 'Si parla di persone «mattutine» e «serotine». Tu come ti consideri?', perche: R, nonSo: null,
      scelte: [['🐓', 'Decisamente mattutino', 6], ['🌅', 'Più mattutino che serotino', 4], ['🌙', 'Più serotino che mattutino', 2], ['🦉', 'Decisamente serotino', 0]] },
    { tit: 'Quante ore dormi di solito a notte?', nonSo: '7-9',
      perche: 'sotto le 6 ore le cose nuove si fissano peggio: il piano diventa più leggero e ti ricorda di dormirne almeno 7.',
      scelte: [['🥱', 'Meno di 6', '<6'], ['😐', '6 – 7', '6-7'], ['😴', '7 – 9', '7-9'], ['🛌', 'Più di 9', '>9']] },
    { tit: 'Dopo quanto studio di fila ti serve una pausa?', nonSo: 45,
      perche: 'decide quanto sono lunghi i blocchi del piano (al massimo 50 minuti) e la pausa tra uno e l’altro.',
      scelte: [['🐇', 'Circa 30 minuti', 30], ['⏱️', 'Circa 45 minuti', 45], ['🐢', 'Un’ora o più', 60]] },
  ];
  const hm = (m: number) => Math.floor(m / 60) % 24 + ':' + String(m % 60).padStart(2, '0');

  /** Apre il questionario (sul riepilogo se il profilo c'è già). Promessa: il profilo salvato, o null se chiuso senza salvare. */
  function apri(crea = false): Promise<ProfiloBiopsicologico | null> {
    return new Promise(fine => {
      const p0 = PianiAI.profiloSalvato(), n = DOMANDE.length;
      const risp: (number | string | null | undefined)[] = p0 ? [...(p0.rmeq || [null, null, null, null, null]), p0.oreSonnoMedie, p0.bloccoMin] : [];
      let i = p0 ? n : 0, esito: ProfiloBiopsicologico | null = null, daRiepilogo = false;
      const corpo = h('div.prof');
      const fg = foglio({ titolo: 'Il tuo profilo di studio', corpo, allaChiusura: () => fine(esito) });
      const profilo = () => Pianificatore.normalizzaProfilo({ rmeq: risp.slice(0, 5).map(x => typeof x === 'number' ? x : null),
        oreSonnoMedie: risp[5] != null ? risp[5] : DOMANDE[5].nonSo, bloccoMin: risp[6] != null ? risp[6] : DOMANDE[6].nonSo });
      const salva = (p: ProfiloBiopsicologico) => { PianiAI.salvaProfilo(p); esito = p; fg.chiudi(); };
      const vai = (j: number) => { i = daRiepilogo && j > i ? n : j; if (i >= n) daRiepilogo = false; disegna(); };
      const testa = (t: string) => h('div.prof-testa', null, h('span.tenue.piccolo', null, t),
        h('div.prof-punti', { 'aria-hidden': 'true' }, ...DOMANDE.map((_, j) => h('span' + (j === i ? '.attuale' : risp[j] !== undefined ? '.fatto' : '')))));

      function domanda(): void {
        const d = DOMANDE[i], leg = h('legend.prof-tit', { tabIndex: -1 }, d.tit);
        let tocco = false, via = false;
        const dopo = () => { if (via) return; via = true; setTimeout(() => vai(i + 1), 220); };
        const avanti = h('button.btn', { type: 'button', disabled: risp[i] === undefined, onclick: () => vai(i + 1) }, 'Avanti') as HTMLButtonElement;
        // tocco o clic: si sceglie e si va avanti; da tastiera (frecce) si sceglie soltanto, poi «Avanti» o Invio
        const scelte = d.scelte.map(([em, t, val]) => h('label.prof-scelta', { onpointerup: () => { tocco = true; if (risp[i] === val) dopo(); } },
          h('input', { type: 'radio', name: 'prof-' + i, checked: risp[i] === val, onchange: () => { risp[i] = val; avanti.disabled = false; if (tocco) dopo(); } }),
          h('span.prof-emoji', { 'aria-hidden': 'true' }, em), h('span', null, t)));
        corpo.append(testa('Domanda ' + (i + 1) + ' di ' + n + (i ? '' : ' · circa 1 minuto')),
          h('fieldset.prof-domanda', { onkeydown: (e: KeyboardEvent) => { if (e.key === 'Enter' && risp[i] !== undefined) { e.preventDefault(); vai(i + 1); } } },
            leg, h('p.prof-perche', null, h('b', null, 'Perché te lo chiedo: '), d.perche), h('div.prof-scelte', null, ...scelte)),
          h('div.prof-azioni', null,
            i ? h('button.btn-testo', { type: 'button', onclick: () => vai(i - 1) }, '← Indietro')
              : p0 ? h('span') : h('button.btn-testo', { type: 'button', onclick: () => salva(Pianificatore.normalizzaProfilo({})) }, 'Salta'),
            h('button.btn.neutro', { type: 'button', onclick: () => { risp[i] = d.nonSo; vai(i + 1); } }, 'Non so'), avanti));
        leg.focus();
      }

      function riepilogo(): void {
        const p = profilo(), g = Pianificatore.applicaGuardRailBiologici(3, p), [cr, so, pa] = Pianificatore.descriviProfilo(p).split(' · ');
        const tot = p.rmeq && p.rmeq.every(x => x != null) ? (p.rmeq as number[]).reduce((a, x) => a + x, 0) : null;
        const chip = (em: string, t: string, j: number) => h('button.prof-chip', { type: 'button', 'aria-label': 'Cambia: ' + t, onclick: () => { daRiepilogo = true; vai(j); } }, em + ' ' + t + ' ✎');
        const tit = h('h3.prof-tit', { tabIndex: -1 }, 'Ecco il tuo profilo');
        corpo.append(testa('Riepilogo'), tit,
          h('div.prof-chips', null, chip('🧭', cr + (tot != null ? ' (rMEQ ' + tot + '/25)' : ' (stima: risposte incomplete)'), 0), chip('😴', so, 5), chip('⏱️', pa, 6)),
          h('div.prof-effetti', null, h('b', null, 'Così cambia il tuo piano'), h('ul', null,
            h('li', null, 'Teoria nuova ed esercizi nelle ore ' + Pianificatore.picchiCircadiani(p.cronotipo).map(([a, b]) => hm(a) + '–' + hm(b)).join(' e ') + ', se studi in quelle ore. Le ore totali non cambiano.'),
            h('li', null, 'Tra le ' + Pianificatore.dipCronotipo(p.cronotipo).map(hm).join(' e le ') + ', quando di solito si cala dopo pranzo, solo flashcard e ripassi leggeri.'),
            h('li', null, 'Blocchi di al massimo ' + Math.min(50, p.bloccoMin) + ' minuti, poi ' + g.pausaMin + ' minuti di pausa senza schermi.'),
            g.avvisi.length ? h('li', null, g.avvisi.join(' ')) : null)),
          h('p.tenue.piccolo', null, 'Le risposte restano su questo dispositivo. Le cambi da «Modifica» nel modulo del piano o da Altro › Studio e AI.'),
          h('div.prof-azioni', null, h('button.btn-testo', { type: 'button', onclick: () => vai(n - 1) }, '← Indietro'),
            h('button.btn', { type: 'button', onclick: () => salva(p) }, crea ? 'Salva e crea il piano' : 'Salva il profilo')));
        tit.focus();
      }

      function disegna(): void { svuota(corpo); if (i >= n) riepilogo(); else domanda(); }
      disegna();
    });
  }
  return { apri, DOMANDE };
})();
