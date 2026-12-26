// ============================================================
// 05-editor.ts — Fogli di creazione/modifica: evento, promemoria, nota.
// ============================================================

/** «7 giorni prima», «1 ora prima»; un conto non tondo resta in minuti. */
function testoPromemoria(min: number): string {
  if (min === 0) return "All'ora dell'evento";
  return (min >= 1440 && min % 1440 === 0 ? plurale(min / 1440, 'giorno', 'giorni') : min >= 60 && min % 60 === 0 ? plurale(min / 60, 'ora', 'ore') : plurale(min, 'minuto', 'minuti')) + ' prima';
}
const PROMEMORIA_OPZ = [0, 5, 10, 30, 60, 120, 1440, 2880].map((m): [number, string] => [m, testoPromemoria(m)]);

/** Apre l'editor evento. `occ` = occorrenza toccata (per le serie); `preset` = nuovo evento. */
function apriEvento(esistente?: Evento, occ?: Occ, preset?: { inizio: Date; fine?: Date; tuttoIlGiorno?: boolean; titolo?: string }): void {
  const nuovo = !esistente;
  const base = preset ? preset.inizio : new Date();
  let iniz0: Date, fine0: Date;
  if (occ) { iniz0 = preset?.inizio || occ.inizio; fine0 = preset?.fine || occ.fine; }
  else if (esistente) { iniz0 = daDt(esistente.inizio); fine0 = daDt(esistente.fine); }
  else {
    iniz0 = new Date(base);
    if (!preset || (iniz0.getHours() === 0 && iniz0.getMinutes() === 0 && !preset.tuttoIlGiorno)) {
      // nessuna ora indicata: prossima ora piena
      const ora = new Date(); iniz0.setHours(Math.min(23, ora.getHours() + 1), 0, 0, 0);
    }
    fine0 = piuMinuti(iniz0, 60);
  }
  const era = esistente && baseDi(esistente), ev: Evento = esistente ? JSON.parse(JSON.stringify(esistente)) : {
    id: uid(), type: 'evento', updatedAt: 0, titolo: preset && preset.titolo || '', inizio: '', fine: '',
    tuttoIlGiorno: !!(preset && preset.tuttoIlGiorno), categoriaId: categorie()[0] ? categorie()[0].id : undefined,
    promemoria: [], checklist: [],
  };

  const titolo = h('input.titolo-grande', { type: 'text', placeholder: 'Titolo', value: ev.titolo, autocomplete: 'off' }) as HTMLInputElement;
  const tutto = h('input', { type: 'checkbox', checked: ev.tuttoIlGiorno, onchange: () => vistaDate() }) as HTMLInputElement;
  const dInizio = h('input', { type: 'date', value: ymd(iniz0) }) as HTMLInputElement;
  const oInizio = h('input', { type: 'time', value: hm(iniz0) }) as HTMLInputElement;
  const dFine = h('input', { type: 'date', value: ymd(fine0) }) as HTMLInputElement;
  const oFine = h('input', { type: 'time', value: hm(fine0) }) as HTMLInputElement;
  // Spostando l'inizio, la fine mantiene la durata.
  let durata = fine0.getTime() - iniz0.getTime();
  const leggi = () => ({ i: daDt(dInizio.value + 'T' + (tutto.checked ? '00:00' : oInizio.value || '00:00')), f: daDt(dFine.value + 'T' + (tutto.checked ? '23:59' : oFine.value || '00:00')) });
  const inizioCambiato = () => {
    if (!dInizio.value) return;
    const i = daDt(dInizio.value + 'T' + (oInizio.value || '00:00'));
    const f = new Date(i.getTime() + durata);
    dFine.value = ymd(f); oFine.value = hm(f);
  };
  const fineCambiata = () => { const v = leggi(); if (v.f > v.i) durata = daDt(dFine.value + 'T' + (oFine.value || '00:00')).getTime() - daDt(dInizio.value + 'T' + (oInizio.value || '00:00')).getTime(); };
  dInizio.onchange = inizioCambiato; oInizio.onchange = inizioCambiato;
  dFine.onchange = fineCambiata; oFine.onchange = fineCambiata;
  const zonaDate = h('div');
  function vistaDate(): void {
    svuota(zonaDate);
    zonaDate.appendChild(riga('Inizio', dInizio, tutto.checked ? null : oInizio));
    zonaDate.appendChild(riga('Fine', dFine, tutto.checked ? null : oFine));
  }
  vistaDate();

  const rip = campoRicorrenza(ev.rrule, () => daYmd(dInizio.value || ymd(new Date())));
  const luogo = h('input', { type: 'text', placeholder: 'Aggiungi luogo', value: ev.luogo || '' }) as HTMLInputElement;
  const cat = selettoreCategoria(ev.categoriaId);
  const note = h('textarea', { rows: 4, placeholder: 'Note (markdown: **grassetto**, - elenco, # titolo)', value: ev.note || '' }) as HTMLTextAreaElement;

  // Promemoria multipli
  const prom = new Set(minutiAvvisi(ev)), sommAltri = h('summary');
  const zonaProm = h('div.chips');
  const selProm = selettore([['', '+ Aggiungi avviso'] as [string, string]].concat(PROMEMORIA_OPZ.map(p => [String(p[0]), p[1]] as [string, string])), '', () => {
    if (selProm.value !== '') { prom.add(parseInt(selProm.value, 10)); selProm.value = ''; disegnaProm(); }
  });
  selProm.setAttribute('aria-label', 'Aggiungi avviso');   // U-106: un select non prende il nome dall'opzione mostrata
  function disegnaProm(): void {
    svuota(zonaProm);
    sommAltri.textContent = 'Altri dettagli: ripetizione, luogo, avvisi, note' + (prom.size ? ' · ' + prom.size + (prom.size === 1 ? ' avviso' : ' avvisi') : '');
    Array.from(prom).sort((a, b) => a - b).forEach(m => zonaProm.appendChild(
      h('button.chip.attivo', { type: 'button', title: 'Tocca per togliere', onclick: () => { prom.delete(m); disegnaProm(); } }, testoPromemoria(m), ' ✕')));
  }
  disegnaProm();

  // Checklist interna
  const voci: VoceChecklist[] = (ev.checklist || []).map(v => ({ ...v }));
  const zonaCheck = h('div.checklist');
  const nuovaVoce = h('input', { type: 'text', placeholder: 'Aggiungi voce…', onkeydown: (e: KeyboardEvent) => {
    if (e.key === 'Enter' && nuovaVoce.value.trim()) { voci.push({ id: uid(), testo: nuovaVoce.value.trim(), fatto: false }); nuovaVoce.value = ''; disegnaCheck(); e.preventDefault(); }
  } }) as HTMLInputElement;
  function disegnaCheck(): void {
    svuota(zonaCheck);
    voci.forEach((v, i) => zonaCheck.appendChild(h('div.voce', null,
      h('input', { type: 'checkbox', checked: v.fatto, onchange: (e: Event) => { v.fatto = (e.target as HTMLInputElement).checked; } }),
      h('input', { type: 'text', value: v.testo, oninput: (e: Event) => { v.testo = (e.target as HTMLInputElement).value; } }),
      h('button.btn-ico', { type: 'button', 'aria-label': 'Togli voce', onclick: () => { voci.splice(i, 1); disegnaCheck(); } }, icona('x', 18)),
    )));
  }
  disegnaCheck();

  // Allegati Drive: carico un file nella cartella dell'app oppure collego un file esistente col Picker.
  const allegati: Allegato[] = (ev.allegati || []).map(a => ({ ...a }));
  const zonaAll = h('div.allegati');
  function disegnaAll(): void {
    svuota(zonaAll);
    if (!allegati.length) zonaAll.appendChild(h('div.tenue.piccolo', null, Drive.collegato || IN_ARTEFATTO ? 'Nessun allegato.' : 'Collega Google Drive da Altro › Dati e backup › Google Drive per usare gli allegati.'));
    allegati.forEach((a, i) => zonaAll.appendChild(h('div.voce', null,
      h('button.allegato', { type: 'button', onclick: () => apriAllegato(a) }, '📎 ', a.nome),
      h('button.btn-ico', { type: 'button', 'aria-label': 'Togli allegato', onclick: () => { allegati.splice(i, 1); disegnaAll(); } }, icona('x', 18)))));
  }
  disegnaAll();
  const fileInput = h('input', { type: 'file', multiple: true, style: { display: 'none' }, onchange: async () => {
    const files = Array.from(fileInput.files || []); fileInput.value = '';
    const su = (f: File): Promise<void> => Drive.caricaAllegato(f).then(a => { allegati.push(a); disegnaAll(); }, e => Drive.avvisa(e, () => su(f), '«' + f.name + '» non caricato. '));
    for (const f of files) { avviso('Carico ' + f.name + '…', 2500); await su(f); }
  } }) as HTMLInputElement;
  const btnCarica = h('button.btn.neutro', { type: 'button', onclick: () => fileInput.click() }, 'Carica file');
  const btnCollega = h('button.btn.neutro', { type: 'button', onclick: async () => {
    if (!Drive.pronto) { Drive.login(); avviso('Accedi a Google, poi tocca di nuovo.'); return; }
    try {
      for (const d of await scegliFileDrive({ multi: true, titolo: 'Collega file dal Drive' })) allegati.push({ id: uid(), nome: d.name, driveId: d.id, mime: d.mimeType, url: d.url });
      disegnaAll();
    } catch (e: any) { avviso(String(e.message || e), 6000); }
  } }, 'Collega da Drive');

  // U-149 (⭐ menu): a 360 px erano 14 impostazioni in colonna. In vista restano titolo, date e categoria (al massimo 7);
  // il resto sta in «Altri dettagli», aperto se l'evento ne usa già qualcuno. Gli avvisi contati nel titolo si vedono anche da chiuso.
  const altri = h('details.ev-altri.piega', { open: !!(ev.rrule || ev.luogo || voci.length || ev.note || allegati.length) }, sommAltri,
    h('div.gruppo', null, rip.el, riga('Luogo', luogo)),
    h('div.gruppo', null, h('div.gruppo-titolo', null, 'Avvisi'), zonaProm, selProm),   // U-161: «Promemoria» è la scheda dei task; per l'evento sono avvisi
    h('div.gruppo', null, h('div.gruppo-titolo', null, 'Checklist'), zonaCheck, nuovaVoce),
    h('div.gruppo', null, h('div.gruppo-titolo', null, 'Note'), note),
    h('div.gruppo', null, h('div.gruppo-titolo', null, 'Allegati Drive'), zonaAll, h('div.bottoni', null, IN_ARTEFATTO ? null : btnCarica, btnCollega), fileInput),
  );
  const corpo = h('div.modulo', null,
    titolo,
    h('div.gruppo', null, riga('Tutto il giorno', tutto), zonaDate),
    h('div.gruppo', null, riga('Categoria', cat)),
    altri,
  );
  if (!navigator.webdriver || (window as unknown as { __aiutiAuto?: boolean }).__aiutiAuto) setTimeout(() => conAiuti(() => Aiuti.uno('evaltri'), true), 700);

  function raccogli(): Evento | null {
    const v = leggi();
    if (!dInizio.value || !dFine.value) { avviso('Indica le date'); return null; }
    if (v.f < v.i) { avviso('La fine è prima dell\'inizio'); return null; }
    if (nuovaVoce.value.trim()) voci.push({ id: uid(), testo: nuovaVoce.value.trim(), fatto: false });
    ev.titolo = titolo.value.trim() || '(senza titolo)';
    ev.tuttoIlGiorno = tutto.checked;
    ev.inizio = dtStr(v.i); ev.fine = dtStr(v.f);
    ev.luogo = luogo.value.trim() || undefined;
    ev.categoriaId = cat.value || undefined;
    ev.note = note.value;
    ev.promemoria = Array.from(prom).sort((a, b) => a - b);
    ev.checklist = voci.filter(x => x.testo.trim());
    ev.rrule = rip.valore();
    ev.allegati = allegati;
    return ev;
  }

  const serie = !!(esistente && esistente.rrule && occ), gia = Stato.tutti('evento').map(e => e.id);
  const f = foglio({
    titolo: nuovo ? 'Nuovo evento' : 'Evento',
    corpo,
    salva: () => {
      const r = raccogli();
      if (!r) return false;
      if (!era) { Stato.salva(r); return; }
      // 25/12 (D): di una serie si confronta la ripetizione toccata, com'era e com'è ora. Prima lo spostamento scritto qui si sommava alla serie spostata altrove: 11:00 qui e 14:00 di là → 16:00
      let S = era, O = occ!; const min = (x: string, y: string) => (Date.parse(y + 'Z') - Date.parse(x + 'Z')) / 6e4, sua = (): Evento => ({ ...S, inizio: dtStr(O.inizio), fine: dtStr(O.fine) });   // minuti d'orologio: l'ora legale non conta
      const adesso = (c: Evento): Evento => {
        const g = min(era.inizio.slice(0, 10) + 'T00:00', c.inizio.slice(0, 10) + 'T00:00') / 1440; S = copiaDi(c);
        O = { ev: S, chiave: ymd(piuGiorni(daYmd(occ!.chiave), g)), inizio: piuMinutiOrologio(occ!.inizio, min(era.inizio, c.inizio)), fine: piuMinutiOrologio(occ!.fine, min(era.fine, c.fine)) }; return sua(); };
      const riapri = (x: Evento) => { const y = { ...x, inizio: S.inizio, fine: S.fine }; BASE.set(y, S); apriEvento(y, O, { inizio: daDt(x.inizio), fine: daDt(x.fine) }); };
      const qui = serie ? sua() : era, salvaEv = (scrivi?: (r: Evento) => unknown) => salvaCampi(qui, serie ? { ...r, exdate: era.exdate } : r, 'evento', x => x.titolo, serie ? riapri : x => apriEvento(x), scrivi, serie ? adesso : undefined);
      if (!serie || rimetto) return salvaEv();
      // Evento ricorrente: solo questa occorrenza o tutta la serie?
      chiedi('Evento ricorrente', [{ testo: 'Solo questo evento', valore: 'uno' }, { testo: 'Tutta la serie', valore: 'tutti' }]).then(scelta => {
        if (!scelta) return;
        const c = Stato.prendi<Evento>(era.id);
        if (c && scelta === 'uno' && adesso(c) && c.exdate?.includes(O.chiave)) {   // tolta dalla serie altrove: eliminata, o staccata (allora si salva su quella, se è l'unica)
          const d = Stato.tutti<Evento>('evento').filter(e => e.serieId === era.id && !gia.includes(e.id));
          return void (d.length !== 1 || c.exdate.length - (era.exdate || []).length !== 1 ? nonCe('evento') : salvaCampi(qui, { ...r, id: d[0].id, rrule: era.rrule, exdate: era.exdate }, 'evento', x => x.titolo, x => apriEvento(x)) !== false && f.chiudi());
        }
        const si = salvaEv(ora => {
          if (scelta === 'uno') Serie.stacca(Stato.prendi<Evento>(era.id)!, O.chiave, ora);   // U-014: modulo Serie
          // tutta la serie: i campi del modulo, poi lo spostamento dell'occorrenza toccata (anche i giorni della settimana)
          else Serie.sposta({ ...ora, inizio: S.inizio, fine: S.fine }, min(dtStr(O.inizio), ora.inizio), min(dtStr(O.fine), ora.fine));
        });
        if (si !== false) f.chiudi();
      });
      return false;
    },
    elimina: nuovo ? undefined : () => eliminaEvento(esistente!, occ, f.chiudi),
  });
  if (nuovo) setTimeout(() => { if (!document.activeElement || document.activeElement === document.body) titolo.focus(); }, 50);
}

