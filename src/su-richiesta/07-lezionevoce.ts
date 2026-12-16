// =====================================================================
// 07-lezionevoce.ts — R3 «Ascolta la lezione» (16/12/2026; scheda docs/scouting/2026-12-16-lezione-ascoltata.md, scelte dell'utente
// 1a solo tocco, 2b voce di Claude nell'artefatto, 3a spazio senza alzare tetti, 4a «Sentila»). Chunk lezione-voce.js, caricato con
// la lezione (Lezione.apri). Dentro anche il ritaglio delle figure (fascia, ritaglia), uscito da lezione.js che era al suo tetto.
// Per chi non può guardare lo schermo (cammina, è sui mezzi): per ogni concetto Wind legge il titolo e la spiegazione, poi ogni
// domanda con le lettere; lo studente tocca la risposta, sente l'esito e, dopo un errore, la rispiegazione; poi il concetto dopo.
// Prove: ascoltare ≈ leggere (g = 0,07) [A]; le domande in mezzo all'ascolto tengono l'attenzione [B]; rispondere a voce non fa
// imparare di più (d = 0,07) [A]: per questo si risponde col tocco. Voce e testo identici insieme non aiutano [A/B]: in ascolto a
// schermo c'è solo il paragrafo che si sente. Le risposte passano dalla lezione di sempre (stessi esiti, stessa rispiegazione).
// Voce: nell'artefatto quella di Claude (capacità `tts`) se offerta; altrimenti VoceStudio (voce del sistema, anche offline). Un solo
// interruttore per quiz, flashcard e lezione (Ascolta, imc-ascolta) e una sola velocità (imc-voce-ritmo).
// Test: test/lezione_ascolta.py
// =====================================================================
const LezioneVoce = (() => {
  // ---------- figure (uscite da lezione.js, 3a): la fascia della figura sulla pagina e il ritaglio dell'immagine ----------
  type PaginaFig = PaginaTestoPdf & { getViewport(o: { scale: number }): { width: number; height: number } };
  /** 19 (voce 128): la miniatura è la figura, non la pagina intera. Le righe di testo larghe (≥45% della pagina) sono il corpo; la
   *  figura è la fascia tra la didascalia e la riga di corpo più vicina sopra o, se troppo bassa, sotto (tabelle col titolo sopra).
   *  Senza didascalia trovata o fascia < 12% della pagina: null (la pagina intera). Regola sulla struttura di una pagina qualsiasi. */
  async function fascia(pg: PaginaFig, dida: string): Promise<[number, number] | null> {
    const { width: W, height: H } = pg.getViewport({ scale: 1 }), righe = new Map<number, { s: string; a: number; z: number; h: number }>();
    for (const it of (await TestoPdf.contenuto(pg)) as { str?: string; transform?: number[]; width?: number; height?: number }[]) {
      if (!it.str || !it.str.trim() || !it.transform) continue;
      const y = Math.round(it.transform[5] / 3) * 3, r = righe.get(y) || { s: '', a: 1e9, z: 0, h: 0 };
      r.s += it.str; r.a = Math.min(r.a, it.transform[4]); r.z = Math.max(r.z, it.transform[4] + (it.width || 0)); r.h = Math.max(r.h, it.height || 0); righe.set(y, r);
    }
    const ls = [...righe].map(([y, r]) => ({ y: H - y, ...r })).sort((a, b) => a.y - b.y), k = dida.slice(0, 14).replace(/\s+/g, '');
    const c = ls.find(r => r.s.replace(/\s+/g, '').startsWith(k)); if (!c) return null;
    const corpo = ls.filter(r => r !== c && r.z - r.a >= .45 * W), su = corpo.filter(r => r.y < c.y - c.h).pop(), giu = corpo.find(r => r.y > c.y + c.h);
    const f: [number, number] = [su ? su.y + 4 : 0, c.y - c.h - 2], g: [number, number] = [c.y + 4, giu ? giu.y - giu.h - 4 : H];   // la didascalia resta fuori: è scritta sotto
    const b = f[1] - f[0] >= .12 * H ? f : g[1] - g[0] >= .12 * H ? g : null;
    return b && [Math.max(0, b[0] / H), Math.min(1, b[1] / H)];
  }
  /** La pagina in immagine ritagliata sulla fascia (stesso JPEG di paginaInImmagine, nessun secondo disegno della pagina). */
  const ritaglia = (u: string, [a, z]: [number, number]) => new Promise<string>(ok => {
    const i = new Image(); i.onload = () => { const c = document.createElement('canvas'), y = Math.round(a * i.height); c.width = i.width; c.height = Math.max(1, Math.round(z * i.height) - y);
      c.getContext('2d')!.drawImage(i, 0, -y); ok(c.toDataURL('image/jpeg', .8)); }; i.onerror = () => ok(u); i.src = u; });

  // ---------- la voce: di Claude nell'artefatto (tts), altrimenti quella del sistema (VoceStudio) ----------
  type Frase = string | { app: string };
  type TtsClaude = { speak(r: { text: string; language?: string; rate?: number }[]): Promise<void>; stop(): void };
  const RITMI = [1, 1.25, 1.5, 0.8];
  const ritmo = () => Number(localStorage.getItem('imc-voce-ritmo')) || 1;
  /** Le citazioni «[p. N]» restano sullo schermo: a voce sarebbero rumore. */
  const via = (s: string) => s.replace(/\s*\[pp?\.\s*[^\]]*\]/gi, '').trim();
  const paragrafi = (t: string) => t.split(/\n\s*\n/).map(x => x.trim()).filter(Boolean);
  let ttsP: Promise<TtsClaude | null> | null = null;
  /** La voce di Claude, chiesta una volta: `null` fuori dall'artefatto, se non è offerta o se non risponde entro 3 s (si usa quella del sistema). */
  function tts(): Promise<TtsClaude | null> {
    const c = claudeRuntime();
    return ttsP = ttsP || (!c ? Promise.resolve(null) : Promise.race([c.use('tts').then(x => x && typeof (x as TtsClaude).speak === 'function' ? x as TtsClaude : null, () => null),
      new Promise<null>(r => setTimeout(() => r(null), 3000))]));
  }
  const ultimo = (d: DomandaLezione) => (d.esiti || []).slice(-1)[0];

  /** Aggancia l'ascolto alla schermata della lezione: 🔊 nella barra; acceso, una barra con pausa e velocità. `vai(1)` = «Avanti». */
  function aggancia(v: Visore, lz: LezioneRec, vai: (d: number) => void): void {
    const corpo = v.corpo, chiave = lz.fileId + ':' + lz.pagine[0] + '-' + lz.pagine[lz.pagine.length - 1];
    let on = false, fermo = false, parla = false, giro = 0, pos = -1, liv = '', tocco = Date.now(), timer = 0;
    const fatto = new Set<string>(), attese: (() => void)[] = [];
    const sveglia = () => attese.splice(0).forEach(f => f());
    const mo = new MutationObserver(() => { if (lz.pos !== pos || lz.livello !== liv) riavvia(); else sveglia(); });
    const segna = () => { tocco = Date.now(); };
    let fine: (() => boolean) | null = null;   // la risposta toccata mentre la voce legge le opzioni la ferma
    const stop = () => { void tts().then(t => t ? t.stop() : typeof VoceStudio !== 'undefined' && VoceStudio.ferma()); };

    const tasto = h('button.chip.piccolo', { type: 'button', 'data-az': 'ascolta', 'aria-pressed': 'false', 'aria-label': 'Ascolta la lezione', title: 'Leggi ad alta voce',
      onclick: () => accendi(Ascolta.cambia()) }, '🔊');
    const pausa = h('button.chip.piccolo', { type: 'button', 'data-az': 'pausa', 'aria-pressed': 'false', onclick: () => {
      fermo = !fermo; pausa.setAttribute('aria-pressed', String(fermo)); pausa.textContent = fermo ? 'Riprendi' : 'Pausa'; riavvia(); } }, 'Pausa');
    const nomeR = () => ritmo().toLocaleString('it-IT') + '×';
    const rit = h('button.chip.piccolo', { type: 'button', 'data-az': 'ritmo', 'aria-label': 'Velocità della voce', onclick: () => {
      localStorage.setItem('imc-voce-ritmo', String(RITMI[(RITMI.indexOf(ritmo()) + 1) % RITMI.length])); rit.textContent = nomeR(); if (parla) riavvia(); } }, nomeR());
    const barra = h('div.lz-voce', { role: 'group', 'aria-label': 'Ascolto della lezione' }, h('span', null, 'Wind legge ad alta voce'), pausa, rit);
    const metti = () => { if (!tasto.isConnected && !v.segnale.aborted) v.barra.append(tasto); };

    /** Dice le frasi; `false` se nel frattempo l'ascolto è ripartito, in pausa o spento (chi chiama si ferma). */
    async function dici(frasi: Frase[], g: number): Promise<boolean> {
      if (g !== giro) return false;
      parla = true;
      try {
        const [t] = await Promise.all([tts(), caricaChunk('voce-studio.js', () => typeof VoceStudio !== 'undefined')]); if (g !== giro) return false;
        if (t) {
          const r = frasi.map(f => typeof f === 'string' ? { text: VoceStudio.pulisci(via(f)), language: VoceStudio.lingua(f) } : { text: f.app, language: 'it' }).filter(x => x.text);
          if (r.length) await t.speak(r.map(x => ({ ...x, rate: ritmo() })));
        } else await VoceStudio.dici(frasi.map(f => typeof f === 'string' ? via(f) : f));
      } catch (e) { if ((e as { code?: string })?.code === 'not_granted') ttsP = Promise.resolve(null); /* fermata: decide `giro` */ }
      finally { parla = false; }
      return g === giro;
    }
    /** Aspetta che `f` sia vera (a ogni cambio della schermata e ogni 0,4 s); `false` se l'ascolto è ripartito. */
    const finche = (f: () => unknown, g: number) => new Promise<boolean>(ok => { const prova = () => g !== giro ? ok(false) : f() ? ok(true) : attese.push(prova); prova(); });
    function evidenzia(el?: Element | null): void {
      corpo.querySelectorAll('.lz-testo p.ora').forEach(p => p.classList.remove('ora'));
      if (el) { el.classList.add('ora'); el.scrollIntoView?.({ block: 'nearest' }); }
    }

    /** Una schermata: titolo, paragrafi, domande; poi il concetto dopo. Riparte da capo a ogni cambio (posizione, livello, pausa). */
    async function ciclo(g: number): Promise<void> {
      const i = lz.pos, sc = lz.schermate[i], N = lz.schermate.length, L = lz.livello;
      if (!sc || !await finche(() => sc.testo && sc.livello === L && corpo.querySelector('.lz-testo p:not(.scheletro)') && !corpo.querySelector('.lz-testo .scheletro'), g)) return;
      if (!fatto.has('t' + i)) { if (!await dici([{ app: 'Concetto ' + (i + 1) + ' di ' + N + ': ' + sc.concetto + '.' }], g)) return; fatto.add('t' + i); }
      const ps = paragrafi(sc.testo);
      for (let k = 0; k < ps.length; k++) {
        if (fatto.has('p' + i + L + k)) continue;
        evidenzia(corpo.querySelectorAll('.lz-testo p')[k]);
        const ok = await dici([ps[k]], g); evidenzia(); if (!ok) return; fatto.add('p' + i + L + k);
      }
      if (!await finche(() => sc.domande.length && corpo.querySelector('.lz-dom .lz-q'), g)) return;
      for (let j = 0; j < sc.domande.length; j++) {   // le varianti nate da un errore entrano subito dopo la domanda sbagliata
        const d = sc.domande[j], box = () => corpo.querySelectorAll<HTMLElement>('.lz-dom .lz-q')[j];
        if (ultimo(d) !== undefined) continue;   // già risposta (lezione ripresa, o toccata prima che la voce ci arrivasse)
        box()?.scrollIntoView?.({ block: 'nearest' });
        if (d.perche) {   // 4a: recupero a mente, poi la risposta attesa dal libro; nessun giudizio di Claude (0 token)
          let sentita = false;
          if (!box()?.querySelector('.lz-sentila')) box()?.append(h('button.btn.neutro.lz-sentila', { type: 'button', onclick: () => { sentita = true; sveglia(); } }, 'Sentila'));
          if (!await dici([d.q, { app: 'Pensa alla risposta, poi tocca «Sentila».' }], g)) return;
          if (!await finche(() => sentita || ultimo(d) !== undefined, g)) return;
          if (sentita && !await dici([{ app: 'La risposta attesa è:' }, d.giusta], g)) return;
          continue;
        }
        const n0 = (d.esiti || []).length, risposta = () => (d.esiti || []).length > n0;
        fine = risposta;
        const letta = await dici(VoceStudio.domanda(d.q, d.opts), g); fine = null;
        if (!letta || !await finche(risposta, g)) return;
        if (!await dici(VoceStudio.esito(ultimo(d) === 1, d.giusta, via(d.spieg || '')), g)) return;
        if (ultimo(d) === 0 && !d.variante) {   // la rispiegazione di Wind (L3), se arriva entro 45 s
          const t = setTimeout(sveglia, 45000), t0 = Date.now();
          const ok = await finche(() => d.ripara || Date.now() - t0 > 44000 || box()?.querySelector('.lz-ripara > .btn'), g); clearTimeout(t);
          if (!ok) return;
          if (d.ripara && !await dici([{ app: 'Wind lo rispiega:' }, ...paragrafi(d.ripara)], g)) return;
        }
      }
      if (i < N - 1) { if (await dici([{ app: 'Prossimo concetto.' }], g) && lz.pos === i) vai(1); }
      else await dici([{ app: 'Lezione finita: tocca «Fine» per salvare le risposte.' }], g);
    }
    function riavvia(): void {
      giro++; stop(); evidenzia(); pos = lz.pos; liv = lz.livello;
      if (on && !fermo) void ciclo(giro);
    }
    function accendi(si: boolean): void {
      on = si; tasto.setAttribute('aria-pressed', String(si)); tasto.classList.toggle('on', si);
      const el = corpo.querySelector('.lz'); el?.classList.toggle('ascolto', si);
      Schermo.tieni('lezione-voce', si);
      if (si) {
        el?.prepend(barra); mo.observe(corpo, { childList: true, subtree: true }); clearInterval(timer); timer = setInterval(() => {
          if (fine && fine()) { fine = null; stop(); } sveglia(); }, 400) as unknown as number;
        for (const t of ['pointerdown', 'keydown']) document.addEventListener(t, segna, true);
        // registro d'uso: la lezione conta mentre la voce parla solo dopo 3 min senza tocchi (prima conta già il tempo a schermo)
        void caricaChunk('uso.js', () => typeof Uso !== 'undefined').then(() => {
          Uso.a('lz', chiave, undefined, () => !on ? null : parla && Date.now() - tocco >= 180000 ? true : 'pausa');
          Uso.a('voc', 'lezione', undefined, () => on ? parla : null);
        }, () => undefined);
        riavvia();
      } else {
        giro++; stop(); evidenzia(); barra.remove(); mo.disconnect(); clearInterval(timer); fermo = false; pausa.setAttribute('aria-pressed', 'false'); pausa.textContent = 'Pausa';
        for (const t of ['pointerdown', 'keydown']) document.removeEventListener(t, segna, true);
        corpo.querySelectorAll('.lz-sentila').forEach(x => x.remove());
      }
    }
    v.segnale.addEventListener('abort', () => { if (on) { on = false; giro++; stop(); Schermo.tieni('lezione-voce', false); mo.disconnect(); clearInterval(timer);
      for (const t of ['pointerdown', 'keydown']) document.removeEventListener(t, segna, true); } });
    if (Ascolta.puo()) metti();
    void tts().then(t => { if (t) metti(); if (Ascolta.on() && tasto.isConnected && !v.segnale.aborted) accendi(true); });
  }
  return { fascia, ritaglia, aggancia };
})();
