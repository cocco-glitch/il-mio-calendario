// 07-condividimazzo.ts — S2 (23/12/2026, ok dell'utente): un mazzo di flashcard a un compagno, in un file. In strumenti-quiz.js (24/12: studio-verifica.js era al suo tetto), chiamato da ImportaCarte. Niente link, niente server.
// Nel file entra SOLO l'elenco chiuso di `puro`: nome, fronte, retro, etichetta, inversa, sotto-mazzi. Mai email, id, date, voti, ripassi, appunto o quiz d'origine,
// che la carta nasce da un errore, id di Drive. L'elenco vale anche in entrata: il file di un altro non è fidato. Test: condividi_mazzo.py
type CartaFile = { f: string; r: string; tag?: string; inversa?: true };
type MazzoFile = { nome: string; carte: CartaFile[]; sotto: MazzoFile[] };
const CondividiMazzo = (() => {
  const FORMATO = 'mazzo-flashcard', PESO = 2e6, CARTE = 5000, IMG = /!\[[^\]]*\]\([^)]*\)/g;
  /** Ciò che si riconosce dalla forma: email (anche «[at]»), IBAN, codici fiscali, link a file privati; i numeri li giudica `telefono`. I nomi no, e lo si dice. */
  const PERSONALI = new RegExp([String.raw`[\w.+-]+\s?(?:@|[[(]at[\])])\s?[\w-]+(?:\s?(?:\.|[[(]dot[\])])\s?[\w-]+)+`, String.raw`\b[a-z]{2}\d{2}(?: ?[a-z0-9]{4}){3,7}(?: ?[a-z0-9]{1,3})?\b`,
    String.raw`\b[a-z]{3} ?[a-z]{3} ?\d{2}[a-z]\d{2} ?[a-z]\d{3} ?[a-z]\b`, String.raw`(?:https?:\/\/)?(?:(?:drive|docs|photos|forms)\.google\.com|photos\.app\.goo\.gl|(?:www\.)?dropbox\.com|1drv\.ms|(?:www\.)?icloud\.com)\/\S+`,
    String.raw`(?:\+|\b|\()\d[\d\s.\/()-]{6,}\d`].join('|'), 'gi');
  /** Un numero di telefono, non una misura, una data o una serie di valori. */
  function telefono(x: string, dopo: string): boolean {
    if (/^\s?(?:[munkMGcd]?[mgslLJWVNKC]|Pa|Hz|mol|bpm|%|°|€|\$)(?![\p{L}])/u.test(dopo) || /^\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}/.test(x)) return false;
    const g = x.match(/\d+/g) || [''], g0 = g[0] || '', est = /^(?:\+|00)/.test(x), n = g.join('').replace(/^(?:00)?39(?=[03]\d{8})/, '');
    if (g.length > 1 && (g.every(y => /00$/.test(y)) || g.slice(1).every(y => y === '000'))) return false;   // «360 000 000 di anni»
    return est ? n.length >= 8 && n.length <= 15 : /^3\d{8,9}$/.test(n) ? g0.length > 2 || g0 === '39' : /^0[1-9]\d{5,9}$/.test(n) && g0.length > 1 && (g.length > 1 || n.length > 7);
  }
  const testo = (x: unknown, n: number) => typeof x === 'string' ? x.replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/g, '').slice(0, n).trim() : '';
  /** Fino in fondo: tolta un'immagine, i pezzi intorno possono formarne un'altra. */
  const senzaImg = (s: string): string => { const t = s.replace(IMG, ''); return t === s ? s.trim() : senzaImg(t); };
  const titolo = (x: unknown) => testo(x, 80).replace(/^⚠️?\s*/u, '').replace(/^Errori dei quiz$/i, 'Domande dei quiz').replace(/\s*·\s*errori$/i, '') || 'Mazzo';
  /** L'unica porta, in uscita e in entrata: legge i campi ammessi e costruisce oggetti nuovi. */
  function puro(x: unknown, c = { carte: 0, mazzi: 0, img: 0 }, liv = 0): MazzoFile {
    const o = (x || {}) as { nome?: unknown; carte?: unknown; sotto?: unknown }, out: MazzoFile = { nome: titolo(o.nome), carte: [], sotto: [] };
    if (++c.mazzi > 200 || liv > 8) throw Error('troppi sotto-mazzi');
    for (const y of Array.isArray(o.carte) ? o.carte : []) {
      const f0 = testo(y?.f, 2e4), r0 = testo(y?.r, 2e4), f = senzaImg(f0), r = senzaImg(r0), tag = testo(y?.tag, 60);
      if (f !== f0 || r !== r0) c.img++;
      if (!f || !r && !Carte.isCloze(f)) continue;
      if (++c.carte > CARTE) throw Error('più di 5.000 carte');
      out.carte.push({ f, r, ...(tag && tag !== 'errore' ? { tag } : {}), ...(y.inversa === true ? { inversa: true as const } : {}) });
    }
    for (const y of Array.isArray(o.sotto) ? o.sotto : []) out.sotto.push(puro(y, c, liv + 1));
    return out;
  }
  const grezzo = (m: Mazzo): object => ({ nome: m.nome, carte: Stato.tutti<Carta>('carta').filter(c => c.mazzo === m.id), sotto: Carte.figli(m.id).map(grezzo) });
  const tutte = (m: MazzoFile): CartaFile[] => m.carte.concat(...m.sotto.map(tutte));
  const nomi = (m: MazzoFile): string[] => m.sotto.flatMap(s => [s.nome, ...nomi(s)]);
  const scrivi = (m: MazzoFile) => JSON.stringify({ formato: FORMATO, ...m });
  const conta = (m: MazzoFile) => plurale(tutte(m).length, 'carta', 'carte');
  const riga = (c: CartaFile) => h('div', { style: { borderTop: '1px solid var(--linea)', padding: '6px 0', overflowWrap: 'anywhere' } }, h('div', { innerHTML: htmlCarta(c.f, 'mostra') }), h('div.tenue', { innerHTML: htmlCarta(c.r) }));
  const vedi = (l: CartaFile[]) => h('details', null, h('summary', { style: { padding: '12px 0' } }, 'Vedi le carte'), ...l.slice(0, 100).map(riga), l.length > 100 ? h('div.tenue.piccolo', null, '… e altre ' + (l.length - 100)) : null);
  /** Il testo con i dati riconosciuti in evidenza; null se non ce ne sono. */
  function segnato(t: string): Figlio[] | null {
    const out: Figlio[] = []; let i = 0;
    for (const m of t.matchAll(PERSONALI)) { if (/^[+(\d]/.test(m[0]) && !/[@[]|\(at/i.test(m[0]) && !telefono(m[0], t.slice(m.index! + m[0].length))) continue;
      if (/^[a-z]{2}\d{2}/i.test(m[0]) && !/@/.test(m[0]) && m[0].replace(/\D/g, '').length < 12) continue;   // «CD28 sono…» non è un IBAN
      out.push(t.slice(i, m.index), h('mark', { style: { background: 'var(--sem-arancio-bg)', color: 'var(--sem-arancio)' } }, m[0])); i = m.index! + m[0].length; }
    return i ? [...out, t.slice(i)] : null;
  }
  function apri(m: Mazzo): void {
    const n = { carte: 0, mazzi: 0, img: 0 }; let d: MazzoFile;
    try { d = puro(grezzo(m), n); } catch (e) { avviso('Mazzo troppo grande da condividere: ' + (e as Error).message + '.'); return; }
    if (!n.carte) { avviso('In questo mazzo non ci sono carte da condividere.'); return; }
    const fuori = new Set<CartaFile>(), errori = Carte.carteDi(m.id).some(c => c.mazzo.startsWith('mz-err'));
    const dubbie = tutte(d).flatMap(c => { const s = segnato([c.f, c.r, c.tag].filter(Boolean).join(' — ')); if (!s) return []; fuori.add(c);
      return [h('label.cq-fonte', null, h('input', { type: 'checkbox', onchange: (e: Event) => { if ((e.target as HTMLInputElement).checked) fuori.delete(c); else fuori.add(c); } }), h('span', { style: { overflowWrap: 'anywhere' } }, ...s))]; });
    const nome = h('input', { type: 'text', value: d.nome, maxLength: 80, 'aria-label': 'Nome del mazzo', style: { width: '100%' } }) as HTMLInputElement;
    const senza = (x: MazzoFile): MazzoFile => ({ ...x, carte: x.carte.filter(c => !fuori.has(c)), sotto: x.sotto.map(senza) });
    foglio({ titolo: 'Condividi mazzo', etichettaSalva: 'Condividi', senzaBozza: true, corpo: h('div.modulo', { 'data-condividi': '' },
      h('label', null, 'Nome del mazzo', nome),
      h('div', null, h('b', null, conta(d) + (n.mazzi > 1 ? ' in ' + n.mazzi + ' mazzi' : ''))), n.mazzi > 1 ? h('div.tenue.piccolo', null, 'Sotto-mazzi: ' + nomi(d).join(', ')) : null,
      h('div.tenue.piccolo', null, 'Partono solo domande, risposte ed etichette. Voti, date, ripassi, email e appunti restano qui.'),
      h('div.piccolo', null, 'Rileggi le carte: i nomi di persona non li riconosco. Un caso clinico riconoscibile non va condiviso.'),
      n.img ? h('div.piccolo', null, plurale(n.img, 'carta aveva un’immagine', 'carte avevano un’immagine') + ': parte solo il testo.') : null,
      errori ? h('div.piccolo', null, 'Nate dai tuoi quiz: solo fra compagni, per studio.') : null,
      dubbie.length ? h('div', { 'data-dubbie': '' }, h('b', null, 'Forse dati personali'), h('div.tenue.piccolo', null, 'Queste restano fuori. Spunta quelle da mandare lo stesso.'), ...dubbie) : null, vedi(tutte(d))),
      salva: () => {
        if ([nome.value, ...nomi(d)].some(segnato)) { avviso('Nel nome di un mazzo c’è un’email o un telefono: cambialo prima di condividere.'); return false; }
        const x = { ...senza(d), nome: nome.value }, t = scrivi(puro(x)); if (!tutte(x).length) { avviso('Non resta nessuna carta da mandare.'); return false; }
        if (t.length > PESO) { avviso('Mazzo troppo grande: il massimo è 2 MB. Condividi i sotto-mazzi uno alla volta.'); return false; }
        void manda(titolo(nome.value), t); } });
  }
  /** Foglio di condivisione del telefono, se accetta i file; se no si scarica. `.txt`: Chrome non condivide i .json. */
  async function manda(nome: string, t: string): Promise<void> {
    const f = new File([t], (nome.replace(/[\\/:*?"<>|]+/g, ' ').trim() || 'Mazzo') + ' (flashcard).txt', { type: 'text/plain' });
    if (navigator.canShare?.({ files: [f] })) try { await navigator.share({ files: [f] }); return; } catch (e) { if ((e as Error).name === 'AbortError') return; }
    const a = h('a', { href: URL.createObjectURL(f), download: f.name }) as HTMLAnchorElement; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 4000);
    avviso('Scaricato «' + f.name + '». Il tuo compagno lo apre da Flashcard › Importa.', 9000);
  }
  function crea(m: MazzoFile, padre: string | undefined, segno?: string): number {
    const z = Carte.nuovoMazzo(m.nome, padre, segno ? { condiviso: segno } : {}); let n = Carte.riempi(z.id, m.carte, undefined, true); const ids = Carte.idDi(z.id, m.carte);
    for (const [k, c] of m.carte.entries()) if (c.inversa) { const x = Stato.prendi<Carta>(ids[k]); if (x) void Stato.salva({ ...x, inversa: true }, true); }
    for (const s of m.sotto) n += crea(s, z.id);
    return n;
  }
  /** Un file ricevuto: anteprima, poi un mazzo nuovo. Quello già importato, o che c'è già uguale, si dice. */
  async function importa(t: string, padre: string | undefined, fatto: () => void): Promise<void> {
    let d: MazzoFile; const n = { carte: 0, mazzi: 0, img: 0 };
    try { if (t.length > PESO) throw Error('supera 2 MB'); d = puro(JSON.parse(t), n); if (!n.carte) throw Error('non ha carte'); } catch (e) { avviso('Mazzo non importato: ' + (e instanceof SyntaxError ? 'il file è rovinato' : (e as Error).message) + '.', 9000); return; }
    const segno = Carte.hash(scrivi(d)), gia = Carte.mazzi().find(m => m.condiviso === segno || m.nome === d.nome && scrivi(puro(grezzo(m))) === scrivi(d));
    if (gia && await chiedi('«' + d.nome + '» c’è già', [{ testo: 'Importa una copia', valore: 'si' }], 'Hai già questo mazzo, con le stesse carte. Una copia le farebbe ripassare due volte.') !== 'si') return;
    foglio({ titolo: 'Mazzo ricevuto', etichettaSalva: 'Importa', senzaBozza: true, corpo: h('div.modulo', { 'data-ricevuto': '' }, h('h3', null, d.nome), h('div', null, conta(d) + (n.mazzi > 1 ? ' in ' + n.mazzi + ' mazzi' : '') + ', tutte da imparare.'),
      h('div.tenue.piccolo', null, 'Le ha scritte un’altra persona: controllale sul tuo libro.'), vedi(tutte(d))), salva: () => { avviso('Importate ' + crea(d, padre, segno) + ' carte.'); fatto(); } });
  }
  return { segnato, FORMATO, puro, grezzo, scrivi, apri, importa };
})();
