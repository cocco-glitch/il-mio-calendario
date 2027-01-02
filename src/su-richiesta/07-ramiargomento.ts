// 07-ramiargomento.ts — N92 (31/12/2026, schizzo approvato dall'utente: docs/scouting/un-solo-cervello/29-argomento.md). Chunk argomento-rami.js, chiesto da rami-voci.js.
// La schermata di un argomento: una scala da L1 a L4 coi suoi strumenti, e un solo pulsante pieno, il primo gradino non finito. Sul telefono e in verticale è una schermata; in orizzontale sta accanto alla giornata.
// Sola lettura: aprirla non scrive niente. «Fatto» lo decide la regola di «Ricalcola» (AdattaPiano.stato), una sola per tutta l'app.
const RamiArgomento = (() => {
  const { chiave, dentro, tutte, data, nomi, basso, unisci, minuti, materia, se } = RamiVoci, { apri } = RamiPezzi;
  type D = NonNullable<ReturnType<typeof dentro>>;
  /** Uno strumento. `ok` = niente da fare; `btn` = che cosa dice il pulsante quando tocca a lui; `cs` = la riga piccola in quel caso. */
  type Str = { ic: string; t: string; s: string; f?: () => void; /** che cosa fa il pulsante, se non è ciò che fa il tocco */ via?: () => void; va?: string; lieve?: boolean; ok?: boolean; btn?: string; cs?: string; due?: boolean; /** manca il libro o l'AI: non si può fare adesso, ma non è a posto */ serve?: boolean; menu?: () => (VoceLungo | null)[] };
  const NOMI = ['', 'Comprensione', 'Elaborazione', 'Applicazione', 'Transfer'], MAX = 20;

  const STILI = `
.rm:has(> .rm-sc) { max-width: 668px; } .rm > .testata { align-items: flex-start; padding: 4px 0 0; margin-inline: -4px; } #app:has(.rm > .testata) { padding-top: env(safe-area-inset-top); }
.rm-sc { --f: color-mix(in srgb, var(--c) 75%, var(--bg)); --p: color-mix(in srgb, var(--testo) 18%, var(--bg)); } .rm-sc :is(ol, ul) { list-style: none; margin: 0; padding: 0; } .rm-sc small { font-size: var(--t-1); line-height: 1.35; color: var(--tenue); }
.rm-st { display: flex; align-items: center; gap: 8px; min-height: 44px; color: var(--tenue); font-size: 15px; font-weight: 500; } .rm-st > span { flex: 1; } .rm-st .tendina-btn { min-width: 44px; min-height: 44px; background: none; border: 0; box-shadow: none; }
.rm-li { position: relative; padding: 0 0 14px 36px; } .rm-li:last-child { padding-bottom: 0; } .rm-li::before { content: ""; position: absolute; left: 11px; top: 26px; bottom: -10px; border-left: 2px solid var(--p); } .rm-li.si::before, .rm-li.solo::before { border-color: var(--f); }
 .rm-li:last-child::before { bottom: 30px; } .rm-li.qui:last-child::before { bottom: 50%; } .rm-li.solo::before { top: -6px; } .rm-sc ol + ul > .solo { padding-top: 20px; } .rm-sc ol + ul > .solo::before { top: -38px; bottom: 50%; } .rm-sc ul:has(+ ol) > .solo { padding-bottom: 16px; } .rm-sc ul:has(+ ol) > .solo::before { bottom: -4px; }
.rm-li h3 { display: flex; align-items: baseline; gap: 0 8px; min-height: 36px; margin: 0; padding-bottom: 6px; font: 500 16px/1.25 var(--font-base); color: var(--tenue); } .rm-li h3 b { flex: none; font: 500 25px/1.1 var(--font-tit); } .rm-li h3 em { margin-left: auto; font-style: normal; font-size: var(--t-1); font-weight: 400; text-align: right; }
.rm-no { position: absolute; left: 0; top: 2px; width: 24px; height: 24px; border-radius: 50%; border: 2px solid var(--muto); background: var(--bg); display: grid; place-items: center; } .si > .rm-no { background: var(--ok); border-color: var(--ok); color: var(--su-ok); } .fac > .rm-no { border-style: dashed; }
 .qui > .rm-no { border-color: var(--c); } .qui > .rm-no::after { content: ""; width: 10px; height: 10px; border-radius: 50%; background: var(--c); }
.rm-te { position: relative; } .rm-te + .rm-te { margin-top: 8px; } .rm-te::before { content: ""; position: absolute; left: -24px; top: calc(50% - 16px); width: 24px; height: 17px; border: solid var(--p); border-width: 0 0 2px; border-bottom-left-radius: 14px; clip-path: inset(0 0 -2px 1px); } .si .rm-te::before, .rm-te.capo::before { border-color: var(--f); }
.rm-te .rm-rg { min-height: 56px; gap: 12px; padding: 8px 12px; background: var(--sup); } .rm-te .rm-rg > .ico:first-child { color: var(--accento-testo); } .rm-te .rm-rg > .ico:last-child { color: var(--muto); } .rm-te .rm-rg i { font-style: normal; font-weight: 500; color: var(--accento-testo); }
 .rm-te .rm-rg.ind { background: none; } .rm-te .rm-rg.lieve { background: none; box-shadow: none; min-height: 44px; padding-block: 4px; } .rm-rg.lieve b { font-weight: 400; } .rm-te:has(> .lieve)::before { border-bottom-style: dotted; }
.rm-cp { background: var(--sup); border-radius: 20px; box-shadow: 0 0 0 2px var(--c); padding: 14px 16px 16px; } .rm-cp > div { display: flex; align-items: center; gap: 12px; padding-bottom: 12px; overflow-wrap:anywhere; } .rm-cp .ico { flex: none; color: var(--accento-testo); } .rm-cp div b { display: block; font: 500 25px/1.15 var(--font-tit); } .rm-cp small { font-size: 15px; }
 .rm-cp .btn { display: flex; align-items: center; justify-content: center; gap: 8px; width: 100%; min-height: 48px; } .rm-cp .btn .ico { color: inherit; }`;

  // ---------- Che cosa è fatto ----------
  let memo: { k: string; f: Record<string, { quota: number }> } | null = null;
  function fatti(p: PkPianoAI) {
    const k = Stato.ver + '|' + ymd(oggi()) + '|' + p.id; if (memo?.k === k) return memo.f; if (typeof AdattaPiano === 'undefined' || typeof ContiRicalcolo === 'undefined') return {};
    memo = { k, f: se(() => AdattaPiano.stato(p, ContiRicalcolo.svolti(Materiali.tutto().l)).fatti, {}) }; return memo.f;
  }

  // ---------- Gli strumenti di ogni livello ----------
  const stat = (d: DomB) => { const s = Stato.prendi<StatQ>('sq-' + d.id); return s && !s.deleted && s.n ? s : null; };
  /** Più materiali dello stesso tipo: il tocco apre il loro elenco. Uno solo: si apre lui, e tenendolo premuto ha il suo menu. */
  const apre = (z: D, k: TipoMat, l: Materiale[]) => l[1] ? { f: apri('m|' + k + '|' + chiave(z.x)) } : { f: () => StudioNuovo.apri(l[0]), menu: () => StudioNuovo.menu(l[0]) };
  function lezione(z: D, l: Materiale[]): Str {
    const y = l.find(m => m.st === 2) || l[0], b = { ic: 'ai', t: 'Lezione' }, m = z.m!, g = m.v1.sorgenteRef?.pagine || [], crea = m.manca.lez[2], da = g[0], a = g[g.length - 1];
    if (y) return { ...b, s: maiuscola(y.sotto), ...apre(z, 'lez', l), via: () => StudioNuovo.apri(y), ok: y.st === 2, btn: /^parte 1 /.test(y.sotto) ? 'Apri la lezione' : 'Riprendi la lezione' };
    return crea ? { ...b, s: 'Con Wind' + (g[0] ? ', pagin' + (da === a ? 'a ' + da : 'e ' + da + '–' + a) : ''), f: crea, va: 'Crea', btn: 'Crea la lezione' }
      : m.v1.sorgenteRef ? { ...b, s: 'Serve l’AI', f: () => vai('altro'), va: 'Attiva', btn: 'Attiva l’AI', serve: true }   // dentro Claude senza AI: il libro c'è
      : { ...b, s: 'Serve il libro', f: () => vai('biblioteca'), va: 'Collega', btn: 'Collega il libro', serve: true };
  }
  function appunto(z: D, l: Materiale[]): Str {
    const y = l[0], a = y && Stato.prendi<Appunto>(y.id), b = { ic: 'appunti', t: 'Appunto', btn: 'Scrivi l’appunto' }; if (!y) return { ...b, s: 'A parole tue, a libro chiuso', f: z.m!.manca.app[2]!, va: 'Scrivi' };
    const vuoto = !l[1] && !a?.testo?.trim() && !a?.mano; return { ...b, s: vuoto ? 'Ancora vuoto' : l[1] ? l.length + ' da aprire' : 'Scritto ' + dataRelativa(new Date(y.quando)).toLowerCase(), ...apre(z, 'app', l), ok: !vuoto };
  }
  function carte(z: D, l: Materiale[]): Str {
    const ids = l.map(m => m.id), v = ids[0] ? Carte.voci(ids) : [], mai = v.filter(x => !Carte.mem(x)).length, due = l.reduce((t, m) => t + m.n, 0) - mai, b = { ic: 'carte', t: 'Flashcard' };
    if (!v[0]) return { ...b, s: 'Dalle domande dell’appunto', f: z.m!.manca.carte[2]!, va: 'Crea', btn: 'Crea le flashcard' };
    return { ...b, s: unisci(plurale(v.length, 'carta', 'carte'), due > 0 && due + ' da ripassare', mai ? plurale(mai, 'nuova', 'nuove') : v[1] ? 'tutte viste' : 'vista'), ...apre(z, 'carte', l), ok: !mai && due <= 0, due: due > 0, btn: 'Ripassa ' + plurale(mai + Math.max(due, 0), 'carta', 'carte'), via: () => void avviaCarte(ids, z.t, { richiesta: true }) };
  }
  /** Le domande di L3 e di L4 stanno negli stessi quiz: a dividerle è il livello scritto in ognuna (`bloomLevel`). Se nessuna è di L4, la riga L4 è quella di L3, stesse domande e stessa azione, e lo dice (D, 1/1).
   *  L3 ha tutto ciò che non è di L4, prima le sue: mostrava solo quelle scritte L3, e le altre non erano in nessuna riga (N129, 2/1). */
  function quiz(z: D, l: Materiale[], n: number, v?: VocePiano): Str {
    const rec = l.flatMap(m => ArchivioQuiz.quiz(m.id) || []), tutteD = rec.flatMap(r => r.domande), di = (i: number) => tutteD.filter(d => Number(d.bloomLevel) === i), q4 = di(4), q3 = di(3), ds = n === 4 ? q4 : [...q3, ...tutteD.filter(d => !q3.includes(d) && !q4.includes(d))];
    if (n === 4 && tutteD[0] && !q4[0]) return { ...quiz(z, l, 3, v), s: 'Le stesse domande di L3' };
    const b = { ic: 'quiz', t: 'Quiz' };
    if (!ds[0]) return { ...b, s: n === 4 ? 'Domande di ragionamento' : 'Casi concreti da risolvere', f: () => CreaQuiz.dalPiano(z.x.p, v || z.x.v), ...(tutteD[0] ? { btn: 'Fai il quiz', ok: tutteD.every(stat) } : { va: 'Crea', btn: 'Crea il quiz' }) };
    const mai = ds.filter(d => !stat(d)), giuste = ds.filter(d => stat(d)?.esito).length, rifai = ds.filter(d => Materiali.daRifare(d.id)), tot = plurale(ds.length, 'domanda', 'domande'), a = apre(z, 'quiz', l), r = rec.find(y => y.domande.includes(mai[0]));
    if (r) { const via = () => CreaQuiz.tentativo(r, mai.filter(d => r.domande.includes(d)).slice(0, MAX), 'neuro', () => undefined), x = ds.some(stat); return { ...b, s: tot + ', ' + (x ? mai.length + ' ' : '') + 'da fare', cs: n === 4 && !x ? tot + ' di ragionamento' : '', ...a, via, btn: 'Fai il quiz' }; }
    return { ...b, s: tot + ', ' + plurale(giuste, 'giusta', 'giuste'), ...a, ok: !rifai[0], due: !!rifai[0], btn: 'Rifai ' + plurale(rifai.length, 'domanda', 'domande'), via: () => QuizRifare.apriLista({ domande: rifai.slice(0, QuizRifare.MAX), immagini: {}, materia: z.x.p.vincoliAI!.materiaCodice }, 'Da rifare', z.t) };
  }
  function freddo(z: D): Str | null {
    const r = Freddo.rec(z.m!.v1.k), b = { ic: 'bersaglio', t: 'Prova a freddo', lieve: true, ok: true };
    return r ? { ...b, s: r.totale! > 0 ? plurale(+r.giuste! || 0, 'giusta', 'giuste') + ' su ' + r.totale : (+r.pct || 0) + '%' } : z.freddo ? { ...b, s: '5 domande, non conta', f: z.freddo.f, va: 'Prova' } : null;
  }

  // ---------- Il disegno ----------
  const riga = (y: Str) => { const e = h((y.f ? 'button' : 'div') + '.rm-rg' + (y.lieve ? '.lieve' : y.va ? '.ind' : ''), y.f ? { type: 'button', onclick: y.f } : null, icona(y.ic, 20), h('span', null, h('b', null, y.t), y.s ? h('small', null, y.s) : null), y.va ? h('i', null, y.va) : y.f ? icona('dx', 18) : null); return h('li.rm-te', null, y.menu ? lungo(e, y.menu, y.t) : e); };
  const capo = (ic: string, t: string, s: string, btn: string, f: () => void) => h('li.rm-te.capo', null, h('div.rm-cp', null, h('div', null, icona(ic, 24), h('span', null, h('b', null, t), s ? h('small', null, s) : null)),
    h('button.btn' + (/^Vedi/.test(btn) ? '.neutro' : ''), { type: 'button', onclick: f }, icona(/^(Crea|Scrivi|Nuovo|Collega)/.test(btn) ? 'piu' : /^Segna/.test(btn) ? 'spunta' : 'play', 18), btn)));
  const solo = (...e: HTMLElement[]) => h('ul', null, h('li.rm-li.solo', null, h('ul', null, e)));
  const quando = (d: string) => { const n = giorniA(d); return Math.abs(n) > 300 ? fmt(daYmd(d), { day: 'numeric', month: 'short', year: 'numeric' }) : n > 1 && n < 7 ? fmt(daYmd(d), { weekday: 'long', day: 'numeric' }) : dataRelativa(daYmd(d)).toLowerCase(); };

  /** I quattro livelli coi loro strumenti e il prossimo passo (`pros`): li leggono la scala e «Inizia», così l'ordine è uno solo. */
  function gradi(z: D) {
    const { x, fatto } = z, m = z.m!, v = x.v as VocePianoAI, p = x.p as PkPianoAI, rip = !!v.isRipassoFSRS;
    const l = (t: TipoMat) => m.l.filter(y => y.t === t && !y.mappa), mp = m.l.filter(y => y.mappa), map = mp[0] && Stato.prendi<MappaRec>(mp[0].id), ff = fatti(p), liv = Pianificatore.livelliDi(p.vincoliAI, p.vincoliAI.livelloObiettivo || 4), si = (n: number) => (ff[v.uid + '~L' + n]?.quota || 0) >= 1;
    const copre = (y: VocePianoAI, n: number) => y.livelloCognitivo! <= n && n <= (y.livelloFino || y.livelloCognitivo!) && !(n === 2 && y.senza2);
    /** L'attività che copre il livello: questa, se no la prima da fare fra le altre. */
    const mia = (n: number) => { if (!rip && copre(v, n)) return x; const q = tutte().filter(y => y.p.id === p.id && y.v.uid === v.uid && !y.v.isRipassoFSRS && copre(y.v as VocePianoAI, n)); return q.find(y => !Studio.stepFatto(y.v.k, y.p)) || q[q.length - 1]; };
    const cm = z.mu ? () => apriMappa(z.mu!.m?.id, z.mu!.m ? undefined : z.mu!.o) : null, senza = !liv.includes(2);
    const mappa: Str | null = mp[0] ? { ic: 'mappa', t: 'Mappa', s: mp[1] ? mp.length + ' da aprire' : plurale(map!.nodi.length, 'concetto', 'concetti'), lieve: true, ok: true, ...(mp[1] ? { f: apri('m|map|' + chiave(x)) } : { f: () => StudioNuovo.apri(mp[0]), menu: () => StudioNuovo.menu(mp[0]) }) }
      : cm && !senza && si(1) && !si(2) ? { ic: 'mappa', t: 'Mappa', s: 'Facoltativa', f: cm, va: 'Crea', lieve: true, ok: true } : null;
    const LIV = ([[freddo(z), lezione(z, l('lez'))], [appunto(z, l('app')), senza && !l('carte')[0] ? null : carte(z, l('carte')), mappa], [quiz(z, l('quiz'), 3, mia(3)?.v)],
      [quiz(z, l('quiz'), 4, mia(4)?.v), map && map.nodi.length > 2 ? { ic: 'matita', t: 'Ricostruisci la mappa', s: 'A memoria', f: () => apriMappa(map.id, { ricostruisci: true }), lieve: true, ok: true } : null]] as (Str | null)[][]).map(y => y.filter(Boolean) as Str[]);
    // il primo gradino non finito fra quelli di questa attività; se non ne resta, ciò che è in scadenza
    const gradini = rip ? [] : [1, 2, 3, 4].filter(n => liv.includes(n) && copre(v, n)), cerca = (q: (y: Str) => boolean | undefined, f: (n: number) => boolean) => gradini.filter(f).flatMap(n => LIV[n - 1]).find(q);
    const pros = !fatto && (cerca(y => !y.ok && !y.serve, n => !si(n)) || cerca(y => y.serve, n => !si(n))) || cerca(y => y.due, () => true);
    return { LIV, liv, si, mia, pros };
  }
  /** N92.d: che cosa apre «Inizia», col testo del pulsante della scala. null = lì la scala non decide (ripassi, corsi, libro o AI che mancano): vale il primo passo di prima. */
  function passo(z: D): [string, () => void] | null {
    if (!z.m || z.x.v.isRipassoFSRS) return null; const y = gradi(z).pros;
    return !y ? ['Segna fatto', z.vedi] : y.serve ? null : [y.btn!, y.via || y.f!];
  }

  function scala(id: string, lato: boolean): HTMLElement {
    RamiGiorno.stili(); if (!document.getElementById('rm-stili-a')) document.head.append(h('style', { id: 'rm-stili-a' }, STILI));
    const z = dentro(id)!, { x, m, az, corto, fatto } = z, v = x.v as VocePianoAI, rip = !!v.isRipassoFSRS, usati: string[] = [], corpo: Figlio[] = [], d = data(x);
    const altra = (re: RegExp, ic: string, t: string): VoceTendina | null => { const a = az.find(y => re.test(y.t)); if (a) usati.push(a.t); return a ? { testo: t || corto(a.t), azione: a.f } : null; };
    const primo = !m || rip ? capo(rip ? 'quiz' : az[0]?.ic || 'studio', z.ct, /^Ripassa \d+ domand/.test(z.ct) ? 'Prima quelle che stai per dimenticare' : z.cs, /^(Ripassa|Rifai) /.test(z.ct) ? 'Inizia' : z.verbo, z.f) : null;
    if (m) {
      if (primo) corpo.push(solo(primo));
      const { LIV, liv, si, mia, pros } = gradi(z), usa = LIV.flat();
      if (usa.some(y => y.t === 'Mappa')) usati.push('Mappa dell’unità', 'Costruisci la mappa'); if (usa.some(y => y.t === 'Prova a freddo')) usati.push('Prova a freddo');
      corpo.push(h('ol', null, LIV.map((y, i) => { const n = i + 1, fac = !liv.includes(n), ok = si(n), qui = !!pros && y.includes(pros), g = mia(n), q = fac ? 'Facoltativo' : g && g !== x && data(g) !== d && !(data(g) > ymd(oggi()) && Studio.stepFatto(g.v.k, g.p)) ? quando(data(g)) : '';
        return h('li.rm-li' + (ok ? '.si' : '') + (qui ? '.qui' : '') + (fac ? '.fac' : ''), { 'data-l': String(n), 'aria-current': qui ? 'step' : null }, h('i.rm-no', { 'aria-hidden': 'true' }, ok ? segnoSpunta() : null), h('h3', null, h('b', null, 'L' + n), ' ', h('span', null, NOMI[n]), ok ? h('span.solo-lettori', null, ', fatto') : null, q ? h('em', null, q) : null),
          h('ul', null, y.map(s => s === pros ? capo(s.ic, s.t, s.cs || s.s, s.btn!, s.via || s.f!) : riga(s)))); })));
      if (!pros && !fatto && !rip && z.sp) corpo.push(solo(capo('spunta', [1, 2, 3, 4].every(si) ? 'Tutti i livelli fatti' : 'Tutto a posto', 'Segnalo nel piano e passa al prossimo', 'Segna fatto', z.sp.f)));
    } else corpo.push(solo(primo!, ...az.filter(a => corto(a.t) !== z.ct && !/^(Sposta|Avvia timer|Richiamo)/.test(a.t) && a.ic).map(a => { usati.push(a.t); return riga({ ic: a.ic!, t: corto(a.t), s: a.sotto?.includes(z.t) ? '' : maiuscola(a.sotto || ''), f: a.f }); })));
    const wi = Rami.wind(z.t), base = [m?.libro ? { testo: 'Apri il libro', azione: m.libro.apri } : null, altra(/^Avvia timer/, '', 'Avvia il timer'), altra(/^Sposta/, '', ''), z.sp ? { testo: z.sp.fatto ? 'Segna da fare' : 'Segna fatto', azione: z.sp.f } : null, wi ? { testo: 'Chiedi a Wind', azione: wi } : null, { testo: 'Vedi nel piano', azione: z.vedi }];
    // ciò che il menu della voce ha e la scala non mostra (il richiamo, la prova a freddo, la mappa prima di L2)
    // un materiale solo si apre al tocco, senza passare dall'elenco dove sta «Crea»: per farne un altro la strada è il menu, con le stesse parole (D e B, 1/1)
    const resto = az.filter(a => !usati.includes(a.t) && !(primo && corto(a.t) === z.ct) && !(m && /^(Lezione|Quiz|Flashcard|Appunto|Nuovo appunto|Ricostruisci)/.test(a.t))).map(a => ({ testo: corto(a.t), azione: a.f }));
    return h('div.rm-sc', { 'data-v': id, style: { '--c': coloreChiave(v.k) } }, lato ? h('h2', null, z.t) : null,
      h('div.rm-st', null, h('span', null, unisci(rip && nomi(x)[1], minuti(v.min), materia(x), d !== ymd(oggi()) && quando(d), fatto && 'fatto', !m && basso(nomi(x)[1]))), tendina('⋯', () => [...base,
        ...(['quiz', 'app', 'carte'] as TipoMat[]).map((k, i) => m?.l.some(y => y.t === k && !y.mappa) ? { testo: ['Crea un quiz', 'Nuovo appunto', 'Scrivi una carta'][i], azione: m.manca[k][2] } : null), ...resto].filter(Boolean) as VoceTendina[], 'Altre azioni: ' + z.t)), corpo);
  }
  return { scala, passo };
})();
