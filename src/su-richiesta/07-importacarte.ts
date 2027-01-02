// 07-importacarte.ts — importare flashcard (file, Drive, mazzo di un compagno) e menu «⋯» di un mazzo. Nel chunk studio-verifica.js.
// 24/12/2026: uscito da 07-carte.ts (app.js) e 07-ripassocarte.ts senza cambi di comportamento, per fare posto in app.js. Si entra da importaCarte() e opzioniMazzo().
const ImportaCarte = (() => {
  function csvRiga(riga: string, sep: string): string[] {
    if (sep === '\t' || !riga.includes('"')) return riga.split(sep);
    const out: string[] = []; let cur = '', q = false;
    for (let i = 0; i < riga.length; i++) {
      const ch = riga[i];
      if (q) { if (ch === '"' && riga[i + 1] === '"') { cur += '"'; i++; } else if (ch === '"') q = false; else cur += ch; }
      else if (ch === '"') q = true; else if (ch === sep) { out.push(cur); cur = ''; } else cur += ch;
    }
    out.push(cur); return out;
  }
  function daTesto(txt: string): { f: string; r: string; tag?: string }[] {
    const righe = txt.replace(/^﻿/, '').split(/\r?\n/);
    let sep = '', colTag = -1;
    for (const r of righe) {
      const m = /^#separator:(.+)$/i.exec(r.trim());
      if (m) { const v = m[1].trim().toLowerCase(); sep = v === 'tab' ? '\t' : v === 'comma' ? ',' : v === 'semicolon' ? ';' : v === 'pipe' ? '|' : v.length === 1 ? v : sep; }
      const t = /^#tags column:(\d+)/i.exec(r.trim()); if (t) colTag = +t[1] - 1;
    }
    // 24/12: le colonne di servizio di Anki (identificativo, tipo, mazzo) non sono la domanda e la risposta
    const serv = new Set(righe.flatMap(r => { const m = /^#(?:guid|notetype|deck|tags) column:\s*(\d+)/i.exec(r); return m ? [+m[1] - 1] : []; }));
    const dati = righe.filter(r => r.trim() && !r.startsWith('#'));
    if (!sep) sep = dati.some(r => r.includes('\t')) ? '\t' : dati.filter(r => r.includes(';')).length >= dati.length / 2 ? ';' : ',';
    const out: { f: string; r: string; tag?: string }[] = [];
    for (const r of dati) {
      const tutte = csvRiga(r, sep).map(x => x.trim()), c = tutte.filter((_, i) => !serv.has(i));
      if (c.length < 2 && !Carte.isCloze(Carte.pulisciCloze(c[0] || ''))) continue;
      out.push({ f: Carte.pulisciCloze(c[0]), r: c[1] || '', tag: colTag >= 0 ? tutte[colTag] : c[2] });
    }
    return out;
  }
  function daMarkdown(txt: string): { f: string; r: string }[] {
    const t = txt.replace(/\r/g, '').trim();
    if (/^.+?(?<!:)::(?!:).+$/m.test(t) && !/^\s*---\s*$/m.test(t)) // stile RemNote: "domanda :: risposta" (U-089: anche «a::b»)
      return t.split('\n').map(rigaCarta).filter((c): c is { f: string; r: string } => !!c);
    const blocchi = /^\s*(===+|\*\*\*+)\s*$/m.test(t) ? t.split(/^\s*(?:===+|\*\*\*+)\s*$/m) : [t];
    return blocchi.map(b => b.trim()).filter(Boolean).map(b => {
      const lati = b.split(/^\s*---+\s*$/m).map(x => x.trim());
      return { f: Carte.pulisciCloze(lati[0] || ''), r: lati.slice(1).join('\n\n') };
    }).filter(x => x.f);
  }
  function daJson(txt: string): { nome?: string; micro?: string; carte: { f: string; r: string; tag?: string }[] } {
    const d = JSON.parse(txt) || {}, arr = [d, d.carte, d.cards].find(Array.isArray) || [];
    const uno = (x: object, nomi: string[]) => { const m = new Map(Object.entries(x || {}).map(([k, v]) => [k.trim().toLowerCase(), v])); return String(nomi.map(n => m.get(n)).find(v => v != null) ?? ''); };   // i nomi che uno scrive da solo, maiuscole comprese
    return { nome: d.mazzo || d.nome, micro: d.micro, carte: arr.map((x: any) => ({ f: Carte.pulisciCloze(uno(x, ['f', 'fronte', 'front', 'term', 'domanda', 'question'])), r: uno(x, ['r', 'retro', 'back', 'definition', 'risposta', 'answer']), tag: x?.tag })).filter((x: any) => x.f) };
  }
  /** Legge un file qualsiasi (dal nome capisce il formato). */
  function leggi(nome: string, txt: string): { nome?: string; micro?: string; carte: { f: string; r: string; tag?: string }[] } {
    if (/\.json$/i.test(nome)) return daJson(txt);
    if (/\.(md|markdown)$/i.test(nome)) return { carte: daMarkdown(txt) };
    return { carte: daTesto(txt) };
  }

  /** Importa un file Drive come mazzo (o aggiorna il mazzo che già lo rappresenta). */
  async function importaFileDrive(id: string, nome: string, padre?: string, immagini?: Map<string, string>, percorso = ''): Promise<number> {
    const txt = await Drive.scaricaTesto(id);
    if (padre && !Stato.prendi(padre)) return 0;   // 26/12: cartella eliminata altrove mentre scaricava: il file non lascia un mazzo senza padre
    const d = leggi(nome, txt);
    let m = Stato.tutti<Mazzo>('mazzo', true).find(x => x.fonte && x.fonte.id === id);
    const nomeM = d.nome || nome.replace(/\.(txt|csv|tsv|md|markdown|json)$/i, '');
    const est = (/\.(\w+)$/.exec(nome) || [])[1]; if (m && est && m.fonte!.est !== est) { m.fonte!.est = est; Stato.salva(m, true); }
    if (!m) m = Carte.nuovoMazzo(nomeM, padre, { fonte: { id, tipo: 'file', est }, ...(d.micro ? Carte.collega(d.micro + ' ' + nomeM, percorso) : Carte.collega(nomeM, percorso)) });
    return Carte.riempi(m.id, d.carte, immagini, true);
  }
  /** Importa una cartella Drive: la cartella è un mazzo, le sottocartelle sotto-mazzi, ogni file un mazzo. */
  async function importaCartellaDrive(id: string, nome: string, padre?: string, percorso = ''): Promise<{ mazzi: number; carte: number }> {
    let m = Stato.tutti<Mazzo>('mazzo', true).find(x => x.fonte && x.fonte.id === id);
    if (!m) m = Carte.nuovoMazzo(nome, padre, { fonte: { id, tipo: 'cartella' }, ...Carte.collega(nome, percorso) });
    const voci = await Drive.elencaCompleti(id);
    const immagini = new Map<string, string>();
    for (const v of voci) if (/^image\//.test(v.mimeType)) immagini.set(v.name, v.id);
    let tot = { mazzi: 1, carte: 0 };
    for (const v of voci) {
      if (!Stato.prendi(m.id)) break;   // 26/12: eliminato intanto altrove: niente sotto-mazzi senza padre
      if (v.mimeType === 'application/vnd.google-apps.folder') { const r = await importaCartellaDrive(v.id, v.name, m.id, percorso + ' ' + nome); tot.mazzi += r.mazzi; tot.carte += r.carte; }
      else if (/\.(txt|csv|tsv|md|markdown|json)$/i.test(v.name)) { tot.carte += await importaFileDrive(v.id, v.name, m.id, immagini, percorso + ' ' + nome); tot.mazzi++; }
    }
    const ora = Stato.prendi<Mazzo>(m.id); if (ora) Stato.salva({ ...ora, fonte: { id, tipo: 'cartella', agg: ymd(new Date()) } });   // riletto: `m` è di prima di Drive, e rimetteva il nome vecchio o il mazzo eliminato
    return tot;
  }
  /** Quante carte nuove o cambiate; -1 = nel file nessuna carta; -2 = il mazzo non c'è più. */
  async function aggiornaDaDrive(m: Mazzo): Promise<number> {
    if (!m.fonte) return 0;
    if (m.fonte.tipo === 'cartella') { const n = (await importaCartellaDrive(m.fonte.id, m.nome, m.padre)).carte; return Stato.prendi(m.id) ? n : -2; }
    // 24/12: prima si rileggeva sempre come testo: da un Markdown o un JSON nascevano carte spazzatura e le correzioni non arrivavano. Nei mazzi importati prima il formato non è scritto: vale quello che ritrova
    // le domande che il mazzo ha già (JSON e Markdown per primi: la spazzatura di un aggiornamento di allora somiglia solo al testo). Test: mazzo_da_drive.py
    const pa = m.padre ? Stato.prendi<Mazzo>(m.padre) : undefined, imm = new Map<string, string>(), txt = await Drive.scaricaTesto(m.fonte.id), mie = new Set(Stato.tutti<Carta>('carta', true).filter(c => c.mazzo === m.id).map(c => norm(c.f)));
    if (pa?.fonte?.tipo === 'cartella') for (const v of await Drive.elencaCompleti(pa.fonte.id)) if (/^image\//.test(v.mimeType)) imm.set(v.name, v.id);   // le immagini accanto al file, come all'importazione
    if (!Stato.prendi(m.id)) return -2;
    let d = m.fonte.est ? leggi('x.' + m.fonte.est, txt) : undefined;
    for (const e of d ? [] : ['json', 'md']) try { const x = leggi('x.' + e, txt); if (e === 'json' || x.carte.some(c => mie.has(norm(c.f)))) { d = x; break; } } catch { /* non è un JSON */ }
    d ||= leggi('x.txt', txt); if (!d.carte.length) return -1;   // un file di cui non si riconosce niente non svuota il mazzo
    return Carte.riempi(m.id, d.carte, imm, true);
  }

  /** A136: anteprima dei file locali prima di creare mazzi e carte. */
  function anteprimaImport(file: { name: string; testo: string }[], padre: string | undefined, fatto: () => void): void {
    const lotti = file.map(x => ({ x, d: leggi(x.name, x.testo) }));
    const tot = lotti.reduce((n, l) => n + l.d.carte.length, 0);
    const f = foglio({ titolo: 'Anteprima import', corpo: h('div.ripasso-misura', null,
      ...lotti.map(({ x, d }) => h('div', { 'data-anteprima': '' }, h('h3', null, (d.nome || x.name.replace(/.[^.]+$/, '')) + ' · ' + plurale(d.carte.length, 'carta', 'carte')),
        ...d.carte.slice(0, 5).map(c => h('div.carta-anteprima', { style: { borderTop: '1px solid var(--bordo, #ddd)', padding: '6px 0', overflowWrap: 'anywhere' } }, h('div', { innerHTML: htmlCarta(c.f, 'mostra') }), h('div.tenue', { innerHTML: htmlCarta(c.r) }))),
        d.carte.length > 5 ? h('p.tenue.piccolo', null, '… e altre ' + (d.carte.length - 5)) : null)),
      h('div.azioni', null,
        h('button.btn', { disabled: !tot, onclick: () => { let n = 0; for (const { x, d } of lotti) { const m = Carte.nuovoMazzo(d.nome || x.name.replace(/.[^.]+$/, ''), padre, d.micro ? Carte.collega(d.micro) : {}); n += Carte.riempi(m.id, d.carte, undefined, true); } f.chiudi(); avviso('Importate ' + n + ' carte.'); fatto(); } }, tot ? 'Importa ' + tot + ' carte' : 'Nessuna carta riconosciuta'),
        h('button.btn.neutro', { onclick: () => f.chiudi() }, 'Annulla'))) });
  }

  /** 24/12: CondividiMazzo sta in strumenti-quiz.js, dove c'è posto: si usa di rado e arriva al primo uso. */
  const conCompagno = (fai: () => unknown) => void caricaStrumentiQuiz().then(fai).catch((e: Error) => avviso('Non disponibile: ' + e.message));
  function apri(padre?: string): void {
    const fileLocale = h('input', { type: 'file', multiple: true, accept: '.txt,.csv,.tsv,.md,.markdown,.json,text/*,application/json', style: { display: 'none' }, onchange: async () => {
      const fl = (fileLocale as HTMLInputElement).files; if (!fl || !fl.length) return;
      const x = await Promise.all(Array.from(fl).map(async f => ({ name: f.name, testo: await f.text() }))); fs.chiudi();
      // il mazzo di un compagno si riconosce dal contenuto, qualunque nome abbia preso il file
      const suoi = x.filter(y => /^\s*\{\s*"formato"\s*:\s*"mazzo-flashcard"/.test(y.testo)), altri = x.filter(y => !suoi.includes(y));
      if (suoi.length) conCompagno(async () => { for (const y of suoi) await CondividiMazzo.importa(y.testo, padre, disegna); });
      if (altri.length) anteprimaImport(altri, padre, disegna);
    } }) as HTMLInputElement;
    const fs = foglio({ titolo: 'Importa flashcard', corpo: h('div.modulo', null,
      h('div.tenue.piccolo', null, 'Un mazzo mandato da un compagno, oppure testo/CSV «fronte TAB retro» (Quizlet, Anki come testo), Markdown («domanda :: risposta» o «---»/«===»), JSON. No .apkg.'),
      h('div.gruppo', null,
        h('button.voce-lista', { onclick: () => fileLocale.click() }, h('span.voce-corpo', null, h('span.voce-titolo', null, '📱 File dal telefono o dal PC'), h('span.voce-sotto', null, 'uno o più file: ogni file diventa un mazzo'))),
        h('button.voce-lista', { onclick: async () => { if (serveGoogle()) return; const sc = await scegliFileDrive({ titolo: 'File di flashcard su Drive', multi: true }); if (!sc.length) return; fs.chiudi(); avviso('Importo…');
          let n = 0; for (const x of sc) n += await importaFileDrive(x.id, x.name, padre); avviso('Importate ' + n + ' carte da ' + sc.length + ' file.'); disegna(); } },
          h('span.voce-corpo', null, h('span.voce-titolo', null, '📄 File su Drive'), h('span.voce-sotto', null, 'restano collegati: «Aggiorna da Drive» rilegge le modifiche'))),
        h('button.voce-lista', { onclick: async () => { if (serveGoogle()) return; const sc = await scegliFileDrive({ titolo: 'Cartelle di flashcard su Drive', mime: 'application/vnd.google-apps.folder', multi: true }); if (!sc.length) return; fs.chiudi(); avviso('Importo…', 4000);
          try { let m = 0, c = 0; for (const x of sc) { const r = await importaCartellaDrive(x.id, x.name, padre); m += r.mazzi; c += r.carte; } avviso('Importati ' + m + ' mazzi, ' + c + ' carte.'); } catch (e) { Drive.avvisa(e, undefined, 'Import non riuscito. '); } disegna(); } },
          h('span.voce-corpo', null, h('span.voce-titolo', null, '📁 Cartella su Drive'), h('span.voce-sotto', null, 'cartella = mazzo, sottocartelle = sotto-mazzi; le immagini della cartella si usano con ![](nome.png)')))),
      fileLocale) });
  }

  function opzioni(m: Mazzo): void {
    chiedi(m.nome, [
      { testo: '➕ Aggiungi carta', valore: 'carta' }, { testo: '📂 Sotto-mazzo', valore: 'sotto' },
      ...(m.fonte ? [{ testo: '🔄 Aggiorna da Drive', valore: 'agg' }] : []),
      { testo: '✏️ Rinomina', valore: 'nome' }, { testo: '📤 Condividi o esporta', valore: 'esp' },
      { testo: '🗑 Elimina mazzo e carte', valore: 'del', pericolo: true }]).then(async r => {
      if (r === 'carta') editorCarta(m.id);
      if (r === 'sotto') { const n = await chiedi('Nome del sotto-mazzo', [{ testo: 'Crea', valore: '' }], '', ''); if (n) { Carte.nuovoMazzo(n, m.id); disegna(); } }
      if (r === 'agg') { if (serveGoogle()) return; avviso('Aggiorno…'); try { const n = await aggiornaDaDrive(m); if (n < -1) nonCe('mazzo'); else avviso(n < 0 ? 'Nel file non trovo carte: il mazzo resta com’è.' : n ? n + ' carte nuove o modificate.' : 'Già aggiornato.'); } catch (e) { Drive.avvisa(e); } }
      if (r === 'nome') { const n = await chiedi('Nuovo nome', [{ testo: 'Rinomina', valore: '' }], '', m.nome); if (n) { const ora = Stato.prendi<Mazzo>(m.id); if (ora) Stato.salva({ ...ora, nome: n, ...Carte.collega(n) }); else nonCe('mazzo'); } }
      if (r === 'esp') r = await chiedi('Condividi o esporta «' + m.nome + '»', [{ testo: 'A un compagno', valore: 'comp', sotto: 'Un file da mandare: solo le carte, senza i tuoi dati.' }, { testo: 'Per Anki o Quizlet', valore: 'anki', sotto: 'Un file di testo da importare lì.' }]);
      if (r === 'comp') conCompagno(() => CondividiMazzo.apri(m));
      if (r === 'anki') void caricaChunk('carte-pilota.js', () => typeof esportaMazzo !== 'undefined').then(() => esportaMazzo(m));
      if (r === 'del') {   // K-05: conferma con il numero di carte, poi «Annulla»
        const mazzi = Carte.albero(m.id), carte = Carte.carte().filter(c => mazzi.includes(c.mazzo));
        if (await chiedi('Eliminare «' + m.nome + '»?', [{ testo: 'Elimina mazzo e ' + carte.length + (carte.length === 1 ? ' carta' : ' carte'), valore: 'si', pericolo: true }], 'Si perdono anche le date di ripasso delle carte. Potrai annullare per qualche secondo.') !== 'si') return;
        eliminaConAnnulla([...carte.map(c => c.id), ...mazzi], 'Mazzo «' + m.nome + '» eliminato.');
      }
    });
  }
  // ---------- 24/12: carte sostituite per errore. Fino alla 0.90, aggiungendo una carta con la domanda simile, l'app eliminava quella che c'era e dava i suoi ripassi alla nuova (ff1d3094).
  // Restano per 30 giorni fra gli eliminati: si riconoscono e si rimettono una per una. Studio: docs/scouting/2026-12-24-carte-sostituite-recupero.md. Test: carte_sostituite.py. Da togliere dopo la 0.90 + 60 giorni ----------
  type Tolta = { c: Carta; voti: string[][]; al?: Carta; tramite: Carta[] };
  const VERSI = ['', '-r'], memDi = (c: Carta, v: string) => Stato.rec.get('mem-cr-' + c.id + v) as Memoria | undefined, chiavi = (c: Carta, v: string) => UnioneMem.log((memDi(c, v) || {}) as Memoria).map(UnioneMem.chiave);
  const quando = (c: Carta) => c.sost || c.updatedAt, insieme = (a: number, b: number) => Math.abs(a - b) <= 100 /* ms: tutto in un colpo, anche su un telefono lento; mai due gesti di una persona */, comincia = (l: string[], con: string[]) => !!con.length && con.every((x, i) => l[i] === x);
  /** Le carte tolte in quel modo: nello stesso istante è stata salvata una carta simile dello stesso mazzo, o eliminata anche la memoria («Elimina» a mano non la tocca). Mai appunti e file di Drive: lì
   *  la domanda corretta tiene la sua storia. `voti` = i suoi, senza quelli presi a sua volta da un'altra; `al` = la carta viva che ha i suoi ripassi, `tramite` = quelle di mezzo, tolte anche loro. */
  function tolte(): Tolta[] {
    const mazzi = new Map<string, Carta[]>(), out: Tolta[] = [];
    Stato.rec.forEach(r => { const c = r as Carta; if (c.type !== 'carta' || !c.f || c.mazzo?.startsWith('mz-ap-')) return; const l = mazzi.get(c.mazzo); if (l) l.push(c); else mazzi.set(c.mazzo, [c]); });
    for (const [id, l] of mazzi) {
      const m = Stato.prendi<Mazzo>(id); if (!m || m.fonte) continue;
      const via = l.filter(c => c.deleted && !c.verso && (c.sost || VERSI.some(v => { const x = memDi(c, v); return x?.deleted && x.log?.length && insieme(x.updatedAt, c.updatedAt); })
        || l.some(x => !x.deleted && insieme(x.updatedAt, c.updatedAt) && Carte.riscritta(c.f, x.f)))).sort((a, b) => quando(a) - quando(b));
      for (const c of via) {
        const voti = VERSI.map(v => { const k = chiavi(c, v), altrui = new Set(via.filter(d => quando(d) < quando(c) && comincia(k, chiavi(d, v))).flatMap(d => chiavi(d, v))); return k.filter(x => !altrui.has(x)); });
        const eredita = (x: Carta) => !x.deleted && insieme(x.updatedAt, quando(c)) || VERSI.some(v => { const t = memDi(x, v)?.tolti || []; return comincia(chiavi(x, v), chiavi(c, v).filter(k => !t.includes(k))); });
        const visti = new Set([c]); let al: Carta | undefined;
        for (const da of visti) for (const x of l) {
          const dopo = x.deleted || x.esito === 'r';   // tolta dopo di lei, magari già rimessa: la catena passa di lì. Si percorre tutta, anche trovata la viva: le carte arrivano in ordine di id, non di nascita (D)
          if (x === al || visti.has(x) || (dopo ? quando(x) <= quando(da) || x.deleted && !via.includes(x) : al) || !Carte.riscritta(da.f, x.f) || x.esito !== 'r' && !eredita(x)) continue;
          if (dopo) visti.add(x); else al = x;
        }
        const poi = [...visti].slice(1).sort((a, b) => quando(a) - quando(b)), tramite = poi.filter(x => x.deleted), dopo = poi[0] || al; if (dopo && Carte.stessa(c, dopo)) continue;   // stessa domanda, risposta corretta: è la stessa carta
        if (!c.esito) out.push({ c, voti, al, tramite });
      }
    }
    return out;
  }
  const copia = <T extends Rec>(r: T): T => JSON.parse(JSON.stringify(r));
  /** La carta torna coi suoi ripassi; chi li aveva presi li perde e si ripassa oggi. Torna «Annulla». */
  async function rimetti(t: Tolta): Promise<() => Promise<void>> {
    const oggiK = ymd(new Date()), ieri = ymd(piuGiorni(oggi(), -1)), prima: Rec[] = [], salva = (r: Rec) => { const era = Stato.rec.get(r.id); if (era) prima.push(copia(era)); Stato.salva(r, true); }, { c, voti, al, tramite } = t;
    await Stato.atomico(() => {
      VERSI.forEach((v, i) => {
        const m = memDi(c, v), suoi = voti[i]; if (!m || !suoi.length) return;
        const altrui = chiavi(c, v).filter(k => !suoi.includes(k)), mia = copia(m); delete mia.deleted; salva({ ...UnioneMem.senza(mia, altrui), ...(altrui.length ? { tolti: altrui } : {}) } as Memoria);
        for (const x of [...tramite, ...(al ? [al] : [])]) { const y = memDi(x, v); if (!y || !chiavi(x, v).some(k => suoi.includes(k))) continue;
          const z = { ...UnioneMem.senza(copia(y) as never, suoi), tolti: UnioneMem.tutti({ tolti: suoi } as never, y as never) } as Memoria; salva(x.deleted ? z : { ...z, due: oggiK, ...(z.n ? {} : { ultimo: ieri }) }); }
      });
      for (const x of tramite) salva({ ...copia(x), sost: quando(x) } as Carta);   // la sua memoria è cambiata: l'istante, che la fa riconoscere, si scrive qui
      const n: Carta = { ...copia(c), sost: quando(c), esito: 'r' }; delete n.deleted; salva(n);
    });
    // «Annulla» rimette tutto com'era. I voti tolti possono essere già sull'altro dispositivo, che non li farebbe rientrare (UnioneMem): tornano con un secondo in più, dappertutto
    return () => {
      const di = (r: Rec) => voti[r.id.endsWith('-r') ? 1 : 0], ora = (r: Rec) => (Stato.rec.get(r.id) as Memoria | undefined)?.tolti || [], mem = prima.filter(r => r.type === 'memoria') as Memoria[], no = new Set([...voti.flat(), ...mem.flatMap(ora)]);
      type V = NonNullable<Memoria['log']>[number]; const dopo = (x: V, n: number): V => [x[0], x[1], x[2], (x[3] || 0) + n, x[4]]; let n = 1;
      while (mem.some(m => (m.log || []).some(x => di(m).includes(UnioneMem.chiave(x)) && no.has(UnioneMem.chiave(dopo(x, n)))))) n++;
      return Stato.atomico(() => { for (const r of prima) {
        const m = r as Memoria; if (r.type === 'memoria') { m.log = (m.log || []).map(x => di(m).includes(UnioneMem.chiave(x)) ? dopo(x, n) : x); if (!r.id.startsWith('mem-cr-' + c.id) && ora(r).length) m.tolti = ora(r); }
        Stato.salva(r.type === 'carta' && r.deleted ? { ...r, sost: quando(r as Carta) } as Carta : r, true);
      } });
    };
  }
  /** In Flashcard, sopra i mazzi: la riga che apre l'elenco, solo se c'è qualcosa da decidere. */
  function rigaTolte(): HTMLElement | null {
    const n = tolte().length; if (!n) return null;
    return h('section.card', { 'data-sostituite': '' }, h('button.voce-lista', { onclick: apriTolte }, h('span.voce-corpo', null, h('span.voce-titolo', { style: { whiteSpace: 'normal' } }, plurale(n, 'carta sostituita', 'carte sostituite') + ' per errore'),
      h('span.voce-sotto', { style: { whiteSpace: 'normal' } }, n === 1 ? 'Sparita aggiungendone una simile' : 'Sparite aggiungendone una simile')), icona('dx', 18)));
  }
  const il = (d: Date) => ([8, 11].includes(d.getDate()) ? 'l’' : 'il ') + fmt(d, { day: 'numeric', month: 'short' });
  function apriTolte(): void {
    const lista = h('div'), testo = (s: string) => testoPiano(s.replace(/\{\{(.+?)\}\}/g, '[$1]')).slice(0, 200);
    const fs = foglio({ titolo: 'Carte sostituite', senzaBozza: true, corpo: h('div', null, h('p.tenue.piccolo', null, 'Aggiungendo una carta simile, l’app toglieva quella che avevi già. «Rimetti» la riporta con i suoi ripassi; l’altra resta e torna da ripassare oggi.'), lista) });
    const rifai = () => { disegna(); if (tolte().length) mostra(); else fs.chiudi(); };
    const fatto = (msg: string, annulla: () => Promise<void>) => { rifai(); avviso(msg, 10000, undefined, [{ testo: 'Annulla', fn: () => void annulla().then(() => { disegna(); if (lista.isConnected) mostra(); avviso('Com’era prima.'); }) }]); };
    const una = (t: Tolta) => { const { c, voti, al } = t, n = voti[0].length + voti[1].length, viva = () => !!Stato.prendi(c.id);   // 25/12: rimessa intanto su un altro dispositivo: niente da decidere, e «Lascia così» non la rielimina
      return h('section.sostituita', null, h('div.voce-titolo', { style: { whiteSpace: 'normal' } }, testo(c.f)), c.r ? h('div', null, testo(c.r)) : null,
        h('div.tenue.piccolo', null, Stato.prendi<Mazzo>(c.mazzo)!.nome + ' · tolta ' + il(new Date(quando(c))) + ' · ' + (n ? plurale(n, 'ripasso', 'ripassi') : 'mai ripassata')), al ? h('div.tenue.piccolo', null, 'Al suo posto: «' + testo(al.f) + '»') : null,
        h('div.bottoni', null, h('button.btn', { type: 'button', 'aria-label': 'Rimetti: ' + testo(c.f), onclick: () => { if (viva()) rifai(); else void rimetti(t).then(a => fatto('Carta rimessa.', a)); } }, 'Rimetti'),
          h('button.btn.neutro', { type: 'button', 'aria-label': 'Lascia così: ' + testo(c.f), onclick: () => { const segna = async (esito?: 'l') => { if (!viva()) await Stato.salva({ ...copia(c), sost: quando(c), esito } as Carta, true); }; if (viva()) rifai(); else void segna('l').then(() => fatto('Resta com’è.', () => segna())); } }, 'Lascia così'))); };
    const mostra = () => lista.replaceChildren(...tolte().map(una)); mostra();
  }
  return { rigaTolte, tolte, rimetti, apri, opzioni, leggi, daTesto, daMarkdown, importaFileDrive, importaCartellaDrive, aggiornaDaDrive };
})();
