// =====================================================================
// 07-correggi.ts — «C'è un errore?» nella lezione (M1, 23/12/2026). Chunk correggi.js, al primo tocco (o alla prima rispiegazione).
// Lo studente scrive che cosa non torna; Wind ricontrolla con le pagine del libro davanti e risponde con uno di tre esiti:
//  - errore: le pagine contraddicono la lezione → frase di prima e frase corretta, si salva solo col tocco dello studente;
//  - giusto: le pagine danno ragione alla lezione → lo si dice e non cambia niente;
//  - manca: le pagine non bastano → lo si dice e non cambia niente.
// L'AI propone, il codice controlla a 0 token: la prova dev'essere sulla pagina parola per parola, la frase di prima nella lezione, i numeri
// nuovi nelle pagine. Senza prova non si propone nulla (una sola seconda richiesta, col motivo).
// La correzione è un elenco «da → a» nella schermata (`corr`): UnioneLz la riapplica a ogni unione, così una copia vecchia che arriva dopo
// non riporta l'errore. Arriva anche alle flashcard e alle «Domande sbagliate» nate da quella domanda; la loro memoria non cambia.
// ⭐ universalità: regole sulla forma della frase e della citazione, mai parole di una materia.
// =====================================================================
type PagCor = { n: number; s: string; testo: string };
interface EsitoCor { esito: 'errore' | 'giusto' | 'manca'; perche: string; prova: string; p: string; foto: boolean; corr: CorrLezione[]; no: string }

