// =====================================================================
// 07-lezionevoce.ts — R3 «Ascolta la lezione» (16/12/2026; scheda docs/scouting/2026-12-16-lezione-ascoltata.md, scelte dell'utente
// 1a solo tocco, 2b voce di Claude nell'artefatto, 3a spazio senza alzare tetti, 4a «Sentila»). Chunk lezione-voce.js, caricato con
// la lezione (Lezione.apri). Il ritaglio delle figure (fascia, ritaglia) è passato in pagina-libro.js (R5, 16/12).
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
  // ---------- la voce: di Claude nell'artefatto (tts), altrimenti quella del sistema (VoceStudio) ----------
  type Frase = string | { app: string; en?: string };   // 154: `en` = la frase dell'app in una lezione inglese (una lingua per lettura)
  /** Le citazioni «[p. N]» restano sullo schermo: a voce sarebbero rumore. */
  const via = (s: string) => s.replace(/\s*\[pp?\.\s*[^\]]*\]/gi, '').trim();
  const paragrafi = (t: string) => t.split(/\n\s*\n/).map(x => x.trim()).filter(Boolean);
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
    const stop = () => { if (typeof VoceStudio !== 'undefined') VoceStudio.ferma(); };

    const tasto = Ascolta.tasto(h('button.chip.piccolo', { type: 'button', 'data-az': 'ascolta', 'aria-pressed': 'false', 'aria-label': 'Ascolta la lezione', title: 'Leggi ad alta voce', 'data-ritmo-altrove': '1',
      onclick: () => accendi(Ascolta.cambia()) }, '🔊'));
    const pausa = h('button.chip.piccolo', { type: 'button', 'data-az': 'pausa', 'aria-pressed': 'false', onclick: () => {
      fermo = !fermo; pausa.setAttribute('aria-pressed', String(fermo)); pausa.textContent = fermo ? 'Riprendi' : 'Pausa'; riavvia(); } }, 'Pausa');
    // 18/12: la velocità è una sola (Ascolta.metti), anche dal 🔊 tenuto premuto e da Altro › Aspetto
    const rit = h('button.chip.piccolo', { type: 'button', 'data-az': 'ritmo', 'aria-label': 'Velocità della voce', onclick: () => Ascolta.metti() }, Ascolta.nomeRitmo());
    const suRitmo = () => { rit.textContent = Ascolta.nomeRitmo(); if (parla) riavvia(); };
    document.addEventListener('imc:ritmo', suRitmo); v.segnale.addEventListener('abort', () => document.removeEventListener('imc:ritmo', suRitmo));
    const scegli = h('button.chip.piccolo', { type: 'button', 'data-az': 'voce', onclick: Ascolta.scegli }, 'Voce');   // 154: la tendina della voce, con «Prova»
    // L1 (20/12): lo spazio del tasto audio dell'host (app Claude): lì e non nell'angolo in basso, sopra i tasti di figure e visori
    const slot = h('span.lz-voce-host', { 'aria-hidden': 'true' });
    const posto = (el: Element | null) => { if (el || typeof VoceStudio !== 'undefined') void caricaChunk('voce-studio.js', () => typeof VoceStudio !== 'undefined').then(() => VoceStudio.posto(el), () => false); };
    const barra = h('div.lz-voce', { role: 'group', 'aria-label': 'Ascolto della lezione' }, h('span', null, 'Wind legge ad alta voce'), pausa, rit, scegli, slot);
    const metti = () => { if (!tasto.isConnected && !v.segnale.aborted) v.barra.append(tasto); };

    /** Dice le frasi; `false` se nel frattempo l'ascolto è ripartito, in pausa o spento (chi chiama si ferma). */
    async function dici(frasi: Frase[], g: number): Promise<boolean> {
      if (g !== giro) return false;
      parla = true;
      try {
        await caricaChunk('voce-studio.js', () => typeof VoceStudio !== 'undefined'); if (g !== giro) return false;
        // 16/12: un solo motore; 154: una lingua per tutta la lezione (dal suo testo), anche per titoli ed esiti
        await VoceStudio.dici(frasi.map(f => typeof f === 'string' ? via(f) : f), VoceStudio.lingua(lz.schermate.map(s => s.concetto + ' ' + s.testo).join(' ')));
      } catch (_) { /* fermata: decide `giro` */ }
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
      if (!fatto.has('t' + i)) { if (!await dici([{ app: 'Concetto ' + (i + 1) + ' di ' + N + ': ' + sc.concetto + '.', en: 'Concept ' + (i + 1) + ' of ' + N + ': ' + sc.concetto + '.' }], g)) return; fatto.add('t' + i); }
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
          if (!await dici([d.q, { app: 'Pensa alla risposta, poi tocca «Sentila».', en: 'Think of the answer, then tap Sentila.' }], g)) return;
          if (!await finche(() => sentita || ultimo(d) !== undefined, g)) return;
          if (sentita && !await dici([{ app: 'La risposta attesa è:', en: 'The expected answer is:' }, d.giusta], g)) return;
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
          if (d.ripara && !await dici([{ app: 'Wind lo rispiega:', en: 'Wind explains it again:' }, ...paragrafi(d.ripara)], g)) return;
        }
      }
      if (i < N - 1) { if (await dici([{ app: 'Prossimo concetto.', en: 'Next concept.' }], g) && lz.pos === i) vai(1); }
      else await dici([{ app: 'Lezione finita: tocca «Fine» per salvare le risposte.', en: 'Lesson over: tap Fine to save your answers.' }], g);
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
        riavvia(); posto(slot);
      } else {
        giro++; stop(); evidenzia(); barra.remove(); mo.disconnect(); clearInterval(timer); fermo = false; pausa.setAttribute('aria-pressed', 'false'); pausa.textContent = 'Pausa';
        for (const t of ['pointerdown', 'keydown']) document.removeEventListener(t, segna, true);
        corpo.querySelectorAll('.lz-sentila').forEach(x => x.remove()); posto(null);
      }
    }
    v.segnale.addEventListener('abort', () => { if (on) { on = false; giro++; stop(); posto(null); Schermo.tieni('lezione-voce', false); mo.disconnect(); clearInterval(timer);
      for (const t of ['pointerdown', 'keydown']) document.removeEventListener(t, segna, true); } });
    if (Ascolta.puo()) { metti(); if (Ascolta.on()) accendi(true); }
  }
  return { aggancia };
})();