/** v0.80.2: elimina un evento o, se è una serie, solo l'occorrenza toccata (editor e tocco prolungato sulla voce). */
function eliminaEvento(ev: Evento, occ?: Occ, poi?: () => void): void {
  const serie = !!(ev.rrule && occ);
  chiedi('Eliminare?', serie ? [{ testo: 'Solo questo evento', valore: 'uno', pericolo: true }, { testo: 'Tutta la serie', valore: 'tutti', pericolo: true }]
    : [{ testo: 'Elimina evento', valore: 'tutti', pericolo: true }], ev.titolo).then(s => {
    if (!s) return;
    const orig = Stato.prendi<Evento>(ev.id);
    if (s === 'uno' && orig) {
      const k = occ!.chiave; Serie.escludi(orig, k);
      avviso('Evento eliminato.', 10000, undefined, [{ testo: 'Annulla', fn: () => { const o = Stato.prendi<Evento>(ev.id); if (o) { o.exdate = (o.exdate || []).filter(x => x !== k); Stato.salva(o); } } }]);
    }
    else eliminaConAnnulla([ev.id, ...Stato.tutti<Evento>('evento').filter(e => e.serieId === ev.id).map(e => e.id)], ev.rrule ? 'Serie eliminata.' : 'Evento eliminato.');   // [A-7] con gli eventi staccati dalla serie
    if (poi) poi();
  });
}
/** v0.80.2: copia dell'occorrenza come evento singolo, aperta per modificarla. */
function duplicaEvento(o: Occ): void {
  const c: Evento = JSON.parse(JSON.stringify(o.ev)); c.id = uid(); c.updatedAt = 0; delete c.rrule; delete c.exdate;
  c.inizio = dtStr(o.inizio); c.fine = dtStr(o.fine); Stato.salva(c); apriEvento(c);
}
function eliminaEsame(e: Esame, poi?: () => void): void {
  chiedi('Eliminare l\'esame?', [{ testo: 'Elimina', valore: 'si', pericolo: true }], e.nome).then(s => { if (s) { eliminaConAnnulla([e.id], 'Esame eliminato.'); if (poi) poi(); } });
}
function eliminaTask(t: Task, poi?: () => void): void {
  chiedi('Eliminare il promemoria?', [{ testo: 'Elimina', valore: 'si', pericolo: true }], t.titolo).then(s => { if (s) { eliminaConAnnulla([t.id], 'Promemoria eliminato.'); if (poi) poi(); } });
}

