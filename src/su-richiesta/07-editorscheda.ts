// 07-editorscheda.ts — i fogli di un corso proprio: «Scheda» (uscito da app.js il 16/12, R4), «Corso» e «Argomento» (usciti il 25/12: 2,4 KB in meno all'avvio).
// Si caricano al primo tocco (foglioCorso in 07-extra.ts). Test: test/fogli_corso.py
/** K-01 (rilievo di D, 25/12): due argomenti possono avere la stessa chiave. Si riconosce il proprio dal titolo di quando il foglio si è aperto; se altrove è stato
 *  rinominato, è quello col titolo che non c'era. undefined = non c'è più, null = non si sa quale sia. */
function qualeArgomento(l: SottoS[] = [], k: string, titolo: string, altri: string[]): SottoS | undefined | null {
  const c = l.filter(y => y.k === k), nuovi = c.filter(y => !altri.includes(y.titolo)); return c.find(y => y.titolo === titolo) || (nuovi.length > 1 ? null : nuovi[0]);
}
/** K-01: numero = massimo esistente + 1 (con «lunghezza + 1», dopo un'eliminazione nasceva una chiave doppia). */
const numeroNuovo = (m: MateriaS) => { const n = '1.' + (Math.max(0, ...m.sottostep.map(x => parseInt(String(x.n).split('.')[1], 10) || 0)) + 1); return { k: m.m + n, n }; };
const omonimiDi = (m: MateriaS | undefined, s: SottoS) => (m?.sottostep || []).filter(y => y.k === s.k && y.titolo !== s.titolo).map(y => y.titolo);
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
  /** Foglio «Corso»: nome, materie coi colori, descrizione. */
  corso(pk0?: PkStep): void {
    let pk: PkStep = pk0 ? JSON.parse(JSON.stringify(pk0)) : { tipo: 'step', id: 'corso-' + uid().slice(0, 8), step: 1000 + Studio.pkStep().filter(p => p.proprio).length, titolo: '', aggiornato: ymd(new Date()), proprio: true, risorse: { libri: {}, quiz: {} }, materie: [] };
    let era: PkStep = JSON.parse(JSON.stringify(pk));
    const titolo = h('input.titolo-grande', { type: 'text', placeholder: 'Es. Anatomia I, Inglese B2, Patente…', value: pk.titolo }) as HTMLInputElement;
    const descr = h('textarea', { rows: 2, placeholder: 'Descrizione (facoltativa)', value: pk.descrizione || '' }) as HTMLTextAreaElement;
    const zonaMat = h('div'), colori = new Map<string, string>();   // K-08: i record `materia` si scrivono solo con «Salva»
    const codice = (nome: string) => nuovoCodice(nome, pk.materie.map(m => m.m));
    function disegnaMat(): void {
      svuota(zonaMat);
      pk.materie.forEach((m, i) => zonaMat.appendChild(h('div.cat-riga', null,
        h('input', { type: 'color', value: coloreMateria(m.m), onchange: (e: Event) => { colori.set(m.m, (e.target as HTMLInputElement).value); } }),
        h('input', { type: 'text', value: m.nome, onchange: (e: Event) => { m.nome = (e.target as HTMLInputElement).value.trim() || m.nome; } }),
        h('input', { type: 'text', value: m.libro, placeholder: 'libro/fonte', style: { maxWidth: '110px' }, onchange: (e: Event) => { m.libro = (e.target as HTMLInputElement).value.trim(); } }),
        h('button.btn-ico', { 'aria-label': 'Togli materia', onclick: () => { if (m.sottostep.length) { avviso('Prima togli gli argomenti di questa materia.'); return; } pk.materie.splice(i, 1); disegnaMat(); } }, icona('x', 18)))));
    }
    disegnaMat();
    /** Il corso di adesso con le modifiche di qui; `false` = non si salva, e il foglio mostra com'è ora. */
    function riporta(): boolean {
      const p = corsoOra(pk.id), prima = corsoOra(pk.id); if (!p || !prima) return nonCe('corso');
      const T = (x: PkStep) => ({ titolo: x.titolo, descrizione: x.descrizione }), ora = T(p), di = (x: PkStep, m: MateriaS) => x.materie.find(y => y.m === m.m);
      const no: [string, PropertyKey[]][] = [], mio: Record<string, unknown> = T(pk), via: string[] = [], c0 = riportaCampi(T(era), T(pk), ora) as string[]; let piena = false;
      Object.assign(p, ora); if (c0.length) no.push([p.titolo, c0]);
      for (const m of pk.materie) {
        const e = di(era, m), o = di(p, m), M = (x: MateriaS) => ({ nome: x.nome, libro: x.libro });
        if (!e) {   // nuova qui: se il codice è già preso da una materia arrivata intanto, ne prende un altro
          if (o && norm(o.nome) === norm(m.nome)) continue;
          if (o) { const c = nuovoCodice(m.nome, p.materie.concat(pk.materie).map(x => x.m)); if (colori.has(m.m)) colori.set(c, colori.get(m.m)!); colori.delete(m.m); m.m = c; }
          p.materie.push(m);
        } else if (o) {
          const x = M(o), c = riportaCampi(M(e), M(m), x); if (c.length) no.push([o.nome, c]); Object.assign(o, x);
          mio['nome:' + m.m] = m.nome; mio['libro:' + m.m] = m.libro; via.push(...c.map(k => k + ':' + m.m)); }
        else if (JSON.stringify(M(e)) !== JSON.stringify(M(m))) no.push([m.nome, []]);   // rinominata qui, tolta altrove
      }
      p.materie = p.materie.filter(o => { if (di(pk, o) || !di(era, o)) return true; piena ||= !!o.sottostep.length; return !!o.sottostep.length; });
      pk = p; if (!no.length && !piena) return true;
      const v = scrittoQui(mio, [...c0, ...via]), metti = (v: Record<string, unknown>) => {
        for (const k in v) { const [c, m] = k.split(':') as ['nome', string], x = String(v[k] || ''), y = pk.materie.find(y => y.m === m); if (y) y[c] = x; else if (k === 'titolo') titolo.value = x; else if (k === 'descrizione') descr.value = x; }
        disegnaMat(); };
      era = prima; metti({ titolo: pk.titolo, descrizione: pk.descrizione }); quiAvevi(v, metti);
      if (piena) { avviso('Prima togli gli argomenti di questa materia.'); return false; } return cambiatoAltrove(no);
    }
    const nuovaMat = h('input', { type: 'text', placeholder: '+ Materia (es. Anatomia) e Invio', onkeydown: (e: KeyboardEvent) => {
      if (e.key !== 'Enter' || !nuovaMat.value.trim()) return;
      const nome = nuovaMat.value.trim(), c = codice(nome);
      pk.materie.push({ m: c, nome, libro: '', sottostep: [] }); colori.set(c, PALETTE_MATERIE[(tutteLeSchede().length + pk.materie.length) % PALETTE_MATERIE.length]);
      nuovaMat.value = ''; disegnaMat();
    } }) as HTMLInputElement;
    const f = foglio({ titolo: pk0 ? 'Corso' : 'Nuovo corso di studio', corpo: h('div.modulo', null, titolo,
        h('div.gruppo', null, h('div.gruppo-titolo', null, 'Materie del corso'), zonaMat, nuovaMat, h('div.tenue.piccolo', { style: { padding: '6px 0 10px' } }, 'Ogni materia ha il suo colore. Poi aggiungi argomenti e schede.')),
        h('div.gruppo', null, h('div.gruppo-titolo', null, 'Descrizione'), descr)),
      salva: () => {
        if (!titolo.value.trim()) { avviso('Dai un nome al corso'); return false; }
        if (nuovaMat.value.trim()) { const nome = nuovaMat.value.trim(); pk.materie.push({ m: codice(nome), nome, libro: '', sottostep: [] }); nuovaMat.value = ''; }
        if (!pk.materie.length) { avviso('Aggiungi almeno una materia'); return false; }
        pk.titolo = titolo.value.trim(); pk.descrizione = descr.value.trim() || undefined; if (pk0 && !riporta()) return false;
        for (const m of pk.materie) { const r = Stato.prendi<MateriaRec>('mat-' + m.m);   // K-08: nuove, rinominate o ricolorate
          if (!r || r.deleted || r.nome !== m.nome || colori.has(m.m)) Stato.salva({ ...r, id: 'mat-' + m.m, type: 'materia', updatedAt: 0, codice: m.m, nome: m.nome, colore: colori.get(m.m) || r && r.colore || coloreMateria(m.m), deleted: undefined } as MateriaRec); }
        salvaPacchetto(pk); UI.studioStep = pk.id; if (studioNuovo()) vaiStudio('schede'); else { UI.studioVista = 'schede'; UI.studioScorri = 'schede'; }
      },
      elimina: pk0 ? () => eliminaCorso(pk0, () => f.chiudi()) : undefined });
    if (!pk0) setTimeout(() => { if (!document.activeElement || document.activeElement === document.body) titolo.focus(); }, 50);
  },
  /** Foglio «Argomento»: titolo e giorno nel piano. */
  argomento(pk0: PkStep, mat0?: MateriaS, sub0?: SottoS): void {
    const matSel = selettore(pk0.materie.map(m => [m.m, m.nome] as [string, string]), mat0 ? mat0.m : pk0.materie[0].m);
    if (sub0) matSel.disabled = true;
    const titolo = h('input.titolo-grande', { type: 'text', placeholder: 'Argomento (es. Apparato cardiovascolare)', value: sub0 ? sub0.titolo : '' }) as HTMLInputElement;
    const inn = sub0 ? ImportaDrive.nelCorso(pk0, sub0.k) : [], suo = sub0?.innesto ? inn[0] : undefined;   // 22/12: `suo` = argomento nato da un import, vive nell'innesto
    const altri = sub0 ? omonimiDi(mat0, sub0) : [], quale = (m?: MateriaS) => qualeArgomento(m?.sottostep, sub0!.k, sub0!.titolo, altri);
    const data = h('input', { type: 'date', value: suo ? suo.data : sub0 && sub0.data || '' }) as HTMLInputElement, scritto = () => ({ titolo: titolo.value.trim(), data: data.value || undefined }); let era = scritto();
    const f = foglio({ titolo: sub0 ? 'Argomento' : 'Nuovo argomento', corpo: h('div.modulo', null, titolo,
        h('div.gruppo', null, riga('Materia', matSel), riga('Giorno nel piano', data), h('div.tenue.piccolo', { style: { paddingBottom: '10px' } }, 'Con una data, l\'argomento compare nel calendario e conta per "in pari / in ritardo".'))),
      salva: () => {
        const metti = (v: { titolo?: string; data?: string }) => { if ('titolo' in v) titolo.value = v.titolo || ''; if ('data' in v) data.value = v.data || ''; };
        if (!titolo.value.trim()) { avviso('Scrivi l\'argomento'); return false; }
        if (suo) { if (!data.value) { avviso('Scegli il giorno: un argomento importato sta sempre nel piano.'); return false; } }
        const pk = corsoOra(pk0.id), mat = pk?.materie.find(m => m.m === matSel.value), x = suo ? Stato.prendi<InnestoRec>(suo.id) : sub0 && quale(mat);
        if (!pk) return nonCe('corso'); if (x === null) return cambiatoAltrove([sub0!.titolo]); if (sub0 && !x) return nonCe('argomento'); if (!mat) return nonCe('materia', true);
        if (x) {
          const ora = { titolo: x.titolo, data: x.data || undefined }, prima = { ...ora }, no = riportaCampi(era, scritto(), ora);
          if (no.length) { const v = scrittoQui(scritto(), no); era = prima; metti(ora); quiAvevi(v, metti); return cambiatoAltrove([[prima.titolo, no]]); }
          if (suo) { ImportaDrive.ritocca(x as InnestoRec, ora.titolo, ora.data!); return; }
          Object.assign(x, ora, { posizione: ora.data ? dataLunga(daYmd(ora.data)) : '' });
        }
        else {
          const { k, n } = numeroNuovo(mat);
          mat.sottostep.push({ k, n, titolo: titolo.value.trim(), posizione: data.value ? dataLunga(daYmd(data.value)) : '', data: data.value || undefined, microstep: [{ n: n + '.1', schede: [] }] });
          UI.studioSub = k;
        }
        salvaPacchetto(pk);
      },
      elimina: sub0 ? () => chiedi('Eliminare l\'argomento?', [{ testo: 'Elimina', valore: 'si', pericolo: true }], Studio.sigla(sub0.k) + ' · ' + sub0.titolo + '. ' + ImportaDrive.perdita(inn)).then(s => {
        // K-01: si toglie solo l'argomento scelto, anche se la chiave è doppia
        const ora = () => { const pk = corsoOra(pk0.id), m = pk?.materie.find(m => m.m === mat0!.m); return { pk, m, x: suo ? undefined : quale(m) }; };
        if (!s) return; if (ora().x === null) { cambiatoAltrove([sub0.titolo]); return; } UI.studioSub = null;
        ImportaDrive.eliminaImportati(inn, 'Argomento eliminato.', suo ? '' : pk0.id, suo ? undefined : () => {
          const { pk, m, x } = ora(), l = m?.sottostep || [], i = x ? l.indexOf(x) : 0, gemelli = x ? omonimiDi(m, x) : []; if (pk && x) { l.splice(i, 1); salvaPacchetto(pk); }
          return () => {   // «Annulla»: torna questo argomento, nel corso com'è adesso
            const p = corsoOra(pk0.id), m = p?.materie.find(y => y.m === mat0!.m); if (!p) return nonCe('corso'); if (!m) return nonCe('materia', true);
            if (x && !m.sottostep.some(y => y.k === x.k && y.titolo === x.titolo)) {
              // la chiave la tiene chi torna (la seguono memoria, appunti, mazzi e giorni del piano); chi intanto è nato altrove con la stessa ne prende una nuova
              const nuovo = m.sottostep.find(y => y.k === x.k && !gemelli.includes(y.titolo)); if (nuovo) { Object.assign(nuovo, numeroNuovo(m)); nuovo.microstep.forEach((y, j) => { y.n = nuovo.n + '.' + (j + 1); }); }
              m.sottostep.splice(i, 0, x); salvaPacchetto(p); } }; });
        f.chiudi();
      }) : undefined });
    if (!sub0) setTimeout(() => { if (!document.activeElement || document.activeElement === document.body) titolo.focus(); }, 50);
  },
};
