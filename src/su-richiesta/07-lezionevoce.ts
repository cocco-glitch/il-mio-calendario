// =====================================================================
// 07-lezionevoce.ts — R3 «Ascolta la lezione» (16/12/2026; scheda docs/scouting/2026-12-16-lezione-ascoltata.md, scelte dell'utente
// 1a solo tocco, 2b voce di Claude nell'artefatto, 3a spazio senza alzare tetti). Chunk lezione-voce.js, caricato con la lezione.
// L2 (20/12, lettore della lezione): per ogni concetto UNA lettura: titolo, paragrafi (righe con id «p<k>» e una pausa tra l'uno e
// l'altro, gapBeforeMs), poi silenzio. Le domande, gli esiti e le varianti NON si leggono: si guardano e si
// toccano. Pausa e ripresa nella stessa frase (tts.pause/resume), velocità cambiata dal vivo (tts.setRate), barra a paragrafi che si
// riempie con onLine/onPosition, salto al paragrafo prima o dopo. Una riga conta come «letta» solo quando è finita davvero (inizia la
// riga dopo o la lettura si chiude): fermata a metà, si riprende da lì. Dove l'app Claude disegna il suo tasto audio (soundButton),
// il suono parte spento: si legge quando lo studente lo accende (onSound). Fuori dall'artefatto: voce del sistema, un paragrafo alla
// volta (pausa e velocità ripartono dall'inizio del paragrafo). Prove: ascoltare ≈ leggere (g = 0,07) [A]; voce e testo identici
// insieme non aiutano [A/B]: il testo resta a schermo, attenuato: farlo sparire spostava la pagina (24/12).
// Rispiegazione letta (20/12, richiesta dell'utente): quella che Wind scrive dopo un errore o su richiesta («Rispiegamelo»,
// «Prova di nuovo»), con la voce accesa, si legge subito (interrompe il concetto, che poi riprende dal paragrafo lasciato) con la
// stessa barra, pausa e velocità. Quelle già scritte prima (lezione riaperta, voce spenta) restano solo a schermo.
// Test: test/lezione_ascolta.py (voce del sistema), test/lezione_lettore.py (voce di Claude), test/tasto_audio_host.py
// =====================================================================
const LezioneVoce = (() => {
  type Guasto = { code?: string; reason?: string };
  type Riga = { fig?: HTMLElement; text: string; id: string; language?: string; voice?: string; gapBeforeMs?: number };
  type Tts = { speak(r: Riga[], o?: { rate?: number }): Promise<unknown>; pause?(): Promise<void>; resume?(): Promise<void>; setRate?(r: number): Promise<void>;
    onLine?(f: (e: { id?: string }) => void): () => void; onPosition?(f: (e: { ms: number; id?: string }) => void): () => void;
    onSound?(f: (e: { drawn: boolean; on: boolean }) => void): () => void; soundButton?(el: Element | null): Promise<boolean>; mute?(): Promise<void> };
  /** Le citazioni «[p. N]» restano sullo schermo: a voce sarebbero rumore. */
  const via = (s: string) => s.replace(/\s*\[pp?\.\s*[^\]]*\]/gi, '').trim();

  /** Il testo nomina una figura o una tabella. `varco`: figure arrivate a lettura iniziata (07-lezione.ts): entrano nel silenzio prima del prossimo paragrafo che ne nomina una. */
  const NOMINA = /\b(fig|tab)[a-z]*\.?\s*[A-Z]?\d/i; let varco: (() => void) | undefined;
  let legge = () => false, sospendi: (resta?: boolean) => (() => void) | undefined = () => undefined;
  /** Aggancia l'ascolto alla schermata della lezione: 🔊 nella barra; acceso, la barra con indietro, pausa, avanti e velocità. */
  /** `bar` = la barra di Wind (07-lezione.ts). Torna la pausa per «Chiedi a Wind»: il paragrafo (da 1), negativo se la voce era già così, 0 se è spenta; `perche` lo dice la barra; `mia`: riparte solo se l'aveva fermata lei. */
  function aggancia(v: Visore, lz: LezioneRec, bar: HTMLElement): (perche: string, mia?: boolean) => number {
    const corpo = v.corpo, chiave = chiaveLezione(lz);
    let on = false, fermo = false, parla = false, vivo = false, giro = 0, pos = -1, liv = '', tocco = Date.now(), detto = '', capo: Element | null = null;   // detto: il testo che si legge, quello a schermo (`capo` = il suo primo paragrafo). Ridisegnato e corretto (M1), si riparte da quello nuovo
    let tts: Tts | null = null, preso: Promise<void> | null = null, disegnato = false, suono = true, acceso = false, manca = '', sola = false, ritento = 0, riacceso = false, zitto = false, locale = false;
    let righe: Riga[] = [], cur = -1, pre = '', lingua: 'it' | 'en' = 'it';
    // 23/12 (tocchi a caso, lezione_caso): `fatto` = che cosa è stato detto (la barra); `segno` = a che riga si è, per ogni testo (n righe: finito). Prima si ripartiva
    // dalla prima riga non detta: dopo un salto in avanti, cambio voce, audio riacceso o rispiegazione tornavano al paragrafo saltato.
    const fatto = new Set<string>(), segno = new Map<string, number>(), attese: (() => void)[] = [], via0: ((() => void) | undefined)[] = [];
    legge = () => on && !fermo && suono && cur >= 0;
    const sveglia = () => attese.splice(0).forEach(f => f());
    // rispiegazioni: `lette` anche quelle già scritte quando la voce si accende (restano solo a schermo); `dove` = paragrafi letti
    // 25/12: ciò che arriva da un altro dispositivo mentre si legge (UnioneLz.accogli) entra al primo ridisegno: la voce segue lo schermo, non i dati
    const aSchermo = (d: DomandaLezione): ArrayLike<Element> => [...corpo.querySelectorAll('.lz-q')].find(q => q.firstChild?.textContent!.endsWith(d.q))?.querySelectorAll('.lz-ripara>.qz-etich~p') || [];
    const testoOra = () => { const p = corpo.querySelector('.lz-testo p'); if (p !== capo) { capo = p; detto = lz.schermate[lz.pos]?.testo; } return detto; };
    const lette = new WeakSet<DomandaLezione>(), nuova = () => lz.schermate[lz.pos]?.domande.find(d => d.ripara && !lette.has(d) && aSchermo(d).length);
    let dove = (): ArrayLike<Element> => [], attesa: DomandaLezione | undefined;
    const mo = new MutationObserver(() => {
      const d = lz.pos !== pos || lz.livello !== liv || !!detto && detto !== testoOra() || on && !fermo && nuova();
      if (d && d !== attesa) { if (d !== true) attesa = d; cur = -1; riavvia(); } else sveglia();
    });
    for (const t of ['pointerdown', 'keydown']) document.addEventListener(t, () => { tocco = Date.now(); }, { capture: true, signal: v.segnale });
    const stop = () => { if (typeof VoceStudio != 'undefined') VoceStudio.ferma(); };

    const tasto = Ascolta.tasto(h('button.chip.piccolo', { type: 'button', 'data-az': 'ascolta', 'aria-pressed': 'false', 'aria-label': 'Ascolta la lezione', title: 'Leggi ad alta voce', 'data-ritmo-altrove': '1',
      onclick: () => accendi(Ascolta.cambia()) }, '🔊'));
    const chip = (az: string, f: () => void, dentro: Node | string, detto?: string) => h('button.chip.piccolo', { type: 'button', 'data-az': az, 'aria-label': detto, onclick: f }, dentro);
    // 23/12 (D): `finito` = il concetto è stato letto e la voce tace. La barra lo dice («Finito»), «Pausa» diventa «Riascolta» e «dopo» non fa niente.
    let finito = false;
    const pausa = chip('pausa', () => {
      if (finito) return vaiA(0);
      sola = zitto = false; manca = ''; ritento = 0; fermo = !fermo; scrivi(); if (!fermo) { suono = true; Ascolta.muta = 0; } if (fermo) ferma = performance.now(); else t0 += performance.now() - ferma;
      const f = tts && vivo ? (fermo ? tts.pause : tts.resume) : undefined;   // L2: la voce di Claude si ferma e riprende nella stessa frase
      if (f) { void f.call(tts).catch(riavvia); nota(); } else riavvia(); }, 'Pausa'); pausa.setAttribute('aria-pressed', 'false');
    let sua = false;   // 24/12: la pausa l'ha messa la domanda a Wind (prima si deduceva dal testo di `manca`, e «Avanti» toglieva quella della registrazione)
    const scrivi = () => { if (!fermo) sua = false; pausa.setAttribute('aria-pressed', String(fermo)); pausa.textContent = finito ? 'Riascolta' : fermo ? 'Riprendi' : 'Pausa'; ava.setAttribute('aria-disabled', String(finito)); };
    /** Riparte dalla riga `j` (da lì si rilegge: torna «da leggere»). */
    const vaiA = (j: number) => { const n = righe.length; if (!n || j < 0 || finito && j >= n) return;
      segno.set(pre, j); righe.slice(j).forEach(r => fatto.delete(pre + r.id));   // oltre l'ultima riga: questa lettura è finita
      Ascolta.muta = 0; fermo = zitto = false; ritento = 0; riavvia(); };
    const salta = (d: number) => vaiA(Math.max(0, (finito ? righe.length : Math.max(cur, 0)) + d));
    const paragrafi = () => righe.filter(r => r.id[0] === 'p'), nP = () => paragrafi().length;
    /** Paragrafo che si sente (0…n−1), per posto nella barra: un paragrafo di sola citazione non si dice, quindi l'id non è il posto (25/12). Il titolo conta come il primo; a lettura finita n. */
    const ilP = () => { if (finito) return nP(); return Math.max(0, paragrafi().indexOf(righe[cur])); };
    const aP = (k: number) => vaiA(Math.max(0, k) + righe.length - nP());   // prima dei paragrafi c'è al più il titolo
    const ind = chip('indietro', () => salta(-1), icona('sx', 18), 'Paragrafo prima');
    const ava = chip('avanti', () => salta(1), icona('dx', 18), 'Paragrafo dopo');
    // 18/12: la velocità è una sola (Ascolta.metti), anche dal 🔊 tenuto premuto e da Altro › Aspetto; L2: dal vivo con setRate
    const rit = chip('ritmo', () => Ascolta.metti(), Ascolta.nomeRitmo(), 'Velocità della voce');
    let perFrase = Ascolta.frasi();
    document.addEventListener('imc:ritmo', () => { rit.textContent = Ascolta.nomeRitmo(); if (perFrase !== Ascolta.frasi()) { perFrase = !perFrase; if (on) riavvia(); } else if (tts?.setRate && vivo) void tts.setRate(Ascolta.ritmo()).catch(() => undefined); else if (parla) riavvia(); }, { signal: v.segnale });
    // L1 (20/12): lo spazio del tasto audio dell'host (app Claude): lì e non nell'angolo in basso, sopra i tasti di figure e visori
    const slot = h('span.lz-voce-host', { 'aria-hidden': 'true' });
    // L2: barra «come nei video»: un tratto per paragrafo, pieno quando è stato detto; tocca o trascina per tornare indietro o
    // andare avanti (il tts non ha seek: si salta al paragrafo); frecce ←/→ da tastiera. Area di tocco alta 44 px.
    let tira = -1;
    const traccia = h('div.lz-traccia', { role: 'slider', tabindex: '0', 'aria-label': 'Paragrafo della lezione', 'aria-valuemin': '1',
      onpointerdown: (e: PointerEvent) => { if (!nP()) return; traccia.setPointerCapture?.(e.pointerId); scegliP(e); },
      onpointermove: (e: PointerEvent) => { if (tira >= 0) scegliP(e); },
      onpointerup: () => { if (tira < 0) return; const k = tira; tira = -1; aP(k); },
      onpointercancel: () => { tira = -1; disegna(); },
      onkeydown: (e: KeyboardEvent) => { const k = /^Arrow[LD]/.test(e.key) ? ilP() - 1 : /^Arrow/.test(e.key) ? ilP() + 1 : e.key === 'Home' ? 0 : e.key === 'End' ? nP() - 1 : NaN;   // sinistra e giù indietro, destra e su avanti
        if (k === k) { e.preventDefault(); aP(k); } } });
    const scegliP = (e: PointerEvent) => { const l = [...traccia.children], n = l.findIndex(x => e.clientX < x.getBoundingClientRect().right); tira = n < 0 ? nP() - 1 : n; l.forEach((s, k) => s.classList.toggle('scelto', k === tira)); traccia.setAttribute('aria-valuenow', String(tira + 1)); };
    // R (21/12, punto 3 di B): la barra ha una forma sola a ogni larghezza; i tratti hanno l'etichetta visibile «Paragrafo k di n»
    const conto = h('span.lz-voce-n', { 'aria-hidden': 'true' });
    const pezzi = [conto, ind, pausa, ava, rit, slot, traccia];   // a voce accesa entrano nella barra di Wind, sopra il campo

    /** Disegna la barra a paragrafi: pieni i detti, quello che si sente riempito per la parte `f` (0–1). */
    function disegna(f = 0): void {
      const ps = paragrafi();
      if (traccia.childElementCount !== ps.length) traccia.replaceChildren(...ps.map(() => h('span', null, h('i'))));
      ps.forEach((r, k) => { const s = traccia.children[k] as HTMLElement, ora = righe[cur]?.id === r.id;
        if (tira < 0) s.classList.remove('scelto'); s.classList.toggle('ora', ora); (s.firstChild as HTMLElement).style.transform = 'scaleX(' + (fatto.has(pre + r.id) ? 1 : ora ? f : 0) + ')'; });
      if (tira < 0) nota();
    }
    /** Che cosa dice la barra sopra i tasti. */
    let prepara = false;   // 25/12: si aspetta la voce di Claude. Scritto una volta sola sullo schermo, lo copriva chi chiamava nota() dopo (Wind al leggio): «Paragrafo 0 di 0» per 15 s
    function nota(): void {
      const n = nP(), k = Math.min(ilP() + 1, n), e = finito ? 'Finito' : !suono ? 'Accendi l’audio' : manca || (prepara ? 'Preparo la voce…' : n ? 'Paragrafo ' + k + ' di ' + n : '');
      for (const [x, y] of [['max', n], ['now', k], ['text', e]]) traccia.setAttribute('aria-value' + x, String(y));
      if (conto.textContent !== e) conto.textContent = e;
      lg?.legge(legge(), fermo);
    }
    // R (21/12, redesign approvato): l'evidenziatore avanza con la voce, parola per parola (CSS Custom Highlight, niente DOM toccato);
    // il punto si stima dal tempo (62 ms a carattere, come la barra) e si corregge con onPosition. Senza l'API: il paragrafo intero.
    // 22/12 (video dell'utente, iPad, app Claude): la voce taceva ~80 ms ogni 120,8 ms, il passo di `tic`: lì il suono lo suona la pagina che ci
    // ospita e ogni ridisegno lo interrompe. Su iPhone e iPad, mentre la voce parla, la pagina sta FERMA: paragrafo intero evidenziato, barra e
    // Wind cambiano solo da un paragrafo all'altro. Test: test/lezione_ferma.py.
    const FERMA = CSS.supports('-webkit-touch-callout', 'none');
    const H = typeof Highlight != 'undefined' ? CSS.highlights : undefined, HL = FERMA ? undefined : H;
    let lg: ReturnType<typeof Leggio.monta> | undefined;   // 22/12: Wind al leggio (chunk leggio.js)
    let durata = 1, pE: Element | null = null, t0 = 0, ferma = 0, tic = 0, coda = 0;
    /** Quanto del paragrafo è già detto; con le righe divise (`dette`): i pezzi di prima più la parte di quello che si sente. */
    const quota = () => { const f = Math.max(0, Math.min(.97, (performance.now() - t0) * Ascolta.ritmo() / (durata * 62))), r = dette[di]; if (!r) return f;
      const p = r.id.split('.')[0], somma = (a: Riga[]) => a.reduce((s, x) => s + (x.id.split('.')[0] === p ? x.text.length : 0), 0); return (somma(dette.slice(0, di)) + f * r.text.length) / somma(dette); };
    const testi = (p: Element) => { const w = document.createTreeWalker(p, 4 /* SHOW_TEXT */), a: Text[] = [];
      for (let n: Node | null; (n = w.nextNode());) if (!n.parentElement?.closest('.linguetta')) a.push(n as Text); return a; };
    function avanza(f: number, pEl = pE): void {
      if (!HL || !pEl) return;
      const nodi = testi(pEl), r = document.createRange(); let resto = Math.round(nodi.reduce((s, n) => s + n.length, 0) * f); r.selectNodeContents(pEl);
      for (const n of nodi) { if (resto <= n.length) { const k = n.data.indexOf(' ', resto); r.setEnd(n, k < 0 ? n.length : k); break; } resto -= n.length; }
      HL.set('lz-detto', new Highlight(r));
    }
    // Ultima parola (21/12, utente): quota() resta ≤ .97 e la fine di una riga si sa solo dall'onLine della riga dopo o dalla fine della
    // lettura (`finita`): lì il paragrafo appena detto si evidenzia fino all'ultima parola per 300 ms. Il paragrafo «ora», il ritardo e
    // l'anticipo restano come prima.
    function evidenzia(el?: Element | null, finita?: boolean): void {
      corpo.querySelectorAll('.lz p.ora').forEach(p => p.classList.remove('ora'));
      const prima = pE, c = ++coda; pE = el || null; t0 = performance.now(); clearInterval(tic); clearTimeout(zitta);
      const parti = () => { if (c !== coda) return; H?.delete('lz-detto'); if (el) avanza(0);
        if (!FERMA && (el || finita && cur >= 0)) tic = setInterval(() => { if (parla && !fermo && suono) { const f = quota(), i = traccia.querySelector<HTMLElement>('.ora i'); avanza(f); if (i) i.style.transform = 'scaleX(' + f + ')'; lg?.punto(f); } }, 120); };
      if (el) { el.classList.add('ora'); if (!FV()?.mia) el.scrollIntoView?.({ block: 'nearest' }); }
      if (finita && HL && prima && prima !== el) { avanza(1, prima); setTimeout(parti, 300); } else parti();
    }
    /** La durata si stima su ciò che si dice, non su ciò che è scritto: «½at²» sono 4 segni e 26 lettere. */
    const dura = (r: Riga) => { durata = Ascolta.detto(r.text, lingua).length || 1; };
    /** Inizia la riga `id`: la riga di prima è finita davvero (letta), si evidenzia il paragrafo che si sente. */
    function linea(id?: string): void {
      const j = righe.findIndex(r => r.id === id); if (j < 0) return;
      if (cur >= 0 && cur < j) { ritento = 0; for (let k = cur; k < j; k++) fatto.add(pre + righe[k].id); }
      cur = j; segno.set(pre, j); dura(righe[j]); const el = id![0] === 'p' ? dove()[+id!.slice(1)] : null; evidenzia(el, true); lg?.riga(el || null); disegna();
    }
    // «Per frase»: `dette` = le righe mandate alla voce, una per frase («p2», «p2.1»…); per barra, salto e «letto» restano i paragrafi (`righe`).
    // onLine arriva col primo suono: per non ridisegnare sulla prima sillaba si passa avanti nel silenzio tra due frasi, quando onPosition
    // (~10 al secondo, non conta il silenzio) tace da 180 ms verso la fine stimata. Se il segnale manca decide onLine.
    const FV = () => typeof FiguraVoce != 'undefined' ? FiguraVoce : undefined, viaFig = (calma?: boolean) => FV()?.mia || FV()?.chiudi(calma);   // quella aperta dallo studente resta
    let dette: Riga[] = [], di = -1, zitta = 0, divise = false;   // divise: a frasi o con una figura; se no le righe sono i paragrafi, tenute solo per sentire il silenzio (figure in ritardo)
    function suona(id = '', calma?: boolean): void {
      const j = dette.findIndex(r => r.id === id); if (j < 0) return linea(id); if (j === di) return;
      const [p, x] = id.split('.'), k = +(x || 0);
      // N90 (31/12, misurato): il ridisegno delle figure in ritardo cadeva a 2-8 ms dalla ripresa della voce, perché `varco()` e `riavvia()` stavano nella stessa riga.
      //   Sull'iPad ogni ridisegno a ridosso della ripresa la interrompe, quindi fra l'ingresso e la riga dopo restano almeno 50 ms (qui 80).
      //   La voce si ferma prima del ridisegno (`++giro; stop()`): col solo ritardo, la voce del sistema faceva in tempo a cominciare il paragrafo e poi lo ripeteva diviso.
      //   Se in quegli 80 ms lo studente fa qualcosa (pausa, chiusura, salto, concetto dopo, velocità, voce, sospensione) `giro` cambia e la lettura NON riparte da sé.
      //   `vivo` e `parla` vanno azzerati come in riavvia(): se no «Pausa» dentro la finestra chiedeva a una voce già ferma di mettersi in pausa, e «Riprendi» non ripartiva più.
      if (calma && varco && !k && NOMINA.test(righe.find(r => r.id === p)!.text)) { linea(p); const g = ++giro; stop(); vivo = parla = false; varco(); return void setTimeout(() => { if (g === giro && !fermo && suono) riavvia(); }, 80); }
      di = j; if (!k || righe[cur]?.id !== p) linea(p);
      dura(dette[j]); t0 = performance.now(); if (!dette[j].fig) viaFig(calma);
      if (!pE || !divise) return;
      const r = document.createRange(), dice = (a: number, b: number) => dette.slice(a, b).map(x => x.text).join(); r.selectNodeContents(pE);
      if (typeof Pronuncia != 'undefined') Pronuncia.tratto(r, testi(pE), dice(j - k, j), dette[j].text);
      if (HL) avanza(quota()); else H?.set('lz-detto', new Highlight(r));
      // N85: la frase di adesso e quelle che si diranno ancora della figura, che decidono quanto posto serve
      const g = dette[j].fig, ff = [r]; if (!g || typeof Pronuncia == 'undefined') return;
      for (let z = j; dette[++z]?.fig === g;) { const q = document.createRange(); q.selectNodeContents(pE); Pronuncia.tratto(q, testi(pE), dice(j - k, z), dette[z].text); ff.push(q); }
      FV()?.apri(g, ff, calma);
    }
    function silenzio(e: { ms: number; id?: string }): void {
      const r = dette[di]; clearTimeout(zitta);
      if (r?.id === e.id && dette[di + 1] && e.ms * Ascolta.ritmo() > durata * 37) zitta = setTimeout(() => { if (!fermo && suono) suona(dette[di + 1]?.id, true); }, 180);
    }
    /** La voce di Claude, presa una volta: righe, posizione e tasto audio dell'host (suono spento all'avvio dove c'è). */
    const prendi = () => preso ??= caricaChunk('voce-studio.js', () => typeof VoceStudio != 'undefined').then(() => VoceStudio.claude()).then(async x => {
      const t = x as Tts | null; if (!t || v.segnale.aborted) { preso = null;
        // 23/12: la voce di Claude arriva dopo i 15 s: l'ascolto acceso la prende da sé, dal paragrafo a cui si è rimasti
        if (!aspetta && claudeRuntime()) { aspetta = true; void VoceStudio.pronta?.then(() => VoceStudio.claude()).then(y => { aspetta = false; if (y && locale) void prendi(); else if (y && on && !tts && (!fermo || sola)) riprendi(); else if (manca) disegna(); }); }
        return; }
      tts = t;
      via0.push(t.onLine?.(e => suona(e.id)),
        t.onPosition?.(e => { silenzio(e); if ((dette[di] || righe[cur])?.id === e.id) t0 = performance.now() - e.ms; }),
        t.onSound?.(e => { acceso = e.on; if (acceso && vivo) riacceso = true; disegnato ||= e.drawn; if (locale) { if (!acceso) return; locale = suono = false; } const era = suono; suono = !disegnato || acceso; if (suono && !era && on && !vivo && (!fermo || sola)) riprendi(); else disegna(); }));
      // 23/12 (utente, iPad: lezione muta): lo stato iniziale può arrivare PRIMA del tasto (drawn: false). Conta la risposta di soundButton, poi l'ultimo `on`
      if (on && await chiediPosto(t, slot)?.catch(() => false)) { disegnato = true; suono = locale || acceso; }
    }, () => { preso = null; });
    /** 23/12: la voce si è fermata da sola. Prima l'app taceva senza dirlo: ora «Riprendi» è pronto e, se serve, c'è il motivo. */
    function muta(e: Guasto): void {
      if (e.code === 'not_granted') { tts = null; accendi(false); return; }
      const spento = /viewer/.test(e.reason || ''), solo = () => { if (!fermo) { fermo = sola = true; scrivi(); } };   // una pausa dello studente resta sua: `sola` no
      if (e.code === 'stopped' && (spento ? !acceso : disegnato && !acceso && !/hid|int|tim|rep/.test(e.reason || ''))) { suono = false; if (!disegnato) solo(); }   // audio dell'host spento: riparte da onSound
      // spento e riacceso prima che arrivasse il rifiuto (onSound è già passato): si riprova una volta. Fermata ad audio acceso (Esc, Stop, un quiz): «Riprendi», senza avviso
      else if (spento && riacceso && !fermo && !ritento) { ritento = 1; zitto = true; riprendi(); return; }
      else { if (spento) zitto = true; solo(); if (!zitto || e.code !== 'no_gesture') VoceStudio.guasto(e); }
      disegna();
    }
    /** Riparte da sé dopo un guasto, non dopo una pausa dello studente. */
    const riprendi = () => { fermo = sola = locale = false; suono = true; scrivi(); riavvia(); };
    // 23/12 (utente: cambiare voce «non lo fa»): il foglio «Voce» fa tacere chi legge; torna come farlo ripartire dal suo paragrafo, niente se era già in pausa o finita. Vale anche mentre la voce si prepara. `resta`: come una pausa dello studente, riparte solo da «Riprendi»
    sospendi = resta => { if (!on || fermo || finito || !suono) return; giro++; stop(); viaFig(); vivo = parla = false; fermo = true; sola = !resta; scrivi(); disegna(); return () => { if (on && sola) riprendi(); }; };
    let aspetta = false;
    /** Legge le righe dalla `da`; `true` se sono state dette tutte (nessun cambio, pausa, salto o spegnimento nel frattempo). */
    async function leggi(da: number, g: number): Promise<boolean> {
      cur = da; manca = ''; disegna(); const rr = righe.slice(da); di = -1;
      dette = rr.flatMap((r, j) => { const ff = typeof Pronuncia == 'undefined' ? [r.text] : Pronuncia.frasi(r.text), pp = FV()?.pezzi(r.id[0] === 'p' ? dove()[+r.id.slice(1)] : undefined, ff, perFrase) || ff.map((text): Partial<Riga> & { text: string } => ({ text }));
        return (perFrase || pp.some(x => x.fig) ? pp : [{ text: r.text } as typeof pp[0]]).map((x, k) => ({ ...x, id: r.id + (k ? '.' + k : ''), gapBeforeMs: Math.max(x.gapBeforeMs || 0, k ? 300 : j ? 600 : 0) || undefined })); });
      FV()?.rientri(dette);
      divise = perFrase || dette.some(x => x.fig);
      if (dette.length > 90 || !divise && !dette.some(x => NOMINA.test(x.text))) { dette = []; divise = false; }   // il tts prende al massimo 100 righe: oltre, si torna ai paragrafi
      corpo.querySelector('.lz')?.classList.toggle('evid-voce', !!HL || divise);
      const dd = dette[0] ? dette : rr;
      // 23/12: la voce di Claude è arrivata mentre leggeva quella del sistema: si continua con questa finché lo studente non accende l'audio
      if (tts && !locale) {
        if (!suono) return false;   // L2: aspetta che lo studente accenda il suono dal tasto dell'host (onSound)
        if (dette[0]?.fig) suona(dette[0].id, true);   // si riparte dalla figura: aperta prima del primo suono
        vivo = parla = true; riacceso = false;
        const voice = localStorage.getItem('imc-voce-claude') || undefined;
        try { await tts.speak(dd.map(({ fig: _, ...r }, j) => ({ ...r, text: Ascolta.detto(r.text, lingua), language: lingua, voice, gapBeforeMs: r.gapBeforeMs || (j ? 600 : undefined) })), { rate: Ascolta.ritmo() }); }
        catch (e) { if (g === giro) muta((e || {}) as Guasto); return false; }
        finally { if (g === giro) vivo = parla = false; }
      } else {
        locale = VoceStudio.disponibile();
        // 24/12 (N40): schermo bloccato o telefonata: WebKit svuota la coda senza mandare eventi. Muta da 1,5 s mentre dovrebbe parlare: «Riprendi» su questo paragrafo, da sola non riparte. Conta solo dopo che la voce è partita (rete lenta). La frase persa non finisce mai: si spegne anche da sé
        let muti = -1e9; const veglia = setInterval(() => { if (g !== giro) clearInterval(veglia); else if (locale && (muti = speechSynthesis.speaking ? 0 : muti + +parla) > 4) sospendi(true); }, 300);
        try {
          for (const r of dd) {
            if (g !== giro) return false; suona(r.id, true); if (g !== giro) return false;
            // la figura cresce, cambia frase o rientra prima che la voce riparta
            if (r.fig || r.gapBeforeMs === 900) { await new Promise(ok => setTimeout(ok, r.gapBeforeMs)); if (g !== giro) return false; t0 = performance.now(); } parla = true; let detta: unknown = false;
            try { detta = await VoceStudio.dici([r.text], lingua, true); } catch (_) { /* fermata: decide `giro` */ } finally { parla = false; }
            // nessuno l'ha detta: resta da leggere. Prima la lezione risultava ascoltata senza un suono
            if (g === giro && detta === false) { locale = false; manca = aspetta ? 'Preparo la voce…' : 'La voce non parte'; fermo = sola = true; scrivi(); evidenzia(); disegna(); return false; }
          }
        } finally { clearInterval(veglia); }
      }
      if (g !== giro) return false;
      viaFig(true); rr.forEach(r => fatto.add(pre + r.id)); segno.set(pre, righe.length); cur = -1; evidenzia(null, true); lg?.fine(!attesa); disegna(); return true;   // finito il concetto Wind si volge alle domande; dopo una rispiegazione no
    }
    /** Aspetta che `f` sia vera (a ogni cambio della schermata); `false` se l'ascolto è ripartito. */
    const finche = (f: () => unknown, g: number) => new Promise<boolean>(ok => { const prova = () => g !== giro ? ok(false) : f() ? ok(true) : attese.push(prova); prova(); });

    /** Una schermata, una lettura: titolo e paragrafi, poi silenzio (23/12, utente: via «Ora le domande sullo schermo», rumore). Riparte a ogni cambio (posizione, livello, pausa).
     *  Prima la rispiegazione nuova (i suoi paragrafi, senza domanda né variante), poi il resto del concetto da dove era rimasto. */
    async function ciclo(g: number): Promise<void> {
      const i = lz.pos, sc = lz.schermate[i], N = lz.schermate.length, L = lz.livello;
      if (!sc || !await finche(() => sc.testo && sc.livello === L && corpo.querySelector('.lz-testo p') && !corpo.querySelector('.lz-testo .scheletro'), g)) return;
      await caricaChunk('voce-studio.js', () => typeof VoceStudio != 'undefined'); await Ascolta.pronuncia(); await caricaChunk('figura-voce.js', () => typeof FiguraVoce != 'undefined').catch(() => undefined);
      if (g === giro && !tts && claudeRuntime()) { prepara = true; manca = ''; nota(); } await prendi(); prepara = false; if (g !== giro) return nota();
      // i ritagli arrivano dal PDF dopo il testo: la lettura le aspetta, al massimo 2 s, solo se il testo nomina una figura; poi entrano solo a voce ferma (07-lezione.ts)
      if (NOMINA.test(sc.testo)) { await Promise.race([caricaFigure().then(() => FigureLibro.pronte()).catch(() => undefined), new Promise(ok => setTimeout(ok, 2000))]); if (g !== giro) return; }
      for (;;) {
        // la rispiegazione è sempre in italiano (prompt di Lezione); sullo schermo: i <p> dopo l'etichetta (modello e prerequisiti in fondo)
        const d = attesa = nuova(), t = d ? d.ripara! : testoOra();
        lingua = d ? 'it' : VoceStudio.lingua(lz.schermate.map(s => s.concetto + ' ' + s.testo).join(' '));
        pre = d ? d.q : i + L + ':';
        dove = () => d ? aSchermo(d) : corpo.querySelectorAll('.lz-testo p');
        righe = t.split(/\n\s*\n/).filter(x => x.trim()).map((p, k) => ({ id: 'p' + k, text: via(p) })).filter(r => r.text);
        if (!d) righe = [{ id: 't', text: Ascolta.titolo(lingua, i + 1, N, sc.concetto) }, ...righe];
        const da = segno.get(pre) || 0;
        if (da < righe.length && !await leggi(da, g)) return;
        if (d) lette.add(d); else if (!nuova()) { finito = true; cur = -1; scrivi(); disegna(); return; }
      }
    }
    function riavvia(): void {
      varco = undefined;
      if (on && !fermo && Ascolta.zitta()) { fermo = true; sola = false; manca = 'Voce in pausa'; }   // 24/12: si registra in aula: riparte solo da «Riprendi»
      giro++; stop(); vivo = parla = finito = false; scrivi(); viaFig(); evidenzia(); if (pos !== lz.pos || liv !== lz.livello) righe = [], cur = -1;   // 25/12: la barra non resta quella del concetto di prima (e i suoi tasti non ne cambiano il segno)
      pos = lz.pos; liv = lz.livello; testoOra();
      disegna(); if (on && !fermo) void ciclo(giro);
    }
    function spegni(): void {
      giro++; stop(); viaFig(); void restituisci(tts); mo.disconnect(); Schermo.tieni('lezione-voce', false);
    }
    function accendi(si: boolean): void {
      on = si; bar.classList.toggle('lz-voce', si); tasto.setAttribute('aria-pressed', String(si)); tasto.classList.toggle('on', si);
      const el = corpo.querySelector('.lz'); el?.classList.toggle('ascolto', si);
      if (si) {
        lz.schermate.forEach(s => s.domande.forEach(d => d.ripara && lette.add(d))); Schermo.tieni('lezione-voce', true);
        bar.lastElementChild!.before(...pezzi); void caricaChunk('leggio.js', () => typeof Leggio != 'undefined').then(() => { if (on && !lg) { lg = Leggio.monta(bar, corpo, FERMA); nota(); } }, () => undefined);
        mo.observe(corpo, { childList: true, subtree: true });
        // registro d'uso: la lezione conta mentre la voce parla solo dopo 3 min senza tocchi (prima conta già il tempo a schermo)
        void caricaChunk('uso.js', () => typeof Uso != 'undefined').then(() => {
          Uso.a('lz', chiave, undefined, () => !on ? null : parla && !fermo && (document.hidden || Date.now() - tocco >= 180000) ? true : 'pausa');
          Uso.a('voc', 'lezione', undefined, () => on ? parla && !fermo || 'pausa' : null);   // 23/12: in pausa `parla` resta vero (la lettura è sospesa): 20 minuti di pausa valevano 20 di studio
        }, () => undefined);
        if (tts) void chiediPosto(tts, slot)?.catch(() => false);
        riavvia();
      } else { spegni(); evidenzia(); lg?.via(); lg = undefined; pezzi.forEach(x => x.remove()); fermo = finito = false; scrivi(); }
    }
    v.segnale.addEventListener('abort', () => { via0.splice(0).forEach(f => f?.()); clearInterval(tic); clearTimeout(zitta); H?.delete('lz-detto'); lg?.via(); if (on) { on = false; spegni(); } });
    if (Ascolta.puo()) { bar.lastElementChild!.append(tasto); if (Ascolta.on()) accendi(true); }
    return (x, si) => {
      const k = on && !finito ? ilP() + 1 : 0; if (!k || !!x === fermo || si && !(sua || sola && manca)) return -k;
      if (si && Ascolta.zitta()) { sua = sola = false; manca = 'Voce in pausa'; nota(); return -k; }   // si registra in aula: «Annulla» e «Avanti» non sono «Riprendi»
      pausa.click(); manca = x; sua = !!x; nota(); return k;
    };
  }
  return { aggancia, /** Sta leggendo: la sync di Claude aspetta (07-artefatto.ts). */ get parla(): boolean { return legge(); }, sospendi: (resta?: boolean) => sospendi(resta), set varco(f: () => void) { varco = f; } };
})();