/** Editor promemoria/task. */
function apriTask(esistente?: Task, preset?: { scadenza?: string; titolo?: string }): void {
  const nuovo = !esistente;
  const era = esistente && baseDi(esistente), t: Task = esistente ? JSON.parse(JSON.stringify(esistente)) : {
    id: uid(), type: 'task', updatedAt: 0, titolo: preset && preset.titolo || '', priorita: 0, fatto: false,
    scadenza: preset ? preset.scadenza : undefined,
  };
  const titolo = h('input.titolo-grande', { type: 'text', placeholder: 'Cosa devi fare?', value: t.titolo, autocomplete: 'off' }) as HTMLInputElement;
  const data = h('input', { type: 'date', value: t.scadenza ? t.scadenza.slice(0, 10) : '' }) as HTMLInputElement;
  const ora = h('input', { type: 'time', value: t.scadenza && t.scadenza.length > 10 ? t.scadenza.slice(11) : '' }) as HTMLInputElement;
  const prio = selettore([['0', 'Nessuna'], ['1', 'Bassa'], ['2', 'Media'], ['3', 'Alta']], String(t.priorita));
  const cat = selettoreCategoria(t.categoriaId);
  const rip = campoRicorrenza(t.rrule, () => data.value ? daYmd(data.value) : new Date());
  const note = h('textarea', { rows: 3, placeholder: 'Note', value: t.note || '' }) as HTMLTextAreaElement;
  const svuotaData = h('button.btn-testo', { type: 'button', onclick: () => { data.value = ''; ora.value = ''; } }, 'Togli');

  const f = foglio({
    titolo: nuovo ? 'Nuovo promemoria' : 'Promemoria',
    corpo: h('div.modulo', null,
      titolo,
      h('div.gruppo', null, riga('Scadenza', data, ora, svuotaData), rip.el, h('div.tenue.piccolo', null, 'Senza data resta in Inbox.')),
      h('div.gruppo', null, riga('Priorità', prio), riga('Categoria', cat)),
      h('div.gruppo', null, h('div.gruppo-titolo', null, 'Note'), note),
    ),
    salva: () => {
      t.titolo = titolo.value.trim();
      if (!t.titolo) { avviso('Scrivi un titolo'); return false; }
      t.scadenza = data.value ? (ora.value ? data.value + 'T' + ora.value : data.value) : undefined;
      t.priorita = parseInt(prio.value, 10) || 0;
      t.categoriaId = cat.value || undefined;
      t.rrule = t.scadenza ? rip.valore() : undefined;
      t.note = note.value;
      if (era) return salvaCampi(era, t, 'promemoria', x => x.titolo, apriTask);
      Stato.salva(t);
    },
    elimina: nuovo ? undefined : () => eliminaTask(t, f.chiudi),
  });
  if (nuovo) setTimeout(() => { if (!document.activeElement || document.activeElement === document.body) titolo.focus(); }, 50);
}

/** Menu del pulsante "+": cosa vuoi creare? */
function apriNuovo(giorno?: Date): void {
  // 06/12: stesse voci del tocco lungo sul «+» (MenuLungo.nuovo), una sola lista
  const v = MenuLungo.nuovo(giorno);
  chiedi('Nuovo', v.map((x, i) => ({ testo: x.t, valore: '' + i })), dataLunga(giorno || oggi())).then(s => { if (s) v[+s].f(); });
}
