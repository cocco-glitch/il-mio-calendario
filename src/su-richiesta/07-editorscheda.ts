// 07-editorscheda.ts — 16/12 (R4): editor della scheda di un corso proprio («+ Aggiungi scheda», «Modifica scheda»), uscito da app.js
// (07-extra.ts) per fare posto alla lezione nel menu della voce del piano. Stesso codice; si carica al primo tocco (editorSchedaPropria).
const EditorScheda = {
  apri(pk0: PkStep, mat0: MateriaS, sub0: SottoS, s0?: SchedaS): void {
    /** Il corso di adesso, non quello di quando il foglio si è aperto (25/12, corsoOra in 07-extra.ts). */
    const gemelli = omonimiDi(mat0, sub0), leggi = () => { const pk = corsoOra(pk0.id), sub = qualeArgomento(pk?.materie.find(m => m.m === mat0.m)?.sottostep, sub0.k, sub0.titolo, gemelli); return { pk, mi: sub && (sub.microstep[0] ||= { n: sub.n + '.1', schede: [] }) }; };
    const titolo = h('input.titolo-grande', { type: 'text', placeholder: 'Es. Quiz cuore 1, Esercizi cap. 3, Flashcard…', value: s0 ? s0.titolo : '' }) as HTMLInputElement;
    const tipo = selettore([['P', 'Prioritaria (da fare subito)'], ['R', 'Raffinamento (dopo)']], s0 ? s0.tipo : 'P');
    const pagine = h('input', { type: 'text', placeholder: 'es. 12-18, 25', value: s0 ? s0.pagine : '' }) as HTMLInputElement;
    let file: FileS | undefined = s0 && s0.file ? { ...s0.file } : undefined, altri: FileS[] = s0 && s0.altri ? s0.altri.map(x => ({ ...x })) : [];
    const nomi = () => file ? [file, ...altri].map(x => x.nome).join(', ') : 'nessuno';
    const nomeFile = h('span.tenue', null, nomi());
    const campi = (x: Partial<SchedaS>) => ({ titolo: x.titolo, tipo: x.tipo, pagine: x.pagine, file: x.file, altri: x.altri?.length ? x.altri : undefined }); let era = campi(s0 || {});
    const f = foglio({ titolo: s0 ? 'Scheda' : 'Nuova scheda', corpo: h('div.modulo', null, titolo,
        h('div.gruppo', null, riga('Tipo', tipo), riga('Pagine', pagine)),
        h('div.gruppo', null, h('div.gruppo-titolo', null, 'File collegati (quiz HTML, PDF, documenti…)'), h('div', { style: { padding: '4px 0' } }, nomeFile),
          h('div.bottoni', { style: { marginBottom: '10px' } },
            h('button.btn.neutro', { type: 'button', onclick: async () => { if (serveGoogle()) return; const sc = await scegliFileDrive({ titolo: 'File della scheda (anche più file)', multi: true }); if (sc.length) { [file, ...altri] = sc.map(d => ({ id: d.id, nome: d.name, mime: d.mimeType, url: d.url })); nomeFile.textContent = nomi(); } } }, 'Dal Drive'),
            h('button.btn.neutro', { type: 'button', onclick: () => { file = undefined; altri = []; nomeFile.textContent = 'nessuno'; } }, 'Togli')))),
      salva: () => {
        if (!titolo.value.trim()) { avviso('Scrivi un titolo'); return false; }
        const { pk, mi } = leggi(), s = s0 && mi?.schede.find(x => x.id === s0.id); if (!pk) return nonCe('corso'); if (!mi) return nonCe('argomento'); if (s0 && !s) return nonCe('scheda', true);
        if (s) {
          const prima = campi(s), ora = campi(s), qui = campi({ titolo: titolo.value.trim(), tipo: tipo.value as 'P' | 'R', pagine: pagine.value.trim(), file, altri }), no = riportaCampi(era, qui, ora);
          if (no.length) {
            const v = scrittoQui(qui, no), metti = (v: Partial<SchedaS>) => {
              if ('titolo' in v) titolo.value = v.titolo!; if ('tipo' in v) tipo.value = v.tipo!; if ('pagine' in v) pagine.value = v.pagine || '';
              if ('file' in v) file = v.file; if ('altri' in v) altri = v.altri || []; nomeFile.textContent = nomi(); };
            era = prima; metti(ora); quiAvevi(v, metti); return cambiatoAltrove([[s.titolo, no]]);
          }
          Object.assign(s, ora);
        }
        else { const k = mi.schede.length + 1; mi.schede.push({ id: mat0.m + '-' + uid().slice(0, 8), k, n: k, titolo: titolo.value.trim(), tipo: tipo.value as 'P' | 'R', problemi: false, pagine: pagine.value.trim(), quizFile: '', file, altri: altri.length ? altri : undefined }); }
        mi.schede.forEach(x => x.n = mi.schede.length);
        salvaPacchetto(pk);
      },
      elimina: s0 ? () => chiedi('Eliminare la scheda?', [{ testo: 'Elimina', valore: 'si', pericolo: true }], s0.titolo).then(ok => { if (!ok) return; const { pk, mi } = leggi(); if (pk && mi) { mi.schede = mi.schede.filter(x => x.id !== s0.id); mi.schede.forEach((x, i) => { x.k = i + 1; x.n = mi.schede.length; }); salvaPacchetto(pk); } f.chiudi(); }) : undefined });
    if (!s0) setTimeout(() => { if (!document.activeElement || document.activeElement === document.body) titolo.focus(); }, 50);
  },
};