const Correggi = (() => {
  const str = (x: unknown) => (typeof x === 'string' ? x.trim() : '');
  const CIT = /\s*\[pp?\.\s*[^\]]*\]/gi;
  const piane = (x: string) => ' ' + TestoWind.parole(x.replace(CIT, '')).join(' ') + ' ';
  const pagine = (t: PagCor[]) => t.map(p => '[p. ' + p.s + ']\n' + p.testo.replace(/\s+/g, ' ').trim().slice(0, 6000)).join('\n\n');
  const NOMI: Record<string, string> = { breve: 'Semplice', media: 'Medio', dettagliata: 'Dettagliato' };

  /** L3, uscito da lezione.js: rispiegazione del solo punto sbagliato con un'altra via, poi === e la variante in JSON. */
  const rispiega = (sc: SchermataLezione, d: DomandaLezione, memoria: string, pag: string) => 'Sei Wind, il tutor dell\'app. Lo studente ha sbagliato questa domanda sul concetto «' + sc.concetto
    + '»: «' + d.q + '». Ha risposto «' + (d.perche ? d.risposta : d.scelta) + '»; la risposta giusta è «' + d.giusta + '».\n'
    + 'Rispiega SOLO il punto sbagliato in un altro modo rispetto alla spiegazione già data (un esempio concreto diverso o parole più semplici), in italiano, '
    + 'in 1-2 paragrafi brevi che finiscono con [p. N]. Usa SOLO le pagine qui sotto.' + (IN_ARTEFATTO ? '\nPoi una riga con solo === e sotto una variante della domanda sullo stesso punto, '
    + 'con parole e opzioni diverse, in JSON: {"q":"…","opts":["…","…","…","…"],"giusta":"testo identico dell\'opzione giusta","spieg":"perché è giusta [p. N]"}' : '')
    + memoria + carattereWind() + '\n\n' + (pag || '[spiegazione già data, dalle pagine]\n' + sc.testo);

  /** Tutti i testi della schermata: il livello che si legge, gli altri già scritti, le rispiegazioni. */
  const testi = (sc: SchermataLezione) => [sc.testo, ...Object.values(sc.altri || {}).map(x => x!.testo), ...sc.domande.map(d => d.ripara || '')].filter(Boolean);
  const prompt = (sc: SchermataLezione, t: PagCor[], dubbio: string, no: string) => 'Sei Wind, il tutor dell\'app. Uno studente legge la lezione qui sotto sul concetto «' + sc.concetto
    + '» e segnala che cosa non gli torna: «' + dubbio + '».\nPuò avere ragione o torto: non dargli ragione per cortesia. Decidi SOLO con le PAGINE.\n'
    + '«esito»: "errore" se le pagine contraddicono la lezione su quel punto; "giusto" se le pagine confermano la lezione; "manca" se le pagine non bastano per decidere.\n'
    + '«prova»: la frase delle pagine che decide, copiata parola per parola nella sua lingua (da 6 a 40 parole), e la sua «pagina».\n'
    + '«perche»: 1-2 frasi in italiano allo studente, forme neutre: che cosa dice il libro su quel punto.\n'
    + 'Solo con "errore": in «frasi» ogni frase della LEZIONE con quell\'errore, in tutti i testi (livelli e rispiegazioni): «prima» copiata identica e intera, «dopo» corretta, cambiando il minimo e tenendo la pagina [p. N]. '
    + 'In «domande» solo quelle con quell\'errore, riscritte intere, col loro numero «n»; «giusta» è il testo identico di un\'opzione (senza «opts» se la domanda non ne ha).\n'
    + 'Solo JSON: {"esito":"…","prova":"…","pagina":"N","perche":"…","frasi":[{"prima":"…","dopo":"…"}],"domande":[{"n":1,"q":"…","opts":["…"],"giusta":"…","spieg":"… [p. N]"}]}'
    + (no ? '\nLa risposta di prima non andava: ' + no + '. Rifalla.' : '')
    + '\n\nPAGINE\n' + pagine(t) + '\n\nLEZIONE\n(' + NOMI[sc.livello] + ')\n' + sc.testo
    + Object.entries(sc.altri || {}).map(([l, x]) => '\n\n(' + NOMI[l] + ')\n' + x!.testo).join('') + sc.domande.filter(d => d.ripara).map(d => '\n\n(Rispiegazione)\n' + d.ripara).join('')
    + '\n\nDOMANDE\n' + sc.domande.map((d, k) => JSON.stringify({ n: k + 1, q: d.q, opts: d.opts, giusta: d.giusta, spieg: d.spieg })).join('\n');

  /** La prova sta davvero su una pagina? Prima quella detta, poi le altre; il testo restituito è quello del libro. */
  function trova(prova: string, pagina: string, t: PagCor[]): { p: string; q: string } | null {
    const w = piane(prova), s = pagina.replace(/^\D*?(?=[0-9ivxlcdm]+$)/i, '').toLowerCase(); if (w.trim().split(' ').length < 5) return null;
    for (const p of [...t].sort((a, b) => +(b.s.toLowerCase() === s) - +(a.s.toLowerCase() === s))) {
      const q = piane(p.testo).includes(w) ? prova : Locale.trattoFonte(prova, p.testo); if (q) return { p: p.s, q };
    }
    return null;
  }
  /** La frase vera della lezione che `prima` copia: identica, o con le stesse parole (spazi, virgolette e pagina diversi). */
  function frase(prima: string, tt: string[]): string {
    const w = piane(prima); if (w.trim().split(' ').length < 3) return '';
    for (const x of tt) {
      if (prima.length > 19 && x.includes(prima)) return prima;
      for (const p of x.split(/\n\s*\n/)) { const f = TestoWind.frasi(p.trim()).find(y => piane(y) === w); if (f) return f.length > 19 ? f : p.trim(); if (piane(p) === w) return p.trim(); }
    }
    return '';
  }
  const solo = (d: DomandaLezione): DomCor => ({ q: d.q, giusta: d.giusta, ...(d.opts ? { opts: d.opts } : {}), ...(d.spieg ? { spieg: d.spieg } : {}) });

  /** Risposta dell'AI → esito controllato. `no` = perché non vale (serve una seconda richiesta). */
  function leggi(j: unknown, sc: SchermataLezione, t: PagCor[]): EsitoCor {
    const o = (j && typeof j === 'object' ? j : {}) as Record<string, unknown>, e = str(o.esito).toLowerCase(), foto = t.every(p => p.testo.trim().length < 50);
    const r: EsitoCor = { esito: 'manca', perche: str(o.perche).replace(CIT, ''), prova: '', p: '', foto, corr: [], no: '' };
    if (e === 'manca') return r;
    if (e !== 'errore' && e !== 'giusto') return { ...r, no: 'manca «esito»' };
    const v = foto ? { p: (t.find(p => p.s === str(o.pagina)) || t[0]).s, q: str(o.prova) } : trova(str(o.prova), str(o.pagina), t);
    if (!v) return { ...r, no: 'la «prova» non è nelle pagine parola per parola' };
    r.prova = v.q; r.p = v.p;
    if (e === 'giusto') return { ...r, esito: 'giusto' };
    const fonti = t.map(p => p.testo).join('\n'), et = new Set(t.map(p => p.s.toLowerCase())), tt = testi(sc), ora = Date.now(), via: string[] = [];
    for (const x of (Array.isArray(o.frasi) ? o.frasi : []) as Record<string, unknown>[]) {
      const da = frase(str(x?.prima), tt); let a = Locale.glosse(Locale.lettere(str(x?.dopo)));
      if (!da || !a) { via.push('«prima» non è una frase della lezione'); continue; }
      a = a.replace(/\[pp?\.\s*([0-9ivxlcdm]+)[^\]]*\]/gi, (c, n: string) => et.has(n.toLowerCase()) || da.includes(c) ? c : '[p. ' + v.p + ']');
      if (da.match(CIT) && !a.match(CIT)) a = a.replace(/\s*([.!?…]*)$/, ' [p. ' + v.p + ']$1');
      const m = foto ? '' : Locale.fedele(a, fonti + '\n' + da.replace(CIT, ''));
      if (/^numeri/.test(m)) { via.push(m); continue; }
      if (a !== da && !r.corr.some(c => c.da === da)) r.corr.push({ t: ora, p: v.p, da, a });
    }
    for (const x of (Array.isArray(o.domande) ? o.domande : []) as Record<string, unknown>[]) {
      const d = sc.domande[Number(x?.n) - 1]; if (!d) continue;
      const n = Lezione.domandeDa(d.perche ? { perche: { q: x.q, attesa: x.giusta } } : { domande: [x] })[0];
      if (!n) { via.push('domanda ' + x.n + ' senza opzioni valide'); continue; }
      const da = solo(d), a = solo(n); if (JSON.stringify([da.q, da.giusta, da.spieg, da.opts?.slice().sort()]) !== JSON.stringify([a.q, a.giusta, a.spieg, a.opts?.slice().sort()])) r.corr.push({ t: ora, p: v.p, d: da, n: a });
    }
    return r.corr.length ? { ...r, esito: 'errore' } : { ...r, no: via[0] || 'nessuna frase da correggere' };
  }

  /** Ricontrolla col libro: una chiamata, una seconda solo se la prima non supera il controllo. */
  async function controlla(lz: LezioneRec, sc: SchermataLezione, t: PagCor[], dubbio: string): Promise<EsitoCor> {
    let r: EsitoCor | undefined;
    for (let k = 0; k < 2 && (!r || r.no); k++) {
      const c = await Lezione.messaggio(lz, sc, t, f => prompt(sc, t, dubbio, r?.no || '') + f);
      r = leggi((await IA.chiedi([{ role: 'user', content: c }], 'genera', { livello: Lezione.livelloAI('ripara'), tronca: false })).j, sc, t);
    }
    return r!;
  }

  /** Flashcard e «Domande sbagliate» nate dalle domande corrette: cambia il testo, non la memoria. `mano` = carte riscritte dallo studente. */
  function carte(lz: LezioneRec, corr: CorrLezione[]): { n: number; mano: number; annulla: () => void } {
    const prima: Rec[] = [], una = (x: string) => String(x || '').replace(/\s+/g, ' ').trim(); let n = 0, mano = 0;
    const metti = (r: Rec, x: object) => { prima.push(JSON.parse(JSON.stringify(r))); Stato.salva({ ...r, ...x } as Rec, true); };
    for (const c of Stato.tutti<Carta>('carta')) {
      if (c.deleted) continue;
      const intatta = c.gen === Carte.hash(c.f + '\n' + c.r), mia = c.origine?.domande?.some(q => q.startsWith(lz.id + '-')); let { f, r } = c, tocca = false;
      for (const k of corr) {
        if (k.da) { f = f.split(k.da).join(k.a); r = r.split(k.da).join(k.a); }
        else if (mia && k.d && una(f).startsWith(una(k.d.q))) {
          tocca = true; const g = una(k.n!.giusta);
          if (intatta) { f = f.replace(k.d.q, () => k.n!.q); if (f !== k.n!.q && !f.includes('«' + FineQuiz.taglia(g, 120) + '»')) f = k.n!.q; r = g + (k.n!.spieg ? '\n\n' + FineQuiz.taglia(k.n!.spieg, 300) : ''); }
          else if (una(r).startsWith(una(k.d.giusta))) r = g + una(r).slice(una(k.d.giusta).length);
        }
      }
      if (f !== c.f || r !== c.r) { n++; metti(c, { f, r, ...(intatta ? { gen: Carte.hash(f + '\n' + r) } : {}) }); } else if (tocca && !intatta) mano++;
    }
    for (const x of Stato.tutti<Domanda>('domanda')) {
      const k = !x.deleted && x.schedaId === lz.voce && corr.find(c => c.d && una(c.d.q) === una(x.q)); if (k) metti(x, { giusta: k.n!.giusta, spieg: k.n!.spieg || x.spieg });
    }
    return { n, mano, annulla: () => { for (const r of prima) Stato.salva(r, true); } };
  }
  /** Applica le correzioni alla schermata aperta: gli oggetti delle domande restano gli stessi (una rispiegazione in corso scrive lì). */
  function applica(lz: LezioneRec, sc: SchermataLezione, corr: CorrLezione[]): void {
    const x = UnioneLz.correggi(sc, corr);
    x.domande.forEach((d, k) => Object.assign(sc.domande[k], d));
    Object.assign(sc, x, { domande: sc.domande, corr: [...(sc.corr || []), ...corr] }); void Lezione.salva(lz);
  }
  const inversa = (c: CorrLezione[]): CorrLezione[] => { const t = Math.max(Date.now(), c[0].t + 1); return c.slice().reverse().map(x => x.da ? { t, p: x.p, da: x.a, a: x.da } : { t, p: x.p, d: x.n, n: x.d }); };

  const bozze = new WeakMap<SchermataLezione, string>();
  function apri(lz: LezioneRec, sc: SchermataLezione, lib: LibroRec, t: PagCor[], ridisegna: () => void): void {
    if (!IN_ARTEFATTO) { avviso('Le lezioni si correggono in Claude: apri lì questa lezione. La correzione arriva anche qui.', 6000); return; }
    if (!t.length) { avviso('Il libro non è disponibile qui: senza le sue pagine Wind non può controllare, e non tira a indovinare.', 6000); return; }
    document.querySelector<HTMLElement>('.lz-voce [data-az="pausa"][aria-pressed="false"]')?.click();   // la voce aspetta mentre si scrive
    const campo = h('textarea', { rows: 3, 'aria-label': 'Che cosa non torna?', oninput: () => bozze.set(sc, campo.value) }, bozze.get(sc) || '') as HTMLTextAreaElement, out = h('div.cor-esito', { 'aria-live': 'polite' });
    const btn = h('button.btn', { type: 'button', onclick: async () => {
      const x = campo.value.trim(); if (!x) { campo.focus(); return; }
      btn.disabled = true; btn.textContent = 'Wind controlla sul libro…'; out.replaceChildren(h('span.scheletro'), h('span.scheletro.corto'));
      try { const r = await controlla(lz, sc, t, x); if (!f.segnale.aborted) out.replaceChildren(...mostra(r)); }
      catch (e) { if (!f.segnale.aborted) out.replaceChildren(h('p', null, 'Controllo non riuscito: ' + String((e as Error)?.message || e) + '. Riprova.')); }
      btn.disabled = false; btn.textContent = 'Controlla sul libro';
    } }, 'Controlla sul libro') as HTMLButtonElement;
    const coppia = (da: string, a: string) => h('div.cor-coppia', null, h('p.qz-etich', null, 'Prima'), h('p.cor-prima', null, da.replace(CIT, '')), h('p.qz-etich', null, 'Dopo'), h('p', null, a.replace(CIT, '')));
    const testoD = (d: DomCor) => d.q + ' → ' + d.giusta + (d.spieg ? '. ' + d.spieg : '');
    function mostra(r: EsitoCor): HTMLElement[] {
      const prova = r.prova ? [h('p.cor-prova', null, '«' + r.prova + '» ', h('button.linguetta', { type: 'button', 'aria-label': 'Apri la pagina ' + r.p + ' del libro', onclick: () => apriLibroA(lib, r.p) }, 'p. ' + r.p)),
        ...r.foto ? [h('p.lz-nota', null, 'Questa pagina è un’immagine: la frase non si può controllare da sola. Guardala sul libro.')] : []] : [];
      const perche = r.perche ? [h('p', null, r.perche)] : [];
      if (r.esito === 'giusto') return [h('h3', null, 'Il libro conferma la lezione'), ...perche, ...prova, h('p.lz-nota', null, 'Non cambia niente.')];
      if (r.esito !== 'errore') return [h('h3', null, r.no ? 'Nessuna correzione sicura' : 'Il libro qui non basta'),
        h('p', null, r.no ? 'Wind non è riuscito a portare una prova dalle pagine: non cambia niente. Prova a scrivere quale frase non torna.' : 'Le pagine di questo concetto non dicono abbastanza per decidere. Non cambia niente.'), ...perche];
      const chiave = r.corr.some(c => c.d && c.d.giusta !== c.n!.giusta);
      return [h('h3', null, 'C’è un errore: ecco la correzione'), ...perche, ...prova, ...r.corr.map(c => c.da ? coppia(c.da, c.a!) : coppia(testoD(c.d!), testoD(c.n!))),
        ...chiave ? [h('p.lz-nota', null, 'Cambia la risposta giusta di una domanda. I risultati già registrati in Studio restano come sono.')] : [],
        h('div.bottoni', null, h('button.btn', { type: 'button', onclick: () => {
          applica(lz, sc, r.corr); const k = carte(lz, r.corr); bozze.delete(sc); f.chiudi(); ridisegna();
          avviso('Lezione corretta' + (k.n ? ', anche in ' + k.n + ' flashcard' : '') + '.' + (k.mano ? ' ' + k.mano + ' flashcard modificate da te restano come sono: controllale.' : ''), 10000, undefined,
            [{ testo: 'Annulla', fn: () => { applica(lz, sc, inversa(r.corr)); k.annulla(); ridisegna(); } }]);
        } }, 'Salva la correzione'), h('button.btn.neutro', { type: 'button', onclick: () => f.chiudi() }, 'Lascia com’è'))];
    }
    const f = foglio({ titolo: 'C’è un errore?', corpo: h('div.cor', null, h('p.tenue', null, 'Scrivi che cosa non torna: Wind lo ricontrolla sulle pagine del libro. Si cambia solo se lo salvi tu.'), campo, btn, out) });
  }
  return { rispiega, leggi, trova, frase, carte, applica, inversa, apri };
})();
