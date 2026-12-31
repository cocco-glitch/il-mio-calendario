// ============================================================
// 07-giornata.ts — «Prepara la giornata» (16/12 notte, richiesta dell'utente; scheda docs/scouting/2026-12-16-genera-giornata.md).
// Una schermata sola, come Gizmo: giornate del piano AI (casella a tre stati) con i loro argomenti, «Cosa preparo» e una barra
// con il riepilogo e «Genera». La giornata di un argomento è quella della sua prima voce in calendario (PianificazioneQuiz.daPianoAI).
// «Genera» apre il caricatore a passi della coda (CodaQuizUI.apri con `unita`): stessa generazione collaudata, nessun doppione.
// ============================================================

const PreparaGiornata = (() => {
  const GG = ['dom', 'lun', 'mar', 'mer', 'gio', 'ven', 'sab'];
  const nomeG = (d: string) => d ? GG[new Date(d + 'T12:00:00').getDay()] + ' ' + +d.slice(8, 10) + '/' + d.slice(5, 7) : 'Senza data';
  /** `quando`: dal tocco prolungato, la giornata di oggi o di domani già scelta; dal layout a rami, gli argomenti a cui manca qualcosa quel giorno; senza, la prima giornata con argomenti da preparare. */
  async function apri(pianoId: string, quando?: 'oggi' | 'domani' | string[]): Promise<void> {
    await caricaStrumentiQuiz();
    // N75.1: nel layout nuovo Quiz e Flashcard stanno in alto, gli stessi tasti di «Crea» con la stessa memoria; se il pezzo non arriva resta la casella
    const nuovo = !!rami() && await caricaChunk('crea-rami.js', () => typeof CreaRami !== 'undefined').then(() => true, () => false), conCarte = () => nuovo ? CreaRami.cosa().carte : carte.checked;
    const p = Studio.pkPiani().find(x => x.id === pianoId) as unknown as PkPianoAI | undefined;
    if (!p) { avviso('Piano non trovato.'); return; }
    const lista = PianificazioneQuiz.daPianoAI(p, (v, g) => Studio.dataVoce(v, g, p.id)).filter(u => u.micro.pagine0 || u.micro.fileId || u.primaData);
    const lavori = (await CodaQuiz.lista(CodaQuiz.accountAttuale())).filter(l => l.specifica.pianoId === p.id && l.sorgente.tipo !== 'qcreato');
    const pronte = (id: string) => { const l = lavori.find(x => x.specifica.microstep === id); return l ? CodaQuiz.valideDi(l.risultati || [], l.revisioni || []) : -1; };
    const oggi = ymd(new Date()), domani = ymd(piuGiorni(new Date(), 1)), giorni = new Map<string, UnitaPianoCoda[]>();
    for (const u of lista) { const d = u.primaData || ''; giorni.set(d, [...(giorni.get(d) || []), u]); }
    const date = [...giorni.keys()], scelte = Array.isArray(quando) ? new Set(quando) : null, prima = scelte ? '' : quando ? (quando === 'oggi' ? oggi : domani) : date.find(d => d >= oggi && giorni.get(d)!.some(u => pronte(u.micro.id) < 0)) || '';
    const carte = h('input', { type: 'checkbox', checked: true, 'data-carte': '' }) as HTMLInputElement;
    const intensita = h('select', { 'aria-label': 'Quante domande' }, h('option', { value: '1' }, 'Poche domande'), h('option', { value: '2', selected: true }, 'Domande: normale'), h('option', { value: '3' }, 'Tante domande')) as HTMLSelectElement;
    const riepilogo = h('p.gg-riep', { role: 'status', 'aria-live': 'polite' }), genera = h('button.btn', { type: 'button' }, 'Genera') as HTMLButtonElement;
    const tutte = () => [...elenco.querySelectorAll<HTMLInputElement>('input[data-uid]')];
    function sinc(): void {
      elenco.querySelectorAll<HTMLElement>('[data-giorno]').forEach(g => {
        const f = [...g.querySelectorAll<HTMLInputElement>('input[data-uid]')], n = f.filter(x => x.checked).length, c = g.querySelector<HTMLInputElement>('input[data-tutto]')!;
        c.checked = n === f.length; c.indeterminate = n > 0 && n < f.length;
      });
      const sc = tutte().filter(x => x.checked).map(x => x.dataset.uid!), nuove = sc.filter(id => pronte(id) < 0), giaP = sc.length - nuove.length;
      const q = nuove.length ? PianificazioneQuiz.calcola({ modalita: 'auto', massimoTotale: 200, intensita: Number(intensita.value) as 1 | 2 | 3, microstep: nuove.map(id => lista.find(u => u.micro.id === id)!.micro) }).totale : 0;
      riepilogo.textContent = sc.length ? sc.length + (sc.length === 1 ? ' argomento' : ' argomenti') + (q ? ' · circa ' + q + ' domande' + (conCarte() ? ' e le flashcard' : '') : '') + (giaP ? ' · ' + giaP + ' già pronti' : '') : 'Scegli una giornata o un argomento';
      genera.disabled = !sc.length;
    }
    const riga = (u: UnitaPianoCoda) => { const n = pronte(u.micro.id), pg = u.micro.pagine0;
      return h('label.gg-arg', null, h('input', { type: 'checkbox', 'data-uid': u.micro.id, checked: n < 0 && (scelte ? scelte.has(u.micro.id) : prima !== '' && u.primaData === prima), onchange: sinc }),
        h('span.gg-t', null, u.titolo, h('small', null, (pg ? pagTesto(pg[0], pg[1]) + ' · ' : '') + (n < 0 ? 'da preparare' : n + (n === 1 ? ' domanda pronta' : ' domande pronte'))))); };
    const giorno = (d: string) => {
      const us = giorni.get(d)!, su = d === prima || !!scelte && us.some(u => scelte.has(u.micro.id)), lista2 = h('div.gg-lista', { hidden: !su }, ...us.map(riga));
      const apriB = h('button.gg-apri', { type: 'button', 'data-apri': '', 'aria-expanded': String(su), 'aria-label': 'Mostra gli argomenti di ' + nomeG(d),
        onclick: () => { lista2.hidden = !lista2.hidden; apriB.setAttribute('aria-expanded', String(!lista2.hidden)); } }, icona('giu', 18));
      const tutto = h('input', { type: 'checkbox', 'data-tutto': '', onchange: () => { lista2.querySelectorAll<HTMLInputElement>('input[data-uid]').forEach(x => { x.checked = tutto.checked; }); sinc(); } }) as HTMLInputElement;
      return h('div.gg-giorno' + (d === oggi ? '.oggi' : ''), { 'data-giorno': d },
        h('div.gg-testa', null, h('label.gg-data', null, tutto, h('b', null, d === oggi ? 'Oggi' : d === domani ? 'Domani' : nomeG(d)),
          h('small', null, us.length + (us.length === 1 ? ' argomento' : ' argomenti'))), apriB), lista2);
    };
    const passate = date.filter(d => d && d < oggi), future = date.filter(d => !d || d >= oggi);
    const elenco = h('div.gg-elenco', null,
      passate.length ? h('details.gg-passate', { open: !!scelte && passate.some(d => giorni.get(d)!.some(u => scelte.has(u.micro.id))) }, h('summary', null, 'Giornate passate (' + passate.length + ')'), ...passate.map(giorno)) : null,
      ...future.map(giorno),
      lista.length ? null : h('p.tenue', null, 'Questo piano non ha argomenti con pagine: i quiz nascono dalle pagine del libro.'));
    [carte, intensita].forEach(x => x.addEventListener('change', sinc));
    const corpo = h('div.gg', { 'data-giornata': '' },
      nuovo ? CreaRami.tasti(sinc) : h('p.tenue.piccolo', null, 'Scegli le giornate o i singoli argomenti: preparo i quiz dalle pagine del libro e, se vuoi, le flashcard dalle domande pronte.'),
      elenco, nuovo ? h('div.gg-cosa', null, intensita) : null,
      // la barra in fondo resta in vista: cosa preparo (flashcard, quantità), riepilogo e un solo «Genera»
      h('div.gg-piede', { 'data-giornata-piede': '' }, nuovo ? null : h('div.gg-cosa', null, h('label.chip', null, carte, ' Flashcard'), intensita), h('div.gg-va', null, riepilogo, genera)));
    const fg = foglio({ titolo: 'Prepara la giornata', corpo, senzaBozza: true });
    genera.onclick = () => { const ids = tutte().filter(x => x.checked).map(x => x.dataset.uid!); if (!ids.length) return;
      fg.chiudi(); CodaQuizUI.apri({ pianoId: p.id, unita: ids, carte: conCarte(), intensita: intensita.value }); };
    sinc();
    if (!navigator.webdriver || (window as unknown as { __aiutiAuto?: boolean }).__aiutiAuto) setTimeout(() => conAiuti(() => Aiuti.uno('giornatascelta'), true), 600);
  }
  return { apri };
})();
