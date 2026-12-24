// 07-importacarte.ts — importare flashcard (file, Drive, mazzo di un compagno) e menu «⋯» di un mazzo. Nel chunk studio-verifica.js, accanto a CondividiMazzo.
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
    const d = JSON.parse(txt);
    const arr = Array.isArray(d) ? d : (d.carte || d.cards || []);
    const uno = (x: object, nomi: string[]) => { const m = new Map(Object.entries(x || {}).map(([k, v]) => [k.trim().toLowerCase(), v])); return String(nomi.map(n => m.get(n)).find(v => v != null) ?? ''); };   // i nomi che uno scrive da solo, maiuscole comprese
    return { nome: d.mazzo || d.nome, micro: d.micro, carte: arr.map((x: any) => ({ f: Carte.pulisciCloze(uno(x, ['f', 'fronte', 'front', 'term', 'domanda', 'question'])), r: uno(x, ['r', 'retro', 'back', 'definition', 'risposta', 'answer']), tag: x.tag })).filter((x: any) => x.f) };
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
      if (v.mimeType === 'application/vnd.google-apps.folder') { const r = await importaCartellaDrive(v.id, v.name, m.id, percorso + ' ' + nome); tot.mazzi += r.mazzi; tot.carte += r.carte; }
      else if (/\.(txt|csv|tsv|md|markdown|json)$/i.test(v.name)) { tot.carte += await importaFileDrive(v.id, v.name, m.id, immagini, percorso + ' ' + nome); tot.mazzi++; }
    }
    m.fonte = { id, tipo: 'cartella', agg: ymd(new Date()) }; Stato.salva(m);
    return tot;
  }
  async function aggiornaDaDrive(m: Mazzo): Promise<number> {
    if (!m.fonte) return 0;
    if (m.fonte.tipo === 'cartella') return (await importaCartellaDrive(m.fonte.id, m.nome, m.padre)).carte;
    // 24/12: prima si rileggeva sempre come testo: da un Markdown o un JSON nascevano carte spazzatura e le correzioni non arrivavano. Nei mazzi importati prima il formato non è scritto: vale quello che ritrova
    // le domande che il mazzo ha già (JSON e Markdown per primi: la spazzatura di un aggiornamento di allora somiglia solo al testo). Test: mazzo_da_drive.py
    const pa = m.padre ? Stato.prendi<Mazzo>(m.padre) : undefined, imm = new Map<string, string>(), txt = await Drive.scaricaTesto(m.fonte.id), mie = new Set(Stato.tutti<Carta>('carta', true).filter(c => c.mazzo === m.id).map(c => norm(c.f)));
    if (pa?.fonte?.tipo === 'cartella') for (const v of await Drive.elencaCompleti(pa.fonte.id)) if (/^image\//.test(v.mimeType)) imm.set(v.name, v.id);   // le immagini accanto al file, come all'importazione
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

  function apri(padre?: string): void {
    const fileLocale = h('input', { type: 'file', multiple: true, accept: '.txt,.csv,.tsv,.md,.markdown,.json,text/*,application/json', style: { display: 'none' }, onchange: async () => {
      const fl = (fileLocale as HTMLInputElement).files; if (!fl || !fl.length) return;
      const x = await Promise.all(Array.from(fl).map(async f => ({ name: f.name, testo: await f.text() }))); fs.chiudi();
      // il mazzo di un compagno si riconosce dal contenuto, qualunque nome abbia preso il file
      const suoi = x.filter(y => /^\s*\{\s*"formato"\s*:\s*"mazzo-flashcard"/.test(y.testo)), altri = x.filter(y => !suoi.includes(y));
      if (suoi.length) { for (const y of suoi) await CondividiMazzo.importa(y.testo, padre, disegna); }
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
      if (r === 'agg') { if (serveGoogle()) return; avviso('Aggiorno…'); try { const n = await aggiornaDaDrive(m); avviso(n < 0 ? 'Nel file non trovo carte: il mazzo resta com’è.' : n ? n + ' carte nuove o modificate.' : 'Già aggiornato.'); } catch (e) { Drive.avvisa(e); } }
      if (r === 'nome') { const n = await chiedi('Nuovo nome', [{ testo: 'Rinomina', valore: '' }], '', m.nome); if (n) { m.nome = n; Object.assign(m, Carte.collega(n)); Stato.salva(m); } }
      if (r === 'esp') r = await chiedi('Condividi o esporta «' + m.nome + '»', [{ testo: 'A un compagno', valore: 'comp', sotto: 'Un file da mandare: solo le carte, senza i tuoi dati.' }, { testo: 'Per Anki o Quizlet', valore: 'anki', sotto: 'Un file di testo da importare lì.' }]);
      if (r === 'comp') CondividiMazzo.apri(m);
      if (r === 'anki') void caricaChunk('carte-pilota.js', () => typeof esportaMazzo !== 'undefined').then(() => esportaMazzo(m));
      if (r === 'del') {   // K-05: conferma con il numero di carte, poi «Annulla»
        const mazzi = Carte.albero(m.id), carte = Carte.carte().filter(c => mazzi.includes(c.mazzo));
        if (await chiedi('Eliminare «' + m.nome + '»?', [{ testo: 'Elimina mazzo e ' + carte.length + (carte.length === 1 ? ' carta' : ' carte'), valore: 'si', pericolo: true }], 'Si perdono anche le date di ripasso delle carte. Potrai annullare per qualche secondo.') !== 'si') return;
        eliminaConAnnulla([...carte.map(c => c.id), ...mazzi], 'Mazzo «' + m.nome + '» eliminato.');
      }
    });
  }
  return { apri, opzioni, leggi, daTesto, daMarkdown, importaFileDrive, importaCartellaDrive, aggiornaDaDrive };
})();
